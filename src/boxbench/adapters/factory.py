from collections.abc import Callable

import httpx

from boxbench.adapters.anthropic import AnthropicAdapter
from boxbench.adapters.base import HttpAdapter
from boxbench.adapters.gemini import GeminiAdapter
from boxbench.adapters.openai_compatible import OpenAICompatibleAdapter

ADAPTERS: dict[str, type[HttpAdapter]] = {
    OpenAICompatibleAdapter.name: OpenAICompatibleAdapter,
    GeminiAdapter.name: GeminiAdapter,
    AnthropicAdapter.name: AnthropicAdapter,
}


def adapter_class(name: str) -> type[HttpAdapter]:
    try:
        return ADAPTERS[name]
    except KeyError as error:
        known = ", ".join(sorted(ADAPTERS))
        raise ValueError(f"unknown adapter '{name}'; use one of {known}") from error


def create_adapter(
    name: str,
    model: str,
    client: httpx.Client,
    base_url: str | None = None,
    api_key: str | None = None,
    hosted: bool | None = None,
    sleep: Callable[[float], None] | None = None,
) -> HttpAdapter:
    cls = adapter_class(name)
    if sleep is None:
        return cls(model, client, base_url, api_key, hosted)
    return cls(model, client, base_url, api_key, hosted, sleep=sleep)
