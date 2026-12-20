import json
from collections.abc import Callable
from typing import Any

import httpx
import pytest

from boxbench.adapters.anthropic import API_VERSION, AnthropicAdapter
from boxbench.adapters.base import AdapterRequest, GenerationSettings, ResponseStatus
from boxbench.adapters.factory import adapter_class, create_adapter
from boxbench.adapters.gemini import GeminiAdapter
from boxbench.adapters.openai_compatible import OpenAICompatibleAdapter

SECRET = "test-key-value"
REQUEST = AdapterRequest(
    image=b"jpegbytes",
    media_type="image/jpeg",
    prompt="find cat",
    settings=GenerationSettings(temperature=0.0, max_output_tokens=512, json_output=True),
    timeout_s=10,
)

Handler = Callable[[httpx.Request], httpx.Response]


def client_for(handler: Handler) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler))


def capture(payload: dict[str, Any], seen: list[httpx.Request]) -> Handler:
    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=payload)

    return handler


def gemini_payload(text: str, **extra: Any) -> dict[str, Any]:
    return {
        "candidates": [{"content": {"parts": [{"text": text}]}, "finishReason": "STOP"}],
        "usageMetadata": {"promptTokenCount": 300, "candidatesTokenCount": 40},
        "modelVersion": "gemini-test-001",
        **extra,
    }


def test_gemini_request_uses_inline_data_header_key_and_json_output() -> None:
    seen: list[httpx.Request] = []
    adapter = GeminiAdapter(
        "gemini-test", client_for(capture(gemini_payload("[]"), seen)), None, SECRET
    )
    response = adapter.send(REQUEST)
    request = seen[0]
    assert str(request.url) == (
        "https://generativelanguage.googleapis.com/v1beta/models/gemini-test:generateContent"
    )
    assert request.headers["x-goog-api-key"] == SECRET
    assert SECRET not in str(request.url)
    body = json.loads(request.content)
    parts = body["contents"][0]["parts"]
    assert parts[0]["inline_data"] == {"mime_type": "image/jpeg", "data": "anBlZ2J5dGVz"}
    assert parts[1] == {"text": "find cat"}
    assert body["generationConfig"] == {
        "maxOutputTokens": 512,
        "temperature": 0.0,
        "responseMimeType": "application/json",
    }
    assert adapter.hosted
    assert response.status is ResponseStatus.OK
    assert response.model_version_returned == "gemini-test-001"
    assert (response.input_tokens, response.output_tokens) == (300, 40)


def test_gemini_counts_thinking_tokens_as_output_and_skips_thought_parts() -> None:
    payload = gemini_payload("[]")
    payload["candidates"][0]["content"]["parts"].insert(0, {"text": "plan", "thought": True})
    payload["usageMetadata"]["thoughtsTokenCount"] = 60
    response = GeminiAdapter("g", client_for(lambda _: httpx.Response(200, json=payload))).send(
        REQUEST
    )
    assert response.raw_text == "[]"
    assert response.output_tokens == 100


@pytest.mark.parametrize(
    ("payload", "reason"),
    [
        ({"promptFeedback": {"blockReason": "SAFETY"}}, "blocked: SAFETY"),
        ({"candidates": []}, "no candidates"),
        (
            {"candidates": [{"content": {"parts": []}, "finishReason": "SAFETY"}]},
            "empty answer, finish reason SAFETY",
        ),
    ],
)
def test_gemini_refusals(payload: dict[str, Any], reason: str) -> None:
    response = GeminiAdapter("g", client_for(lambda _: httpx.Response(200, json=payload))).send(
        REQUEST
    )
    assert response.status is ResponseStatus.REFUSED
    assert response.error_message == reason


def anthropic_payload(text: str, stop: str = "end_turn") -> dict[str, Any]:
    return {
        "model": "claude-test-model",
        "content": [{"type": "text", "text": text}],
        "stop_reason": stop,
        "usage": {"input_tokens": 1500, "output_tokens": 90},
    }


def test_anthropic_request_marks_image_to_refuse_server_resizing() -> None:
    seen: list[httpx.Request] = []
    adapter = AnthropicAdapter(
        "claude-test-model", client_for(capture(anthropic_payload("[]"), seen)), None, SECRET
    )
    response = adapter.send(REQUEST)
    request = seen[0]
    assert str(request.url) == "https://api.anthropic.com/v1/messages"
    assert request.headers["x-api-key"] == SECRET
    assert request.headers["anthropic-version"] == API_VERSION
    body = json.loads(request.content)
    image = body["messages"][0]["content"][0]
    assert image["type"] == "image"
    assert image["source"] == {"type": "base64", "media_type": "image/jpeg", "data": "anBlZ2J5dGVz"}
    assert image["transformations"] == {"oversized_image": "error"}
    assert body["messages"][0]["content"][1] == {"type": "text", "text": "find cat"}
    assert body["max_tokens"] == 512
    assert body["temperature"] == 0.0
    assert response.status is ResponseStatus.OK
    assert (response.input_tokens, response.output_tokens) == (1500, 90)
    assert response.model_version_returned == "claude-test-model"


def test_anthropic_without_temperature_when_unset() -> None:
    seen: list[httpx.Request] = []
    adapter = AnthropicAdapter("m", client_for(capture(anthropic_payload("[]"), seen)))
    adapter.send(AdapterRequest(b"x", "image/png", "p", GenerationSettings(temperature=None), 5))
    assert "temperature" not in json.loads(seen[0].content)
    assert "x-api-key" not in seen[0].headers


@pytest.mark.parametrize(
    ("payload", "reason"),
    [
        (anthropic_payload("I can't help", stop="refusal"), "refusal"),
        (anthropic_payload(" "), "empty answer"),
    ],
)
def test_anthropic_refusals(payload: dict[str, Any], reason: str) -> None:
    response = AnthropicAdapter("m", client_for(lambda _: httpx.Response(200, json=payload))).send(
        REQUEST
    )
    assert response.status is ResponseStatus.REFUSED
    assert response.error_message == reason


def test_anthropic_oversized_image_error_is_not_retried() -> None:
    calls: list[int] = []

    def handler(_: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(
            400, json={"type": "error", "error": {"message": "would be downsized"}}
        )

    response = AnthropicAdapter("m", client_for(handler)).send(REQUEST)
    assert len(calls) == 1
    assert response.status is ResponseStatus.HTTP_ERROR
    assert response.error_message is not None
    assert "downsized" in response.error_message


def test_factory_creates_each_adapter_and_rejects_unknown_names() -> None:
    client = client_for(lambda _: httpx.Response(200))
    assert adapter_class("gemini") is GeminiAdapter
    assert isinstance(create_adapter("anthropic", "m", client), AnthropicAdapter)
    sleeps: list[float] = []
    local = create_adapter(
        "openai-compatible", "m", client, "http://127.0.0.1:8000/v1", sleep=sleeps.append
    )
    assert isinstance(local, OpenAICompatibleAdapter)
    assert not local.hosted
    forced = create_adapter(
        "openai-compatible", "m", client, "http://127.0.0.1:8000/v1", hosted=True
    )
    assert forced.hosted
    with pytest.raises(ValueError, match="unknown adapter"):
        adapter_class("ollama")
