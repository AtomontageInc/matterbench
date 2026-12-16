# Verification record

## Multiplayer controls and the farm recording · 17 December 2026

All [39 control worlds](probe-controls.json) matched their predictions in Chromium with the [revised movement check](PEER_REVIEW.md). The 37 previous cases kept the same scene hashes, expected results, observations, runtime and rendering decisions, and overview PNG hashes. The added island with no floor failed the movement check. With a barrier on the left, both players could move to the right and each page received the other player's update. This passed the movement check even though the treasure route remained blocked. The source bundle includes both new scenes in `docs/probe-worlds/cases.json.gz`.

The [farm walkthrough](https://bench.virtualmatter.ai/farm/watch) runs for 82 seconds. An authored Three.js reference, a scripted sequence of keys, clicks and drags, and a 20 fps capture clock produced 1,640 frames at 1024 × 640. We checked the barn entrance and exit, the two distinct refill actions, both completed meals and 24 synthesized sounds. There are captions for each sound. This demonstrates the review procedure. The footage is excluded from model results.

After revising the two-client test we repeated the floor experiment on all 60 original records. Every movement observation, decision and recorded frame hash matched. We compared all 41 published PNGs byte for byte. Only the recorded input hash of the shared browser driver changed.

On the local preview we tested on-demand playback with simulated user input in Chromium 147, Firefox 148 and WebKit 26.4. Each engine loaded all 24 captions and displayed the correct cue when seeking forward to both refills and back to the first barn visit. These checks cover desktop engines using touch emulation.

## Starting floors in the field study · 16 December 2026

We checked all 60 controlled Signal Rock trials against the [replay procedure](STARTING_FLOOR.md). Fifty-nine had complete evidence. In 49 scenes no floor covered the starting point. Five had a floor at a different height. Five already supported the player. One rejected submission had no scene to change. The [full record](floor-replay/report.json) lists the original hashes, starting coordinates, test movements, captures and amended hashes.

Each row contains ten scheduled trials. “All three” means that walking, rotating the light and operating the switch all passed. Distinct files counts original scene hashes among the new all-three passes.

| Model | Kit | Floor added | Walking before → after | All three before → after | Distinct files |
|---|---|---:|---:|---:|---:|
| Qwen2.5-Coder 0.5B | Primitive | 7 | 1 → 8 | 0 → 3 | 3 |
| Qwen2.5-Coder 0.5B | Assembly | 7 | 0 → 7 | 0 → 0 | 0 |
| Qwen2.5-Coder 1.5B | Primitive | 10 | 0 → 10 | 0 → 0 | 0 |
| Qwen2.5-Coder 1.5B | Assembly | 10 | 0 → 10 | 0 → 1 | 1 |
| Qwen3 4B | Primitive | 10 | 0 → 10 | 0 → 0 | 0 |
| Qwen3 4B | Assembly | 10 | 0 → 10 | 0 → 10 | 4 |

We added one square under each of 54 players. All 54 gained walking and neither light verdict changed. For 51 of them the initial eye-level PNG matched the original byte for byte. A single picture could not show that change in mobility. Repeated files remain in the table. The supplied surface gets no model credit. The first 15 trials motivated this diagnostic.

## Starting floor controls · 16 December 2026

We ran the [floor intervention](STARTING_FLOOR.md) on three authored Signal Rock scenes first. The intact scene retained all three passes. A scene missing its floor gained a walking pass while both light behaviors remained verified. On a supported surface with no beam, walking still passed and both light checks still failed. These checks use the same local player and do not supply model results.

## Railway replay · 16 December 2026

The [descent review](RAILWAY_REVIEW.md) repeated all fifteen railway trials and compared 195 positions with the revised rule. All fifteen starting and finishing coordinates reproduced. Three final-height passes became failures. The other checks agreed with the original grades. The [37 control worlds](history/probe-controls-v2.json) all met their stated predictions. All 36 cases from the [first control set](history/probe-controls-v1.json) retained their previous predictions, verdicts and image hashes.

## Public pilot release · 16 December 2026

A [source-only reproduction over HTTPS](https-pilots.json) downloaded the source from [the public gallery](https://bench.virtualmatter.ai/) at `7ce72f0` and fetched all 15 archives with their SHA-256 digests. A fresh Python and npm installation reproduced all 65 records, 35 groups, study notes, transition evidence, validation and camera diagnostics. It passed the three smoke checks and the five-width layout test. There was no repository history, model account or API credential in the extracted environment. The check reused the installed Chromium binary on the same host. An independent researcher has yet to replicate it. A separate check compared 85 deployed objects including all 18 ZIPs with the local release manifest.

## Gallery checks · 16 December 2026

We [unpacked the four sampling packages](sampling-packages.json) from the public host in temporary directories without Git history. Every package reproduced its published allocation JSON byte for byte with the recorded tool versions. The runner hashes also matched the release metadata. This verifies the plans and their inputs. Repeating a plan does not guarantee identical generations.

The [cross-engine interface test](../scripts/check_engines.py) passed on the 65-trial gallery in Playwright’s Chromium 147, Firefox 148 and WebKit 26.4 builds on macOS. Tests requested a light system color scheme and confirmed the dark page and local Public Sans typeface. We exercised the carousel, filters, paired inspection, farm screenshots and saved turns with simulated touch. All ten tested views fit at 320, 768 and 1,366 CSS pixels. A separate local page with WebGL 2 disabled showed a recorded image, and one with JavaScript disabled linked to captures. Neither page was graded. A separate Chromium test verified actual gameplay, the cooperative treasure puzzle and saved scenes. We have no physical mobile device measurements.

## Initial pilots · 16 December 2026

All operations below took place locally. Tests run on this implementation check repeatability and instrument behavior. No third-party replication or remote CI pass is claimed.

## Fresh environments

| Test | Result | Boundary |
|---|---|---|
| [Fresh clone and downloads](cleanroom-cold.json) | Passed in 75.8 s at `008523d` | New Git clone, home, virtual environment, npm and uv caches and Chromium installation. Inherited OS programs and system libraries. |
| [Offline installation](cleanroom-offline.json) | Passed in 50.2 s at `008523d` | Fresh clone and home. Reused the browser and public dependency caches with offline installation. |
| [Gallery download without Git history](cleanroom-preview.json) | Passed in 39.3 s at `008523d` | Downloaded the source and 15 archives from the loopback preview into an empty directory. Checked hashes. Reused the package and browser caches, validated the tasks, passed 3/3 on smoke and tested five gallery widths. No Git metadata or credentials in the checkout. |
| [Public Virtual Matter setup](cleanroom-vm.json) | Both CLI versions installed from scratch with matching package integrity. Nine command help checks on each. 20 and 30 advertised MCP tools. | Empty profiles for discovery. A separate synthetic service checked 20 commands per CLI, including progress parsing and error exits. No real login, project creation or publication. See [the onboarding audit](ONBOARDING.md) and [static checks](vm-contracts.json). |

The first offline attempt found a race between following a hash link and checking for filters. The browser test now waits for the navigation state before inspecting the screen. On a later run the local npm cache lacked the locked Three.js tarball. Installation stopped with `ENOTCACHED`. The logged offline success used separate caches populated from the lockfiles and the installed browser. The logged successful runs include checkout, frozen installation, absence of provider keys, smoke 3/3, a screenshot, independent re-evaluation, report generation, authoring a task, gallery playback, submission export, ZIP integrity and independent regrading of the ZIP. Both temporary checkouts were removed. The local account's separate read-only CLI identity check is not part of those tests.

The source-only download reproduced all 65 trial records, the experiment list, seven findings, the transition data and the camera library comparisons. Its recorded checksum belongs to that specific revision. A different commit, even one changing only documentation, produces a different ZIP. The handoff instructions in the [reproduction guide](../REPRODUCIBILITY.md) distinguish this source download from a full Git bundle.

The [machine-readable replay record](history/pilot-independent-audits.json) covers all fifteen archives. The regrader at `008523d` matched **86 eligible snapshots in 41 of the 65 trials**, including rejected and malformed builds. The first starter release used the earlier Evolving World task JSON from `9e8b5b6`. The current grader ran on all versions. The 24 other trials included 18 practical model source files, an authored JavaScript control, three unavailable or unsupported VM controls and two timeouts without a completed snapshot. The standard ZIP audit only accepts controlled scene data. It never evaluates arbitrary JavaScript or Lua.

A [separate parser recheck](history/pilot-source-audits.json) matched all 18 practical model files, including their prompts, replies, compiler versions and syntax outcomes. For the [camera add-on test](CONTROLS_REPLAY.md), [known positive and negative controls](worker-controls.json) first verified the worker. Then the [restricted replay](controls-replay/replay.json) ran nine fixed reviewed JavaScript files under three setups for 27 additional observations. No additional generation or Lua execution. No archival score changed.

The audit checks reported outcomes, criterion statuses, connection, build, runtime and rendering for each eligible submitted source. It does not regenerate answers, recover a timed-out generation, verify token counts, reproduce wall time, authenticate identities or certify visual appeal. The [45 side-by-side transitions](history/pilot-transitions.json) and the shorter-beam sensitivity check are supplemental. [Detailed measurements](PILOT_RESULTS.md) separate immediate gains from prior availability, eventual fulfillment and unavailable observations.

## Local checks

```sh
matterbench doctor
matterbench validate
ruff check matterbench scripts tests
ruff format --check matterbench scripts tests
pytest -q
python scripts/example_report.py
git diff --exit-code -- examples
matterbench site --examples
python scripts/check_site.py site
python scripts/check_play.py site
python scripts/check_network.py --log private/local-sessions.json
python scripts/cleanroom.py --log private/cleanroom.json
python scripts/cleanroom_vm.py --simulate-services --log private/clean-vm.json
python scripts/vm_contracts.py
# Optional offline Docker worker after reading SECURITY.md
python scripts/build_worker.py
python scripts/check_worker.py
python scripts/check_syntax.py examples/exp-6fe88aefa036-001.zip examples/exp-566dde7edbc3-001.zip examples/exp-2caecb3b10a1-001.zip
python scripts/controls_replay.py --out private/controls-repeat
```

- **129 tests passed in 101.14 s at `008523d`** while the archive audit was also running. The suite covers actual browser controls, negative worlds, visible-object checks, the scripted repair, unrevealed future turns, partial and edited evidence, archive traversal, cost reservations, timeouts, disabled credentials, CLI simulation, inert code previews, loop rejection and review handling. API payload and fixture ballots are contract tests. Two unscored blind comparisons of turns 9 and 10 were inspected at 320, 390, 768 and 1320 pixels, including the reversed second presentation, camera selection and image enlargement. A separate browser test downloaded a response on test data. No real human judgments were collected.
- One earlier run failed the mechanics regression test because the browser denied an evaluated polling string after a slow startup. The controller now waits for the player's first frame using a DOM attribute and samples peer positions directly within the original 700 ms window. The gallery checks use route attributes. The security policy and grading rules are unchanged. Repeating the focused test, the full suite and the independent archive audit confirmed the fix on this machine.
- The gallery contained 65 allocations across fifteen experiments, six task IDs including smoke and 35 valid final preview sources. Trial-level previews still include functional failures. Chromium inspected navigation and document width at 320, 390, 768, 1024 and 1440 pixels. Trial pages and experiment links were checked against generated files. The browser displayed the reviewed source as text and decoded both 960 × 600 captures in each of 27 library replays. A first version of the image test used a predicate blocked by the page security policy. The revised test waits for image decoding without weakening the policy. The loopback test operated the player through its regular controls, verified ten alternating pickups in two tabs, victory on both, restart and playback of the first, fifth and tenth town snapshots. These checks cover one browser family and one machine.
- The local preview served only the generated site on loopback. A separate Chromium session opened the lighthouse, changed camera, followed the seven findings, restored a saved replay URL after reload, jumped to turn ten at 390 pixels and counted the 65 result rows. No external requests or page errors occurred. The download checks covered all 15 archive checksums, 305 archived captures and 360 PNGs in the gallery, all 960 × 600. Local Markdown citations in the full example build were checked inside the gallery folder.
- [Independent client replays](local-sessions.json) used two isolated Chromium processes and a loopback WebSocket, with BroadcastChannel disabled. The second player disconnected after two pickups. A third fresh process recovered the shared tally from the remaining player. Both clients reached victory and reset in Treasure Island and at turns 9 and 10 of the expanded town. The automated test reads the visible HUD without using internal inspection handles. The replay does not update the archived grades or test Internet hosting.
- The authored practical JavaScript control rendered in native sandboxed Chromium. Generated JavaScript requires the isolated Docker worker. The [Linux ARM64 worker record](container-check.json) distinguishes the early damaged image, the diagnostic and the later verified build.
- No credentials were packaged, no external submission was sent, no production editor was created or modified and no paid generation was dispatched. Optional hosted inference, a real hosted editor, distribution rights, third-party replication and an Internet multiplayer test remain open.

## Container test and cleanup

The build exhausted available storage during image export. The Docker store became read-only. The resulting image contained incomplete project files and five browser files that differed from a fresh Playwright Chromium 1217 Linux ARM64 download. Browser startup timed out before repair. With runner files from `e57900d` and the five browser files streamed to temporary memory, a single offline, read-only container passed the three Signal Rock checks and rendered the authored JavaScript example without runtime errors. That diagnostic used a larger, executable temporary filesystem to accommodate the replacement browser. It does not validate the original image, the complete host-to-worker path or the isolation of hostile code.

Once Docker storage was writable, the damaged image and all 22 matching project build-cache entries were removed by identifier. No other workload was restarted by the benchmark. The local database containers reported healthy afterward. Use the [storage preflight](../SECURITY.md) on a dedicated host before a fresh build. The original diagnostics are excluded from the trial counts.

With about 11 GiB available, a clean rebuild exported and started WebGL. It exposed owner-only permissions on the task files. After correcting the Dockerfile and checking catalog access during build, the unmodified image at `3316fc7` passed validation as UID 1000, rendered WebGL2 and passed 3/3 on the controlled smoke test. The native CLI dispatched [the practical control](../examples/exp-7f8dcd112ba9-001.zip) through the isolated worker. It built, initialized and rendered with no browser errors. Two screenshots were saved. All three behavioral requirements stayed pending, including upon re-evaluation. The second image shows a visual defect. Toggling hides the entire lantern body and leaves the roof suspended. Neither a runtime pass nor a liveness screenshot rules that out. An incremental build at `cbea73a` repeated the container smoke and practical re-evaluation with the same results. The worker at `7c612b9` passed four isolated parser cases, four JavaScript startup checks and four add-on import controls. No remote CI success is claimed.

The [rebuilt worker](container-check.json) at `008523d` repeated validation, WebGL2, smoke 3/3 and the practical control re-evaluation. Its 12 controls and the 18 source checks matched. All 27 additional JavaScript replays reproduced the same errors, build, runtime, render and tool observations. All 54 capture hashes matched the original images. Elapsed times were excluded. These repeated measurements are local checks on fixed inputs and add no model trials.

## Recheck all stored outcomes

```sh
for archive in examples/exp-*.zip
do
  matterbench verify "$archive" || exit 1
done
python scripts/recheck_examples.py --out private/rechecks
matterbench audit examples/exp-1954cd23e15e-001.zip --run exp-1954cd23e15e-001-t0004 --task-revision 9e8b5b6c294d5f9ca3e9bcf4c03a657df74c89b1
```

The release includes hash-checked task files for the oldest experiment. Both commands above work in the source ZIP once you fetch the archives. Other historical task revisions need the corresponding commits. Use a fresh output directory for the collection check. The scene regrader verifies practical-only archives and skips their execution. Each audit writes a separate result and evidence under `exports/audits/`. Investigate changed and skipped entries before drawing conclusions. A later grader can reasonably disagree with an earlier one. The benchmark preserves both accounts.
