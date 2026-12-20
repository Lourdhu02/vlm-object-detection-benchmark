import pytest

from boxbench.boxes.geometry import Box
from boxbench.datasets.model import LabelBox
from boxbench.metrics.accuracy import (
    IOU_THRESHOLDS,
    RANK_BY_LISTING,
    RANK_BY_SCORES,
    Counts,
    summarise_accuracy,
)
from boxbench.metrics.average_precision import average_precision, interpolated_average_precision
from boxbench.metrics.matching import ImageEvaluation, Prediction

LABEL = LabelBox("cat", Box(0, 0, 10, 10))


def cat(box: Box, score: float | None = None) -> Prediction:
    return Prediction("cat", "cat", box, score)


def test_counts_precision_recall_f1() -> None:
    counts = Counts(1, 3, 2)
    assert counts.precision == 0.25
    assert counts.recall == pytest.approx(1 / 3)
    assert counts.f1 == pytest.approx(2 / 7)
    assert Counts().precision == 0.0
    assert Counts().recall == 0.0
    assert Counts().f1 == 0.0
    assert Counts(1, 0, 0) + Counts(0, 1, 2) == Counts(1, 1, 2)


def test_iou_thresholds_run_from_half_to_095() -> None:
    assert IOU_THRESHOLDS[0] == 0.5
    assert IOU_THRESHOLDS[-1] == 0.95
    assert len(IOU_THRESHOLDS) == 10


def test_interpolated_ap_hand_checked() -> None:
    assert interpolated_average_precision([True, False, True], 2) == pytest.approx(
        (51 + 50 * 2 / 3) / 101
    )
    assert interpolated_average_precision([], 3) == 0.0


def test_summary_hand_checked_over_two_images() -> None:
    evaluations = [
        ImageEvaluation("1", (LABEL,), (cat(Box(0, 0, 10, 10)), cat(Box(50, 50, 60, 60)))),
        ImageEvaluation("2", (LABEL,), (cat(Box(30, 30, 40, 40)),)),
    ]
    summary = summarise_accuracy(evaluations, ["cat", "dog"])
    assert summary.precision_50 == pytest.approx(1 / 3)
    assert summary.recall_50 == pytest.approx(0.5)
    assert summary.f1_50 == pytest.approx(0.4)
    assert summary.f1_50_95 == pytest.approx(0.4)
    assert summary.ap_50 == pytest.approx(51 / 101)
    assert summary.map_50_95 == pytest.approx(51 / 101)
    assert summary.rank_method == RANK_BY_LISTING
    assert summary.counts_50 == Counts(1, 2, 1)
    assert [item.class_name for item in summary.per_class] == ["cat"]
    assert summary.per_class[0].labels == 2
    assert summary.per_class[0].predictions == 3


def test_loose_box_lowers_f1_averaged_over_thresholds() -> None:
    evaluations = [ImageEvaluation("1", (LABEL,), (cat(Box(0, 0, 10, 13)),))]
    summary = summarise_accuracy(evaluations, ["cat"])
    assert summary.f1_50 == 1.0
    assert summary.f1_50_95 == pytest.approx(0.6)
    assert summary.map_50_95 == pytest.approx(0.6)


def test_listing_order_ap_uses_sorted_image_ids_not_input_order() -> None:
    first = ImageEvaluation("1", (LABEL,), (cat(Box(50, 50, 60, 60)),))
    second = ImageEvaluation("2", (LABEL,), (cat(Box(0, 0, 10, 10)),))
    expected = 25.5 / 101
    assert average_precision([first, second], "cat", 0.5, False) == pytest.approx(expected)
    assert average_precision([second, first], "cat", 0.5, False) == pytest.approx(expected)


def test_model_scores_rank_across_images() -> None:
    first = ImageEvaluation("1", (LABEL,), (cat(Box(50, 50, 60, 60), 0.1),))
    second = ImageEvaluation("2", (LABEL,), (cat(Box(0, 0, 10, 10), 0.9),))
    summary = summarise_accuracy([first, second], ["cat"])
    assert summary.rank_method == RANK_BY_SCORES
    assert summary.ap_50 == pytest.approx(51 / 101)


def test_class_without_labels_has_no_ap_but_counts_false_positives() -> None:
    evaluations = [
        ImageEvaluation(
            "1", (LABEL,), (cat(Box(0, 0, 10, 10)), Prediction("dog", "dog", Box(0, 0, 5, 5)))
        )
    ]
    summary = summarise_accuracy(evaluations, ["cat", "dog"])
    dog = summary.per_class[1]
    assert dog.class_name == "dog"
    assert dog.ap_50 is None
    assert dog.precision_50 == 0.0
    assert summary.ap_50 == 1.0
    assert summary.precision_50 == 0.5


def test_no_predictions_gives_zero_scores() -> None:
    summary = summarise_accuracy([ImageEvaluation("1", (LABEL,), ())], ["cat"])
    assert summary.f1_50 == 0.0
    assert summary.ap_50 == 0.0
    assert summary.rank_method == RANK_BY_LISTING


def test_no_labels_anywhere_gives_no_ap() -> None:
    summary = summarise_accuracy([ImageEvaluation("1", (), ())], ["cat"])
    assert summary.ap_50 is None
    assert summary.map_50_95 is None
    assert summary.per_class == ()
