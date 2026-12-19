# 0007. Name the package and command `boxbench`

- Status: Accepted (2026-12-19)
- Date: 2026-12-18
- Issue: none yet

## Context

The README says the name is not chosen. A name is needed for the source folder, the PyPI project and the command. Checks on 18 December 2026 ([launch-and-community.md](../research/launch-and-community.md)):

- `boxbench` is not on PyPI (JSON API 404) `[V]`; two unrelated 0-star GitHub repositories use the word `[V]`; no software product of that name found `[S]`.
- `vlm-detbench` is also free, but long `[V]`.
- `vlmbox` and `boxdiff` are taken on PyPI `[V]`.

## Decision

Use `boxbench` for the PyPI project, the import package (`src/boxbench/`) and the command. Keep the repository name `vlm-object-detection-benchmark`, which describes the project in search results. Register the PyPI name with the first release candidate, not before.

## Consequences

- The folder layout and specs can use one name now.
- If the name is taken before the first upload, fall back to `vlm-detbench` and supersede this ADR.
- No trademark search was done; do one before 1.0.0.

## Alternatives considered

- `vlm-detbench`: clear, but long to type.
- `detbench`, `groundbench`: close to existing detector and grounding benchmarks.
