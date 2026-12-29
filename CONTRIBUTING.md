# Contributing to MatterBench

The central comparison is the same creative problem under different development conditions. Evidence that contradicts the sponsor's expectations is useful. Competing adapters, stronger tests, reproducible failures and simpler onboarding are welcome.

## Edit the live website

For a copy-only PR use the [website instructions](website/README.md). The pages at [bench.virtualmatter.ai](https://bench.virtualmatter.ai/) are built from `website/bench/`. Target `main` and run `python3.12 -IB website/preview.py --check`. The deployment is separate. The original Phase 2 pages and their open PRs stay on the `research/phase-2-protocol` branch.

## Open a pull request from a fork

1. Read [AGENTS.md](AGENTS.md) and [SECURITY.md](SECURITY.md). Pick a small, testable issue. Use the research proposal form for a new adapter, task, grader or comparison. A reproducibility report is useful on its own, including when you get the same answer.
2. Fork MatterBench into your GitHub account. Clone your fork. In the clone, create a topic branch with `git switch -c improve-example`. Use your own execution resources. No collaborator invitation, production access, sponsor key or hosted editor is needed for the default workflow.
3. Keep the experiment or code change independent of website deployment. Never paste an agent transcript, a personal filesystem path, a provider token or a private URL. Retain the original failed run locally. Share a small synthetic reproducer or a reviewed summary.
4. Commit the focused change and run the checks below. Push the branch to your fork with `git push -u origin HEAD`. Open a pull request targeting `main` in the upstream repository. Include a human-readable summary, what the agent did, what you verified, limits and possible changes to earlier results.
5. A maintainer other than the author reviews the final change. Resolve comments and request another review after new code is pushed. Maintainers review workflow, dependency and grading changes before using them on any sensitive workload. Code review does not authorize inclusion of a result in the gallery.

## Changes to code or tasks

Start with the [quickstart](README.md) and [protocol](METHODOLOGY.md). Run from the repository root with the virtual environment active. Use a separate branch. Keep changes small enough for a reviewer to reproduce.

- **Task.** Follow [task authoring](TASKS.md). Keep a stable ID, version the specification and pin the suite. State the observable outcome, resource allowance, technical constraints and review-only cases. Declare ownership and provenance of any references.
- **Grader.** Add a positive example and an attractive or plausible counterexample. Exercise missing evidence, failures and alternative valid solutions. Measure behavior outside generated code. Keep unverified criteria pending. Explain how the probes might overfit the example.
- **Environment.** Follow the [adapter contract](ADAPTERS.md). Publish the starting template, documentation and permissions. Disclose features supplied by the platform and by the harness. Include credential-free tests, specific failure categories and disposal instructions.
- **Harness.** The [harness pages](https://bench.virtualmatter.ai/harness/) compare trials that differ only in the harness and its directions. Their records are [worlds.json](website/bench/data/worlds.json) and [context.json](website/bench/data/context.json), checked by [virtual_matter.py](matterbench/virtual_matter.py) and [model_trials.py](matterbench/model_trials.py) and shown by [native.py](website/bench/native.py) and [context_pages.py](website/bench/context_pages.py). To bring your own coding agent, start with [issue 2](https://github.com/AtomontageInc/matterbench/issues/2) and send an interface sketch first. Record its version, directions, tools, budget and every attempt.
- **Workflow or model.** Pin the model revision where possible, record rates and limits, add local canned transport tests and protect against duplicate billing. Never enable paid calls or world creation in general CI.

```sh
matterbench validate
ruff check matterbench scripts tests
ruff format --check matterbench scripts tests
pytest -q
matterbench run --suite smoke
matterbench site
python scripts/check_site.py site
```

After committing, run `python scripts/cleanroom.py` from a checkout. Include the revision, commands, actual results and outstanding limitations with the change. Document methodology changes and any discontinuity in historical comparisons.

## Result submission

1. Record a study design before running. State the primary comparison, matching factors, hypotheses, trial count, seed, exclusions and limitations. Use separate cohorts for fixture controls, model output and assisted work.
2. Save the dry-run plan, then run all allocated jobs. Record manual interventions and provenance. Retain every failed attempt. Never silently replace a failed job with a new one. Include all planned cells in the report.
3. Follow [the release checklist](SECURITY.md). Create a reviewed experiment ZIP using the [reproduction guide](REPRODUCIBILITY.md). Include the SHA-256 of the entire archive, exact commit and lockfiles, run command, reviewed task instructions, resource limits, hardware summary, conflicts of interest, known omissions and rights to the artifacts.
4. Have a second person verify the inventory, rerun supported probes in a separate checkout and inspect disagreements. A reviewer can withhold an artifact or flag irreproducibility without removing the outcome from the denominator.
5. Start with a **Reproduction report** issue containing the public experiment ID, exact command, conditions, counts, discrepancies and SHA-256. A restricted ZIP is a local deliverable. Arrange transfer with a maintainer after both sides have reviewed what is safe to share. For a curated result, use a separate evidence PR with a reviewed package, provenance, all allocated sessions, verification commands and an explanation of every change to generated tables. Never commit raw runs or private judging data.

## License

MatterBench uses the [Apache License 2.0](LICENSE). Under section 5 of that license, a contribution you submit is licensed on the same terms unless you clearly say otherwise. Submit only work you have the right to license. Name the source and license of anything you did not write.

[NOTICE](NOTICE) lists what the license leaves out. MatterFactory and MatterLibrary are [all rights reserved](matterfactory/LICENSE), so ask a maintainer before you work on them.

Do not submit private implementation details, internal prompts, customer assets or code of uncertain provenance. Virtual Matter engine code and descriptions of its unpublished internals do not belong in this repository. This applies to Atomontage staff too.
