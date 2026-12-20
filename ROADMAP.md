# Roadmap

Dates are weeks in the maintainer's plan, not promises. The source is [PLAN.md](PLAN.md); this file tracks progress against it.

## Step 0: demand test (week 3, about 3 hours)

- [ ] Pick 50 images labelled in Lannotex.
- [ ] Run three models on them by hand, one per box convention family ([demand-test/protocol.md](demand-test/protocol.md)).
- [ ] Publish a short write-up with overlays: which model won, what each cost, where the box formats went wrong, and how the ranking differs from the public leaderboards.
- [ ] Decide whether to build, using the stop rule below.

### Stop rule

If readers ask how to run the comparison on their own data, build the tool. If nobody responds, stop and swap this project for another. The decision and its evidence will be recorded in an ADR under [docs/adr/](docs/adr/README.md) and linked here.

## Version 0.1: the benchmark (build weeks 4 to 14, launch weeks 15 to 16, about 50 hours)

- [x] Load COCO or YOLO labels and sample a subset.
- [x] Adapter for any OpenAI-compatible endpoint (covers vLLM, Ollama, llama.cpp server, LM Studio, SGLang, OpenRouter), sending base64 images ([ADR 0009](docs/adr/0009-send-base64-and-pre-resize.md)).
- [x] Adapter for Gemini.
- [x] Adapter for Anthropic, with images pre-resized.
- [x] A box-convention profile per model.
- [x] A check on a calibration subset that detects a wrong profile ([ADR 0008](docs/adr/0008-one-convention-per-model-run.md)).
- [x] Precision, recall and F1 as headline; AP50 and mAP labelled with the rank method ([ADR 0006](docs/adr/0006-score-without-confidence.md)).
- [x] Cost and time per image.
- [x] A resumable SQLite cache of responses.
- [x] One HTML report showing the worst failures as image overlays.
- [x] JSON output for CI.
- [ ] README with a demo image, one-line install and real numbers.
- [ ] Draft specs in [docs/specs/](docs/specs/README.md) accepted.

Ticked items have code and tests on synthetic data. None has been run against a real model yet, and every built-in box profile is still unverified. The two open items need real runs.

## Version 0.2: converter (planned)

Write a dataset in the fine-tuning format each model expects: Qwen2.5-VL, Qwen3-VL, PaliGemma, Florence-2 and generic chat JSONL. Each format must be checked against the model's own documentation first; the research did not verify them all.

## Version 0.3: label audit (planned)

Ask a model to check every existing box and export a ranked list of likely mistakes that opens in Lannotex.

## Out of scope

- A hosted service, or anything that uploads images to this project.
- Training or fine-tuning models. Version 0.2 writes training files; it does not train.
- Academic benchmark suites. lmms-eval and VLMEvalKit cover those.
- Throughput-only speed testing. vlmbench covers that.
- A public leaderboard of models.
- Label formats other than COCO and YOLO in version 0.1.
- Point-only models such as Molmo, masks and rotated boxes in version 0.1.
- Choosing a box convention per box from the labels.
- A labelling or annotation GUI.

## Known risks

From [PLAN.md](PLAN.md): the audience is small; demand rests on vendor advice, papers and two issue threads; each model release can change its box format, so profiles need upkeep; and supervision could add a benchmark command. If supervision does, the plan is to contribute this work upstream.

Added after the research of 18 December 2026: lmms-eval already scores VLM detection on a fixed benchmark and could add a generic folder task; and free hosted leaderboards already rank 50 to 60 models in general. See [docs/research/competitors.md](docs/research/competitors.md).
