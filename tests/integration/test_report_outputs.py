import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

from PIL import Image

from boxbench.boxes.profile import load_profile
from boxbench.cache.store import ResponseCache
from boxbench.datasets.loading import load_dataset
from boxbench.report.html_report import SCOPE_LINE, write_report
from boxbench.report.results_json import RESULTS_SCHEMA_VERSION, build_results, write_results
from boxbench.runner.config import ModelEntry
from boxbench.runner.plan import RunOptions, build_plan
from boxbench.runner.run import RunResult, run_calibration, run_models, score_run


def silent(_: str) -> None:
    return None


def make_result(
    tmp_path: Path,
    coco_dataset: Callable[..., tuple[Path, Path]],
    adapters: dict[str, Any],
    repeat: int = 1,
) -> RunResult:
    labels, images = coco_dataset(tmp_path / "data", 4, width=300)
    dataset = load_dataset(labels, images, None)
    entries = [
        ModelEntry(
            name,
            "openai-compatible",
            name,
            load_profile("qwen3-vl@1"),
            "http://127.0.0.1:8000/v1/secret/path",
            notes="synthetic",
        )
        for name in adapters
    ]
    plan = build_plan(dataset, entries, RunOptions(sample_size=None, repeat=repeat), "run-1")
    with ResponseCache(tmp_path / "cache.sqlite", "0.1.0") as cache:
        calibration, checks = run_calibration(plan, cache, adapters, silent)
        outcomes = run_models(plan, cache, adapters, silent, calibration)
    return score_run(plan, outcomes, checks, {}, "2026-12-20T10:00", "2026-12-20T10:05", "0.1.0")


def test_results_json_follows_schema_and_hides_urls(
    tmp_path: Path,
    coco_dataset: Callable[..., tuple[Path, Path]],
    fake_detector: Callable[..., Any],
) -> None:
    result = make_result(
        tmp_path, coco_dataset, {"good": fake_detector(), "swapped": fake_detector(order="yxyx")}
    )
    out = tmp_path / "out"
    out.mkdir()
    path = write_results(result, out)
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["schema_version"] == RESULTS_SCHEMA_VERSION
    assert data["tool_version"] == "0.1.0"
    run = data["run"]
    assert run["sampled_image_ids"] == ["1", "2", "3", "4"]
    assert run["class_names"] == ["box", "circle"]
    assert run["matching_method"] == "greedy_iou_per_class"
    assert run["sample_size"] == "all"
    good, swapped = data["models"]
    assert good["metrics"]["f1_50"] == 1.0
    assert good["metrics"]["rank_method"] == "listing_order"
    assert good["metrics"]["per_class"][0]["class_name"] == "box"
    assert good["profile"]["verified"] is False
    assert good["cost"]["status"] == "not_applicable"
    assert good["settings"]["notes"] == "synthetic"
    assert good["endpoint_host"] == "127.0.0.1:8000"
    assert swapped["profile_check"]["warning"] is True
    assert swapped["worst_failures"]
    text = path.read_text(encoding="utf-8")
    assert "secret/path" not in text
    assert "base64" not in text


def test_repeats_report_mean_min_max(
    tmp_path: Path,
    coco_dataset: Callable[..., tuple[Path, Path]],
    fake_detector: Callable[..., Any],
) -> None:
    result = make_result(tmp_path, coco_dataset, {"m": fake_detector(fail_every=3)}, repeat=2)
    metrics = build_results(result)["models"][0]["metrics"]
    assert set(metrics["f1_50"]) == {"mean", "min", "max"}
    assert metrics["repeats"] == 2
    assert metrics["f1_50"]["min"] <= metrics["f1_50"]["mean"] <= metrics["f1_50"]["max"]


def test_html_report_embeds_overlays_and_escapes_model_text(
    tmp_path: Path,
    coco_dataset: Callable[..., tuple[Path, Path]],
    fake_detector: Callable[..., Any],
) -> None:
    result = make_result(
        tmp_path,
        coco_dataset,
        {
            "good": fake_detector(),
            "swapped": fake_detector(order="yxyx", label="<script>x</script>"),
            "talker": fake_detector(text="<b>no boxes</b>"),
        },
    )
    out = tmp_path / "out"
    out.mkdir()
    path = write_report(result, out)
    html = path.read_text(encoding="utf-8")
    for section in (
        "Run summary",
        "Ranking",
        "Data leaving this machine",
        "Profile check",
        "Per class",
        "Worst failures",
        "Failed and unparseable responses",
        "Reproducibility",
        "Warnings",
    ):
        assert f"<h2>{section}</h2>" in html
    assert SCOPE_LINE in html
    assert "<script>" not in html
    assert "&lt;b&gt;no boxes&lt;/b&gt;" in html
    assert "data:image/png;base64," in html
    assert "No images were sent to hosted providers." in html
    overlays = sorted((out / "overlays").iterdir())
    assert overlays
    with Image.open(overlays[0]) as overlay:
        assert overlay.format == "PNG"
        assert max(overlay.size) <= 800
    assert "http://" not in html.replace("http://127.0.0.1:8000/v1/secret/path", "LEAK")
    assert "LEAK" not in html
