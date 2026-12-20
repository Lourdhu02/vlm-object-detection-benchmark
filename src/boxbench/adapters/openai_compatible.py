from typing import Any

from boxbench.adapters.base import (
    AdapterRequest,
    HttpAdapter,
    HttpCall,
    Interpreted,
    ResponseStatus,
    float_or_none,
    int_or_none,
)


def _content_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(
            str(part.get("text", ""))
            for part in content
            if isinstance(part, dict) and part.get("type") in ("text", "output_text")
        )
    return ""


class OpenAICompatibleAdapter(HttpAdapter):
    name = "openai-compatible"

    def build_call(self, request: AdapterRequest) -> HttpCall:
        headers = {"Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        data_url = f"data:{request.media_type};base64,{request.image_base64()}"
        body: dict[str, Any] = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "image_url", "image_url": {"url": data_url}},
                        {"type": "text", "text": request.prompt},
                    ],
                }
            ],
            "max_tokens": request.settings.max_output_tokens,
        }
        if request.settings.temperature is not None:
            body["temperature"] = request.settings.temperature
        return HttpCall(f"{self.base_url}/chat/completions", headers, body)

    def interpret(self, payload: Any) -> Interpreted:
        usage = payload.get("usage") or {}
        common = {
            "model_version_returned": payload.get("model"),
            "input_tokens": int_or_none(usage.get("prompt_tokens")),
            "output_tokens": int_or_none(usage.get("completion_tokens")),
            "reported_cost": float_or_none(usage.get("cost")),
        }
        choices = payload.get("choices") or []
        if not choices:
            return Interpreted(ResponseStatus.REFUSED, None, error_message="no choices", **common)
        choice = choices[0]
        text = _content_text((choice.get("message") or {}).get("content"))
        if choice.get("finish_reason") == "content_filter":
            return Interpreted(
                ResponseStatus.REFUSED, text, error_message="content filter", **common
            )
        if not text.strip():
            return Interpreted(ResponseStatus.REFUSED, text, error_message="empty answer", **common)
        return Interpreted(ResponseStatus.OK, text, **common)
