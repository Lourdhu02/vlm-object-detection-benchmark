# parsing

**Planned. No code yet.** Turns a model's raw text into labelled boxes in that model's own convention, before [boxes/](../boxes/README.md) converts them. Implements the parser field of each profile in [BOX-FORMATS.md](../../../docs/BOX-FORMATS.md).

Will contain parsers for:

- JSON lists with `bbox_2d` (Qwen) or `box_2d` (Gemini, Gemma 4), including JSON inside code fences;
- PaliGemma `<locNNNN>` tokens;
- plain `[x1, y1, x2, y2]` lists in text.

Rules:

- A parser never guesses the convention; it only extracts numbers and labels.
- Unparseable output is reported as such, with the raw text kept, and counts as zero predictions ([METHODOLOGY.md](../../../docs/METHODOLOGY.md)).
- supervision's `from_vlm` parsers may be used as a cross-check in tests ([technical-box-formats.md](../../../docs/research/technical-box-formats.md)).

Naming: one file per output syntax, not per model.

Tests: golden files of real responses under [tests/fixtures/responses/](../../../tests/fixtures/responses/README.md).
