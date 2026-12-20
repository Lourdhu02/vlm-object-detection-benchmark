import pytest

from boxbench.parsing.box_tags import parse_box_tags
from boxbench.parsing.detections import RawDetection, as_four_numbers, as_number
from boxbench.parsing.dispatch import parse_response
from boxbench.parsing.json_boxes import parse_json_boxes


def test_parses_plain_json_list_with_bbox_2d() -> None:
    outcome = parse_json_boxes('[{"bbox_2d": [1, 2, 3, 4], "label": "cat"}]')
    assert outcome.parsed
    assert outcome.detections == [RawDetection("cat", (1, 2, 3, 4))]


def test_parses_json_inside_code_fence_with_box_2d_and_score() -> None:
    text = (
        'Here you go:\n```json\n[{"box_2d": [10, 20, 30, 40], "label": "dog", "score": 0.7}]\n```'
    )
    outcome = parse_json_boxes(text)
    assert outcome.detections == [RawDetection("dog", (10, 20, 30, 40), 0.7)]


def test_parses_json_surrounded_by_prose() -> None:
    outcome = parse_json_boxes('The boxes are [{"bbox": [1, 2, 3, 4], "name": "a"}] as asked.')
    assert outcome.detections[0].label == "a"


def test_salvages_complete_objects_from_truncated_json() -> None:
    text = '[{"bbox_2d": [1, 2, 3, 4], "label": "a"}, {"bbox_2d": [5, 6, 7'
    outcome = parse_json_boxes(text)
    assert outcome.detections == [RawDetection("a", (1, 2, 3, 4))]


def test_accepts_single_object_wrapper_and_nested_coordinates() -> None:
    assert parse_json_boxes('{"box_2d": [[1, 2, 3, 4]], "label": "a"}').detections == [
        RawDetection("a", (1, 2, 3, 4))
    ]
    wrapped = parse_json_boxes('{"objects": [{"bbox_2d": ["1", 2, 3, 4], "class": "b"}]}')
    assert wrapped.detections == [RawDetection("b", (1, 2, 3, 4))]


def test_accepts_bare_coordinate_lists_without_labels() -> None:
    assert parse_json_boxes("[[1, 2, 3, 4]]").detections == [RawDetection("", (1, 2, 3, 4))]
    assert parse_json_boxes("[1, 2, 3, 4]").detections == [RawDetection("", (1, 2, 3, 4))]


def test_empty_list_is_parsed_with_no_detections() -> None:
    outcome = parse_json_boxes("```json\n[]\n```")
    assert outcome.parsed
    assert outcome.detections == []


def test_counts_items_without_four_coordinates() -> None:
    outcome = parse_json_boxes('[{"bbox_2d": [1, 2, 3]}, {"bbox_2d": [1, 2, 3, 4], "label": "a"}]')
    assert outcome.skipped_items == 1
    assert len(outcome.detections) == 1


@pytest.mark.parametrize(
    "text",
    ["", "   ", "I cannot see any objects.", '{"answer": "none"}', '[{"bbox_2d": "x"}]', '"x"'],
)
def test_unparseable_json_responses(text: str) -> None:
    outcome = parse_json_boxes(text)
    assert not outcome.parsed
    assert outcome.detections == []


def test_parses_internvl_style_box_tags() -> None:
    text = (
        "<ref>cat</ref><box>[[10, 20, 30, 40], [50, 60, 70, 80]]</box> "
        "<ref>dog</ref><box>[[1,2,3,4]]</box>"
    )
    outcome = parse_box_tags(text)
    assert outcome.detections == [
        RawDetection("cat", (10, 20, 30, 40)),
        RawDetection("cat", (50, 60, 70, 80)),
        RawDetection("dog", (1, 2, 3, 4)),
    ]


def test_box_tags_without_label_and_with_bad_numbers() -> None:
    outcome = parse_box_tags("<box>[[1, 2, 3, 4]]</box><box>[[1, 2, 3]]</box>")
    assert outcome.detections == [RawDetection("", (1, 2, 3, 4))]
    assert outcome.skipped_items == 1


@pytest.mark.parametrize("text", ["", "no tags here", "<box>[[1, 2]]</box>"])
def test_unparseable_box_tag_responses(text: str) -> None:
    assert not parse_box_tags(text).parsed


def test_box_tag_none_answer_is_parsed_empty() -> None:
    outcome = parse_box_tags("None")
    assert outcome.parsed
    assert outcome.detections == []


def test_dispatch_selects_parser_by_name() -> None:
    assert parse_response("[[1, 2, 3, 4]]", "json").parsed
    assert parse_response("<box>[[1, 2, 3, 4]]</box>", "box_tags").parsed
    with pytest.raises(ValueError, match="unknown parser"):
        parse_response("", "xml")


def test_number_helpers() -> None:
    assert as_number(True) is None
    assert as_number(" 2.5 ") == 2.5
    assert as_number("x") is None
    assert as_number(None) is None
    assert as_four_numbers([1, 2, 3]) is None
    assert as_four_numbers([1, 2, None, 4]) is None
