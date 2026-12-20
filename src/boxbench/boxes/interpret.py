from collections.abc import Sequence
from dataclasses import dataclass

from boxbench.boxes.conversion import Convention, convert_to_original
from boxbench.boxes.geometry import ImageSize, fit_to_image
from boxbench.metrics.labels import ClassLookup
from boxbench.metrics.matching import Prediction
from boxbench.parsing.detections import RawDetection


@dataclass(frozen=True)
class InterpretedBoxes:
    predictions: tuple[Prediction, ...]
    returned: int
    clipped: int
    rejected: int
    unknown_labels: int


def interpret_detections(
    detections: Sequence[RawDetection],
    convention: Convention,
    original_size: ImageSize,
    sent_size: ImageSize,
    lookup: ClassLookup,
) -> InterpretedBoxes:
    predictions: list[Prediction] = []
    clipped = rejected = unknown = 0
    for detection in detections:
        box = convert_to_original(detection.values, convention, original_size, sent_size)
        fitted = fit_to_image(box, original_size)
        if fitted.clipped:
            clipped += 1
        if fitted.box is None:
            rejected += 1
            continue
        class_name = lookup.resolve(detection.label)
        if class_name is None:
            unknown += 1
        predictions.append(Prediction(class_name, detection.label, fitted.box, detection.score))
    return InterpretedBoxes(tuple(predictions), len(detections), clipped, rejected, unknown)
