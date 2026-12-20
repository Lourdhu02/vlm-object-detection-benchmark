import hashlib
import io
import math
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image

from boxbench.boxes.geometry import ImageSize

QWEN_SMART_RESIZE = "qwen-smart-resize"
ANTHROPIC_FIT = "anthropic-fit"
MAX_ASPECT_RATIO = 200


def _round_by_factor(value: float, factor: int) -> int:
    return round(value / factor) * factor


def _floor_by_factor(value: float, factor: int) -> int:
    return math.floor(value / factor) * factor


def _ceil_by_factor(value: float, factor: int) -> int:
    return math.ceil(value / factor) * factor


def qwen_smart_resize(
    size: ImageSize,
    factor: int = 28,
    min_pixels: int = 56 * 56,
    max_pixels: int = 16384 * 28 * 28,
) -> ImageSize:
    width, height = size.width, size.height
    if max(width, height) / min(width, height) > MAX_ASPECT_RATIO:
        raise ValueError(f"aspect ratio of {width}x{height} exceeds {MAX_ASPECT_RATIO}")
    new_height = max(factor, _round_by_factor(height, factor))
    new_width = max(factor, _round_by_factor(width, factor))
    if new_height * new_width > max_pixels:
        beta = math.sqrt((height * width) / max_pixels)
        new_height = max(factor, _floor_by_factor(height / beta, factor))
        new_width = max(factor, _floor_by_factor(width / beta, factor))
    elif new_height * new_width < min_pixels:
        beta = math.sqrt(min_pixels / (height * width))
        new_height = _ceil_by_factor(height * beta, factor)
        new_width = _ceil_by_factor(width * beta, factor)
    return ImageSize(new_width, new_height)


def _anthropic_fits(width: int, height: int, max_edge: int, max_tokens: int) -> bool:
    tokens = math.ceil(width / 28) * math.ceil(height / 28)
    return (
        math.ceil(width / 28) * 28 <= max_edge
        and math.ceil(height / 28) * 28 <= max_edge
        and tokens <= max_tokens
    )


def anthropic_fit(size: ImageSize, max_edge: int = 1568, max_tokens: int = 1568) -> ImageSize:
    width, height = size.width, size.height
    if _anthropic_fits(width, height, max_edge, max_tokens):
        return size
    if height > width:
        swapped = anthropic_fit(ImageSize(height, width), max_edge, max_tokens)
        return ImageSize(swapped.height, swapped.width)
    aspect_ratio = width / height
    fitting, too_large = 1, width
    while fitting + 1 < too_large:
        middle = (fitting + too_large) // 2
        if _anthropic_fits(middle, max(round(middle / aspect_ratio), 1), max_edge, max_tokens):
            fitting = middle
        else:
            too_large = middle
    return ImageSize(fitting, max(round(fitting / aspect_ratio), 1))


ResizeFunction = Callable[..., ImageSize]

RESIZE_RULES: dict[str, tuple[int, ResizeFunction]] = {
    QWEN_SMART_RESIZE: (1, qwen_smart_resize),
    ANTHROPIC_FIT: (1, anthropic_fit),
}


@dataclass(frozen=True)
class ResizeSpec:
    rule: str
    version: int
    params: Mapping[str, int] = field(default_factory=dict)

    @property
    def identifier(self) -> str:
        return f"{self.rule}@{self.version}"

    def target_size(self, size: ImageSize) -> ImageSize:
        known = RESIZE_RULES.get(self.rule)
        if known is None or known[0] != self.version:
            raise ValueError(f"unknown resize rule {self.identifier}")
        return known[1](size, **dict(self.params))


@dataclass(frozen=True)
class ImageDescription:
    path: Path
    original_sha256: str
    original_size: ImageSize
    sent_size: ImageSize
    resize_rule: str | None


@dataclass(frozen=True)
class PreparedImage:
    data: bytes
    media_type: str
    original_sha256: str
    original_size: ImageSize
    sent_size: ImageSize
    resize_rule: str | None


SENDABLE_FORMATS = {"JPEG": "image/jpeg", "PNG": "image/png"}


def _encode(image: Image.Image, source_format: str | None) -> tuple[bytes, str]:
    buffer = io.BytesIO()
    if source_format == "JPEG":
        image.convert("RGB").save(buffer, format="JPEG", quality=95)
        return buffer.getvalue(), "image/jpeg"
    if image.mode not in ("RGB", "RGBA", "L", "LA"):
        image = image.convert("RGBA" if "A" in image.getbands() else "RGB")
    image.save(buffer, format="PNG")
    return buffer.getvalue(), "image/png"


def describe_image(path: Path, resize: ResizeSpec | None) -> ImageDescription:
    original_bytes = path.read_bytes()
    with Image.open(io.BytesIO(original_bytes)) as image:
        original_size = ImageSize(image.width, image.height)
    return ImageDescription(
        path=path,
        original_sha256=hashlib.sha256(original_bytes).hexdigest(),
        original_size=original_size,
        sent_size=resize.target_size(original_size) if resize else original_size,
        resize_rule=resize.identifier if resize else None,
    )


def encode_for_sending(description: ImageDescription) -> PreparedImage:
    original_bytes = description.path.read_bytes()
    sent_size = description.sent_size
    with Image.open(io.BytesIO(original_bytes)) as image:
        source_format = image.format
        if sent_size == description.original_size and source_format in SENDABLE_FORMATS:
            data, media_type = original_bytes, SENDABLE_FORMATS[source_format]
        elif sent_size == description.original_size:
            image.load()
            data, media_type = _encode(image, source_format)
        else:
            resized = image.resize((sent_size.width, sent_size.height), Image.Resampling.BICUBIC)
            data, media_type = _encode(resized, source_format)
    return PreparedImage(
        data=data,
        media_type=media_type,
        original_sha256=description.original_sha256,
        original_size=description.original_size,
        sent_size=sent_size,
        resize_rule=description.resize_rule,
    )


def prepare_image(path: Path, resize: ResizeSpec | None) -> PreparedImage:
    return encode_for_sending(describe_image(path, resize))
