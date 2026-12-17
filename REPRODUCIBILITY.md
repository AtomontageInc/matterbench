# Reproducing MatterBench

Use a fresh macOS or Linux checkout. Run commands from its root. The [quickstart](README.md) lists the dependencies. All standard commands below use the activated virtual environment. The default path needs no Atomontage account, API key, personal agent, Docker or model weights.

## Get the public source

Start from [repository.zip](https://bench.virtualmatter.ai/repository.zip) in a new directory. This source snapshot contains the benchmark and analysis tools, protocols, dependency locks and public archive hashes. It excludes repository history, model weights, captured ZIPs and private run directories. The generation snapshots [field-runner.zip](https://bench.virtualmatter.ai/field-runner.zip), [farm-runner.zip](https://bench.virtualmatter.ai/farm-runner.zip), [axes-runner.zip](https://bench.virtualmatter.ai/axes-runner.zip) and [family-runner.zip](https://bench.virtualmatter.ai/family-runner.zip) freeze the code and inputs used to allocate each study. Use those only to sample again. Each has separate setup notes.

[Release metadata](https://bench.virtualmatter.ai/release.json) identifies the source commit, archive inventory hash and sampling packages. The [file inventory](https://bench.virtualmatter.ai/release-sha256.txt) lists SHA-256 digests of the published files. The gallery runs without an account. No submitted Lua or JavaScript is loaded as a script by the gallery.

To inspect the measured outcomes, unpack the release source. Use Python 3.12 from its root for the download. The script accepts only the files and SHA-256 values listed in `examples/SHA256SUMS`. It checks any existing files before fetching missing ones and refuses mismatches. Hashes detect changed bytes. The release host is also the source of the checksum list.

```sh
python3.12 scripts/fetch_examples.py
python3.12 scripts/fetch_examples.py --check
```

## Inspect the evidence first

The [data dictionary](examples/COLUMNS.md) describes the [trial](examples/trials.csv), [call](examples/calls.csv), [requirement](examples/checks.csv) and [edit](examples/edits.csv) tables. Each model call has a dispatch record, even when it did not return. Each scheduled criterion has a row, even when no step ran. Rebuild the tables with `python scripts/example_report.py` after downloading all experiment archives.

The Git checkout includes reviewed archives in `examples/`. A source-only ZIP from the gallery excludes the larger experiment files. If you download the experiment ZIPs by hand, place them directly under `examples/` with their original names and use the check command above. Do not mix unreviewed submissions into this directory. The standard `site` command reads local private experiments. The `--examples` flag reads only the checked archives.

```sh
npm ci --ignore-scripts
uv sync --frozen --python 3.12
source .venv/bin/activate
python -m playwright install --only-shell chromium
matterbench doctor
matterbench validate
matterbench site --examples
python scripts/check_site.py site
python scripts/check_play.py site
python -m http.server 8040 --bind 127.0.0.1 --directory site
```

Open [the gallery](http://127.0.0.1:8040/) or open `site/index.html` directly. Use HTTP for same-origin shared state. Stop the loopback server with Ctrl+C. A site build replaces a previously generated directory. Use `--out site-examples` for a separate gallery. A trial page exposes the exact command, task, hardware, evidence, attempts, source when reviewed and experiment download. The HTML report in each private experiment is separate. The HTTP playtest needs the signal, treasure and evolving controls. It launches its own temporary server on loopback.

```sh
matterbench verify examples/exp-9e403da8046d-001.zip
matterbench audit examples/exp-9e403da8046d-001.zip
matterbench audit examples/exp-680a295754e2-001.zip --run exp-680a295754e2-001-t0004 --step 10
```

`verify` checks the file inventory, SHA-256 values, identity and basic structure. `audit` uses the local task with an identical hash, the local data-only renderer, a 60-second allowance per snapshot and the local behavior probes. It ignores submitted programs, grade logic, commands and model configuration. It records build, runtime, render, connection and per-criterion differences under `exports/audits/`. It returns nonzero on any measured difference or if no snapshots were eligible. Read the skipped list too. A missing or redacted source, different task revision, timeout without a completed snapshot, raw JS or hosted editor cannot be independently replayed this way. The nine-trial workflow study has seven completed snapshots and two terminal timeouts. Neither command can establish that a claimed original timing, model identity, human vote or cost is genuine.

The release includes a hash-checked copy of the earliest task catalog under `docs/history/`. Use the following command to audit the original evolving brief from a source download or a checkout. Only the task data changes. The current grader runs. For other historical releases, supply a full 40-character commit ID present in your own Git clone.

```sh
matterbench audit examples/exp-1954cd23e15e-001.zip --run exp-1954cd23e15e-001-t0004 --task-revision 9e8b5b6c294d5f9ca3e9bcf4c03a657df74c89b1
```

### Inspect the effect of an edit

```sh
matterbench audit examples/exp-680a295754e2-001.zip --run exp-680a295754e2-001-t0004 --step 6 --transitions
python scripts/example_report.py
python scripts/recheck_examples.py --out private/rechecks --compare-release --summary-only
```

The first command tests the incoming lighting check on both the fifth and sixth versions of the same project. `audit.json` contains both decisions, evidence and source hashes. Manual checks do not trigger another browser. A failed prior build makes attribution inconclusive. Use a fresh output directory for the last command. It can take considerable time because it replays every eligible snapshot. The included historical task data is sufficient. It writes machine-readable results for the entire collection without modifying the studies. The portable verifier does not execute practical JavaScript or create a hosted editor.

The `--summary-only` option keeps `independent-audits.json` and `transitions.json`, with all decisions and differences. It runs each archive in a fresh temporary directory and discards the newly rendered frames after each archive. Leave the option off to retain the per-snapshot captures and detailed observations in `exports/audits/`. Existing files are unaffected.

The [railway review](docs/RAILWAY_REVIEW.md) explains why three archived descent grades differ from a fresh run. The comparison flag checks the archive hashes, grades, skips, descent paths and both sides of each measured edit against the published regrade. It ignores timing, hardware descriptions and frame-level evidence strings. Without it, any difference from an archived grade causes exit status 1. For a new controlled railway run, the current plan includes the revised rule. The original sampling package reproduces the earlier plan.

Rebuilding the static experiment index regenerates `examples/edits.csv` directly from the reviewed commands. It checks guide and toolkit hashes, source bytes, the previous state and the absence of future request text from each logged model prompt. The CSV has one row per completed edit batch. Use `examples/trials.csv` for the allocation denominator. `examples/transitions.json` contains separate before/after browser tests. In the gallery select **Timeline**, a cohort and a seed. Select a colored cell to inspect the recorded reason.

### Replay a supplied starting surface

The [floor diagnostic](docs/STARTING_FLOOR.md) needs the four Signal Rock kit archives from the field study and an installed Chromium. It first replays each eligible original world and checks all three verdicts, then adds a surface to a separate copy when the start lacks support. A mismatch on the original stops the comparison. The following command runs without model files or API calls.

```sh
python scripts/inspect_floor.py --out exports/floor --compare-release
```

Inspect `report.json`, `measurements.csv` and the new overview and ground captures under `frames/`. Copies that match the original PNG byte for byte reuse the archived image. The comparison checks the original and modified source digests, individual test outcomes, movement, group counts and archive versions. Different GPUs can produce different image bytes. This diagnostic changes no archived trial or model score.

## Run, inspect and repeat

```sh
matterbench list suites
matterbench list workflows
matterbench compare --suite smoke --model fixture --seed 19 --dry-run
matterbench compare --suite smoke --model fixture --seed 19
matterbench compare --task signal --environment threejs --model fixture-static --workflows direct,repair --seed 19
matterbench run --suite starter --variant expanded --seed 19
matterbench site
python scripts/check_site.py site
```

The seed shuffles trial order and supplies matched local sampling seeds. The plan ID is a hash of the resolved design. An allocation suffix distinguishes independent invocations. Each run ID ends with its position in that allocation. Versioned prompts, optional CLI availability and flags may change the plan. Use the actual IDs printed by your CLI. The following shell block finds the most recent successful smoke control, direct negative control and ten-turn control after the commands above.

```sh
find_trial() {
  python - "$@" <<'PY'
import json, sys
from pathlib import Path
records = [json.loads(p.read_text()) for p in Path("runs").glob("*/*/result.json")]
matches = [r for r in records if all(r["configuration"][k] == v for k, v in
           zip(("task", "model", "workflow", "environment"), sys.argv[1:]))]
print(max(matches, key=lambda r: r["started"])["id"])
PY
}
positive=$(find_trial signal fixture direct threejs)
negative=$(find_trial signal fixture-static direct threejs)
town=$(find_trial evolving fixture direct threejs)
experiment=${positive%-t*}
matterbench evaluate "$positive"
matterbench evaluate "$town" --step 10
matterbench regression --baseline "$positive" --candidate "$negative"
matterbench report "$experiment"
matterbench replay "$town" --step 10 --port 8041
```

The local replay serves only a validated controlled snapshot. Stop it with Ctrl+C. `evaluate` writes a new timestamped evaluation without regenerating the source or altering the original result. Omit `--step` to rerun all completed snapshots in turn order and recompute transitions. A single isolated snapshot cannot establish retention. For hosted Virtual Matter the command regrades saved observations only. Practical JavaScript requires the isolated worker. Regression compares recorded grades under a matching task hash and track. Inspect every changed factor. Omitting `--candidate` selects the latest compatible later run, which may change several factors at once.

`matterbench resume "$experiment"` uses an exclusive lock, verifies plan and implementation fingerprints and skips terminal trials. It marks an unfinished trial interrupted and proceeds to unstarted jobs. It cannot safely recover an ambiguous billable operation. Restore the original runner and lockfiles if they changed. An unresolved cost reservation blocks later API calls. Do not delete the ledger. A recorded failure can exit the CLI successfully. Check individual status, allocation count and pending criteria.

### Independent clients and replays from a ZIP

```sh
python scripts/check_network.py --log private/local-sessions.json
matterbench replay exp-680a295754e2-001-t0004 --archive examples/exp-680a295754e2-001.zip --step 9 --shared --port 0
```

The first command launches two separate Chromium processes with fresh profiles and tab messaging disabled. It tests the hunt and the town at turns 9 and 10 using ordinary controls, the on-screen counters and a real loopback socket. After two pickups, the second process exits. A new process joins while the first remains. It must see the shared count, revisit a previous pickup without double counting, finish and reset. The second command opens the same type of room for manual use. Paste its temporary URL in two profiles on the same computer. Stop with Ctrl+C. Use `--archive` without `--shared` for single-browser playback of any intact controlled snapshot. Commands use installed local viewer code. The loader verifies the ZIP inventory, source hash and data schema. Neither path invokes a model or modifies the recorded grade.

## Inspect the records

- `runs/<experiment>/manifest.json` freezes the design, job order, technical prompts, resource rules, task specs, routes and host provenance. `summary.json` groups matched observations. The optional `ledger.jsonl` is an append-only reservation and settlement record.
- Each `<run>/` has a task, configuration, prompt, source and final captures when available, event log, per-step attempts, metrics, original evaluation, result and report. Failed attempts can have less evidence. `steps/NN/attempt-N/` keeps diagnostic inputs, responses, tools, observations, grades and captures where they exist.
- The portable archive has `experiment.json`, `reproduction-models.json`, per-run records and `checksums.json`. Final screenshots are at each trial root. Earlier captures and all available source versions are attached to their own attempt. Reviewed failed builds retain inert text. Redacted content can differ from private bytes. Technical guides in the checkout preserve the public documentation links masked in exports.

## Recount the toolkit comparison without installing dependencies

For a release with a complete field study, the [counting script](scripts/count_signal.py) reads only the trial-level [check table](examples/checks.csv) included in the source ZIP. Run `python3 scripts/count_signal.py` from the extracted root. For a release that includes the second model family, also run `python3 scripts/count_signal.py --study family`. To use a separately downloaded table, supply `checks.csv` as the first positional argument. Use the complete inventory at the top level. The separate `field/checks.csv` lists only the final automatic checks from the field study and has different columns.

The script checks the planned seed sets and verifies that all three action rows are present exactly once for each allocation. It recounts passes, misses, unobserved checks, all-three outcomes, paired outcomes and percentage-point differences without importing the benchmark. A missing row is a table error. A recorded unobserved action is a valid entry and cannot establish success. This is a second calculation from the published grades. See the regrading instructions for the stronger test using archived worlds.

## Check the interface in three engines

The main tests use Chromium. For a separate interface check, install the additional Playwright browsers and build the reviewed gallery first.

```sh
python -m playwright install firefox webkit
python scripts/check_engines.py site
```

This check requests a light system color scheme and verifies the default dark page, locally hosted typeface, touch controls, trial filters, saved turns and responsive layouts. A separate local page runs with WebGL 2 disabled and one with JavaScript disabled. Both should offer still views when the corresponding trial has captures. Unavailable playback never supplies a successful grade or an artificial screenshot. The farm has a separate WebGL error message. The tests use browser engines on a computer. Physical phone behavior, graphics performance and assistive technology still need separate testing.

## Record the authored farm example

With Chromium, the project dependencies and FFmpeg with libx264 and AAC installed, use new output directories.

```sh
python scripts/check_farm.py --out exports/farm-check
python scripts/record_farm.py --out exports/walkthrough
```

The [recording driver](scripts/record_farm.py) advances the browser clock, sends inputs and records a canvas session. It routes the app’s oscillator calls through an offline Web Audio context. The MP4 uses that audio. The captions name the sound events, and the JSON records the active controls, meal count, sound times, software versions and checksums. Compare the sequence and the outcomes. Renderers and encoders can vary at the byte level. The [published capture log](docs/farm-reference/walkthrough.json) identifies the released files.

## Repeat a fixed design

Use the current source for checking released evidence. A clone includes all four original sampling packages in `runners/` even when its Git history begins after the studies. The [package inventory](docs/sampling-packages.json) records the exact archive, runner and plan hashes. Run `pytest -q tests/test_snapshot.py` to verify the archives without executing their contents. Sampling takes hours and requires local model files. The old Python pins have since received security updates. Prepare a working copy using the current checkout. The command verifies the archive, revision and runner digest. It replaces only the Python project and dependency lock, records both hashes and keeps the original runner code, Node packages and plan. Use a new directory for each study.

```sh
python scripts/prepare_replication.py field --out exports/field-runner
cd exports/field-runner
cat replication-inputs.json
```

Choose `field`, `farm`, `axes` or `family`. Follow the prepared copy’s README. Compare the output of its plan command below with its JSON file under `docs/`. Include `replication-inputs.json` and your actual environment with the result. The [plan comparison](docs/patched-plans.json) checked the four plans on the updated Python pins. A matching allocation does not guarantee identical generated worlds. The current runner includes revised grader rules. A missing or different Virtual Matter CLI version changes the plan ID for source comparisons that include that target. The original CLI version is recorded in the package inventory. Keep your true environment in the record. To sample on your own hardware, replace `--json` with `--execute` or append `--execute` to the farm command.

| Design | Plan script | Purpose |
|---|---|---|
| [Field study](docs/FIELD_PROTOCOL.md) | `python scripts/public_matrix.py --json` | Compare toolkit conditions, five starter tasks and two source targets. |
| [Litterbox Two](docs/FARM_PROTOCOL.md) | `python scripts/farm_pilot.py` | Examine source production on a common farm brief. |
| [Coordinate guidance](docs/AXES_PROTOCOL.md) | `python scripts/axes_pilot.py --json` | Change one passage in the technical guide on two tasks. |
| [Second model family](docs/FAMILY_PROTOCOL.md) | `python scripts/family_pilot.py --json` | Compare toolkits again with two models and an 8,192-token window. |

The follow-ups have separate protocols and populations. For a released follow-up with all four matching archives, `python scripts/axes_report.py --out exports/axes` or `python scripts/family_report.py --out exports/family` reconstructs the corresponding tables and report from the checked trial files without invoking a model. Missing archives are an error. See the [release inventory](https://bench.virtualmatter.ai/release.json) for what is available.

## Repeat the local model study

Use the [observed conditions](docs/PILOT_RESULTS.md). An early pilot’s original commit ID is provenance. The public history starts at a reviewed snapshot, so early commits may be unavailable. Recheck the recorded submissions and label a new generation as a replication with the actual runner revision and hash. The gallery source ZIP reflects the site build revision. A dirty or pre-commit trial cannot be reconstructed exactly from a commit. Retain the actual submitted source and inputs. Pin the [llama.cpp](https://github.com/ggml-org/llama.cpp) executable, CPU, browser and sampling configuration when comparing wall time. Public GGUF files come from the publisher's [0.5B revision](https://huggingface.co/Qwen/Qwen2.5-Coder-0.5B-Instruct-GGUF/tree/ebb2015119c907b064c512bf053e945850b5875f) and [1.5B revision](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF/tree/f86cb2c1fa58255f8052cc32aeede1b7482d4361).

```sh
llama-completion --version
python scripts/fetch_model.py
matterbench compare --task signal --environment threejs --model qwen-local --workflows direct,repair,structured --trials 3 --seed 91
```

The other studies have dedicated protocols for [editing](docs/EDIT_PILOT.md), [changing the guide](docs/GUIDE_PILOT.md) and [changing the model](docs/MODEL_PILOT.md). Use `python scripts/fetch_model.py qwen-1.5b` to add the second set of weights. The download script requires at least 5 GiB free before each download and 3 GiB above the file size. It never imports model repository code. The optional CLI executable and model weights are outside the environment lockfiles.

Generation and setup can take several minutes. Repeated sampling may diverge even with fixed seeds. No hosted calls are required. The script downloads the weights once, verifies SHA-256 and refuses low disk space. See [adapters](ADAPTERS.md) for controlled paid operation, a separate test tenant and the CLI inventory. Do not copy a paid or hosted command from an archive without checking authorization, prices and profile scope.

### Reproduce the source experiments

Review [storage and isolation](SECURITY.md), then install the optional worker as described below. The first two checks need no model. The third is a separate diagnostic that intentionally runs nine fixed, reviewed JavaScript files only in the offline worker. Use a new output directory. It never submits Lua, opens a hosted editor or invokes inference.

```sh
python scripts/check_worker.py
python scripts/check_syntax.py --release --log private/repeat-syntax.json
python scripts/controls_replay.py --out private/controls-replay
```

Read [the source evidence](docs/SOURCE_RESULTS.md) for the target-specific limits. To regenerate the original source use the [first study](docs/SOURCE_PILOT.md) and [guide comparison](docs/SOURCE_GUIDE_PILOT.md) commands in separate checkouts at `0d34ab8` and `a0cb1d2`. Both used the same worker built at `0d34ab8`. The supplemental [library test](docs/CONTROLS_REPLAY.md) uses the later worker at `7c612b9`. Capture the local image identifier and browser version. Platform builds and unpinned OS packages may differ. New executions should not be mixed into the historical examples.

## Blinded evaluation and playtests

A full checkout lets you create a visual ballot for two versions of the same archived town. This example compares the last two stages of the authored control. Substitute `exp-08f58e769998-001-t0001` and its matching archive for a model-built project. No model or hosted application is started.

```sh
form=$(matterbench blind exp-680a295754e2-001-t0004 --archive examples/exp-680a295754e2-001.zip --turns 9,10 --seed 41)
ballot=${form%/blind/index.html}
printf '%s\n' "$form"
```

The reviewer sees common camera views from each completed version and the requests through the later turn. Select a viewpoint to change both images, or select an image to enlarge it. Changing a view records its selection. It cannot establish how closely someone inspected it. The private key maps each side to the trial, turn and source hash. The importer checks capture hashes. A rejected edit with no render is ineligible. A consistent preference for the later version still requires a separate check that function survived.

For distinct trials, pass two or more IDs and omit `--turns`. Use `--archive` if all are in one reviewed archive, or leave it out to use your own private trials. The positive and negative controls are convenient interface checks. Their scripted differences make them unsuitable evidence of model preference.

```sh
form=$(matterbench blind "$positive" "$negative" --seed 41)
ballot=${form%/blind/index.html}
printf '%s\n' "$form"
```

Open the printed file. Only `blind/` belongs in a controlled review session. Keep `key.json` outside it. Each reviewer should choose a distinct opaque lowercase ID, compare both orders, and download the completed JSON file. Keep panelist identities and consent records separate. With a real response at `private/answer.json`, run the following.

```sh
matterbench votes "$ballot" private/answer.json
matterbench calibration "$ballot"
```

`analysis.json` shows per-position decisions, discordant reversals, within-pool Elo, dimension means and human–model agreement when both exist. To add a separately approved multimodal judge after configuring rates, images and consent, use `matterbench judge "$ballot" --model openai --models-file private/models.json --max-cost 1 --max-time 300 --allow-paid`. Then rerun calibration. The cap must cover the entire design. Nothing is sent by the blind form or calibration command.

A single independent human review uses `matterbench rate "$town" private/review.json`. Supply a JSON object with `grader`, `layer` and `scores`. For `visual` use exactly the task's rubric keys. For `player` use `ease of understanding`, `ease of interaction`, `enjoyment`, `desire to continue`, `desire to share` and `overall preference`. Values are integers from 1 to 5. For `functional` map only pending criterion IDs to objects with `status` (pass, fail or review) and a nonempty `evidence` description. Keep the original grader result immutable. The site exposes aggregate visual and player scores separately from objective grades.

## Produce a local submission

```sh
folder=$(matterbench export "$experiment")
matterbench verify "$folder"
matterbench verify "$folder.zip"
matterbench audit "$folder.zip"
python - "$folder.zip" <<'PY'
import hashlib, sys
with open(sys.argv[1], "rb") as f:
    print(hashlib.file_digest(f, "sha256").hexdigest())
PY
```

This creates a local submission folder and ZIP. Nothing is uploaded. Only controlled fixtures include media by default. After inspecting every file and image as described in [security](SECURITY.md), `matterbench export "$experiment" --reviewed` includes permitted media and text. To build a local preview with one reviewed experiment use `matterbench site --experiment "$experiment" --reviewed "$experiment"`. Repeat both flags as needed. All other experiments remain private when explicitly selecting records.

## Test a fresh checkout

To repeat the full contributor acceptance test from a Git clone, run `python scripts/cleanroom.py --release --log private/cleanroom.json`. This also verifies archived hashes, regenerates the data tables, checks for unexpected changes, builds the full gallery and plays controls. The harness clones the last commit and gives the child process an empty home, fresh caches and a small set of executable paths. It excludes the Virtual Matter, model, GitHub and coding agent CLIs. Allow a few gigabytes of free space. Only the initial package and browser downloads need network access.

```sh
ruff check matterbench scripts tests
ruff format --check matterbench scripts tests
pytest -q
python scripts/cleanroom.py --log private/cleanroom.json
```

The last command needs a Git checkout and tests the committed revision. It uses a fresh clone, disposable home, new Python environment, frozen installs, clean caches and Chromium. It checks the absence of provider keys, smoke result, screenshots, regrade, report, new task, site playback, submission checksums and independent ZIP audit. The temporary directory is discarded. The optional JSON log has no local paths. Ensure Linux browser system packages are installed first. A temporary home is a reproducibility check, not an operating-system sandbox. Host OS tools and process permissions still exist.

For restricted networks or space, `python scripts/cleanroom.py --reuse-browser --reuse-package-cache --log private/offline.json` reuses the installed browser and locked package caches in offline mode. It still performs fresh dependency installation and uses a new home and checkout. It cannot verify cold package availability. An incomplete cache causes a failure such as `ENOTCACHED`. Prepare dedicated caches while online in a fresh checkout with Python 3.12 available. Keep the same environment variables and browser installation for the offline test.

```sh
export NPM_CONFIG_CACHE="$PWD/.cache/npm" UV_CACHE_DIR="$PWD/.cache/uv"
export PLAYWRIGHT_BROWSERS_PATH="$PWD/.cache/browser"
npm ci --ignore-scripts --no-fund --no-audit
uv sync --frozen --python 3.12
.venv/bin/python -m playwright install --only-shell chromium
.venv/bin/python scripts/cleanroom.py --reuse-browser --reuse-package-cache --log private/offline.json
```

The cache can be discarded after testing. No clean-room command provisions an editor, assumes credentials or makes a public submission.

## Optional Docker path

Use a dedicated build host with adequate free storage in **both** the host and Docker data volumes. Read [storage precautions](SECURITY.md) first. Check out the code on the build host. The helper requires Python 3 and Docker.

```sh
python3 scripts/build_worker.py
docker run --rm --network none --shm-size=256m matterbench:0.1.0 doctor
docker run --rm --network none --shm-size=256m matterbench:0.1.0 run --suite smoke
matterbench run --task signal --environment threejs --track practical --model fixture
```

The first two container runs are ephemeral. The last command starts the restricted worker from the native runner and keeps evidence on the host. A positive practical rendering control should still need review because its mechanics have no trusted state probes. Docker uses Debian's Python 3.11 and disables Chromium's inner sandbox. Do not compare its timing with native macOS. Model servers, GPUs, service accounts, browser OS libraries and authenticated hosted services are outside the lockfiles. The CI definition exercises both native and Docker paths. A workflow file is not proof of a remote CI pass.
