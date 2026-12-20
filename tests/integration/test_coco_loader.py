import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from boxbench.boxes.geometry import Box
from boxbench.datasets.coco import load_coco
from boxbench.datasets.loading import load_dataset
from boxbench.datasets.validation import detect_format, require_usable
from boxbench.errors import DatasetError, UsageError


def write_coco(tmp_path: Path, data: dict[str, Any]) -> Path:
    path = tmp_path / "instances.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def base_coco() -> dict[str, Any]:
    return {
        "images": [
            {"id": 2, "file_name": "b.png", "width": 64, "height": 48},
            {"id": 1, "file_name": "a.png", "width": 64, "height": 48},
        ],
        "annotations": [
            {"id": 1, "image_id": 1, "category_id": 7, "bbox": [10, 10, 20, 10], "iscrowd": 0},
            {"id": 2, "image_id": 1, "category_id": 3, "bbox": [50, 40, 30, 30], "iscrowd": 0},
            {"id": 3, "image_id": 2, "category_id": 3, "bbox": [5, 5, 0, 10], "iscrowd": 0},
            {"id": 4, "image_id": 2, "category_id": 3, "bbox": [1, 1, 10, 10], "iscrowd": 1},
            {"id": 5, "image_id": 2, "category_id": 99, "bbox": [1, 1, 10, 10]},
            {"id": 6, "image_id": 2, "category_id": 3, "bbox": [1, 1, "x", 10]},
        ],
        "categories": [{"id": 7, "name": "dog"}, {"id": 3, "name": "cat"}],
    }


def test_loads_boxes_in_internal_format_and_counts_problems(
    tmp_path: Path, write_image: Callable[..., Path]
) -> None:
    write_image(tmp_path / "images" / "a.png", 64, 48)
    write_image(tmp_path / "images" / "b.png", 64, 48)
    dataset = load_coco(write_coco(tmp_path, base_coco()), tmp_path / "images")
    assert dataset.label_format == "coco"
    assert dataset.class_names == ("cat", "dog")
    assert [image.image_id for image in dataset.images] == ["1", "2"]
    first = dataset.images[0]
    assert first.labels[0].class_name == "dog"
    assert first.labels[0].box == Box(10, 10, 30, 20)
    assert first.labels[1].box == Box(50, 40, 64, 48)
    second = dataset.images[1]
    assert len(second.labels) == 1
    assert second.labels[0].crowd
    assert dataset.issues.clipped_boxes == 1
    assert dataset.issues.rejected_boxes == 2
    assert dataset.issues.unknown_categories == 1
    assert dataset.box_count == 3
    assert dataset.scored_box_count == 2
    assert len(dataset.fingerprint) == 64
    require_usable(dataset)


def test_file_size_wins_over_declared_size(
    tmp_path: Path, write_image: Callable[..., Path]
) -> None:
    write_image(tmp_path / "images" / "a.png", 100, 80)
    data = {
        "images": [{"id": 1, "file_name": "a.png", "width": 64, "height": 48}],
        "annotations": [{"image_id": 1, "category_id": 1, "bbox": [60, 40, 30, 30]}],
        "categories": [{"id": 1, "name": "cat"}],
    }
    dataset = load_coco(write_coco(tmp_path, data), tmp_path / "images")
    assert dataset.images[0].size.width == 100
    assert dataset.issues.size_mismatches == ["1"]
    assert dataset.issues.clipped_boxes == 0


def test_lists_missing_unreadable_and_rotated_images(
    tmp_path: Path, write_image: Callable[..., Path]
) -> None:
    write_image(tmp_path / "images" / "rotated.jpg", 20, 20, orientation=6)
    (tmp_path / "images" / "broken.png").write_bytes(b"not an image")
    data = {
        "images": [
            {"id": 1, "file_name": "rotated.jpg"},
            {"id": 2, "file_name": "absent.png"},
            {"id": 3, "file_name": "broken.png"},
        ],
        "annotations": [],
        "categories": [{"id": 1, "name": "cat"}],
    }
    dataset = load_coco(write_coco(tmp_path, data), tmp_path / "images")
    assert dataset.issues.exif_orientation == ["1"]
    assert dataset.issues.missing_images == ["2"]
    assert dataset.issues.unreadable_images == ["3"]
    warnings = " ".join(dataset.issues.warnings())
    assert "EXIF orientation" in warnings
    assert "not found" in warnings
    with pytest.raises(DatasetError, match="no valid label boxes"):
        require_usable(dataset)


def test_unreadable_json_is_a_dataset_error(tmp_path: Path) -> None:
    path = tmp_path / "bad.json"
    path.write_text("{", encoding="utf-8")
    with pytest.raises(DatasetError, match="cannot read COCO labels"):
        load_coco(path, tmp_path)


@pytest.mark.parametrize(
    "data",
    [
        [],
        {"images": "x"},
        {"images": [{"file_name": "a.png"}], "categories": []},
    ],
)
def test_malformed_coco_is_a_dataset_error(tmp_path: Path, data: Any) -> None:
    with pytest.raises(DatasetError):
        load_coco(write_coco(tmp_path, data), tmp_path)


def test_no_images_is_a_dataset_error(tmp_path: Path) -> None:
    data: dict[str, Any] = {"images": [], "annotations": [], "categories": []}
    dataset = load_coco(write_coco(tmp_path, data), tmp_path)
    with pytest.raises(DatasetError, match="no readable images"):
        require_usable(dataset)


def test_detects_format_from_path(tmp_path: Path) -> None:
    assert detect_format(tmp_path / "a.json") == "coco"
    assert detect_format(tmp_path / "data.yaml") == "yolo"
    assert detect_format(tmp_path) == "yolo"
    with pytest.raises(UsageError, match="cannot tell the label format"):
        detect_format(tmp_path / "labels.csv")


def test_load_dataset_checks_paths(tmp_path: Path) -> None:
    labels = write_coco(tmp_path, {"images": [], "annotations": [], "categories": []})
    with pytest.raises(UsageError, match="labels not found"):
        load_dataset(tmp_path / "absent.json", tmp_path, None)
    with pytest.raises(UsageError, match="--images is required"):
        load_dataset(labels, None, None)
    with pytest.raises(UsageError, match="image folder not found"):
        load_dataset(labels, tmp_path / "absent", "coco")
    with pytest.raises(UsageError, match="unknown label format"):
        load_dataset(labels, tmp_path, "voc")
    assert load_dataset(labels, tmp_path, None).label_format == "coco"
