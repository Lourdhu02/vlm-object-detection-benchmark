# Development workflow

The package lives in `src/boxbench/` and its tests in `tests/`. `pyproject.toml` holds the dependencies and the ruff, mypy and pytest settings; `uv.lock` pins every version, and CI installs from it with `uv sync --locked`.

## Tooling

| Task | Tool |
|---|---|
| Environments, lock file, builds | [uv](https://docs.astral.sh/uv/) |
| Lint and format | ruff |
| Type checks | mypy |
| Tests | pytest |

Python 3.11, 3.12 and 3.13 are supported on Linux, Windows and macOS. The ruff, mypy and pytest settings live in `pyproject.toml`, including the paths mypy checks (`src` and `tests`, strict mode), so the commands below need no arguments.

Runtime dependencies are kept to three: Pillow, httpx and PyYAML. Add another only with a reason in the pull request.

## Setup

`uv sync` creates `.venv` from `uv.lock`, including the `dev` group (pytest, ruff, mypy). `uv run pytest` then confirms the setup works:

```sh
uv sync
uv run pytest
uv run boxbench --help
```

Add a dependency with `uv add <package>`, or `uv add --dev <package>` for tools. Commit `pyproject.toml` and `uv.lock` together.

## Local checks

Run these before opening a pull request. CI runs the same commands, in the same order, in `.github/workflows/ci.yml`:

```sh
uv run ruff format --check
uv run ruff check
uv run mypy
uv run pytest
```

Run `uv build` as well when packaging changed. The built-in profile YAML files under `src/boxbench/boxes/profiles/` must be in the wheel.

`uv run ruff format` and `uv run ruff check --fix` apply fixes. Tests must not call real model APIs by default; see [TESTING.md](TESTING.md).

Documentation links are checked by `.github/workflows/docs.yml` with lychee in offline mode.

## Branches and parallel work

- `main` is the integration branch and should stay releasable once software exists.
- Use short-lived `feat/<topic>`, `fix/<topic>`, `docs/<topic>` or `chore/<topic>` branches, each with one purpose.
- Use a separate Git worktree for parallel tasks. Do not share a working tree between active branches.
- Create `release/vX.Y` only when a supported release line needs backports. Do not keep an idle release branch.
- Tag published versions as `vX.Y.Z`. Do not move a published tag.

Example from the repository root:

```sh
git fetch origin
git switch main
git pull --ff-only
git worktree add .worktrees/issue-123 -b fix/issue-123 main
git worktree list
```

Run checks and commit inside `.worktrees/issue-123`. After the pull request is merged and the worktree has no uncommitted changes:

```sh
git worktree remove .worktrees/issue-123
git branch -d fix/issue-123
git worktree prune
```

The `.worktrees/` directory is ignored. Each worktree needs its own `uv sync`. Use `git status` before switching or removing a worktree.

## Commits

Commit messages and pull request titles follow [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/). Pull requests are squash-merged into `main`, so the title is what ends up in history. Types: `feat`, `fix`, `docs`, `test`, `refactor`, `perf`, `build`, `ci`, `chore`. Scopes match the package folders in [ARCHITECTURE.md](ARCHITECTURE.md#folders-and-modules): `datasets`, `adapters`, `boxes`, `parsing`, `runner`, `metrics`, `cache`, `report`, `cli`. A breaking change uses `!` and a `BREAKING CHANGE:` footer.

## Commit identity

Maintainer commits must use the `Lourdhu02` identity, never the machine's global Git author. Check before every commit:

```sh
git var GIT_AUTHOR_IDENT
git var GIT_COMMITTER_IDENT
```

If either is wrong, set `user.name` and `user.email` with `git config --local` in this repository. Do not change global Git configuration for this project. Contributors commit under their own identity.

## What never goes in the repository

Private datasets, credentials and API keys, `.env` files, model weights without the right to share them, and employer or client material. Fixture rules are in [DATA-POLICY.md](DATA-POLICY.md).

Do not claim accuracy, cost, latency or a box convention without a reproducible fixture and a measured result.

## Pull requests and `main`

A pull request needs a clear problem, a focused diff, passing checks and updated documentation. Resolve review comments before merging. Do not merge with failing checks. Repository rules for `main` are listed in [MAINTAINING.md](MAINTAINING.md).

## Backports

Fix `main` first. If a supported release line also needs the fix, cherry-pick the reviewed commit to a branch from `release/vX.Y`, run that line's checks, and open a separate backport pull request. Record any behaviour differences. Do not merge one release branch into another.
