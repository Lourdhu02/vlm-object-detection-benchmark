# boxes

**Planned. No code yet.** Implements [BOX-FORMATS.md](../../../docs/BOX-FORMATS.md), [ADR 0003](../../../docs/adr/0003-one-internal-box-format.md) and [ADR 0008](../../../docs/adr/0008-one-convention-per-model-run.md).

Will contain:

- the internal box type and IoU;
- conversion from each convention (order, scale, reference frame) to the internal format;
- resize rules that compute the frame a model sees (for example Qwen2.5-VL `smart_resize`, Anthropic tier limits), versioned, used by [ADR 0009](../../../docs/adr/0009-send-base64-and-pre-resize.md);
- the profile loader for [profiles/](profiles/README.md);
- the wrong-profile check on the calibration subset.

Naming: conversions named by what they convert from, for example `from_yxyx_1000`. No model names inside conversion code; model names live only in profile files.

Tests: every conversion branch has a unit test with hand-written numbers; every profile has a fixture ([TESTING.md](../../../docs/TESTING.md)).
