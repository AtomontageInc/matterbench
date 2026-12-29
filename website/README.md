# MatterBench website

[Live site](https://bench.virtualmatter.ai/) · [Results and limitations](../docs/COMPARISON_RESULTS.md) · [Data](https://bench.virtualmatter.ai/matterbench-data.zip) · [Site guidelines](GUIDELINES.md)

Read [GUIDELINES.md](GUIDELINES.md) first: it states why the site exists, the communication and unit rules, the layout order and the architecture principles. Its references to `pages.py` and `benchmarks.py` concern the historical pages.

## Preview and edit

From the repository root, use Python 3.12. The default preview builds the full site offline. It binds only to localhost and never serves a directory listing. The public Play links open Virtual Matter projects on a separate host.

```sh
python3.12 -IB website/preview.py --check
python3.12 -IB website/preview.py
```

Open [the preview](http://127.0.0.1:8765/). Use `--port 8766` for another port. Restart the preview after editing.

- [Short labels and explanations](bench/copy.toml), [header and footer](bench/base.html), [method](bench/method.html) and [styles](bench/bench.css) control the presentation.
- MatterBench and [MatterLibrary](https://library.virtualmatter.ai/) ship the same [header stylesheet](../matterbench/web/site-header.css) and the two marks from `matterbench/web/`. Changes to the shared header need fresh exports of both sites. Each site loads its own copy of the assets.
- [Model pages](bench/model_pages.py) show five attempts per brief. Select any pair to enlarge both views and compare their checks. Links such as [Sonnet and Fable](https://bench.virtualmatter.ai/model/?pair=sonnet-fable) reopen a selected pair. The [Fable follow-up](bench/data/fable.json) retains a link to the original quota stop. NemoChonk-Nano replaces Qwen on the comparison cards. Both sets of observations remain in the download. The home page opens Models on Lighthouse. [Native pages](bench/native.py) render the harness, platform, effort and instruction tabs. [Ring plots](bench/native_plot.py) use the first measured depth grid for each release.
- [Cinder Rock’s hosted guest](bench/data/sonnet-lighthouse-visits.csv) supplies Sonnet’s Lighthouse score and player views. The host resumed on a newer patch with six active starter objects. Check [the displayed camera](bench/data/sonnet-lighthouse-cameras.csv) alongside the input log. The [local Studio replay](bench/data/cinder-replay.json) remains separate and unscored. The model checker verifies both.
- [Farm, prop interior and catalogue pages](bench/showcase_pages.py) sit under Models. Their scores come from [showcase.py](../matterbench/showcase.py), which recounts [farm.json](bench/data/farm.json) and both judging orders in [cutaway.json](bench/data/cutaway.json). The [catalogue](bench/data/props.json) shows designs and has no scores. The Astra farm ran a day after the other two, in Codex CLI.
- [Hinge pages](bench/render.py) display the separate creator trial and authored controls. [Interactions](bench/compare.js) keep paired views synchronized, allow zoom, filter tool rows and play the original recordings.
- [Build](bench/build.py) selects data by reviewed identifiers and checksums. Only pinned branding, reviewed assets, static pages and the evidence package enter the output. The deployment has no dependency on another 3D renderer.
- [Historical templates](pages.py) are available through the independent local archive option `--phase2`. Keep this separate from production.

## Check the records

```sh
python3.12 -IB matterbench/virtual_matter.py --media
python3.12 -IB matterbench/model_trials.py --media
python3.12 -IB matterbench/hinge.py --media
python3.12 -IB matterbench/showcase.py --media
python3.12 -IB scripts/record_virtual_matter.py
python3.12 -IB scripts/record_model_trials.py
python3.12 -IB scripts/verify_site_release.py
```

The [world verifier](../matterbench/virtual_matter.py) checks brief hashes, settings, timed-out sessions, project meshes, occupied editable volumes, world-space samples, camera waits and the recorded scores. The [hinge verifier](../matterbench/hinge.py) checks the original and moving bodies, unscored playback, recorded controls and nine tick traces. The [tool measurements](bench/data/iterations.json) include two independent sessions on each engine. Their [Lua probes](../scripts/iteration_tools/) go into the download as plain text.

The [model verifier](../matterbench/model_trials.py) checks the original briefs, project inputs, server versions and measurements for each model, including the three [NemoChonk attempts](bench/data/nemo.json). The separate [effort comparison](bench/data/effort.json) adds two interrupted medium sessions and refers to the high results in models.json by ID. The medium scores cover the builds saved before interruption. In-game overview and arrival are settled guest views. The editor view uses the creator’s saved pose. The first capture can show the untouched starter scene. Keep missing builds and failed tests visible. Never supply another project's media in their place.

The [context comparison](bench/context_pages.py) pairs each original 24K run with a fresh 128K attempt in [context.json](bench/data/context.json). Keep both conditions and all three briefs. Each cell represents one reply. Replies at the output limit, tool errors and unfinished requests count separately. The verifier reads the action tables and checks the actual editor probes against the starter and the proposed landmark positions.

A normal preview needs only the repository. Maintainers with the original private inputs can repeat the deeper source and runtime checks using these read-only commands. Supply local paths to the research archive, the engine checkout, the saved tests and the isolated hinge lab.

```sh
python3.12 -IB scripts/record_virtual_matter.py --archives "$ARCHIVE" --sdk "$SDK"
python3.12 -IB scripts/record_iteration_tools.py --records "$PROBES" --sdk "$SDK"
python3.12 -IB scripts/record_native_hinges.py --lab "$LAB"
python3.12 -IB scripts/record_model_trials.py --lab "$MODEL_LAB" --effort-lab "$EFFORT_LAB"
python3.12 -IB scripts/record_nemo.py --lab "$NEMO_LAB"
python3.12 -IB scripts/record_showcase.py --farm "$FARM_LAB"
python3.12 -IB scripts/record_showcase.py --cutaway "$CUTAWAY_LAB" --catalogue "$CATALOGUE"
python3.12 -IB scripts/record_showcase.py --catalogue "$CATALOGUE" --props "$PROPS_LAB"
python3.12 -IB scripts/record_context.py --narrow "$NEMO_LAB" --lab "$WIDE_LAB"
```

The [hinge extraction](bench/extract.py) and [input review](bench/clients.py) keep creator data separate from controls. Inspect new input, code, observations and rights before preparing another cohort. Retain the original results and publish a new condition if the method changes. Only independent, comparable runs can support a new pair.

## Release verification

Export into a new directory. The loopback check validates the exact files, downloaded checkers, security headers, retired paths and video byte ranges. With the Python environment activated, use Playwright to inspect the site at several widths. These are website tests.

```sh
python3.12 -IB website/preview.py --output private/release-review/dist
python3.12 -IB scripts/verify_site_release.py --folder private/release-review/dist
python -IB scripts/check_comparisons.py --all-pages
```

Only publish the fresh export. Never overlay a previous site or expose a research checkout. The domain host needs the strict 404 handler, content headers and partial responses for each recording. Deployment configuration stays local. These checks do not publish anything.

```sh
python3.12 -IB scripts/verify_site_release.py --folder private/release-review/dist --live
python -IB scripts/check_comparisons.py --live --all-pages
```

[Release metadata](https://bench.virtualmatter.ai/release.json) identifies the [hashed inventory](https://bench.virtualmatter.ai/checksums.txt). Both files come from the same origin. Match the hashes against an independently trusted checkout.
