from typing import Any

from boxbench.adapters.base import (
    AdapterRequest,
    HttpAdapter,
    HttpCall,
    Interpreted,
    ResponseStatus,
    int_or_none,
)

API_VERSION = "2023-06-01"


class AnthropicAdapter(HttpAdapter):
    name = "anthropic"
    default_base_url = "https://api.anthropic.com"

    def build_call(self, request: AdapterRequest) -> HttpCall:
        headers = {"Content-Type": "application/json", "anthropic-version": API_VERSION}
        if self._api_key:
            headers["x-api-key"] = self._api_key
        body: dict[str, Any] = {
            "model": self.model,
            "max_tokens": request.settings.max_output_tokens,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": request.media_type,
                                "data": request.image_base64(),
                            },
                            "transformations": {"oversized_image": "error"},
                        },
                        {"type": "text", "text": request.prompt},
                    ],
                }
            ],
        }
        if request.settings.temperature is not None:
            body["temperature"] = request.settings.temperature
        return HttpCall(f"{self.base_url}/v1/messages", headers, body)

    def interpret(self, payload: Any) -> Interpreted:
        usage = payload.get("usage") or {}
        common = {
            "model_version_returned": payload.get("model"),
            "input_tokens": int_or_none(usage.get("input_tokens")),
            "output_tokens": int_or_none(usage.get("output_tokens")),
        }
        text = "".join(
            str(block.get("text", ""))
            for block in payload.get("content") or []
            if block.get("type") == "text"
        )
        if payload.get("stop_reason") == "refusal":
            return Interpreted(ResponseStatus.REFUSED, text, error_message="refusal", **common)
        if not text.strip():
            return Interpreted(ResponseStatus.REFUSED, text, error_message="empty answer", **common)
        return Interpreted(ResponseStatus.OK, text, **common)
