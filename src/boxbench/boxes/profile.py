from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from importlib.resources import files
from pathlib import Path
from string import Template
from typing import Any, TypeVar

import yaml

from boxbench.boxes.conversion import Convention, CoordinateOrder, CoordinateScale, ReferenceFrame
from boxbench.boxes.geometry import ImageSize
from boxbench.boxes.resize import RESIZE_RULES, ResizeSpec
from boxbench.errors import ConfigError

PARSERS = ("json", "box_tags")
PROFILE_SUFFIXES = (".yaml", ".yml")
UNVERIFIED = "unverified"

EnumType = TypeVar("EnumType", CoordinateOrder, CoordinateScale, ReferenceFrame)


class ProfileError(ConfigError):
    pass


@dataclass(frozen=True)
class BoxProfile:
    name: str
    version: int
    convention: Convention
    resize: ResizeSpec | None
    parser: str
    json_output: bool
    prompt: str
    source: str
    evidence: str
    verification: str
    origin: str

    @property
    def reference(self) -> str:
        return f"{self.name}@{self.version}"

    @property
    def verified(self) -> bool:
        return self.verification != UNVERIFIED

    def render_prompt(
        self,
        class_names: Sequence[str],
        sent_size: ImageSize,
        template: str | None = None,
    ) -> str:
        return render_prompt(template or self.prompt, class_names, sent_size)


def render_prompt(template: str, class_names: Sequence[str], sent_size: ImageSize) -> str:
    try:
        return Template(template).substitute(
            classes=", ".join(class_names),
            width=sent_size.width,
            height=sent_size.height,
        )
    except (KeyError, ValueError) as error:
        raise ProfileError(f"prompt template has an unknown placeholder: {error}") from error


def _require(data: Mapping[str, Any], key: str, origin: str) -> Any:
    if key not in data or data[key] is None:
        raise ProfileError(f"profile {origin} is missing '{key}'")
    return data[key]


def _enum_value(enum_type: type[EnumType], value: Any, key: str, origin: str) -> EnumType:
    try:
        return enum_type(value)
    except ValueError as error:
        allowed = ", ".join(member.value for member in enum_type)
        raise ProfileError(f"profile {origin}: '{key}' must be one of {allowed}") from error


def _parse_resize(value: Any, origin: str) -> ResizeSpec | None:
    if value is None:
        return None
    if not isinstance(value, Mapping):
        raise ProfileError(f"profile {origin}: 'resize' must be a mapping")
    rule = str(_require(value, "rule", origin))
    version = _require(value, "version", origin)
    params = value.get("params") or {}
    if rule not in RESIZE_RULES or RESIZE_RULES[rule][0] != version:
        raise ProfileError(f"profile {origin}: unknown resize rule {rule}@{version}")
    if not isinstance(params, Mapping) or not all(
        isinstance(item, int) for item in params.values()
    ):
        raise ProfileError(f"profile {origin}: resize 'params' must map names to integers")
    return ResizeSpec(rule, int(version), {str(key): int(item) for key, item in params.items()})


def profile_from_mapping(data: Any, origin: str) -> BoxProfile:
    if not isinstance(data, Mapping):
        raise ProfileError(f"profile {origin} must be a mapping")
    frame = _enum_value(ReferenceFrame, _require(data, "frame", origin), "frame", origin)
    resize = _parse_resize(data.get("resize"), origin)
    if frame is ReferenceFrame.SENT and resize is None:
        raise ProfileError(f"profile {origin}: frame 'sent' needs a resize rule")
    parser = str(_require(data, "parser", origin))
    if parser not in PARSERS:
        raise ProfileError(f"profile {origin}: 'parser' must be one of {', '.join(PARSERS)}")
    version = _require(data, "version", origin)
    if not isinstance(version, int):
        raise ProfileError(f"profile {origin}: 'version' must be an integer")
    return BoxProfile(
        name=str(_require(data, "name", origin)),
        version=version,
        convention=Convention(
            _enum_value(CoordinateOrder, _require(data, "order", origin), "order", origin),
            _enum_value(CoordinateScale, _require(data, "scale", origin), "scale", origin),
            frame,
        ),
        resize=resize,
        parser=parser,
        json_output=bool(data.get("json_output", False)),
        prompt=str(_require(data, "prompt", origin)).strip(),
        source=str(_require(data, "source", origin)),
        evidence=str(_require(data, "evidence", origin)),
        verification=str(data.get("verification", UNVERIFIED)),
        origin=origin,
    )


def _read_profile_text(text: str, origin: str) -> BoxProfile:
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as error:
        raise ProfileError(f"profile {origin} is not valid YAML: {error}") from error
    return profile_from_mapping(data, origin)


def builtin_profile_names() -> list[str]:
    folder = files("boxbench.boxes").joinpath("profiles")
    return sorted(
        entry.name.rsplit(".", 1)[0]
        for entry in folder.iterdir()
        if entry.name.endswith(PROFILE_SUFFIXES)
    )


def list_profiles() -> list[BoxProfile]:
    return [load_profile(name) for name in builtin_profile_names()]


def load_profile(reference: str, base_dir: Path | None = None) -> BoxProfile:
    if reference.endswith(PROFILE_SUFFIXES):
        path = Path(reference)
        if not path.is_absolute() and base_dir is not None:
            path = base_dir / path
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as error:
            raise ProfileError(f"cannot read profile file {path}: {error}") from error
        return _read_profile_text(text, str(path))
    if "@" not in reference:
        raise ProfileError(f"profile '{reference}' needs a version, for example {reference}@1")
    resource = files("boxbench.boxes").joinpath("profiles", f"{reference}.yaml")
    if not resource.is_file():
        known = ", ".join(builtin_profile_names())
        raise ProfileError(f"unknown profile '{reference}'. Built-in profiles: {known}")
    profile = _read_profile_text(resource.read_text(encoding="utf-8"), reference)
    if profile.reference != reference:
        raise ProfileError(f"profile file {reference} declares {profile.reference}")
    return profile
