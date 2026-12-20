from collections.abc import Callable
from pathlib import Path

import pytest

from boxbench.boxes.geometry import Box
from boxbench.datasets.loading import load_dataset
from boxbench.datasets.yolo import label_path_for, load_yolo
from boxbench.errors import DatasetError, UsageError


def make_folder_dataset(root: Path, write_image: Callable[..., Path]) -> Path:
    write_image(root / "images" / "one.png", 100, 50)
    write_image(root / "images" / "two.png", 100, 50)
    write_image(root / "images" / "three.png", 100, 50)
    (root / "classes.txt").write_text("cat\ndog\n\n", encoding="utf-8")
    (root / "labels").mkdir()
    (root / "labels" / "one.txt").write_text(
        "0 0.5 0.5 0.2 0.4\n1 0.95 0.5 0.2 0.2\n\n", encoding="utf-8"
    )
    (root / "labels" / "two.txt").write_text(
        "0 0.5 0.5 0.2 0.4 0.1 0.1\n7 0.5 0.5 0.1 0.1\nx 0.5 0.5 0.1 0.1\n1 0.5 0.5 0 0.1\n",
        encoding="utf-8",
    )
    return root


def test_loads_folder_with_classes_file(tmp_path: Path, write_image: Callable[..., Path]) -> None:
    dataset = load_yolo(make_folder_dataset(tmp_path, write_image))
    assert dataset.label_format == "yolo"
    assert dataset.class_names == ("cat", "dog")
    assert [image.image_id for image in dataset.images] == ["one", "three", "two"]
    one = dataset.images[0]
    assert one.labels[0].class_name == "cat"
    assert one.labels[0].box.x_min == pytest.approx(40)
    assert one.labels[0].box.y_min == pytest.approx(15)
    assert one.labels[0].box.x_max == pytest.approx(60)
    assert one.labels[0].box.y_max == pytest.approx(35)
    assert one.labels[1].box.as_list() == pytest.approx([85, 20, 100, 30])
    assert dataset.issues.clipped_boxes == 1
    assert dataset.issues.rejected_lines == 3
    assert dataset.issues.rejected_boxes == 1
    assert dataset.issues.missing_label_files == ["three"]
    assert dataset.images[1].labels == ()


def test_loads_dataset_yaml_with_mapping_names(
    tmp_path: Path, write_image: Callable[..., Path]
) -> None:
    write_image(tmp_path / "data" / "images" / "val" / "a.jpg", 40, 40)
    write_image(tmp_path / "data" / "images" / "train" / "b.jpg", 40, 40)
    labels = tmp_path / "data" / "labels" / "val"
    labels.mkdir(parents=True)
    (labels / "a.txt").write_text("1 0.5 0.5 0.5 0.5\n", encoding="utf-8")
    yaml_path = tmp_path / "data.yaml"
    yaml_path.write_text(
        "path: data\ntrain: images/train\nval: [images/val]\nnames:\n  0: cat\n  1: dog\n",
        encoding="utf-8",
    )
    dataset = load_dataset(yaml_path, None, None)
    assert dataset.class_names == ("cat", "dog")
    assert [image.image_id for image in dataset.images] == [
        "data/images/train/b",
        "data/images/val/a",
    ]
    assert dataset.images[1].labels[0].class_name == "dog"
    assert dataset.images[1].labels[0].box == Box(10, 10, 30, 30)


def test_label_path_replaces_last_images_folder() -> None:
    path = Path("root") / "images" / "x" / "images" / "a.jpg"
    assert label_path_for(path) == Path("root") / "images" / "x" / "labels" / "a.txt"
    assert label_path_for(Path("flat") / "a.png") == Path("flat") / "a.txt"


def test_image_folder_override_for_folder_dataset(
    tmp_path: Path, write_image: Callable[..., Path]
) -> None:
    root = make_folder_dataset(tmp_path / "set", write_image)
    other = tmp_path / "other"
    write_image(other / "one.png", 100, 50)
    dataset = load_dataset(root, other, "yolo")
    assert [image.image_id for image in dataset.images] == ["one"]
    assert len(dataset.images[0].labels) == 2


def test_folder_without_classes_file_is_an_error(tmp_path: Path) -> None:
    with pytest.raises(DatasetError, match=r"classes\.txt"):
        load_yolo(tmp_path)


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("names: [a]\n", "lists no image folders"),
        ("val: images\n", "must be a mapping with 'names'"),
        ("val: images\nnames: 3\n", "must be a list or a mapping"),
        ("val: images\nnames:\n  a: cat\n", "keys must be integers"),
        ("val: images\nnames:\n  1: cat\n", "numbered from 0"),
        ("val: [unclosed\n", "cannot read YOLO dataset"),
    ],
)
def test_invalid_dataset_yaml_is_an_error(tmp_path: Path, text: str, message: str) -> None:
    path = tmp_path / "data.yaml"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(DatasetError, match=message):
        load_yolo(path)


def test_missing_image_override_folder_is_a_usage_error(tmp_path: Path) -> None:
    with pytest.raises(UsageError, match="image folder not found"):
        load_dataset(tmp_path, tmp_path / "absent", "yolo")
