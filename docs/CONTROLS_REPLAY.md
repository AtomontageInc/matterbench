# Sensitivity to the Three.js starter

> Historical record from the superseded release. Use commit `0206211` for its code and evidence. See [current native comparisons](COMPARISON_RESULTS.md).

This post hoc check follows the [paired source test](SOURCE_PILOT.md) and [documentation follow-up](SOURCE_GUIDE_PILOT.md). It was planned after inspecting JavaScript failures and before the additional browser replays. The original task, source, scores and order remain unchanged.

## Question

Do missing camera controls explain the failed starts? The standard [Three.js installation guide](https://threejs.org/manual/en/installation.html) describes add-ons and import maps. [OrbitControls](https://threejs.org/docs/pages/OrbitControls.html) requires a separate import. A novice generator may instead expect to find it under `THREE.OrbitControls`. We can test that expectation without editing any of the generated modules.

Replay each of the nine reviewed JavaScript files under three local setups. Use identical input bytes, viewport, keyboard actions, asset versions, timeouts and container isolation. Randomize all 27 runs with seed 721.

1. **Core** repeats the original setup. The only installed entry point exposed to the author is the relative Three.js core module.
2. **Mapped** keeps that entry point and adds an import map to the same core and the package's official OrbitControls file under the modern add-on path and the examples path. No new export is added to the namespace.
3. **Namespace** additionally re-exports OrbitControls from the relative module. This is a custom compatibility layer. It deliberately accommodates an observed error. Count any improvement as help from the adapter. It does not show that the model wrote a correct import.

Use only the already locked Three.js package. Do not fetch any other libraries or rewrite the model's file. Confirm with an authored control that an explicit add-on import works in both alternative setups. Check a namespace call separately. Record each attempt, errors, browser version, source digest, liveness, frame digests and both images. Inspect nonuniform captures. A clean runtime or nonuniform image does not establish movement, visible rotation or toggling. The raw program has no trusted interaction probe. No visual ratings or gameplay points follow from this check. These replays are dependent diagnostics on the same nine sources and do not increase the trial count.

The replay command launches isolated JavaScript in the locally built offline worker. It accepts only the two exact reviewed archive digests embedded in the script and uses a new output directory.

```sh
python scripts/build_worker.py
python scripts/controls_replay.py --out private/controls-replay
```

## Repeat check

After a change to how the controlled browser waits for startup, the rebuilt worker at `008523d` repeated all 27 practical replays. The observed status, errors, inputs and SHA-256 digests of all 54 PNGs matched the archived evidence. Timings were excluded. See the [worker report](container-check.json) and [verification notes](VERIFICATION.md).

## Observed results

The [27 replay records](controls-replay/replay.json) and paired captures are attached. The [authored controls](worker-controls.json) checked the browser with a known broken script, an unavailable constructor and the supplied Signal Rock module. Explicit import worked in both additional setups. A constructor on the namespace worked only with the custom export. The worker ran offline on Linux ARM64 at `7c612b9`. Each replay used a fresh container and its own Chromium process.

| Available library | Without browser errors | Nonuniform initial frame | Changed frame after W and E |
|---|---:|---:|---:|
| Original core | 0/9 | 0/9 | 0/9 |
| Standard imports | 0/9 | 0/9 | 0/9 |
| Custom namespace export | 8/9 | 1/9 | 0/9 |

Eight programs asked for `THREE.OrbitControls`. Adding normal import paths did not change that lookup. The ninth, seed 401, requested a missing package called `broadcast-channel` as soon as its controls import resolved. The original source is unchanged in every setup. All 27 pairs of frame digests matched within their respective replays. This does not exclude responses to different inputs or timing.

[![Gray box under a partially clipped red cylinder on black](controls-replay/exp-2caecb3b10a1-001-t0002/namespace/overview.png)](controls-replay/exp-2caecb3b10a1-001-t0002/namespace/ground.png)

The lone nonuniform capture came from seed 411 with the core-only guide and the custom export. The first image shows a gray box below a red cylinder cropped at the top. The linked second image was taken after W and E. Nothing here verifies a coastal environment, a moving player, a sweeping beam or an operable switch. The initial hypothesis about startup was useful. Removing one browser error was insufficient to produce a working game.

Open [the replay explorer](../site/index.html#controls) after `matterbench site --examples` to change the source and library conditions. The alternate setups are available only in the diagnostic. They do not change the default practical track.
