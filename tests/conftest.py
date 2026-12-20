from collections.abc import Callable
from pathlib import Path

import pytest
from PIL import Image, ImageDraw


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
        image = Image.new("RGB", (width, height), (235, 235, 235))
        draw = ImageDraw.Draw(image)
        for x_min, y_min, x_max, y_max in rectangles or []:
            draw.rectangle((x_min, y_min, x_max - 1, y_max - 1), fill=(30, 90, 200))
        save_format = image_format or (
            "JPEG" if path.suffix.lower() in (".jpg", ".jpeg") else "PNG"
        )
        if orientation is not None:
            exif = Image.Exif()
            exif[0x0112] = orientation
            image.save(path, format=save_format, exif=exif)
        else:
            image.save(path, format=save_format)
        return path

    return writer
