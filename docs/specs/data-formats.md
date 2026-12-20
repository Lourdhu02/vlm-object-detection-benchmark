# Data formats, version 0.1

**Status: Draft**, 18 December 2026. Implemented in version 0.1: cache schema version 1 and results schema version 1. All schemas are versioned from the first release ([ARCHITECTURE.md](../ARCHITECTURE.md)).

## Dataset input

### COCO

| Field | Use |
|---|---|
| `images[].id`, `file_name`, `width`, `height` | Image identity and path relative to `--images`. Size is checked against the file. |
| `annotations[].image_id`, `category_id`, `bbox` | `bbox` is `[x, y, width, height]` in pixels. |
| `annotations[].iscrowd` | Crowd boxes are ignored for matching, as COCO does. |
| `categories[].id`, `name` | Class names sent in the prompt. |

Segmentation, keypoints and `area` are ignored.

### YOLO

- A dataset YAML with `names` (list or mapping) and image paths, or a folder with `images/` and `labels/` and a `classes.txt`.
- One `.txt` per image: `class x_centre y_centre width height`, normalised 0 to 1. Lines with more than 5 values (segments, keypoints) are rejected and counted.
- An image with no label file is treated as having no objects and is reported.

### Rules for both

| ID | Rule |
|---|---|
| DF-1 | Image size is read from the file. If COCO `width` or `height` disagree, the file wins and the image is listed in the report. |
| DF-2 | EXIF orientation is not applied. Images with an orientation tag other than 1 are listed, since labelling tools differ on it. |
| DF-3 | Boxes outside the image are clipped and counted; zero or negative area boxes are rejected and counted ([BOX-FORMATS.md](../BOX-FORMATS.md)). |
| DF-4 | The dataset fingerprint is a SHA-256 of the label file contents and the sorted image file names and sizes, not the pixels. |

## Models file (YAML)

One entry per model. Fields:

| Field | Required | Meaning |
|---|---|---|
| `name` | yes | Label used in the report. Unique. |
| `adapter` | yes | `openai-compatible`, `gemini` or `anthropic`. |
| `base_url` | for `openai-compatible` | Endpoint root. Must not contain credentials. |
| `model` | yes | Model identifier sent to the server. |
| `profile` | yes | Box profile name and version, for example `qwen3-vl@1`. |
| `api_key_env` | for hosted | Name of the environment variable holding the key. |
| `hosted` | no | Overrides the automatic local or hosted decision (local means a loopback or private-network address). |
| `prompt` | no | Override of the profile's prompt template. Recorded. |
| `max_output_tokens`, `temperature` | no | Generation settings. Defaults from [METHODOLOGY.md](../METHODOLOGY.md). |
| `notes` | no | Free text: quantisation, hardware. Copied to the results. |

## Prices file (YAML)

| Field | Meaning |
|---|---|
| `model` | Matches `model` in the models file. |
| `input_per_million`, `output_per_million` | Price per million tokens. |
| `currency` | ISO code, for example `USD`. |
| `checked_on` | Date the user read the price. Required. |
| `source` | URL of the pricing page. Required. |
| `tier` | Optional: `standard`, `batch`, `flex`. |

See [technical-pricing.md](../research/technical-pricing.md) for why prices are never built in.

## Box profile file (YAML, shipped with the tool)

Fields as listed in [BOX-FORMATS.md](../BOX-FORMATS.md): name, version, coordinate order, scale, reference frame, resize rule, response parser, prompt template, source URL, evidence mark, fixture or "unverified".

## Cache schema (SQLite)

Cache schema version 1. Tables:

| Table | Columns | Notes |
|---|---|---|
| `meta` | `key`, `value` | Holds `schema_version` and the tool version that created the file. |
| `requests` | `cache_key` (primary), `adapter`, `endpoint_host`, `model`, `prompt_text`, `settings_json`, `image_sha256`, `original_w`, `original_h`, `sent_w`, `sent_h`, `resize_rule`, `created_at` | `endpoint_host` is the host and port only, never a path with tokens. |
| `responses` | `cache_key`, `repeat_index`, `status` (`ok`, `http_error`, `timeout`, `refused`), `raw_text`, `model_version_returned`, `input_tokens`, `output_tokens`, `reported_cost`, `latency_ms`, `started_at`, `finished_at`, `error_message` | One row per attempt kept for a repeat; retries of a failed call replace the row. |

`cache_key` is a SHA-256 of canonical JSON holding adapter, endpoint host, model, prompt text, generation settings, image SHA-256, sent size and resize rule. Parsing and scoring results are not cached; they are recomputed so that `boxbench report` can apply fixes.

## Results JSON

Results schema version 1. Top level:

| Key | Content |
|---|---|
| `schema_version` | Integer. |
| `tool_version` | Package version. |
| `run` | ID, start and end times, seed, sample size, sampled image IDs, calibration image IDs, dataset fingerprint, label format, class names, IoU thresholds, matching method. |
| `models` | List, one object per model (below). |
| `warnings` | Run-level warnings: skipped calibration, size mismatches, EXIF orientation. |

Per model:

| Key | Content |
|---|---|
| `name`, `adapter`, `model`, `model_version_returned`, `hosted` | Identity. |
| `profile` | Name, version, verification status. |
| `settings` | Prompt text, generation settings, concurrency, repeat count, notes. |
| `counts` | Images, requests, cache hits, failed, unparseable, boxes returned, boxes clipped, boxes rejected, unknown labels. |
| `metrics` | `precision_50`, `recall_50`, `f1_50`, `f1_50_95`, `ap_50`, `map_50_95`, `rank_method` (`model_scores` or `listing_order`), `per_class` list. With repeats, each value has `mean`, `min`, `max`. |
| `cost` | `status` (`measured`, `reported`, `unknown`, `not_applicable`), `per_image`, `total`, `currency`, `price_checked_on`, `price_source`. |
| `latency` | `median_ms`, `p90_ms`, `first_request_ms`, `excluded_cached`. |
| `profile_check` | Alternatives tried, score of each, best fit, whether a warning was raised. |

API keys, full base URLs with paths, and image pixels never appear in the results.

## HTML report contents

1. Run summary: dataset, sample, seed, date, tool version, and the line "Scores apply to these images, this prompt and these model versions on this date".
2. Ranking table with the metrics, cost and latency above, and the `rank_method` shown next to mAP.
3. Data leaving the machine: which providers received how many images.
4. Profile check results per model.
5. Per-class table.
6. Worst failures: for each model, the images with the most missed and false boxes, drawn on the image (labels green, predictions red, matched pairs linked).
7. Failed and unparseable responses, with the raw text trimmed.
8. Reproducibility block: everything listed in [METHODOLOGY.md](../METHODOLOGY.md).
