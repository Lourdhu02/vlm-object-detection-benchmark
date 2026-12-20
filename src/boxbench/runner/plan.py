import secrets
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from boxbench.adapters.base import GenerationSettings, endpoint_host, is_local_host
from boxbench.adapters.factory import adapter_class
from boxbench.boxes.check import DEFAULT_MARGIN
from boxbench.boxes.profile import BoxProfile
from boxbench.datasets.model import Dataset, ImageRecord
from boxbench.datasets.sampling import calibration_subset, sample_images
from boxbench.runner.config import ModelEntry

DEFAULT_SAMPLE_SIZE = 50
DEFAULT_CALIBRATION_SIZE = 5
DEFAULT_TIMEOUT_S = 120.0


@dataclass(frozen=True)
class RunOptions:
    sample_size: int | None = DEFAULT_SAMPLE_SIZE
    seed: int = 0
    calibration_size: int = DEFAULT_CALIBRATION_SIZE
    continue_on_profile_warning: bool = False
    repeat: int = 1
    concurrency: int = 1
    timeout_s: float = DEFAULT_TIMEOUT_S
    read_cache: bool = True
    profile_margin: float = DEFAULT_MARGIN


@dataclass(frozen=True)
class RunInputs:
    labels: Path
    images: Path | None
    label_format: str
    models_file: Path
    prices_file: Path | None
    cache_path: Path


@dataclass(frozen=True)
class ModelPlan:
    entry: ModelEntry
    endpoint_host: str
    hosted: bool
    settings: GenerationSettings

    @property
    def name(self) -> str:
        return self.entry.name

    @property
    def profile(self) -> BoxProfile:
        return self.entry.profile

    @property
    def prompt_template(self) -> str:
        return self.entry.prompt or self.entry.profile.prompt


@dataclass(frozen=True)
class HostedDisclosure:
    model_name: str
    provider_host: str
    image_count: int


@dataclass(frozen=True)
class RunPlan:
    run_id: str
    dataset: Dataset
    sampled: tuple[ImageRecord, ...]
    calibration: tuple[ImageRecord, ...]
    models: tuple[ModelPlan, ...]
    options: RunOptions

    def hosted_disclosures(self) -> list[HostedDisclosure]:
        return [
            HostedDisclosure(model.name, model.endpoint_host, len(self.sampled))
            for model in self.models
            if model.hosted
        ]


def new_run_id(now: datetime) -> str:
    return f"{now.strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(3)}"


def model_plan(entry: ModelEntry) -> ModelPlan:
    base_url = entry.base_url or adapter_class(entry.adapter).default_base_url or ""
    host = endpoint_host(base_url)
    hosted = entry.hosted if entry.hosted is not None else not is_local_host(host.rsplit(":", 1)[0])
    return ModelPlan(
        entry=entry,
        endpoint_host=host,
        hosted=hosted,
        settings=GenerationSettings(
            temperature=entry.temperature,
            max_output_tokens=entry.max_output_tokens,
            json_output=entry.profile.json_output,
        ),
    )


def build_plan(
    dataset: Dataset,
    entries: list[ModelEntry],
    options: RunOptions,
    run_id: str,
    sampled_ids: list[str] | None = None,
    calibration_ids: list[str] | None = None,
) -> RunPlan:
    if sampled_ids is None:
        sampled = sample_images(dataset.images, options.sample_size, options.seed)
    else:
        by_id = dataset.by_id()
        sampled = [by_id[image_id] for image_id in sampled_ids if image_id in by_id]
    if calibration_ids is None:
        calibration = calibration_subset(sampled, options.calibration_size, options.seed)
    else:
        chosen = set(calibration_ids)
        calibration = [record for record in sampled if record.image_id in chosen]
    return RunPlan(
        run_id=run_id,
        dataset=dataset,
        sampled=tuple(sampled),
        calibration=tuple(calibration),
        models=tuple(model_plan(entry) for entry in entries),
        options=options,
    )
