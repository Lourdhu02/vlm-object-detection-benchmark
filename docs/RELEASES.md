# Releases and support

No version has been published yet. This is the policy for the first and later releases.

## Versioning

The project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html). Before `1.0.0`, an incompatible change may land in a new minor version and will be called out in the changelog and release notes. After `1.0.0`, an incompatible change to a public contract needs a new major version unless a documented deprecation path applies.

The public contracts are listed in [ARCHITECTURE.md](ARCHITECTURE.md): command-line interface, JSON output schema, box profile format and cache schema. Define and test them before the first release.

The package version in `pyproject.toml` follows PEP 440, so a release candidate is `0.1.0rc1` and its tag is `v0.1.0rc1`.

## Release candidates

Publish a release candidate when a public contract, a box profile or a data format changed, and always before `0.1.0` and `1.0.0`. Release candidates go to PyPI as pre-releases, which `pip` and `uv` skip unless asked. Leave a candidate out for at least 7 days before the final release, and fix only regressions in that window.

## Release checklist

1. Open a release issue listing the version and the pull requests going in.
2. Review open bugs labelled `priority/high`, open security reports, and dependency updates.
3. Confirm every box profile changed since the last release has a fixture test.
4. Update `CHANGELOG.md`: move `Unreleased` entries under the new version and date, and add migration notes for breaking changes.
5. Set the version in `pyproject.toml` and run `uv lock`.
6. Merge the release pull request after CI passes on all platforms.
7. Tag the merge commit on `main` as `vX.Y.Z` and push the tag. Do not move a published tag.
8. Approve the `pypi` environment deployment when the release workflow asks.
9. Check that PyPI shows the new version and that the attestation is listed for the build.
10. In a clean environment, install the published package and run one end-to-end comparison on the fixture dataset with a local model.
11. Publish GitHub release notes, generated from labels by `.github/release.yml` and edited by hand. Include known issues, supported Python versions and contributors.
12. Close the release issue and update [ROADMAP.md](../ROADMAP.md).

If a release is broken, publish a new patch version. Yank the broken version on PyPI if it can harm users; never delete or replace it.

## Publishing and provenance

`.github/workflows/release.yml` runs on tags matching `v*`. It builds with `uv build`, creates a build provenance attestation for the files in `dist/`, and publishes to PyPI with trusted publishing through the `pypi` environment. No PyPI token is stored in the repository or its secrets. The workflow skips itself while `pyproject.toml` does not exist.

Before the first release, the maintainer must register the trusted publisher on PyPI for this repository, workflow file and environment, and require approval on the `pypi` environment.

## Support window

The latest minor release receives bug and security fixes. Older lines receive fixes only if the release notes name a support end date. An LTS line needs a written support window, supported platforms and a backport policy before release; no version is LTS by default.

Box profiles depend on model versions outside this project's control. A profile that a model release breaks is fixed in the next patch release of the supported line, not in older lines.

Security fixes are prepared privately, released, then disclosed as described in [SECURITY.md](../SECURITY.md). Before archiving the project, follow the steps in [GOVERNANCE.md](../GOVERNANCE.md).
