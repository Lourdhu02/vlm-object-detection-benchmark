import math
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ImageSize:
    width: int
    height: int

    def as_list(self) -> list[int]:
        return [self.width, self.height]


@dataclass(frozen=True, slots=True)
class Box:
    x_min: float
    y_min: float
    x_max: float
    y_max: float

    @property
    def width(self) -> float:
        return self.x_max - self.x_min

    @property
    def height(self) -> float:
        return self.y_max - self.y_min

    @property
    def area(self) -> float:
        return max(0.0, self.width) * max(0.0, self.height)

    @property
    def centre(self) -> tuple[float, float]:
        return ((self.x_min + self.x_max) / 2, (self.y_min + self.y_max) / 2)

    def is_finite(self) -> bool:
        return all(math.isfinite(value) for value in self.as_list())

    def as_list(self) -> list[float]:
        return [self.x_min, self.y_min, self.x_max, self.y_max]

    def scaled(self, x_factor: float, y_factor: float) -> "Box":
        return Box(
            self.x_min * x_factor,
            self.y_min * y_factor,
            self.x_max * x_factor,
            self.y_max * y_factor,
        )


def intersection_area(first: Box, second: Box) -> float:
    overlap_width = min(first.x_max, second.x_max) - max(first.x_min, second.x_min)
    overlap_height = min(first.y_max, second.y_max) - max(first.y_min, second.y_min)
    if overlap_width <= 0 or overlap_height <= 0:
        return 0.0
    return overlap_width * overlap_height


def iou(first: Box, second: Box) -> float:
    overlap = intersection_area(first, second)
    union = first.area + second.area - overlap
    if union <= 0:
        return 0.0
    return overlap / union


def overlap_of_prediction(prediction: Box, region: Box) -> float:
    if prediction.area <= 0:
        return 0.0
    return intersection_area(prediction, region) / prediction.area


@dataclass(frozen=True, slots=True)
class FittedBox:
    box: Box | None
    clipped: bool

    @property
    def rejected(self) -> bool:
        return self.box is None


def fit_to_image(box: Box, size: ImageSize) -> FittedBox:
    if not box.is_finite() or box.x_max <= box.x_min or box.y_max <= box.y_min:
        return FittedBox(None, clipped=False)
    clipped_box = Box(
        min(max(box.x_min, 0.0), float(size.width)),
        min(max(box.y_min, 0.0), float(size.height)),
        min(max(box.x_max, 0.0), float(size.width)),
        min(max(box.y_max, 0.0), float(size.height)),
    )
    was_clipped = clipped_box != box
    if clipped_box.width <= 0 or clipped_box.height <= 0:
        return FittedBox(None, clipped=was_clipped)
    return FittedBox(clipped_box, clipped=was_clipped)
