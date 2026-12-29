# Controlled single-variable study, version 1

> Historical record from the superseded release. Use commit `0206211` for its code and evidence. See [current native comparisons](COMPARISON_RESULTS.md).

23 December 2026. This is a separate offline experiment. It uses no agent account,
cloud model, subscription, external editor or API. The hinge study has a different
task, player, action and decision rule. Keep the two samples separate.

## Questions fixed before sampling

Can a model make a playable scene with a shared construction kit? Does the choice
of model, decoding constraint, output allowance or coordinate guidance change
which requested interactions work? We expect differences in build completion
and coverage of interactions. These are exploratory pairs with no population ranking.

Use the current single-turn Lighthouse, Signal Rock and Fishing Village tasks at
version 1.2.0. Their prompts include the common mobile and construction paragraphs.
Keep all three consecutive seeds 231, 232 and 233 per task. The first is the
default view even when a build fails. The seeds index pairs. They do not guarantee
equivalent generations or independence across models or arms.

| Axis | Left | Right | Shared conditions |
| --- | --- | --- | --- |
| Model | Qwen2.5 Coder 1.5B Instruct | Qwen3 4B Instruct 2507 | Q4_K_M weights, assembly grammar, base guide, 1,400 output tokens |
| Harness | Plain JSON generation | JSON grammar enforced | Qwen3 4B Instruct 2507, full world schema, same prompt, 1,400 tokens |
| Effort | 256 output tokens | 1,400 output tokens | Same Qwen3 file, assembly grammar, base guide |
| Instructions | Base guide | Explicit height and depth | Same Qwen3 file, assembly grammar, 1,400 output tokens |

Effort means the allowed output length here. The runner has no reasoning dial.
The harness arms use the same scene format, one with grammar constraints while
sampling. The other three pairs share one Qwen3 assembly baseline for each
task and seed. This yields 6 distinct runs for each task and seed, 54 runs and
36 pairs overall. No model sees a previous response or grading information.
Use the registered CPU adapter, 4 threads, 16,384-token window, temperature
0.45, one request, no retries, 300 s per trial including evaluation.
Use the standard task routes and shuffling within each preallocated block.
Record failures, timeouts, missing observations and identical sources.

## Outcomes and scope

The primary count is the number of requested automated interactions confirmed
on the rendered world divided by the number due. Also record whether it rendered.
Show checks without observations separately and count them as unconfirmed.
Keep visual review items out of both counts. Show each seed, never a selected
best image. Use the same viewer for both sides. A render is insufficient to
demonstrate behavior. The kit supplies player code and predefined actions.
Phone checks and separate views are supplementary. They cannot change grades.

## Reproduction

From a clean checkout after the standard install, with llama-completion on PATH,
download the two public weight files using the pinned downloader. The short
budget alias reads the same verified file as Qwen3.

```sh
python -I scripts/fetch_model.py qwen-1.5b
python -I scripts/fetch_model.py qwen3-4b
python -I scripts/one_factor.py
python -I scripts/one_factor.py --run runs/comparison-01
```

The first invocation only inspects the design. The second requires a fresh local
directory. Its index records the allocation before any response. If interrupted,
resume the recorded experiment IDs using the standard MatterBench commands.
Retain first observations. Run the independent recheck before release.
