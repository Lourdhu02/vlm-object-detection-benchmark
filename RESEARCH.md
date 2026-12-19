# VLM Object Detection Benchmark: research summary

First collected 16 December 2026; rechecked in depth on 18 December 2026. The evidence, method and full source list are in [docs/research/](docs/research/README.md). This page is the short version.

Marks: `[V]` page opened, `[S]` search summary only, `[W]` weak source (vendor blog, aggregator), `[I]` inference.

## Demand

- Qwen maintainers give different box rules for Qwen2.5-VL (pixels on the resized image) and Qwen3-VL (0 to 1000 relative) in issue #1616; #1486 shows the same confusion and is still open. Neither thread names a tool. `[V]` https://github.com/QwenLM/Qwen3-VL/issues/1616, https://github.com/QwenLM/Qwen3-VL/issues/1486
- The FindIt paper finds output format strongly affects measured detection scores. `[V]` https://arxiv.org/html/2606.04282
- Ultralytics (4 December 2026) and Roboflow (27 November 2026) both advise testing models on your own images. `[V][W]` https://www.ultralytics.com/blog/vlm-vs-open-vocabulary-object-detection, https://roboflow.com/blog/best-vlms-for-object-detection
- Real demand is still unmeasured: the step 0 test exists to measure it. `[I]`

## Box formats

Verified from each vendor's documentation: Qwen2.5-VL pixels on the resized frame, Qwen3-VL `bbox_2d` on 0 to 1000, Gemini and Gemma 4 `box_2d` as `[ymin, xmin, ymax, xmax]` on 0 to 1000, Claude pixels on the API-resized frame, Moondream 0 to 1. OpenAI documents no box format. `[V]` Details: [docs/research/technical-box-formats.md](docs/research/technical-box-formats.md).

## Existing tools (stars on 18 December 2026)

| Tool | Stars | Licence | What it leaves open |
|---|---:|---|---|
| roboflow/supervision | 52,095 | MIT | Library with VLM parsers and metrics; no command that runs a comparison. `[V]` |
| EvolvingLMMs-Lab/lmms-eval | 4,533 | MIT pipeline code, other notes | Has COCO mAP for VLM detection on ODinW since July 2026; own data needs a dataset and task YAML; picks a box reading per box using the labels. `[V]` |
| open-compass/VLMEvalKit | 4,521 | Apache-2.0 | RefCOCO grounding only. `[V]` |
| voxel51/fiftyone | 11,413 | Apache-2.0 | Detection evaluation plus community VLM plugins; no cost or latency, one plugin per model. `[V]` |
| roboflow/inference | 2,524 | Apache-2.0 core | Runs VLM Workflows locally; no evaluation block. `[V]` |
| vlm-run/vlmbench | 6 | Apache-2.0 | Speed only. `[V]` |
| Ultralytics VLM Leaderboard, Roboflow Vision Evals | hosted | | 58 and 53 models on fixed benchmarks, updated mid-December 2026. `[V][W]` |

**Verdict:** the gap holds but is narrower than first written. No tool found runs several VLMs on a user's own COCO or YOLO folder from one command with declared conventions, cost and latency, offline. `[I]` See [docs/research/competitors.md](docs/research/competitors.md).

## Scoring

Most VLMs give no confidence. Others set scores to 1.0 (RF100-VL, lmms-eval), rank by listing order (Ultralytics) or report F1 only (FindIt). With constant scores, pycocotools mAP depends on image order. This project leads with F1 and labels mAP. `[V]` source, `[I]` choice. See [docs/research/technical-scoring.md](docs/research/technical-scoring.md).

## Label audit (version 0.3)

ClipGrader reports 91% on perturbed COCO boxes but is trained for the task `[V]`. CVAT puts its quality-control UI and SAM auto-labelling in paid plans `[V]`. FiftyOne's Verified Auto Labeling is Enterprise-only `[S]`. AutoVDC's error count on KITTI could not be confirmed from its abstract. See [docs/research/claims-check.md](docs/research/claims-check.md).

## Base rate

Small dataset CLIs get few stars: cvflow 5, panlabel 17, hotcoco 18, labelformat 92 `[V]`. Launches with a visible, runnable result did better on Hacker News than libraries or lists `[V]` small sample, `[I]` pattern. See [docs/research/launch-and-community.md](docs/research/launch-and-community.md).

## Could not verify

- Reddit self-promotion rules (pages could not be fetched).
- PaliGemma's location-token format from an official model card.
- InternVL's box format from its own documentation.
- Whether llama.cpp server, LM Studio and SGLang accept base64 data URLs.
- The consulting price, AutoVDC's KITTI count, cleanlab ObjectLab's requirements, and Roboflow's hosted converter pages.
