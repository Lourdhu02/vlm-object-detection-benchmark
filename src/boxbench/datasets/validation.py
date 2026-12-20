from pathlib import Path

from boxbench.boxes.conversion import from_xywh_pixels
from boxbench.boxes.geometry import Box, ImageSize, fit_to_image
from boxbench.datasets.image_files import read_image_info
from boxbench.datasets.model import (
    Dataset,
    DatasetIssues,
    ImageRecord,
    LabelBox,
    image_sort_key,
)
from boxbench.errors import DatasetError, UsageError


def checked_label(
    class_name: str,
    box: Box,
    size: ImageSize,
    issues: DatasetIssues,
    crowd: bool = False,
) -> LabelBox | None:
    fitted = fit_to_image(box, size)
    if fitted.clipped:
        issues.clipped_boxes += 1
    if fitted.box is None:
        issues.rejected_boxes += 1
        return None
    return LabelBox(class_name, fitted.box, crowd)


def checked_coco_label(
    class_name: str, bbox: list[float], size: ImageSize, issues: DatasetIssues, crowd: bool
) -> LabelBox | None:
    return checked_label(class_name, from_xywh_pixels(bbox), size, issues, crowd)


def inspect_image(
    image_id: str,
    path: Path,
    issues: DatasetIssues,
    declared_size: ImageSize | None = None,
) -> ImageSize | None:
    info = read_image_info(path)
    if info is None:
        issues.unreadable_images.append(image_id)
        return None
    if declared_size is not None and declared_size != info.size:
        issues.size_mismatches.append(image_id)
    if info.orientation not in (None, 1):
        issues.exif_orientation.append(image_id)
    return info.size


def detect_format(labels: Path) -> str:
    if labels.is_dir() or labels.suffix.lower() in (".yaml", ".yml"):
        return "yolo"
    if labels.suffix.lower() == ".json":
        return "coco"
    raise UsageError(f"cannot tell the label format of {labels}; pass --format coco or yolo")


def require_usable(dataset: Dataset) -> None:
    if not dataset.images:
        raise DatasetError(f"no readable images found for {dataset.label_path}")
    if dataset.scored_box_count == 0:
        raise DatasetError(f"no valid label boxes found in {dataset.label_path}")


def sorted_records(records: list[ImageRecord]) -> tuple[ImageRecord, ...]:
    return tuple(sorted(records, key=lambda record: image_sort_key(record.image_id)))
