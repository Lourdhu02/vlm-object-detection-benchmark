# Architecture

**Status: Implemented for version 0.1, not yet validated against real models.** This is the design from [PLAN.md](../PLAN.md), updated on 18 December 2026 with [research/](research/README.md). The code under `src/boxbench/` follows it and is tested on synthetic data only; it will change once it meets real model output. Settled choices are recorded in [adr/](adr/README.md); detailed behaviour is in the draft [specs/](specs/README.md).

## Goals

- Run locally as a command-line tool, fully offline when only local models are used ([ADR 0002](adr/0002-offline-first-local-cli.md)).
- Convert every model's boxes to one internal format before scoring ([ADR 0003](adr/0003-one-internal-box-format.md)).
- Never pay twice for the same request: a stopped run resumes from a SQLite cache ([ADR 0004](adr/0004-sqlite-response-cache.md)).
- Keep the model adapters, the result store and the report generator reusable by two of the maintainer's planned sibling projects, as PLAN.md asks.

## Components

| Component | Responsibility |
|---|---|
| Dataset loader | Reads COCO or YOLO labels, checks geometry, samples a subset with a fixed seed. |
| Box profiles | One profile per model: coordinate order, scale, reference frame, resize rule and prompt template. Converts model boxes to the internal format. One profile per model per run ([ADR 0008](adr/0008-one-convention-per-model-run.md)). |
| Model adapters | Send one image (base64, pre-resized where the profile needs it) and prompt to a model and return raw text plus token counts and timing. Built: OpenAI-compatible endpoint (vLLM, Ollama, llama.cpp server, LM Studio, SGLang, OpenRouter, OpenAI), Gemini, Anthropic. Contract: [specs/adapter-contract.md](specs/adapter-contract.md). |
| Response parser | Extracts boxes and labels from the raw text in the model's own convention. |
| Runner | Plans the run (sample, calibration subset, hosted-provider confirmation), iterates over images and models, checks the cache first, records failures instead of dropping them. |
| Response cache | SQLite store of every request and response, keyed so a rerun reuses earlier answers. |
| Profile check | Runs on a calibration subset before the main run and warns when another box convention fits the labels much better than the chosen profile. Never switches on its own. |
| Metrics | Matches predictions to labels and computes precision, recall and F1 (headline), AP50 and mAP (secondary, with the rank method recorded), cost per image and time per image. See [METHODOLOGY.md](METHODOLOGY.md) and [ADR 0006](adr/0006-score-without-confidence.md). |
| Reporters | One HTML report with the worst failures drawn on the images using Pillow, and JSON output for CI. |

Only the model adapters touch the network.

## Data flow

```text
labels + images
  -> dataset loader (sample, validate)
  -> runner -> calibration subset -> profile check (warn and stop if a profile looks wrong)
  -> runner -> resize for profile -> cache hit? -> yes: stored response
                                              -> no:  model adapter -> response -> cache
  -> response parser -> box profile -> internal boxes
  -> metrics
  -> HTML report + JSON output
```

## Public contracts

These become stable at 1.0.0 and change only with a version bump as described in [RELEASES.md](RELEASES.md):

- **Command line:** command names, flags and exit codes.
- **JSON output:** a versioned schema with a `schema_version` field, documented before 0.1.0.
- **Box profiles:** the profile fields and the internal box format in [BOX-FORMATS.md](BOX-FORMATS.md).
- **Cache schema:** versioned. A cache written by an older version is either migrated or rejected with a clear message, never misread.

The adapter interface stays internal until the sibling projects use it; it is not a public contract for 0.x.

## Folders and modules

Package name follows [ADR 0007](adr/0007-package-name-boxbench.md). Dependencies: Pillow (image sizes, resizing and overlays), httpx (HTTP for the adapters) and PyYAML (models, prices and profile files). Everything else uses the standard library, including `sqlite3` and `argparse`.

| Folder | Component | Main modules | Spec |
|---|---|---|---|
| [src/boxbench/datasets/](../src/boxbench/datasets/) | Dataset loader | `coco`, `yolo`, `validation`, `sampling`, `fingerprint`, `loading` | [specs/data-formats.md](specs/data-formats.md) |
| [src/boxbench/boxes/](../src/boxbench/boxes/) | Internal box type, conversions, resize rules, profiles, profile check | `geometry`, `conversion`, `resize`, `profile`, `interpret`, `check` | [BOX-FORMATS.md](BOX-FORMATS.md) |
| [src/boxbench/boxes/profiles/](../src/boxbench/boxes/profiles/) | Built-in profile data files, one per `<name>@<version>.yaml` | | [specs/data-formats.md](specs/data-formats.md) |
| [src/boxbench/parsing/](../src/boxbench/parsing/) | Response parsers: JSON boxes and `<box>` tags | `json_boxes`, `box_tags`, `dispatch` | [BOX-FORMATS.md](BOX-FORMATS.md) |
| [src/boxbench/adapters/](../src/boxbench/adapters/) | Model adapters with retries and key redaction | `base`, `openai_compatible`, `gemini`, `anthropic`, `factory` | [specs/adapter-contract.md](specs/adapter-contract.md) |
| [src/boxbench/runner/](../src/boxbench/runner/) | Models and prices files, run plan, cached execution, scoring, run settings | `config`, `plan`, `execute`, `evaluate`, `run`, `settings` | [specs/functional.md](specs/functional.md) |
| [src/boxbench/cache/](../src/boxbench/cache/) | SQLite response cache, schema version 1 | `store` | [specs/data-formats.md](specs/data-formats.md) |
| [src/boxbench/metrics/](../src/boxbench/metrics/) | Label lookup, matching, accuracy, AP, cost, latency | `labels`, `matching`, `accuracy`, `average_precision`, `cost`, `latency` | [METHODOLOGY.md](METHODOLOGY.md) |
| [src/boxbench/report/](../src/boxbench/report/) | Results JSON, overlays, HTML report | `results_json`, `overlay`, `html_report` | [specs/data-formats.md](specs/data-formats.md) |
| [src/boxbench/cli/](../src/boxbench/cli/) | Command line | `main` and one module per command group | [specs/cli.md](specs/cli.md) |
| [tests/](../tests/) | Unit and integration tests on synthetic data; golden and live folders are still empty | | [TESTING.md](TESTING.md) |
| [examples/](../examples/README.md) | Example models and prices files | | [specs/data-formats.md](specs/data-formats.md) |
| [demand-test/](../demand-test/README.md) | Step 0 hand-run test | | [ADR 0005](adr/0005-test-demand-before-building.md) |
| [scripts/](../scripts/README.md) | Maintainer scripts, not installed | | [MAINTAINING.md](MAINTAINING.md) |

Dependency direction: `cli` uses `runner` and `report`; `runner` uses the rest; only `adapters` touch the network; `datasets`, `boxes`, `parsing` and `metrics` are pure and use no cache. The adapters, the cache and the report do not import from `cli`, so the sibling projects can reuse them.

`boxbench run` also writes `run-settings.json` next to the results. It records the input paths, options, sampled and calibration image IDs and the cache key of every response, so `boxbench report` can re-score from the cache with the current profiles and metrics.

## Open questions

Resolved by research on 18 December 2026, pending acceptance of the ADRs:

- Ranking without confidence scores: [ADR 0006](adr/0006-score-without-confidence.md).
- The input size a model saw: servers do not report it, so the tool pre-resizes ([ADR 0009](adr/0009-send-base64-and-pre-resize.md)).
- Reusing supervision: metrics are computed here and cross-checked against pycocotools and supervision on fixtures; supervision's VLM parsers are a test cross-check, not a runtime dependency ([research/technical-scoring.md](research/technical-scoring.md)).

Decided in code for 0.1, to be confirmed by real runs:

- `--fail-under` applies to every model unless prefixed with a model name, as [specs/cli.md](specs/cli.md) drafts.
- "Clearly better" in the profile check means an F1 at IoU 0.5 at least 0.2 higher than the declared profile on the calibration images. The margin is recorded in the results.

Still open:
- Whether llama.cpp server, LM Studio and SGLang accept base64 data URLs; needs a live check ([research/technical-serving.md](research/technical-serving.md)).
- How to serve Florence-2 and PaliGemma for a later version, since they are not chat models on the servers checked.
