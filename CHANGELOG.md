# Changelog

All notable changes to this project are recorded in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html). Release steps are in [docs/RELEASES.md](docs/RELEASES.md).

## [Unreleased]

### Added

- `boxbench` package for Python 3.11 to 3.13, with the `boxbench` command: `validate`, `run`, `check-profile`, `report`, `profiles list`, `profiles show` and `cache info`.
- COCO and YOLO loaders with clipping, zero-area, size-mismatch and EXIF orientation checks, seeded sampling and a dataset fingerprint.
- One internal box format, conversions from each box convention, and the `qwen-smart-resize@1` and `anthropic-fit@1` resize rules.
- Built-in box profiles, all unverified: `qwen2.5-vl@1`, `qwen3-vl@1`, `qwen3.5@1`, `gemini@1`, `gemma-4@1`, `claude@1`, `claude-high-resolution@1` and `internvl3@1`.
- Parsers for JSON box lists and `<box>` tags.
- Adapters for OpenAI-compatible endpoints, Gemini and Anthropic, sending base64 images, retrying timeouts, HTTP 429 and 5xx up to three times, and removing keys from error messages.
- Wrong-profile check on a calibration subset that warns and stops, and never switches profile.
- Precision, recall and F1 at IoU 0.5, F1 averaged over IoU 0.50 to 0.95, AP50 and mAP labelled with the rank method, cost per image and latency.
- SQLite response cache, schema version 1, so stopped runs resume and finished runs can be re-scored.
- Results JSON, schema version 1, and a single-file HTML report with overlays of the worst failures.
- Example models and prices files under `examples/`.
- Unit and integration tests on synthetic images and mocked HTTP. No test calls a real model.
- Project documentation, contribution process, issue forms and GitHub workflows. No software yet.
- Research notes under `docs/research/`, draft specifications under `docs/specs/`, ADRs 0006 to 0009 (Proposed), and the planned folder layout with a README in each folder.

[Unreleased]: https://github.com/Lourdhu02/vlm-object-detection-benchmark/commits/main
