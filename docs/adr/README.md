# Architecture Decision Records

Each file records one decision that shapes the design, why it was made, and what it costs. The process is in [0001](0001-record-architecture-decisions.md) and [GOVERNANCE.md](../../GOVERNANCE.md).

| ADR | Title | Status |
|---|---|---|
| [0001](0001-record-architecture-decisions.md) | Record architecture decisions | Accepted |
| [0002](0002-offline-first-local-cli.md) | Offline-first local command-line tool | Accepted |
| [0003](0003-one-internal-box-format.md) | One internal box format with per-model profiles | Accepted |
| [0004](0004-sqlite-response-cache.md) | SQLite cache for model responses | Accepted |
| [0005](0005-test-demand-before-building.md) | Test demand before building | Accepted |
| [0006](0006-score-without-confidence.md) | Lead with F1, and label mAP when models give no confidence | Accepted |
| [0007](0007-package-name-boxbench.md) | Name the package and command `boxbench` | Accepted |
| [0008](0008-one-convention-per-model-run.md) | Choose one box convention per model per run, never per box | Accepted |
| [0009](0009-send-base64-and-pre-resize.md) | Send images as base64 data URLs, pre-resized for resized-frame models | Accepted |

To propose a decision, copy [0000-template.md](0000-template.md) to the next free number, set the status to Proposed, and open a pull request. An accepted ADR is not edited later except to change its status; a new ADR supersedes it.
