# Data policy

**Status: Proposed** for the tool; in force now for issues, discussions and pull requests.

## Where your images go

- The tool reads images and labels from your disk. It has no server of its own and never uploads anything to this project.
- With local models (for example through Ollama or vLLM on your own machine), images do not leave your network.
- With a hosted model, every sampled image is sent to that provider, under that provider's terms. The tool will name each provider that will receive images before a run starts. Check your dataset's licence and your organisation's rules before choosing a hosted model.
- The SQLite cache and the reports stay in local folders you choose. Reports contain your images with boxes drawn on them; treat them like the dataset.

## Dataset licences

You are responsible for having the right to use your images with the models you choose. Before you publish a report, a write-up or an overlay, check that the dataset's licence allows redistribution.

## What you may share in issues and discussions

Allowed:

- synthetic images;
- images from public datasets whose licence allows redistribution, with the dataset name, licence and a link;
- raw model responses for such images, trimmed to what shows the problem.

Not allowed:

- private, client or employer images or labels;
- images of identifiable people unless the dataset's licence covers it;
- API keys, tokens, or endpoint URLs that contain credentials;
- whole cache files. Copy only the rows needed, after checking them.

If you post something you should not have, tell the maintainer and it will be hidden or removed.

## Fixtures in this repository

- Prefer synthetic images where the true box is known exactly.
- A real image is added only with a licence that allows redistribution, recorded next to the fixture with its source.
- Recorded model responses are kept short and note the model, version, server and date.
- No model weights, and no files over a few hundred kilobytes without a reason given in the pull request.
