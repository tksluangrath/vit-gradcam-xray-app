from __future__ import annotations

import logging
import os
import random
import time
from typing import Any, TypedDict

from datasets import load_dataset  # type: ignore[import-untyped]
from PIL import Image

from config import settings

logger = logging.getLogger(__name__)

_gallery_images: list[dict[str, Any]] = []
_dataset_stats: "DatasetStats" = {}  # type: ignore[assignment]


# ── TypedDict for dataset stats ───────────────────────────────────────────────

class DatasetStats(TypedDict):
    train_count: int
    test_count: int
    validation_count: int
    class_distribution: dict[str, int]


# ── Label helpers ─────────────────────────────────────────────────────────────

def _get_label_name(item: dict[str, Any], features: Any) -> str:
    """
    Extract canonical label ("NORMAL" or "PNEUMONIA") from a dataset item.
    Handles both "label" and "labels" column names, and both label orderings
    (hf-vision: 0=NORMAL, 1=PNEUMONIA; trpakov: 0=PNEUMONIA, 1=NORMAL).
    """
    raw = item.get("label", item.get("labels", 0))
    label_int = int(raw)

    try:
        name: str = features["label"].int2str(label_int)
        name = name.upper()
    except Exception:
        try:
            name = features["labels"].int2str(label_int).upper()
        except Exception:
            name = "PNEUMONIA" if label_int == 1 else "NORMAL"

    if any(token in name for token in ("PNEUMONIA", "BACTERIA", "VIRUS")):
        return "PNEUMONIA"
    return "NORMAL"


def _get_label_name_from_item(item: dict[str, Any]) -> str:
    """
    Lightweight label extractor for streaming items where features are unavailable.
    Falls back to raw integer heuristics when label names cannot be resolved.
    """
    raw = item.get("label", item.get("labels", 0))
    label_int = int(raw)

    # Try to read string name directly from the item value (streaming may expose it)
    label_str = str(raw).upper()
    if any(token in label_str for token in ("PNEUMONIA", "BACTERIA", "VIRUS")):
        return "PNEUMONIA"
    if "NORMAL" in label_str:
        return "NORMAL"

    # Raw int fallback: trpakov uses 0=NORMAL, 1=PNEUMONIA
    return "PNEUMONIA" if label_int == 1 else "NORMAL"


# ── Perceptual hash proxy ─────────────────────────────────────────────────────

def _image_hash(pil_image: Image.Image) -> int:
    """
    Fast perceptual hash proxy using image size + total pixel sum.
    No extra dependencies — uses only Pillow.  Good enough to catch
    exact or near-exact duplicates from the same Kaggle source.
    """
    img = pil_image.convert("RGB").resize((16, 16), Image.BILINEAR)
    pixel_sum = sum(img.tobytes())
    w, h = pil_image.size
    return hash((w, h, pixel_sum))


# ── Dataset loading with retry ────────────────────────────────────────────────

def _load_dataset_with_retry(dataset_name: str, **kwargs: Any) -> Any:
    retries = settings.DOWNLOAD_RETRIES
    delay = settings.DOWNLOAD_RETRY_DELAY
    last_exc: Exception = RuntimeError("Unknown error")
    for attempt in range(1, retries + 1):
        try:
            return load_dataset(dataset_name, **kwargs)
        except Exception as exc:
            last_exc = exc
            if attempt < retries:
                logger.warning(
                    "Dataset load attempt %d/%d failed: %s — retrying in %.0fs",
                    attempt, retries, exc, delay,
                )
                time.sleep(delay)
                delay *= 2
            else:
                logger.error("All %d dataset load attempts failed.", retries)
    raise last_exc


# ── Index collection (primary / non-streaming path) ──────────────────────────

def _collect_indices_by_class(
    dataset: Any,
) -> tuple[list[int], list[int]]:
    """Return (normal_indices, pneumonia_indices) for a dataset split."""
    normal: list[int] = []
    pneumonia: list[int] = []
    features = dataset.features
    for i, item in enumerate(dataset):
        if _get_label_name(item, features) == "NORMAL":
            normal.append(i)
        else:
            pneumonia.append(i)
    return normal, pneumonia


# ── Save helpers ──────────────────────────────────────────────────────────────

def _save_image_item(
    pil_image: Image.Image,
    label_name: str,
    gallery_index: int,
    cache_dir: str,
) -> dict[str, Any]:
    """Resize, save a single PIL image as JPEG and return its gallery metadata."""
    filename = f"{gallery_index:03d}_{label_name}.jpg"
    filepath = os.path.join(cache_dir, filename)
    if not os.path.exists(filepath):
        img_rgb = pil_image.convert("RGB")
        img_rgb.save(filepath, format="JPEG", quality=90)
    return {
        "id": f"gallery_{gallery_index:03d}",
        "url": f"/static/gallery/{filename}",
        "label": label_name,
        "index": gallery_index,
    }


def _sample_and_save(
    dataset: Any,
    indices: list[int],
    label_name: str,
    cache_dir: str,
    start_index: int,
    rng: random.Random,
    per_class: int,
    seen_hashes: set[int] | None = None,
) -> list[dict[str, Any]]:
    """
    Sample up to per_class items from a non-streaming dataset using indices,
    save as JPEGs, and return gallery metadata.  Skips images whose perceptual
    hash is already present in seen_hashes (deduplication).
    """
    selected = rng.sample(indices, min(per_class, len(indices)))
    gallery: list[dict[str, Any]] = []
    for offset, dataset_index in enumerate(selected):
        pil_image: Image.Image = dataset[dataset_index]["image"]
        if seen_hashes is not None:
            h = _image_hash(pil_image)
            if h in seen_hashes:
                logger.debug("Skipping duplicate image at dataset index %d", dataset_index)
                continue
            seen_hashes.add(h)
        gallery_index = start_index + len(gallery)
        gallery.append(
            _save_image_item(pil_image, label_name, gallery_index, cache_dir)
        )
    return gallery


def _sample_and_save_items(
    items: list[dict[str, Any]],
    label_name: str,
    cache_dir: str,
    start_index: int,
    rng: random.Random,
    per_class: int,
    seen_hashes: set[int] | None = None,
) -> list[dict[str, Any]]:
    """
    Sample up to per_class items from a pre-collected list of streaming dataset
    items, save as JPEGs, and return gallery metadata.
    Skips images whose perceptual hash is already present in seen_hashes.
    """
    selected = rng.sample(items, min(per_class, len(items)))
    gallery: list[dict[str, Any]] = []
    for item in selected:
        pil_image: Image.Image = item["image"]
        if seen_hashes is not None:
            h = _image_hash(pil_image)
            if h in seen_hashes:
                logger.debug("Skipping duplicate streaming image.")
                continue
            seen_hashes.add(h)
        gallery_index = start_index + len(gallery)
        gallery.append(
            _save_image_item(pil_image, label_name, gallery_index, cache_dir)
        )
    return gallery


# ── Supplemental streaming loader ─────────────────────────────────────────────

def _load_supplemental_streaming(
    per_class: int,
    seen_hashes: set[int],
    gallery: list[dict[str, Any]],
    cache_dir: str,
    rng: random.Random,
) -> list[dict[str, Any]]:
    """
    Load the supplemental dataset using streaming to limit memory usage.
    Collects 2 * per_class candidates per class, then randomly samples down
    to per_class.  Returns the new gallery entries added.

    Raises on failure so the caller can fall back to the non-streaming path.
    """
    kwargs: dict[str, Any] = {
        "split": settings.SUPPLEMENTAL_DATASET_SPLIT,
        "streaming": True,
    }
    if settings.SUPPLEMENTAL_DATASET_CONFIG:
        kwargs["name"] = settings.SUPPLEMENTAL_DATASET_CONFIG

    supp_ds = load_dataset(settings.SUPPLEMENTAL_DATASET, **kwargs)

    target = per_class * 2
    normal_candidates: list[dict[str, Any]] = []
    pneumonia_candidates: list[dict[str, Any]] = []

    for item in supp_ds:
        label = _get_label_name_from_item(item)
        if label == "NORMAL" and len(normal_candidates) < target:
            normal_candidates.append(item)
        elif label == "PNEUMONIA" and len(pneumonia_candidates) < target:
            pneumonia_candidates.append(item)
        if len(normal_candidates) >= target and len(pneumonia_candidates) >= target:
            break

    logger.info(
        "Supplemental stream: collected %d NORMAL and %d PNEUMONIA candidates.",
        len(normal_candidates),
        len(pneumonia_candidates),
    )

    new_entries: list[dict[str, Any]] = []
    new_entries += _sample_and_save_items(
        normal_candidates, "NORMAL", cache_dir,
        start_index=len(gallery) + len(new_entries),
        rng=rng, per_class=per_class, seen_hashes=seen_hashes,
    )
    new_entries += _sample_and_save_items(
        pneumonia_candidates, "PNEUMONIA", cache_dir,
        start_index=len(gallery) + len(new_entries),
        rng=rng, per_class=per_class, seen_hashes=seen_hashes,
    )
    return new_entries


def _load_supplemental_fallback(
    per_class: int,
    seen_hashes: set[int],
    gallery: list[dict[str, Any]],
    cache_dir: str,
    rng: random.Random,
) -> list[dict[str, Any]]:
    """
    Non-streaming fallback: loads the full supplemental split into memory,
    collects indices by class, then samples.
    """
    kwargs: dict[str, Any] = {"split": settings.SUPPLEMENTAL_DATASET_SPLIT}
    if settings.SUPPLEMENTAL_DATASET_CONFIG:
        kwargs["name"] = settings.SUPPLEMENTAL_DATASET_CONFIG

    supp_ds = _load_dataset_with_retry(settings.SUPPLEMENTAL_DATASET, **kwargs)
    s_normal, s_pneumonia = _collect_indices_by_class(supp_ds)

    new_entries: list[dict[str, Any]] = []
    new_entries += _sample_and_save(
        supp_ds, s_normal, "NORMAL", cache_dir,
        start_index=len(gallery) + len(new_entries),
        rng=rng, per_class=per_class, seen_hashes=seen_hashes,
    )
    new_entries += _sample_and_save(
        supp_ds, s_pneumonia, "PNEUMONIA", cache_dir,
        start_index=len(gallery) + len(new_entries),
        rng=rng, per_class=per_class, seen_hashes=seen_hashes,
    )
    return new_entries


# ── Public API ────────────────────────────────────────────────────────────────

def load_and_cache_gallery(cache_dir: str, per_class: int) -> list[dict[str, Any]]:
    """
    Build a gallery by sampling per_class images per class from both the primary
    dataset (hf-vision/chest-xray-pneumonia) and the supplemental dataset
    (trpakov/chest-xray-classification). Falls back to primary-only if the
    supplemental dataset is unavailable.

    Deduplication is applied between the two sources using a perceptual hash
    proxy (image size + pixel sum) to avoid near-identical images from the
    shared Kaggle origin.
    """
    global _gallery_images, _dataset_stats

    os.makedirs(cache_dir, exist_ok=True)
    rng = random.Random(42)
    gallery: list[dict[str, Any]] = []

    # Track hashes of all images already added to detect cross-dataset duplicates
    seen_hashes: set[int] = set()

    # ── Primary dataset ───────────────────────────────────────────────────────
    t0 = time.monotonic()
    logger.info("Loading primary dataset: %s (test split)...", settings.DATASET_NAME)
    primary_ds = _load_dataset_with_retry(settings.DATASET_NAME, split="test")
    p_normal, p_pneumonia = _collect_indices_by_class(primary_ds)

    gallery += _sample_and_save(
        primary_ds, p_normal, "NORMAL", cache_dir,
        start_index=0, rng=rng, per_class=per_class, seen_hashes=seen_hashes,
    )
    gallery += _sample_and_save(
        primary_ds, p_pneumonia, "PNEUMONIA", cache_dir,
        start_index=len(gallery), rng=rng, per_class=per_class, seen_hashes=seen_hashes,
    )
    logger.info(
        "Primary dataset loaded in %.1fs — %d gallery images cached.",
        time.monotonic() - t0,
        len(gallery),
    )

    # ── Supplemental dataset ──────────────────────────────────────────────────
    if settings.SUPPLEMENTAL_DATASET:
        t1 = time.monotonic()
        logger.info(
            "Loading supplemental dataset: %s (%s split) via streaming...",
            settings.SUPPLEMENTAL_DATASET,
            settings.SUPPLEMENTAL_DATASET_SPLIT,
        )
        before = len(gallery)
        try:
            new_entries = _load_supplemental_streaming(
                per_class, seen_hashes, gallery, cache_dir, rng
            )
            gallery += new_entries
            logger.info(
                "Supplemental dataset (streaming) loaded in %.1fs — %d additional images cached.",
                time.monotonic() - t1,
                len(gallery) - before,
            )
        except Exception as stream_exc:
            logger.warning(
                "Streaming load failed (%s) — falling back to full load.", stream_exc
            )
            t_fallback = time.monotonic()
            try:
                new_entries = _load_supplemental_fallback(
                    per_class, seen_hashes, gallery, cache_dir, rng
                )
                gallery += new_entries
                logger.info(
                    "Supplemental dataset (fallback) loaded in %.1fs — %d additional images cached.",
                    time.monotonic() - t_fallback,
                    len(gallery) - before,
                )
            except Exception as exc:
                logger.warning(
                    "Supplemental dataset unavailable — gallery uses primary only: %s", exc
                )

    _gallery_images = gallery
    logger.info("Gallery build complete: %d total images.", len(gallery))

    # ── Dataset stats (collected after gallery is ready) ─────────────────────
    # Run stats synchronously but after the gallery is already stored so the
    # API is unblocked as soon as this function returns.  Failures are
    # non-fatal and logged as warnings.
    t_stats = time.monotonic()
    logger.info("Collecting dataset stats (primary splits)...")
    stats_counts: dict[str, int] = {
        "train_count": 0,
        "test_count": 0,
        "validation_count": 0,
    }
    class_dist: dict[str, int] = {"NORMAL": 0, "PNEUMONIA": 0}

    for split_name, count_key in [
        ("train", "train_count"),
        ("test", "test_count"),
        ("validation", "validation_count"),
    ]:
        try:
            split_ds = _load_dataset_with_retry(settings.DATASET_NAME, split=split_name)
            stats_counts[count_key] = len(split_ds)
            if split_name == "train":
                for item in split_ds:
                    lname = _get_label_name(item, split_ds.features)
                    class_dist[lname] += 1
        except Exception as e:
            logger.warning("Could not load split '%s' for stats: %s", split_name, e)

    _dataset_stats = DatasetStats(
        train_count=stats_counts["train_count"],
        test_count=stats_counts["test_count"],
        validation_count=stats_counts["validation_count"],
        class_distribution=class_dist,
    )
    logger.info("Dataset stats collected in %.1fs.", time.monotonic() - t_stats)

    return gallery


def get_gallery_images() -> list[dict[str, Any]]:
    return _gallery_images


def get_dataset_stats() -> dict[str, Any]:
    return dict(_dataset_stats)
