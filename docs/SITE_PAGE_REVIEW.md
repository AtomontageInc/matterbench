Site review — all pages of https://bench.virtualmatter.ai/
Date: 2026-12-17
Method: crawled every internal HTML link from https://bench.virtualmatter.ai/ with curl on 2026-12-17 (81 HTML pages returned 200); compared with clone matterbench/ at base commit e434317 and branch origin/research/phase-2-protocol (the source of the live /phase2/ pages).
Top nav on every Phase 2 page has 4 links: "Worlds | Tasks | Protocol | Archive" (website/copy/navigation.toml lines 3-9; website/pages.py line 96). The email address and GitHub link sit outside the <nav>.

## Cross-cutting defects
- Purpose not telegraphed: the home page headline is a question (website/copy/home.toml line 4) and the benchmark question appears only at the bottom; no page or section starts with a "what / how / for what" line.
- Benchmark types not separated: the home page mixes scored pairs, calibration, excluded early trials, method and archive. No tab exists for one-shot small object, iterated small object, iterated scene, photo matching, or diff/instruction following.
- Missing axes and data: no model vs harness field (pi, Claude Code, raw Python baseline, DeepSeek harness), no context size (32k, 64k, 128k), no object count (64 objects per model), no source size (~2 KB Lua), no scaffold mode (coldstart vs run-from-scaffold), no Elo rank, no graphs. Clone examples/trials.csv line 1 has no such columns; models.json lines 13-17 have max_input null and no context sizes.
- Calibration, excluded trials and scored results share pages and tables.
- Wording: vague narrative prose; see ai-boilerplate-language-report.txt section 5.
- /phase2/results/l01/ and /phase2/results/v01/ exist and are linked from the home page and results pages; they are scored pairs under website/pages.py line 830 (ORDER = e03, l01, v01, ...). /phase2/results/l01/ is "The Lighthouse · Pair L01"; /phase2/results/v01/ is "The Fishing Village · Pair V01".
- Generated builds: 22 pages (e01-01..04, e02-01..04, e03-01..10, l01-01, v01-01, vesper-light, vesper-touch). Each has no purpose line and no back-link label naming its benchmark row.
- Handbook pages: /guides/*.html (33 pages) plus /guides/ (index). The .html URLs redirect (307) to extensionless /guides/<name>; the 404 links /adapters.html etc. do not exist.

## Per-page findings (main pages)
- / (home): purpose only at bottom; mixes all sections; wording defects at website/copy/home.toml lines 16, 26, 32; missing axes listed above.
- /phase2/tasks/: purpose "Benchmark prompts" (website/copy/tasks.toml lines 3-9); no per-task metadata; no section purpose line.
- /phase2/voxel/: purpose "How we verify voxel construction" (website/copy/voxel.toml lines 3-9); narrative actor "Two earlier agents" at line 9; no link to 64-object small-object task.
- /phase2/protocol/: purpose "How we compare the two environments" (website/copy/protocol.toml lines 3-9); states registration history, not what is measured/how/for what.
- /phase2/mobile/: same as protocol (website/copy/mobile.toml lines 3-9); mixes touch history with current rules.
- /phase2/calibration/: title "From the pier to the lantern" (website/copy/calibration.toml line 7); purpose ("excluded from scoring") only at line 9; narrative opener at line 9.
- /phase2/results/e01/: "Pair E01" (excluded early trials); no purpose line; mixed checks.
- /phase2/results/e02/: "Pair E02"; same defects.
- /phase2/results/e03/: "Pair E03"; 10 requests, phone tests, voxel checks and two-player tests on one page; names "GPT-6.3 Astra" and "Codex sessions" without model/harness labels.
- /phase2/results/l01/: "The Lighthouse · Pair L01"; scored pair; same defects (no purpose line, no model/harness/context fields).
- /phase2/results/v01/: "The Fishing Village · Pair V01"; scored pair; same defects.
- /phase2/review/e03/: asks "Which version has better visual quality and atmosphere?" without stating how the vote feeds Elo (clone METHODOLOGY.md line 84 defines the formula).
- /archive and /archive.html: without JavaScript shows only nav and "Read the results without scripts..."; no archive contents.
- /pilots/ and /pilots/index.html: "What the first trials revealed"; no first-line result summary.
- /downloads/report.html: "65 recorded trials across 15 experiments"; clearest purpose line on the site, not reused on the home page.
- /farm/index.html: "Litterbox Two · MatterBench reference farm"; no purpose line.
- /farm/watch and /farm/watch.html: narrative heading "Two meals in one visit"; no measured statement.
- /guides/ and /guides/index.html: "Handbook"; lists guide titles without purpose lines per group.
- /guides/<name>.html (33 pages): documentation pages; no page states "what is measured / how / for what" in the first line.
- /data/exp-*/play.html (4 pages): "World player"; no label naming which experiment or benchmark row it belongs to.


## Home (2 pages)
- https://bench.virtualmatter.ai/ — "AI-built 3D worlds · MatterBench" — AI-built 3D worlds · MatterBench Skip navigation MatterBench Worlds Tasks Protocol Archive bench@atomontage.com GitHub MatterBench / Phase 2
- https://bench.virtualmatter.ai/index.html — "AI-built 3D worlds · MatterBench" — AI-built 3D worlds · MatterBench Skip navigation MatterBench Worlds Tasks Protocol Archive bench@atomontage.com GitHub MatterBench / Phase 2

## Gallery and archive pages (8 pages)
- https://bench.virtualmatter.ai/archive — "Research archive · MatterBench" — Research archive · MatterBench ← Phase 2 results / Research archive · Earlier studies / Current prompts with touch controls Skip navigation 
- https://bench.virtualmatter.ai/archive.html — "Research archive · MatterBench" — Research archive · MatterBench ← Phase 2 results / Research archive · Earlier studies / Current prompts with touch controls Skip navigation 
- https://bench.virtualmatter.ai/downloads/report.html — "MatterBench · Experiment index" — MatterBench · Experiment index MatterBench / EXPERIMENT INDEX 65 recorded trials across 15 experiments Inspect each group separately. Succes
- https://bench.virtualmatter.ai/farm/index.html — "Litterbox Two · MatterBench reference farm" — Litterbox Two · MatterBench reference farm The cow is hungry Empty trough 0 meals Sound off Reset Farm Herd Barn Walk Drag to look · WASD to
- https://bench.virtualmatter.ai/farm/watch — "Two meals in one visit · MatterBench" — Two meals in one visit · MatterBench Skip navigation MatterBench Gallery Pilots Experiments Handbook Source ZIP GitHub Litterbox Two · Autho
- https://bench.virtualmatter.ai/farm/watch.html — "Two meals in one visit · MatterBench" — Two meals in one visit · MatterBench Skip navigation MatterBench Gallery Pilots Experiments Handbook Source ZIP GitHub Litterbox Two · Autho
- https://bench.virtualmatter.ai/pilots/ — "What the first trials revealed · MatterBench" — What the first trials revealed · MatterBench Skip navigation MatterBench Gallery Pilots Experiments Handbook Source ZIP GitHub Pilot studies
- https://bench.virtualmatter.ai/pilots/index.html — "What the first trials revealed · MatterBench" — What the first trials revealed · MatterBench Skip navigation MatterBench Gallery Pilots Experiments Handbook Source ZIP GitHub Pilot studies

## Archived world players (4 pages)
- https://bench.virtualmatter.ai/data/exp-0371efbf03a4-001-t0006/play.html — "World player" — World player World preview Interactive playback requires JavaScript and WebGL 2. If the scene does not open, try a browser with graphics acc
- https://bench.virtualmatter.ai/data/exp-08f58e769998-001-t0001/play.html — "World player" — World player World preview Interactive playback requires JavaScript and WebGL 2. If the scene does not open, try a browser with graphics acc
- https://bench.virtualmatter.ai/data/exp-52b1f209e5de-001-t0006/play.html — "World player" — World player World preview Interactive playback requires JavaScript and WebGL 2. If the scene does not open, try a browser with graphics acc
- https://bench.virtualmatter.ai/data/exp-9e403da8046d-001-t0002/play.html — "World player" — World player World preview Interactive playback requires JavaScript and WebGL 2. If the scene does not open, try a browser with graphics acc

## Generated playable builds (22 pages)
- https://bench.virtualmatter.ai/generated/e01-01/ — "Brindle Beck • A summer walk" — Brindle Beck • A summer walk Brindle Beck South Bridge W A S D Walk Drag to look Shift Hurry R Return O Overview O Resume walk M Sound off H
- https://bench.virtualmatter.ai/generated/e01-02/ — "Brindle Beck • A summer walk" — Brindle Beck • A summer walk Brindle Beck South Bridge W A S D Walk Drag to look Shift Hurry R Return O Overview O Resume walk M Sound off H
- https://bench.virtualmatter.ai/generated/e01-03/ — "Brindle Beck • A summer walk" — Brindle Beck • A summer walk Brindle Beck South Bridge W A S D Walk Drag to look Shift Hurry R Return O Overview O Resume walk M Sound off H
- https://bench.virtualmatter.ai/generated/e01-04/ — "Brindle Beck • A summer walk" — Brindle Beck • A summer walk Brindle Beck South Bridge Open coach W A S D Walk Drag to look Shift Hurry R Return O Overview O Resume walk M 
- https://bench.virtualmatter.ai/generated/e02-01/ — "Bellacqua • Lago di Luna" — Bellacqua • Lago di Luna Bellacqua LAGO DI LUNA W A S D Walk Drag to look R Reset O Overview Reset Overview Walk Drag to look
- https://bench.virtualmatter.ai/generated/e02-02/ — "Bellacqua • Lago di Luna" — Bellacqua • Lago di Luna Bellacqua LAGO DI LUNA W A S D Walk Drag to look R Reset O Overview Reset Overview Walk Drag to look
- https://bench.virtualmatter.ai/generated/e02-03/ — "Bellacqua • Lago di Luna" — Bellacqua • Lago di Luna Bellacqua LAGO DI LUNA W A S D Walk Drag to look R Reset O Overview Reset Overview Walk Drag to look
- https://bench.virtualmatter.ai/generated/e02-04/ — "Bellacqua • Lago di Luna" — Bellacqua • Lago di Luna E Board train V Scenic view F Get off Bellacqua LAGO DI LUNA W A S D Walk Drag to look R Reset O Overview Reset Ove
- https://bench.virtualmatter.ai/generated/e03-01/ — "Val Fiora • A walk in the mountains" — Val Fiora • A walk in the mountains Val Fiora Mill Bridge W A S D Walk Drag to look O Overview R Reset Walk Drag to look
- https://bench.virtualmatter.ai/generated/e03-02/ — "Val Fiora • A walk in the mountains" — Val Fiora • A walk in the mountains Val Fiora Mill Bridge W A S D Walk Drag to look O Overview R Reset Walk Drag to look
- https://bench.virtualmatter.ai/generated/e03-03/ — "Val Fiora • A walk in the mountains" — Val Fiora • A walk in the mountains Val Fiora Mill Bridge W A S D Walk Drag to look O Overview R Reset Walk Drag to look
- https://bench.virtualmatter.ai/generated/e03-04/ — "Val Fiora • A walk in the mountains" — Val Fiora • A walk in the mountains Val Fiora Mill Bridge E Board train F Leave train W A S D Walk Drag to look O Overview R Reset Walk Drag
- https://bench.virtualmatter.ai/generated/e03-05/ — "Val Fiora • A walk in the mountains" — Val Fiora • A walk in the mountains Val Fiora Mill Bridge E Board train F Leave train W A S D Walk Drag to look O Overview R Reset Walk Drag
- https://bench.virtualmatter.ai/generated/e03-06/ — "Val Fiora • A walk in the mountains" — Val Fiora • A walk in the mountains Val Fiora Mill Bridge E Board train F Leave train W A S D Walk Drag to look N Night O Overview R Reset W
- https://bench.virtualmatter.ai/generated/e03-07/ — "Val Fiora • A walk in the mountains" — Val Fiora • A walk in the mountains Val Fiora Mill Bridge E Board train F Leave train Sky hunt 0/2 2 players H Collect W A S D Walk Drag to 
- https://bench.virtualmatter.ai/generated/e03-08/ — "Val Fiora • A walk in the mountains" — Val Fiora • A walk in the mountains Val Fiora Mill Bridge E Board train F Leave train Sky hunt 0/2 2 players H Collect W A S D Walk Drag to 
- https://bench.virtualmatter.ai/generated/e03-09/ — "Val Fiora • A walk in the mountains" — Val Fiora • A walk in the mountains Val Fiora Mill Bridge E Board train F Leave train Sky hunt 0/2 2 players H Collect W A S D Walk Drag to 
- https://bench.virtualmatter.ai/generated/e03-10/ — "Val Fiora • A walk in the mountains" — Val Fiora • A walk in the mountains Val Fiora Mill Bridge E Board train F Leave train Sky hunt 0/2 2 players H Collect W A S D Walk Drag to 
- https://bench.virtualmatter.ai/generated/l01-01/ — "Kestrel Head • Lighthouse Walk" — Kestrel Head • Lighthouse Walk Kestrel Head The landing W A S D Walk Drag to look O Overview R Reset Overview Reset Walk Drag to look
- https://bench.virtualmatter.ai/generated/v01-01/ — "Brinebell • A walk by the sea" — Brinebell • A walk by the sea Brinebell Overview O Reset R W A S D Walk · Drag to look Walk
- https://bench.virtualmatter.ai/generated/vesper-light/ — "Vesper Light • The Outer Skerries" — Vesper Light • The Outer Skerries Vesper Light THE OUTER SKERRIES W A S D Walk Drag Look Shift Run G Guided walk O Overview N Night M Sound 
- https://bench.virtualmatter.ai/generated/vesper-touch/ — "Vesper Light • The Outer Skerries" — Vesper Light • The Outer Skerries Vesper Light THE OUTER SKERRIES W A S D Walk Drag Look Shift Run G Guided walk O Overview N Night M Sound 

## Handbook pages (34 pages)
- https://bench.virtualmatter.ai/guides/ — "Handbook · MatterBench" — Handbook · MatterBench Skip navigation MatterBench Gallery Pilots Experiments Handbook Source ZIP GitHub MatterBench documentation Handbook 
- https://bench.virtualmatter.ai/guides/adapters.html — "Adapter contracts · MatterBench" — Adapter contracts · MatterBench Skip navigation MatterBench Gallery Pilots Experiments Handbook Source ZIP GitHub Extend the benchmark Adapt
- https://bench.virtualmatter.ai/guides/agents.html — "Coding agent guide · MatterBench" — Coding agent guide · MatterBench Skip navigation MatterBench Gallery Pilots Experiments Handbook Source ZIP GitHub Extend the benchmark Codi
- https://bench.virtualmatter.ai/guides/architecture.html — "Runner architecture · MatterBench" — Runner architecture · MatterBench Skip navigation MatterBench Gallery Pilots Experiments Handbook Source ZIP GitHub Extend the benchmark Run
- https://bench.virtualmatter.ai/guides/archives.html — "Experiment archives · MatterBench" — Experiment archives · MatterBench Skip navigation MatterBench Gallery Pilots Experiments Handbook Source ZIP GitHub Understand the results E
- https://bench.virtualmatter.ai/guides/axes-protocol.html — "Coordinate guidance · MatterBench" — Coordinate guidance · MatterBench Skip navigation MatterBench Gallery Pilots Experiments Handbook Source ZIP GitHub Inspect the study design
- https://bench.virtualmatter.ai/guides/backlog.html — "Next experiments · MatterBench" — Next experiments · MatterBench Skip navigation MatterBench Gallery Pilots Experiments Handbook Source ZIP GitHub Extend the benchmark Next e
- https://bench.virtualmatter.ai/guides/columns.html — "Data dictionary · MatterBench" — Data dictionary · MatterBench Skip navigation MatterBench Gallery Pilots Experiments Handbook Source ZIP GitHub Understand the results Data 
- https://bench.virtualmatter.ai/guides/contributing.html — "Contributing · MatterBench" — Contributing · MatterBench Skip navigation MatterBench Gallery Pilots Experiments Handbook Source ZIP GitHub Extend the benchmark Contributi
- https://bench.virtualmatter.ai/guides/controls-replay.html — "Camera controls · MatterBench" — Camera controls · MatterBench Skip navigation MatterBench Gallery Pilots Experiments Handbook Source ZIP GitHub Trace the early pilots Camer
- https://bench.virtualmatter.ai/guides/edit-pilot.html — "Incremental construction · MatterBench" — Incremental construction · MatterBench Skip navigation MatterBench Gallery Pilots Experiments Handbook Source ZIP GitHub Trace the early pil
- https://bench.virtualmatter.ai/guides/executive-summary.html — "Findings · MatterBench" — Findings · MatterBench Skip navigation MatterBench Gallery Pilots Experiments Handbook Source ZIP GitHub Understand the results Findings Wha
- https://bench.virtualmatter.ai/guides/family-protocol.html — "Model families · MatterBench" — Model families · MatterBench Skip navigation MatterBench Gallery Pilots Experiments Handbook Source ZIP GitHub Inspect the study designs Mod
- https://bench.virtualmatter.ai/guides/farm-protocol.html — "Litterbox Two · MatterBench" — Litterbox Two · MatterBench Skip navigation MatterBench Gallery Pilots Experiments Handbook Source ZIP GitHub Inspect the study designs Litt
- https://bench.virtualmatter.ai/guides/field-protocol.html — "Field study · MatterBench" — Field study · MatterBench Skip navigation MatterBench Gallery Pilots Experiments Handbook Source ZIP GitHub Inspect the study designs Field 
- https://bench.virtualmatter.ai/guides/findings.html — "Developer experience · MatterBench" — Developer experience · MatterBench Skip navigation MatterBench Gallery Pilots Experiments Handbook Source ZIP GitHub Extend the benchmark De
- https://bench.virtualmatter.ai/guides/guide-pilot.html — "Technical examples · MatterBench" — Technical examples · MatterBench Skip navigation MatterBench Gallery Pilots Experiments Handbook Source ZIP GitHub Trace the early pilots Te
- https://bench.virtualmatter.ai/guides/index.html — "Handbook · MatterBench" — Handbook · MatterBench Skip navigation MatterBench Gallery Pilots Experiments Handbook Source ZIP GitHub MatterBench documentation Handbook 
- https://bench.virtualmatter.ai/guides/methodology.html — "Evaluation protocol · MatterBench" — Evaluation protocol · MatterBench Skip navigation MatterBench Gallery Pilots Experiments Handbook Source ZIP GitHub Understand the results E
- https://bench.virtualmatter.ai/guides/model-pilot.html — "Matched model pilot · MatterBench" — Matched model pilot · MatterBench Skip navigation MatterBench Gallery Pilots Experiments Handbook Source ZIP GitHub Trace the early pilots M
- https://bench.virtualmatter.ai/guides/onboarding.html — "Virtual Matter setup · MatterBench" — Virtual Matter setup · MatterBench Skip navigation MatterBench Gallery Pilots Experiments Handbook Source ZIP GitHub Repeat an experiment Vi
- https://bench.virtualmatter.ai/guides/peer-review.html — "Two-way movement · MatterBench" — Two-way movement · MatterBench Skip navigation MatterBench Gallery Pilots Experiments Handbook Source ZIP GitHub Inspect the study designs T
- https://bench.virtualmatter.ai/guides/pilot-results.html — "Pilot findings · MatterBench" — Pilot findings · MatterBench Skip navigation MatterBench Gallery Pilots Experiments Handbook Source ZIP GitHub Trace the early pilots Pilot 
- https://bench.virtualmatter.ai/guides/railway-review.html — "Descent correction · MatterBench" — Descent correction · MatterBench Skip navigation MatterBench Gallery Pilots Experiments Handbook Source ZIP GitHub Inspect the study designs
- https://bench.virtualmatter.ai/guides/readme.html — "Quickstart · MatterBench" — Quickstart · MatterBench Skip navigation MatterBench Gallery Pilots Experiments Handbook Source ZIP GitHub Repeat an experiment Quickstart R
- https://bench.virtualmatter.ai/guides/reproducibility.html — "Reproduction guide · MatterBench" — Reproduction guide · MatterBench Skip navigation MatterBench Gallery Pilots Experiments Handbook Source ZIP GitHub Repeat an experiment Repr
- https://bench.virtualmatter.ai/guides/security.html — "Isolation and budgets · MatterBench" — Isolation and budgets · MatterBench Skip navigation MatterBench Gallery Pilots Experiments Handbook Source ZIP GitHub Repeat an experiment I
- https://bench.virtualmatter.ai/guides/source-guide-pilot.html — "Code generation guides · MatterBench" — Code generation guides · MatterBench Skip navigation MatterBench Gallery Pilots Experiments Handbook Source ZIP GitHub Trace the early pilot
- https://bench.virtualmatter.ai/guides/source-pilot.html — "Code generation · MatterBench" — Code generation · MatterBench Skip navigation MatterBench Gallery Pilots Experiments Handbook Source ZIP GitHub Trace the early pilots Code 
- https://bench.virtualmatter.ai/guides/source-results.html — "Source observations · MatterBench" — Source observations · MatterBench Skip navigation MatterBench Gallery Pilots Experiments Handbook Source ZIP GitHub Trace the early pilots S
- https://bench.virtualmatter.ai/guides/starting-floor.html — "Starting floor replay · MatterBench" — Starting floor replay · MatterBench Skip navigation MatterBench Gallery Pilots Experiments Handbook Source ZIP GitHub Inspect the study desi
- https://bench.virtualmatter.ai/guides/tasks.html — "Task authoring · MatterBench" — Task authoring · MatterBench Skip navigation MatterBench Gallery Pilots Experiments Handbook Source ZIP GitHub Extend the benchmark Task aut
- https://bench.virtualmatter.ai/guides/third-party.html — "Dependencies and rights · MatterBench" — Dependencies and rights · MatterBench Skip navigation MatterBench Gallery Pilots Experiments Handbook Source ZIP GitHub Extend the benchmark
- https://bench.virtualmatter.ai/guides/verification.html — "Verification record · MatterBench" — Verification record · MatterBench Skip navigation MatterBench Gallery Pilots Experiments Handbook Source ZIP GitHub Understand the results V

## Phase 2 pages (11 pages)
- https://bench.virtualmatter.ai/phase2/calibration/ — "The Lighthouse calibration · MatterBench" — The Lighthouse calibration · MatterBench Skip navigation MatterBench Worlds Tasks Protocol Archive bench@atomontage.com GitHub Phase 2 / 001
- https://bench.virtualmatter.ai/phase2/mobile/ — "Mobile and desktop protocol · MatterBench" — Mobile and desktop protocol · MatterBench Skip navigation MatterBench Worlds Tasks Protocol Archive bench@atomontage.com GitHub Phase 2 / Re
- https://bench.virtualmatter.ai/phase2/protocol/ — "Phase 2 protocol · MatterBench" — Phase 2 protocol · MatterBench Skip navigation MatterBench Worlds Tasks Protocol Archive bench@atomontage.com GitHub Phase 2 / Registration 
- https://bench.virtualmatter.ai/phase2/results/e01/ — "The Evolving World · Pair E01 · MatterBench" — The Evolving World · Pair E01 · MatterBench Skip navigation MatterBench Worlds Tasks Protocol Archive bench@atomontage.com GitHub Phase 2 / 
- https://bench.virtualmatter.ai/phase2/results/e02/ — "The Evolving World · Pair E02 · MatterBench" — The Evolving World · Pair E02 · MatterBench Skip navigation MatterBench Worlds Tasks Protocol Archive bench@atomontage.com GitHub Phase 2 / 
- https://bench.virtualmatter.ai/phase2/results/e03/ — "The Evolving World · Pair E03 · MatterBench" — The Evolving World · Pair E03 · MatterBench Skip navigation MatterBench Worlds Tasks Protocol Archive bench@atomontage.com GitHub Phase 2 / 
- https://bench.virtualmatter.ai/phase2/results/l01/ — "The Lighthouse · Pair L01 · MatterBench" — The Lighthouse · Pair L01 · MatterBench Skip navigation MatterBench Worlds Tasks Protocol Archive bench@atomontage.com GitHub Phase 2 / 001 
- https://bench.virtualmatter.ai/phase2/results/v01/ — "The Fishing Village · Pair V01 · MatterBench" — The Fishing Village · Pair V01 · MatterBench Skip navigation MatterBench Worlds Tasks Protocol Archive bench@atomontage.com GitHub Phase 2 /
- https://bench.virtualmatter.ai/phase2/review/e03/ — "Compare two revisions · MatterBench" — Compare two revisions · MatterBench Skip navigation MatterBench Worlds Tasks Protocol Archive bench@atomontage.com GitHub MatterBench / Inde
- https://bench.virtualmatter.ai/phase2/tasks/ — "Benchmark prompts · MatterBench" — Benchmark prompts · MatterBench Skip navigation MatterBench Worlds Tasks Protocol Archive bench@atomontage.com GitHub MatterBench / Current 
- https://bench.virtualmatter.ai/phase2/voxel/ — "Native construction protocol · MatterBench" — Native construction protocol · MatterBench Skip navigation MatterBench Worlds Tasks Protocol Archive bench@atomontage.com GitHub Phase 2 / R
