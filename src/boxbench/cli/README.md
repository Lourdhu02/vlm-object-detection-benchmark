# cli

**Planned. No code yet.** Implements [cli.md](../../../docs/specs/cli.md): commands, options, exit codes and output rules.

Will contain argument parsing, the hosted-provider confirmation prompt, progress output and the final summary table. No business logic: the CLI calls `runner` and `report`.

Naming: one file per command group (`run`, `report`, `profiles`, `cache`, `validate`).

Tests: every exit code in the spec has a test.
