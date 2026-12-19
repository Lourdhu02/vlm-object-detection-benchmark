# Demand test protocol

**Status: Draft**, 18 December 2026.

## Images

- 50 images labelled in Lannotex, from a set whose licence allows publishing overlays. If no such set exists, use a public dataset with a redistribution licence and say so in the write-up ([DATA-POLICY.md](../docs/DATA-POLICY.md)).
- Export labels as COCO. Record the class list and box count.

## Models

Chosen to cover the three convention families found in [technical-box-formats.md](../docs/research/technical-box-formats.md):

| Slot | Suggested model | Convention | Where it runs |
|---|---|---|---|
| Local, x-first 0 to 1000 | Qwen3-VL (8B or 32B) | `bbox_2d`, 0 to 1000 | vLLM or Ollama on a DGX Spark |
| Hosted, y-first 0 to 1000 | a current Gemini model | `box_2d`, `[ymin, xmin, ymax, xmax]`, 0 to 1000 | Gemini API |
| Pixels on a resized frame | Qwen2.5-VL locally, or Claude | pixels after resize | local, or Anthropic API with pre-resized images |

Record the exact model identifier, server and version, quantisation, and the date.

## Steps

1. Write the prompt for each model from its documentation; keep the text.
2. Send each image once, temperature 0. Save every raw response unchanged in `results/responses/`.
3. Convert boxes with the documented convention. Then also read them with the wrong conventions (x and y swapped, pixels instead of 0 to 1000) to show what a mistake does to the score.
4. Score precision, recall and F1 at IoU 0.5 by hand or with a notebook kept outside the repository; check a few images by eye.
5. Record token counts and the price page with its date for hosted models; record median time per image for all.
6. Draw overlays for the five worst images per model.
7. Compare each model's rank with its rank on the public leaderboards on the same date ([competitors.md](../docs/research/competitors.md)).

## Write-up

Short: which model won on these images, what each cost and took, where the box formats went wrong, and how the ranking differed from the public leaderboards. End by asking readers whether they would run this on their own data, and link this repository's Discussions.

## Decision

Apply the stop rule in [ROADMAP.md](../ROADMAP.md#stop-rule). Record the outcome, with links to the replies that justify it, in a new ADR.
