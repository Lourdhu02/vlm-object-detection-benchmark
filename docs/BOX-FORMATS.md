# Box formats

Every model below is **unverified until a fixture confirms it**. A convention moves to "verified" only when a fixture test with a known box passes against a recorded response from that model version ([TESTING.md](TESTING.md)).

Evidence marks follow [research/README.md](research/README.md#evidence-marks): `[V]` page opened, `[S]` search summary only, `[W]` weak source, `[I]` inference. Sources were checked on 18 December 2026; details and quotes are in [research/technical-box-formats.md](research/technical-box-formats.md).

## Documented conventions

"Documented" means the model's own documentation or maintainers state it. It is still "Unverified" here until a fixture test passes.

| Model | Order | Scale | Reference frame | Output | Source | Status |
|---|---|---|---|---|---|---|
| Qwen2.5-VL | `x1, y1, x2, y2` | pixels | image after `smart_resize` | JSON `bbox_2d` | [Qwen2.5-VL post](https://qwenlm.github.io/blog/qwen2.5-vl/), [#1616](https://github.com/QwenLM/Qwen3-VL/issues/1616) `[V]` | Unverified |
| Qwen3-VL | `x1, y1, x2, y2` | 0 to 1000 | original, relative | JSON `bbox_2d` | [grounding cookbook](https://github.com/QwenLM/Qwen3-VL/blob/main/cookbooks/2d_grounding.ipynb) `[V]` | Unverified |
| Qwen3.5 | `x1, y1, x2, y2` | 0 to 1000 | original, relative | JSON `bbox_2d` | third-party plugin `[V][W]` | Unverified, needs an official source |
| Gemini | `y_min, x_min, y_max, x_max` | 0 to 1000 | original, relative | JSON `box_2d` | [Gemini image understanding](https://aistudio.google.com/docs/image-understanding) `[V]` | Unverified |
| Gemma 4 | `y1, x1, y2, x2` | 0 to 1000 | original, relative | JSON `box_2d` | [Gemma image guide](https://gemma.ai/get-started/capabilities/image/) `[V]` | Unverified |
| Claude | `x1, y1, x2, y2` | pixels | image after the API resize | text or structured output | [Anthropic coordinates guide](https://platform.claude.com/docs/en/build-with-claude/vision-coordinates) `[V]` | Unverified |
| InternVL 3, 3.5 | `x1, y1, x2, y2` | 0 to 1000 | original, relative | `<box>` tags | third-party papers `[S]` | Unverified, needs an official source |
| Moondream 3 | `x_min, y_min, x_max, y_max` | 0 to 1 | original, relative | named fields | [detect skill](https://docs.moondream.ai/skills/detect) `[V]` | Unverified; needs a server the tool can reach |
| PaliGemma, PaliGemma 2 | `y_min, x_min, y_max, x_max` | 1024 bins | resized square | `<locNNNN>` tokens | Google blog and tutorials `[S][W]` | Unverified, needs the model card |
| Florence-2 | `x1, y1, x2, y2` | pixels after post-processing | original | `<OD>` task output | [model card](https://huggingface.co/microsoft/Florence-2-large) `[V]` | Out of scope for 0.1: no OpenAI-compatible server found |
| GPT (OpenAI) | none documented | none documented | none documented | text | [vision guide](https://developers.openai.com/api/docs/guides/images-vision) `[V]` | No profile until a fixture defines one |
| Molmo, Molmo 2 | points only | normalised | original | `<points>` text | [Transformers docs](https://huggingface.co/docs/transformers/main/en/model_doc/molmo2) `[V]` | Out of scope for 0.1 |
| Models behind an OpenAI-compatible endpoint | depends on the model served, not the server | | | | `[I]` | Chosen per model |

The same JSON key does not mean the same convention: Qwen2.5-VL and Qwen3-VL both write `bbox_2d` with different scales. A profile is chosen by model, never by key `[I]`.

The FindIt benchmark reports that output format strongly affects measured detection scores and that models tend to keep the format they were trained on `[V]` ([arXiv 2606.04282](https://arxiv.org/html/2606.04282)). A wrong convention gives near-zero scores with no error, which is why each profile needs a fixture and why one convention is used per model per run ([ADR 0008](adr/0008-one-convention-per-model-run.md)).

To add or correct a row, open a box format report with a link to the model's own documentation or a reproducible example.

## Built-in profiles

Version 0.1 ships these profiles under `src/boxbench/boxes/profiles/`. `boxbench profiles list` shows them, and `boxbench profiles show NAME` prints one with its prompt. All are unverified.

| Profile | Model row above | Convention | Resize rule |
|---|---|---|---|
| `qwen2.5-vl@1` | Qwen2.5-VL | `xyxy`, pixels, sent image | `qwen-smart-resize@1` (factor 28) |
| `qwen3-vl@1` | Qwen3-VL | `xyxy`, 0 to 1000, original | none |
| `qwen3.5@1` | Qwen3.5 | `xyxy`, 0 to 1000, original | none |
| `gemini@1` | Gemini | `yxyx`, 0 to 1000, original | none |
| `gemma-4@1` | Gemma 4 | `yxyx`, 0 to 1000, original | none |
| `claude@1` | Claude, standard resolution tier | `xyxy`, pixels, sent image | `anthropic-fit@1` (1568 px edge, 1568 visual tokens) |
| `claude-high-resolution@1` | Claude, high-resolution tier | `xyxy`, pixels, sent image | `anthropic-fit@1` (2576 px edge, 4784 visual tokens) |
| `internvl3@1` | InternVL 3, 3.5 | `xyxy`, 0 to 1000, original, `<box>` tags | none |

A models file may also point `profile` at a YAML file of its own, relative to the models file, for a model with no built-in profile.

## Internal format

**Status: Proposed** (the decision to have one format is [ADR 0003](adr/0003-one-internal-box-format.md)).

Everything is converted to:

- absolute pixel coordinates on the **original** image;
- `[x_min, y_min, x_max, y_max]` as floats;
- origin at the top-left corner, x to the right, y downwards;
- continuous coordinates, with no +1 pixel adjustment.

Boxes that extend past the image are clipped, and the clipping is counted. Boxes with zero or negative area are rejected and counted. Both counts appear in the report.

Dataset labels are converted the same way: COCO `[x, y, width, height]` in pixels, and YOLO normalised `[x_centre, y_centre, width, height]` scaled by the image size read from the file.

## What a profile records

- profile name and version;
- coordinate order (`xyxy`, `yxyx`, or centre and size);
- scale: pixels, 0 to 1, or 0 to 1000;
- reference frame: original image or resized input, and how the resized size is obtained;
- the source for the convention and its evidence mark;
- the fixture that verifies it, or "unverified".

For resized-image conventions, the tool resizes the image itself to the size the model would use and sends it at that size, so the model's frame equals the sent image ([ADR 0009](adr/0009-send-base64-and-pre-resize.md)). No server checked reports the resized size in its response ([research/technical-serving.md](research/technical-serving.md#the-resized-image-problem)).

A profile also records:

- the resize rule and its version, for resized-frame profiles;
- the prompt template, since some models expect a specific wording (for example PaliGemma's `detect` prefix or Gemma 4's "detect ... output only json").
