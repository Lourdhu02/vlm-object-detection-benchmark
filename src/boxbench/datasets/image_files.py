from dataclasses import dataclass
from pathlib import Path

from PIL import Image, UnidentifiedImageError

from boxbench.boxes.geometry import ImageSize

EXIF_ORIENTATION_TAG = 0x0112


@dataclass(frozen=True)
class ImageInfo:
    size: ImageSize
    orientation: int | None


def read_image_info(path: Path) -> ImageInfo | None:
    try:
        with Image.open(path) as image:
            orientation = image.getexif().get(EXIF_ORIENTATION_TAG)
            return ImageInfo(
                ImageSize(image.width, image.height),
                int(orientation) if orientation is not None else None,
            )
    except (OSError, UnidentifiedImageError, ValueError):
        return None
