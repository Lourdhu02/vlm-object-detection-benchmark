# Testing

There are no tests yet. This is the policy the first code will follow. Commands are in [DEVELOPMENT.md](DEVELOPMENT.md).

## Kinds of test

- **Unit tests** cover pure logic: box conversions, COCO and YOLO parsing, IoU, matching, precision, recall and mAP, cost arithmetic. They use no files and no network.
- **Fixture tests** run the loaders and the profile check on tiny datasets kept in the repository. Prefer synthetic images (plain shapes on a plain background) where the true box is known exactly. Real images are allowed only under a licence that permits redistribution, recorded next to the fixture. See [DATA-POLICY.md](DATA-POLICY.md).
- **Golden-file tests** replay recorded model responses through the parser, profiles and metrics, and compare JSON output and report content against checked-in expected files. Each recorded response notes the model, version, server and date it came from.
- **Live tests** call real models. They are opt-in, skipped by default and never run in CI on pull requests, because they need keys and cost money.

The default `uv run pytest` must pass offline, with no keys set.

## When a regression test is required

- Every bug fix: a test that fails before the fix and passes after it.
- Any new or changed box profile: a fixture with a known box and a recorded response in that model's convention. A profile is not marked verified without one.
- Any change to matching or metric code: a hand-checked case with the expected numbers written in the test.
- Any change to the JSON output schema or cache schema: a test that reads the previous version or fails with the documented message.
- Any parser change prompted by real model output: the output that broke it, as a golden file.

Documentation-only changes need no test.

## Metrics accuracy

Before 0.1.0, the mAP results on the fixtures will be cross-checked against an established implementation, and the comparison kept as a test. A disagreement is a bug until explained.

## Coverage

There is no global percentage gate; a number alone rewards trivial tests. Reviewers expect every branch of the box conversion and metric code to be exercised, and will ask for tests where it is not. Coverage reporting in CI may be added later and will be documented here when it is.
