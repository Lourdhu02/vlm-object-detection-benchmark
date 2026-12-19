# 0003. One internal box format with per-model profiles

- Status: Accepted
- Date: 2026-12-18

## Context

Models disagree on box format. Qwen2.5-VL uses absolute pixels on the resized image and Qwen3-VL uses 0 to 1000 relative values `[V]`; Gemini is reported to use y-first 0 to 1000 boxes, which is not yet sourced. A mismatch gives near-zero scores with no error. New model releases can change the convention.

## Decision

Convert every model answer, and every dataset label, to one internal box format before any metric is computed. Each model has a versioned box profile that describes its convention and converts from it. A check on a few images warns when a different convention fits better than the chosen profile.

The exact internal format is proposed in [BOX-FORMATS.md](../BOX-FORMATS.md) and will be fixed before 0.1.0.

## Consequences

- Metric code handles one format and is tested once.
- Adding a model means writing a profile and a fixture test, not touching the metrics.
- Profiles need upkeep as models change; this is a known risk in PLAN.md.
- A profile is reported as unverified until a fixture confirms it.

## Alternatives considered

- Scoring in each model's native format: duplicates metric code and hides conversion errors.
- Relying on a third-party parser alone: whether supervision covers the newest model versions is unverified (RESEARCH.md).
