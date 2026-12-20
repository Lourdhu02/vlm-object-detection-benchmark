from collections.abc import Sequence
from dataclasses import dataclass

from boxbench.boxes.geometry import Box, iou, overlap_of_prediction
from boxbench.datasets.model import LabelBox

MATCHING_METHOD = "greedy_iou_per_class"


@dataclass(frozen=True)
class Prediction:
    class_name: str | None
    label: str
    box: Box
    score: float | None = None


@dataclass(frozen=True)
class ImageEvaluation:
    image_id: str
    labels: tuple[LabelBox, ...]
    predictions: tuple[Prediction, ...]


@dataclass(frozen=True)
class ImageMatch:
    pairs: tuple[tuple[int, int], ...]
    false_positives: tuple[int, ...]
    ignored: tuple[int, ...]
    missed: tuple[int, ...]

    @property
    def true_positive_count(self) -> int:
        return len(self.pairs)

    @property
    def error_count(self) -> int:
        return len(self.false_positives) + len(self.missed)


def ranked_indices(predictions: Sequence[Prediction], use_scores: bool) -> list[int]:
    order = list(range(len(predictions)))
    if use_scores:
        order.sort(key=lambda index: -(predictions[index].score or 0.0))
    return order


def _best_label(
    prediction: Prediction,
    labels: Sequence[LabelBox],
    taken: set[int],
    iou_threshold: float,
) -> int | None:
    best_index: int | None = None
    best_value = -1.0
    for index, label in enumerate(labels):
        if label.crowd or index in taken or label.class_name != prediction.class_name:
            continue
        value = iou(prediction.box, label.box)
        if value >= iou_threshold and value > best_value:
            best_index, best_value = index, value
    return best_index


def _inside_crowd(prediction: Prediction, labels: Sequence[LabelBox], iou_threshold: float) -> bool:
    return any(
        label.crowd
        and label.class_name == prediction.class_name
        and overlap_of_prediction(prediction.box, label.box) >= iou_threshold
        for label in labels
    )


def match_image(
    predictions: Sequence[Prediction],
    labels: Sequence[LabelBox],
    iou_threshold: float,
    use_scores: bool,
) -> ImageMatch:
    taken: set[int] = set()
    pairs: list[tuple[int, int]] = []
    false_positives: list[int] = []
    ignored: list[int] = []
    for index in ranked_indices(predictions, use_scores):
        prediction = predictions[index]
        if prediction.class_name is None:
            false_positives.append(index)
            continue
        label_index = _best_label(prediction, labels, taken, iou_threshold)
        if label_index is not None:
            taken.add(label_index)
            pairs.append((index, label_index))
        elif _inside_crowd(prediction, labels, iou_threshold):
            ignored.append(index)
        else:
            false_positives.append(index)
    missed = tuple(
        index for index, label in enumerate(labels) if not label.crowd and index not in taken
    )
    return ImageMatch(tuple(pairs), tuple(sorted(false_positives)), tuple(ignored), missed)
