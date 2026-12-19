# live tests

**Planned.** Call real model servers. Skipped unless explicitly enabled and the needed endpoint or key variable is set. Never run on pull requests in CI, since they need keys and cost money ([TESTING.md](../../docs/TESTING.md)).

A live test that finds a new output shape must add that response, trimmed and licensed, to [fixtures/responses/](../fixtures/responses/README.md) so the golden tests cover it offline.
