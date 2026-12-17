Site review — all pages of https://bench.virtualmatter.ai/
Date: 2026-12-17
Method: fetched each page listed below with curl on 2026-12-17 and compared it
with the clone matterbench/ (HEAD 6c0b231). Every page shares the same top nav:
"Worlds | Tasks | Protocol | Archive | bench@atomontage.com | GitHub".

Main pages

1. https://bench.virtualmatter.ai/ (home)
- Purpose: headline asks "How much does the development environment matter
  when AI builds interactive 3D worlds?" and lede narrates one pair. Purpose is
  not telegraphed; the benchmark question only appears at the bottom under
  "What the experiment measures".
- Wording defects: vague prose ("We climbed both new lighthouses.", "The
  language, tooling, libraries, hosting and runtime change together."), no
  section purpose lines.
- Missing axes: no model vs harness filter, no context size (32k/64k/128k),
  no object count (64 objects), no source size (~2 KB Lua), no scaffold mode
  (coldstart vs run-from-scaffold), no Elo, no graphs.
- Separation: one page mixes scored pairs, calibration, excluded early trials,
  method, and archive.
- Citations: live URL above; clone matterbench/matterbench/web/index.html
  line 8 (meta description) and line 30 (nav).

2. https://bench.virtualmatter.ai/phase2/tasks/
- Purpose: "Benchmark prompts" lists 7 tasks, 16 requests, shared prompt rules.
- Defects: no purpose line for what the task list is used for; the same page
  carries "Included in every prompt" prose without a section heading that says
  it applies to all tasks.
- Missing: no per-task model/harness/context/scaffold metadata.
- Citation: live URL above; task files in clone matterbench/tasks/.

3. https://bench.virtualmatter.ai/phase2/voxel/
- Purpose: "Native construction protocol · Registration 03 · How we verify
  voxel construction".
- Defects: narrative actor "Two earlier agents drew polygon towns"; table
  mixes diagnostic probes and current results without a purpose line per
  section.
- Missing: no link to the 64-object / 2 KB Lua small-object task, no graph.
- Citation: live URL above; clone docs/PILOT_RESULTS.md line 81 (beacon probe).

4. https://bench.virtualmatter.ai/phase2/protocol/
- Purpose: "Phase 2 protocol · Registration 01 · How we compare the two
  environments".
- Defects: states what changed between registrations, not what a reader should
  conclude; no telegraphing of what is measured, how, and for what.
- Citation: live URL above; clone matterbench/METHODOLOGY.md line 3.

5. https://bench.virtualmatter.ai/phase2/mobile/
- Purpose: "Mobile and desktop protocol · Registration 02 · How we compare
  the two environments".
- Defects: same as protocol page; mixes touch requirement history with current
  rules.
- Citation: live URL above.

6. https://bench.virtualmatter.ai/phase2/calibration/
- Purpose: "The Lighthouse calibration · Phase 2 / 001 / Calibration C01".
- Defects: poetic heading "From the pier to the lantern"; purpose ("excluded
  from scoring") appears only mid-page; narrative opener "We followed each
  route to the balcony...".
- Citation: live URL above; clone docs/VERIFICATION.md line 98 (calibration
  browser check).

7. https://bench.virtualmatter.ai/phase2/results/e01/
- Purpose: "The Evolving World · Pair E01".
- Defects: calls E01 a "Pair" although the homepage says E01 is excluded early
  trials; no purpose line distinguishing it from scored results.
- Citation: live URL above; live homepage section "The Evolving World · early
  trials".

8. https://bench.virtualmatter.ai/phase2/results/e02/
- Purpose: "The Evolving World · Pair E02".
- Defects: same as E01; mixes phone tests and scene checks with no tab.
- Citation: live URL above.

9. https://bench.virtualmatter.ai/phase2/results/e03/
- Purpose: "The Evolving World · Pair E03".
- Defects: 10 requests, phone tests, voxel checks and two-player tests on one
  page; names "GPT-6.3 Astra · high reasoning" and "Two independent Codex
  sessions" but never labels model vs harness.
- Missing: context size, object count, source size, scaffold mode, Elo, graphs.
- Citation: live URL above.

10. https://bench.virtualmatter.ai/phase2/review/e03/
- Purpose: "Compare two revisions · Independent review".
- Defects: asks "Which version has better visual quality and atmosphere?"
  without stating how the vote feeds Elo or where results are shown.
- Citation: live URL above; clone METHODOLOGY.md line 84 (Elo formula).

11. https://bench.virtualmatter.ai/archive.html and /archive
- Purpose: "Research archive · Earlier studies".
- Defects: without JavaScript the page shows only nav and "Read the results
  without scripts. The interactive gallery and Three.js players require
  JavaScript." — no archive contents or purpose line.
- Citation: live URLs above; clone matterbench/matterbench/web/index.html
  line 35 (noscript text).

12. https://bench.virtualmatter.ai/pilots/index.html
- Purpose: "What the first trials revealed · Pilot studies · December 2026".
- Defects: states "46 local model trials with two sizes of Qwen2.5-Coder" but
  does not state what the reader should compare or the measured result in the
  first line.
- Citation: live URL above.

13. https://bench.virtualmatter.ai/guides/index.html
- Purpose: "Handbook".
- Defects: lists guide titles ("Findings", "Method") without a purpose line
  per group.
- Citation: live URL above; clone docs/ folder.

14. https://bench.virtualmatter.ai/downloads/report.html
- Purpose: "Experiment index · 65 recorded trials across 15 experiments".
- Defects: this page has the clearest purpose line on the site; the homepage
  does not reuse it.
- Citation: live URL above.

15. https://bench.virtualmatter.ai/farm/watch.html
- Purpose: "Two meals in one visit · Litterbox Two · Authored reference".
- Defects: heading is narrative; says "It earns no model credit" without
  stating what is measured.
- Citation: live URL above.

Generated playable builds (23 pages, all under /generated/)
- https://bench.virtualmatter.ai/generated/e01-01/ ... e03-10/ (18 pages)
- https://bench.virtualmatter.ai/generated/vesper-light/ and vesper-touch/
- Purpose: run one generated world in the browser. They have no purpose line
  or back-link label explaining which benchmark row they belong to.
- Citation: links from live https://bench.virtualmatter.ai/phase2/results/ pages.

Cross-cutting defects
- Nav "Worlds | Tasks | Protocol | Archive" names no benchmark type; there is
  no tab for one-shot small object, iterated small object, iterated scene,
  photo matching, or diff/instruction following.
- Every page lacks a "what is measured / how / for what" block.
- Calibration, excluded trials and scored results share pages and tables.
- No graph on any page; Elo is defined in clone METHODOLOGY.md line 84 only.
- The clone site source (matterbench/matterbench/web/index.html line 30) has
  nav "Overview | Study | Tasks | Trials | Timeline | Method | Reproduce" —
  still 1 "Trials" list for all benchmark types.
