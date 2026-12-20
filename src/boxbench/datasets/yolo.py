from collections.abc import Mapping
from pathlib import Path
from typing import Any

import yaml

from boxbench.boxes.conversion import from_cxcywh_unit
from boxbench.boxes.geometry import ImageSize
from boxbench.datasets.fingerprint import dataset_fingerprint
from boxbench.datasets.model import IMAGE_SUFFIXES, Dataset, DatasetIssues, ImageRecord, LabelBox
from boxbench.datasets.validation import checked_label, inspect_image, sorted_records
from boxbench.errors import DatasetError

SPLIT_KEYS = ("train", "val", "test")


def _class_names_from_yaml(names: Any, path: Path) -> tuple[str, ...]:
    if isinstance(names, list):
        return tuple(str(name) for name in names)
    if isinstance(names, Mapping):
        try:
            indexed = {int(key): str(value) for key, value in names.items()}
        except (TypeError, ValueError) as error:
            raise DatasetError(f"YOLO dataset {path}: 'names' keys must be integers") from error
        if sorted(indexed) != list(range(len(indexed))):
            raise DatasetError(f"YOLO dataset {path}: 'names' must be numbered from 0")
        return tuple(indexed[index] for index in range(len(indexed)))
    raise DatasetError(f"YOLO dataset {path}: 'names' must be a list or a mapping")


def _image_files(folder: Path) -> list[Path]:
    if not folder.is_dir():
        return []
    return sorted(
        path
        for path in folder.rglob("*")
        if path.is_file() and path.suffix.lower() in IMAGE_SUFFIXES
    )


def label_path_for(image_path: Path) -> Path:
    parts = list(image_path.parts)
    for index in range(len(parts) - 2, -1, -1):
        if parts[index] == "images":
            parts[index] = "labels"
            return Path(*parts).with_suffix(".txt")
    return image_path.with_suffix(".txt")


def _read_yaml_dataset(path: Path) -> tuple[tuple[str, ...], list[Path], list[Path]]:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as error:
        raise DatasetError(f"cannot read YOLO dataset {path}: {error}") from error
    if not isinstance(data, Mapping) or "names" not in data:
        raise DatasetError(f"YOLO dataset {path} must be a mapping with 'names'")
    class_names = _class_names_from_yaml(data["names"], path)
    root = path.parent / str(data.get("path") or ".")
    folders: list[Path] = []
    for key in SPLIT_KEYS:
        value = data.get(key)
        entries = value if isinstance(value, list) else [value] if value else []
        folders.extend(root / str(entry) for entry in entries)
    if not folders:
        raise DatasetError(f"YOLO dataset {path} lists no image folders under train, val or test")
    images = sorted({image for folder in folders for image in _image_files(folder)})
    return class_names, images, [path]


def _read_folder_dataset(root: Path) -> tuple[tuple[str, ...], list[Path], list[Path]]:
    classes_file = root / "classes.txt"
    if not classes_file.is_file():
        raise DatasetError(f"YOLO folder {root} needs a classes.txt file")
    try:
        lines = classes_file.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as error:
        raise DatasetError(f"cannot read {classes_file}: {error}") from error
    class_names = tuple(line.strip() for line in lines if line.strip())
    return class_names, _image_files(root / "images"), [classes_file]


def _parse_label_file(
    path: Path,
    class_names: tuple[str, ...],
    record_size: ImageSize,
    issues: DatasetIssues,
) -> list[LabelBox]:
    labels: list[LabelBox] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        fields = line.split()
        if not fields:
            continue
        if len(fields) != 5:
            issues.rejected_lines += 1
            continue
        try:
            class_index = int(fields[0])
            values = [float(field) for field in fields[1:]]
        except ValueError:
            issues.rejected_lines += 1
            continue
        if not 0 <= class_index < len(class_names):
            issues.rejected_lines += 1
            continue
        label = checked_label(
            class_names[class_index], from_cxcywh_unit(values, record_size), record_size, issues
        )
        if label is not None:
            labels.append(label)
    return labels


def load_yolo(labels: Path, images_dir: Path | None = None) -> Dataset:
    if labels.is_dir():
        root = labels
        class_names, image_paths, label_sources = _read_folder_dataset(root)
        if images_dir is not None:
            image_paths = _image_files(images_dir)
        image_root = images_dir or root / "images"
    else:
        class_names, image_paths, label_sources = _read_yaml_dataset(labels)
        image_root = labels.parent
    issues = DatasetIssues()
    records: list[ImageRecord] = []
    label_files: list[Path] = list(label_sources)
    found_images: list[tuple[str, Path]] = []
    for image_path in image_paths:
        try:
            image_id = image_path.relative_to(image_root).with_suffix("").as_posix()
        except ValueError:
            image_id = image_path.with_suffix("").as_posix()
        size = inspect_image(image_id, image_path, issues)
        if size is None:
            continue
        found_images.append((image_id + image_path.suffix, image_path))
        label_file = label_path_for(image_path)
        if not label_file.is_file() and labels.is_dir():
            relative = image_path.relative_to(image_root).with_suffix(".txt")
            label_file = labels / "labels" / relative
        if not label_file.is_file():
            issues.missing_label_files.append(image_id)
            records.append(ImageRecord(image_id, image_path, size, ()))
            continue
        label_files.append(label_file)
        try:
            image_labels = _parse_label_file(label_file, class_names, size, issues)
        except (OSError, UnicodeDecodeError) as error:
            raise DatasetError(f"cannot read YOLO label file {label_file}: {error}") from error
        records.append(ImageRecord(image_id, image_path, size, tuple(image_labels)))
    return Dataset(
        label_format="yolo",
        label_path=labels,
        class_names=class_names,
        images=sorted_records(records),
        issues=issues,
        fingerprint=dataset_fingerprint(label_files, found_images),
    )
