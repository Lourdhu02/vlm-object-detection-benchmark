from pathlib import Path

from boxbench.boxes.geometry import ImageSize
from boxbench.datasets.model import ImageRecord, image_sort_key
from boxbench.datasets.sampling import calibration_subset, sample_images


def records(count: int) -> list[ImageRecord]:
    return [
        ImageRecord(str(index), Path(f"{index}.png"), ImageSize(10, 10), ())
        for index in range(count, 0, -1)
    ]


def ids(items: list[ImageRecord]) -> list[str]:
    return [item.image_id for item in items]


def test_same_seed_gives_same_sample() -> None:
    first = sample_images(records(50), 10, seed=3)
    second = sample_images(list(reversed(records(50))), 10, seed=3)
    assert ids(first) == ids(second)
    assert len(first) == 10


def test_different_seed_gives_different_sample() -> None:
    assert ids(sample_images(records(50), 10, 1)) != ids(sample_images(records(50), 10, 2))


def test_sample_is_sorted_by_numeric_id() -> None:
    sample = ids(sample_images(records(12), None, 0))
    assert sample == [str(index) for index in range(1, 13)]


def test_sample_larger_than_dataset_uses_every_image() -> None:
    assert len(sample_images(records(5), 50, 0)) == 5


def test_calibration_subset_is_inside_sample_and_stable() -> None:
    sample = sample_images(records(30), 20, 0)
    subset = calibration_subset(sample, 5, 0)
    assert len(subset) == 5
    assert set(ids(subset)) <= set(ids(sample))
    assert ids(subset) == ids(calibration_subset(sample, 5, 0))


def test_calibration_subset_sizes() -> None:
    sample = sample_images(records(3), None, 0)
    assert calibration_subset(sample, 0, 0) == []
    assert ids(calibration_subset(sample, 10, 0)) == ["1", "2", "3"]


def test_image_sort_key_puts_numbers_before_names() -> None:
    assert sorted(["b", "10", "2", "a"], key=image_sort_key) == ["2", "10", "a", "b"]
