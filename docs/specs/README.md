# Specifications for version 0.1

**Status: Draft.** Written 18 December 2026. Version 0.1 implements them and its tests cover them on synthetic data. They stay Draft until runs against real models confirm them, and may change then.

| Spec | What it fixes |
|---|---|
| [functional.md](functional.md) | Who the tool is for, user stories, scope and non-goals. |
| [cli.md](cli.md) | Commands, options, exit codes and outputs. |
| [data-formats.md](data-formats.md) | Dataset input, models and prices files, cache schema, results JSON and report contents. |
| [adapter-contract.md](adapter-contract.md) | What each model adapter must do and return. |

Related design documents: [ARCHITECTURE.md](../ARCHITECTURE.md), [METHODOLOGY.md](../METHODOLOGY.md), [BOX-FORMATS.md](../BOX-FORMATS.md) and the [ADRs](../adr/README.md). The research behind these specs is in [research/](../research/README.md).

## Rules for these specs

- The command name `boxbench` follows [ADR 0007](../adr/0007-package-name-boxbench.md), which is Proposed. If the name changes, change it here in one pass.
- A spec moves from Draft to Accepted in a pull request once the matching code and tests exist. After 1.0.0, changes to the CLI, results JSON, box profiles or cache schema follow [RELEASES.md](../RELEASES.md).
- Use "must" for requirements and "may" for options. Give each requirement an ID (for example `CLI-3`) so tests and issues can point to it.
