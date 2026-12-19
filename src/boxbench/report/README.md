# report

**Planned. No code yet.** Implements the results JSON and HTML report sections of [data-formats.md](../../../docs/specs/data-formats.md#results-json) and user stories FS-10 and FS-12.

Will contain the results JSON writer with `schema_version`, the overlay drawer (Pillow) and the single-file HTML report.

Rules: the report embeds the user's images, so it is written only to the output folder the user chose ([DATA-POLICY.md](../../../docs/DATA-POLICY.md)). No external scripts, fonts or trackers in the HTML.

Tests: golden-file tests compare JSON and report structure against files in [tests/fixtures/expected/](../../../tests/fixtures/expected/README.md).
