# integration tests

**Planned.** Runs the loaders, runner, cache and report together on fixture datasets with a fake adapter that returns recorded text. Covers resume after interruption, cache reuse, failure counting and every exit code in [cli.md](../../docs/specs/cli.md#exit-codes).

No network. Temporary folders only; tests must not write to the repository.
