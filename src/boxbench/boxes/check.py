from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from boxbench.boxes.conversion import Convention, CoordinateOrder, CoordinateScale, ReferenceFrame
from boxbench.boxes.geometry import ImageSize
from boxbench.boxes.interpret import interpret_detections
from boxbench.datasets.model import LabelBox
from boxbench.metrics.accuracy import count_matches
from boxbench.metrics.labels import ClassLookup
from boxbench.metrics.matching import ImageEvaluation
from boxbench.parsing.detections import RawDetection

DEFAULT_MARGIN = 0.2
DECLARED = "declared"


@dataclass(frozen=True)
class CalibrationImage:
    image_id: str
    labels: tuple[LabelBox, ...]
    detections: tuple[RawDetection, ...]
    original_size: ImageSize
    sent_size: ImageSize


@dataclass(frozen=True)
class ReadingScore:
    name: str
    convention: Convention
    f1_50: float

    def as_dict(self) -> dict[str, Any]:
        return {"name": self.name, "convention": self.convention.label, "f1_50": self.f1_50}


@dataclass(frozen=True)
class ProfileCheckResult:
    image_ids: tuple[str, ...]
    declared: ReadingScore
    alternatives: tuple[ReadingScore, ...]
    best: ReadingScore
    margin: float

    @property
    def warning(self) -> bool:
        return self.best.name != DECLARED and self.best.f1_50 - self.declared.f1_50 >= self.margin

    def as_dict(self) -> dict[str, Any]:
        return {
            "image_ids": list(self.image_ids),
            "declared": self.declared.as_dict(),
            "alternatives": [item.as_dict() for item in self.alternatives],
            "best_fit": self.best.name,
            "margin": self.margin,
            "warning": self.warning,
        }


def _swapped(order: CoordinateOrder) -> CoordinateOrder | None:
    if order is CoordinateOrder.XYXY:
        return CoordinateOrder.YXYX
    if order is CoordinateOrder.YXYX:
        return CoordinateOrder.XYXY
    return None


def candidate_readings(declared: Convention, has_resize: bool) -> list[tuple[str, Convention]]:
    order = declared.order
    candidates: list[tuple[str, Convention]] = []
    swapped = _swapped(order)
    if swapped is not None:
        candidates.append(("xy_swapped", Convention(swapped, declared.scale, declared.frame)))
    candidates.extend(
        [
            (
                "per_mille_original",
                Convention(order, CoordinateScale.PER_MILLE, ReferenceFrame.ORIGINAL),
            ),
            ("unit_original", Convention(order, CoordinateScale.UNIT, ReferenceFrame.ORIGINAL)),
            ("pixels_original", Convention(order, CoordinateScale.PIXELS, ReferenceFrame.ORIGINAL)),
        ]
    )
    if has_resize:
        candidates.append(
            ("pixels_resized", Convention(order, CoordinateScale.PIXELS, ReferenceFrame.SENT))
        )
    return [(name, convention) for name, convention in candidates if convention != declared]


def score_reading(
    images: Sequence[CalibrationImage], convention: Convention, lookup: ClassLookup
) -> float:
    evaluations = [
        ImageEvaluation(
            image.image_id,
            image.labels,
            interpret_detections(
                image.detections, convention, image.original_size, image.sent_size, lookup
            ).predictions,
        )
        for image in images
    ]
    total, _ = count_matches(evaluations, 0.5, use_scores=False)
    return total.f1


def check_profile(
    images: Sequence[CalibrationImage],
    declared: Convention,
    has_resize: bool,
    lookup: ClassLookup,
    margin: float = DEFAULT_MARGIN,
) -> ProfileCheckResult:
    declared_score = ReadingScore(DECLARED, declared, score_reading(images, declared, lookup))
    alternatives = tuple(
        ReadingScore(name, convention, score_reading(images, convention, lookup))
        for name, convention in candidate_readings(declared, has_resize)
    )
    best = declared_score
    for alternative in alternatives:
        if alternative.f1_50 > best.f1_50:
            best = alternative
    return ProfileCheckResult(
        image_ids=tuple(image.image_id for image in images),
        declared=declared_score,
        alternatives=alternatives,
        best=best,
        margin=margin,
    )
