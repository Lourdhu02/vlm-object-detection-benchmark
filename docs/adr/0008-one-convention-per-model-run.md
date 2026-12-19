# 0008. Choose one box convention per model per run, never per box

- Status: Accepted (2026-12-19)
- Date: 2026-12-18
- Issue: none yet

## Context

[ADR 0003](0003-one-internal-box-format.md) gives each model a declared profile. The lmms-eval `odinw13` task takes another route: for each predicted box it tries pixel, 0 to 1 and 0 to 1000 readings and keeps whichever overlaps a same-label ground-truth box most `[V]` https://github.com/EvolvingLMMs-Lab/lmms-eval/tree/main/lmms_eval/tasks/odinw13. That uses the labels to interpret the prediction, so a wrong box can be rescued by the answer key, and it never tries y-first order, which Gemini and Gemma 4 use `[V]` ([technical-box-formats.md](../research/technical-box-formats.md)).

## Decision

- Each model in a run uses exactly one profile for every box.
- The profile comes from the model's declared profile, or from the user.
- The wrong-profile check runs on a small calibration subset before the main run. It scores the alternatives (x and y swapped, 0 to 1000, 0 to 1, pixels on original, pixels on resized) and warns if one is clearly better. It never switches profile silently. The user can accept the suggestion and rerun.
- The calibration images, the alternatives tried and their scores are recorded in the results.

## Consequences

- Scores cannot be inflated by choosing a reading per box from the labels.
- A model whose output format varies from box to box is scored as it is, and the report shows the parse and fit problems. That is the honest answer for a user choosing a model.
- The check needs labelled images; the calibration subset is taken from the same sample with a fixed seed.

## Alternatives considered

- Per-box best fit, as in lmms-eval: inflates scores and hides real format failures.
- No check: a wrong profile gives near-zero scores with no error, the problem the project exists to catch.
