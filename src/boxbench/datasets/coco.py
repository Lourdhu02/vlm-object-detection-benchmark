import json
from collections import defaultdict
from pathlib import Path
from typing import Any, TypeGuard

from boxbench.boxes.geometry import ImageSize
from boxbench.datasets.fingerprint import dataset_fingerprint
from boxbench.datasets.model import Dataset, DatasetIssues, ImageRecord, LabelBox
from boxbench.datasets.validation import checked_coco_label, inspect_image, sorted_records
from boxbench.errors import DatasetError


def _read_json(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise DatasetError(f"cannot read COCO labels {path}: {error}") from error
    if not isinstance(data, dict):
        raise DatasetError(f"COCO labels {path} must be a JSON object")
    return data


def _list_field(data: dict[str, Any], key: str, path: Path) -> list[dict[str, Any]]:
    value = data.get(key, [])
    if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
        raise DatasetError(f"COCO labels {path}: '{key}' must be a list of objects")
    return value


def _valid_bbox(value: Any) -> TypeGuard[list[float]]:
    return (
        isinstance(value, list)
        and len(value) == 4
        and all(isinstance(item, int | float) and not isinstance(item, bool) for item in value)
    )


def load_coco(labels_path: Path, images_dir: Path) -> Dataset:
    data = _read_json(labels_path)
    categories = _list_field(data, "categories", labels_path)
    try:
        category_names = {
            category["id"]: str(category["name"])
            for category in sorted(categories, key=lambda item: item["id"])
        }
        images = _list_field(data, "images", labels_path)
        image_entries = [
            (str(entry["id"]), str(entry["file_name"]), entry.get("width"), entry.get("height"))
            for entry in images
        ]
    except (KeyError, TypeError) as error:
        raise DatasetError(f"COCO labels {labels_path}: missing field {error}") from error
    annotations_by_image: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for annotation in _list_field(data, "annotations", labels_path):
        annotations_by_image[str(annotation.get("image_id"))].append(annotation)

    issues = DatasetIssues()
    records: list[ImageRecord] = []
    found_images: list[tuple[str, Path]] = []
    for image_id, file_name, declared_width, declared_height in image_entries:
        path = images_dir / file_name
        if not path.is_file():
            issues.missing_images.append(image_id)
            continue
        declared = (
            ImageSize(int(declared_width), int(declared_height))
            if isinstance(declared_width, int) and isinstance(declared_height, int)
            else None
        )
        size = inspect_image(image_id, path, issues, declared)
        if size is None:
            continue
        found_images.append((file_name, path))
        labels: list[LabelBox] = []
        for annotation in annotations_by_image.get(image_id, []):
            class_name = category_names.get(annotation.get("category_id"))
            bbox = annotation.get("bbox")
            if class_name is None:
                issues.unknown_categories += 1
                continue
            if not _valid_bbox(bbox):
                issues.rejected_boxes += 1
                continue
            crowd = bool(annotation.get("iscrowd", 0))
            label = checked_coco_label(class_name, bbox, size, issues, crowd)
            if label is not None:
                labels.append(label)
        records.append(ImageRecord(image_id, path, size, tuple(labels)))

    class_names = tuple(dict.fromkeys(category_names.values()))
    return Dataset(
        label_format="coco",
        label_path=labels_path,
        class_names=class_names,
        images=sorted_records(records),
        issues=issues,
        fingerprint=dataset_fingerprint([labels_path], found_images),
    )
