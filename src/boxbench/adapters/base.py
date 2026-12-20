import base64
import ipaddress
import time
from abc import ABC, abstractmethod
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any, ClassVar

import httpx

MAX_RETRIES = 3
ERROR_MESSAGE_LIMIT = 300
REDACTED = "[redacted]"


class ResponseStatus(StrEnum):
    OK = "ok"
    HTTP_ERROR = "http_error"
    TIMEOUT = "timeout"
    REFUSED = "refused"


@dataclass(frozen=True)
class GenerationSettings:
    temperature: float | None = 0.0
    max_output_tokens: int = 2048
    json_output: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {
            "temperature": self.temperature,
            "max_output_tokens": self.max_output_tokens,
            "json_output": self.json_output,
        }


@dataclass(frozen=True)
class AdapterRequest:
    image: bytes
    media_type: str
    prompt: str
    settings: GenerationSettings
    timeout_s: float

    def image_base64(self) -> str:
        return base64.b64encode(self.image).decode("ascii")


@dataclass(frozen=True)
class Interpreted:
    status: ResponseStatus
    raw_text: str | None
    model_version_returned: str | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    reported_cost: float | None = None
    error_message: str | None = None


@dataclass(frozen=True)
class AdapterResponse:
    status: ResponseStatus
    raw_text: str | None
    model_version_returned: str | None
    input_tokens: int | None
    output_tokens: int | None
    reported_cost: float | None
    started_at: str
    finished_at: str
    latency_ms: float
    error_message: str | None
    retries: int


@dataclass(frozen=True)
class HttpCall:
    url: str
    headers: Mapping[str, str]
    body: Mapping[str, Any] = field(default_factory=dict)


def endpoint_host(url: str) -> str:
    parsed = httpx.URL(url)
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    return f"{parsed.host}:{port}"


def is_local_host(host: str) -> bool:
    if host in ("localhost", "localhost.localdomain") or host.endswith(".localhost"):
        return True
    try:
        address = ipaddress.ip_address(host.strip("[]"))
    except ValueError:
        return False
    return address.is_loopback or address.is_private or address.is_link_local


def int_or_none(value: Any) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return int(value)


def float_or_none(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return float(value)


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="milliseconds")


class HttpAdapter(ABC):
    name: ClassVar[str]
    default_base_url: ClassVar[str | None] = None

    def __init__(
        self,
        model: str,
        client: httpx.Client,
        base_url: str | None = None,
        api_key: str | None = None,
        hosted: bool | None = None,
        sleep: Callable[[float], None] = time.sleep,
        backoff_s: float = 1.0,
    ) -> None:
        chosen = base_url or self.default_base_url
        if not chosen:
            raise ValueError(f"the {self.name} adapter needs a base_url")
        self.model = model
        self.base_url = chosen.rstrip("/")
        self._api_key = api_key
        self._client = client
        self._sleep = sleep
        self._backoff_s = backoff_s
        self.endpoint_host = endpoint_host(self.base_url)
        host_name = httpx.URL(self.base_url).host
        self.hosted = hosted if hosted is not None else not is_local_host(host_name)

    @abstractmethod
    def build_call(self, request: AdapterRequest) -> HttpCall: ...

    @abstractmethod
    def interpret(self, payload: Any) -> Interpreted: ...

    def redact(self, text: str) -> str:
        cleaned = text.replace(self._api_key, REDACTED) if self._api_key else text
        return cleaned[:ERROR_MESSAGE_LIMIT]

    def _attempt(self, call: HttpCall, timeout_s: float) -> tuple[Interpreted, bool]:
        try:
            response = self._client.post(
                call.url, headers=dict(call.headers), json=dict(call.body), timeout=timeout_s
            )
        except httpx.TimeoutException:
            message = f"no complete response within {timeout_s:g} s"
            return Interpreted(ResponseStatus.TIMEOUT, None, error_message=message), True
        except httpx.HTTPError as error:
            message = self.redact(f"request failed: {type(error).__name__}: {error}")
            return Interpreted(ResponseStatus.HTTP_ERROR, None, error_message=message), False
        if response.status_code >= 400:
            message = self.redact(f"HTTP {response.status_code}: {response.text.strip()}")
            retryable = response.status_code == 429 or response.status_code >= 500
            return Interpreted(ResponseStatus.HTTP_ERROR, None, error_message=message), retryable
        try:
            payload = response.json()
        except ValueError:
            message = "response body is not JSON"
            return Interpreted(ResponseStatus.HTTP_ERROR, None, error_message=message), False
        try:
            return self.interpret(payload), False
        except (KeyError, TypeError, IndexError, AttributeError) as error:
            message = self.redact(f"unexpected response shape: {type(error).__name__}: {error}")
            return Interpreted(ResponseStatus.HTTP_ERROR, None, error_message=message), False

    def send(self, request: AdapterRequest) -> AdapterResponse:
        call = self.build_call(request)
        retries = 0
        while True:
            started_at = _now()
            clock = time.perf_counter()
            interpreted, retryable = self._attempt(call, request.timeout_s)
            latency_ms = (time.perf_counter() - clock) * 1000
            finished_at = _now()
            if retryable and retries < MAX_RETRIES:
                retries += 1
                self._sleep(self._backoff_s * 2 ** (retries - 1))
                continue
            return AdapterResponse(
                status=interpreted.status,
                raw_text=interpreted.raw_text,
                model_version_returned=interpreted.model_version_returned,
                input_tokens=interpreted.input_tokens,
                output_tokens=interpreted.output_tokens,
                reported_cost=interpreted.reported_cost,
                started_at=started_at,
                finished_at=finished_at,
                latency_ms=latency_ms,
                error_message=interpreted.error_message,
                retries=retries,
            )
