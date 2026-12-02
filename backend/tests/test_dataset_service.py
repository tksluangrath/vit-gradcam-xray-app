import os
import random
import sys

from datasets import ClassLabel  # type: ignore[import-untyped]
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from services.dataset_service import _sample_into_gallery  # noqa: E402


class _FakeDataset(list):
    features = {"label": ClassLabel(names=["NORMAL", "PNEUMONIA"])}


def test_sample_into_gallery_balances_classes_and_skips_duplicates(tmp_path):
    ds = _FakeDataset(
        [{"label": i % 2, "image": Image.new("RGB", (32, 32), (i * 10, 0, 0))} for i in range(10)]
    )
    gallery: list = []
    seen: set = set()
    _sample_into_gallery(ds, gallery, 2, str(tmp_path), random.Random(0), seen)
    assert [g["label"] for g in gallery] == ["NORMAL", "NORMAL", "PNEUMONIA", "PNEUMONIA"]
    assert [g["index"] for g in gallery] == [0, 1, 2, 3]
    assert all((tmp_path / os.path.basename(g["url"])).exists() for g in gallery)

    # Same images again: all are duplicates, nothing is added.
    _sample_into_gallery(ds, gallery, 5, str(tmp_path), random.Random(0), seen)
    assert len(gallery) == 4 + 6  # 6 images not picked the first time
