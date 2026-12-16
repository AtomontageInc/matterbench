# Follow-up on the two practical guides

This exploratory plan follows the [paired source pilot](SOURCE_PILOT.md), experiment `exp-6fe88aefa036-001`. In the first six files the model repeatedly expected unavailable browser controls and confused engine callbacks with code the author has to call. The variants target these observed failure modes. The plan was written before generating the following twelve outputs. No external registration or paid inference.

## Design

Run two separate comparisons. Use the same [Signal Rock](../tasks/signal.json) brief, pinned 1.5B model, direct generation, practical track, CPU settings, 1,400 output-token limit and 180-second ceiling as the first pilot. Reuse its isolated worker image. Use fresh seeds 411, 412 and 413. For each target allocate both documentation versions per seed and shuffle the six jobs. Run the Lua group first and then JavaScript. No replacements, repairs, agent feedback, automatic publication, model API calls or runtime access to Virtual Matter.

The [exact replacements](../matterbench/guides/variants.json) change one passage each. The `lifecycle` guide shows the declaration syntax, flags and callback order and discourages empty stubs and manual loops. The `core` guide names missing add-ons and identifies built-in browser facilities. Neither includes a complete scene or a worked solution. Longer instructions change token count. The test measures the whole wording change and cannot identify the effect of one sentence.

```sh
matterbench compare --task signal --environment virtualmatter --model qwen-1.5b --track practical --workflow direct --vm-source-only --documentation base,lifecycle --trials 3 --seed 411 --max-time 180
matterbench compare --task signal --environment threejs --model qwen-1.5b --track practical --workflow direct --documentation base,core --trials 3 --seed 411 --max-time 180
```

## Observations

In both comparisons report accepted syntax out of all allocations, any missing data, timed-out attempts, token usage, median generation time and all paired outcomes. These samples are too small for a general ranking.

- **Lua.** Inspect the source without executing it. Record whether each file returns a behavior table with declared Start and Update methods, attempts any voxel operation, redefines either flag as a function or introduces an explicit unconditional main loop. Note stubs, self-calls and invalid syntax. These are descriptive code observations. No estimate of engine behavior, safety or completeness.
- **JavaScript.** Count initialization without browser errors, detected renders, failures involving controls or other unavailable imports, and missing observations. If a render exists, inspect both captures. A changed image could be animation. No gameplay passes are awarded. No comparison of these runtime measures with the Lua arm.
- Preserve the source and outputs even when unsuccessful. The interpreter, model training and unrepresentative task can dominate outcomes. Use the results to prioritize controlled guide tests with a trusted editor and independent player input.

