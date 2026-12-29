# Reviewed experiment records

This historical gallery runs locally with `matterbench site --examples`. The [live comparisons](https://bench.virtualmatter.ai/) use a separate study. A full checkout contains 15 pilot archives and 14 later field archives. The pilot replay covers the 65 earlier trials. The 145 field trials retain their original measurements. Their before-and-after checks are absent from this edition. The full tables distinguish model responses from authored controls and include errors and blocked trials.

Use `python scripts/fetch_examples.py --check` to verify local copies. Run `python scripts/fetch_examples.py --pilots` to restore the 15 pilot packages from the pinned public revision. The original browser code for the [authored control evidence](../docs/probe-controls.json) is preserved as inert text in `docs/history/probe-browser.py.txt`. The active runner also supports separate browser replays.

[Static experiment report](report.html) · [Trial table](trials.csv) · [Checks by turn](checks.csv) · [Individual model calls](calls.csv) · [Grouped metrics](summary.json) · [Edit batches](edits.csv) · [Incoming tests](transitions.json) · [SHA-256 inventory](SHA256SUMS) · [Observed findings](../EXECUTIVE_SUMMARY.md)

[Read the data dictionary](COLUMNS.md) for units, identifiers, denominators and missing values. The [archive recheck](../docs/ARCHIVE_RECHECK.md) describes the coverage of the historical replays and all 28 parser observations.

## Pilot inventory

| Experiment | Count | What it contains |
|---|---:|---|
| [First smoke matrix](exp-d368c7a6116f-001.zip) | 4 | Development build before the first commit. A positive control, a negative control, an unavailable new editor and an unsupported negative Lua fixture. |
| [First starter run](exp-1954cd23e15e-001.zip) | 5 | Controlled Three.js, starter 1.0.0, ten evolving snapshots. |
| [Model setup pilot](exp-bbb8c6cda474-001.zip) | 1 | Uncommitted development revision, seed 41. Grammar-constrained model output. Exclude from the matched-seed study. |
| [Three model workflows](exp-9e403da8046d-001.zip) | 9 | Qwen2.5-Coder 0.5B Instruct on Signal Rock. Direct, repair and structured workflows at seeds 91–93. |
| [Expanded starter run](exp-680a295754e2-001.zip) | 5 | Controlled Three.js, starter 1.1.0. Adds checks for the river crossings and underground routes. |
| [Environment smoke](exp-2fcb00ffcabf-001.zip) | 2 | Explicitly blocked Virtual Matter run plus executable Three.js control. No head-to-head inference. |
| [Negative control and scripted repair](exp-db78394e4f0f-001.zip) | 2 | One missed light, one preserved first failure followed by a scripted correction. |
| [Practical module](exp-7f8dcd112ba9-001.zip) | 1 | Linux ARM64 worker, authored JavaScript. Runtime and rendering succeeded. Three behavioral checks require review. |
| [Editing setup](exp-2939462d9b64-001.zip) | 3 | Signal Rock at seeds 191–193. Three copies of the wall and lamp example. |
| [Ten-turn model sessions](exp-08f58e769998-001.zip) | 3 | Qwen2.5-Coder 0.5B editing the town with seeds 201–203. All 30 batches, including two rejected changes. |
| [Guide comparison](exp-52b1f209e5de-001.zip) | 6 | Three paired seeds. Baseline repeats the editing setup. The alternate guide omits one clause. |
| [Paired source preparation](exp-6fe88aefa036-001.zip) | 6 | Matched Lua and JavaScript outputs. Syntax checks for both, browser diagnostics for JavaScript only. |
| [Lua lifecycle guide](exp-566dde7edbc3-001.zip) | 6 | Three more pairs, original versus explicit callback instructions. No editor or Lua execution. |
| [JavaScript core guide](exp-2caecb3b10a1-001.zip) | 6 | Three more pairs, original versus explicit import restrictions. All six missed the add-on contract. |
| [Model comparison](exp-0371efbf03a4-001.zip) | 6 | Qwen2.5-Coder 0.5B and 1.5B with a common no-example guide and new seeds 301–303. |

Run these commands from the repository root with dependencies installed.

```sh
matterbench site --examples
python scripts/check_site.py site
matterbench verify examples/exp-9e403da8046d-001.zip
matterbench audit examples/exp-9e403da8046d-001.zip
python scripts/example_report.py
```

Open `site/index.html`. The last command rebuilds this directory's trial and edit tables, summary, HTML report and checksum list directly from the archives. The [45 recorded transitions](transitions.json) come from local browser replay at `008523d`. The [case notes](studies.json) are editorial summaries of those data. Read the [detailed results](../docs/PILOT_RESULTS.md) for limitations and study protocols. The checksums are for the archive bytes. A new measurement is a new allocation and will have different times and evidence. The two early dirty builds remain useful for inspection but lack an exact committed generation snapshot. Unavailable fields are blank in the CSV. Fixture zero inference means no model was invoked. Local model cost is unknown. Replays always use the selected checkout's renderer and grader. Refer to the [reproduction guide](../REPRODUCIBILITY.md) for precise limits.

The [source checks](../docs/source-audits.json) separately match system instructions, user requests, model answers, parser versions and outcomes across the 18 practical model files. The [camera control replay](../docs/CONTROLS_REPLAY.md) uses the original nine JavaScript files unchanged. Its 27 observations are dependent checks and do not increase the trial count.
