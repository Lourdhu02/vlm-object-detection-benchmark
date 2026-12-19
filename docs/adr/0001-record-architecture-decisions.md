# 0001. Record architecture decisions

- Status: Accepted
- Date: 2026-12-18

## Context

The project has one maintainer and expects occasional contributors. Design choices such as the box format and the cache are easy to forget and hard to rediscover from code. Contributors also need to know which choices are settled before they propose changes.

## Decision

Record design decisions as numbered Markdown files in `docs/adr/`, using [0000-template.md](0000-template.md). A decision is proposed in a pull request, stays open for comment for at least 7 days, and is accepted or rejected by the maintainer. Accepted ADRs are superseded, not rewritten.

## Consequences

- Each significant change has a written reason that can be linked from issues and reviews.
- Small decisions stay in issues and pull requests, to keep the ADR list short.
