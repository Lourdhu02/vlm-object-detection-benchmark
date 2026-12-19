# 0002. Offline-first local command-line tool

- Status: Accepted
- Date: 2026-12-18

## Context

Ultralytics and Roboflow advise testing models on your own images `[S]`. The tools that do this, such as Roboflow Playground and the Ultralytics VLM leaderboard, are hosted and need the images uploaded `[S]`. Many datasets cannot be uploaded. The maintainer's Lannotex project already promises fully offline use, and local models can be served on the maintainer's own hardware.

## Decision

Build a command-line tool that runs on the user's machine. With local models it needs no network beyond the user's own model server. Hosted model adapters are optional, and only they send data off the machine. The project runs no service of its own.

## Consequences

- Private datasets can be benchmarked against local models without leaving the user's network.
- Users must install Python tooling and run or reach a model server themselves.
- There is no shared leaderboard; results belong to the user.
- Hosted adapters must make clear which provider receives the images ([DATA-POLICY.md](../DATA-POLICY.md)).

## Alternatives considered

- A hosted web service: duplicates existing hosted tools and requires uploading images.
- A library only: supervision already provides parsers and mAP as a library `[V]`, but no command that runs a comparison.
