## Problem

Link the issue (`Closes #123`) or describe the problem. Features need an issue labelled `status/accepted`.

## Change

What changes for users. Name any change to the CLI, JSON output, box profiles or cache schema.

## Verification

The exact commands you ran and their results. For a box profile, name the fixture and the model version. For a metric, accuracy, cost or latency claim, include the measured result and how to reproduce it.

## Compatibility

Does this break existing behaviour, output or caches? If so, add a migration note and the `breaking-change` label.

## Checklist

- [ ] The pull request title follows Conventional Commits, for example `fix(boxes): ...`.
- [ ] Local checks from docs/DEVELOPMENT.md pass.
- [ ] Tests added where docs/TESTING.md requires them.
- [ ] Documentation and the `Unreleased` section of CHANGELOG.md updated if users will notice.
- [ ] No private datasets, keys, endpoint URLs with credentials, unlicensed images or model weights.
