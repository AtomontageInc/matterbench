# Task 006 · Litterbox Two

**Version 1.0.0 · practical creation from scratch · separate pilot.** The [task JSON](../tasks/farm.json) is authoritative. Both development environments receive the same creative request.

> Build Litterbox Two, a cheerful 3D farm I can walk around. Put a farmhouse, a furnished barn I can enter, a chicken coop, a vegetable patch and an apple tree among rolling hills. Give a toy-like cow, pig and hen distinct sounds and ways of wandering, pausing and foraging. Let me refill an empty trough. A visibly hungry cow should walk over, lower its head to eat, use up the feed and wander away. Let me feed it again without restarting. Show the controls and use bright colors, rounded shapes and weathered details.

## Design choices

The challenge is to connect a player's action to an animal's behavior and a changing resource. A picture of a farm, a creature walking in circles and a timed eating animation each supply different evidence. Repetition and an empty-trough observation help distinguish them.

The brief preserves the farm, expressive animals, food, sound, interior and surface detail. Three species give distinct movement and audio targets while keeping the inspection manageable. The judge accepts any engine, shape representation, animation technique, camera and documented input. There is no mandatory path, world coordinate, asset format, release branch, account operation or named authoring tool. All visual and sound assets are created in the submission. Engine libraries are documented separately. The starter construction kit lacks arbitrary animal behavior and audio, so the primary task uses the practical track.

Predation, injury, internal material layers, terrain stamping, crop growth, manure accumulation and the larger herd would each add a second objective. They are outside this version. A separate materials study could test whether a deformable object retains internal layers after a cut and whether a deposited object persists across reloads. That would be a different task and cohort.

## Player inspection procedure

Use a fresh world and the same public grading window on each target. Keep the task version, platform build, controls, hardware, recording rate and audio-permission state with the results. The intended full evaluation uses two independent reviewers blinded to model identity. Reset to a fresh copy between reviewers. If a browser or host blocks evidence, mark the affected item unobserved. Record dissent and a timestamp per requirement. Do not infer completion from source, scene labels or self-reported state.

1. Start a continuous video with audio. Grant sound with a user gesture. Allow up to 60 seconds to read the controls, identify the buildings and crops, enter the barn, name two different furnishings and leave through an opening.
2. With the trough empty, observe for 30 seconds. Identify the three species without relying on labels. Look for periods of travel, rest and food-seeking, different movement signatures and a clear hunger cue. Identify each species by its sound with a matching visual or spatial cue. Record what happens without a refill.
3. Refill the empty trough once. Record the input, visible change in food, cow position before and after, lowered head during consumption, depletion and departure. Allow 30 seconds for the sequence. A stationary cow with a changing counter fails the approach check. A loop that eats from an empty trough cannot demonstrate the food interaction.
4. Wait up to 30 seconds for the cow to be away and hungry. Refill at a different time from the first interaction and observe for another 30 seconds. A reload, teleport to a fresh world or manual developer intervention disqualifies the repeat.
5. Score the eleven requirements as observed, missed or unobserved with supporting evidence. Record any time limit. Separately rate visual and player preference with the [standard review procedure](../METHODOLOGY.md). Never substitute preference or visual polish for a behavior check.

These are reviewer instructions. The creative prompt contains no privileged technical hints. An example implementation may illustrate the procedure. It is withheld from the model and receives no model credit.

## Source feasibility pilot

The [allocation](farm-plan.json) was fixed before this pilot. It is outside [field study 01](FIELD_PROTOCOL.md). Five paired seeds, 811 through 815, use the same local Qwen3 4B Instruct 2507 Q4_K_M weights, temperature 0.45, four CPU threads, 8,192 context tokens, 4,096 generated tokens at most and 2,100 seconds per allocation. The longer output allowance is specific to this source-writing task. The [weights manifest](../matterbench/guides/weights.json) maps both 4B configurations to the same file. Each allocation receives one response with no repair, external assets, examples or later tasks. The model sees the [shared constraints](../matterbench/guides/practical.md) plus a [JavaScript guide](../matterbench/guides/raw.md) or [Lua guide](../matterbench/guides/virtualmatter.md). Their length and platform assumptions differ.

The source pilot measures fewer things than the full task. Publish all ten allocations, syntax outcomes, missing outputs, runtime diagnostics and available captures. Recheck parsing from the exported source. Lua runs through a stock parser only. JavaScript is evaluated in a restricted browser worker with a blank page and pinned Three.js core. The first frame check measures pixel variation and canvas presence. No submitted code runs on the public site. Both targets lack validated cross-platform behavior probes. No human scores, platform ranking or hosted results are inferred. Sample size is five attempts per target with the same prompt and model. The raw counts describe only these conditions.

## Reproduction

Follow [setup and worker instructions](../REPRODUCIBILITY.md) in a fresh source directory. Use [the worker isolation guidance](../SECURITY.md). The first two commands below print the allocation without generating code. The last two fetch the public model if needed and run the ten attempts. No editor or paid model API is used.

```sh
uv run matterbench compare --task farm --environments virtualmatter,threejs --model qwen3-4b-long --workflow direct --track practical --variant farm-source-v1 --vm-source-only --trials 5 --seed 811 --max-time 2100 --dry-run
uv run python scripts/farm_pilot.py
uv run python scripts/fetch_model.py qwen3-4b-long
uv run python scripts/farm_pilot.py --execute
```

Installed SDK and CLI versions can change the plan identifier. Keep every failure and incomplete observation. A genuine platform comparison still needs matched playable builds and the player inspection above.
