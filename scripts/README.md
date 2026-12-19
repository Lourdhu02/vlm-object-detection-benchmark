# scripts

**Planned. Nothing here yet.** Maintainer scripts that are not part of the package and are not installed with it, for example:

- applying [.github/labels.yml](../.github/labels.yml) with the GitHub CLI ([MAINTAINING.md](../docs/MAINTAINING.md#labels));
- regenerating golden files after an intended output change;
- recording a live response into [tests/fixtures/responses/](../tests/fixtures/responses/README.md) with its header filled in.

Rules: each script says at the top what it changes and must be safe to run twice. Scripts never read or print API keys.
