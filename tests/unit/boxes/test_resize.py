import io
from collections.abc import Callable
from pathlib import Path

import pytest
from PIL import Image

from boxbench.boxes.geometry import ImageSize
from boxbench.boxes.resize import (
    ANTHROPIC_FIT,
    QWEN_SMART_RESIZE,
    ResizeSpec,
    anthropic_fit,
    prepare_image,
    qwen_smart_resize,
)


def test_anthropic_fit_matches_published_a4_example() -> None:
    assert anthropic_fit(ImageSize(1075, 1520)) == ImageSize(924, 1307)


def test_anthropic_fit_matches_published_screenshot_example() -> None:
    assert anthropic_fit(ImageSize(1920, 1080)) == ImageSize(1456, 819)


def test_anthropic_fit_keeps_small_image() -> None:
    assert anthropic_fit(ImageSize(640, 480)) == ImageSize(640, 480)


def test_anthropic_high_resolution_tier_keeps_a4_scan() -> None:
    assert anthropic_fit(ImageSize(1075, 1520), max_edge=2576, max_tokens=4784) == ImageSize(
        1075, 1520
    )


def test_anthropic_fit_limits_long_panorama_by_edge() -> None:
    size = anthropic_fit(ImageSize(4000, 400))
    assert size.width <= 1568
    assert size.height >= 1


def test_qwen_smart_resize_rounds_to_multiples_of_28() -> None:
    assert qwen_smart_resize(ImageSize(640, 480)) == ImageSize(644, 476)


def test_qwen_smart_resize_scales_down_above_max_pixels() -> None:
    size = qwen_smart_resize(ImageSize(4000, 3000), max_pixels=1280 * 28 * 28)
    assert size.width % 28 == 0
    assert size.height % 28 == 0
    assert size.width * size.height <= 1280 * 28 * 28
    assert size == ImageSize(1148, 840)


def test_qwen_smart_resize_scales_up_below_min_pixels() -> None:
    assert qwen_smart_resize(ImageSize(20, 20)) == ImageSize(56, 56)


def test_qwen_smart_resize_rejects_extreme_aspect_ratio() -> None:
    with pytest.raises(ValueError, match="aspect ratio"):
        qwen_smart_resize(ImageSize(10000, 10))


def test_resize_spec_identifier_and_target() -> None:
    spec = ResizeSpec(ANTHROPIC_FIT, 1, {"max_edge": 1568, "max_tokens": 1568})
    assert spec.identifier == "anthropic-fit@1"
    assert spec.target_size(ImageSize(1920, 1080)) == ImageSize(1456, 819)


def test_resize_spec_rejects_unknown_rule_or_version() -> None:
    with pytest.raises(ValueError, match="unknown resize rule"):
        ResizeSpec("nearest", 1).target_size(ImageSize(10, 10))
    with pytest.raises(ValueError, match="unknown resize rule"):
        ResizeSpec(QWEN_SMART_RESIZE, 2).target_size(ImageSize(10, 10))


def test_prepare_image_without_resize_sends_original_bytes(
    tmp_path: Path, write_image: Callable[..., Path]
) -> None:
    path = write_image(tmp_path / "a.png", 64, 48)
    prepared = prepare_image(path, None)
    assert prepared.data == path.read_bytes()
    assert prepared.media_type == "image/png"
    assert prepared.sent_size == ImageSize(64, 48)
    assert prepared.original_size == ImageSize(64, 48)
    assert prepared.resize_rule is None
    assert len(prepared.original_sha256) == 64


def test_prepare_image_resizes_jpeg_to_rule_size(
    tmp_path: Path, write_image: Callable[..., Path]
) -> None:
    path = write_image(tmp_path / "a.jpg", 1920, 1080)
    prepared = prepare_image(path, ResizeSpec(ANTHROPIC_FIT, 1))
    assert prepared.media_type == "image/jpeg"
    assert prepared.sent_size == ImageSize(1456, 819)
    assert prepared.resize_rule == "anthropic-fit@1"
    with Image.open(io.BytesIO(prepared.data)) as sent:
        assert sent.size == (1456, 819)


def test_prepare_image_converts_other_formats_to_png(
    tmp_path: Path, write_image: Callable[..., Path]
) -> None:
    path = write_image(tmp_path / "a.bmp", 30, 20, image_format="BMP")
    prepared = prepare_image(path, None)
    assert prepared.media_type == "image/png"
    assert prepared.data.startswith(b"\x89PNG")
