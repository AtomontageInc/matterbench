# Comparing a second Virtual Matter release

The reference is [registration 03](registration-voxel/PROTOCOL.md). Its Virtual Matter editor ran `release/iteration079` at commit `eec79663d50788b23f8558b28c30138dbd866c69` with CLI 0.10.0. Its web projects used Three.js 0.187.0. Check the [live editor reading for the sixth request](results/e03/06/vm/render.json), the [matching browser capture](results/e03/06/three/render.json) and the [pinned package manifest](registration-voxel/starter/package-lock.json). Public player links can advance to a different build. Use the archived screenshots, observations and code for retrospective comparisons.

## Check the current evidence

Run from the repository root with Python 3.12. This reads local files only.

```sh
python3 -I phase2/releases.py
python3 -I phase2/releases.py --json > release-report.json
```

The report matches each recorded game to its registered engine commit or browser build. It checks prompt and session hashes, criteria and outcome arithmetic, allocation, activity and source records. An absent live reading, a mismatched release and an unregistered condition all stop this comparison. Keep these records in the study and investigate any exclusions separately. The archive and its audit preserve partial outcomes.

### Starter data

The [setup observations](initial-conditions.json) are a supplement to the frozen registration. All nine independent Virtual Matter editors were provisioned on the recorded build before the remaining creator sessions. The editor status and hashes describe setup. Only the matching per-request runtime observations support a claim about a creation.

For each project the manifest maps relative file names to SHA-256 digests of the original bytes. Use the launcher’s `manifest` on the pre-exposure working copy and hash `json.dumps(mapping, sort_keys=True).encode()` using SHA-256. The full digest covers the creator input after removing local control files. The project text digest covers the subset with suffix .lua, .py or .md. The voxel guide digest covers just the entry for `Skills/voxel-editing.md`, using the same serialization. These are fingerprints of the supplied files. They cannot identify unexposed service internals.

Six successful CLI pulls returned fewer files than the first complete starter. Two lacked about 306 MiB of stock assets apiece. Further pulls from the **same editors** returned those files before any creator in those slots began. The original receipts are retained privately. The recorded setup times include idle intervals between attempts. Exclude these from any estimate of normal service latency. All nine final inputs have 2,291 files. They match in path and content except for project-specific .zma files and the autosaved scene. The 581 project text files agree. Withheld starter files and account information stay private.

## Run after a release

1. Preserve the existing registration and results. Create a separate directory and experiment ID. Inspect the actual live commit, branch, CLI, project text hashes and public documentation. Record any other changes such as a guest player update. Confirm that the prompt still names valid native construction tools.
2. Keep the requested outcomes, criteria and controller checks fixed. Keep model, effort, budget, operating conditions, libraries, launch isolation and access to visual feedback fixed where possible. If the task now needs different API instructions or a different model, register that as a separate comparison. Do not silently substitute a new medium rule or add examples to one side.
3. Assign new hosted names and an empty workspace root. Retain the same slot labels inside each condition for alignment only. Record tools and costs. Freeze and publish the new registration, supporting files and digest **before** exposing any new brief. Inspect the setup and live engine before each request and at capture. Record missing observations or service restarts.
4. Prefer nine new independent Virtual Matter creations and nine concurrent Three.js controls. If only Virtual Matter is rerun, keep the historical Three.js observations clearly labelled and discuss possible time effects. Never incorporate an earlier solution into a new creator context. An evolving town requires ten successive requests in its own continuous conversation. Replaying a saved world on a new renderer tests compatibility. Only a fresh creation measures how the agent works with that release.
5. Evaluate the generated result with the original probes and native construction rule. Review the source and running world to identify which operations the agent actually used. If a capability was available but unused, distinguish that from an attempted operation that failed. Label deliberate hints about a new feature as a separate experiment. Log changes to test timing, regional loads or services that may affect the comparison.

For new creator tools, apply and test the [two-second screenshot delay](CAPTURE.md) before registration. Record the change in access to visual feedback and its clock cost. Use the same tool version on both Virtual Matter releases when isolating a change in the engine. A comparison with registration 03 also changes the camera procedure. Keep that limitation visible.

Every new condition has its own `protocol.json`, registration files and `results/` tree. Use the new protocol hash obtained from the independent publication. The command below expects both arms. Supply `--vm-only` for a separately identified single-arm rerun.

```sh
python3 -I phase2/releases.py --new "$NEW_PROTOCOL" --pin "$PUBLISHED_SHA256" --results "$NEW_RESULTS"
```

The script verifies the registered files and prints changes to the launcher or tools for inspection. It rejects changes to creative briefs, task grading, native instructions, phone controls, model, budgets or the reference web environment. A comparison with any such changes needs a separate analysis. A digest check alone cannot establish preregistration or fairness.

## Interpret the columns

Compare old and new Virtual Matter, then each against the contemporary Three.js control. Inspect the change between the two Three.js runs for drift. State whenever the only control is historical. Report pass counts and denominators per task, prior features retained, time, tool failures, visible results, mobile usability and independent visual judgments. Keep preferences pending until an outside reviewer has voted. Inspect unsuccessful attempts too. The ten town checkpoints follow one creation. Three attempts per task are exploratory. Changes in a whole SDK release cannot demonstrate the specific causal effect of one operator.
