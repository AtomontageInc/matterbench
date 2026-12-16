# Local model experiments · 16 December 2026

**No model-built trial had a fully verified brief.** Failure modes differed substantially. A structured decoder produced renderable but inert worlds. An editing kit made it possible to accumulate parts for ten turns. Some behaviors worked before the matching request. A single technical example dominated the output at three seeds. Even one of the grader's cutoffs affected the partial results.

[65 recorded trials](../examples/trials.csv) include 19 authored controls and 46 local model sessions with 76 model calls. The 28 controlled model sessions made 58 calls and ended with 20 functional failures, six build errors and two timeouts. The 18 practical model sessions each made one call. The nine JavaScript files had runtime errors. Four Lua files had build errors and five parsed but remained blocked for execution. There is no hosted Virtual Matter measurement. Read [the source study](SOURCE_RESULTS.md) and [the add-on diagnostic](CONTROLS_REPLAY.md) separately. This is an inventory of different studies, including exact repeats. Do not treat it as one sample or estimate a population success rate from it.

## Controlled conditions and records

Controlled Three.js 0.187.0, Playwright 1.59.0, Chromium 147.0.7727.15 with software WebGL. Apple M1 with eight logical CPUs. Qwen2.5-Coder Instruct in Q4_K_M format, llama.cpp 1.1.0 build 12774 at `171527522`, four CPU threads, 8,192 context, temperature 0.45, up to 1,400 output tokens per call. Each call started a new process. The host was shared with other work. Durations include generation, model-file verification, browser startup and grading. They are unsuitable for comparing hardware or assigning a price. No paid inference or hosted execution. Local compute, human preference and public access were unmeasured.

- [Workflow comparison](../examples/exp-9e403da8046d-001.zip) used `db4f97e8edf0df5ac6eea453d2fa514b7920e66d`. The earlier [one-trial setup check](../examples/exp-bbb8c6cda474-001.zip) used seed 41 on an uncommitted revision and failed all three checks after rendering.
- [Editing protocol](EDIT_PILOT.md) and both original edit studies used `c2f8fecb53f50437d60bd3f7404839853d8987df`. The [documentation](GUIDE_PILOT.md) and [model](MODEL_PILOT.md) protocols were committed at `15112ee` before either follow-up. Both follow-ups used `f770bb9b74857f8c432ad5ba939a4ce3c28d1189`.
- [Trial summaries](../examples/summary.json), [reconstructed commands](../examples/edits.csv), [incoming tests](history/pilot-transitions.json) and [independent regrades](history/pilot-independent-audits.json) are separate. The [reproduction guide](../REPRODUCIBILITY.md) gives the commands. No study was externally registered. The transition and sensitivity analyses are exploratory.

## Workflow comparison

Signal Rock asks for a coastal light, forward movement and control of the rotating beacon. Each workflow received seeds 91–93, 120 seconds per trial and the same user brief.

| Workflow | Build and runtime | Final outcomes | Median seconds, all three |
|---|---|---|---:|
| Direct | 0/3 completed | One invalid object structure and two malformed JSON documents | 42.45 |
| One diagnostic revision | 0/3 completed | One build failure and two timeouts | 120.02 |
| Grammar-constrained | 3/3 completed | Three functional failures, 0/3 checks each | 30.71 |

Each group had zero successes in three trials. A descriptive Wilson 95% interval spans 0% to 56.15% for each. The two workflows allowing the same first generation had identical first-draft bytes at each seed. The diagnostic workflow added one model call per trial. Two second calls never returned complete usage. Their original retry counters counted completed revisions and missed these requests. Consult the attempt logs. The original model-version field was a placeholder. The executable version was checked separately and captured directly in later experiments. These historical records remain unchanged.

## Evolving World

[Three model projects](../examples/exp-08f58e769998-001.zip) each received all ten requests in sequence, with a 900-second per-project limit. Each accepted operation changed the persistent scene through the [published kit](../matterbench/guides/edits.md). Scenes started empty. The kit supplies the underlying behavior when the agent issues an appropriate operation. The controller saved every batch, source hash, elapsed time and grade.

| Seed | Rendered turns | Commands accepted / issued | Last accepted parts / distinct | Reconfirmed / prior passes | Final pass / fail / pending | Wall seconds |
|---|---:|---:|---:|---:|---:|---:|
| 201 | 10/10 | 105/105 | 82 / 61 | 7/7 | 2 / 6 / 6 | 306.22 |
| 202 | 8/10 | 93/117 | 73 / 58 at turn 8 | 3/5 | 0 / 0 / 14 | 267.66 |
| 203 | 10/10 | 118/118 | 94 / 62 | 9/9 | 2 / 6 / 6 | 329.01 |

The model issued 340 commands. The interpreter applied 316 in 28 complete batches. No command removed a part. All 1,079 prior part occurrences were present across the 25 comparable edits. These are repeated counts of the same objects. Repeated primitive arrays often occupied the same location. The stored geometry by itself says little about usability.

Seed 202 added a ninth beam on turn 9 and attempted another beam on turn 10 after receiving the error. Both batches were rejected. The original guide omitted the eight-beam limit. The interpreter retained the turn-eight state. The final grade describes a rejected edit with no verified behavior, so all 14 requirements are unresolved. Two previously verified behaviors were untestable on turn 9. Across the three projects there were 19 reconfirmations, two unverified rechecks and no confirmed loss. The separate [negative test](../tests/test_browser.py) removes night and train operation with identical parts. Both regressions are detected.

### Did an edit introduce what was requested?

There were 36 incoming criteria after turn one, 12 per session. Fifteen were manual. For each of the 21 automated ones the audit ran the newly requested check on the preceding source and on the submitted source.

| Transition on the requested turn | Count | Interpretation |
|---|---:|---|
| Failed then passed | 0 | No confirmed immediate gain |
| Passed both times | 4 | Moving characters in all three sessions and night lighting in seed 203 |
| Failed both times | 15 | The fixed test still failed |
| Passed then failed | 0 | No confirmed loss in these incoming checks |
| Inconclusive | 2 | Turn-nine client tests after a rejected batch |

The NPC motion checks passed on turn five, but the characters already moved at turn four. Seed 203 had enabled night on turn two, four turns early. The two other sessions enabled it at turn eight, two turns late. These observations distinguish **eventual availability** from **immediate response**. The first turn has no prior version to test.

As a check on the detector, the [authored 1.1.0 town](../examples/exp-680a295754e2-001.zip) recorded five new passes for bridges, tunnels, train, character motion and night. Both turn-nine multiplayer checks passed on the preceding snapshot because cooperative behavior had already been supplied. That control demonstrates why naïve turn credit can overstate progress.

## Technical instructions

The [initial Signal Rock editing pilot](../examples/exp-2939462d9b64-001.zip) produced the guide's two example commands at all three seeds. Median duration was 7.13 seconds. All three rendered, none passed any check. The [six-trial follow-up](../examples/exp-52b1f209e5de-001.zip) repeated those seeds with and without the example.

| Instruction | Exact copies | Commands at seeds 191 / 192 / 193 | Build and render | Walk / spin / switch passes | Median seconds |
|---|---:|---|---:|---|---:|
| Original | 3/3 | 2 / 2 / 2 | 3/3 | 0 / 0 / 0 | 6.11 |
| Example removed | 0/3 | 11 / 6 / 6 | 3/3 | 0 / 1 / 1 | 8.03 |

The repeated baseline produced the same response and source hashes at each corresponding seed. The two commands made a wall and a lamp. Omitting them shortened the input from 694 tokens to 663. At seed 192 a 30 m beam both rotated and toggled. The floor and water occupied the same plane, and forward motion failed. None of the six trials timed out. Equality means equality of the parsed JSON arrays. The samples cannot distinguish the influence of prompt length from example content.

## Model comparison

The [six-trial size comparison](../examples/exp-0371efbf03a4-001.zip) held the no-example guide, grammar, toolkit, 120-second limit and user brief fixed. Each input measured 663 tokens. All calls reported usage. None timed out.

| Qwen2.5-Coder | Build and render | Walk / spin / switch passes | Output evaluation runs by seed 301 / 302 / 303 | Median seconds |
|---|---:|---|---|---:|
| 0.5B | 2/3 | 0 / 0 / 0 | 11 / 80 / 163 | 7.32 |
| 1.5B | 3/3 | 0 / 1 / 1 | 44 / 34 / 34 | 13.20 |

Seed 301 yielded only a spawn command from the smaller model, which failed the nonempty geometry check. The larger model placed a floor 4 m above its spawn and a 50 m beam. Both light checks passed. The other two larger-model runs placed the beam at exactly 2 m instead of above it. None passed walking. The precomputed shuffle happened to schedule the three smaller-model calls first. Cache state, time order, quantization and sampling complicate comparisons. With 0/3 complete in each group, the same broad Wilson intervals apply. Model rankings and causal claims about size would be premature.

### Sensitivity to an unstated grading rule

The [original probe](../METHODOLOGY.md#evidence-layers) required length above 0.8 m. A supplementary replay relaxed that single condition, keeping the height, color, motion, isolation and toggle tests. Of three elevated short model beams, two contributed 23 and 26 isolated pixels, below the 50-pixel threshold. The 0.5B output at seed 302 contributed 59 pixels, with 98 changing on switch-off. Both light checks would pass without the length rule. Full task success is unchanged. **The apparent advantage on partial light behavior disappears.** See `beacon.without_length_floor` in [the replay record](history/pilot-independent-audits.json).

Before the next comparison, specify every threshold, pilot it against alternative valid designs and independent player judgments, then freeze the revised test as a new version. Do the same for route tolerances and the beam-count limit. Avoid generalizing these small, toolkit-assisted studies to unrestricted coding agents or to another platform.
