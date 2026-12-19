# datasets

**Planned. No code yet.** Implements the dataset input section of [data-formats.md](../../../docs/specs/data-formats.md#dataset-input) and user stories FS-1 and FS-2 in [functional.md](../../../docs/specs/functional.md).

Will contain:

- a COCO detection loader and a YOLO detection loader, each producing the same in-memory dataset with boxes in the internal format ([BOX-FORMATS.md](../../../docs/BOX-FORMATS.md#internal-format));
- geometry checks (clipping, zero area, size mismatch, EXIF orientation) with counts;
- seeded sampling and the dataset fingerprint (rule DF-4).

Naming: one file per format (`coco`, `yolo`), one for validation, one for sampling. Format-specific code stays in its own file.

Tests: unit tests on tiny label files under [tests/fixtures/datasets/](../../../tests/fixtures/datasets/README.md).
