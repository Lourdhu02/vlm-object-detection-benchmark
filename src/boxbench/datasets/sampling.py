import random
from collections.abc import Sequence

from boxbench.datasets.model import ImageRecord, image_sort_key


def _sorted(records: Sequence[ImageRecord]) -> list[ImageRecord]:
    return sorted(records, key=lambda record: image_sort_key(record.image_id))


def sample_images(records: Sequence[ImageRecord], size: int | None, seed: int) -> list[ImageRecord]:
    ordered = _sorted(records)
    if size is None or size >= len(ordered):
        return ordered
    chosen = random.Random(seed).sample(ordered, size)
    return _sorted(chosen)


def calibration_subset(sampled: Sequence[ImageRecord], size: int, seed: int) -> list[ImageRecord]:
    ordered = _sorted(sampled)
    if size <= 0:
        return []
    if size >= len(ordered):
        return ordered
    chosen = random.Random(f"calibration-{seed}").sample(ordered, size)
    return _sorted(chosen)
