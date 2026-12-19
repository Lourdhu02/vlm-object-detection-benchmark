# unit tests

**Planned.** Pure logic with no files and no network: box conversions, resize rules, IoU, matching, metrics, cost arithmetic, cache key stability. See [TESTING.md](../../docs/TESTING.md#kinds-of-test).

One subfolder per package module (`boxes/`, `metrics/`, `parsing/` and so on) once code exists. Every metric test writes its expected numbers in the test, worked out by hand.
