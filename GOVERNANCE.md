# Governance

This is an independent project maintained through the personal GitHub account [@Lourdhu02](https://github.com/Lourdhu02). No employer or company controls its roadmap, releases or contributor access.

## Model

The project has one maintainer, listed in [MAINTAINERS.md](MAINTAINERS.md). The maintainer sets scope, accepts or declines issues, merges pull requests and publishes releases. Anyone can propose a change through an issue, a discussion or a pull request.

[ROADMAP.md](ROADMAP.md) is a starting point, not a promise. Evidence from users, such as the step 0 demand test, can change priorities or stop the project.

## How decisions are recorded

- Small decisions are explained in the issue or pull request where they are made.
- Decisions that shape the design, such as the internal box format, the cache, a public output schema or dropping a model adapter, are recorded as Architecture Decision Records in [docs/adr/](docs/adr/README.md). An ADR is proposed in a pull request and stays open for comment for at least 7 days unless it fixes a security problem.
- A breaking change needs an ADR or an accepted issue, a migration note and a changelog entry.

## From contributor to maintainer

1. **Contributor:** anyone with a merged pull request, a confirmed box format report or a useful review.
2. **Triager:** after about three months of regular, careful issue triage or review, the maintainer may offer the GitHub triage role. Triagers label, reproduce and close duplicates; they do not merge.
3. **Maintainer:** after sustained review and merged work across more than one area, the maintainer may offer write access. The offer, the person's areas and their permissions are agreed in a public issue and recorded in MAINTAINERS.md before access is granted.

Release rights (the PyPI project and the `pypi` environment) are granted separately and only to maintainers who have reviewed at least one release.

## Continuity

A single maintainer is the main risk to this project. To reduce it:

- Everything needed to build and release is in this repository: [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md), [docs/RELEASES.md](docs/RELEASES.md) and the workflows in `.github/workflows/`.
- Releases are published by GitHub Actions through PyPI trusted publishing, not from a personal machine.
- If the maintainer plans to step away for more than two months, they will pin an issue saying so, update the status in README.md, and name anyone holding the triage role.
- If there is no maintainer activity for six months and no notice, users should assume the project is unmaintained. Apache-2.0 allows anyone to fork it; please publish a fork under a different package name.

## Archiving

Before archiving, the maintainer will publish a final release or status notice listing known problems and stale box profiles, point to any active fork, and then archive the repository on GitHub. An archived project is not maintained, and the README will say so.
