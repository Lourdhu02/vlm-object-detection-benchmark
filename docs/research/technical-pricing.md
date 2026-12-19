# Hosted API pricing

Checked on 18 December 2026. Marks are explained in [README.md](README.md). No prices are recorded here on purpose.

## How the pricing pages are structured

| Provider | Page | Structure | Mark |
|---|---|---|---|
| Google Gemini API | https://aistudio.google.com/docs/pricing (redirected from https://ai.google.dev/gemini-api/docs/pricing) | Per 1M tokens in USD, per model. Free tier and paid tier columns. Standard, Batch (described as 50% off), Flex and Priority rates. Some models charge more above 200k prompt tokens. Image input is billed as tokens. Several rates carry start or end dates around 1 January 2027. No "last updated" date. | `[V]` |
| OpenAI | https://developers.openai.com/api/docs/pricing | Per 1M tokens: input, cached input, output; short and long context rates. Standard, Fast, Ultrafast, Batch and Flex tiers. Images billed as tokens; image token counts depend on the model family (patch-based or tile-based). No "last updated" date. | `[V]` |
| OpenAI image tokens | https://developers.openai.com/api/docs/guides/images-vision | Patch-based models use 32 by 32 patches times a model-specific multiplier; tile-based models use a base count plus a count per 512 px tile. | `[V]` |
| Anthropic | https://platform.claude.com/docs/en/about-claude/pricing | Prices in USD per model; batch processing is described as cutting costs by 50%. | `[S]` |
| Anthropic image tokens | https://platform.claude.com/docs/en/build-with-claude/vision-coordinates | Visual tokens are `ceil(width / 28) * ceil(height / 28)` after resizing, within a per-tier budget. | `[V]` |
| OpenRouter | https://openrouter.ai/docs/api/reference/overview | The response `usage` object can carry `cost` in credits and a `cost_details` breakdown. | `[V]` |

## Consequences for the design

- Prices change by date, tier, batch mode and prompt length, and the pages show no revision date. A hardcoded price table would be wrong within weeks. `[I]`
- Cost is computed from the token counts the API returns, times a price the user supplies in a price file with the date they checked it ([METHODOLOGY.md](../METHODOLOGY.md)). The report prints that date next to every cost. `[I]`
- Where the API itself returns a cost (OpenRouter), it is recorded as reported, and the user's price file is not needed for that model. `[I]`
- The tool may ship an example price file with a dated source link per row, clearly marked as an example to be checked. `[I]`
- Image token counts depend on the size sent. Pre-resizing ([ADR 0009](../adr/0009-send-base64-and-pre-resize.md)) changes cost, so the sent size is recorded with each response. `[I]`
