from boxbench.boxes.check import (
    DECLARED,
    CalibrationImage,
    candidate_readings,
    check_profile,
)
from boxbench.boxes.conversion import (
    Convention,
    CoordinateOrder,
    CoordinateScale,
    ReferenceFrame,
)
from boxbench.boxes.geometry import Box, ImageSize
from boxbench.boxes.interpret import interpret_detections
from boxbench.datasets.model import LabelBox
from boxbench.metrics.labels import ClassLookup, normalise_label
from boxbench.parsing.detections import RawDetection

SIZE = ImageSize(1000, 500)
LOOKUP = ClassLookup(["cat", "traffic light"], {"kitty": "cat", "bird": "eagle"})
Y_FIRST = Convention(CoordinateOrder.YXYX, CoordinateScale.PER_MILLE, ReferenceFrame.ORIGINAL)
X_FIRST = Convention(CoordinateOrder.XYXY, CoordinateScale.PER_MILLE, ReferenceFrame.ORIGINAL)


def calibration(detections: tuple[RawDetection, ...]) -> list[CalibrationImage]:
    label = LabelBox("cat", Box(200, 50, 600, 150))
    return [CalibrationImage("1", (label,), detections, SIZE, SIZE)]


Y_FIRST_ANSWER = (RawDetection("cat", (100, 200, 300, 600)),)


def test_matching_profile_raises_no_warning() -> None:
    result = check_profile(calibration(Y_FIRST_ANSWER), Y_FIRST, False, LOOKUP)
    assert result.declared.f1_50 == 1.0
    assert result.best.name == DECLARED
    assert not result.warning


def test_wrong_axis_order_is_flagged_but_not_switched() -> None:
    result = check_profile(calibration(Y_FIRST_ANSWER), X_FIRST, False, LOOKUP)
    assert result.declared.f1_50 == 0.0
    assert result.best.name == "xy_swapped"
    assert result.best.f1_50 == 1.0
    assert result.warning
    data = result.as_dict()
    assert data["best_fit"] == "xy_swapped"
    assert data["declared"]["convention"] == "xyxy/per_mille/original"
    assert data["warning"] is True
    assert data["image_ids"] == ["1"]


def test_small_improvement_below_margin_is_not_a_warning() -> None:
    result = check_profile(calibration(Y_FIRST_ANSWER), X_FIRST, False, LOOKUP, margin=1.5)
    assert result.best.name == "xy_swapped"
    assert not result.warning


def test_candidate_readings_exclude_declared_and_add_resized_frame() -> None:
    pixels_sent = Convention(CoordinateOrder.XYXY, CoordinateScale.PIXELS, ReferenceFrame.SENT)
    names = [name for name, _ in candidate_readings(pixels_sent, has_resize=True)]
    assert names == ["xy_swapped", "per_mille_original", "unit_original", "pixels_original"]
    centre = Convention(CoordinateOrder.CXCYWH, CoordinateScale.UNIT, ReferenceFrame.ORIGINAL)
    centre_names = [name for name, _ in candidate_readings(centre, has_resize=True)]
    assert centre_names == ["per_mille_original", "pixels_original", "pixels_resized"]


def test_interpret_counts_clipped_rejected_and_unknown_labels() -> None:
    detections = [
        RawDetection(" Kitty ", (0, 0, 100, 100)),
        RawDetection("TRAFFIC  light", (900, 400, 1200, 600)),
        RawDetection("dog", (10, 10, 20, 20)),
        RawDetection("cat", (50, 50, 40, 60)),
    ]
    pixels = Convention(CoordinateOrder.XYXY, CoordinateScale.PIXELS, ReferenceFrame.ORIGINAL)
    result = interpret_detections(detections, pixels, SIZE, SIZE, LOOKUP)
    assert result.returned == 4
    assert result.clipped == 1
    assert result.rejected == 1
    assert result.unknown_labels == 1
    assert [p.class_name for p in result.predictions] == ["cat", "traffic light", None]
    assert result.predictions[1].box == Box(900, 400, 1000, 500)


def test_synonym_to_unknown_class_is_ignored() -> None:
    assert LOOKUP.resolve("bird") is None
    assert normalise_label("  Traffic   Light ") == "traffic light"
