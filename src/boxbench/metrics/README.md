# metrics

**Planned. No code yet.** Implements [METHODOLOGY.md](../../../docs/METHODOLOGY.md) and [ADR 0006](../../../docs/adr/0006-score-without-confidence.md).

Will contain:

- label matching (class names, synonyms, unknown labels);
- greedy IoU matching per class, with Hungarian matching as an option;
- precision, recall, F1 at 0.5 and averaged over 0.50 to 0.95, AP50 and mAP with the rank method recorded;
- cost per image from token counts and the prices file;
- latency median and 90th percentile, excluding cached responses.

Naming: one file per metric family (`matching`, `accuracy`, `cost`, `latency`).

Tests: hand-checked cases with the expected numbers in the test, and fixture cross-checks against pycocotools and supervision ([technical-scoring.md](../../../docs/research/technical-scoring.md)).
