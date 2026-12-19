# 0006. Lead with F1, and label mAP when models give no confidence

- Status: Accepted (2026-12-19)
- Date: 2026-12-18
- Issue: none yet

## Context

Most VLMs return boxes with no confidence score. COCO-style AP needs a ranking. Others handle this in different ways ([technical-scoring.md](../research/technical-scoring.md)):

- RF100-VL and the lmms-eval `odinw13` task set every score to 1.0 and run pycocotools `[V]`.
- The Ultralytics VLM Leaderboard ranks boxes by the order the model listed them `[V][W]`.
- FindIt reports F1 at IoU 0.5 and no mAP; Roboflow's legacy evals used F1 averaged over IoU 0.5 to 0.95 `[V]`.

pycocotools breaks ties with a stable sort, within and across images, so a constant score makes mAP depend on image order `[V]` source, `[I]` consequence.

## Decision

- The headline metrics are precision, recall and F1 at IoU 0.5, and F1 averaged over IoU 0.50 to 0.95 in steps of 0.05. Per class and overall.
- mAP (0.50 to 0.95) and AP50 are reported as secondary. For a model with no scores, boxes are ranked by the order the model listed them within an image, and images are taken in a fixed order (sorted image ID). The report and JSON mark these values "rank by listing order".
- When a model does return scores, they are used, and the value is marked "model scores".
- Matching for F1 is greedy by IoU within class, the same as for mAP, so the two agree on what counts as a true positive. Hungarian matching is a recorded option for comparison with FindIt.

## Consequences

- The main ranking does not depend on information the model never gave.
- Readers who expect mAP still get it, with its weakness stated.
- Results are comparable in kind with FindIt, Roboflow and Ultralytics, though not in value (different data and prompts).
- Metric code must implement F1 sweeps as well as mAP, and fixtures must show the image-order effect.

## Alternatives considered

- Constant score 1.0 with pycocotools only: what two existing tools do, but the result depends on image order.
- Ask the model for a confidence: models can write a number, but it is not calibrated and some ignore the request. May be added later as an option, never as the default.
- Drop mAP: simpler, but readers would ask for it and compare against leaderboards that report it.
