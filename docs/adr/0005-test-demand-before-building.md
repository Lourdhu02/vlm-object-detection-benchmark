# 0005. Test demand before building

- Status: Accepted
- Date: 2026-12-18

## Context

Demand rests on vendor advice, research papers and two issue threads; nobody counted users (PLAN.md). Small dataset command-line tools get almost no stars `[V]`. The realistic audience is hundreds to a few thousand stars `[I]`.

## Decision

Before writing code, run three models by hand on 50 labelled images and publish a short write-up with overlays. Build the tool only if readers ask how to run it on their own data. If nobody responds, stop and move the time to another project. The outcome will be recorded in a new ADR.

## Consequences

- About 3 hours are risked instead of about 50.
- The write-up doubles as the first real example for the README.
- Until the decision, the repository holds documentation only.
