# VLM Object Detection Benchmark

**Role:** your own project, for credibility and consulting leads.
**Size:** about 50 hours for the first version.
**Schedule:** demand test in week 3, build weeks 4-14, launch weeks 15-16.

## What it is

A local command-line tool. Point it at a folder of images with COCO or YOLO labels. It asks each vision-language model (VLM) you choose to find the same objects, converts every answer to one box format, and reports which model is most accurate, what each costs per image and how long it takes.

## Why there is a gap

- Models disagree on box format. Qwen2.5-VL uses absolute pixels on the resized image; Qwen3-VL uses 0 to 1000 relative values; Gemini and Gemma 4 use y-first 0 to 1000 boxes; Claude uses pixels on its own resized image. All four are now confirmed from vendor documentation. A mismatch gives near-zero scores with no error.
- Ultralytics and Roboflow both tell readers to test models on their own images. Their answers are hosted leaderboards on fixed data, or hosted workflows compared by eye.
- The open tools are a library (supervision), academic harnesses (lmms-eval, VLMEvalKit), speed-only (vlmbench), or parts that can be assembled by hand (FiftyOne plugins, Roboflow Inference). lmms-eval now scores VLM detection with COCO mAP on one fixed benchmark, but it reads each box in whichever convention fits the labels best.
- The gap is narrower than first written, but still open: nothing found runs several VLMs on your own COCO or YOLO folder from one command, with declared box conventions, cost and latency, offline. See [docs/research/competitors.md](docs/research/competitors.md).

## Why you

- You already have readers for COCO, YOLO, Pascal VOC and LabelMe, and geometry validation, in Lannotex.
- The hard parts are coordinate edge cases, a SQLite cache so a stopped run does not pay twice, Pillow overlays and strict tests.
- Running fully offline against local models matches what Lannotex already promises. Your two DGX Sparks can serve the local models.

## Step 0: test the demand first (3 hours, week 3)

- [ ] Pick 50 images you labelled in Lannotex.
- [ ] Run three models on them by hand, one per convention family: Qwen3-VL locally, a Gemini model, and Qwen2.5-VL or Claude (see [demand-test/protocol.md](demand-test/protocol.md)).
- [ ] Publish a short write-up with overlays: which model won, what each cost, where the box formats went wrong, and how the ranking differs from the public leaderboards.
- [ ] Decide: if readers ask how to run it on their own data, build the tool. If nobody responds, swap this project with another.

## First version checklist (about 50 hours)

- [ ] Load COCO or YOLO labels and sample a subset.
- [ ] Adapter for any OpenAI-compatible endpoint (covers vLLM, Ollama, llama.cpp server, LM Studio, SGLang, OpenRouter), sending images as base64 data URLs.
- [ ] Adapter for Gemini.
- [ ] Adapter for Anthropic, with images pre-resized so Claude's pixel boxes map back exactly.
- [ ] A box-convention profile per model.
- [ ] A check on a calibration subset that detects a wrong profile, without ever switching profile per box.
- [ ] Precision, recall and F1 as headline metrics; AP50 and mAP labelled with how boxes were ranked.
- [ ] Cost and time per image.
- [ ] A resumable SQLite cache of responses.
- [ ] One HTML report showing the worst failures as image overlays.
- [ ] JSON output for CI.
- [ ] README with a demo image, one-line install and real numbers.
- [ ] Specs in [docs/specs/](docs/specs/README.md) moved from Draft to Accepted.

Write the model-server adapters, the SQLite result store and the report generator so that projects 04 and 05 can reuse them.

## What it grows into

- **Version 0.2, converter.** Write your dataset in the fine-tuning format each model expects (Qwen2.5-VL, Qwen3-VL, PaliGemma, Florence-2, generic chat JSONL). Check each format against the model's own documentation; the research did not verify them all.
- **Version 0.3, label audit.** Ask a model to check every existing box and export a ranked list of likely mistakes that opens in Lannotex.

About 70% of the code is shared across the three versions [I].

## How it can earn

Consulting: "which model should we use for our vision task" and a fixed-price dataset audit. Later, the label audit can become a paid feature of Lannotex. No published income from a solo developer with this kind of tool was found.

## Risks

- The audience is small. Hundreds to a few thousand stars is the realistic range [I].
- Demand rests on vendor advice, research papers and two issue threads. Nobody counted users.
- Each new model release can change the box format, so the profiles need upkeep.
- supervision could add a benchmark command. If that happens, contribute yours upstream.
- lmms-eval could add a generic task for COCO or YOLO folders, or a hosted leaderboard could accept private data locally. Either would close most of the gap.
- Free hosted leaderboards (Ultralytics, 58 models; Roboflow, 53 models) already answer "which model is best in general". The tool must show why your own data gives a different answer.

## Changes after research, 18 December 2026

The research is in [docs/research/](docs/research/README.md). Every change above, and why:

1. **Gap section rewritten.** lmms-eval added COCO mAP for VLM detection in July 2026 ([odinw13 task](https://github.com/EvolvingLMMs-Lab/lmms-eval/tree/main/lmms_eval/tasks/odinw13)); Roboflow Inference runs VLM Workflows locally ([repo](https://github.com/roboflow/inference)); FiftyOne has local VLM plugins ([example](https://docs.voxel51.com/plugins/plugins_ecosystem/qwen3_5_vl.html)). "The tools are hosted" and "the open tools are a library, academic benchmarks or speed-only" were no longer accurate. The gap holds, narrower. Details: [competitors.md](docs/research/competitors.md).
2. **Gemini convention confirmed**, no longer "reported": [Gemini image understanding](https://aistudio.google.com/docs/image-understanding). Gemma 4 and Claude added from [Gemma's guide](https://gemma.ai/get-started/capabilities/image/) and [Anthropic's coordinates guide](https://platform.claude.com/docs/en/build-with-claude/vision-coordinates).
3. **Step 0 models named by convention family**, so the write-up shows all three kinds of format mistake. Protocol: [demand-test/protocol.md](demand-test/protocol.md).
4. **Step 0 write-up compares with the public leaderboards**, since free hosted rankings now exist ([Ultralytics](https://www.ultralytics.com/benchmarks/vlm), [Roboflow](https://playground.roboflow.com/evals)). A different ranking on your data is the argument for the tool.
5. **OpenAI-compatible adapter covers more servers and sends base64.** Ollama's compatible endpoint takes only base64 data URLs ([docs](https://docs.ollama.com/api/openai-compatibility)). [ADR 0009](docs/adr/0009-send-base64-and-pre-resize.md).
6. **Anthropic adapter pre-resizes.** Claude returns pixels on its resized image and Anthropic recommends resizing first ([docs](https://platform.claude.com/docs/en/build-with-claude/vision-coordinates)). [ADR 0009](docs/adr/0009-send-base64-and-pre-resize.md).
7. **Profile check never chooses per box.** lmms-eval picks each box's reading by best overlap with the labels, which can inflate scores. [ADR 0008](docs/adr/0008-one-convention-per-model-run.md).
8. **F1 replaces mAP as the headline.** With constant scores, pycocotools mAP depends on image order ([source](https://github.com/cocodataset/cocoapi/blob/master/PythonAPI/pycocotools/cocoeval.py)); FindIt, Roboflow and Ultralytics report F1 or precision and recall. [ADR 0006](docs/adr/0006-score-without-confidence.md), [technical-scoring.md](docs/research/technical-scoring.md).
9. **Specs added as a checklist item.** Draft specs now exist in [docs/specs/](docs/specs/README.md).
10. **Two risks added:** lmms-eval or a leaderboard closing the gap, and free leaderboards answering the general question.
11. **Package name proposed: `boxbench`.** Not on PyPI ([JSON API](https://pypi.org/pypi/boxbench/json) returned 404), no notable GitHub repository. [ADR 0007](docs/adr/0007-package-name-boxbench.md).
12. **Claims rechecked.** Two corrections affect earlier text: issue #1486 showed no reopening events, and the Roboflow "yolo vs vlms" post does not advise testing on your own images (a later Roboflow post does). Full list: [claims-check.md](docs/research/claims-check.md).

Nothing in the research says to stop. The step 0 test remains the deciding evidence ([ADR 0005](docs/adr/0005-test-demand-before-building.md)).
