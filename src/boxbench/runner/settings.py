import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from boxbench.boxes.geometry import ImageSize
from boxbench.errors import UsageError
from boxbench.runner.execute import ResponseOutcome
from boxbench.runner.plan import RunInputs, RunOptions

SETTINGS_FILE = "run-settings.json"
SETTINGS_VERSION = 1

OutcomeEntry = tuple[str, int, str, bool, ImageSize, ImageSize]


@dataclass(frozen=True)
class StoredRunSettings:
    run_id: str
    started_at: str
    finished_at: str
    inputs: RunInputs
    options: RunOptions
    sampled_ids: list[str]
    calibration_ids: list[str]
    responses: dict[str, list[OutcomeEntry]]


def _optional_path(value: Any) -> Path | None:
    return Path(value) if value else None


def write_run_settings(
    out_dir: Path,
    run_id: str,
    started_at: str,
    finished_at: str,
    inputs: RunInputs,
    options: RunOptions,
    sampled_ids: list[str],
    calibration_ids: list[str],
    outcomes: dict[str, list[ResponseOutcome]],
) -> Path:
    data = {
        "settings_version": SETTINGS_VERSION,
        "run_id": run_id,
        "started_at": started_at,
        "finished_at": finished_at,
        "inputs": {
            "labels": str(inputs.labels.resolve()),
            "images": str(inputs.images.resolve()) if inputs.images else None,
            "label_format": inputs.label_format,
            "models_file": str(inputs.models_file.resolve()),
            "prices_file": str(inputs.prices_file.resolve()) if inputs.prices_file else None,
            "cache": str(inputs.cache_path.resolve()),
        },
        "options": {
            "sample_size": options.sample_size,
            "seed": options.seed,
            "calibration_size": options.calibration_size,
            "continue_on_profile_warning": options.continue_on_profile_warning,
            "repeat": options.repeat,
            "concurrency": options.concurrency,
            "timeout_s": options.timeout_s,
            "read_cache": options.read_cache,
            "profile_margin": options.profile_margin,
        },
        "sampled_ids": sampled_ids,
        "calibration_ids": calibration_ids,
        "responses": {
            name: [
                {
                    "image_id": item.image_id,
                    "repeat_index": item.repeat_index,
                    "cache_key": item.cache_key,
                    "from_cache": item.from_cache,
                    "original_size": item.original_size.as_list(),
                    "sent_size": item.sent_size.as_list(),
                }
                for item in items
            ]
            for name, items in outcomes.items()
        },
    }
    path = out_dir / SETTINGS_FILE
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return path


def read_run_settings(run_dir: Path) -> StoredRunSettings:
    path = run_dir / SETTINGS_FILE
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if data.get("settings_version") != SETTINGS_VERSION:
            raise UsageError(f"{path} was written by an unsupported version")
        inputs = data["inputs"]
        options = data["options"]
        return StoredRunSettings(
            run_id=str(data["run_id"]),
            started_at=str(data["started_at"]),
            finished_at=str(data["finished_at"]),
            inputs=RunInputs(
                labels=Path(inputs["labels"]),
                images=_optional_path(inputs["images"]),
                label_format=str(inputs["label_format"]),
                models_file=Path(inputs["models_file"]),
                prices_file=_optional_path(inputs["prices_file"]),
                cache_path=Path(inputs["cache"]),
            ),
            options=RunOptions(**options),
            sampled_ids=[str(item) for item in data["sampled_ids"]],
            calibration_ids=[str(item) for item in data["calibration_ids"]],
            responses={
                str(name): [
                    (
                        str(item["image_id"]),
                        int(item["repeat_index"]),
                        str(item["cache_key"]),
                        bool(item["from_cache"]),
                        ImageSize(*item["original_size"]),
                        ImageSize(*item["sent_size"]),
                    )
                    for item in items
                ]
                for name, items in data["responses"].items()
            },
        )
    except OSError as error:
        raise UsageError(f"cannot read {path}: {error}") from error
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        raise UsageError(f"{path} is not a valid run settings file: {error}") from error
