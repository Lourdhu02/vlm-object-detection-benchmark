import math
import statistics
from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class LatencySample:
    latency_ms: float
    started_at: str
    cached: bool


@dataclass(frozen=True)
class LatencySummary:
    median_ms: float | None
    p90_ms: float | None
    first_request_ms: float | None
    measured_requests: int
    excluded_cached: int


def nearest_rank(values: Sequence[float], fraction: float) -> float:
    ordered = sorted(values)
    return ordered[max(0, math.ceil(fraction * len(ordered)) - 1)]


def summarise_latency(samples: Sequence[LatencySample]) -> LatencySummary:
    cached = sum(1 for sample in samples if sample.cached)
    live = sorted((s for s in samples if not s.cached), key=lambda sample: sample.started_at)
    if not live:
        return LatencySummary(None, None, None, 0, cached)
    first = live[0].latency_ms
    rest = [sample.latency_ms for sample in live[1:]] or [first]
    return LatencySummary(
        median_ms=statistics.median(rest),
        p90_ms=nearest_rank(rest, 0.9),
        first_request_ms=first,
        measured_requests=len(live),
        excluded_cached=cached,
    )
