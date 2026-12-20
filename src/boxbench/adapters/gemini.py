from typing import Any

from boxbench.adapters.base import (
    AdapterRequest,
    HttpAdapter,
    HttpCall,
    Interpreted,
    ResponseStatus,
    int_or_none,
)


class GeminiAdapter(HttpAdapter):
    name = "gemini"
    default_base_url = "https://generativelanguage.googleapis.com/v1beta"

    def build_call(self, request: AdapterRequest) -> HttpCall:
        headers = {"Content-Type": "application/json"}
        if self._api_key:
            headers["x-goog-api-key"] = self._api_key
        generation: dict[str, Any] = {"maxOutputTokens": request.settings.max_output_tokens}
        if request.settings.temperature is not None:
            generation["temperature"] = request.settings.temperature
        if request.settings.json_output:
            generation["responseMimeType"] = "application/json"
        body = {
            "contents": [
                {
                    "role": "user",
                    "parts": [
                        {
                            "inline_data": {
                                "mime_type": request.media_type,
                                "data": request.image_base64(),
                            }
                        },
                        {"text": request.prompt},
                    ],
                }
            ],
            "generationConfig": generation,
        }
        return HttpCall(f"{self.base_url}/models/{self.model}:generateContent", headers, body)

    def interpret(self, payload: Any) -> Interpreted:
        usage = payload.get("usageMetadata") or {}
        output_tokens = int_or_none(usage.get("candidatesTokenCount"))
        thinking_tokens = int_or_none(usage.get("thoughtsTokenCount"))
        if output_tokens is not None and thinking_tokens is not None:
            output_tokens += thinking_tokens
        common = {
            "model_version_returned": payload.get("modelVersion"),
            "input_tokens": int_or_none(usage.get("promptTokenCount")),
            "output_tokens": output_tokens,
        }
        block_reason = (payload.get("promptFeedback") or {}).get("blockReason")
        candidates = payload.get("candidates") or []
        if block_reason or not candidates:
            reason = f"blocked: {block_reason}" if block_reason else "no candidates"
            return Interpreted(ResponseStatus.REFUSED, None, error_message=reason, **common)
        candidate = candidates[0]
        parts = (candidate.get("content") or {}).get("parts") or []
        text = "".join(
            str(part.get("text", "")) for part in parts if not part.get("thought", False)
        )
        if not text.strip():
            reason = f"empty answer, finish reason {candidate.get('finishReason')}"
            return Interpreted(ResponseStatus.REFUSED, text, error_message=reason, **common)
        return Interpreted(ResponseStatus.OK, text, **common)
