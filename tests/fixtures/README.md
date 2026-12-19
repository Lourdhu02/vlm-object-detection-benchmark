# fixtures

**Planned. No fixtures yet.** Small files used by the tests.

| Folder | Content |
|---|---|
| [datasets/](datasets/README.md) | Tiny COCO and YOLO datasets with images. |
| [responses/](responses/README.md) | Recorded raw model responses. |
| [expected/](expected/README.md) | Expected results JSON and report snippets for golden tests. |

## Licence rules

These follow [DATA-POLICY.md](../../docs/DATA-POLICY.md#fixtures-in-this-repository) and are enforced in review:

1. Prefer synthetic images (plain shapes on a plain background) where the true box is known exactly. Synthetic images made for this repository are under the repository licence.
2. A real image is allowed only under a licence that permits redistribution. Each real image has a `SOURCE.md` entry next to it: dataset or author, original URL, licence name and link, and any changes made.
3. No private, client or employer images, and no images of identifiable people unless the licence covers it.
4. Recorded responses note model, model version, server, server version, date and prompt profile. Trim them to what the test needs.
5. No file over 200 KB without a reason in the pull request. No model weights.

## Naming

- Datasets: `<format>-<what it tests>`, for example `coco-clipped-boxes`, `yolo-missing-label-file`.
- Responses: `<profile>@<version>/<case>.txt`, for example `qwen3-vl@1/two-boxes-fenced-json.txt`.
- Expected files: the same name as the test case they belong to.
