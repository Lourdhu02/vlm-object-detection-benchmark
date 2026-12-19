# Security policy

## Supported versions

No version has been released.

| Version | Security fixes |
|---|---|
| None released | Not applicable |

From version 0.1.0, the latest minor release line will receive security fixes. Older 0.x lines will not, unless the release notes name a support end date. See [docs/RELEASES.md](docs/RELEASES.md).

## Reporting a vulnerability

Report privately. Do not open a public issue.

- Preferred: [GitHub private vulnerability reporting](https://github.com/Lourdhu02/vlm-object-detection-benchmark/security/advisories/new), once the repository is public and the feature is enabled.
- Email: [b.lourdhuraju1234@gmail.com](mailto:b.lourdhuraju1234@gmail.com).

Include the affected version or commit, steps to reproduce, and the impact you expect. Do not send private datasets, real API keys or exploit files hosted elsewhere; a synthetic image or label file is enough.

## What to expect

These are targets for a single maintainer, not guarantees:

- Acknowledgement within 3 working days.
- An initial assessment within 14 days.
- A fix or a published advisory within 90 days of the report. If a fix takes longer, the maintainer will agree a date with you.

Fixes are prepared privately, released, and then disclosed in a GitHub security advisory. Reporters are credited unless they ask not to be.

## Threats specific to this project

The tool, once built, will read files people download from the internet and send data to model servers. Reports in these areas are in scope:

- **Untrusted image files.** Malformed or oversized images that crash or exhaust memory when decoded, for example decompression bombs passed to Pillow.
- **Untrusted label files.** COCO JSON or YOLO text files with paths that escape the dataset folder, very large or deeply nested JSON, or class names that inject script into the HTML report.
- **API keys for hosted models.** Keys must be read from the environment and must never appear in the cache, the HTML report, the JSON output, logs or error messages.
- **Model endpoints.** A user-configured OpenAI-compatible endpoint receives the sampled images. The tool must not send images or keys to any host the user did not configure.
- **Local cache files.** The SQLite cache holds model responses, prompts and image references. It must not store keys, and a damaged or tampered cache must fail safely rather than produce wrong results silently.
- **Release artifacts.** Packages are built and published only from tagged GitHub Actions runs with provenance attestations.

Out of scope: wrong detections from a model, vulnerabilities in a hosted model provider, and problems in dependencies that this project does not make worse. Report those to the provider or dependency, and tell us if this project should change.
