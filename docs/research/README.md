# Research

Checked on 18 December 2026. This folder holds the evidence behind [PLAN.md](../../PLAN.md), [ROADMAP.md](../../ROADMAP.md) and the design documents. [RESEARCH.md](../../RESEARCH.md) at the repository root is a one-page summary of it.

## Files

| File | What it covers |
|---|---|
| [claims-check.md](claims-check.md) | Every claim in the original RESEARCH.md and PLAN.md, marked confirmed, corrected or could not verify. Star counts refreshed. |
| [competitors.md](competitors.md) | Tools that benchmark VLM detection, with stars, licence, last release and what each misses. Ends with a verdict on the gap. |
| [technical-box-formats.md](technical-box-formats.md) | Box and coordinate conventions of current detection-capable VLMs, and the prompt each expects. |
| [technical-serving.md](technical-serving.md) | How vLLM, llama.cpp server, Ollama, LM Studio, SGLang and OpenRouter accept images, and which of the models they serve. |
| [technical-scoring.md](technical-scoring.md) | How others score detections that have no confidence score, and which COCO evaluation library to use. |
| [technical-pricing.md](technical-pricing.md) | How hosted API pricing pages are structured, and why prices are not hardcoded. |
| [launch-and-community.md](launch-and-community.md) | Where users gather, their self-promotion rules, how comparable tools launched, and the proposed package name. |

## Method

- Official documentation, model cards, source code and papers were opened first. Vendor blogs and aggregators were used only where nothing primary existed, and are marked as weak.
- Star counts, licences, last push and last release come from the GitHub REST API on 18 December 2026. They change daily.
- Each source file states the date it was checked. Where a page refused automated fetching, the finding is marked `[S]` and the page should be read by hand before it is relied on.
- Model names, prices and leaderboard positions quoted on third-party pages were not checked against the vendors and are not used as facts in the design.

## Evidence marks

| Mark | Meaning |
|---|---|
| `[V]` | The page, source file or API response was opened and read. |
| `[S]` | Seen only in a search result summary. Not opened. |
| `[W]` | Weak source: a vendor blog, marketing page, aggregator or third-party mirror. Opened unless also marked `[S]`. |
| `[I]` | Inference by the maintainer from the evidence, not a sourced fact. |

Marks can combine, for example `[V][W]` for a vendor blog that was opened. Every `[V]`, `[S]` or `[W]` finding carries a URL.

## Updating

Research goes stale quickly in this field. When a finding is rechecked, change its date and mark in place and note the change in the file. Do not delete a corrected claim; strike it through or move it to a "Superseded" list with the reason.
