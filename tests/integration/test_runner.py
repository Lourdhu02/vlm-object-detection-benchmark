from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from boxbench.adapters.base import ResponseStatus
from boxbench.boxes.profile import load_profile
from boxbench.cache.store import ResponseCache
from boxbench.datasets.loading import load_dataset
from boxbench.metrics.cost import MEASURED, NOT_APPLICABLE, Price
from boxbench.runner.config import ModelEntry
from boxbench.runner.execute import outcomes_from_cache
from boxbench.runner.plan import RunInputs, RunOptions, RunPlan, build_plan, new_run_id
from boxbench.runner.run import (
    flagged_models,
    run_calibration,
    run_models,
    run_warnings,
    score_run,
)
from boxbench.runner.settings import read_run_settings, write_run_settings

LOCAL = "http://127.0.0.1:8000/v1"


def entry(name: str, profile: str, base_url: str = LOCAL, model: str = "fake") -> ModelEntry:
    return ModelEntry(name, "openai-compatible", model, load_profile(profile), base_url)


def plan_for(
    tmp_path: Path,
    coco_dataset: Callable[..., tuple[Path, Path]],
    entries: list[ModelEntry],
    **options: Any,
) -> RunPlan:
    labels, images = coco_dataset(tmp_path / "data", 6)
    dataset = load_dataset(labels, images, None)
    run_options = RunOptions(**{"sample_size": 4, "calibration_size": 2, **options})
    return build_plan(dataset, entries, run_options, new_run_id(datetime.now(UTC)))


def silent(_: str) -> None:
    return None


def full_run(
    plan: RunPlan,
    cache: ResponseCache,
    adapters: dict[str, Any],
    prices: dict[str, Price] | None = None,
) -> Any:
    calibration, checks = run_calibration(plan, cache, adapters, silent)
    outcomes = run_models(plan, cache, adapters, silent, calibration)
    return (
        score_run(plan, outcomes, checks, prices or {}, "start", "end", "0.1.0"),
        outcomes,
        checks,
    )


def test_correct_profile_scores_perfectly_and_wrong_one_is_flagged(
    tmp_path: Path,
    coco_dataset: Callable[..., tuple[Path, Path]],
    fake_detector: Callable[..., Any],
) -> None:
    plan = plan_for(
        tmp_path, coco_dataset, [entry("right", "qwen3-vl@1"), entry("wrong", "gemini@1")]
    )
    adapters = {"right": fake_detector(), "wrong": fake_detector()}
    with ResponseCache(tmp_path / "cache.sqlite", "0.1.0") as cache:
        calibration, checks = run_calibration(plan, cache, adapters, silent)
        assert flagged_models(checks) == ["wrong"]
        wrong_check = checks["wrong"]
        assert wrong_check is not None
        assert wrong_check.best.name == "xy_swapped"
        outcomes = run_models(plan, cache, adapters, silent, calibration)
        result = score_run(plan, outcomes, checks, {}, "s", "e", "0.1.0")
    right, wrong = result.models
    assert adapters["right"].calls == 4
    assert right.accuracy[0].f1_50 == 1.0
    assert right.accuracy[0].ap_50 == 1.0
    assert right.counts.requests == 4
    assert right.counts.boxes_returned == 4
    assert right.cost.status == NOT_APPLICABLE
    assert right.latency.first_request_ms is not None
    assert right.model_version_returned == "fake-model-1"
    assert right.worst == ()
    assert wrong.accuracy[0].f1_50 < 0.5
    assert len(wrong.worst) > 0
    assert any("reading 'xy_swapped'" in warning for warning in result.warnings)
    assert any("unverified" in warning for warning in result.warnings)


def test_rerun_reuses_cache_without_calling_the_model(
    tmp_path: Path,
    coco_dataset: Callable[..., tuple[Path, Path]],
    fake_detector: Callable[..., Any],
) -> None:
    plan = plan_for(tmp_path, coco_dataset, [entry("m", "qwen3-vl@1")])
    with ResponseCache(tmp_path / "cache.sqlite", "0.1.0") as cache:
        full_run(plan, cache, {"m": fake_detector()})
        second = fake_detector()
        result, _, _ = full_run(plan, cache, {"m": second})
    assert second.calls == 0
    assert result.models[0].counts.cache_hits == 4
    assert result.models[0].latency.excluded_cached == 4
    assert result.models[0].latency.median_ms is None


def test_no_cache_option_calls_again_but_reuses_calibration_answers(
    tmp_path: Path,
    coco_dataset: Callable[..., tuple[Path, Path]],
    fake_detector: Callable[..., Any],
) -> None:
    plan = plan_for(tmp_path, coco_dataset, [entry("m", "qwen3-vl@1")], read_cache=False)
    with ResponseCache(tmp_path / "cache.sqlite", "0.1.0") as cache:
        full_run(plan, cache, {"m": fake_detector()})
        second = fake_detector()
        full_run(plan, cache, {"m": second})
    assert second.calls == 4


def test_failures_count_as_zero_predictions_and_are_retried_later(
    tmp_path: Path,
    coco_dataset: Callable[..., tuple[Path, Path]],
    fake_detector: Callable[..., Any],
) -> None:
    plan = plan_for(tmp_path, coco_dataset, [entry("m", "qwen3-vl@1")], calibration_size=0)
    with ResponseCache(tmp_path / "cache.sqlite", "0.1.0") as cache:
        result, _, _ = full_run(plan, cache, {"m": fake_detector(fail_every=2)})
        model = result.models[0]
        assert model.counts.failed == 2
        assert model.accuracy[0].recall_50 == 0.5
        assert model.accuracy[0].precision_50 == 1.0
        assert {failure.status for failure in model.failures} == {"failed"}
        assert len(model.worst) == 2
        retry = fake_detector()
        again, _, _ = full_run(plan, cache, {"m": retry})
    assert retry.calls == 2
    assert again.models[0].accuracy[0].f1_50 == 1.0
    assert "calibration was skipped" in " ".join(result.warnings)


def test_every_request_failing_marks_the_model(
    tmp_path: Path,
    coco_dataset: Callable[..., tuple[Path, Path]],
    fake_detector: Callable[..., Any],
) -> None:
    plan = plan_for(tmp_path, coco_dataset, [entry("m", "qwen3-vl@1")], calibration_size=0)
    with ResponseCache(tmp_path / "cache.sqlite", "0.1.0") as cache:
        result, _, _ = full_run(plan, cache, {"m": fake_detector(status=ResponseStatus.TIMEOUT)})
    assert result.models[0].all_failed
    assert result.models[0].accuracy[0].f1_50 == 0.0
    assert result.models[0].cost.status == "unknown" or not plan.models[0].hosted


def test_unparseable_answers_are_counted(
    tmp_path: Path,
    coco_dataset: Callable[..., tuple[Path, Path]],
    fake_detector: Callable[..., Any],
) -> None:
    plan = plan_for(tmp_path, coco_dataset, [entry("m", "qwen3-vl@1")], calibration_size=0)
    with ResponseCache(tmp_path / "cache.sqlite", "0.1.0") as cache:
        result, _, _ = full_run(plan, cache, {"m": fake_detector(text="I see a box.")})
    model = result.models[0]
    assert model.counts.unparseable == 4
    assert model.failures[0].status == "unparseable"
    assert model.failures[0].raw_text == "I see a box."
    assert not model.all_failed


def test_resized_frame_profile_sends_resized_image_and_maps_back(
    tmp_path: Path,
    coco_dataset: Callable[..., tuple[Path, Path]],
    fake_detector: Callable[..., Any],
) -> None:
    labels, images = coco_dataset(tmp_path / "data", 2, width=1960, height=1000)
    dataset = load_dataset(labels, images, None)
    plan = build_plan(
        dataset,
        [entry("resized", "claude@1", base_url="https://api.example.org")],
        RunOptions(sample_size=None, calibration_size=1),
        "run",
    )
    detector = fake_detector(scale="pixels")
    with ResponseCache(tmp_path / "cache.sqlite", "0.1.0") as cache:
        result, outcomes, checks = full_run(
            plan,
            cache,
            {"resized": detector},
            {"fake": Price("fake", 3.0, 15.0, "USD", "2026-12-18", "https://example.org/p")},
        )
    assert detector.sizes[0] == (1537, 784)
    assert "1537 by 784" in detector.prompts[0]
    model = result.models[0]
    assert model.accuracy[0].f1_50 == 1.0
    assert model.cost.status == MEASURED
    assert model.cost.per_image == pytest.approx((1000 * 3 + 50 * 15) / 1_000_000)
    assert plan.hosted_disclosures()[0].provider_host == "api.example.org:443"
    check = checks["resized"]
    assert check is not None
    assert not check.warning
    assert outcomes["resized"][0].sent_size.width == 1537


def test_repeats_call_each_image_again_and_keep_one_summary_per_repeat(
    tmp_path: Path,
    coco_dataset: Callable[..., tuple[Path, Path]],
    fake_detector: Callable[..., Any],
) -> None:
    plan = plan_for(tmp_path, coco_dataset, [entry("m", "qwen3-vl@1")], repeat=2, concurrency=3)
    detector = fake_detector()
    with ResponseCache(tmp_path / "cache.sqlite", "0.1.0") as cache:
        result, outcomes, _ = full_run(plan, cache, {"m": detector})
    assert detector.calls == 8
    assert len(result.models[0].accuracy) == 2
    assert [item.repeat_index for item in outcomes["m"]] == [0, 1] * 4


def test_run_settings_round_trip_and_rescoring_from_cache(
    tmp_path: Path,
    coco_dataset: Callable[..., tuple[Path, Path]],
    fake_detector: Callable[..., Any],
) -> None:
    plan = plan_for(tmp_path, coco_dataset, [entry("m", "qwen3-vl@1")])
    inputs = RunInputs(
        tmp_path / "data" / "instances.json",
        tmp_path / "data" / "images",
        "coco",
        tmp_path / "models.yaml",
        None,
        tmp_path / "cache.sqlite",
    )
    with ResponseCache(inputs.cache_path, "0.1.0") as cache:
        _, outcomes, _ = full_run(plan, cache, {"m": fake_detector()})
        sampled = [image.image_id for image in plan.sampled]
        calibration = [image.image_id for image in plan.calibration]
        write_run_settings(
            tmp_path, plan.run_id, "s", "e", inputs, plan.options, sampled, calibration, outcomes
        )
        stored = read_run_settings(tmp_path)
        assert stored.sampled_ids == sampled
        assert stored.calibration_ids == calibration
        assert stored.options == plan.options
        assert stored.inputs.cache_path == inputs.cache_path.resolve()
        rebuilt = outcomes_from_cache(stored.responses["m"], cache)
        first = outcomes["m"][0]
        missing = outcomes_from_cache(
            [("x", 0, "nokey", False, first.original_size, first.sent_size)], cache
        )
    assert [item.response for item in rebuilt] == [item.response for item in outcomes["m"]]
    assert missing[0].response.error_message == "response missing from cache"
    assert run_warnings(plan, {}) != []
