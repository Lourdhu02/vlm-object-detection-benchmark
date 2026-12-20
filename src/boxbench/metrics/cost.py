from collections.abc import Sequence
from dataclasses import dataclass

MEASURED = "measured"
REPORTED = "reported"
UNKNOWN = "unknown"
NOT_APPLICABLE = "not_applicable"


@dataclass(frozen=True)
class Price:
    model: str
    input_per_million: float
    output_per_million: float
    currency: str
    checked_on: str
    source: str
    tier: str | None = None


@dataclass(frozen=True)
class Usage:
    input_tokens: int | None
    output_tokens: int | None
    reported_cost: float | None


@dataclass(frozen=True)
class CostSummary:
    status: str
    per_image: float | None
    total: float | None
    currency: str | None
    price_checked_on: str | None
    price_source: str | None


def summarise_cost(
    usages: Sequence[Usage], image_count: int, hosted: bool, price: Price | None
) -> CostSummary:
    currency = price.currency if price else None
    checked_on = price.checked_on if price else None
    source = price.source if price else None
    if not hosted:
        return CostSummary(NOT_APPLICABLE, None, None, None, None, None)
    if not usages or image_count <= 0:
        return CostSummary(UNKNOWN, None, None, currency, checked_on, source)
    if all(usage.reported_cost is not None for usage in usages):
        total = sum(usage.reported_cost or 0.0 for usage in usages)
        return CostSummary(REPORTED, total / image_count, total, currency, checked_on, source)
    if price is not None and all(
        usage.input_tokens is not None and usage.output_tokens is not None for usage in usages
    ):
        total = (
            sum(
                (usage.input_tokens or 0) * price.input_per_million
                + (usage.output_tokens or 0) * price.output_per_million
                for usage in usages
            )
            / 1_000_000
        )
        return CostSummary(MEASURED, total / image_count, total, currency, checked_on, source)
    return CostSummary(UNKNOWN, None, None, currency, checked_on, source)
