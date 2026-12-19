# adapters

**Planned. No code yet.** Implements [adapter-contract.md](../../../docs/specs/adapter-contract.md) and [ADR 0009](../../../docs/adr/0009-send-base64-and-pre-resize.md).

Will contain three adapters for 0.1: `openai_compatible`, `gemini` and `anthropic`. The only folder allowed to open network connections.

Naming: one file per adapter, named after the API it speaks, not after a server or model.

Tests: request building and response reading are tested offline against recorded responses; live calls are opt-in ([tests/live/](../../../tests/live/README.md)). A test must show keys never reach logs, errors or the cache.
