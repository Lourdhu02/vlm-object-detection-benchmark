from pathlib import Path

import pytest

from boxbench.runner.config import load_models_file, load_prices_file
from boxbench.runner.plan import model_plan

EXAMPLES = Path(__file__).resolve().parents[2] / "examples"


@pytest.mark.parametrize("name", ["models.local.example.yaml", "models.mixed.example.yaml"])
def test_example_models_files_load(name: str) -> None:
    entries = load_models_file(EXAMPLES / name)
    assert entries
    assert not model_plan(entries[0]).hosted


def test_mixed_example_marks_hosted_models() -> None:
    plans = [
        model_plan(entry) for entry in load_models_file(EXAMPLES / "models.mixed.example.yaml")
    ]
    assert [plan.hosted for plan in plans] == [False, False, True, True]


def test_example_prices_file_loads() -> None:
    prices = load_prices_file(EXAMPLES / "prices.example.yaml")
    assert set(prices) == {"your-gemini-model-id", "your-claude-model-id"}
    assert all(price.checked_on == "2026-12-18" for price in prices.values())
