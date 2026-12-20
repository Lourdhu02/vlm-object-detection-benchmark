import io
import json
import sqlite3
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx
import pytest

from boxbench.adapters.base import AdapterRequest, AdapterResponse
from boxbench.cli.environment import Environment
from boxbench.cli.main import main
from boxbench.runner.execute import Adapter
from boxbench.runner.plan import ModelPlan

SECRET = "secret-value-123"


@dataclass
class Harness:
    tmp_path: Path
    detectors: dict[str, Any]
    answers: list[str] = field(default_factory=list)
    interactive: bool = False
    keys_seen: list[str | None] = field(default_factory=list)
    stdout: io.StringIO = field(default_factory=io.StringIO)
    stderr: io.StringIO = field(default_factory=io.StringIO)

    def factory(self, model: ModelPlan, api_key: str | None, client: httpx.Client) -> Adapter:
        self.keys_seen.append(api_key)
        detector: Adapter = self.detectors[model.name]
        return detector

    def environment(self) -> Environment:
        answers = iter(self.answers)
        return Environment(
            environ={"FAKE_KEY": SECRET},
            stdout=self.stdout,
            stderr=self.stderr,
            is_interactive=lambda: self.interactive,
            ask=lambda _: next(answers),
            adapter_factory=self.factory,
        )

    def run(self, *argv: str) -> int:
        self.stdout.seek(0)
        self.stdout.truncate()
        self.stderr.seek(0)
        self.stderr.truncate()
        return main(list(argv), self.environment())


LOCAL_URL = "http://127.0.0.1:8000/v1"


def model_line(name: str) -> str:
    if name == "hosted":
        fields = "adapter: anthropic, model: m3, profile: qwen3-vl@1, api_key_env: FAKE_KEY"
    elif name == "swapped":
        fields = (
            f"adapter: openai-compatible, base_url: '{LOCAL_URL}', model: m2, profile: gemini@1"
        )
    else:
        fields = (
            f"adapter: openai-compatible, base_url: '{LOCAL_URL}', model: m1, profile: qwen3-vl@1"
        )
    return f"- {{name: {name}, {fields}}}\n"


@pytest.fixture
def workspace(
    tmp_path: Path,
    coco_dataset: Callable[..., tuple[Path, Path]],
    fake_detector: Callable[..., Any],
) -> Callable[..., tuple[Harness, list[str]]]:
    labels, images = coco_dataset(tmp_path / "data", 6, width=300)

    def build(names: list[str], **detector_options: Any) -> tuple[Harness, list[str]]:
        models = tmp_path / "models.yaml"
        models.write_text("".join(model_line(name) for name in names), encoding="utf-8")
        harness = Harness(tmp_path, {name: fake_detector(**detector_options) for name in names})
        base = [
            "--labels",
            str(labels),
            "--images",
            str(images),
            "--models",
            str(models),
            "--cache",
            str(tmp_path / "cache.sqlite"),
            "--sample",
            "4",
            "--calibration",
            "2",
        ]
        return harness, base

    return build


Workspace = Callable[..., tuple[Harness, list[str]]]


def test_run_writes_results_report_log_and_settings(workspace: Workspace, tmp_path: Path) -> None:
    harness, base = workspace(["local"])
    out = tmp_path / "out"
    assert harness.run("run", *base, "--out", str(out)) == 0
    assert (out / "results.json").is_file()
    assert (out / "report.html").is_file()
    assert (out / "run-settings.json").is_file()
    log = (out / "run.log").read_text(encoding="utf-8")
    assert "local" in log
    printed = harness.stdout.getvalue()
    assert "F1@0.5" in printed
    assert "1.000" in printed
    assert f"results: {out / 'results.json'}" in printed
    data = json.loads((out / "results.json").read_text(encoding="utf-8"))
    assert data["models"][0]["counts"]["requests"] == 4


def test_default_output_folder_uses_run_id(
    workspace: Workspace, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    harness, base = workspace(["local"])
    monkeypatch.chdir(tmp_path)
    assert harness.run("run", *base, "--json-only", "--quiet") == 0
    runs = list((tmp_path / "boxbench-runs").iterdir())
    assert len(runs) == 1
    assert (runs[0] / "results.json").is_file()
    assert not (runs[0] / "report.html").exists()
    assert harness.stderr.getvalue() == ""
    assert harness.stdout.getvalue().startswith("results: ")


def test_fail_under_threshold_gives_exit_code_1(workspace: Workspace, tmp_path: Path) -> None:
    harness, base = workspace(["local"], fail_every=2)
    out = ["--out", str(tmp_path / "out"), "--calibration", "0"]
    assert harness.run("run", *base, *out, "--fail-under", "recall_50=0.9") == 1
    assert "below threshold" in harness.stderr.getvalue()
    assert harness.run("run", *base, *out, "--fail-under", "local:precision_50=0.9") == 0
    assert harness.run("run", *base, *out, "--fail-under", "other:f1_50=0.1") == 1


@pytest.mark.parametrize("value", ["f1=0.5", "f1_50", "f1_50=high", "x:speed=1"])
def test_bad_fail_under_is_a_usage_error(workspace: Workspace, value: str) -> None:
    harness, base = workspace(["local"])
    assert harness.run("run", *base, "--fail-under", value) == 2


def test_hosted_model_needs_confirmation(workspace: Workspace, tmp_path: Path) -> None:
    harness, base = workspace(["hosted"])
    out = ["--out", str(tmp_path / "out")]
    assert harness.run("run", *base, *out) == 2
    assert "pass --yes" in harness.stderr.getvalue()
    assert "sends 4 images to hosted provider api.anthropic.com:443" in harness.stderr.getvalue()
    harness.interactive = True
    harness.answers = ["n"]
    assert harness.run("run", *base, *out) == 2
    harness.answers = ["y"]
    assert harness.run("run", *base, *out) == 0
    assert harness.keys_seen[-1] == SECRET


def test_api_key_never_reaches_outputs(workspace: Workspace, tmp_path: Path) -> None:
    harness, base = workspace(["hosted"])
    out = tmp_path / "out"
    assert harness.run("run", *base, "--out", str(out), "--yes") == 0
    for path in [*out.rglob("*"), tmp_path / "cache.sqlite"]:
        if path.is_file():
            assert SECRET.encode() not in path.read_bytes()
    assert SECRET not in harness.stdout.getvalue() + harness.stderr.getvalue()


def test_missing_key_variable_is_exit_code_4(workspace: Workspace) -> None:
    harness, base = workspace(["hosted"])
    environment = harness.environment()
    environment.environ = {}
    assert main(["run", *base, "--yes"], environment) == 4


def test_invalid_models_file_is_exit_code_4(workspace: Workspace, tmp_path: Path) -> None:
    harness, base = workspace(["local"])
    (tmp_path / "models.yaml").write_text("- {name: a}\n", encoding="utf-8")
    assert harness.run("run", *base) == 4


def test_profile_warning_stops_with_exit_code_5(workspace: Workspace, tmp_path: Path) -> None:
    harness, base = workspace(["swapped"])
    out = ["--out", str(tmp_path / "out")]
    assert harness.run("run", *base, *out) == 5
    assert "xy_swapped" in harness.stdout.getvalue()
    assert harness.detectors["swapped"].calls == 2
    assert harness.run("run", *base, *out, "--continue-on-profile-warning") == 0
    assert harness.detectors["swapped"].calls == 4


def test_every_request_failing_is_exit_code_6(workspace: Workspace, tmp_path: Path) -> None:
    harness, base = workspace(["local"], fail_every=1)
    out = tmp_path / "out"
    assert harness.run("run", *base, "--out", str(out), "--calibration", "0") == 6
    assert (out / "results.json").is_file()


def test_newer_cache_schema_is_exit_code_7(workspace: Workspace, tmp_path: Path) -> None:
    harness, base = workspace(["local"])
    cache = tmp_path / "cache.sqlite"
    with sqlite3.connect(cache) as connection:
        connection.execute("CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT)")
        connection.execute("INSERT INTO meta VALUES ('schema_version', '2')")
    connection.close()
    assert harness.run("run", *base, "--out", str(tmp_path / "out")) == 7
    assert harness.run("cache", "info", "--cache", str(cache)) == 7


def test_interruption_keeps_finished_responses(
    workspace: Workspace, tmp_path: Path, fake_detector: Callable[..., Any]
) -> None:
    harness, base = workspace(["local"])
    detector = harness.detectors["local"]
    original_send = detector.send

    def interrupting_send(request: AdapterRequest) -> AdapterResponse:
        if detector.calls >= 2:
            raise KeyboardInterrupt
        response: AdapterResponse = original_send(request)
        return response

    detector.send = interrupting_send
    out = ["--out", str(tmp_path / "out"), "--calibration", "0"]
    assert harness.run("run", *base, *out) == 130
    assert "interrupted" in harness.stderr.getvalue()
    harness.detectors["local"] = fake_detector()
    assert harness.run("run", *base, *out) == 0
    assert harness.detectors["local"].calls == 2


def test_report_rescores_from_cache_without_models(workspace: Workspace, tmp_path: Path) -> None:
    harness, base = workspace(["local"])
    run_dir = tmp_path / "run"
    assert harness.run("run", *base, "--out", str(run_dir)) == 0
    harness.detectors.clear()
    rescored = tmp_path / "rescored"
    assert harness.run("report", "--run", str(run_dir), "--out", str(rescored)) == 0
    first = json.loads((run_dir / "results.json").read_text(encoding="utf-8"))
    second = json.loads((rescored / "results.json").read_text(encoding="utf-8"))
    assert second["models"][0]["metrics"] == first["models"][0]["metrics"]
    assert second["run"]["sampled_image_ids"] == first["run"]["sampled_image_ids"]
    assert (rescored / "report.html").is_file()
    assert harness.run("report", "--run", str(tmp_path / "absent")) == 2


def test_check_profile_command(workspace: Workspace) -> None:
    harness, base = workspace(["local", "swapped"])
    assert harness.run("check-profile", *base) == 5
    printed = harness.stdout.getvalue()
    assert "local" in printed
    assert "xy_swapped" in printed
    assert harness.run("check-profile", *base, "--calibration", "0") == 2
    good, good_base = workspace(["local"])
    assert good.run("check-profile", *good_base) == 0


def test_validate_command(workspace: Workspace, tmp_path: Path) -> None:
    harness, base = workspace(["local"])
    dataset_args = base[:4]
    assert harness.run("validate", *dataset_args) == 0
    printed = harness.stdout.getvalue()
    assert "images: 6" in printed
    assert "boxes: 6" in printed
    empty = tmp_path / "empty.json"
    empty.write_text('{"images": [], "annotations": [], "categories": []}', encoding="utf-8")
    assert harness.run("validate", "--labels", str(empty), "--images", str(tmp_path)) == 3
    assert harness.run("validate", "--labels", str(tmp_path / "absent.json")) == 2


def test_profiles_and_cache_commands(workspace: Workspace, tmp_path: Path) -> None:
    harness, base = workspace(["local"])
    assert harness.run("profiles", "list") == 0
    assert "gemini@1" in harness.stdout.getvalue()
    assert harness.run("profiles", "show", "gemini@1") == 0
    assert "order: yxyx" in harness.stdout.getvalue()
    assert harness.run("profiles", "show", "gemini@7") == 4
    assert harness.run("cache", "info", "--cache", str(tmp_path / "none.sqlite")) == 2
    assert harness.run("run", *base, "--out", str(tmp_path / "out")) == 0
    assert harness.run("cache", "info", "--cache", str(tmp_path / "cache.sqlite")) == 0
    assert "m1" in harness.stdout.getvalue()


def test_usage_errors_and_help(workspace: Workspace) -> None:
    harness, base = workspace(["local"])
    assert harness.run() == 2
    assert harness.run("--help") == 0
    assert harness.run("--version") == 0
    assert harness.run("run", *base, "--sample", "none") == 2
    assert harness.run("run", *base, "--repeat", "0") == 2
    assert harness.run("run", "--labels", "x.json", "--models", "m.yaml") == 2
