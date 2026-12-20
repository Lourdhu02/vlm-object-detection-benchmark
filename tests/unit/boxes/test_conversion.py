import pytest

from boxbench.boxes.conversion import (
    Convention,
    CoordinateOrder,
    CoordinateScale,
    ReferenceFrame,
    convert_to_original,
    corners_from_order,
    from_cxcywh_unit,
    from_xywh_pixels,
)
from boxbench.boxes.geometry import Box, ImageSize

ORIGINAL = ImageSize(2000, 1000)
SENT = ImageSize(1000, 500)


def test_corners_from_xyxy_keeps_order() -> None:
    assert corners_from_order([1, 2, 3, 4], CoordinateOrder.XYXY) == Box(1, 2, 3, 4)


def test_corners_from_yxyx_swaps_axes() -> None:
    assert corners_from_order([2, 1, 4, 3], CoordinateOrder.YXYX) == Box(1, 2, 3, 4)


def test_corners_from_centre_and_size() -> None:
    assert corners_from_order([5, 5, 4, 2], CoordinateOrder.CXCYWH) == Box(3, 4, 7, 6)


def test_corners_need_four_values() -> None:
    with pytest.raises(ValueError, match="expected 4 coordinates"):
        corners_from_order([1, 2, 3], CoordinateOrder.XYXY)


def test_from_yxyx_1000_relative_to_original_pixels() -> None:
    convention = Convention(
        CoordinateOrder.YXYX, CoordinateScale.PER_MILLE, ReferenceFrame.ORIGINAL
    )
    box = convert_to_original([100, 250, 500, 750], convention, ORIGINAL, ORIGINAL)
    assert box == Box(500, 100, 1500, 500)


def test_from_xyxy_1000_relative_ignores_sent_size() -> None:
    convention = Convention(CoordinateOrder.XYXY, CoordinateScale.PER_MILLE, ReferenceFrame.SENT)
    box = convert_to_original([250, 100, 750, 500], convention, ORIGINAL, SENT)
    assert box == Box(500, 100, 1500, 500)


def test_from_xyxy_unit_relative() -> None:
    convention = Convention(CoordinateOrder.XYXY, CoordinateScale.UNIT, ReferenceFrame.ORIGINAL)
    box = convert_to_original([0.25, 0.1, 0.75, 0.5], convention, ORIGINAL, ORIGINAL)
    assert box == Box(500, 100, 1500, 500)


def test_from_xyxy_pixels_on_sent_frame_scales_back() -> None:
    convention = Convention(CoordinateOrder.XYXY, CoordinateScale.PIXELS, ReferenceFrame.SENT)
    box = convert_to_original([250, 50, 750, 250], convention, ORIGINAL, SENT)
    assert box == Box(500, 100, 1500, 500)


def test_from_xyxy_pixels_on_original_is_unchanged() -> None:
    convention = Convention(CoordinateOrder.XYXY, CoordinateScale.PIXELS, ReferenceFrame.ORIGINAL)
    box = convert_to_original([250, 50, 750, 250], convention, ORIGINAL, SENT)
    assert box == Box(250, 50, 750, 250)


def test_convention_label() -> None:
    convention = Convention(
        CoordinateOrder.YXYX, CoordinateScale.PER_MILLE, ReferenceFrame.ORIGINAL
    )
    assert convention.label == "yxyx/per_mille/original"


def test_from_coco_xywh_pixels() -> None:
    assert from_xywh_pixels([10, 20, 30, 40]) == Box(10, 20, 40, 60)


def test_from_yolo_centre_size_unit() -> None:
    box = from_cxcywh_unit([0.5, 0.5, 0.2, 0.4], ImageSize(100, 50))
    assert box.x_min == pytest.approx(40)
    assert box.y_min == pytest.approx(15)
    assert box.x_max == pytest.approx(60)
    assert box.y_max == pytest.approx(35)
