from dataclasses import dataclass, field
from pathlib import Path

from boxbench.boxes.geometry import Box, ImageSize

IMAGE_SUFFIXES = (".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff")


@dataclass(frozen=True)
class LabelBox:
    class_name: str
    box: Box
    crowd: bool = False


@dataclass(frozen=True)
class ImageRecord:
    image_id: str
    path: Path
    size: ImageSize
    labels: tuple[LabelBox, ...]


@dataclass
class DatasetIssues:
    clipped_boxes: int = 0
    rejected_boxes: int = 0
    rejected_lines: int = 0
    unknown_categories: int = 0
    missing_images: list[str] = field(default_factory=list)
    unreadable_images: list[str] = field(default_factory=list)
    missing_label_files: list[str] = field(default_factory=list)
    size_mismatches: list[str] = field(default_factory=list)
    exif_orientation: list[str] = field(default_factory=list)

    def warnings(self) -> list[str]:
        messages: list[str] = []
        if self.clipped_boxes:
            messages.append(f"{self.clipped_boxes} label boxes were clipped to the image")
        if self.rejected_boxes:
            messages.append(f"{self.rejected_boxes} label boxes had zero or negative area")
        if self.rejected_lines:
            messages.append(f"{self.rejected_lines} YOLO label lines were not 5-value boxes")
        if self.unknown_categories:
            messages.append(f"{self.unknown_categories} annotations used an unknown category")
        listed = (
            ("images listed in the labels were not found", self.missing_images),
            ("images could not be read", self.unreadable_images),
            ("images have no label file and are treated as empty", self.missing_label_files),
            (
                "images differ in size from their labels; the file size was used",
                self.size_mismatches,
            ),
            ("images carry an EXIF orientation other than 1", self.exif_orientation),
        )
        for description, items in listed:
            if items:
                shown = ", ".join(items[:10])
                more = f" and {len(items) - 10} more" if len(items) > 10 else ""
                messages.append(f"{len(items)} {description}: {shown}{more}")
        return messages


@dataclass(frozen=True)
class Dataset:
    label_format: str
    label_path: Path
    class_names: tuple[str, ...]
    images: tuple[ImageRecord, ...]
    issues: DatasetIssues
    fingerprint: str

    @property
    def box_count(self) -> int:
        return sum(len(image.labels) for image in self.images)

    @property
    def scored_box_count(self) -> int:
        return sum(1 for image in self.images for label in image.labels if not label.crowd)

    def by_id(self) -> dict[str, ImageRecord]:
        return {image.image_id: image for image in self.images}


def image_sort_key(image_id: str) -> tuple[int, int, str]:
    if image_id.isdigit():
        return (0, int(image_id), "")
    return (1, 0, image_id)
