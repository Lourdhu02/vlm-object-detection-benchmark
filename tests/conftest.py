import io
import json
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from PIL import Image, ImageChops, ImageDraw

from boxbench.adapters.base import AdapterRequest, AdapterResponse, ResponseStatus

BACKGROUND = (235, 235, 235)
SHAPE = (30, 90, 200)


@pytest.fixture
def write_image() -> Callable[..., Path]:
    def writer(
        path: Path,
        width: int = 64,
        height: int = 48,
        rectangles: list[tuple[int, int, int, int]] | None = None,
        image_format: str | None = None,
        orientation: int | None = None,
    ) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        image = Image.new("RGB", (width, height), BACKGROUND)
        draw = ImageDraw.Draw(image)
        for x_min, y_min, x_max, y_max in rectangles or []:
            draw.rectangle((x_min, y_min, x_max - 1, y_max - 1), fill=SHAPE)
        suffix = path.suffix.lower()
        save_format = image_format or ("JPEG" if suffix in (".jpg", ".jpeg") else "PNG")
        if orientation is not None:
            exif = Image.Exif()
            exif[0x0112] = orientation
            image.save(path, format=save_format, exif=exif)
        else:
            image.save(path, format=save_format)
        return path

    return writer


RECTANGLES = [
    (10, 10, 40, 30),
    (60, 20, 110, 70),
    (5, 40, 50, 90),
    (70, 5, 115, 35),
    (30, 30, 90, 80),
    (15, 60, 65, 95),
    (80, 50, 118, 95),
    (40, 5, 100, 45),
]


@pytest.fixture
def coco_dataset(write_image: Callable[..., Path]) -> Callable[..., tuple[Path, Path]]:
    def build(root: Path, count: int = 6, width: int = 120, height: int = 100) -> tuple[Path, Path]:
        images_dir = root / "images"
        images: list[dict[str, Any]] = []
        annotations: list[dict[str, Any]] = []
        for index in range(count):
            x_min, y_min, x_max, y_max = RECTANGLES[index % len(RECTANGLES)]
            name = f"img{index + 1:03d}.png"
            write_image(images_dir / name, width, height, [(x_min, y_min, x_max, y_max)])
            images.append({"id": index + 1, "file_name": name, "width": width, "height": height})
            annotations.append(
                {
                    "id": index + 1,
                    "image_id": index + 1,
                    "category_id": 1,
                    "bbox": [x_min, y_min, x_max - x_min, y_max - y_min],
                    "iscrowd": 0,
                }
            )
        labels = root / "instances.json"
        labels.write_text(
            json.dumps(
                {
                    "images": images,
                    "annotations": annotations,
                    "categories": [{"id": 1, "name": "box"}, {"id": 2, "name": "circle"}],
                }
            ),
            encoding="utf-8",
        )
        return labels, images_dir

    return build


def shape_bounds(image_bytes: bytes) -> tuple[int, int, int, int, int, int]:
    with Image.open(io.BytesIO(image_bytes)) as image:
        red, _, blue = image.convert("RGB").split()
        mask = ImageChops.multiply(
            blue.point(lambda value: 255 if value > 150 else 0),
            red.point(lambda value: 255 if value < 120 else 0),
        )
        bounds = mask.getbbox() or (0, 0, 0, 0)
        return (*bounds, image.width, image.height)


@dataclass
class FakeDetector:
    label: str = "box"
    order: str = "xyxy"
    scale: str = "per_mille"
    status: ResponseStatus = ResponseStatus.OK
    text: str | None = None
    fail_every: int = 0
    input_tokens: int | None = 1000
    output_tokens: int | None = 50
    calls: int = 0
    prompts: list[str] = field(default_factory=list)
    sizes: list[tuple[int, int]] = field(default_factory=list)

    def answer(self, image_bytes: bytes) -> str:
        x_min, y_min, x_max, y_max, width, height = shape_bounds(image_bytes)
        if self.scale == "per_mille":
            values = [
                x_min / width * 1000,
                y_min / height * 1000,
                x_max / width * 1000,
                y_max / height * 1000,
            ]
        else:
            values = [float(x_min), float(y_min), float(x_max), float(y_max)]
        if self.order == "yxyx":
            values = [values[1], values[0], values[3], values[2]]
        return json.dumps([{"bbox_2d": [round(v, 2) for v in values], "label": self.label}])

    def send(self, request: AdapterRequest) -> AdapterResponse:
        self.calls += 1
        self.prompts.append(request.prompt)
        with Image.open(io.BytesIO(request.image)) as image:
            self.sizes.append(image.size)
        now = datetime.now(UTC).isoformat()
        failing = self.status is not ResponseStatus.OK or (
            self.fail_every and self.calls % self.fail_every == 0
        )
        if failing:
            status = (
                self.status if self.status is not ResponseStatus.OK else ResponseStatus.HTTP_ERROR
            )
            return AdapterResponse(
                status, None, None, None, None, None, now, now, 3.0, "HTTP 503: down", 3
            )
        text = self.text if self.text is not None else self.answer(request.image)
        return AdapterResponse(
            ResponseStatus.OK,
            text,
            "fake-model-1",
            self.input_tokens,
            self.output_tokens,
            None,
            now,
            now,
            5.0 + self.calls,
            None,
            0,
        )


@pytest.fixture
def fake_detector() -> Callable[..., FakeDetector]:
    return FakeDetector
