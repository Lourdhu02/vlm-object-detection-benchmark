from __future__ import annotations

import argparse
from pathlib import Path

from boxbench import __version__
from boxbench.cache.store import ResponseCache
from boxbench.cli.console import Console
from boxbench.cli.run_command import print_summary, write_outputs
from boxbench.datasets.loading import load_dataset
from boxbench.errors import UsageError
from boxbench.metrics.labels import ClassLookup
from boxbench.runner.config import load_models_file, load_prices_file
from boxbench.runner.evaluate import profile_check_from_outcomes
from boxbench.runner.execute import outcomes_from_cache
from boxbench.runner.plan import build_plan
from boxbench.runner.run import ModelChecks, ModelOutcomes, score_run
from boxbench.runner.settings import read_run_settings


def add_report_parser(commands: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    report = commands.add_parser(
        "report", help="re-score a finished run from the cache, without calling models"
    )
    report.add_argument(
        "--run", type=Path, required=True, dest="run_dir", help="folder of a previous run"
    )
    report.add_argument("--out", type=Path, help="output folder (default: the run folder)")
    report.add_argument("--json-only", action="store_true", help="skip the HTML report")
    report.add_argument(
        "--quiet", action="store_true", help="print only errors and the paths written"
    )
    report.add_argument(
        "--verbose", action="store_true", help="print more detail to standard error"
    )


def report_command(args: argparse.Namespace, console: Console) -> int:
    stored = read_run_settings(args.run_dir)
    inputs = stored.inputs
    if not inputs.cache_path.is_file():
        raise UsageError(f"cache not found: {inputs.cache_path}")
    dataset = load_dataset(inputs.labels, inputs.images, inputs.label_format)
    entries = load_models_file(inputs.models_file)
    prices = load_prices_file(inputs.prices_file) if inputs.prices_file else {}
    plan = build_plan(
        dataset,
        entries,
        stored.options,
        stored.run_id,
        sampled_ids=stored.sampled_ids,
        calibration_ids=stored.calibration_ids,
    )
    if len(plan.sampled) != len(stored.sampled_ids):
        raise UsageError("some sampled images are no longer in the dataset")
    lookup = ClassLookup(dataset.class_names)
    outcomes: ModelOutcomes = {}
    checks: ModelChecks = {}
    with ResponseCache(inputs.cache_path, __version__) as cache:
        for model in plan.models:
            outcomes[model.name] = outcomes_from_cache(stored.responses.get(model.name, []), cache)
            checks[model.name] = profile_check_from_outcomes(
                model, plan.calibration, outcomes[model.name], lookup, stored.options.profile_margin
            )
    result = score_run(
        plan, outcomes, checks, prices, stored.started_at, stored.finished_at, __version__
    )
    out_dir: Path = args.out or args.run_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    print_summary(result, console)
    write_outputs(result, out_dir, args.json_only, console)
    return 0
