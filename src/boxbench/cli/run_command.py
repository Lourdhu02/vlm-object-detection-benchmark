from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

import httpx

from boxbench import __version__
from boxbench.cache.store import ResponseCache
from boxbench.cli.console import Console, format_table
from boxbench.cli.environment import Environment
from boxbench.cli.inputs import (
    DEFAULT_RUNS_DIR,
    LoadedInputs,
    add_dataset_options,
    add_model_options,
    confirm_hosted,
    load_inputs,
)
from boxbench.errors import UsageError
from boxbench.report.html_report import write_report
from boxbench.report.results_json import HEADLINE_METRICS, metric_value, write_results
from boxbench.runner.evaluate import ModelResult
from boxbench.runner.execute import Adapter
from boxbench.runner.plan import RunOptions, RunPlan, build_plan, new_run_id
from boxbench.runner.run import (
    ModelChecks,
    RunResult,
    flagged_models,
    run_calibration,
    run_models,
    score_run,
)
from boxbench.runner.settings import write_run_settings

EXIT_OK = 0
EXIT_BELOW_THRESHOLD = 1
EXIT_PROFILE_WARNING = 5
EXIT_ALL_FAILED = 6


@dataclass(frozen=True)
class Threshold:
    model: str | None
    metric: str
    value: float

    def describe(self) -> str:
        scope = f"{self.model}:" if self.model else ""
        return f"{scope}{self.metric}={self.value:g}"


def parse_threshold(text: str) -> Threshold:
    left, separator, right = text.partition("=")
    if not separator:
        raise UsageError(f"--fail-under '{text}' must look like METRIC=VALUE")
    model, colon, metric = left.rpartition(":")
    if metric not in HEADLINE_METRICS:
        raise UsageError(f"--fail-under metric must be one of {', '.join(HEADLINE_METRICS)}")
    try:
        value = float(right)
    except ValueError as error:
        raise UsageError(f"--fail-under value '{right}' is not a number") from error
    return Threshold(model if colon else None, metric, value)


def add_run_parser(commands: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    run = commands.add_parser("run", help="call every model, score and write the report")
    add_dataset_options(run)
    add_model_options(run)
    run.add_argument(
        "--continue-on-profile-warning",
        action="store_true",
        help="run even if the profile check suggests another convention",
    )
    run.add_argument(
        "--prices", type=Path, help="prices file (YAML); without it hosted cost is unknown"
    )
    run.add_argument("--out", type=Path, help="output folder (default ./boxbench-runs/<run id>/)")
    run.add_argument(
        "--repeat",
        type=int,
        default=1,
        help="call each request N times and report the spread (default 1)",
    )
    run.add_argument(
        "--fail-under",
        action="append",
        default=[],
        metavar="METRIC=VALUE",
        help="exit 1 when a metric is below VALUE, for example f1_50=0.6 or name:f1_50=0.6",
    )
    run.add_argument("--json-only", action="store_true", help="skip the HTML report")
    check = commands.add_parser(
        "check-profile", help="run only the profile check on the calibration images"
    )
    add_dataset_options(check)
    add_model_options(check)


def _options(
    args: argparse.Namespace, repeat: int = 1, continue_on_warning: bool = False
) -> RunOptions:
    return RunOptions(
        sample_size=args.sample,
        seed=args.seed,
        calibration_size=args.calibration,
        continue_on_profile_warning=continue_on_warning,
        repeat=repeat,
        concurrency=args.concurrency,
        timeout_s=args.timeout,
        read_cache=not args.no_cache,
    )


def _adapters(
    plan: RunPlan, loaded: LoadedInputs, env: Environment, client: httpx.Client
) -> dict[str, Adapter]:
    return {
        model.name: env.adapter_factory(model, loaded.api_keys[model.name], client)
        for model in plan.models
    }


def print_checks(checks: ModelChecks, console: Console) -> None:
    rows = []
    for name, check in checks.items():
        if check is None:
            rows.append([name, "not run", "", "", ""])
            continue
        rows.append(
            [
                name,
                f"{check.declared.f1_50:.3f}",
                check.best.name,
                f"{check.best.f1_50:.3f}",
                "yes" if check.warning else "no",
            ]
        )
    headers = ["model", "declared F1", "best fit", "best F1", "warning"]
    console.result(format_table(headers, rows))


def _cost_cell(model: ModelResult) -> str:
    if model.cost.per_image is None:
        return model.cost.status
    return f"{model.cost.per_image:.6f} {model.cost.currency or ''}".strip()


def print_summary(result: RunResult, console: Console) -> None:
    rows = []
    for model in result.models:
        summary = model.accuracy[0]
        median = model.latency.median_ms
        rows.append(
            [
                model.plan.name,
                f"{summary.f1_50:.3f}",
                f"{summary.precision_50:.3f}",
                f"{summary.recall_50:.3f}",
                str(model.counts.failed),
                str(model.counts.unparseable),
                f"{median:.0f}" if median is not None else "n/a",
                _cost_cell(model),
            ]
        )
    headers = [
        "model",
        "F1@0.5",
        "precision",
        "recall",
        "failed",
        "unparseable",
        "median ms",
        "cost/image",
    ]
    console.result(format_table(headers, rows))


def unmet_thresholds(result: RunResult, thresholds: list[Threshold]) -> list[str]:
    unmet: list[str] = []
    names = {model.plan.name for model in result.models}
    for threshold in thresholds:
        if threshold.model is not None and threshold.model not in names:
            unmet.append(f"{threshold.describe()}: no model named {threshold.model}")
            continue
        for model in result.models:
            if threshold.model is not None and model.plan.name != threshold.model:
                continue
            values = [metric_value(summary, threshold.metric) for summary in model.accuracy]
            present = [value for value in values if value is not None]
            value = sum(present) / len(present) if present else 0.0
            if value < threshold.value:
                unmet.append(
                    f"{model.plan.name}: {threshold.metric} {value:.3f} < {threshold.value:g}"
                )
    return unmet


def write_outputs(result: RunResult, out_dir: Path, json_only: bool, console: Console) -> None:
    results_path = write_results(result, out_dir)
    console.path("results", results_path)
    if not json_only:
        console.path("report", write_report(result, out_dir))


def run_command(args: argparse.Namespace, env: Environment, console: Console) -> int:
    if args.repeat < 1:
        raise UsageError("--repeat must be 1 or more")
    thresholds = [parse_threshold(text) for text in args.fail_under]
    loaded = load_inputs(args, env)
    started = env.now()
    run_id = new_run_id(started)
    options = _options(args, args.repeat, args.continue_on_profile_warning)
    plan = build_plan(loaded.dataset, loaded.entries, options, run_id)
    confirm_hosted(plan, len(plan.sampled), args.yes, env, console)
    out_dir: Path = args.out or DEFAULT_RUNS_DIR / run_id
    out_dir.mkdir(parents=True, exist_ok=True)
    console.open_log(out_dir / "run.log")
    console.progress(f"run {run_id}: {len(plan.sampled)} images, {len(plan.models)} models")
    with httpx.Client() as client, ResponseCache(args.cache, __version__) as cache:
        adapters = _adapters(plan, loaded, env, client)
        calibration, checks = run_calibration(plan, cache, adapters, console.progress)
        if not plan.calibration:
            console.warning("calibration was skipped, so box profiles were not checked")
        flagged = flagged_models(checks)
        if flagged:
            print_checks(checks, console)
            for name in flagged:
                console.warning(f"profile check: another box convention fits {name} better")
            if not options.continue_on_profile_warning:
                console.error(
                    "run stopped after the profile check; fix the profile or pass "
                    "--continue-on-profile-warning"
                )
                return EXIT_PROFILE_WARNING
        outcomes = run_models(plan, cache, adapters, console.progress, calibration)
    finished = env.now()
    result = score_run(
        plan,
        outcomes,
        checks,
        loaded.prices,
        started.isoformat(timespec="seconds"),
        finished.isoformat(timespec="seconds"),
        __version__,
    )
    for warning in result.warnings:
        console.detail(f"warning: {warning}")
    write_run_settings(
        out_dir,
        run_id,
        result.started_at,
        result.finished_at,
        loaded.inputs,
        options,
        [image.image_id for image in plan.sampled],
        [image.image_id for image in plan.calibration],
        outcomes,
    )
    print_summary(result, console)
    write_outputs(result, out_dir, args.json_only, console)
    failed_models = [model.plan.name for model in result.models if model.all_failed]
    if failed_models:
        console.error(f"every request failed for: {', '.join(failed_models)}")
        return EXIT_ALL_FAILED
    unmet = unmet_thresholds(result, thresholds)
    for message in unmet:
        console.error(f"below threshold: {message}")
    return EXIT_BELOW_THRESHOLD if unmet else EXIT_OK


def check_profile_command(args: argparse.Namespace, env: Environment, console: Console) -> int:
    if args.calibration == 0:
        raise UsageError("--calibration must be 1 or more for check-profile")
    loaded = load_inputs(args, env)
    plan = build_plan(loaded.dataset, loaded.entries, _options(args), new_run_id(env.now()))
    confirm_hosted(plan, len(plan.calibration), args.yes, env, console)
    with httpx.Client() as client, ResponseCache(args.cache, __version__) as cache:
        adapters = _adapters(plan, loaded, env, client)
        _, checks = run_calibration(plan, cache, adapters, console.progress)
    print_checks(checks, console)
    return EXIT_PROFILE_WARNING if flagged_models(checks) else EXIT_OK
