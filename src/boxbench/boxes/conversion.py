from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum

from boxbench.boxes.geometry import Box, ImageSize


class CoordinateOrder(StrEnum):
    XYXY = "xyxy"
    YXYX = "yxyx"
    CXCYWH = "cxcywh"


class CoordinateScale(StrEnum):
    PIXELS = "pixels"
    UNIT = "unit"
    PER_MILLE = "per_mille"


class ReferenceFrame(StrEnum):
    ORIGINAL = "original"
    SENT = "sent"


@dataclass(frozen=True, slots=True)
class Convention:
    order: CoordinateOrder
    scale: CoordinateScale
    frame: ReferenceFrame

    @property
    def label(self) -> str:
        return f"{self.order.value}/{self.scale.value}/{self.frame.value}"


def corners_from_order(values: Sequence[float], order: CoordinateOrder) -> Box:
    if len(values) != 4:
        raise ValueError(f"expected 4 coordinates, got {len(values)}")
    first, second, third, fourth = (float(value) for value in values)
    if order is CoordinateOrder.XYXY:
        return Box(first, second, third, fourth)
    if order is CoordinateOrder.YXYX:
        return Box(second, first, fourth, third)
    half_width = third / 2
    half_height = fourth / 2
    return Box(first - half_width, second - half_height, first + half_width, second + half_height)


def convert_to_original(
    values: Sequence[float],
    convention: Convention,
    original_size: ImageSize,
    sent_size: ImageSize,
) -> Box:
    corners = corners_from_order(values, convention.order)
    if convention.scale is CoordinateScale.UNIT:
        return corners.scaled(original_size.width, original_size.height)
    if convention.scale is CoordinateScale.PER_MILLE:
        return corners.scaled(original_size.width / 1000, original_size.height / 1000)
    if convention.frame is ReferenceFrame.SENT:
        return corners.scaled(
            original_size.width / sent_size.width,
            original_size.height / sent_size.height,
        )
    return corners


def from_xywh_pixels(values: Sequence[float]) -> Box:
    x_min, y_min, width, height = (float(value) for value in values)
    return Box(x_min, y_min, x_min + width, y_min + height)


def from_cxcywh_unit(values: Sequence[float], size: ImageSize) -> Box:
    return corners_from_order(values, CoordinateOrder.CXCYWH).scaled(size.width, size.height)
