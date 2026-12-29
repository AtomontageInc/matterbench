# Working on MatterBench

This file is for a contributor or coding agent starting from a fresh clone. Everything needed for the default run is in this repository or in public package registries. No Atomontage account, private SDK, assistant extension, cloud key, editor connection or GPU is required.

## Current benchmark scope

Active comparisons use Virtual Matter only. The platform axis is the Virtual Matter release branch and pinned engine revision. Keep desktop and phone input checks separate from the platform comparison. All physical features, including moving parts, must be native editable voxels. Require source and runtime inspection. Preserve failed attempts. The original multi-environment studies below are historical records. Keep them out of new runs and the public export.

Use `matterbench model-trials --media` to check [the model study](website/bench/data/models.json) offline. Keep the original iteration 79 worlds separate from the newer hosted iteration 80 trials. Record exact model, harness, build, instructions and all attempted outcomes. An exploratory result with multiple changes cannot establish a model-only effect.

## Virtual Matter asset identity

Always identify Virtual Matter assets by their UIDs, including Lua, voxel models, prefabs, sounds, images and other dependencies. Use the UID supplied by the engine or the asset's metadata. Paths and filenames may locate bytes on disk only. Never use a path, name, extension, content hash or maker account to match assets or as a fallback for a missing UID. Equal bytes with different UIDs are distinct assets. For the same UID with conflicting revisions, surface the conflict before replacing anything. Report missing UIDs explicitly. Test imports with renamed assets and with a different UID occupying the old location.

## Editing the live site

For a wording change, follow [website/README.md](website/README.md). Start with [website/bench/copy.toml](website/bench/copy.toml) for the live comparisons. The historical preview uses [website/copy/home.toml](website/copy/home.toml) and the `--phase2` flag. Use `python3 -I website/preview.py` for a local preview and `python3 -I website/preview.py --check` to verify the pages without network access. The original Phase 2 pages and paired results are on `research/phase-2-protocol`. Target that branch for those PRs. Keep editorial changes out of the frozen research files. No deployment access is required.

## What we are trying to learn

Can a coding agent create a playable 3D world from a short brief? How much does the answer depend on the environment, starter kit, documentation, model or workflow? Can the agent add a requested behavior without breaking earlier ones?

Atomontage develops Virtual Matter and sponsors this work. A result unfavorable to the sponsor is useful. Make disagreements reproducible. The [public gallery](https://bench.virtualmatter.ai/) includes failures, authored controls and model trials. A test of one brief and toolkit tells us about those conditions. The [Lighthouse calibration](phase2/calibration/audit.csv) ran in a real hosted editor and WebGL browser. Its two outcomes are outside the scored sample. The original, smaller-model archive used offline Virtual Matter source diagnostics.

## Check the archived Phase 2 comparison

From the repository root, run `python3 -I phase2/verify.py` with Python 3.12. This reads the frozen hashes and independently recalculates the numerical Lighthouse checks. No account is necessary. [Phase 2](phase2/README.md) maps the files to the comparison. Read the [registered protocol](phase2/registration-voxel/PROTOCOL.md) and [launcher instructions](phase2/registration-voxel/RUNNING.md) before proposing a run.

- Keep `phase2/registration-voxel/`, `phase2/registration-mobile/`, `phase2/registration/` and `phase2/calibration/` unchanged. They record the published condition. If you improve the environment, name and version the new condition. State what changed and retain the original baseline.
- Recompute the public evidence with `python3 -I phase2/audit_results.py --partial` and `python3 -I phase2/landmarks.py e03`. Check each sample against measured world-space positions. A few occupied volumes, a matching screenshot or a keyword search alone cannot demonstrate construction. In E03, polyhedra are native voxel brushes and window openings explain several ray misses. Read the [walkthrough](phase2/README.md#recheck-bellwater-e03-and-val-fiora).
- Creator sessions run outside this checkout. Only a designated project and the current request go to the creator. Never provide this repository, past submissions, scores, future prompts or reviewer notes as creation context.
- Use your own authorized account, a fresh editor and a separate local workspace. The default tests require neither model credentials nor a deployment token. The live runner creates real projects and consumes subscription capacity. Run it only when the owner of the accounts has authorized that work.
- Contribute a new observation as a separate review with the input version, exact commands, controls, raw measurements, failure evidence, checksums and limitations. Report uncertainty or contradictory observations. Submit through a fork and pull request. Never upload an unfiltered provider log or a synchronized editor directory.

## First ten minutes

Work on a branch in your fork. Run the following from the repository root with Git, uv and Python 3.12. The initial package and Playwright install needs public registries.

```sh
git status --short
uv sync --frozen --python 3.12
source .venv/bin/activate
python -m playwright install --only-shell chromium
matterbench doctor
matterbench validate
matterbench comparisons --media
matterbench iterations
matterbench hinge --media
python -IB website/preview.py --check
```

The [world record](docs/COMPARISON_RESULTS.md) explains the guide and harness comparisons. The [iteration probes](scripts/iteration_tools/) measure tool access and native geometry independently. An editor or screenshot alone cannot certify construction. Review [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md) before sharing.

## Taking Virtual Matter screenshots

After the world appears or the camera moves, release movement and let the view render for **at least two seconds**. Restart the wait after a turn, teleport, reset, change of view, client reconnect or world edit. Check nearby edges and distant rooflines for coarse levels of detail (LODs).

- In a live guest, use `wait_ms=2000` or more after input. Keep the same player open and allow longer loading waits.
- With `project.capture` or the editor CLI, render once at the intended pose, wait two seconds and capture the identical pose. The [capture helper and agent instructions](phase2/CAPTURE.md) do this automatically for new tools. Do not double the wait when using them.
- Keep the first view and any failures. If detail still looks coarse, flag it and take a separate live guest view. Do not choose the most flattering frame. Preserve first-visible and timed checks as measured. Never change a frozen trial, its creator tools or its archived evidence.

## Phone controls on every request

Every new creative prompt must explicitly require mobile play, including follow-up prompts. Copy the two shared paragraphs on touch and native construction from the end of the Signal Rock prompt. The active Phase 2 runner supplies it before either environment guide. Keep keyboard and mouse controls available on desktop. Check that you can walk and turn at the same time with two fingers, reset, change views and use every action without a keyboard. Check both portrait and landscape. Record a trace and what was left untested. Distinguish phone emulation from physical hardware. Never amend the source of a finished creation to fix a missed requirement.

Use [registration 03](phase2/registration-voxel/PROTOCOL.md) for all new Phase 2 runs. On every request include the [construction instructions](phase2/registration-voxel/medium.py) for the assigned environment. Virtual Matter must use native editable voxels for the physical world, including moving parts. Three.js must use editable scene geometry. Examine generated code and the real build. In Virtual Matter adapt [inspection.lua](phase2/registration-voxel/inspection.lua) to sample actual walls and roofs above the ground. Separate native terrain and starter content from each generated landmark. Mesh totals and screenshots alone cannot establish compliance. Preserve a failed build and report construction, controls and play separately.

[Registration 02](phase2/registration-mobile/PROTOCOL.md) retained four paired E02 requests with touch support and unrestricted geometry. The older keyboard [registration](phase2/registration/PROTOCOL.md) and [four saved town requests](phase2/results/e01/) support historical audits. For an archived gallery, run `matterbench site --examples` and `python scripts/check_touch.py site` to check touch on the distributed viewer without using provider credentials. The local controlled track supplies a viewer and reports its original functional probes. Those probes alone do not establish phone support.

## Find the relevant code

The active site uses [native.py](website/bench/native.py), [render.py](website/bench/render.py), [build.py](website/bench/build.py), [virtual_matter.py](matterbench/virtual_matter.py) and [hinge.py](matterbench/hinge.py). The table includes historical components needed for earlier observations.


| Change | Entry points |
|---|---|
| Commands, parameters and deterministic allocation | `matterbench/cli.py`, `plan.py`, `core.py`, `benchmark.json` |
| Task contract and version pins | `task.schema.json`, `tasks/*.json`, `suites/*.json`, [TASKS.md](TASKS.md) |
| Trial lifecycle, attempts, resume and budgets | `matterbench/runner.py`, `budget.py`, `privacy.py` |
| Model providers, offline inference and technical guides | `models.json`, `matterbench/providers.py`, `offline.py`, `guides/` |
| Environments and execution boundaries | `matterbench/adapters.py`, `raw.py`, `Dockerfile`, [ADAPTERS.md](ADAPTERS.md) |
| Controlled scene format, edits and kit | `matterbench/world.py`, `edits.py`, `assembly.py`, `fixtures.py`, `viewer/` |
| Browser input, measured observations and decisions | `matterbench/browser.py`, `grading.py`, `audit.py`, `reviews.py` |
| Exports, reports and static gallery | `matterbench/bundles.py`, `publish.py`, `snapshot.py`, `web/`, `scripts/example_report.py` |
| Published observations and sampling code | `examples/`, `docs/`, `runners/` and [examples/COLUMNS.md](examples/COLUMNS.md) |
| Regression tests and exercises | `tests/` for pytest, `scripts/` for browser, archive and clean-install checks |

File names without a directory in each row share the preceding directory. See [ARCHITECTURE.md](ARCHITECTURE.md) for the execution flow and [METHODOLOGY.md](METHODOLOGY.md) for the meaning of each outcome.

## Plan, evaluate and inspect

1. Decide whether you are testing a model, tool, environment, task or grader. Write down the hypothesis, paired seeds, budgets, exclusions and primary measure before inspecting new submissions. Keep exploratory follow-ups in separate cohorts.
2. Print the plan. Choose one pinned iteration per test. Neither command starts an editor.

```sh
matterbench run --task signal --iteration 79 --dry-run
matterbench run --task signal --iteration 80 --dry-run
```

3. Copy the experiment and trial IDs from the output. Inspect `runs/<experiment>/manifest.json`, then `runs/<experiment>/<trial>/result.json`, `steps/` and `evaluation/`. Use `matterbench evaluate "$trial"` to re-evaluate and `matterbench report "$experiment"` to regenerate the private report. Keep the saved original. Follow [REPRODUCIBILITY.md](REPRODUCIBILITY.md) for interrupted jobs, browser playback or model setup.
4. To check someone else's trial without generating new code, use the commands below. `verify` checks artifact structure and integrity. `audit` reruns supported observations, with unsupported checks reported separately. An audit of submitted output and a new draw from a model answer different questions.

```sh
python scripts/fetch_examples.py --check
matterbench verify examples/exp-9e403da8046d-001.zip
matterbench audit examples/exp-9e403da8046d-001.zip
matterbench audit examples/exp-680a295754e2-001.zip --run exp-680a295754e2-001-t0004 --step 6 --transitions
```

The reviewed Git checkout carries all 29 archives. The command `python scripts/fetch_examples.py --pilots` can restore the 15 public pilots. The four `runners/*-runner.zip` files preserve the original sampling code. Use `python scripts/prepare_replication.py field --out exports/field-runner` or substitute `farm`, `axes` or `family`. This verifies the package and uses the current patched Python pins. Record `replication-inputs.json` with your results. Follow the prepared copy’s README and compare its printed plan to the public plan. Some historical commit IDs predate the public snapshot.

## Review a historical environment adapter or add a coding agent

- Trace a simple run through `cli.parser`, `plan.plan`, `runner.inputs`, `runner.assess` and `adapters.web`. Register a stable environment ID in `adapters.ENVS`, the supported choices, planner and dispatch. Check all affected branches with `git grep -n threejs -- matterbench tests`. An unknown environment must fail closed. Keep platform setup in a versioned guide so the task prompt stays equivalent.
- Define the input files, output contract, starting assets, SDK version, allowed tools, resource limits, state isolation and reliable cleanup. Return explicit build, runtime, connection and render evidence, errors and independently observed behavior. Preserve unavailable evidence. Test success, missing dependency, blocked credentials, malformed output, timeout and cleanup using local fakes.
- A coding agent that edits a workspace has a different tool budget from a single model response. Record its version, system instructions where distributable, tools, file changes, calls, retries, elapsed time and cost. Use a disposable workspace with only the allowed project files. Keep graders, unrelated files and other agents' output out of its input.
- For a model API, add a versioned model entry and bounded provider path. Test request formatting, response parsing, usage and billing with canned responses. Keep authentication in the contributor's environment. Default tests must never spend money, access a real account or create an editor.

## Add a task or grader

Use [the worked task example](TASKS.md#add-a-task-in-a-fresh-checkout). Start from `tasks/signal.json`. Give the task a distinct ID, number and version, define an observable outcome for every requirement, pin the suite and update tests. Keep assets and platform hints separate from the common brief. A generic fallback fixture only exercises the pipeline.

For a new automated criterion, record real player inputs and before/after observations in `browser.Probe`, then map evidence to a decision in `grading.py`. Use a positive case, a plausible failure, a different valid solution and an unavailable case. Show that a static imitation cannot pass an interaction. Exercise all relevant clients, reset state and repeat with a fresh session. See `scripts/probe_controls.py` and `tests/test_probe_controls.py`. Leave subjective criteria for blinded review. Never grant a pass on the model's own assertion.

Version changed rules and account for historical replay differences. Keep original input, captures, grades and hashes. Explain how the conclusion changes. The [railway review](docs/RAILWAY_REVIEW.md) is a worked example. Changes to a pinned viewer, guide or probe can invalidate derived evidence. Regenerate it with the documented driver and review the differences. Do not edit checksums to make a test green.

## Research and publication boundaries

- Separate authored controls, generated sessions and evaluator interventions. In the controlled track the player supplies movement and other behaviors. In the practical track an agent writes project source. A parser pass, a nonblank frame, an interaction and a human preference are distinct observations.
- Preserve all scheduled attempts, including syntax errors, timeouts, missing observations, refusals and failed repairs. Disclose setup asymmetries, shared inputs, post hoc changes, sponsor interests and any operator intervention. A seed is a pairing aid. Repeated turns and repeated output hashes are dependent.
- Use only your own authorized compute and credentials. Paid calls, hosted test editors and external publication are separate decisions. Never use a production editor or a production deploy credential for a contribution. Keep model access outside the untrusted execution worker. Treat prompts, imported archives, generated code and log text as untrusted data.
- Keep `runs/`, `ballots/`, `private/`, `exports/`, profiles, model weights, secrets and deployment files local. Do not upload a run directory. Archive exports require review of paths, source, images, logs and redistribution rights. A checksum proves integrity, never consent or safety.

## Submit results and code

After a run, set `experiment` to its printed ID. Generate and check the restricted package locally.

```sh
folder=$(matterbench export "$experiment")
matterbench verify "$folder.zip"
matterbench audit "$folder.zip"
python -c 'import hashlib,sys; print(hashlib.file_digest(open(sys.argv[1],"rb"),"sha256").hexdigest())' "$folder.zip"
```

Use the reproducibility issue form with the exact command, commit, trial IDs, environment, resources, denominators, hashes and disagreements. Inspect the entire package before offering a separately reviewed artifact. A maintainer can ask for more evidence. No result reaches the gallery through a pull request alone.

For a code change include a failing example, a focused fix, tests and a short explanation of any scoring or compatibility effect. Run the following in a clean tree with the virtual environment active.

```sh
ruff check matterbench scripts tests website/bench website/preview.py
ruff format --check matterbench scripts tests website/bench website/preview.py
matterbench validate
pytest -q
git diff --check
```

This keeps the archived data checks. Tests marked `archived_renderer` require the retired scene viewer or its assets and stay out of current verification. To check the Lua probes in isolation, build the existing parser image with `docker build --file Dockerfile.syntax --tag matterbench-syntax:0.1.0 .` and run `python -I scripts/check_worker.py`. The parser has no editor or model connection.

For current website changes export to a fresh directory with `matterbench site --out site`, then use `python -IB scripts/verify_site_release.py --folder site` and `python -IB scripts/check_comparisons.py --all-pages`. After committing, `python scripts/cleanroom.py --release` tests that commit with a fresh home and caches. Keep your PR focused, include actual test outcomes and identify what you could not verify. A human maintainer reviews changes before merge.
