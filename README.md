# MatterBench

[Live comparisons](https://bench.virtualmatter.ai/) · [Method](https://bench.virtualmatter.ai/method/) · [Download data](https://bench.virtualmatter.ai/matterbench-data.zip) · [Website guide](website/README.md)

MatterBench tests how coding agents build playable worlds in **Virtual Matter**. The physical scene and moving parts must use native editable voxels. We check the construction source and what the engine actually built, then measure play separately.

| Comparison | Evidence |
| --- | --- |
| [Models](https://bench.virtualmatter.ai/model/) | GPT-6.3 Astra, Claude [Opus 5.6, Sonnet 5.6](https://bench.virtualmatter.ai/model/?pair=opus-sonnet) and [Fable 5.2](https://bench.virtualmatter.ai/model/?pair=sonnet-fable) in Claude Code, and [NemoChonk-Nano](https://bench.virtualmatter.ai/model/?pair=astra-nemo). Hosting regions, tools and some server versions differ. The records retain the local Qwen3 4B trials and Fable’s initial quota stop. |
| [Harnesses](https://bench.virtualmatter.ai/harness/) | Capture timing on two briefs. [NemoChonk at 24K and 128K](https://bench.virtualmatter.ai/harness/context/) on three briefs, with tool calls, time limits and final editor views. |
| [Platforms](https://bench.virtualmatter.ai/platform/) | GPT-6.3 Astra builds Lighthouse and Fishing Village on iterations 79 and 80. A [separate probe](https://bench.virtualmatter.ai/platform/tools/) compares the available voxel tools. |
| [Effort](https://bench.virtualmatter.ai/effort/) | Astra at medium and high effort on [Lighthouse](https://bench.virtualmatter.ai/effort/) and [Fishing Village](https://bench.virtualmatter.ai/effort/village/), both on Virtual Matter 80.0.21965. Both medium sessions stopped about four minutes early. We tested the saved builds. |
| [Instructions](https://bench.virtualmatter.ai/instructions/) | Project guides and indexed guide access, paired on Lighthouse and Fishing Village. |

The [results](docs/COMPARISON_RESULTS.md) retain a timeout, partial phone controls and the [unverified door knocker](https://bench.virtualmatter.ai/knocker/). The [tester controls](https://bench.virtualmatter.ai/controls/) are hand-built. Atomontage develops Virtual Matter and sponsors this work.

## Make a playable object

[MatterFactory](docs/MATTERFACTORY.md) uses the local benchmark records to guide a private collection of interactive Virtual Matter assets. Browse published props and their history in [MatterLibrary](https://library.virtualmatter.ai/). Run `matterfactory serve --open` in the project environment, or open [MatterFactory.command](MatterFactory.command) on macOS. You can draw, review and export Lua recipes with no model. Hosted design and native Studio testing are separate opt-ins. Factory editions stay outside the benchmark data.

## Verify the native release

Run these commands from a trusted checkout with Python 3.12. They use the standard library and need no account, editor, weights or model quota.

```sh
python3.12 -IB matterbench/virtual_matter.py --media
python3.12 -IB matterbench/model_trials.py --media
python3.12 -IB matterbench/hinge.py --media
python3.12 -IB scripts/record_virtual_matter.py
python3.12 -IB scripts/record_model_trials.py
python3.12 -IB website/preview.py --check
python3.12 -IB scripts/verify_site_release.py
python3.12 -IB website/preview.py
```

Open [the preview](http://127.0.0.1:8765/). The pictures and motion recordings are local. Play opens a separate hosted Virtual Matter project which can change after the trial.

## Work on the system

With Git, uv and Python 3.12 installed, use the commands below. The first dependency and browser downloads need network access.

```sh
uv sync --frozen --python 3.12
source .venv/bin/activate
python -m playwright install --only-shell chromium
matterbench validate
matterbench comparisons --media
matterbench model-trials --media
matterbench iterations
matterbench hinge --media
matterbench run --task signal --iteration 80 --dry-run
matterbench site --out site
python -IB scripts/check_comparisons.py --all-pages
```

A run plan selects one exact Virtual Matter release and engine revision. The test service must supply that revision. Live editors and model quota require separate authorization. A successful syntax or inventory check alone cannot certify native construction. See the [contributor guide](AGENTS.md), [reproduction notes](REPRODUCIBILITY.md) and [publication checks](website/README.md).

For local inference, [run Qwen on Signal Rock](REPRODUCIBILITY.md#check-local-inference). The command `matterbench model-trials --media` verifies saved attempts without calling a model. Run `python -IB scripts/check_project_loop.py` to see where the earlier Qwen and NemoChonk sessions stopped.

## Research history

The [Phase 2 records](phase2/README.md) retain their original conditions, including earlier comparisons with other environments. The guide and harness comparisons use six Virtual Matter builds. Platforms reuses L02 and V03 from that group and the two Astra builds from the new [model study](website/bench/data/models.json). The original door-knocker trial remains the Astra reference. Run `python3.12 -IB phase2/verify.py` to check frozen material offline. The earlier [experiments](examples/README.md) and [sampling packages](docs/sampling-packages.json) remain historical evidence. Commit `0206211` preserves the superseded scene study and its former website.

## License

The benchmark is available under the [Apache License 2.0](LICENSE). MatterFactory and MatterLibrary are [all rights reserved](matterfactory/LICENSE). The Virtual Matter engine, the names and the logos are not licensed here. See [NOTICE](NOTICE) and [third-party components](THIRD_PARTY.md).
