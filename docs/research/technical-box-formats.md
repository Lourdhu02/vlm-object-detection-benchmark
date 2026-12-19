# Box formats of detection-capable VLMs

Checked on 18 December 2026. Marks are explained in [README.md](README.md). This file records what each model's own documentation says. The conventions the tool will use, and their verification status, live in [BOX-FORMATS.md](../BOX-FORMATS.md).

## Summary

| Model family | Order | Scale | Reference frame | Output form | Mark |
|---|---|---|---|---|---|
| Qwen2.5-VL | `x1, y1, x2, y2` | pixels | image after the processor's resize | JSON, key `bbox_2d` | `[V]` |
| Qwen3-VL | `x1, y1, x2, y2` | 0 to 1000 | original image (relative) | JSON, key `bbox_2d` | `[V]` |
| Qwen3.5 | `x1, y1, x2, y2` | 0 to 1000 | original image (relative) | JSON, key `bbox_2d` | `[V][W]` |
| Gemini (current docs) | `y_min, x_min, y_max, x_max` | 0 to 1000 | original image (relative) | JSON, key `box_2d` | `[V]` |
| Gemma 4 | `y1, x1, y2, x2` | 0 to 1000 | original image (relative) | JSON, key `box_2d` | `[V]` |
| PaliGemma, PaliGemma 2 | `y_min, x_min, y_max, x_max` | 1024 bins (`<loc0000>` to `<loc1023>`) | image as resized to a square | location tokens, then the label | `[S][W]` |
| Florence-2 | `x1, y1, x2, y2` | pixels after `post_process_generation` | original image size passed to the processor | task token `<OD>`; dict of `bboxes` and `labels` | `[V]` |
| Moondream 3 | `x_min, y_min, x_max, y_max` | 0 to 1 | original image (relative) | API objects with named fields | `[V]` |
| Molmo, Molmo 2 | points, not boxes | normalised | original image | `<points coords="...">` text | `[V]` |
| InternVL 3, 3.5 | `x1, y1, x2, y2` | 0 to 1000 | original image (relative) | `<box>` tags | `[S]` |
| Claude (Anthropic) | `x1, y1, x2, y2` | pixels | image after the API's resize | free text or a structured-output schema | `[V]` |
| GPT (OpenAI) | not documented | not documented | not documented | free text | `[V]` |
| Rex-Omni | `x0, y0, x1, y1` after the project's parser | not stated | not stated | parsed by its own library | `[V]` |

## Per model

### Qwen2.5-VL

- The Qwen2.5-VL announcement says boxes and points use absolute coordinates on the image's actual size scale, without normalisation, and shows `bbox_2d` JSON. `[V]` https://qwenlm.github.io/blog/qwen2.5-vl/ (post dated 26 January 2025)
- A Qwen maintainer explains that for training labels the box must be scaled to the image resized by `smart_resize` (multiples of 28). Reply dated 16 October 2025. `[V]` https://github.com/QwenLM/Qwen3-VL/issues/1616
- Consequence: the adapter must know the exact size the processor resized to, or send an image already at that size. `[I]`

### Qwen3-VL

- The official grounding cookbook states the default changed from absolute coordinates to "relative coordinates ranging from 0 to 1000". Its plotting helper divides by 1000 and multiplies by the original width and height. Its detection prompt lists categories and asks for "bbox coordinates in JSON format". `[V]` https://github.com/QwenLM/Qwen3-VL/blob/main/cookbooks/2d_grounding.ipynb
- The README notes the vision patch size moved from 14 to 16 and the resize rounding unit from 28 to 32 between generations. `[V]` https://github.com/QwenLM/Qwen3-VL
- A secondary summary says some cookbook notebooks divide by 999. The official detection helper divides by 1000. `[S][W]` https://deepwiki.com/QwenLM/Qwen3-VL/5.2-spatial-understanding-and-2d-grounding
- Issue #1486: a maintainer confirms 0 to 1000 relative coordinates; a later commenter reports boxes that still did not fit, unresolved. `[V]` https://github.com/QwenLM/Qwen3-VL/issues/1486

### Qwen3.5

- The Voxel51 community plugin converts Qwen3.5 boxes from a 0 to 1000 scale. No Qwen model card was opened. `[V][W]` https://docs.voxel51.com/plugins/plugins_ecosystem/qwen3_5_vl.html
- vLLM lists `Qwen3_5ForConditionalGeneration`, so Qwen3.5 can be served locally. `[V]` https://docs.vllm.ai/en/latest/models/supported_models.html

### Gemini

- The Gemini image understanding guide (now served from aistudio.google.com) says detection coordinates are relative and scaled to `[0, 1000]`, and its example prompt asks for `box_2d` as `[ymin, xmin, ymax, xmax]` normalised to 0 to 1000. Segmentation adds a mask per box from Gemini 2.5 onwards. The page does not list which models support detection. `[V]` https://aistudio.google.com/docs/image-understanding (redirected from https://ai.google.dev/gemini-api/docs/image-understanding)
- The page is internally inconsistent about the mask format (PNG probability map in prose, polygon in the schema). Version 0.1 ignores masks. `[V]` same URL

### Gemma 4

- Google's Gemma image guide shows `{"box_2d": [...], "label": "..."}` output, "relative to a 1000x1000 grid", and a helper that unpacks `y1, x1, y2, x2`. Example prompts: "detect person and cat". `[V]` https://gemma.ai/get-started/capabilities/image/

### PaliGemma and PaliGemma 2

- The prompt syntax is `detect {object} ; {object}` ending in a newline. The page does not describe the output. `[V]` https://gemma.ai/models/paligemma/prompting/
- Output is four `<locNNNN>` tokens per box in `y_min, x_min, y_max, x_max` order over 1024 bins, then the label. Sources are Google's architecture blog and tutorials, seen only in search summaries. `[S][W]` https://developers.googleblog.com/gemma-explained-paligemma-architecture/ and https://pyimagesearch.com/2025/04/14/object-detection-with-the-paligemma-2-model/
- To verify against the official model card before writing a profile. `[I]`

### Florence-2

- Detection uses the task token `<OD>`. `post_process_generation` takes `image_size=(width, height)` and returns `bboxes` as `[x1, y1, x2, y2]` with `labels`. Scores are available only through a separate transition-score example. Licence MIT. Needs `trust_remote_code=True` in the examples. `[V]` https://huggingface.co/microsoft/Florence-2-large
- `<OD>` detects a fixed vocabulary; it does not take the dataset's class list as a prompt. Open-vocabulary use goes through `<CAPTION_TO_PHRASE_GROUNDING>`. `[V]` same URL; consequence for prompting `[I]`
- Florence-2 is not a chat model and is not served through OpenAI-compatible endpoints by the servers checked (see [technical-serving.md](technical-serving.md)). It would need its own adapter. `[I]`

### Moondream

- The detect skill returns objects with `x_min`, `y_min`, `x_max`, `y_max` as normalised values; no confidence is documented. Listed models: `moondream3.1-9B-A2B`, `moondream3-preview`. `[V]` https://docs.moondream.ai/skills/detect

### Molmo and Molmo 2

- Molmo 2 returns points, not boxes, as a `<points coords="...">` payload with normalised coordinates. `[V]` https://huggingface.co/docs/transformers/main/en/model_doc/molmo2
- The original Molmo model card does not describe the pointing format. `[V]` https://huggingface.co/allenai/Molmo-7B-D-0924
- Points cannot be scored with box IoU. A point-in-box hit rate is possible but is a different metric. Out of scope for 0.1. `[I]`

### InternVL

- Third-party papers state InternVL 3 and 3.5 write `[x1, y1, x2, y2]` on 0 to 1000. InternVL's own documentation was not opened. `[S]` https://arxiv.org/pdf/2612.03683
- Repository: 10,177 stars, MIT, last push 22 September 2025. `[V]` https://github.com/OpenGVLab/InternVL

### Claude (Anthropic)

- Anthropic's guide says Claude "works best with absolute pixel coordinates" and does not work well when asked for 0 to 1000 values. Coordinates refer to the image after the API resizes it to fit an edge limit and a visual token budget, which differ between a standard and a high-resolution tier. `[V]` https://platform.claude.com/docs/en/build-with-claude/vision-coordinates
- The guide recommends resizing the image yourself to the size the model would use, and offers a `transformations.oversized_image: "error"` setting that rejects any image the API would resize. `[V]` same URL
- Consequence: the Anthropic adapter pre-resizes, records the sent size, and asks for pixels. `[I]`

### GPT (OpenAI)

- The OpenAI vision guide documents no detection or box output. Its limitations say the model "struggles with tasks requiring precise spatial localization". `[V]` https://developers.openai.com/api/docs/guides/images-vision
- Images are passed as a URL, a base64 data URL or a file ID, with a `detail` setting. `[V]` same URL
- Consequence: GPT models can be run through the generic adapter with an explicit pixel or 0 to 1000 prompt, but there is no documented convention to verify against, so any profile stays unverified until a fixture confirms it. `[I]`

### Rex-Omni

- A 3B model from IDEA Research for detection, pointing and OCR boxes, served with transformers or vLLM; its own parser returns `[x0, y0, x1, y1]`. Licence: IDEA License 1.0, with Qwen terms. 1,651 stars. `[V]` https://github.com/IDEA-Research/Rex-Omni
- The raw coordinate encoding is not documented on the README. Candidate for a later adapter. `[I]`

## What the format research means for the design

- Four families of convention cover the models checked: pixels on a resized frame (Qwen2.5-VL, Claude), 0 to 1000 relative with x first (Qwen3-VL, Qwen3.5, InternVL), 0 to 1000 relative with y first (Gemini, Gemma 4), and other scales (PaliGemma bins, Moondream 0 to 1). `[I]`
- The same JSON key does not imply the same convention: Qwen2.5-VL and Qwen3-VL both use `bbox_2d` with different scales. A profile must be chosen by model, not by key. `[I]`
- FindIt reports that models tend to emit the convention they were trained on even when the prompt asks for another, and tests seven box layouts and six JSON keys. `[V]` https://arxiv.org/html/2606.04282
- supervision 0.34.0 has parsers selected by a `VLM` enum covering PaliGemma, Florence-2, Qwen2.5-VL, Qwen3-VL, DeepSeek-VL2, Gemini 2.0, 2.5, 3.5, 3.6 and 3.7, Moondream and Kosmos-2. `[V]` https://supervision.roboflow.com/latest/detection/utils/vlms/
