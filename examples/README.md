# examples

Example input files for the command line in [cli.md](../docs/specs/cli.md), in the formats described in [data-formats.md](../docs/specs/data-formats.md). A test loads each file, so they stay valid.

| File | Content |
|---|---|
| [models.local.example.yaml](models.local.example.yaml) | One local model served by Ollama. No key and no data leaves the machine. |
| [models.mixed.example.yaml](models.mixed.example.yaml) | An Ollama model, a vLLM model on the local network, and Gemini and Anthropic models. Keys are read from the environment variables named in `api_key_env`. |
| [prices.example.yaml](prices.example.yaml) | A prices file. The numbers are placeholders, not real prices: read the pricing page named in `source`, then set the prices and `checked_on` yourself ([technical-pricing.md](../docs/research/technical-pricing.md)). |

Replace `your-gemini-model-id` and `your-claude-model-id` with the model IDs you use. Files ending in `.example.yaml` must never hold real keys.

A walk-through on a small public dataset whose licence allows redistribution is still to be written.
