# Launch and community

Checked on 18 December 2026. Marks are explained in [README.md](README.md). Reddit pages could not be fetched by the tools used, so every Reddit rule below is `[S]`. **Read each community's live rules page by hand before posting.**

## Where likely users gather

| Place | Who is there | Self-promotion rule found | Mark |
|---|---|---|---|
| Hacker News, Show HN | General developers | Show HN is for things people can run or try; not blog posts or sign-up pages; asking friends to upvote or comment is not allowed. | `[V]` https://news.ycombinator.com/showhn.html |
| r/LocalLLaMA | People running local models, including VLMs | A mirror of the wiki gives a minimum of 10 karma to comment and 5 subreddit karma to post; a "Rule 4" on self-promotion exists; exact limit not seen. | `[S][W]` https://r.datuan.dev/r/LocalLLaMA/wiki/index |
| r/computervision | Computer vision practitioners | Mirrors show "Showcase" and "Commercial" post flairs; no rules text seen. | `[S][W]` https://reddit.sudovanilla.org/r/computervision |
| r/MachineLearning | Researchers and engineers | Aggregators say projects use the `[P]` tag and that self-promotion goes in a recurring self-promotion thread. | `[S][W]` https://aiexpert.network/r-machinelearning/ |
| Roboflow forum | Roboflow and supervision users | Guidelines ban spam and posting in the wrong category; nothing specific on sharing your own projects. | `[V]` https://discuss.roboflow.com/faq |
| Hugging Face forum | Model users and fine-tuners | Same Discourse guidelines: no spam, right category, only content you have rights to. | `[V]` https://discuss.huggingface.co/faq |
| Qwen3-VL GitHub issues | People confused by Qwen box formats | Not a promotion channel. A helpful answer that links the box-format notes is the right use. | `[I]` |
| supervision GitHub discussions and issues | The closest library's users | Not a promotion channel; contributions upstream are welcome there. | `[I]` |

Discords and newsletters were not checked. Their rules are usually inside the server or the submission form and need a manual visit. `[I]`

## How comparable tools launched

| Launch | Result | Mark |
|---|---|---|
| supervision on Show HN, 6 October 2023 | 5 points, 0 comments. It grew through Roboflow's own audience instead. | `[V]` https://news.ycombinator.com/item?id=37789023 |
| "Satellite imagery object detection using text prompts", Show HN, 9 March 2026 | 53 points, 23 comments. A visual result people could try. | `[V]` https://news.ycombinator.com/item?id=47305979 |
| "2500 vision benchmarks / evals for Vision Language Models", Show HN, 9 April 2026 | 1 point. A benchmark list with nothing to run. | `[V]` https://news.ycombinator.com/item?id=47698502 |
| Small dataset CLIs (cvflow, panlabel, hotcoco, labelformat) | 5 to 92 stars. See [claims-check.md](claims-check.md). | `[V]` |

HN numbers come from the HN Algolia search API on 18 December 2026.

**Pattern.** Launches that showed a visible result someone could try did better than libraries and lists. Tools tied to a company audience grew there, not on HN. `[I]` from the small sample above; not a statistically sound conclusion.

## Launch plan implied by the research

1. Step 0 write-up first, with overlays and a table comparing the three models on one labelled set, and one plain sentence on where each box format went wrong. Post it where the Qwen format confusion lives: answer open issues with a link, not an advert. `[I]`
2. Show the ranking on the user's data next to the public leaderboard ranking for the same models. A difference between them is the reason to run the tool. `[I]`
3. Show HN only when `pip install` (or `uv tool install`) and one command work on a public sample dataset without a sign-up. `[V]` rules above; `[I]` timing
4. One post each in r/computervision and r/LocalLLaMA, after reading their live rules, with the local-model results leading for r/LocalLLaMA. `[I]`
5. Offer the parsers' findings upstream to supervision where they fill gaps. `[I]`

## Package and command name

| Candidate | PyPI | GitHub | Notes |
|---|---|---|---|
| `boxbench` | not found (JSON API 404) | two 0-star repositories with the word in the name, both unrelated | Short, says "boxes" and "benchmark". **Proposed.** |
| `vlm-detbench` | not found (JSON API 404) | no repositories | Clear but long; fallback. |
| `detbench` | not found (JSON API 404) | three 0-star detector benchmark repositories | Too close to existing detector projects. |
| `groundbench` | not found (JSON API 404) | a 37-star RGBT grounding benchmark | Clashes with an academic benchmark. |
| `vlmbox` | taken | | |
| `boxdiff` | taken | | |

All checks `[V]` on 18 December 2026. The page https://pypi.org/project/boxbench/ returned a browser challenge to automated fetching, so the JSON endpoint https://pypi.org/pypi/boxbench/json was used; it returned 404. A web search for "boxbench" found no software product of that name `[S]`. No trademark search was done.

Decision proposed in [ADR 0007](../adr/0007-package-name-boxbench.md). The repository name does not need to change.
