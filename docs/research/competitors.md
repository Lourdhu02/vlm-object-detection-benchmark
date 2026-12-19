# Competitors and the gap

Checked on 18 December 2026. Marks are explained in [README.md](README.md). Stars, licence, last push and last release come from the GitHub REST API on that date `[V]`.

## What this project needs to beat

A user with a folder of COCO or YOLO labelled images wants to know which VLM finds their objects best, at what cost and speed, without uploading the images. The test for each tool below: can it do that from one command, on the user's own data, locally, with box conventions handled? `[I]`

## Open tools

| Tool | Stars | Licence | Last release / last push | What it does | What it misses for this use | Mark |
|---|---:|---|---|---|---|---|
| [roboflow/supervision](https://github.com/roboflow/supervision) | 52,095 | MIT | 0.34.0 on 16 Dec 2026 / 17 Dec 2026 | Library. Parses VLM output for 12 model enums, computes mAP, precision, recall, F1. | No command that runs models over a dataset; no adapters that call servers; no cost or latency; no convention check. | `[V]` |
| [EvolvingLMMs-Lab/lmms-eval](https://github.com/EvolvingLMMs-Lab/lmms-eval) | 4,533 | MIT for the pipeline code, with other terms noted in LICENSE (GitHub shows "Other") | v0.7.4 on 30 Oct 2026 / 16 Dec 2026 | Academic benchmark harness. Since July 2026 its `odinw13` task computes COCO mAP for VLM detection, with a fixed Qwen-style prompt. Backends include vLLM, SGLang, OpenAI-compatible, Ollama and llama.cpp. | Own data means a Hugging Face dataset and a task YAML. The task guesses each box's convention by trying pixel, 0 to 1 and 0 to 1000 readings and keeping whichever overlaps a same-label ground-truth box most, which uses the labels to choose and can inflate scores. No y-first variant. No cost. | `[V]` code at https://github.com/EvolvingLMMs-Lab/lmms-eval/tree/main/lmms_eval/tasks/odinw13 |
| [open-compass/VLMEvalKit](https://github.com/open-compass/VLMEvalKit) | 4,521 | Apache-2.0 | v0.2 on 24 Mar 2025 / 17 Dec 2026 | Academic benchmark harness; has RefCOCO grounding and GUI grounding datasets. | No general detection mAP dataset in `vlmeval/dataset`; own data needs a dataset class. | `[V]` |
| [esh04/FindIt](https://github.com/esh04/FindIt) | 2 | CC BY-NC-SA 4.0 (README) | one commit / 14 Oct 2026 | Code for the FindIt format-sensitivity benchmark; F1@0.5 with Hungarian matching; OpenRouter and lmms-eval backends. | Built around its own datasets; non-commercial licence; no COCO or YOLO loader for user data. | `[V]` |
| [vlm-run/vlmbench](https://github.com/vlm-run/vlmbench) | 6 | Apache-2.0 | PyPI 0.5.5 / 29 Oct 2026 | CLI for throughput, latency, VRAM and reliability over Ollama, vLLM or any OpenAI-compatible URL. | No accuracy scoring, no boxes. | `[V]` |
| [roboflow/inference](https://github.com/roboflow/inference) | 2,524 | Core Apache-2.0; `inference/enterprise` under a separate licence | v1.10.2 on 16 Dec 2026 | Self-hosted server that runs Roboflow Workflows locally, including VLM blocks (Gemini, OpenAI, Claude, Qwen2.5-VL, Qwen3-VL, Florence-2, Moondream2, "VLM As Detector"). | No evaluation block; the only comparison block visualises two models' detections. | `[V]` repo; blocks at https://docs.roboflow.com/workflows/blocks `[V]` |
| [voxel51/fiftyone](https://github.com/voxel51/fiftyone) | 11,413 | Apache-2.0 | / 17 Dec 2026 | Dataset tool with `evaluate_detections` (COCO-style mAP). Community plugins run Qwen3.5-VL, Gemma 4, Molmo 2 and others locally and convert their boxes. | Each model is a separate community plugin; no cost or latency; how mAP handles missing confidence was not found in the docs. Closest open alternative for a user who already uses FiftyOne. | `[V]` repo; plugin `[V][W]` https://docs.voxel51.com/plugins/plugins_ecosystem/qwen3_5_vl.html; evaluation `[S]` https://docs.voxel51.com/user_guide/evaluation/detections.html |
| [roboflow/rf100-vl](https://github.com/roboflow/rf100-vl) | 142 | Apache-2.0 | no release / 14 Aug 2026 | Code for the RF100-VL benchmark paper. | Fixed 100 datasets; not a tool for user data. | `[V]` |
| [roboflow/maestro](https://github.com/roboflow/maestro) | 2,697 | Apache-2.0 | 1.0.0 on 5 Feb 2025 / 14 Dec 2026 | Fine-tuning for Florence-2, PaliGemma 2 and Qwen2.5-VL. | Not an evaluation tool. Commits since Feb 2025 are mostly dependency updates. | `[V]` |
| [ultralytics/ultralytics](https://github.com/ultralytics/ultralytics) | 64,350 | AGPL-3.0 | v8.4.246 on 18 Dec 2026 | YOLO training and validation; its validation metrics score the Ultralytics VLM Leaderboard. | No VLM adapters in the package were checked; the leaderboard runs on the hosted Platform. | `[V]`; leaderboard `[V][W]` |

## Hosted services

| Service | What it does | What it misses | Mark |
|---|---|---|---|
| Ultralytics VLM Leaderboard | 58 models on UL37 v2: 370 images from 36 datasets plus 10 COCO images, 7,268 boxes. mAP50, mAP50-95, precision, recall, F1, speed and cost. Updated 15 December 2026. | Fixed benchmark; no statement that users can run it on their own data. | `[V][W]` https://www.ultralytics.com/benchmarks/vlm |
| Roboflow Vision Evals | 53 models; detection (RF-ODv2) ranked by mAP@50, plus OCR. Leaderboard updated 14 December 2026. | Fixed benchmark; no open code linked. | `[V][W]` https://playground.roboflow.com/evals |
| Roboflow Workflows (hosted) | The November 2026 Roboflow post suggests running a VLM Workflow on a sample of your images; Workflows decode each VLM's boxes to one format. | Hosted unless self-hosted with Inference; comparison against labels is by eye, no scores. | `[V][W]` https://roboflow.com/blog/best-vlms-for-object-detection |
| Landing AI | `vision-agent` now says it is deprecated in favour of document extraction; `ade-cli` is a document extraction CLI. | No longer in this space. | `[V]` https://github.com/landing-ai/vision-agent and https://github.com/landing-ai/ade-cli |

## GitHub searches

Repository searches on 18 December 2026 for "vlm object detection benchmark", "vlm detection evaluation coco", "vlm object detection eval", "vlm bbox evaluation", "benchmark vision language models object detection custom dataset" and "compare vlm bounding boxes" returned at most three repositories each, none above 7 stars and none a general tool for this use. `[V]` https://github.com/search?type=repositories&q=vlm+object+detection+eval (weak evidence: search depends on wording)

## Verdict on the gap

**The gap still holds, but it is narrower than PLAN.md says.** `[I]`

- Still open: no tool found takes a user's COCO or YOLO folder, runs several VLMs over local and hosted endpoints from one command, handles each model's convention from a declared profile, and reports accuracy with cost and latency, offline. `[I]` from the tables above
- Narrower: lmms-eval now scores VLM detection with COCO mAP (July 2026), FiftyOne plugins plus `evaluate_detections` can be assembled into the same result by hand, and two hosted leaderboards update monthly with 50 to 60 models. Readers can see general rankings for free without this tool. `[V]` above
- New differentiators the research supports: one declared convention per model, checked on a calibration subset, never chosen per box from the labels (lmms-eval's approach); scores that do not depend on missing confidence ([ADR 0006](../adr/0006-score-without-confidence.md)); and "your data ranks the models differently from the leaderboard", which only a run on the user's own data can show. `[I]`
- What would close the gap: lmms-eval adding a generic COCO or YOLO folder task, supervision adding a benchmark command, or either leaderboard accepting private data locally. PLAN.md already says to contribute upstream if supervision does. `[I]`
