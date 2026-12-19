# Scoring detections that have no confidence score

Checked on 18 December 2026. Marks are explained in [README.md](README.md).

## The problem

COCO-style AP ranks predictions by confidence and integrates the precision and recall curve. Most VLMs return boxes with no score. Without a ranking, there is no curve, only one precision and recall point per model. `[I]`

## What others do

| Who | Method | Mark |
|---|---|---|
| RF100-VL paper (Roboflow) | Sets every missing confidence to 1.0, skips NMS for these models, runs pycocotools with `maxDets = 500`. | `[V]` https://arxiv.org/html/2505.20612v3 |
| lmms-eval `odinw13` task | Uses `pred.get("score", 1.0)`, then pycocotools `COCOeval`. Also reports IoU accuracy at 0.1 to 0.9. Added in July 2026 (commit "feat(odinw13): add COCO mAP metrics (#1375)"). | `[V]` https://github.com/EvolvingLMMs-Lab/lmms-eval/tree/main/lmms_eval/tasks/odinw13 |
| Ultralytics VLM Leaderboard | Ranks boxes by listing order, "earlier meaning more confident", then scores with the Ultralytics YOLO validation metrics; sorts by mAP50 and also reports mAP50-95, precision, recall and F1. A failed request counts as no predictions. | `[V][W]` https://www.ultralytics.com/benchmarks/vlm |
| Ultralytics auto-annotation post | Precision and recall count every returned box at IoU 0.5, with no hidden operating point. | `[V][W]` https://www.ultralytics.com/blog/vlm-auto-annotation-precision-recall |
| FindIt benchmark | No mAP. Primary metric F1 at IoU 0.5 after Hungarian matching with cost 1 minus IoU; also mean IoU and format adherence. Unparseable output counts as an empty list. No NMS. | `[V]` https://arxiv.org/html/2606.04282 |
| Roboflow Vision Evals (legacy, superseded 13 October 2026) | Positive micro-F1, averaged over IoU 0.5 to 0.95. | `[V][W]` https://playground.roboflow.com/evals/legacy?category=detection |
| Roboflow Vision Evals (current) | Ranks by mAP@50, reports F1@50, precision and recall. Methodology for missing scores not stated. | `[V][W]` https://playground.roboflow.com/evals |

## What a constant score does in pycocotools

- `COCOeval` sorts detections per image with `np.argsort(-score, kind='mergesort')`, a stable sort, so equal scores keep their input order. `[V]` https://github.com/cocodataset/cocoapi/blob/master/PythonAPI/pycocotools/cocoeval.py
- In `accumulate`, detections from all images are concatenated and sorted the same way, so with equal scores the precision and recall curve follows image order. `[V]` same file
- Consequence: with a constant score of 1.0, mAP depends on the order images were evaluated in, not only on the predictions. Two runs on the same predictions in a different image order can give different mAP. `[I]` from the source above; to be shown with a fixture before 0.1.
- The default `maxDets` is `[1, 10, 100]`; a model that lists more than 100 boxes in an image is truncated unless raised, which RF100-VL did. `[V]` same file and RF100-VL above

## Conclusion for this project

- Headline metrics: precision, recall and F1 at IoU 0.5, plus F1 averaged over IoU 0.50 to 0.95. They need no confidence and match what FindIt, Roboflow's legacy evals and Ultralytics report. `[I]`
- mAP is still reported, because readers expect it, using listing order within an image as the rank and a fixed image order across images. It is labelled "rank by listing order" in the report and JSON. For models that do return scores, true scores are used and labelled as such. `[I]`
- Matching: greedy by IoU per class, as COCO does, for mAP; Hungarian matching for F1 is an option to cross-check against FindIt. The choice is recorded in the results. `[I]`
- Decision proposed in [ADR 0006](../adr/0006-score-without-confidence.md).

## COCO evaluation libraries

| Library | Licence | Latest | Notes | Mark |
|---|---|---|---|---|
| pycocotools (PyPI) | PyPI licence field "FreeBSD"; upstream cocoapi licence text is BSD-style, copyright Piotr Dollar and Tsung-Yi Lin | 2.0.11 on PyPI | Reference implementation. The original `cocodataset/cocoapi` repository was last pushed 17 April 2024 and still calls `np.float` in `accumulate`. | `[V]` https://pypi.org/project/pycocotools/ and https://github.com/cocodataset/cocoapi |
| faster-coco-eval | Apache-2.0 (GitHub) | 1.8.0 release 24 August 2026; 1.8.1 on PyPI | 148 stars. Faster drop-in replacement. | `[V]` https://github.com/MiXaiLL76/faster_coco_eval |
| hotcoco | MIT | | 18 stars. Rust with Python bindings, describes itself as a drop-in for pycocotools. | `[V]` https://github.com/derekallman/hotcoco |
| supervision metrics | MIT | 0.34.0, 16 December 2026; Python 3.10 or later | Has mAP, precision, recall and F1. 0.33.2 changed precision, recall and F1 so empty predictions without `class_id` count as misses. | `[V]` https://github.com/roboflow/supervision/releases and https://pypi.org/project/supervision/ |

**Choice.** Compute metrics in this project, small and fully tested, and cross-check the mAP on fixtures against pycocotools as the reference and supervision as a second opinion ([TESTING.md](../TESTING.md)). All three licences are compatible with Apache-2.0 as test-time dependencies. `[I]`
