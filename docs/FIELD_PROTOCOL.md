# MatterBench field study 1

**Design fixed before sampling · 16 December 2026.** This is a local, sponsor-run study. The Git record fixes the order, task versions, public prompts, decoding rules and planned analysis. It is not an independent trial registration. The [machine-readable plan](field-plan.json) lists the allocation IDs from the study host. The last digits added on execution identify each local allocation.

## Questions

1. Given the same Three.js assembly tools, which user-requested behaviors do three locally runnable models reproduce? Where does each fail?
2. On Signal Rock, does replacing a small edit interface with a larger kit and a revised guide change the frequency of achieving all three behavioral checks?
3. For the ten-turn town, which new behaviors first work when requested? How often do they survive the next change?
4. In a separate diagnostic, does the larger model submit parseable source on both targets and does its Three.js module initialize? There is no hosted Lua player in this design.

## Planned allocation

| Task | Conditions | Seeds per condition | Sessions |
|---|---|---|---:|
| Signal Rock | Three models × two edit interfaces | 711–720 | 60 |
| Lighthouse, Fishing Village, Underground Railway, Cooperative Treasure Island | Three models × four tasks, assembly | 731–735 | 60 |
| Evolving World | Three models, assembly, ten prompts each | 751–755 | 15 |
| Signal Rock, separate practical source check | 4B model, Lua and JavaScript | 771–775 | 10 |

These 145 allocations are additional to the 65 earlier trials. Earlier observations informed the design, particularly the add-on error, example copying and beam threshold. They are excluded from estimates for this study. No authored fixture appears in the new allocations. The same seed is a pairing key. Different tokenizers, model distributions and constrained grammars need not produce comparable random choices. Identical replies count as repeated outcomes, not unique creations.

## Inputs and boundaries

- [Qwen2.5-Coder 0.5B](https://huggingface.co/Qwen/Qwen2.5-Coder-0.5B-Instruct-GGUF), [Qwen2.5-Coder 1.5B](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF) and [Qwen3 4B Instruct 2507](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507) with [Unsloth's 4B conversion](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF). See the [immutable file list](../matterbench/guides/weights.json). All are Q4_K_M. This compares specific configurations within one family. Training, instruction tuning, generation, parameter count and quantization all matter. These are small local models, not representative of the best available agents.
- One cold process per request. Four CPU threads, no GPU inference, temperature 0.45, up to 1,400 generated tokens, one response per turn. Later turns add 1,009 to the previous seed. No manual repair or hidden future requests. Time caps are 600 seconds for a single task and 5,400 seconds per ten-turn session. Elapsed time includes opening and verifying weights, browser launch and assessment. Filesystem caches, background activity and external model storage can affect timing. No API billing. The compute price is unknown.
- The [smaller kit](../matterbench/guides/edits.md) uses the [no-example variant](../matterbench/guides/variants.json), an 8,192-token context and up to 12 primitive commands. The [assembly kit](../matterbench/guides/assembly.md) uses up to 40 commands, a 16,384-token capacity, a compact command history, optional interior camera, larger vocabulary and explicitly disclosed thresholds. Both use a renderer, camera, fixed player controller and built-in interactions enabled by model-authored commands. Neither starts with a walking surface, light or goal. The larger kit can instantiate a cabin, bank, stair run, pine or skiff. See [the complete implementation](../matterbench/assembly.py). A working cabin can reflect a library choice. This comparison varies a **bundle of changes**. It cannot identify the effect of any single change.
- The [fixed route instructions](../matterbench/guides/routes.json) constrain placement, enabling repeatable keyboard inputs. A valid alternate layout can fail the test. For a beacon, the grader checks height above 2 m, length above 0.8 m, amber color, motion and pixel contribution. A switch must hide and restore the light. The shared starting point, supplied functionality and all success conditions limit the interpretation of a pass. The Signal Rock smoke test does not score coastal beauty or realism.
- The practical diagnostic provides technical guides and a blank project, with no assembly kit. Only the JavaScript runs in the restricted worker. The stock Lua parser cannot verify platform API calls, publication or gameplay. A syntax pass remains blocked for hosted execution. This arm cannot rank development platforms.

## Analysis and decision rules

The unit of replication is one model session. Five repeated measurements of the same brief share that brief. Ten turns of one project share its history. Do not treat checks or turns as independent trials. Show every allocation, including malformed output, timeouts, missing executions, unobserved checks and unscored human criteria. Keep infrastructure failures separate. No silent retries or replacements. Resume retains interrupted allocations. Stop on storage problems or missing dependencies. Investigate independently of results. Describe any protocol departure alongside the data.

**Primary endpoint for Signal Rock.** All three checks verified in one session, divided by all scheduled sessions in the condition. Report counts and descriptive 95% Wilson intervals. On matched seeds show joint outcomes and the difference in proportions. These intervals describe variation under a simple binomial approximation and do not account for shared prompts or other dependencies. No significance claim or pooled winner.

**Starter tasks.** For each model and task show the count verified for each automated criterion at the final requested turn. Include all planned opportunities in denominator counts and separately identify explicit failures and missing observations. Report coverage of rendered worlds separately. Full task completion requires all criteria including human review. Human ratings are unavailable in this study. An automatic check is never evidence of human preference.

**Longitudinal.** Report previous passes reverified, lost or unobserved, and compare the incoming criteria on both the previous and current snapshots. A gain requires a previously failing check that passes after the edit. Already working, unresolved, manual and still failing cases remain distinct. A rejected edit leaves the previous committed project available for the next turn. It contributes no newly verified behavior.

**Practical source.** Show the paired parse outcomes and observed JavaScript runtime and rendering separately. Missing Lua runtime observations never count as a behavioral failure or success. No dollar comparison, hosted service comparison, independent human quality rating or Internet multiplayer result is planned.

## Reproduction

Use the [setup instructions](../README.md), install llama.cpp with `llama-completion`, and build the worker following [the security notes](../SECURITY.md) on an isolated host. Use a fresh checkout. Optionally point `MB_WEIGHTS_DIR` at a dedicated local directory with at least 8 GiB free. Only public model files go there.

```sh
python scripts/public_matrix.py
python scripts/public_matrix.py --json
python scripts/fetch_model.py qwen-local
python scripts/fetch_model.py qwen-1.5b
python scripts/fetch_model.py qwen3-4b
python scripts/public_matrix.py --execute
```

The first command prints all 14 commands. You can run any one in isolation. Blocks use a fixed shuffle seeded with 112358 and jobs within each block use the first sample seed. The two five-seed Signal Rock blocks per interface and five separate Evolving World blocks keep downloads manageable. The final command runs the full matrix serially and can take hours. The published worker and local SDK versions affect the plan IDs. Compare pinned source outputs and regrades separately from fresh model sampling.
