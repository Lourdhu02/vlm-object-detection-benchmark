import argparse
from dataclasses import dataclass
from pathlib import Path

from boxbench.cli.console import Console
from boxbench.cli.environment import Environment
from boxbench.datasets.loading import load_dataset
from boxbench.datasets.model import Dataset
from boxbench.datasets.validation import detect_format, require_usable
from boxbench.errors import UsageError
from boxbench.metrics.cost import Price
from boxbench.runner.config import ModelEntry, load_models_file, load_prices_file, resolve_api_key
from boxbench.runner.plan import RunInputs, RunPlan

DEFAULT_CACHE = Path(".boxbench") / "cache.sqlite"
DEFAULT_RUNS_DIR = Path("boxbench-runs")


@dataclass(frozen=True)
class LoadedInputs:
    inputs: RunInputs
    dataset: Dataset
    entries: list[ModelEntry]
    prices: dict[str, Price]
    api_keys: dict[str, str | None]


def sample_size(value: str) -> int | None:
    if value == "all":
        return None
    return positive_int(value)


def positive_int(value: str) -> int:
    try:
        number = int(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError(f"expected a whole number, got '{value}'") from error
    if number < 1:
        raise argparse.ArgumentTypeError("must be 1 or more")
    return number


def non_negative_int(value: str) -> int:
    try:
        number = int(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError(f"expected a whole number, got '{value}'") from error
    if number < 0:
        raise argparse.ArgumentTypeError("must be 0 or more")
    return number


def positive_float(value: str) -> float:
    try:
        number = float(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError(f"expected a number, got '{value}'") from error
    if number <= 0:
        raise argparse.ArgumentTypeError("must be more than 0")
    return number


def add_dataset_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--labels",
        type=Path,
        required=True,
        help="COCO JSON file, YOLO dataset YAML or YOLO folder",
    )
    parser.add_argument("--images", type=Path, help="image folder (required for COCO)")
    parser.add_argument(
        "--format",
        choices=("coco", "yolo"),
        dest="label_format",
        help="label format, detected from --labels when omitted",
    )


def add_model_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--models", type=Path, required=True, help="models file (YAML)")
    parser.add_argument(
        "--sample", type=sample_size, default=50, help="number of images, or 'all' (default 50)"
    )
    parser.add_argument("--seed", type=int, default=0, help="sampling seed (default 0)")
    parser.add_argument(
        "--calibration",
        type=non_negative_int,
        default=5,
        help="images used by the profile check; 0 skips it (default 5)",
    )
    parser.add_argument(
        "--cache",
        type=Path,
        default=DEFAULT_CACHE,
        help=f"SQLite cache (default {DEFAULT_CACHE.as_posix()})",
    )
    parser.add_argument(
        "--no-cache", action="store_true", help="do not read the cache; still write to it"
    )
    parser.add_argument(
        "--concurrency",
        type=positive_int,
        default=1,
        help="parallel requests per model (default 1)",
    )
    parser.add_argument(
        "--timeout", type=positive_float, default=120.0, help="seconds per request (default 120)"
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="confirm that hosted providers will receive the sampled images",
    )
    parser.add_argument(
        "--quiet", action="store_true", help="print only errors and the paths written"
    )
    parser.add_argument(
        "--verbose", action="store_true", help="print more detail to standard error"
    )


def load_dataset_checked(args: argparse.Namespace) -> Dataset:
    dataset = load_dataset(args.labels, args.images, args.label_format)
    require_usable(dataset)
    return dataset


def load_inputs(args: argparse.Namespace, env: Environment) -> LoadedInputs:
    dataset = load_dataset_checked(args)
    if not args.models.is_file():
        raise UsageError(f"models file not found: {args.models}")
    prices_file: Path | None = getattr(args, "prices", None)
    if prices_file is not None and not prices_file.is_file():
        raise UsageError(f"prices file not found: {prices_file}")
    entries = load_models_file(args.models)
    prices = load_prices_file(prices_file) if prices_file else {}
    api_keys = {entry.name: resolve_api_key(entry, env.environ) for entry in entries}
    inputs = RunInputs(
        labels=args.labels,
        images=args.images,
        label_format=args.label_format or detect_format(args.labels),
        models_file=args.models,
        prices_file=prices_file,
        cache_path=args.cache,
    )
    return LoadedInputs(inputs, dataset, entries, prices, api_keys)


def confirm_hosted(
    plan: RunPlan, image_count: int, assume_yes: bool, env: Environment, console: Console
) -> None:
    disclosures = plan.hosted_disclosures()
    if not disclosures:
        return
    for item in disclosures:
        console.stderr.write(
            f"{item.model_name} sends {image_count} images "
            f"to hosted provider {item.provider_host}\n"
        )
    if assume_yes:
        return
    if not env.is_interactive():
        raise UsageError("hosted providers will receive images; pass --yes to confirm")
    answer = env.ask("Send these images to the providers listed? [y/N] ")
    if answer.strip().lower() not in ("y", "yes"):
        raise UsageError("not confirmed; no images were sent")
