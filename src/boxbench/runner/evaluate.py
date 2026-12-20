from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from boxbench.boxes.check import CalibrationImage, ProfileCheckResult, check_profile
from boxbench.boxes.interpret import InterpretedBoxes, interpret_detections
from boxbench.datasets.model import ImageRecord, LabelBox
from boxbench.metrics.accuracy import RANK_BY_SCORES, AccuracySummary, summarise_accuracy
from boxbench.metrics.cost import CostSummary, Price, Usage, summarise_cost
from boxbench.metrics.labels import ClassLookup
from boxbench.metrics.latency import LatencySample, LatencySummary, summarise_latency
from boxbench.metrics.matching import ImageEvaluation, ImageMatch, Prediction, match_image
from boxbench.parsing.detections import RawDetection
from boxbench.parsing.dispatch import parse_response
from boxbench.runner.execute import ResponseOutcome
from boxbench.runner.plan import ModelPlan

OK = "ok"
FAILED = "failed"
UNPARSEABLE = "unparseable"
WORST_IMAGE_LIMIT = 5
RAW_TEXT_LIMIT = 300


@dataclass(frozen=True)
class ReadOutcome:
    outcome: ResponseOutcome
    status: str
    detections: tuple[RawDetection, ...]
    boxes: InterpretedBoxes | None
    message: str | None


@dataclass(frozen=True)
class ModelCounts:
    images: int
    requests: int
    cache_hits: int
    failed: int
    unparseable: int
    boxes_returned: int
    boxes_clipped: int
    boxes_rejected: int
    unknown_labels: int
    items_skipped: int


@dataclass(frozen=True)
class WorstImage:
    image_id: str
    labels: tuple[LabelBox, ...]
    predictions: tuple[Prediction, ...]
    match: ImageMatch


@dataclass(frozen=True)
class FailureExample:
    image_id: str
    repeat_index: int
    status: str
    message: str
    raw_text: str


@dataclass(frozen=True)
class ModelResult:
    plan: ModelPlan
    model_version_returned: str | None
    counts: ModelCounts
    accuracy: tuple[AccuracySummary, ...]
    cost: CostSummary
    latency: LatencySummary
    profile_check: ProfileCheckResult | None
    worst: tuple[WorstImage, ...]
    failures: tuple[FailureExample, ...]
    prompt_example: str | None

    @property
    def all_failed(self) -> bool:
        return self.counts.requests > 0 and self.counts.failed == self.counts.requests


def read_outcome(
    outcome: ResponseOutcome, model: ModelPlan, lookup: ClassLookup
) -> tuple[ReadOutcome, int]:
    response = outcome.response
    if not response.ok:
        message = response.error_message or response.status
        return ReadOutcome(outcome, FAILED, (), None, f"{response.status}: {message}"), 0
    parsed = parse_response(response.raw_text or "", model.profile.parser)
    if not parsed.parsed:
        return ReadOutcome(outcome, UNPARSEABLE, (), None, parsed.error), parsed.skipped_items
    boxes = interpret_detections(
        parsed.detections,
        model.profile.convention,
        outcome.original_size,
        outcome.sent_size,
        lookup,
    )
    return ReadOutcome(outcome, OK, tuple(parsed.detections), boxes, None), parsed.skipped_items


def profile_check_from_outcomes(
    model: ModelPlan,
    calibration: Sequence[ImageRecord],
    outcomes: Sequence[ResponseOutcome],
    lookup: ClassLookup,
    margin: float,
) -> ProfileCheckResult | None:
    if not calibration:
        return None
    by_image = {item.image_id: item for item in outcomes if item.repeat_index == 0}
    images: list[CalibrationImage] = []
    for record in calibration:
        outcome = by_image.get(record.image_id)
        if outcome is None:
            continue
        read, _ = read_outcome(outcome, model, lookup)
        images.append(
            CalibrationImage(
                record.image_id,
                record.labels,
                read.detections,
                outcome.original_size,
                outcome.sent_size,
            )
        )
    return check_profile(
        images,
        model.profile.convention,
        model.profile.resize is not None,
        lookup,
        margin,
    )


def _worst_images(
    reads: Sequence[ReadOutcome], records: Mapping[str, ImageRecord], use_scores: bool
) -> tuple[WorstImage, ...]:
    ranked: list[tuple[int, int, WorstImage]] = []
    for position, read in enumerate(reads):
        if read.outcome.repeat_index != 0:
            continue
        record = records[read.outcome.image_id]
        predictions = read.boxes.predictions if read.boxes else ()
        match = match_image(predictions, record.labels, 0.5, use_scores)
        if match.error_count:
            worst = WorstImage(record.image_id, record.labels, predictions, match)
            ranked.append((-match.error_count, position, worst))
    ranked.sort(key=lambda item: (item[0], item[1]))
    return tuple(item[2] for item in ranked[:WORST_IMAGE_LIMIT])


def score_model(
    model: ModelPlan,
    sampled: Sequence[ImageRecord],
    outcomes: Sequence[ResponseOutcome],
    class_names: Sequence[str],
    price: Price | None,
    profile_check: ProfileCheckResult | None,
    repeat: int,
) -> ModelResult:
    lookup = ClassLookup(class_names)
    records = {record.image_id: record for record in sampled}
    reads: list[ReadOutcome] = []
    skipped_items = 0
    for outcome in outcomes:
        read, skipped = read_outcome(outcome, model, lookup)
        reads.append(read)
        skipped_items += skipped
    by_key = {(read.outcome.image_id, read.outcome.repeat_index): read for read in reads}
    summaries: list[AccuracySummary] = []
    for repeat_index in range(repeat):
        evaluations = []
        for record in sampled:
            found = by_key.get((record.image_id, repeat_index))
            predictions = found.boxes.predictions if found and found.boxes else ()
            evaluations.append(ImageEvaluation(record.image_id, record.labels, predictions))
        summaries.append(summarise_accuracy(evaluations, class_names))
    boxes = [read.boxes for read in reads if read.boxes is not None]
    counts = ModelCounts(
        images=len(sampled),
        requests=len(outcomes),
        cache_hits=sum(1 for outcome in outcomes if outcome.from_cache),
        failed=sum(1 for read in reads if read.status == FAILED),
        unparseable=sum(1 for read in reads if read.status == UNPARSEABLE),
        boxes_returned=sum(item.returned for item in boxes),
        boxes_clipped=sum(item.clipped for item in boxes),
        boxes_rejected=sum(item.rejected for item in boxes),
        unknown_labels=sum(item.unknown_labels for item in boxes),
        items_skipped=skipped_items,
    )
    ok_responses = [outcome.response for outcome in outcomes if outcome.response.ok]
    cost = summarise_cost(
        [Usage(item.input_tokens, item.output_tokens, item.reported_cost) for item in ok_responses],
        len(ok_responses),
        model.hosted,
        price,
    )
    latency = summarise_latency(
        [
            LatencySample(
                outcome.response.latency_ms, outcome.response.started_at, outcome.from_cache
            )
            for outcome in outcomes
            if outcome.response.ok
        ]
    )
    versions = [item.model_version_returned for item in ok_responses if item.model_version_returned]
    failures = tuple(
        FailureExample(
            read.outcome.image_id,
            read.outcome.repeat_index,
            read.status,
            read.message or "",
            (read.outcome.response.raw_text or "")[:RAW_TEXT_LIMIT],
        )
        for read in reads
        if read.status != OK
    )
    prompt_example = None
    if sampled and outcomes:
        prompt_example = model.profile.render_prompt(
            class_names, outcomes[0].sent_size, model.entry.prompt
        )
    return ModelResult(
        plan=model,
        model_version_returned=versions[-1] if versions else None,
        counts=counts,
        accuracy=tuple(summaries),
        cost=cost,
        latency=latency,
        profile_check=profile_check,
        worst=_worst_images(reads, records, summaries[0].rank_method == RANK_BY_SCORES),
        failures=failures,
        prompt_example=prompt_example,
    )
