from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass

from boxbench.metrics.average_precision import ap_by_class
from boxbench.metrics.matching import ImageEvaluation, match_image

IOU_THRESHOLDS = tuple(round(0.5 + 0.05 * step, 2) for step in range(10))
RANK_BY_SCORES = "model_scores"
RANK_BY_LISTING = "listing_order"


@dataclass(frozen=True)
class Counts:
    true_positives: int = 0
    false_positives: int = 0
    false_negatives: int = 0

    def __add__(self, other: "Counts") -> "Counts":
        return Counts(
            self.true_positives + other.true_positives,
            self.false_positives + other.false_positives,
            self.false_negatives + other.false_negatives,
        )

    @property
    def precision(self) -> float:
        found = self.true_positives + self.false_positives
        return self.true_positives / found if found else 0.0

    @property
    def recall(self) -> float:
        expected = self.true_positives + self.false_negatives
        return self.true_positives / expected if expected else 0.0

    @property
    def f1(self) -> float:
        denominator = 2 * self.true_positives + self.false_positives + self.false_negatives
        return 2 * self.true_positives / denominator if denominator else 0.0


@dataclass(frozen=True)
class ClassAccuracy:
    class_name: str
    labels: int
    predictions: int
    precision_50: float
    recall_50: float
    f1_50: float
    ap_50: float | None


@dataclass(frozen=True)
class AccuracySummary:
    precision_50: float
    recall_50: float
    f1_50: float
    f1_50_95: float
    ap_50: float | None
    map_50_95: float | None
    rank_method: str
    counts_50: Counts
    per_class: tuple[ClassAccuracy, ...]


def uses_scores(evaluations: Sequence[ImageEvaluation]) -> bool:
    predictions = [prediction for item in evaluations for prediction in item.predictions]
    return bool(predictions) and all(prediction.score is not None for prediction in predictions)


def count_matches(
    evaluations: Sequence[ImageEvaluation], iou_threshold: float, use_scores: bool
) -> tuple[Counts, dict[str, Counts]]:
    total = Counts()
    per_class: dict[str, Counts] = defaultdict(Counts)
    for item in evaluations:
        match = match_image(item.predictions, item.labels, iou_threshold, use_scores)
        for _, label_index in match.pairs:
            per_class[item.labels[label_index].class_name] += Counts(true_positives=1)
        for prediction_index in match.false_positives:
            class_name = item.predictions[prediction_index].class_name
            if class_name is not None:
                per_class[class_name] += Counts(false_positives=1)
        for label_index in match.missed:
            per_class[item.labels[label_index].class_name] += Counts(false_negatives=1)
        total += Counts(match.true_positive_count, len(match.false_positives), len(match.missed))
    return total, dict(per_class)


def summarise_accuracy(
    evaluations: Sequence[ImageEvaluation], class_names: Sequence[str]
) -> AccuracySummary:
    use_scores = uses_scores(evaluations)
    counts_by_threshold = {
        threshold: count_matches(evaluations, threshold, use_scores) for threshold in IOU_THRESHOLDS
    }
    total_50, per_class_50 = counts_by_threshold[0.5]
    ap_per_class = {
        threshold: ap_by_class(evaluations, class_names, threshold, use_scores)
        for threshold in IOU_THRESHOLDS
    }
    ap_50_values = [value for value in ap_per_class[0.5].values() if value is not None]
    all_ap_values = [
        value
        for threshold in IOU_THRESHOLDS
        for value in ap_per_class[threshold].values()
        if value is not None
    ]
    per_class: list[ClassAccuracy] = []
    for class_name in class_names:
        label_count = sum(
            1
            for item in evaluations
            for label in item.labels
            if label.class_name == class_name and not label.crowd
        )
        prediction_count = sum(
            1
            for item in evaluations
            for prediction in item.predictions
            if prediction.class_name == class_name
        )
        if not label_count and not prediction_count:
            continue
        counts = per_class_50.get(class_name, Counts())
        per_class.append(
            ClassAccuracy(
                class_name=class_name,
                labels=label_count,
                predictions=prediction_count,
                precision_50=counts.precision,
                recall_50=counts.recall,
                f1_50=counts.f1,
                ap_50=ap_per_class[0.5].get(class_name),
            )
        )
    return AccuracySummary(
        precision_50=total_50.precision,
        recall_50=total_50.recall,
        f1_50=total_50.f1,
        f1_50_95=sum(counts_by_threshold[t][0].f1 for t in IOU_THRESHOLDS) / len(IOU_THRESHOLDS),
        ap_50=sum(ap_50_values) / len(ap_50_values) if ap_50_values else None,
        map_50_95=sum(all_ap_values) / len(all_ap_values) if all_ap_values else None,
        rank_method=RANK_BY_SCORES if use_scores else RANK_BY_LISTING,
        counts_50=total_50,
        per_class=tuple(per_class),
    )
