# boxbench package

**Planned. No code yet.**

| Folder | Module | Implements |
|---|---|---|
| [datasets/](datasets/README.md) | Dataset loader | [data-formats.md](../../docs/specs/data-formats.md#dataset-input) |
| [boxes/](boxes/README.md) | Box profiles, conversion, profile check | [BOX-FORMATS.md](../../docs/BOX-FORMATS.md), [ADR 0008](../../docs/adr/0008-one-convention-per-model-run.md) |
| [parsing/](parsing/README.md) | Response parser | [BOX-FORMATS.md](../../docs/BOX-FORMATS.md) |
| [adapters/](adapters/README.md) | Model adapters | [adapter-contract.md](../../docs/specs/adapter-contract.md) |
| [runner/](runner/README.md) | Runner and sampling | [functional.md](../../docs/specs/functional.md) |
| [cache/](cache/README.md) | SQLite response cache | [data-formats.md](../../docs/specs/data-formats.md#cache-schema-sqlite), [ADR 0004](../../docs/adr/0004-sqlite-response-cache.md) |
| [metrics/](metrics/README.md) | Matching, accuracy, cost, latency | [METHODOLOGY.md](../../docs/METHODOLOGY.md), [ADR 0006](../../docs/adr/0006-score-without-confidence.md) |
| [report/](report/README.md) | Results JSON and HTML report | [data-formats.md](../../docs/specs/data-formats.md#results-json) |
| [cli/](cli/README.md) | Command line | [cli.md](../../docs/specs/cli.md) |

## Naming rules for every folder

- Modules and files: lower case with underscores. One module per concept; no `utils` or `helpers` catch-alls.
- Dependencies point one way: `cli` uses `runner` and `report`; `runner` uses the others; `boxes`, `parsing`, `metrics` and `datasets` use no network and no `cache`.
- Only `adapters` may open network connections.
- The adapters, the cache and the report are written to be reusable by the maintainer's sibling projects ([PLAN.md](../../PLAN.md)), so they must not import from `cli`.
