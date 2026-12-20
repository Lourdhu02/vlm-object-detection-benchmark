from bisect import bisect_left
from collections.abc import Sequence

from boxbench.datasets.model import image_sort_key
from boxbench.metrics.matching import ImageEvaluation, match_image, ranked_indices

MAX_DETECTIONS_PER_IMAGE = 100
RECALL_POINTS = tuple(step * 0.01 for step in range(101))


def interpolated_average_precision(outcomes: Sequence[bool], positives: int) -> float:
    true_total = 0
    false_total = 0
    recalls: list[float] = []
    precisions: list[float] = []
    for is_true_positive in outcomes:
        if is_true_positive:
            true_total += 1
        else:
            false_total += 1
        recalls.append(true_total / positives)
        precisions.append(true_total / (true_total + false_total))
    for index in range(len(precisions) - 1, 0, -1):
        precisions[index - 1] = max(precisions[index - 1], precisions[index])
    sampled = []
    for point in RECALL_POINTS:
        position = bisect_left(recalls, point)
        sampled.append(precisions[position] if position < len(precisions) else 0.0)
    return sum(sampled) / len(sampled)


def average_precision(
    evaluations: Sequence[ImageEvaluation],
    class_name: str,
    iou_threshold: float,
    use_scores: bool,
) -> float | None:
    positives = 0
    ranked: list[tuple[float, bool]] = []
    for item in sorted(evaluations, key=lambda evaluation: image_sort_key(evaluation.image_id)):
        labels = [label for label in item.labels if label.class_name == class_name]
        positives += sum(1 for label in labels if not label.crowd)
        candidates = [p for p in item.predictions if p.class_name == class_name]
        kept_order = ranked_indices(candidates, use_scores)[:MAX_DETECTIONS_PER_IMAGE]
        kept = [candidates[index] for index in kept_order]
        match = match_image(kept, labels, iou_threshold, use_scores=False)
        matched = {prediction_index for prediction_index, _ in match.pairs}
        ignored = set(match.ignored)
        for index, prediction in enumerate(kept):
            if index in ignored:
                continue
            ranked.append((-(prediction.score or 0.0) if use_scores else 0.0, index in matched))
    if positives == 0:
        return None
    ranked.sort(key=lambda entry: entry[0])
    return interpolated_average_precision([entry[1] for entry in ranked], positives)


def ap_by_class(
    evaluations: Sequence[ImageEvaluation],
    class_names: Sequence[str],
    iou_threshold: float,
    use_scores: bool,
) -> dict[str, float | None]:
    return {
        class_name: average_precision(evaluations, class_name, iou_threshold, use_scores)
        for class_name in class_names
    }
