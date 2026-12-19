# Maintaining

How issues, pull requests and labels are handled. Written for the maintainer and any future triagers.

## Response targets

Targets, not guarantees:

| Item | First response |
|---|---|
| New issue | 7 days |
| New pull request | 7 days |
| Security report | 3 working days (see [SECURITY.md](../SECURITY.md)) |
| Conduct report | 3 working days |

## Triage steps

1. New issues arrive with `status/needs-triage` from the issue forms.
2. Check for duplicates. If found, label `duplicate`, link the original, and close.
3. If it is a security problem filed in public, hide the details, ask the reporter to use private reporting, and close.
4. Set one `type/*` label and any `area/*` labels.
5. Decide:
   - Missing information: `status/needs-info` and a specific question.
   - In scope and wanted: `status/accepted`. Add `good first issue` if it is small and the issue says which files change and what done looks like. Add `help wanted` if the maintainer will not do it soon.
   - Waiting on something else: `status/blocked` with a link to the blocker.
   - Out of scope (see [ROADMAP.md](../ROADMAP.md)): `wontfix`, a one-line reason, and close.
6. Remove `status/needs-triage`.

Box format reports need a source: the model's own documentation, a maintainer statement in an upstream issue, or a reproducible fixture. Record the evidence mark, `[V]`, `[S]` or `[I]`, when the claim goes into [BOX-FORMATS.md](BOX-FORMATS.md).

Model support requests are accepted only when the model or server is publicly available and its box convention can be checked.

## Labels

[.github/labels.yml](../.github/labels.yml) is the single source of truth for names, colours and descriptions. No workflow syncs it. After changing the file, apply each entry with the GitHub CLI:

```sh
gh label create "area/boxes" --color "1D76DB" --description "Box profiles and conversions" --force
```

`--force` updates a label that already exists. Delete GitHub's default labels that are not in the file. `.github/release.yml` groups release notes by these labels, and Dependabot applies `type/chore` and `dependencies`.

| Label | Meaning |
|---|---|
| `type/*` | What kind of change: bug, feature, docs or chore. One per issue. |
| `status/needs-triage` | Not yet reviewed. |
| `status/needs-info` | Waiting on the reporter. |
| `status/accepted` | Agreed; a pull request is welcome. |
| `status/blocked` | Waiting on another issue or upstream. |
| `area/*` | Part of the tool affected. |
| `priority/high` | Breaks scoring, loses data or blocks a release. |
| `breaking-change` | Changes a public contract. Needs a migration note. |
| `security` | Security hardening done in public. Vulnerabilities go through private reporting. |

## Closing and stale issues

There is no stale bot. An issue labelled `status/needs-info` with no reply for 30 days is closed with a comment saying it can be reopened with the missing details. Accepted issues are not closed for age; if one is no longer wanted, it is closed with `wontfix` and a reason. Pull requests waiting on the author for 30 days are closed the same way, with thanks.

## Repository settings

Set these on GitHub. They cannot be stored in files:

- Discussions enabled, with Q&A and Ideas categories matching `.github/DISCUSSION_TEMPLATE/`.
- Private vulnerability reporting enabled.
- Squash merge only, with the pull request title as the commit message. Delete branches after merge.
- A ruleset on `main`: pull request required, no force pushes, no deletion, required status checks once CI has real jobs. A solo maintainer self-reviews in the pull request.
- Tag protection for `v*`.
- A `pypi` environment that requires approval, and a matching trusted publisher on PyPI.
- Dependabot alerts and security updates enabled.
