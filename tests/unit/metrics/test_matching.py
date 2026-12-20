from boxbench.boxes.geometry import Box
from boxbench.datasets.model import LabelBox
from boxbench.metrics.matching import Prediction, match_image, ranked_indices

LABELS = (
    LabelBox("cat", Box(0, 0, 10, 10)),
    LabelBox("cat", Box(20, 0, 30, 10)),
    LabelBox("dog", Box(0, 20, 10, 30)),
    LabelBox("cat", Box(50, 50, 100, 100), crowd=True),
)


def cat(box: Box, score: float | None = None) -> Prediction:
    return Prediction("cat", "cat", box, score)


def test_hand_checked_image_with_duplicate_crowd_wrong_class_and_unknown_label() -> None:
    predictions = [
        cat(Box(0, 0, 10, 10)),
        cat(Box(0, 0, 10, 10)),
        cat(Box(60, 60, 70, 70)),
        Prediction("dog", "dog", Box(20, 0, 30, 10)),
        Prediction(None, "car", Box(0, 0, 10, 10)),
    ]
    match = match_image(predictions, LABELS, 0.5, use_scores=False)
    assert match.pairs == ((0, 0),)
    assert match.false_positives == (1, 3, 4)
    assert match.ignored == (2,)
    assert match.missed == (1, 2)
    assert match.true_positive_count == 1
    assert match.error_count == 5


def test_scores_decide_which_prediction_takes_the_label() -> None:
    predictions = [cat(Box(1, 0, 11, 10), 0.2), cat(Box(0, 0, 10, 10), 0.9)]
    labels = (LabelBox("cat", Box(0, 0, 10, 10)),)
    assert match_image(predictions, labels, 0.5, use_scores=True).pairs == ((1, 0),)
    assert match_image(predictions, labels, 0.5, use_scores=False).pairs == ((0, 0),)


def test_prediction_takes_the_label_with_highest_iou() -> None:
    labels = (LabelBox("cat", Box(0, 0, 10, 10)), LabelBox("cat", Box(2, 0, 12, 10)))
    match = match_image([cat(Box(2, 0, 12, 10))], labels, 0.5, use_scores=False)
    assert match.pairs == ((0, 1),)


def test_iou_below_threshold_is_not_a_match() -> None:
    labels = (LabelBox("cat", Box(0, 0, 10, 10)),)
    match = match_image([cat(Box(5, 0, 15, 10))], labels, 0.5, use_scores=False)
    assert match.pairs == ()
    assert match.false_positives == (0,)
    assert match_image([cat(Box(5, 0, 15, 10))], labels, 0.3, use_scores=False).pairs == ((0, 0),)


def test_ranked_indices_is_stable_for_equal_scores() -> None:
    predictions = [cat(Box(0, 0, 1, 1), 0.5), cat(Box(0, 0, 1, 1), 0.9), cat(Box(0, 0, 1, 1), 0.5)]
    assert ranked_indices(predictions, use_scores=True) == [1, 0, 2]
    assert ranked_indices(predictions, use_scores=False) == [0, 1, 2]
