import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from boxbench.metrics.accuracy import IOU_THRESHOLDS, AccuracySummary
from boxbench.metrics.average_precision import MAX_DETECTIONS_PER_IMAGE
from boxbench.metrics.matching import MATCHING_METHOD
from boxbench.runner.evaluate import ModelResult
from boxbench.runner.run import RunResult

RESULTS_SCHEMA_VERSION = 1
RESULTS_FILE = "results.json"
HEADLINE_METRICS = ("precision_50", "recall_50", "f1_50", "f1_50_95", "ap_50", "map_50_95")


def _spread(values: Sequence[float | None]) -> float | dict[str, float] | None:
    present = [value for value in values if value is not None]
    if not present:
        return None
    if len(values) == 1:
        return present[0]
    return {"mean": sum(present) / len(present), "min": min(present), "max": max(present)}


def metric_value(summary: AccuracySummary, metric: str) -> float | None:
    value = getattr(summary, metric)
    return float(value) if value is not None else None


def metrics_block(summaries: Sequence[AccuracySummary]) -> dict[str, Any]:
    block: dict[str, Any] = {
        metric: _spread([metric_value(summary, metric) for summary in summaries])
        for metric in HEADLINE_METRICS
    }
    block["rank_method"] = summaries[0].rank_method if summaries else None
    block["repeats"] = len(summaries)
    block["per_class"] = [
        {
            "class_name": item.class_name,
            "labels": item.labels,
            "predictions": item.predictions,
            "precision_50": item.precision_50,
            "recall_50": item.recall_50,
            "f1_50": item.f1_50,
            "ap_50": item.ap_50,
        }
        for item in (summaries[0].per_class if summaries else ())
    ]
    return block


def model_block(
    model: ModelResult, concurrency: int, repeat: int, timeout_s: float
) -> dict[str, Any]:
    plan = model.plan
    profile = plan.profile
    return {
        "name": plan.name,
        "adapter": plan.entry.adapter,
        "model": plan.entry.model,
        "model_version_returned": model.model_version_returned,
        "hosted": plan.hosted,
        "endpoint_host": plan.endpoint_host,
        "profile": {
            "name": profile.name,
            "version": profile.version,
            "verified": profile.verified,
            "verification": profile.verification,
            "convention": profile.convention.label,
            "resize_rule": profile.resize.identifier if profile.resize else None,
            "source": profile.source,
            "evidence": profile.evidence,
        },
        "settings": {
            "prompt_template": plan.prompt_template,
            "prompt": model.prompt_example,
            "generation": plan.settings.as_dict(),
            "concurrency": concurrency,
            "repeat": repeat,
            "timeout_s": timeout_s,
            "notes": plan.entry.notes,
        },
        "counts": {
            "images": model.counts.images,
            "requests": model.counts.requests,
            "cache_hits": model.counts.cache_hits,
            "failed": model.counts.failed,
            "unparseable": model.counts.unparseable,
            "boxes_returned": model.counts.boxes_returned,
            "boxes_clipped": model.counts.boxes_clipped,
            "boxes_rejected": model.counts.boxes_rejected,
            "unknown_labels": model.counts.unknown_labels,
            "items_skipped": model.counts.items_skipped,
        },
        "metrics": metrics_block(model.accuracy),
        "cost": {
            "status": model.cost.status,
            "per_image": model.cost.per_image,
            "total": model.cost.total,
            "currency": model.cost.currency,
            "price_checked_on": model.cost.price_checked_on,
            "price_source": model.cost.price_source,
        },
        "latency": {
            "median_ms": model.latency.median_ms,
            "p90_ms": model.latency.p90_ms,
            "first_request_ms": model.latency.first_request_ms,
            "measured_requests": model.latency.measured_requests,
            "excluded_cached": model.latency.excluded_cached,
        },
        "profile_check": model.profile_check.as_dict() if model.profile_check else None,
        "worst_failures": [
            {
                "image_id": item.image_id,
                "missed": len(item.match.missed),
                "false_positives": len(item.match.false_positives),
            }
            for item in model.worst
        ],
        "failures": [
            {
                "image_id": item.image_id,
                "repeat_index": item.repeat_index,
                "status": item.status,
                "message": item.message,
            }
            for item in model.failures
        ],
    }


def build_results(result: RunResult) -> dict[str, Any]:
    plan = result.plan
    options = plan.options
    dataset = plan.dataset
    return {
        "schema_version": RESULTS_SCHEMA_VERSION,
        "tool_version": result.tool_version,
        "run": {
            "id": result.run_id,
            "started_at": result.started_at,
            "finished_at": result.finished_at,
            "seed": options.seed,
            "sample_size": options.sample_size if options.sample_size is not None else "all",
            "sampled_image_ids": [image.image_id for image in plan.sampled],
            "calibration_image_ids": [image.image_id for image in plan.calibration],
            "dataset_fingerprint": dataset.fingerprint,
            "label_format": dataset.label_format,
            "class_names": list(dataset.class_names),
            "label_boxes": sum(
                1 for image in plan.sampled for label in image.labels if not label.crowd
            ),
            "iou_thresholds": list(IOU_THRESHOLDS),
            "matching_method": MATCHING_METHOD,
            "max_detections_per_image": MAX_DETECTIONS_PER_IMAGE,
            "profile_check_margin": options.profile_margin,
            "repeat": options.repeat,
            "concurrency": options.concurrency,
        },
        "models": [
            model_block(model, options.concurrency, options.repeat, options.timeout_s)
            for model in result.models
        ],
        "warnings": list(result.warnings),
    }


def write_results(result: RunResult, out_dir: Path) -> Path:
    path = out_dir / RESULTS_FILE
    path.write_text(json.dumps(build_results(result), indent=2) + "\n", encoding="utf-8")
    return path
