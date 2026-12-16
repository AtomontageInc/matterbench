# Does clearer coordinate guidance help?

## Timing and rationale

This follow-up was designed on 16 December 2026 after we inspected the village and an early beacon block in the [field study](FIELD_PROTOCOL.md). In the village, ten of fourteen rendered worlds did not move on any of four initial walking keys. We saw model commands placing supporting surfaces several metres from the intended height. The coordinates suggest a possible mix-up between height and depth. The outputs alone cannot establish what the model inferred.

We fixed this [allocation](axes-plan.json), guide change and analysis in the project history before drawing the fresh samples. This is a sponsor-run exploratory replication. The same team selected the two tasks and model after seeing earlier failures. There is no independent registration or hidden task set. This experiment stays separate from the field estimates.

## What changes

Use the original Signal Rock and Fishing Village requests, the original task-specific routes and the same controlled Three.js player. Each attempt starts with a new project and the standard assembly grammar. The base guide already states that Y points up. The revised guide inserts one explanation into the general position instructions.

> In a position (x, y, z), the second number y is vertical height. The third number z is horizontal depth. For level walking, the player’s feet and the tops of supporting surfaces share the same y.

No coordinate values, example building commands, grading outcomes or model attempts appear in the added text. This intervention also changes prompt length, emphasis and token positions. Those effects cannot be separated from its wording. The [registered variants](../matterbench/guides/variants.json) define the exact replacement.

Use the same pinned local Qwen3 4B Instruct 2507 Q4_K_M release in every condition. One call per trial, 1,400 output tokens at most, temperature 0.45, context 16,384, four CPU threads, 600 seconds per slot. No repairs, other models, prebuilt projects or selection among completions.

## Allocation

| Task | Fresh seeds | Guide versions | Allocations |
|---|---|---|---:|
| Signal Rock | 831–840 | Base, clarified coordinates | 20 |
| Fishing Village | 851–860 | Base, clarified coordinates | 20 |

The [driver](../scripts/axes_pilot.py) schedules two blocks per task, five seeds per block, two versions per seed. The block order is beacon, village, village, beacon. Each block shuffles allocations using its starting seed. Preserve every completion, error, timeout, interruption or missing observation. No early stopping for results. If an infrastructure interruption requires a resume, keep the same allocations. Any fresh replication should use a separate empty checkout. The seed pairs related runs without guaranteeing independent draws, equivalent token sampling or distinct outputs.

## Planned analysis

**Primary measure.** Within each task and guide, count sessions where a floor covers the player’s starting X and Z and the top of that floor is less than 0.05 metres vertically from the player’s feet. Use the same axis-aligned footprint and tolerance as the existing walk check. Require an evaluated, built, running, connected, rendered project. Count missing measurements as unobserved, retaining all ten allocations in the denominator of verified support. A floor at the start by itself proves no route is usable.

Show both verified, only base verified, only revised verified and neither verified for each matched seed set. Report revised minus base in percentage points, alongside the unobserved counts, distinct source hashes and input token totals. Identical replies stay in the results. Display descriptive 95% Wilson intervals per condition. They do not model correlations from repeated tasks and deterministic replies. No significance tests, combined platform score or universal claims.

**Secondary measures.** Report all original automated check counts, including failed and unobserved outcomes. For Signal Rock require three verified actions in the same trial for complete success. For Fishing Village, report the fixed two-interior test separately. Seven criteria still require human review. Keep an audit of exact task, prompt, command batches and world bytes. Show every seed pair, including any rejected batches. Any additional analysis must be labeled as a follow-up.

## How to run

Use the [setup instructions](../README.md) with the pinned local model and llama.cpp installed. No hosted account, paid API, Docker worker or platform editor is required. The first two commands only display the design.

```sh
uv run python scripts/axes_pilot.py
uv run python scripts/axes_pilot.py --json
uv run python scripts/fetch_model.py qwen3-4b
uv run python scripts/axes_pilot.py --execute
```

The exact study runner and the current reporting code are separate downloads. Sampling can take hours. Host performance, the llama.cpp build and platform versions can affect timing and output. Use the released archive checksums to reproduce measurements from the recorded outputs.
