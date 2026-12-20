from collections.abc import Callable

from boxbench.parsing.box_tags import parse_box_tags
from boxbench.parsing.detections import ParseOutcome
from boxbench.parsing.json_boxes import parse_json_boxes

PARSERS: dict[str, Callable[[str], ParseOutcome]] = {
    "json": parse_json_boxes,
    "box_tags": parse_box_tags,
}


def parse_response(text: str, parser: str) -> ParseOutcome:
    try:
        chosen = PARSERS[parser]
    except KeyError as error:
        raise ValueError(f"unknown parser '{parser}'") from error
    return chosen(text)
