# 0009. Send images as base64 data URLs, pre-resized for resized-frame models

- Status: Accepted (2026-12-19)
- Date: 2026-12-18
- Issue: none yet

## Context

From [technical-serving.md](../research/technical-serving.md):

- Ollama's OpenAI-compatible endpoint accepts only base64 data URLs `[V]`. vLLM reads local paths only with `--allowed-local-media-path` `[V]`. OpenRouter and OpenAI accept base64 `[V]`.
- Qwen2.5-VL and Claude return pixels on the image after their own resize `[V]`. No server checked reports that size in its response `[V]`.
- Anthropic recommends resizing the image yourself to the size the model would use, and offers a setting that rejects images it would otherwise resize `[V]` https://platform.claude.com/docs/en/build-with-claude/vision-coordinates.

## Decision

- Every adapter sends the image inline as base64 (a data URL for OpenAI-compatible endpoints).
- For a profile whose reference frame is a resized image, the tool computes that size from the model's published rule, resizes the image itself, and sends it at that size, so the model's frame equals the sent image. For Anthropic, the adapter also sets the option that rejects server-side resizing.
- The original size, the sent size and the resize rule version are stored with each cached response.

## Consequences

- One code path for all OpenAI-compatible servers.
- Coordinates map back by a simple scale from sent size to original size.
- Requests are larger than with URLs; acceptable for local runs.
- A wrong resize rule is caught by the wrong-profile check ([ADR 0008](0008-one-convention-per-model-run.md)) and by fixtures.

## Alternatives considered

- HTTP URLs: unsupported by Ollama's compatible endpoint and would need a local file server.
- Rescaling returned coordinates without pre-resizing: depends on reproducing each server's resize exactly, with no way to check it from the response.
