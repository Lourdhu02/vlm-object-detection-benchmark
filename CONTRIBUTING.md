# Contributing

The project is pre-release. Version 0.1 is implemented and tested on synthetic data, but it has not been run against real models. Evidence about models and box formats, such as recorded responses for fixture images, helps as much as code.

Read [README.md](README.md), [PLAN.md](PLAN.md) and [RESEARCH.md](RESEARCH.md) before proposing a change to scope. RESEARCH.md contains search summaries `[S]` and inferences `[I]`; verify a claim before treating it as something the tool will do.

## Ways to help before code exists

- **Box conventions.** If you know how a model reports boxes, open a box format report with a link to the model's own documentation or a reproducible example.
- **Model support.** Request a model or server with the model support request form.
- **Fixture data.** Point to small public COCO or YOLO datasets whose licence allows redistribution.
- **Methodology.** Comment on [docs/METHODOLOGY.md](docs/METHODOLOGY.md) in the Ideas category of Discussions.
- **Documentation.** Typos and broken links can go straight to a pull request.

## Open an issue first

- **Bugs:** use the bug form and include a minimal public reproducer. Never attach private images, labels or keys.
- **Features and new models:** open an issue and wait for the `status/accepted` label before writing code. A pull request for a feature that was not accepted may be closed, however good the code.
- **Breaking changes:** agree the approach in the issue. Larger design changes are recorded as an ADR in [docs/adr/](docs/adr/README.md).
- **Security:** follow [SECURITY.md](SECURITY.md), not a public issue.

## Good first issues

Issues labelled `good first issue` name the files involved and what done looks like. Comment to claim one and the maintainer will assign it. If a claimed issue has no activity for 14 days, it is free for someone else.

## Making a change

1. Fork the repository and branch from `main`. Setup, branches and local checks are in [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md).
2. Keep one problem per pull request.
3. Add a regression test where [docs/TESTING.md](docs/TESTING.md) asks for one.
4. Update the documentation and add a line under `Unreleased` in [CHANGELOG.md](CHANGELOG.md) when users will notice the change.
5. Fill in the pull request template, including the exact commands you ran.

## Commit messages and pull request titles

Use [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/). Pull requests are squash-merged, so the pull request title becomes the commit on `main` and must follow the format too. Scopes match the area labels:

```text
fix(boxes): read Qwen3-VL boxes as 0 to 1000 relative values
feat(adapters): add Gemini adapter
docs(metrics): explain how unscored predictions are ranked
```

Mark a breaking change with `!` after the scope and a `BREAKING CHANGE:` footer.

Commit under your own identity. Check it with `git var GIT_AUTHOR_IDENT` before you push.

## Claims need evidence

Do not state a model's accuracy, cost, latency or box convention, in code, documentation or a pull request, without a reproducible fixture and a measured result. Name the model version and the date measured.

## Never submit

Private datasets, client or employer material, credentials or API keys, endpoint URLs with tokens, model weights you have no right to share, or images whose licence does not allow redistribution. See [docs/DATA-POLICY.md](docs/DATA-POLICY.md).

## Review

The project has one maintainer. The targets are a first reply to new issues within 7 days and a first review of pull requests within 7 days. These are targets, not guarantees. Approval of an idea is not a promise to merge. Review covers scope, correctness, tests, box and metric evidence, data safety and documentation.

## Licence

Contributions are accepted under [Apache-2.0](LICENSE), as section 5 of the licence describes. There is no contributor licence agreement and no sign-off requirement. Only submit work you have the right to share.
