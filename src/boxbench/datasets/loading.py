from pathlib import Path

from boxbench.datasets.coco import load_coco
from boxbench.datasets.model import Dataset
from boxbench.datasets.validation import detect_format
from boxbench.datasets.yolo import load_yolo
from boxbench.errors import UsageError


def load_dataset(labels: Path, images: Path | None, label_format: str | None) -> Dataset:
    if not labels.exists():
        raise UsageError(f"labels not found: {labels}")
    chosen = label_format or detect_format(labels)
    if chosen == "coco":
        if images is None:
            raise UsageError("--images is required for COCO labels")
        if not images.is_dir():
            raise UsageError(f"image folder not found: {images}")
        return load_coco(labels, images)
    if chosen == "yolo":
        if images is not None and not images.is_dir():
            raise UsageError(f"image folder not found: {images}")
        return load_yolo(labels, images)
    raise UsageError(f"unknown label format '{chosen}'; use coco or yolo")
