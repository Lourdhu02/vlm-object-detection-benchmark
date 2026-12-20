# Command-line specification, version 0.1

**Status: Draft**, 18 December 2026. Implemented in version 0.1 and tested with fake model adapters; not yet used against real models. The command name follows [ADR 0007](../adr/0007-package-name-boxbench.md).

## Commands

| Command | Purpose | Calls models? |
|---|---|---|
| `boxbench validate` | Load and check a dataset; print counts and problems. | No |
| `boxbench run` | Sample, run the calibration check, call every model, score, write the results JSON and HTML report. | Yes |
| `boxbench check-profile` | Run only the calibration check for each model and print the best-fitting convention. | Yes, on the calibration subset |
| `boxbench report` | Re-score and rewrite the report from the cache and a previous run's settings. | No |
| `boxbench profiles list` | List built-in box profiles with version and verification status. | No |
| `boxbench profiles show NAME` | Show one profile's fields and source. | No |
| `boxbench cache info` | Show cache location, schema version, entry counts per model. | No |

Example: `boxbench run --labels instances.json --images ./images --models models.yaml --sample 50`

## Options for `run`

| Option | Required | Default | Meaning |
|---|---|---|---|
| `--labels PATH` | yes | | COCO JSON file, or a YOLO dataset YAML or folder. |
| `--images DIR` | for COCO | for YOLO, from the dataset YAML | Image folder. |
| `--format coco\|yolo` | no | detected from `--labels` | Label format. |
| `--models FILE` | yes | | Models file ([data-formats.md](data-formats.md)). |
| `--sample N` | no | 50 | Number of images. `all` uses every image. |
| `--seed N` | no | 0 | Sampling seed. |
| `--calibration N` | no | 5 | Images used by the profile check. `0` skips it, with a warning in the report. |
| `--continue-on-profile-warning` | no | off | Run even if the check suggests another convention. |
| `--prices FILE` | no | none | Prices file. Without it, hosted cost is "unknown". |
| `--out DIR` | no | `./boxbench-runs/<run id>/` | Where the results JSON, report and overlays go. |
| `--cache PATH` | no | `./.boxbench/cache.sqlite` | SQLite cache. |
| `--no-cache` | no | off | Do not read the cache; still write to it. |
| `--repeat N` | no | 1 | Call each request N times, bypassing the cache for repeats, and report spread. |
| `--concurrency N` | no | 1 | Parallel requests per model. Recorded, since it changes latency. |
| `--timeout SECONDS` | no | 120 | Per request. |
| `--fail-under METRIC=VALUE` | no | none | For CI, for example `f1_50=0.6`. Repeatable. Applies to every model unless prefixed `model:`. |
| `--yes` | for hosted models in non-interactive use | off | Confirms that named providers will receive the sampled images. |
| `--json-only` | no | off | Skip the HTML report. |
| `--quiet`, `--verbose` | no | | Output level. |

`report` takes `--run DIR`, optional `--out DIR` (default: the run folder), `--json-only`, `--quiet` and `--verbose`. It reads `run-settings.json` from the run folder. `check-profile` takes the dataset, models, sampling, calibration, cache, timeout and confirmation options of `run`, and exits with 5 when a profile warning is raised. `cache info` takes `--cache PATH`. `validate` takes `--labels`, `--images` and `--format`.

## Behaviour rules

| ID | Rule |
|---|---|
| CLI-1 | Before the first request, print each hosted provider that will receive images and the number of images. Without `--yes`, ask; in a non-interactive shell, exit with code 2. |
| CLI-2 | Never print or write API keys. Keys come only from environment variables named in the models file. |
| CLI-3 | A run stopped by Ctrl+C keeps every finished response in the cache and exits with 130. |
| CLI-4 | Progress goes to standard error; the final summary table and file paths go to standard output. |
| CLI-5 | `--quiet` prints only errors and the paths written. |
| CLI-6 | Every option can also be read from a run file in a later version; 0.1 uses flags only. |

## Exit codes

| Code | Meaning |
|---|---|
| 0 | Success. Results written. |
| 1 | Run finished, but a `--fail-under` threshold was not met. |
| 2 | Usage error: bad flag, missing file, or hosted confirmation missing. |
| 3 | Dataset error: labels unreadable, no images, or no valid boxes. |
| 4 | Models or prices file invalid, or a key variable missing. |
| 5 | Profile check warning, run not continued (without `--continue-on-profile-warning`). |
| 6 | Every request to at least one model failed (endpoint unreachable or rejected). Partial results are still written. |
| 7 | Cache schema newer than this version or unreadable. |
| 130 | Interrupted. |

## Outputs

| File | Content |
|---|---|
| `results.json` | Versioned results ([data-formats.md](data-formats.md)). |
| `report.html` | One self-contained file, images embedded at reduced size. |
| `overlays/` | PNG overlays of the worst failures, also embedded in the report. |
| `run.log` | Plain-text log without keys or full prompts. |
| `run-settings.json` | Input paths, options, sampled and calibration image IDs and the cache key of each response, read by `boxbench report`. |

The summary printed at the end lists, per model: F1 at 0.5, precision, recall, failed and unparseable counts, median time per image and cost per image, and the path to the report.
