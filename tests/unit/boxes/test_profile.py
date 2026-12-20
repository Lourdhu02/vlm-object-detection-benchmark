from pathlib import Path

import pytest

from boxbench.boxes.conversion import CoordinateOrder, CoordinateScale, ReferenceFrame
from boxbench.boxes.geometry import ImageSize
from boxbench.boxes.profile import (
    ProfileError,
    builtin_profile_names,
    list_profiles,
    load_profile,
    profile_from_mapping,
    render_prompt,
)

VALID = {
    "name": "custom",
    "version": 1,
    "order": "xyxy",
    "scale": "unit",
    "frame": "original",
    "parser": "json",
    "prompt": "find $classes",
    "source": "https://example.org/doc",
    "evidence": "[I]",
}


def test_builtin_profiles_load_and_are_unverified() -> None:
    names = builtin_profile_names()
    assert "qwen3-vl@1" in names
    assert "gemini@1" in names
    assert "claude@1" in names
    for profile in list_profiles():
        assert profile.reference in names
        assert not profile.verified
        assert profile.source.startswith("https://")


def test_gemini_profile_is_y_first_per_mille() -> None:
    profile = load_profile("gemini@1")
    assert profile.convention.order is CoordinateOrder.YXYX
    assert profile.convention.scale is CoordinateScale.PER_MILLE
    assert profile.convention.frame is ReferenceFrame.ORIGINAL
    assert profile.json_output
    assert profile.resize is None


def test_anthropic_profile_uses_pixels_on_resized_frame() -> None:
    profile = load_profile("claude@1")
    assert profile.convention.scale is CoordinateScale.PIXELS
    assert profile.convention.frame is ReferenceFrame.SENT
    assert profile.resize is not None
    assert profile.resize.identifier == "anthropic-fit@1"
    assert profile.resize.target_size(ImageSize(1920, 1080)) == ImageSize(1456, 819)


def test_prompt_lists_classes_and_sent_size() -> None:
    prompt = load_profile("claude@1").render_prompt(["cat", "dog"], ImageSize(640, 480))
    assert "cat, dog" in prompt
    assert "640 by 480" in prompt


def test_prompt_override_replaces_template() -> None:
    profile = load_profile("qwen3-vl@1")
    assert profile.render_prompt(["cat"], ImageSize(1, 1), "boxes for $classes") == "boxes for cat"


def test_prompt_with_unknown_placeholder_is_an_error() -> None:
    with pytest.raises(ProfileError, match="unknown placeholder"):
        render_prompt("find $things", ["cat"], ImageSize(1, 1))


def test_reference_without_version_is_rejected() -> None:
    with pytest.raises(ProfileError, match="needs a version"):
        load_profile("gemini")


def test_unknown_reference_lists_builtin_profiles() -> None:
    with pytest.raises(ProfileError, match="Built-in profiles"):
        load_profile("gemini@9")


def test_loads_profile_file_relative_to_base_dir(tmp_path: Path) -> None:
    (tmp_path / "mine.yaml").write_text(
        "name: mine\nversion: 2\norder: cxcywh\nscale: unit\nframe: original\n"
        "parser: json\nprompt: find $classes\nsource: https://example.org\nevidence: '[I]'\n",
        encoding="utf-8",
    )
    profile = load_profile("mine.yaml", base_dir=tmp_path)
    assert profile.reference == "mine@2"
    assert profile.convention.order is CoordinateOrder.CXCYWH


def test_missing_profile_file_is_an_error(tmp_path: Path) -> None:
    with pytest.raises(ProfileError, match="cannot read profile file"):
        load_profile("absent.yaml", base_dir=tmp_path)


def test_invalid_yaml_profile_file_is_an_error(tmp_path: Path) -> None:
    (tmp_path / "bad.yaml").write_text("name: [unclosed", encoding="utf-8")
    with pytest.raises(ProfileError, match="not valid YAML"):
        load_profile(str(tmp_path / "bad.yaml"))


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"order": "xxyy"}, "'order' must be one of"),
        ({"parser": "xml"}, "'parser' must be one of"),
        ({"version": "one"}, "'version' must be an integer"),
        ({"frame": "sent"}, "needs a resize rule"),
        ({"resize": {"rule": "nearest", "version": 1}}, "unknown resize rule"),
        ({"resize": "big"}, "must be a mapping"),
        (
            {"resize": {"rule": "anthropic-fit", "version": 1, "params": {"max_edge": "x"}}},
            "must map names to integers",
        ),
        ({"prompt": None}, "missing 'prompt'"),
    ],
)
def test_invalid_profile_fields_are_rejected(changes: dict[str, object], message: str) -> None:
    data = {**VALID, **changes}
    with pytest.raises(ProfileError, match=message):
        profile_from_mapping(data, "test")


def test_profile_must_be_a_mapping() -> None:
    with pytest.raises(ProfileError, match="must be a mapping"):
        profile_from_mapping(["a"], "test")
