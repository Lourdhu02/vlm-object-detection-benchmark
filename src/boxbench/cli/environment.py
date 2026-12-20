import os
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import TextIO

import httpx

from boxbench.adapters.factory import create_adapter
from boxbench.runner.execute import Adapter
from boxbench.runner.plan import ModelPlan

AdapterFactory = Callable[[ModelPlan, str | None, httpx.Client], Adapter]


def default_adapter_factory(model: ModelPlan, api_key: str | None, client: httpx.Client) -> Adapter:
    return create_adapter(
        model.entry.adapter,
        model.entry.model,
        client,
        model.entry.base_url,
        api_key,
        model.hosted,
    )


def _stdin_is_interactive() -> bool:
    return sys.stdin is not None and sys.stdin.isatty()


def _now() -> datetime:
    return datetime.now(UTC)


@dataclass
class Environment:
    environ: Mapping[str, str] = field(default_factory=lambda: dict(os.environ))
    stdout: TextIO = field(default_factory=lambda: sys.stdout)
    stderr: TextIO = field(default_factory=lambda: sys.stderr)
    is_interactive: Callable[[], bool] = _stdin_is_interactive
    ask: Callable[[str], str] = input
    adapter_factory: AdapterFactory = default_adapter_factory
    now: Callable[[], datetime] = _now
