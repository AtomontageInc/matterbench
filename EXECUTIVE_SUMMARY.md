# MatterBench · first observations

**The relative performance of Virtual Matter and Three.js remains unknown.** Three.js ran locally. No authorized, disposable Virtual Matter service was available. We generated and parsed Lua offline. The adapters also differ in how much player logic they supply and how much behavior they can verify. Atomontage Inc. sponsors the work and develops Virtual Matter.

The [15 experiments](examples/README.md) contain 19 authored controls and 46 model sessions. Two sizes of Qwen2.5-Coder made 76 local calls. No model session had a fully verified brief. Nine sessions were limited to Lua source preparation. The studies reuse some seeds and differ in task, toolkit, workflow and execution coverage. A pooled success rate would be misleading. There was no paid inference. Local compute remains unpriced.

## What we learned

1. **A valid Lua file can do nothing useful.** [Five of nine scripts parsed](docs/SOURCE_RESULTS.md). One printed messages and another immediately called an endless loop. No Lua was executed. More explicit lifecycle instructions yielded two parseable files on three fresh seeds, versus one for the original guide. Neither accepted revision attempted a voxel edit.
2. **The starter changed which programs would run.** All nine generated JavaScript modules parsed and failed on unavailable controls. Mapping the official add-on kept all nine failing. A [custom export](docs/CONTROLS_REPLAY.md) let eight start cleanly. Only one showed a nonuniform image, a gray box and a cropped red cylinder. No original score changed.
3. **Preserving geometry overstated progress.** [Three ten-turn model sessions](docs/PILOT_RESULTS.md#evolving-world) retained all 1,079 prior part instances across 25 comparable edits. Of 21 incoming automated checks, four already passed, 15 failed both before and after the edit, and two were inconclusive. No check went from failure to success on the requested turn. Two lighting requests were fulfilled two turns late.
4. **Workflow, documentation and grading mattered.** Constrained generation rendered three scenes that failed every interaction. Removing a guide example stopped copying at three matched seeds. Relaxing an undisclosed beam-length cutoff in a separate replay erased a partial difference between model sizes. Neither model completed Signal Rock at those three seeds. A descriptive 95% Wilson interval for 0/3 spans 0% to 56.15%. See the [small-sample results](docs/PILOT_RESULTS.md).

## Decision

The [authored starter](examples/exp-680a295754e2-001.zip) verified 23 of 45 final criteria, with 22 pending review. Two separate browser processes completed the treasure hunt, including a rejoin, victory and reset. The [local rechecks](docs/VERIFICATION.md) matched 86 eligible snapshots and 18 source preparations. These are engineering checks. Human preference, guest distribution and Internet multiplayer remain unmeasured.

**Fund comparable observation first.** Provide a scoped test tenant, verified teardown and trusted player input and observation. Match starter resources, validate both adapters against known failures, freeze public tolerances and then run paired trials and blind playtests. See [onboarding](docs/ONBOARDING.md) and [priorities](docs/BACKLOG.md).
