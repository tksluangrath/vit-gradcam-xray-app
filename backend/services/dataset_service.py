from __future__ import annotations

import logging
import os
import random
from typing import Any

from datasets import load_dataset  # type: ignore[import-untyped]
from PIL import Image

from config import settings
from utils.retry import with_retry

logger = logging.getLogger(__name__)

_gallery_images: list[dict[str, Any]] = []
_dataset_stats: dict[str, Any] = {}


def _get_label_name(item: dict[str, Any], features: Any) -> str:
    """Return "NORMAL" or "PNEUMONIA" for an item, whether the column is "label" or "labels"."""
    label_int = int(item.get("label", item.get("labels", 0)))
    try:
        name = features["label"].int2str(label_int).upper()
    except Exception:
        try:
            name = features["labels"].int2str(label_int).upper()
        except Exception:
            name = "PNEUMONIA" if label_int == 1 else "NORMAL"

    if any(token in name for token in ("PNEUMONIA", "BACTERIA", "VIRUS")):
        return "PNEUMONIA"
    return "NORMAL"


def _image_hash(pil_image: Image.Image) -> int:
    # Size + pixel sum of a 16x16 thumbnail; catches exact/near-exact duplicates only
    img = pil_image.convert("RGB").resize((16, 16), Image.BILINEAR)
    return hash((pil_image.size, sum(img.tobytes())))


def _sample_into_gallery(
    dataset: Any,
    gallery: list[dict[str, Any]],
    per_class: int,
    cache_dir: str,
    rng: random.Random,
    seen_hashes: set[int],
) -> None:
    """Pick up to per_class images of each class, save them as JPEGs, and append to gallery."""
    by_class: dict[str, list[int]] = {"NORMAL": [], "PNEUMONIA": []}
    for i, item in enumerate(dataset):
        by_class[_get_label_name(item, dataset.features)].append(i)

    for label, indices in by_class.items():
        for dataset_index in rng.sample(indices, min(per_class, len(indices))):
            pil_image: Image.Image = dataset[dataset_index]["image"]
            h = _image_hash(pil_image)
            if h in seen_hashes:
                continue
            seen_hashes.add(h)

            index = len(gallery)
            filename = f"{index:03d}_{label}.jpg"
            filepath = os.path.join(cache_dir, filename)
            if not os.path.exists(filepath):
                pil_image.convert("RGB").save(filepath, format="JPEG", quality=90)
            gallery.append({
                "id": f"gallery_{index:03d}",
                "url": f"/static/gallery/{filename}",
                "label": label,
                "index": index,
            })


def load_and_cache_gallery(cache_dir: str, per_class: int) -> list[dict[str, Any]]:
    """
    Build the gallery from the primary dataset's test split, plus the supplemental
    dataset if it loads. Then collect split counts for /dataset-info.
    """
    global _gallery_images, _dataset_stats

    os.makedirs(cache_dir, exist_ok=True)
    rng = random.Random(42)
    gallery: list[dict[str, Any]] = []
    seen_hashes: set[int] = set()

    logger.info("Loading primary dataset: %s (test split)...", settings.DATASET_NAME)
    primary_ds = with_retry(load_dataset, settings.DATASET_NAME, split="test")
    _sample_into_gallery(primary_ds, gallery, per_class, cache_dir, rng, seen_hashes)

    if settings.SUPPLEMENTAL_DATASET:
        # Read the Hub's parquet export: the repo itself ships a loading script,
        # which datasets no longer runs (scripts could execute remote code).
        kwargs: dict[str, Any] = {
            "split": settings.SUPPLEMENTAL_DATASET_SPLIT,
            "revision": "refs/convert/parquet",
        }
        if settings.SUPPLEMENTAL_DATASET_CONFIG:
            kwargs["data_dir"] = settings.SUPPLEMENTAL_DATASET_CONFIG
        try:
            supp_ds = with_retry(load_dataset, settings.SUPPLEMENTAL_DATASET, **kwargs)
            _sample_into_gallery(supp_ds, gallery, per_class, cache_dir, rng, seen_hashes)
        except Exception as exc:
            logger.warning("Supplemental dataset unavailable, using primary only: %s", exc)

    _gallery_images = gallery
    logger.info("Gallery ready: %d images.", len(gallery))

    # Stats failures are non-fatal: the gallery is already set.
    stats: dict[str, Any] = {"train_count": 0, "test_count": 0, "validation_count": 0}
    class_dist = {"NORMAL": 0, "PNEUMONIA": 0}
    for split_name in ("train", "test", "validation"):
        try:
            split_ds = with_retry(load_dataset, settings.DATASET_NAME, split=split_name)
            stats[f"{split_name}_count"] = len(split_ds)
            if split_name == "train":
                for item in split_ds:
                    class_dist[_get_label_name(item, split_ds.features)] += 1
        except Exception as e:
            logger.warning("Could not load split '%s' for stats: %s", split_name, e)

    _dataset_stats = {**stats, "class_distribution": class_dist}
    return gallery


def get_gallery_images() -> list[dict[str, Any]]:
    return _gallery_images


def get_dataset_stats() -> dict[str, Any]:
    return _dataset_stats
