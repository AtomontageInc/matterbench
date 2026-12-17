# MatterBench

**[Play the worlds](https://bench.virtualmatter.ai/)** · [What changed](phase2/STATUS.md) · [Phase 2](phase2/README.md) · [Agent guide](AGENTS.md) · [Research archive](examples/README.md) · [Contribute](CONTRIBUTING.md)

MatterBench tests how well a coding agent builds playable 3D worlds and preserves working features through later changes. [Compare the trials](https://bench.virtualmatter.ai/phase2/benchmarks/scene/) by model, harness, starting files and environment. Atomontage develops Virtual Matter and sponsors this comparison with Three.js.

Explore the [first registered towns](https://bench.virtualmatter.ai/phase2/results/e03/#stage-1). The agent built Bellwater E03 with editable voxels and Val Fiora with Three.js meshes. Both let the player walk across a bridge. The host covered Bellwater’s joystick after reset. These two trials cover one brief. The [Lighthouse calibration](https://bench.virtualmatter.ai/phase2/calibration/) and [earlier studies](https://bench.virtualmatter.ai/archive.html) are separate from the [18 planned creations](phase2/registration-voxel/PROTOCOL.md).

Every new brief requires touch and desktop controls. The [construction rules](phase2/registration-voxel/medium.py) require native editable voxels in Virtual Matter and editable 3D geometry in Three.js. Larkwater E01 and Bellwater E02 used polygon scenery under earlier rules. Their results stay separate. Try [Eider Light](https://play.virtualmatter.ai/p/matterbench-eider-light-touch-uirkj50t) or [Vesper Light](https://bench.virtualmatter.ai/generated/vesper-touch/). These player editions add touch after calibration. The [original evidence](phase2/README.md) remains available.

To improve the live website, [edit the wording](website/copy/home.toml) and [preview the pages](website/README.md). Run `python3 -I website/preview.py` and open [the local preview](http://127.0.0.1:8765/). Website PRs currently target `research/phase-2-protocol`.

## Five-minute quickstart

With Python 3.12 and a fresh Git clone, recheck the frozen registration, actual creator prompts, source archives, file hashes, beam speeds and 96 recorded stair probes offline. This command uses only the standard library and executes no generated code.

```sh
python3 -I phase2/verify.py
python3 -I phase2/audit_results.py --partial
python3 -I phase2/landmarks.py e03 --turn 1
```

To run an independent pair with your own accounts and compute, read the [Phase 2 guide](phase2/README.md).

## Run an authored local control

Use a fresh clone on macOS or Linux with Git, Node.js 22, npm, [uv](https://docs.astral.sh/uv/getting-started/installation/) and Python 3.12. Run from the repository root. This control uses your machine and public dependencies. No credentials, models, Docker or Atomontage software are needed.

```sh
npm ci --ignore-scripts
uv sync --frozen --python 3.12
source .venv/bin/activate
python -m playwright install --only-shell chromium
matterbench doctor
matterbench validate
matterbench run --suite smoke
matterbench site
```

On Linux, if missing system libraries prevent launch, install Chromium’s dependencies with `python -m playwright install-deps chromium` on a machine you administer. If Chromium reports `No usable sandbox!`, use a host that supports sandboxed Chromium or a macOS runner like the one used for continuous integration. Keep the browser sandbox enabled.

Expect **3/3** on the authored Signal Rock control. Open `site/index.html` and choose **Play world**. Tap W twice, press E to switch the light, then press E again. For a known failure, run `matterbench run --task signal --model fixture-static`. Only walking should pass. Both runs write a private report under `runs/`.

## Recheck a published experiment

A Git clone includes the reviewed evidence. If you started from the [smaller source ZIP](https://bench.virtualmatter.ai/repository.zip), run `python scripts/fetch_examples.py` to fetch the pinned archives first.

```sh
python scripts/fetch_examples.py --check
matterbench verify examples/exp-9e403da8046d-001.zip
matterbench audit examples/exp-9e403da8046d-001.zip
matterbench site --examples --out site-examples
python -m http.server 8040 --bind 127.0.0.1 --directory site-examples
```

Open [the local gallery](http://127.0.0.1:8040/). The audit replays supported observations without calling a model. See [reproduction instructions](REPRODUCIBILITY.md) for a fresh checkout test, exact sampling packages, model setup, isolation and result submission.

## Extend the benchmark

- **Start a change** with [AGENTS.md](AGENTS.md), the [architecture](ARCHITECTURE.md), [task example](TASKS.md), [adapter contracts](ADAPTERS.md) and [contribution guide](CONTRIBUTING.md).
- **Check a claim** against the [evaluation protocol](METHODOLOGY.md), [data dictionary](examples/COLUMNS.md), [verification record](docs/VERIFICATION.md), [security boundaries](SECURITY.md) and [dependency notices](THIRD_PARTY.md).
- **Choose a research question** from the [experiment queue](docs/BACKLOG.md) or [Virtual Matter findings](FINDINGS.md). Use your own execution resources. Keep all credentials and deployment access outside contributions.
