# runner

**Planned. No code yet.** Implements the run flow in [ARCHITECTURE.md](../../../docs/ARCHITECTURE.md#data-flow) and user stories FS-2 to FS-6, FS-9 and FS-13 in [functional.md](../../../docs/specs/functional.md).

Will contain:

- the run plan: sample, calibration subset, model list, hosted-provider confirmation;
- the loop over images and models, cache first, then adapter;
- repeats, concurrency and interruption handling (CLI-3 in [cli.md](../../../docs/specs/cli.md)).

Naming: `plan` for what will run, `execute` for running it. No metric code here.

Tests: integration tests with a fake adapter and a temporary cache ([tests/integration/](../../../tests/integration/README.md)).
