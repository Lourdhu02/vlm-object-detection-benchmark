# VLM Object Detection Benchmark

[![Licence: Apache-2.0](https://img.shields.io/badge/licence-Apache--2.0-blue)](LICENSE)

Find out which vision-language model detects your objects best, on your own labelled images, on your own machine.

## Status

Version 0.1 is implemented and tested on synthetic data only. It has not yet been validated against real models, and nothing in this repository is a measured result. There is no published package yet. Every built-in box profile is marked unverified until a fixture with a recorded model response confirms it. The step 0 demand test in the [roadmap](ROADMAP.md) is still open.

## The problem

Vision-language models (VLMs) can find objects in images, but each one reports boxes differently. Qwen2.5-VL uses absolute pixels on the resized image, Qwen3-VL uses 0 to 1000 relative values, Gemini and Gemma 4 use y-first 0 to 1000 boxes, and Claude uses pixels on its own resized image [V]. Read a box with the wrong convention and the score drops to near zero with no error.

Ultralytics and Roboflow advise testing models on your own images [V][W]. Their leaderboards rank models on fixed benchmarks, not on your data. The open tools are a library (supervision), academic harnesses (lmms-eval, which now scores detection on one fixed benchmark, and VLMEvalKit), speed-only (vlmbench), or parts you assemble yourself (FiftyOne plugins, Roboflow Inference). See [RESEARCH.md](RESEARCH.md) and [docs/research/](docs/research/README.md) for sources and evidence marks.

## What version 0.1 does

- Loads COCO or YOLO labels, checks the geometry and samples a subset of images with a fixed seed.
- Asks each chosen model to find the labelled object classes. Adapters exist for any OpenAI-compatible endpoint (vLLM, Ollama, llama.cpp server, LM Studio, SGLang, OpenRouter), Gemini and Anthropic. Whether llama.cpp server, LM Studio and SGLang accept base64 images is not yet checked. Images are sent inline as base64, and resized first where the model answers in pixels of a resized image.
- Converts every answer to one internal box format using one declared profile per model, and stops before the full run when a calibration check suggests another box convention fits much better.
- Reports precision, recall and F1, plus AP50 and mAP labelled with how boxes were ranked, cost per image and time per image.
- Caches every response in SQLite so a stopped run resumes without paying twice, and `boxbench report` re-scores a finished run without calling any model.
- Writes one HTML report with the worst failures drawn on the images, and a versioned `results.json` for CI.

Images stay on your machine unless you choose a hosted model, which then receives the sampled images. The tool names each hosted provider and asks for confirmation first. See [docs/DATA-POLICY.md](docs/DATA-POLICY.md).

## Install

Python 3.11 or later. The package is not on PyPI yet; install it from GitHub:

```sh
uv tool install git+https://github.com/Lourdhu02/vlm-object-detection-benchmark
```

`pip install git+https://github.com/Lourdhu02/vlm-object-detection-benchmark` also works. To work on the code, see [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md).

## Usage

1. Check that the dataset loads:

   ```sh
   boxbench validate --labels instances.json --images ./images
   ```

2. Write a models file. Each entry names an adapter, a model and a box profile; see [examples/](examples/README.md). List the built-in profiles with `boxbench profiles list`.

3. Run the comparison:

   ```sh
   boxbench run --labels instances.json --images ./images --models models.yaml --sample 50
   ```

   For YOLO, pass the dataset YAML or a folder with `images/`, `labels/` and `classes.txt` as `--labels`. Add `--prices prices.yaml` for hosted cost, and `--yes` to confirm hosted providers in a non-interactive shell.

4. Open `boxbench-runs/<run id>/report.html`, or read `results.json` in CI. `--fail-under f1_50=0.6` makes the command exit with code 1 when a model falls below the threshold.

Other commands: `boxbench check-profile` runs only the calibration check, `boxbench report --run DIR` re-scores a run from the cache, and `boxbench cache info` shows what the cache holds. The full command line, options and exit codes are in [docs/specs/cli.md](docs/specs/cli.md).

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
