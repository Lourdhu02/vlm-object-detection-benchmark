# Serving local and hosted models

Checked on 18 December 2026. Marks are explained in [README.md](README.md).

## How each server accepts images

| Server | Endpoint | Image forms accepted | Notes | Mark |
|---|---|---|---|---|
| vLLM | OpenAI-compatible `/v1/chat/completions` | `image_url` with an HTTP URL; local files only when started with `--allowed-local-media-path` | HTTP fetch timeout defaults to 5 seconds; a failed fetch returns HTTP 422; `--limit-mm-per-prompt` caps images per request | `[V]` https://docs.vllm.ai/en/latest/features/multimodal_inputs.html |
| Ollama | OpenAI-compatible `/v1/chat/completions` | base64 data URL only; image URLs are marked unsupported | logprobs unsupported | `[V]` https://docs.ollama.com/api/openai-compatibility |
| Ollama | native `/api/chat` | `images` array of base64 strings | SDKs also take file paths | `[V]` https://docs.ollama.com/capabilities/vision |
| llama.cpp `llama-server` | OpenAI-compatible `/chat/completions` | not documented on the multimodal page | needs the model's `--mmproj` file unless loaded with `-hf` | `[V]` https://github.com/ggml-org/llama.cpp/blob/master/docs/multimodal.md |
| LM Studio | OpenAI-compatible chat completions | the docs say "text and images" without giving the form | | `[V]` https://lmstudio.ai/docs/developer/openai-compat/chat-completions |
| SGLang | OpenAI-compatible `/v1/chat/completions` | `image_url` part; the example uses an HTTPS URL | base64 not confirmed on the page | `[V]` https://docs.sglang.io/docs/supported-models/multimodal_language_models |
| OpenRouter | OpenAI-compatible | `image_url` with a URL or base64 data | the `usage` object can include `cost` in credits | `[V]` https://openrouter.ai/docs/api/reference/overview |
| OpenAI | Responses or Chat Completions | URL, base64 data URL or file ID; `detail` setting | | `[V]` https://developers.openai.com/api/docs/guides/images-vision |
| Anthropic | Messages | base64, URL or file ID image blocks | optional `transformations` field on an image block | `[V]` https://platform.claude.com/docs/en/build-with-claude/vision-coordinates |

**Conclusion.** A base64 data URL in an `image_url` content part is the one form accepted by Ollama's OpenAI-compatible endpoint, OpenRouter and OpenAI, and avoids vLLM's local-path flag. The generic adapter will send base64 data URLs only. Whether llama.cpp, LM Studio and SGLang accept it needs a live check before 0.1. `[I]`

## Which models each server lists

| Model | vLLM | SGLang | llama.cpp | Ollama library |
|---|---|---|---|---|
| Qwen2.5-VL | yes | yes | yes | not checked |
| Qwen3-VL | yes | yes | not on the multimodal page | yes, `qwen3-vl`, Ollama 0.12.7 or later |
| Qwen3.5 | yes | no | not checked | not checked |
| InternVL 2.5, 3 | yes | no | yes | not checked |
| Gemma 3 | yes | yes | yes | not checked |
| Gemma 4 | yes | no | yes | used in the vision docs examples |
| PaliGemma, PaliGemma 2 | yes | no | no | not checked |
| Molmo, Molmo 2 | yes | no | no | not checked |
| Moondream | Moondream 3 only | no | Moondream2 (20250414) | not checked |
| Florence-2 | plugin only, not native | no | no | not checked |
| DeepSeek-VL2 | yes | yes | no | not checked |

Sources, all `[V]`: vLLM https://docs.vllm.ai/en/latest/models/supported_models.html, SGLang https://docs.sglang.io/docs/supported-models/multimodal_language_models, llama.cpp https://github.com/ggml-org/llama.cpp/blob/master/docs/multimodal.md, Ollama https://ollama.com/library/qwen3-vl and https://docs.ollama.com/capabilities/vision. "No" means the model was not on the page on the date checked, not that it can never work.

The Qwen3-VL README recommends `vllm>=0.11.0`, `transformers>=4.57.0` and `qwen-vl-utils==0.0.14`. `[V]` https://github.com/QwenLM/Qwen3-VL

## The resized-image problem

- For models that return pixels on a resized frame (Qwen2.5-VL, Claude), the adapter needs the exact size the model saw. None of the server documentation pages checked report the resized size in the response. `[V]` vLLM page above; `[I]` for the general statement.
- Two ways round it: compute the size with the model's published resize rule (`smart_resize` for Qwen2.5-VL, Anthropic's edge and token limits for Claude), or send an image already at that size so the frame equals the sent image. Anthropic documents the second way and a setting that rejects images it would resize. `[V]` https://platform.claude.com/docs/en/build-with-claude/vision-coordinates
- Decision proposed in [ADR 0009](../adr/0009-send-base64-and-pre-resize.md).

## Hardware note

The maintainer's two DGX Spark machines are planned to serve local models. No DGX Spark compatibility claims for the servers above were checked; the step 0 write-up should record server versions and what ran. `[I]`
