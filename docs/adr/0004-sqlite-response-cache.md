# 0004. SQLite cache for model responses

- Status: Accepted
- Date: 2026-12-18

## Context

Hosted models charge per request and local models are slow on large samples. A run that stops halfway should not pay for or wait on the same requests again. Results also need to be re-scored after a profile or metric fix without calling the models again.

## Decision

Store every request and raw response in a local SQLite database. The cache key covers the image, model, prompt, generation settings and anything else that changes the response. A rerun reads from the cache first. The cache schema is versioned.

## Consequences

- Stopped runs resume, and re-scoring is free.
- SQLite ships with Python, so no extra service is needed.
- The cache can hold sensitive material (prompts, responses, image paths) and must never hold API keys ([SECURITY.md](../../SECURITY.md)).
- Schema changes need a migration or a clear refusal to read old caches.
- Repeat runs for variance must bypass the cache on purpose.

## Alternatives considered

- JSON files per response: simple, but harder to query and to keep consistent when a run is interrupted.
- No cache: wastes money and time, and makes re-scoring impossible.
