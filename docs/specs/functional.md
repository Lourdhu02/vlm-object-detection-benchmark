# Functional specification, version 0.1

**Status: Draft**, 18 December 2026.

## Users

| User | Situation | What they need |
|---|---|---|
| Practitioner | Has a labelled detection dataset and is choosing a VLM to label more data or replace a detector. | A ranking of a few models on their own images, with cost and time. |
| Local-model user | Runs Qwen, Gemma or InternVL on their own GPU through Ollama, vLLM or llama.cpp. | To know whether a local model is good enough, without sending images out. |
| Consultant or team lead | Must justify a model choice to someone else. | A report they can share, and results that someone else can reproduce. |
| CI owner | Has picked a model and wants to notice when a new version gets worse. | JSON output and a non-zero exit code below a threshold. |

## User stories

| ID | Story | Acceptance |
|---|---|---|
| FS-1 | As a practitioner, I point the tool at a COCO JSON file or a YOLO folder and it loads my labels and images. | Loader reports image count, class count, box count and any rejected boxes before any model is called. |
| FS-2 | I choose a sample size and seed, and every model sees the same images. | Sampled image IDs are stored and printed; rerunning with the same seed gives the same sample. |
| FS-3 | I list models in a file: local endpoints and hosted APIs. | Each entry names an adapter, a model and a box profile. |
| FS-4 | Before any image leaves my machine, I am told which providers will receive it. | A hosted model needs `--yes` or an interactive yes. |
| FS-5 | Each model's answers are read in that model's own box convention. | Every model has exactly one profile per run ([ADR 0008](../adr/0008-one-convention-per-model-run.md)). |
| FS-6 | If a profile looks wrong, I am warned before paying for the full run. | The calibration step reports which convention fits best and stops unless told to continue. |
| FS-7 | I see precision, recall and F1 for each model, overall and per class. | Metrics as in [METHODOLOGY.md](../METHODOLOGY.md) and [ADR 0006](../adr/0006-score-without-confidence.md). |
| FS-8 | I see cost per image and time per image. | Cost from returned token counts and my price file with its date; "unknown" if counts are missing; "not applicable" for local models. |
| FS-9 | If the run stops, rerunning does not repeat finished requests. | Cached responses are reused; the summary shows how many. |
| FS-10 | I open one HTML file and see the worst failures drawn on my images. | Report contents as in [data-formats.md](data-formats.md). |
| FS-11 | I can re-score a finished run after a profile or metric fix without calling models. | `boxbench report` works from the cache alone. |
| FS-12 | In CI, the run fails if a metric falls below a threshold. | `--fail-under` and exit code 1 ([cli.md](cli.md)). |
| FS-13 | Failed or unparseable answers count against the model. | They count as zero predictions, and are listed ([METHODOLOGY.md](../METHODOLOGY.md)). |

## In scope for 0.1

- COCO detection JSON and YOLO detection text labels, axis-aligned boxes only.
- Adapters: OpenAI-compatible endpoints (vLLM, Ollama, llama.cpp server, LM Studio, SGLang, OpenRouter, OpenAI), Gemini API and Anthropic API ([adapter-contract.md](adapter-contract.md)).
- Box profiles for models whose convention is sourced in [BOX-FORMATS.md](../BOX-FORMATS.md).
- One HTML report and one results JSON per run.
- Linux, Windows and macOS; Python 3.11 to 3.13.

## Non-goals for 0.1

- Hosting, uploading to this project, or a shared leaderboard.
- Training or fine-tuning.
- Segmentation masks, rotated boxes, keypoints and point-only models such as Molmo.
- Label formats other than COCO and YOLO.
- Choosing a box convention per box from the labels ([ADR 0008](../adr/0008-one-convention-per-model-run.md)).
- Estimating electricity or hardware cost for local models.
- Throughput testing under load; vlmbench covers that ([competitors.md](../research/competitors.md)).
- Running models in-process. Models are always reached over HTTP, so Florence-2 and PaliGemma wait for a server that exposes them.

## Success measures for the release

- One command produces a report on a public fixture dataset with one local model and no API key.
- Metrics on fixtures match the cross-check implementations ([TESTING.md](../TESTING.md)).
- Every profile shipped is either verified by a fixture or labelled unverified in the report.
