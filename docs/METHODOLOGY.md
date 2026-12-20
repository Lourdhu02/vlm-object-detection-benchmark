# Evaluation methodology

**Status: Proposed.** This is how version 0.1 scores models. It is implemented and tested on synthetic data; nothing has been measured on real models. Updated on 18 December 2026 with the findings in [research/technical-scoring.md](research/technical-scoring.md). Comments are welcome in the Ideas category of Discussions.

## What is compared

For each sampled image, every chosen model is asked to find the object classes present in the dataset's labels. Its answer is parsed, converted to the internal box format ([BOX-FORMATS.md](BOX-FORMATS.md)) and compared with the labels.

## Sampling

- The run samples a subset of images with a fixed, recorded seed. The same images go to every model.
- The sample is drawn once per run and stored, so a resumed run uses the same images.

## Prompting

- One prompt template per run, listing the dataset's class names. The prompt text is stored in the output.
- A model gets its own wrapper only where its documentation asks for a specific grounding format. That wrapper is part of its box profile and is versioned with it. Examples: Qwen3-VL's cookbook asks to "Report bbox coordinates in JSON format"; Gemini's guide asks for `box_2d` as `[ymin, xmin, ymax, xmax]` on 0 to 1000; Anthropic advises asking Claude for pixel coordinates, not 0 to 1000 `[V]` ([research/technical-box-formats.md](research/technical-box-formats.md)).
- Images are sent inline as base64, pre-resized for models that answer in pixels of a resized frame ([ADR 0009](adr/0009-send-base64-and-pre-resize.md)).
- Temperature is set to 0, or the lowest value the server accepts. Maximum output length is the same for every model.

## Matching predictions to labels

1. Model labels are matched to dataset class names after lower-casing and trimming. A user-supplied synonym map can add more names. A box whose label matches no class counts as a false positive and is listed in the report.
2. Within each image and class, predictions are taken in order of confidence, or in the order the model listed them when it gives no confidence, and each is matched to the unmatched label box with the highest IoU, if that IoU reaches the threshold.
3. Each label box matches at most one prediction. Unmatched predictions are false positives; unmatched labels are false negatives.

## Accuracy metrics

Decision proposed in [ADR 0006](adr/0006-score-without-confidence.md).

- **Headline: precision, recall and F1 at IoU 0.5**, overall and per class. These need no confidence score. FindIt, Roboflow's evals and the Ultralytics leaderboard all report F1 or precision and recall for VLMs `[V]`.
- **F1 averaged over IoU 0.50 to 0.95** in steps of 0.05, to reward tight boxes.
- **AP50 and mAP (0.50 to 0.95)**, COCO style, as secondary figures. When a model returns no scores, boxes are ranked by listing order within an image and images are taken in sorted ID order, and the value is labelled "rank by listing order". RF100-VL and lmms-eval instead set every score to 1.0 `[V]`; in pycocotools that makes mAP depend on image order, because ties keep input order `[V]` source, `[I]` consequence.
- **Cross-check.** mAP on fixtures is compared with pycocotools and supervision before release ([TESTING.md](TESTING.md)). Not done yet.
- **Optional Hungarian matching** for F1, recorded in the results, so numbers can be compared with FindIt's method. Not implemented in version 0.1; the results record `greedy_iou_per_class`.

## Failures are counted, not dropped

An image where the request fails, times out, or returns nothing that parses counts as zero predictions for that image, which makes every label in it a false negative. The report lists the number of failed and unparseable responses per model. Dropping them would flatter unreliable models.

## Wrong-profile check

Before the main run, a calibration subset (5 images by default) is sent to each model. Its boxes are read with the declared profile and with the common alternatives: x and y swapped, 0 to 1000 relative, 0 to 1 relative, pixels on the original, pixels on the resized frame. If an alternative scores clearly better, the run stops with a warning unless told to continue. It never switches profile on its own, and never chooses a reading per box ([ADR 0008](adr/0008-one-convention-per-model-run.md)). lmms-eval's detection task does choose per box, using the labels, which can inflate scores `[V]` ([research/competitors.md](research/competitors.md)). The threshold for "clearly better" is not decided.

## Cost per image

- Hosted models: input and output tokens as reported by the API, multiplied by a price per token that the user supplies with the date the price was checked and the pricing page URL. If the API reports no token counts, cost is shown as unknown rather than estimated. Where the API returns its own cost (OpenRouter's `usage.cost`), that figure is used and marked "reported" `[V]`.
- No prices ship with the tool: pricing pages change by date, tier and prompt length and show no revision date ([research/technical-pricing.md](research/technical-pricing.md)).
- Local models: no API cost. Cost is shown as not applicable; electricity and hardware are not estimated.

## Latency

- Wall-clock time per request, from sending to receiving the complete response, including network time for hosted models.
- Reported as median and 90th percentile per model.
- Cached responses are excluded from latency figures.
- The first request to a local model is reported separately, since it can include model loading.
- Concurrency is recorded, because it changes latency.

## Repeat runs

Model outputs vary between calls even at temperature 0, and hosted models can change behind the same name. A run can repeat each request a chosen number of times, bypassing the cache, and the report then shows the spread of each metric. A single run is the default and is labelled as such.

## Recorded for reproducibility

Every result records:

- tool version and box profile versions;
- a fingerprint of the label file and image list (not the images);
- sample seed and the list of sampled image IDs;
- for each model: name, the version string the server returned, adapter type, prompt, generation settings and, for local models, quantisation and hardware;
- prices used and the date they were checked;
- start and end times of the run.

Endpoint URLs containing credentials and API keys are never recorded.

## Choices made in version 0.1

These details are fixed in the code and recorded in `results.json`. They are open to change after real runs.

- Model scores rank boxes only when every prediction of a model in the run carries one; otherwise the rank method is listing order.
- AP uses 101-point interpolated precision, as pycocotools does, with at most 100 boxes per image and class. Classes with no label boxes in the sample are left out of AP and mAP. mAP is the mean over the ten IoU thresholds and the classes.
- A prediction lying inside a crowd box of its class (intersection over the prediction's own area at or above the threshold) is ignored. Crowd boxes are never counted as missed.
- A box whose label matches no class counts as a false positive in the overall figures and is left out of the per-class table. Label synonyms are supported in the code but not yet exposed on the command line.
- Predicted boxes are clipped to the image and counted; boxes with zero or negative area after conversion are rejected and counted, and score nothing.
- The profile check scores each reading by F1 at IoU 0.5 on the calibration images. A reading is "clearly better" when its F1 is at least 0.2 higher than the declared profile's.
- Latency is the time of the last attempt of a request. The first request that was not served from the cache is reported on its own; the median and 90th percentile (nearest rank) cover the rest.
- Cost uses successful responses only. It is "reported" when every response carries the API's own cost, "measured" when every response has token counts and the prices file has the model, and "unknown" otherwise. Gemini thinking tokens are counted as output tokens.
- Defaults: temperature 0, at most 2048 output tokens, 5 calibration images, 50 sampled images, seed 0.
- The cache key covers the adapter, endpoint host, model ID, prompt, generation settings, image hash, sent size and resize rule. Two model entries that make the same request share cached answers.

## What the results do not show

Scores apply to the sampled images, the prompt and the model versions on that date. They are not a general ranking of models.
