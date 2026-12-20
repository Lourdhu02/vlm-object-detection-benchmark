import math

import pytest

from boxbench.boxes.geometry import (
    Box,
    ImageSize,
    fit_to_image,
    intersection_area,
    iou,
    overlap_of_prediction,
)


def test_area_width_height_and_centre() -> None:
    box = Box(10, 20, 40, 60)
    assert box.width == 30
    assert box.height == 40
    assert box.area == 1200
    assert box.centre == (25, 40)


def test_iou_of_identical_boxes_is_one() -> None:
    assert iou(Box(0, 0, 10, 10), Box(0, 0, 10, 10)) == 1.0


def test_iou_of_half_overlapping_boxes() -> None:
    assert iou(Box(0, 0, 10, 10), Box(5, 0, 15, 10)) == pytest.approx(50 / 150)


def test_iou_of_disjoint_and_touching_boxes_is_zero() -> None:
    assert iou(Box(0, 0, 10, 10), Box(20, 20, 30, 30)) == 0.0
    assert iou(Box(0, 0, 10, 10), Box(10, 0, 20, 10)) == 0.0
    assert intersection_area(Box(0, 0, 10, 10), Box(10, 0, 20, 10)) == 0.0


def test_iou_with_zero_area_boxes_is_zero() -> None:
    assert iou(Box(5, 5, 5, 5), Box(5, 5, 5, 5)) == 0.0


def test_overlap_of_prediction_uses_prediction_area() -> None:
    assert overlap_of_prediction(Box(0, 0, 10, 10), Box(0, 0, 100, 100)) == 1.0
    assert overlap_of_prediction(Box(0, 0, 0, 10), Box(0, 0, 100, 100)) == 0.0


def test_box_inside_image_is_kept_unchanged() -> None:
    fitted = fit_to_image(Box(1, 2, 3, 4), ImageSize(10, 10))
    assert fitted.box == Box(1, 2, 3, 4)
    assert not fitted.clipped
    assert not fitted.rejected


def test_clips_box_past_right_and_bottom_edges() -> None:
    fitted = fit_to_image(Box(5, 5, 15, 12), ImageSize(10, 10))
    assert fitted.box == Box(5, 5, 10, 10)
    assert fitted.clipped


def test_clips_box_past_left_and_top_edges() -> None:
    fitted = fit_to_image(Box(-3, -1, 4, 4), ImageSize(10, 10))
    assert fitted.box == Box(0, 0, 4, 4)
    assert fitted.clipped


@pytest.mark.parametrize(
    "box",
    [
        Box(5, 5, 5, 8),
        Box(5, 5, 8, 5),
        Box(8, 5, 5, 8),
        Box(math.nan, 0, 1, 1),
        Box(0, 0, math.inf, 1),
    ],
)
def test_rejects_zero_negative_and_non_finite_boxes(box: Box) -> None:
    fitted = fit_to_image(box, ImageSize(10, 10))
    assert fitted.rejected
    assert not fitted.clipped


def test_rejects_box_fully_outside_after_clipping_and_counts_clip() -> None:
    fitted = fit_to_image(Box(12, 12, 20, 20), ImageSize(10, 10))
    assert fitted.rejected
    assert fitted.clipped


def test_scaled_and_image_size_as_list() -> None:
    assert Box(1, 2, 3, 4).scaled(2, 3) == Box(2, 6, 6, 12)
    assert ImageSize(640, 480).as_list() == [640, 480]
