# MatterBench

**[Play the gallery](https://bench.virtualmatter.ai/)** · [Findings](EXECUTIVE_SUMMARY.md) · [Trial records](examples/README.md) · [Agent guide](AGENTS.md) · [Contribute](CONTRIBUTING.md)

Can a coding agent build a playable 3D world and keep it working through ten changes? MatterBench records the prompt, generated work, execution trace and evidence for each requirement. Try [Litterbox Two](https://bench.virtualmatter.ai/#farm) or inspect the [published trials](https://bench.virtualmatter.ai/#explore).

Atomontage, the developer of Virtual Matter, sponsors this benchmark. Three.js runs locally. The released Virtual Matter model trials check Lua source offline. Hosted gameplay and comparative platform performance remain unverified. Authored controls, model output and reviewer interventions are labeled separately.

## Five-minute quickstart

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
