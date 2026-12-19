# VLM Object Detection Benchmark

[![Licence: Apache-2.0](https://img.shields.io/badge/licence-Apache--2.0-blue)](LICENSE)

Find out which vision-language model detects your objects best, on your own labelled images, on your own machine.

## Status

Pre-release. There is no code and no published package. The project is at step 0 of the [roadmap](ROADMAP.md): a hand-run demand test on 50 images. The tool is built only if that test shows people want to run it on their own data. Nothing in this repository is a measured result yet.

## The problem

Vision-language models (VLMs) can find objects in images, but each one reports boxes differently. Qwen2.5-VL uses absolute pixels on the resized image, Qwen3-VL uses 0 to 1000 relative values, Gemini and Gemma 4 use y-first 0 to 1000 boxes, and Claude uses pixels on its own resized image [V]. Read a box with the wrong convention and the score drops to near zero with no error.

Ultralytics and Roboflow advise testing models on your own images [V][W]. Their leaderboards rank models on fixed benchmarks, not on your data. The open tools are a library (supervision), academic harnesses (lmms-eval, which now scores detection on one fixed benchmark, and VLMEvalKit), speed-only (vlmbench), or parts you assemble yourself (FiftyOne plugins, Roboflow Inference). See [RESEARCH.md](RESEARCH.md) and [docs/research/](docs/research/README.md) for sources and evidence marks.

## What version 0.1 will do

Planned, not built:

- Load COCO or YOLO labels and sample a subset of images.
- Ask each chosen model to find the labelled object classes. Adapters are planned for any OpenAI-compatible endpoint (vLLM, Ollama, llama.cpp server, LM Studio, SGLang, OpenRouter), Gemini and Anthropic.
- Convert every answer to one internal box format using one declared profile per model, and warn before the full run when a profile looks wrong.
- Report precision, recall and F1, plus AP50 and mAP labelled with how boxes were ranked, cost per image and time per image.
- Cache every response in SQLite so a stopped run resumes without paying twice.
- Write one HTML report with the worst failures drawn on the images, and JSON output for CI.

Images stay on your machine unless you choose a hosted model, which then receives the sampled images. See [docs/DATA-POLICY.md](docs/DATA-POLICY.md).

## Planned usage

Planned. No command exists yet. The proposed name is `boxbench` ([ADR 0007](docs/adr/0007-package-name-boxbench.md)); the draft command line is in [docs/specs/cli.md](docs/specs/cli.md).

1. Install from PyPI with one command.
2. Point the tool at an image folder and its COCO or YOLO labels.
3. Choose models and a sample size.
4. Open the HTML report, or read the JSON output in CI.

## How to help now

- Tell us whether you would run this on your data. Start a thread in [Discussions](https://github.com/Lourdhu02/vlm-object-detection-benchmark/discussions).
- Report how a model formats its boxes, with a source, using the box format report issue form.
- Request a model or server with the model support request form.
- Suggest small public datasets whose licence allows redistribution, for test fixtures.
- Review the draft [methodology](docs/METHODOLOGY.md).

See [CONTRIBUTING.md](CONTRIBUTING.md) first.

## Documentation

- [ROADMAP.md](ROADMAP.md): milestones, stop rule and what is out of scope.
- [PLAN.md](PLAN.md) and [RESEARCH.md](RESEARCH.md): the plan, updated after research, and a summary of its evidence.
- [docs/](docs/README.md): architecture, methodology, box formats, data policy, development, testing, releases and decision records.
- [docs/specs/](docs/specs/README.md): draft specifications for version 0.1.
- [docs/research/](docs/research/README.md): the research behind the plan, checked on 18 December 2026.
- [demand-test/](demand-test/README.md): the step 0 protocol.
- [CONTRIBUTING.md](CONTRIBUTING.md), [SUPPORT.md](SUPPORT.md), [SECURITY.md](SECURITY.md), [GOVERNANCE.md](GOVERNANCE.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

## Citing

If you use this project in published work, cite it with the metadata in [CITATION.cff](CITATION.cff). GitHub shows a "Cite this repository" link for it.

## Licence

[Apache-2.0](LICENSE). Copyright 2026 Lourdhu02. See [NOTICE](NOTICE). This is an independent project maintained under the personal account [Lourdhu02](https://github.com/Lourdhu02) and is not affiliated with any employer.
