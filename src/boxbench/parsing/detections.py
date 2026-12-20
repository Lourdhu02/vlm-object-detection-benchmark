from dataclasses import dataclass, field


@dataclass(frozen=True)
class RawDetection:
    label: str
    values: tuple[float, float, float, float]
    score: float | None = None


@dataclass(frozen=True)
class ParseOutcome:
    detections: list[RawDetection] = field(default_factory=list)
    skipped_items: int = 0
    error: str | None = None

    @property
    def parsed(self) -> bool:
        return self.error is None


def unparseable(reason: str) -> ParseOutcome:
    return ParseOutcome(error=reason)


def as_number(value: object) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int | float):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value.strip())
        except ValueError:
            return None
    return None


def as_four_numbers(value: object) -> tuple[float, float, float, float] | None:
    if isinstance(value, list) and len(value) == 1 and isinstance(value[0], list):
        value = value[0]
    if not isinstance(value, list) or len(value) != 4:
        return None
    numbers = [as_number(item) for item in value]
    if any(number is None for number in numbers):
        return None
    first, second, third, fourth = (float(number or 0.0) for number in numbers)
    return (first, second, third, fourth)
