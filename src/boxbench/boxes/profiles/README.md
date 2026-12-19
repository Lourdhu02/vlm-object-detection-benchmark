# profiles

**Planned. No profile files yet.** One YAML data file per model family and profile version, with the fields in [data-formats.md](../../../../docs/specs/data-formats.md#box-profile-file-yaml-shipped-with-the-tool).

Naming: `<family>@<version>.yaml`, for example `qwen3-vl@1.yaml`. A changed convention or prompt is a new version, never an edit to a released one.

Each file must carry the source URL and evidence mark from [technical-box-formats.md](../../../../docs/research/technical-box-formats.md), and either the fixture that verifies it or `unverified`.

Planned first profiles, in the order the step 0 test needs them: Qwen3-VL, Qwen2.5-VL, Gemini, Gemma 4, Claude. Then InternVL, Moondream, PaliGemma.
