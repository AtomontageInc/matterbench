# Edit the MatterBench website

Read [GUIDELINES.md](GUIDELINES.md) first: it states why the site exists, the communication and unit rules, the layout order and the architecture principles.

[Live site](https://bench.virtualmatter.ai/) · [Homepage text](copy/home.toml) · [Current findings](copy/findings.toml) · [Comparison pages](copy/comparison.toml) · [All text files](copy/)

## Preview in one command

Use Python 3.11 or newer from the root of a trusted clone. No package install, account, model, editor or deployment credentials are needed.

```sh
python3 -I website/preview.py
```

Open [127.0.0.1:8765](http://127.0.0.1:8765/). Restart the command after saving changes. Stop with Ctrl-C. Set `--port 8766` if necessary. Use `--offline` to avoid requests for additional media. The opening overviews and Lighthouse calibration images are included. In normal mode extra images come from the public site through curl and their SHA-256 digests must match the study. Play buttons, downloads and the earlier archive can take you to the live site. The preview never serves your working directory.

## Propose a wording change

1. Fork [AtomontageInc/matterbench](https://github.com/AtomontageInc/matterbench/fork). If your fork has only `main`, use the commands below to start from the version with the live pages.
2. Open [copy/home.toml](copy/home.toml) or another file in [copy](copy/). Change the plain text inside quotes, keeping keys and any `{placeholders}`. No HTML is needed. The files are grouped by page. [findings.toml](copy/findings.toml) holds the short summary that changes as new trials arrive.
3. Check the preview at a desktop width and a phone width. Run `python3 -I website/preview.py --check`. Commit only the files you intended to edit.
4. Push your branch to your fork. Open a PR into **AtomontageInc/matterbench** with base **research/phase-2-protocol**. Include the affected pages, your reason for the change and any factual questions. Small commits by topic let a reviewer take only the approved edits.

```sh
git clone https://github.com/YOUR-USERNAME/matterbench.git
cd matterbench
git remote add upstream https://github.com/AtomontageInc/matterbench.git
git fetch upstream research/phase-2-protocol
git switch -c improve-wording FETCH_HEAD
python3 -I website/preview.py --check
```

After editing, previewing and checking the diff, a homepage-only change can be submitted with these commands.

```sh
git add website/copy/home.toml
git diff --cached --check
git diff --cached
git commit -m "Clarify the homepage introduction"
git push -u origin improve-wording
```

## What counts as an editorial change

Keep the sponsor disclosure, sample sizes, negative findings, limitations and the distinction between the calibration, earlier trials and scored results. Preserve the difference between a browser test and physical hardware. If a number, original prompt, handoff, grading observation or research conclusion seems wrong, point to the evidence in the PR and request a correction. Leave archived experiment files unchanged.

- [Navigation](copy/navigation.toml), [calibration](copy/calibration.toml), [voxel methodology](copy/voxel.toml), [task introduction](copy/tasks.toml), [earlier mobile study](copy/mobile.toml) and [keyboard study](copy/protocol.toml) contain page-specific text.
- [pages.py](pages.py) reads the [public records](../phase2/results/) to render the homepage, scores, saved states, evidence and retention grid. [Templates](templates/) retain the fixed layout, links, protocol excerpts and original questions. [Static files](static/) provide the presentation and interactions. [Public Sans](static/OFL.txt) is bundled for local preview.
- [The original gallery](../matterbench/web/) has its own build, described in the [agent guide](../AGENTS.md). Use `matterbench site --examples` for that research archive.

## Review and publication

A fork, preview, PR or merge does not deploy. A separate maintainer reviews the wording and verifies any changed claims. A publisher can take an approved PR or select individual edits on a trusted branch. Compare the rendered output before publishing. Keep provider accounts, deployment tools and secrets out of forks and review jobs. Never run unreviewed PR code with deployment access.

`python3 -I website/preview.py --output build/research-pages` writes the same presentation files used by the publisher to a **new** directory. This is the site layer, including the HTML, styles, scripts, symbol, font and computed overview. Signed-off evidence, generated games, archive data and hosting configuration are separate. See [Phase 2](../phase2/README.md) to fetch and verify a full pair.

## Benchmark pages

The [five family descriptions](copy/families.toml) supply each page's purpose, test and decision. The [chart builder](benchmarks.py) consumes [trial data](../phase2/FAMILIES.md) from the recorded results. Check the same pages offline with the preview command. Change a filter, clear it and try the reverse-order review. Keep test ballots out of the public record. The original release, stage links, proofs, calibration and playable worlds remain available.
