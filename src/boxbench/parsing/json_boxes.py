import json
import re
from typing import Any

from boxbench.parsing.detections import (
    ParseOutcome,
    RawDetection,
    as_four_numbers,
    as_number,
    unparseable,
)

BOX_KEYS = ("bbox_2d", "box_2d", "bbox", "box", "bounding_box", "coordinates")
LABEL_KEYS = ("label", "name", "class", "category")
SCORE_KEYS = ("score", "confidence")
FENCE = re.compile(r"```[A-Za-z0-9_-]*\s*\n?(.*?)```", re.DOTALL)
FLAT_OBJECT = re.compile(r"\{[^{}]*\}")


def _candidates(text: str) -> list[str]:
    stripped = text.strip()
    found: list[str] = []
    fenced = FENCE.search(stripped)
    if fenced:
        found.append(fenced.group(1).strip())
    found.append(stripped)
    starts = [index for index in (stripped.find("["), stripped.find("{")) if index >= 0]
    ends = [index for index in (stripped.rfind("]"), stripped.rfind("}")) if index >= 0]
    if starts and ends and max(ends) > min(starts):
        found.append(stripped[min(starts) : max(ends) + 1])
    return found


def _decode(text: str) -> Any:
    for candidate in _candidates(text):
        try:
            return json.loads(candidate)
        except json.JSONDecodeError:
            continue
    salvaged: list[Any] = []
    for match in FLAT_OBJECT.finditer(text):
        try:
            salvaged.append(json.loads(match.group(0)))
        except json.JSONDecodeError:
            continue
    return salvaged if salvaged else None


def _items(data: Any) -> list[Any] | None:
    if isinstance(data, list):
        if data and all(isinstance(item, int | float) for item in data):
            return [data]
        return data
    if isinstance(data, dict):
        if any(key in data for key in BOX_KEYS):
            return [data]
        for value in data.values():
            if isinstance(value, list):
                return value
    return None


def _first_present(item: dict[str, Any], keys: tuple[str, ...]) -> Any:
    for key in keys:
        if key in item:
            return item[key]
    return None


def parse_json_boxes(text: str) -> ParseOutcome:
    if not text.strip():
        return unparseable("empty response")
    items = _items(_decode(text))
    if items is None:
        return unparseable("no JSON list of boxes found")
    detections: list[RawDetection] = []
    skipped = 0
    for item in items:
        if isinstance(item, dict):
            values = as_four_numbers(_first_present(item, BOX_KEYS))
            label = _first_present(item, LABEL_KEYS)
            score = as_number(_first_present(item, SCORE_KEYS))
        else:
            values = as_four_numbers(item)
            label, score = None, None
        if values is None:
            skipped += 1
            continue
        detections.append(RawDetection(str(label) if label is not None else "", values, score))
    if not detections and skipped:
        return ParseOutcome(skipped_items=skipped, error="no item held four box coordinates")
    return ParseOutcome(detections, skipped)
