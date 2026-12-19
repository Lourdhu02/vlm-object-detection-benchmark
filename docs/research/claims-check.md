# Claims check

Every factual claim in the RESEARCH.md of 16 December 2026 and in PLAN.md, checked on 18 December 2026. Marks are explained in [README.md](README.md).

Result: **Confirmed**, **Corrected** (the claim was wrong or incomplete; the correction is given), or **Could not verify**.

## Box formats and demand

| Claim | Result | Evidence |
|---|---|---|
| Qwen3-VL issue #1616: the maintainer gives different rules for Qwen2.5-VL (pre-resized absolute) and Qwen3-VL (0 to 1000 relative); no tool recommended. | Confirmed. Reply dated 16 October 2025. | `[V]` https://github.com/QwenLM/Qwen3-VL/issues/1616 |
| Issue #1486: same confusion, 8 comments, 6 participants, reopened twice. | Corrected. 8 comments and 6 participants confirmed; the issue is open and the page read showed no reopening events. | `[V]` https://github.com/QwenLM/Qwen3-VL/issues/1486 |
| Qwen2.5-VL uses absolute pixels on the resized image; Qwen3-VL uses 0 to 1000 relative. | Confirmed from official sources as well as the issue. | `[V]` https://qwenlm.github.io/blog/qwen2.5-vl/ and https://github.com/QwenLM/Qwen3-VL/blob/main/cookbooks/2d_grounding.ipynb |
| Gemini is reported to use y-first 0 to 1000 boxes. | Confirmed: `[ymin, xmin, ymax, xmax]` normalised to 0 to 1000, key `box_2d`. Gemma 4 uses the same. | `[V]` https://aistudio.google.com/docs/image-understanding and https://gemma.ai/get-started/capabilities/image/ |
| FindIt (arXiv 2606.04282) reports detection scores depend as much on output format as on grounding. | Corrected in wording. The paper finds format strongly affects measured performance and that models fall back to their trained format; "as much as" is not its phrasing. | `[V]` https://arxiv.org/html/2606.04282 |
| Ultralytics advises testing on your own images. | Confirmed (post dated 4 December 2026). | `[V][W]` https://www.ultralytics.com/blog/vlm-vs-open-vocabulary-object-detection |
| Roboflow advises testing on your own images (yolo-vs-vlms post). | Corrected. That post (5 June 2026) does not say so; it ends with "try both approaches in Roboflow". A later Roboflow post (27 November 2026) does advise testing on your own images. | `[V][W]` https://roboflow.com/blog/yolo-vs-vlms-when-to-use-each and https://roboflow.com/blog/best-vlms-for-object-detection |
| A LearnOpenCV comparison reviewed boxes by hand: 21 "motorcycle rider" boxes, 13 real. | Confirmed with context: the article compares Ultralytics VLM1 4B with YOLOE on Indian road footage; 21 rider boxes were 13 riders, 6 pedestrians and 2 unclear. Seen in a search summary only. | `[S]` https://learnopencv.com/ultralytics-vlm-vs-yoloe-indian-roads/ |
| Tutorials hand-write converters (PyImageSearch PaliGemma, a Gemma 3 detection repo, Hugging Face cookbook). | Partly confirmed. The Hugging Face cookbook fine-tunes PaliGemma 2 on RefCOCO; the conversion code was past the part read. PyImageSearch PaliGemma 2 detection tutorial exists. The Gemma 3 repo was not identified. | `[V]` https://huggingface.co/learn/cookbook/en/fine_tuning_vlm_object_detection_grounding; `[S]` https://pyimagesearch.com/2025/04/14/object-detection-with-the-paligemma-2-model/ |
| Roboflow keeps hosted "COCO to PaliGemma JSONL / Florence-2" converter pages. | Could not verify. Not rechecked. | |

## Existing tools

| Claim | Result | Evidence |
|---|---|---|
| supervision: 52.1k stars, MIT, VLM parsers and mAP, no comparison command. | Confirmed: 52,095 stars. Parsers cover 12 `VLM` enum values including Qwen3-VL and Gemini 3.5 to 3.7. No command found in release notes. | `[V]` https://github.com/roboflow/supervision and https://supervision.roboflow.com/latest/detection/utils/vlms/ |
| lmms-eval: 4.5k stars, licence n/a, own data needs a task YAML, no detection mAP mentioned. | Corrected. 4,533 stars. Licence: MIT for pipeline code with other notes. **Detection mAP now exists** in the `odinw13` task, added July 2026. | `[V]` https://github.com/EvolvingLMMs-Lab/lmms-eval/tree/main/lmms_eval/tasks/odinw13 |
| VLMEvalKit: 4.5k stars, Apache-2.0, no detection metrics. | Confirmed: 4,521 stars; RefCOCO grounding only. | `[V]` https://github.com/open-compass/VLMEvalKit |
| vlmbench: speed and throughput only, Apache-2.0. | Confirmed. 6 stars, PyPI 0.5.5. | `[V]` https://github.com/vlm-run/vlmbench |
| maestro: 2.7k stars, Apache-2.0, last stable release 5 February 2025. | Confirmed: 2,697 stars, release 1.0.0 on 5 February 2025. | `[V]` https://github.com/roboflow/maestro |
| Whether maestro has had commits since February 2025 (open question). | Answered: yes, over 100, the latest mostly dependency updates (July 2026). | `[V]` same |
| panlabel: 17 stars, MIT, 39 formats, none a VLM format. | Stars and licence confirmed (17, MIT). Format count not rechecked. | `[V]` https://github.com/strickvl/panlabel |
| A GitHub search for "vlm object detection eval" returned one 0-star repo. | Confirmed: one 0-star repository. | `[V]` |
| Two searches for a detection-to-VLM converter returned 0 repos. | Could not verify. The exact queries were not recorded. | |
| Hosted alternatives: Roboflow Playground, Ultralytics VLM leaderboard. | Confirmed and updated: Roboflow Vision Evals, 53 models, 14 December 2026; Ultralytics VLM Leaderboard, 58 models, 15 December 2026. | `[V][W]` see [competitors.md](competitors.md) |

## Label audit evidence (version 0.3)

| Claim | Result | Evidence |
|---|---|---|
| AutoVDC (arXiv 2507.12414) found 39 unknown errors in KITTI with a VLM reviewer; semantic errors handled well, localisation poorly. | Could not verify. The abstract reports validation on KITTI and nuImages with injected errors and gives no count. | `[V]` https://arxiv.org/abs/2507.12414 |
| ClipGrader reports 91% on perturbed COCO boxes but was trained for the task. | Confirmed: 91% accuracy, 1.8% false positive rate, adapted CLIP. | `[V]` https://arxiv.org/abs/2503.02897 |
| FiftyOne Verified Auto Labeling is Enterprise-only. | Confirmed from search summaries of FiftyOne's docs. | `[S]` https://docs.voxel51.com/enterprise/verified_auto_labeling.html |
| CVAT's README puts quality-control UI and SAM auto-labelling in paid tiers. | Confirmed, with a nuance: Community users can still run Ground Truth and Honeypot checks through the API. | `[V]` https://github.com/cvat-ai/cvat |
| cleanlab ObjectLab needs a trained detector's predictions. | Could not verify. Not rechecked. | |
| X-AnyLabeling: about 10 to 11k stars, GPL-3.0. | Corrected: 11,178 stars, GPL-3.0. Headless mode not checked. | `[V]` https://github.com/CVHub520/X-AnyLabeling |
| autodistill: 2.8k stars, Apache-2.0, near-dormant. | Confirmed: 2,816 stars; last release v0.1.25 on 13 February 2024; last push 29 September 2026. | `[V]` https://github.com/autodistill/autodistill |

## Money and base rate

| Claim | Result | Evidence |
|---|---|---|
| A firm lists a $178,500 minimum for an 8-week evaluation sprint. | Could not verify. Still a search summary only. | |
| Small dataset CLIs get few stars: cvflow 5, panlabel 17, hotcoco 18, labelformat 92. | Confirmed: RizwanMunawar/cvflow 5, strickvl/panlabel 17, derekallman/hotcoco 18, lightly-ai/labelformat 92. | `[V]` |

## PLAN.md

| Claim | Result | Evidence |
|---|---|---|
| "The tools for that are hosted, so the images must be uploaded." | Corrected. Roboflow Inference can run Workflows with VLM blocks locally, and FiftyOne plugins run VLMs locally; neither scores against labels in one step. | `[V]` see [competitors.md](competitors.md) |
| "The existing open tools are a library, academic benchmarks or speed-only." | Corrected. lmms-eval now includes a detection mAP task. | `[V]` |
| "An adapter for any OpenAI-compatible endpoint covers Ollama, vLLM, OpenRouter." | Confirmed with a condition: Ollama's compatible endpoint accepts only base64 data URLs, so the adapter must send those. | `[V]` https://docs.ollama.com/api/openai-compatibility |
| "Adapter for Anthropic." | Confirmed as feasible: Anthropic documents pixel boxes on the resized image. | `[V]` https://platform.claude.com/docs/en/build-with-claude/vision-coordinates |
| "Precision, recall and mAP." | Corrected in emphasis. mAP without confidence scores depends on image order in pycocotools; F1 is now the headline. | `[V]` see [technical-scoring.md](technical-scoring.md) |
| Version 0.2 targets PaliGemma and Florence-2 formats. | Partly confirmed: PaliGemma prompt syntax and Florence-2 `<OD>` output verified; PaliGemma's training target format still `[S]`. | see [technical-box-formats.md](technical-box-formats.md) |
| "About 70% of the code is shared across the three versions." | Inference, unchanged `[I]`. | |
| "Hundreds to a few thousand stars is the realistic range." | Inference, unchanged `[I]`. | |
