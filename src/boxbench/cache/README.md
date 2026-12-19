# cache

**Planned. No code yet.** Implements the cache schema in [data-formats.md](../../../docs/specs/data-formats.md#cache-schema-sqlite) and [ADR 0004](../../../docs/adr/0004-sqlite-response-cache.md).

Will contain the SQLite store, the cache key function and schema version checks with a clear refusal for unknown versions (exit code 7 in [cli.md](../../../docs/specs/cli.md#exit-codes)).

Rules: no API keys, no full URLs with paths, no image pixels in the cache. Only `sqlite3` from the standard library.

Tests: schema creation, key stability, interrupted writes, and reading the previous schema version once one exists.
