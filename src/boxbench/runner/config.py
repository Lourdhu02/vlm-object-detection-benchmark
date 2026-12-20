import datetime
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx
import yaml

from boxbench.adapters.factory import ADAPTERS
from boxbench.boxes.profile import BoxProfile, load_profile
from boxbench.errors import ConfigError
from boxbench.metrics.cost import Price

DEFAULT_MAX_OUTPUT_TOKENS = 2048
DEFAULT_TEMPERATURE = 0.0
ADAPTERS_NEEDING_KEY = ("gemini", "anthropic")
ENV_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
MODEL_FIELDS = {
    "name",
    "adapter",
    "base_url",
    "model",
    "profile",
    "api_key_env",
    "hosted",
    "prompt",
    "max_output_tokens",
    "temperature",
    "notes",
}
PRICE_FIELDS = {
    "model",
    "input_per_million",
    "output_per_million",
    "currency",
    "checked_on",
    "source",
    "tier",
}


@dataclass(frozen=True)
class ModelEntry:
    name: str
    adapter: str
    model: str
    profile: BoxProfile
    base_url: str | None = None
    api_key_env: str | None = None
    hosted: bool | None = None
    prompt: str | None = None
    max_output_tokens: int = DEFAULT_MAX_OUTPUT_TOKENS
    temperature: float | None = DEFAULT_TEMPERATURE
    notes: str | None = None


def _load_yaml_list(path: Path, key: str, what: str) -> list[Any]:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as error:
        raise ConfigError(f"cannot read {what} file {path}: {error}") from error
    if isinstance(data, Mapping) and key in data:
        data = data[key]
    if not isinstance(data, list) or not data:
        raise ConfigError(f"{what} file {path} must hold a non-empty list under '{key}'")
    return data


def _text(entry: Mapping[str, Any], key: str, where: str, required: bool = True) -> str | None:
    value = entry.get(key)
    if value is None:
        if required:
            raise ConfigError(f"{where}: '{key}' is required")
        return None
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"{where}: '{key}' must be a non-empty string")
    return value.strip()


def check_base_url(url: str, where: str) -> str:
    try:
        parsed = httpx.URL(url)
    except (httpx.InvalidURL, TypeError) as error:
        raise ConfigError(f"{where}: base_url is not a valid URL") from error
    if parsed.scheme not in ("http", "https") or not parsed.host:
        raise ConfigError(f"{where}: base_url must start with http:// or https://")
    if parsed.userinfo or parsed.query:
        raise ConfigError(
            f"{where}: base_url must not contain credentials or a query string; "
            "put keys in the variable named by api_key_env"
        )
    return url


def _model_entry(raw: Any, index: int, base_dir: Path) -> ModelEntry:
    where = f"models file entry {index + 1}"
    if not isinstance(raw, Mapping):
        raise ConfigError(f"{where} must be a mapping")
    unknown = sorted(set(raw) - MODEL_FIELDS)
    if unknown:
        raise ConfigError(f"{where}: unknown fields {', '.join(unknown)}")
    name = _text(raw, "name", where) or ""
    where = f"model '{name}'"
    adapter = _text(raw, "adapter", where) or ""
    if adapter not in ADAPTERS:
        raise ConfigError(f"{where}: adapter must be one of {', '.join(sorted(ADAPTERS))}")
    base_url = _text(raw, "base_url", where, required=adapter == "openai-compatible")
    if base_url is not None:
        check_base_url(base_url, where)
    api_key_env = _text(raw, "api_key_env", where, required=adapter in ADAPTERS_NEEDING_KEY)
    if api_key_env is not None and not ENV_NAME.match(api_key_env):
        raise ConfigError(f"{where}: api_key_env must be an environment variable name")
    hosted = raw.get("hosted")
    if hosted is not None and not isinstance(hosted, bool):
        raise ConfigError(f"{where}: hosted must be true or false")
    max_tokens = raw.get("max_output_tokens", DEFAULT_MAX_OUTPUT_TOKENS)
    if isinstance(max_tokens, bool) or not isinstance(max_tokens, int) or max_tokens <= 0:
        raise ConfigError(f"{where}: max_output_tokens must be a positive integer")
    temperature = raw.get("temperature", DEFAULT_TEMPERATURE)
    if temperature is not None and (
        isinstance(temperature, bool) or not isinstance(temperature, int | float)
    ):
        raise ConfigError(f"{where}: temperature must be a number or null")
    notes = raw.get("notes")
    return ModelEntry(
        name=name,
        adapter=adapter,
        model=_text(raw, "model", where) or "",
        profile=load_profile(_text(raw, "profile", where) or "", base_dir),
        base_url=base_url,
        api_key_env=api_key_env,
        hosted=hosted,
        prompt=_text(raw, "prompt", where, required=False),
        max_output_tokens=max_tokens,
        temperature=float(temperature) if temperature is not None else None,
        notes=str(notes) if notes is not None else None,
    )


def load_models_file(path: Path) -> list[ModelEntry]:
    entries = [
        _model_entry(raw, index, path.parent)
        for index, raw in enumerate(_load_yaml_list(path, "models", "models"))
    ]
    names = [entry.name for entry in entries]
    duplicates = sorted({name for name in names if names.count(name) > 1})
    if duplicates:
        raise ConfigError(f"models file {path}: duplicate names {', '.join(duplicates)}")
    return entries


def _price(raw: Any, index: int) -> Price:
    where = f"prices file entry {index + 1}"
    if not isinstance(raw, Mapping):
        raise ConfigError(f"{where} must be a mapping")
    unknown = sorted(set(raw) - PRICE_FIELDS)
    if unknown:
        raise ConfigError(f"{where}: unknown fields {', '.join(unknown)}")
    numbers: dict[str, float] = {}
    for key in ("input_per_million", "output_per_million"):
        value = raw.get(key)
        if isinstance(value, bool) or not isinstance(value, int | float) or value < 0:
            raise ConfigError(f"{where}: '{key}' must be a number of zero or more")
        numbers[key] = float(value)
    checked_on = raw.get("checked_on")
    if isinstance(checked_on, datetime.date):
        checked_on = checked_on.isoformat()
    source = _text(raw, "source", where) or ""
    if not source.startswith(("http://", "https://")):
        raise ConfigError(f"{where}: 'source' must be the URL of the pricing page")
    return Price(
        model=_text(raw, "model", where) or "",
        input_per_million=numbers["input_per_million"],
        output_per_million=numbers["output_per_million"],
        currency=_text(raw, "currency", where) or "",
        checked_on=_text({"checked_on": checked_on}, "checked_on", where) or "",
        source=source,
        tier=_text(raw, "tier", where, required=False),
    )


def load_prices_file(path: Path) -> dict[str, Price]:
    prices = [
        _price(raw, index) for index, raw in enumerate(_load_yaml_list(path, "prices", "prices"))
    ]
    return {price.model: price for price in prices}


def resolve_api_key(entry: ModelEntry, environ: Mapping[str, str]) -> str | None:
    if entry.api_key_env is None:
        return None
    value = environ.get(entry.api_key_env)
    if not value:
        raise ConfigError(
            f"model '{entry.name}': environment variable {entry.api_key_env} is not set"
        )
    return value
