# tests

**Planned. No tests yet.** The policy is in [TESTING.md](../docs/TESTING.md); commands are in [DEVELOPMENT.md](../docs/DEVELOPMENT.md).

| Folder | Kind | Network | Runs in CI |
|---|---|---|---|
| [unit/](unit/README.md) | Pure logic | no | yes |
| [integration/](integration/README.md) | Modules together, fake adapter, temporary cache | no | yes |
| [golden/](golden/README.md) | Recorded responses through parser, profiles, metrics and report | no | yes |
| [live/](live/README.md) | Real model servers | yes | no, opt-in only |
| [fixtures/](fixtures/README.md) | Data used by the tests above | | |

Naming: test files mirror the package path, for example a test for `boxbench/boxes` conversions lives in `unit/boxes/`. Test names say the behaviour, for example "clips box past right edge".

The default test run must pass offline with no keys set.
