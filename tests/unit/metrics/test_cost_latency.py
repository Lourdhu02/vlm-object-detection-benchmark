import pytest

from boxbench.metrics.cost import (
    MEASURED,
    NOT_APPLICABLE,
    REPORTED,
    UNKNOWN,
    Price,
    Usage,
    summarise_cost,
)
from boxbench.metrics.latency import LatencySample, nearest_rank, summarise_latency

PRICE = Price("m", 2.0, 10.0, "USD", "2026-12-18", "https://example.org/pricing")


def test_local_model_cost_is_not_applicable() -> None:
    summary = summarise_cost([Usage(10, 10, None)], 1, hosted=False, price=PRICE)
    assert summary.status == NOT_APPLICABLE
    assert summary.per_image is None


def test_measured_cost_from_tokens_and_price() -> None:
    usages = [Usage(1000, 100, None), Usage(3000, 300, None)]
    summary = summarise_cost(usages, 2, hosted=True, price=PRICE)
    assert summary.status == MEASURED
    assert summary.total == pytest.approx((4000 * 2 + 400 * 10) / 1_000_000)
    assert summary.per_image == pytest.approx((4000 * 2 + 400 * 10) / 2_000_000)
    assert summary.currency == "USD"
    assert summary.price_checked_on == "2026-12-18"
    assert summary.price_source == "https://example.org/pricing"


def test_reported_cost_is_used_when_every_response_has_one() -> None:
    usages = [Usage(None, None, 0.002), Usage(5, 5, 0.004)]
    summary = summarise_cost(usages, 2, hosted=True, price=None)
    assert summary.status == REPORTED
    assert summary.total == pytest.approx(0.006)
    assert summary.per_image == pytest.approx(0.003)


@pytest.mark.parametrize(
    ("usages", "price"),
    [
        ([Usage(10, None, None)], PRICE),
        ([Usage(10, 10, None)], None),
        ([], PRICE),
    ],
)
def test_cost_is_unknown_without_counts_or_price(usages: list[Usage], price: Price | None) -> None:
    assert summarise_cost(usages, 1, hosted=True, price=price).status == UNKNOWN


def test_latency_excludes_cached_and_reports_first_request_separately() -> None:
    samples = [
        LatencySample(5000, "2026-12-20T10:00:00", cached=False),
        LatencySample(100, "2026-12-20T10:00:06", cached=False),
        LatencySample(300, "2026-12-20T10:00:07", cached=False),
        LatencySample(200, "2026-12-20T10:00:08", cached=False),
        LatencySample(1, "2026-12-20T09:00:00", cached=True),
    ]
    summary = summarise_latency(samples)
    assert summary.first_request_ms == 5000
    assert summary.median_ms == 200
    assert summary.p90_ms == 300
    assert summary.measured_requests == 4
    assert summary.excluded_cached == 1


def test_latency_with_one_or_no_live_requests() -> None:
    one = summarise_latency([LatencySample(42, "t", cached=False)])
    assert one.median_ms == 42
    assert one.first_request_ms == 42
    none = summarise_latency([LatencySample(42, "t", cached=True)])
    assert none.median_ms is None
    assert none.excluded_cached == 1


def test_nearest_rank_percentile() -> None:
    values = [float(value) for value in range(1, 11)]
    assert nearest_rank(values, 0.9) == 9
    assert nearest_rank(values, 0.5) == 5
    assert nearest_rank([7.0], 0.9) == 7
