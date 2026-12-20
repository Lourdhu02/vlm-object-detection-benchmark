# Adapter contract, version 0.1

**Status: Draft**, 18 December 2026. The contract is internal for 0.x ([ARCHITECTURE.md](../ARCHITECTURE.md)); this page describes behaviour. Version 0.1 implements it in `src/boxbench/adapters/`, tested against mocked HTTP responses only.

## Role

An adapter turns one request (one image, one prompt, settings) into one response from one model server. It does not parse boxes and does not score. Only adapters touch the network.

## Input an adapter receives

| Item | Meaning |
|---|---|
| Image bytes | Already resized by the runner when the profile's frame is a resized image ([ADR 0009](../adr/0009-send-base64-and-pre-resize.md)). |
| Image media type | `image/jpeg` or `image/png`. |
| Prompt text | Final text from the profile template and class names. |
| Generation settings | Temperature, maximum output tokens, any structured-output schema the profile asks for. |
| Model entry | From the models file: model ID, base URL, key variable name, timeout. |

## What an adapter must return

| Field | Required | Meaning |
|---|---|---|
| Status | yes | `ok`, `http_error`, `timeout` or `refused` (safety refusal or empty answer). |
| Raw text | yes when `ok` | The model's text exactly as returned. |
| Model version returned | if the server gives one | For example the `model` field of the response. |
| Input and output tokens | if the server gives them | As integers. Missing means cost "unknown". |
| Reported cost | if the server gives one | For example OpenRouter's `usage.cost`. |
| Start and end time | yes | Wall clock, for latency. |
| Error message | when not `ok` | Short, with keys removed. |

## Rules

| ID | Rule |
|---|---|
| AD-1 | Send the image inline as base64. For OpenAI-compatible servers, a data URL in an `image_url` part ([technical-serving.md](../research/technical-serving.md)). |
| AD-2 | Read the key only from the environment variable named in the models file. Never log it, never put it in an error message or the cache. |
| AD-3 | Retry only on timeouts, HTTP 429 and HTTP 5xx, at most 3 times with backoff. Each retry is counted. Never retry a 4xx other than 429. |
| AD-4 | Do not alter the raw text: no trimming of code fences, no JSON repair. That is the parser's job, so the cache keeps the original. |
| AD-5 | Report whether the endpoint is local or hosted, so the runner can apply the confirmation rule (CLI-1 in [cli.md](cli.md)). |
| AD-6 | Accept a per-request timeout; time out rather than hang. |
| AD-7 | Set temperature to 0, or the lowest the server accepts, unless the models file says otherwise. |

## Adapters planned for 0.1

| Adapter | Servers | Image form | Token counts | Notes |
|---|---|---|---|---|
| `openai-compatible` | vLLM, Ollama, llama.cpp server, LM Studio, SGLang, OpenRouter, OpenAI | base64 data URL in `image_url` | `usage` when present | One code path; per-server quirks recorded in tests. |
| `gemini` | Gemini API | inline image data | from the response usage metadata | Profiles ask for `box_2d` JSON ([technical-box-formats.md](../research/technical-box-formats.md)). |
| `anthropic` | Anthropic Messages API | base64 image block, with server-side resizing turned into an error | from `usage` | Image pre-resized to the model tier's limits; prompt asks for pixels. |

## Adding an adapter

A new adapter needs: an entry in this table, recorded responses for the golden-file tests, a test that keys never appear in logs or cache, and a note in [technical-serving.md](../research/technical-serving.md) with the documentation link that describes the server's image input.
