import json
from collections.abc import Callable
from typing import Any

import httpx
import pytest

from boxbench.adapters.base import (
    AdapterRequest,
    GenerationSettings,
    ResponseStatus,
    endpoint_host,
    is_local_host,
)
from boxbench.adapters.openai_compatible import OpenAICompatibleAdapter

SECRET = "sk-test-not-a-real-key"
REQUEST = AdapterRequest(
    image=b"\x89PNGfake",
    media_type="image/png",
    prompt="find cat",
    settings=GenerationSettings(temperature=0.0, max_output_tokens=256),
    timeout_s=5,
)


def chat_payload(content: Any, finish: str = "stop", **usage: Any) -> dict[str, Any]:
    return {
        "model": "qwen3-vl:8b",
        "choices": [{"message": {"content": content}, "finish_reason": finish}],
        "usage": usage,
    }


def make_adapter(
    handler: Callable[[httpx.Request], httpx.Response],
    sleeps: list[float] | None = None,
    api_key: str | None = SECRET,
    base_url: str = "http://localhost:11434/v1/",
) -> OpenAICompatibleAdapter:
    client = httpx.Client(transport=httpx.MockTransport(handler))
    recorded = sleeps if sleeps is not None else []
    return OpenAICompatibleAdapter("qwen3-vl", client, base_url, api_key, sleep=recorded.append)


def test_request_sends_base64_data_url_before_prompt() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=chat_payload("[]"))

    make_adapter(handler).send(REQUEST)
    request = seen[0]
    assert str(request.url) == "http://localhost:11434/v1/chat/completions"
    assert request.headers["Authorization"] == f"Bearer {SECRET}"
    body = json.loads(request.content)
    assert body["model"] == "qwen3-vl"
    assert body["temperature"] == 0.0
    assert body["max_tokens"] == 256
    parts = body["messages"][0]["content"]
    assert parts[0]["image_url"]["url"] == "data:image/png;base64,iVBOR2Zha2U="
    assert parts[1] == {"type": "text", "text": "find cat"}


def test_no_key_means_no_authorization_header_and_no_temperature_when_unset() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=chat_payload("[]"))

    request = AdapterRequest(b"x", "image/png", "p", GenerationSettings(temperature=None), 5)
    make_adapter(handler, api_key=None).send(request)
    assert "Authorization" not in seen[0].headers
    assert "temperature" not in json.loads(seen[0].content)


def test_reads_text_tokens_cost_and_model_version() -> None:
    payload = chat_payload("[1]", prompt_tokens=120, completion_tokens=30, cost=0.0004)
    response = make_adapter(lambda _: httpx.Response(200, json=payload)).send(REQUEST)
    assert response.status is ResponseStatus.OK
    assert response.raw_text == "[1]"
    assert response.model_version_returned == "qwen3-vl:8b"
    assert (response.input_tokens, response.output_tokens) == (120, 30)
    assert response.reported_cost == pytest.approx(0.0004)
    assert response.retries == 0
    assert response.latency_ms >= 0
    assert response.started_at <= response.finished_at


def test_reads_text_from_content_parts_without_altering_it() -> None:
    payload = chat_payload([{"type": "text", "text": "```json\n[]\n```  "}, {"type": "x"}])
    response = make_adapter(lambda _: httpx.Response(200, json=payload)).send(REQUEST)
    assert response.raw_text == "```json\n[]\n```  "


@pytest.mark.parametrize(
    ("payload", "reason"),
    [
        ({"choices": []}, "no choices"),
        (chat_payload("  "), "empty answer"),
        (chat_payload(None), "empty answer"),
        (chat_payload("sorry", finish="content_filter"), "content filter"),
    ],
)
def test_refusals_and_empty_answers(payload: dict[str, Any], reason: str) -> None:
    response = make_adapter(lambda _: httpx.Response(200, json=payload)).send(REQUEST)
    assert response.status is ResponseStatus.REFUSED
    assert response.error_message == reason


def test_retries_server_errors_with_backoff_then_succeeds() -> None:
    replies = iter(
        [httpx.Response(503), httpx.Response(500), httpx.Response(200, json=chat_payload("[]"))]
    )
    sleeps: list[float] = []
    response = make_adapter(lambda _: next(replies), sleeps).send(REQUEST)
    assert response.status is ResponseStatus.OK
    assert response.retries == 2
    assert sleeps == [1.0, 2.0]


def test_gives_up_after_three_retries_on_rate_limit() -> None:
    calls: list[int] = []

    def handler(_: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(429, text="slow down")

    sleeps: list[float] = []
    response = make_adapter(handler, sleeps).send(REQUEST)
    assert response.status is ResponseStatus.HTTP_ERROR
    assert response.retries == 3
    assert len(calls) == 4
    assert sleeps == [1.0, 2.0, 4.0]
    assert response.error_message == "HTTP 429: slow down"


def test_never_retries_other_client_errors_and_redacts_key() -> None:
    calls: list[int] = []

    def handler(_: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(401, text=f"invalid key {SECRET}")

    response = make_adapter(handler).send(REQUEST)
    assert len(calls) == 1
    assert response.status is ResponseStatus.HTTP_ERROR
    assert response.error_message is not None
    assert SECRET not in response.error_message
    assert "[redacted]" in response.error_message


def test_timeouts_are_retried_and_reported() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow", request=request)

    sleeps: list[float] = []
    response = make_adapter(handler, sleeps).send(REQUEST)
    assert response.status is ResponseStatus.TIMEOUT
    assert response.retries == 3
    assert response.error_message == "no complete response within 5 s"


def test_connection_errors_are_not_retried() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)

    response = make_adapter(handler).send(REQUEST)
    assert response.status is ResponseStatus.HTTP_ERROR
    assert response.retries == 0
    assert response.error_message is not None
    assert "ConnectError" in response.error_message


def test_non_json_and_unexpected_shapes_are_http_errors() -> None:
    plain = make_adapter(lambda _: httpx.Response(200, text="<html>")).send(REQUEST)
    assert plain.status is ResponseStatus.HTTP_ERROR
    assert plain.error_message == "response body is not JSON"
    odd = make_adapter(lambda _: httpx.Response(200, json=["x"])).send(REQUEST)
    assert odd.status is ResponseStatus.HTTP_ERROR
    assert odd.error_message is not None
    assert odd.error_message.startswith("unexpected response shape")


def test_local_and_hosted_endpoints() -> None:
    local = make_adapter(lambda _: httpx.Response(200))
    assert local.endpoint_host == "localhost:11434"
    assert not local.hosted
    hosted = make_adapter(lambda _: httpx.Response(200), base_url="https://openrouter.ai/api/v1")
    assert hosted.endpoint_host == "openrouter.ai:443"
    assert hosted.hosted


def test_base_url_is_required() -> None:
    client = httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(200)))
    with pytest.raises(ValueError, match="needs a base_url"):
        OpenAICompatibleAdapter("m", client)


@pytest.mark.parametrize(
    ("host", "local"),
    [
        ("localhost", True),
        ("127.0.0.1", True),
        ("192.168.1.20", True),
        ("10.0.0.5", True),
        ("[::1]", True),
        ("gpu.localhost", True),
        ("api.openai.com", False),
        ("8.8.8.8", False),
    ],
)
def test_is_local_host(host: str, local: bool) -> None:
    assert is_local_host(host) is local


def test_endpoint_host_has_no_path_or_credentials() -> None:
    assert endpoint_host("http://user:pw@10.0.0.2:8000/v1?token=x") == "10.0.0.2:8000"
    assert endpoint_host("http://example.org/v1") == "example.org:80"
