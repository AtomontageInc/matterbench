AI boilerplate and language report — https://bench.virtualmatter.ai/
Date: 2026-12-17
Scope: live site pages read 2026-12-17 and the clone matterbench/ at base
commit e434317; live /phase2/ page wording source is branch
origin/research/phase-2-protocol under website/copy/ and website/pages.py.

1. What this report is for
The site does not state, in plain words, what benchmark it runs, what it
measures, how it measures it, or for what decision. Sections start without a
purpose line, benchmark types share one page, and many sentences are vague AI
boilerplate that a reader cannot check. This report lists each instance with a
citation and gives the tightened rewrite.

2. Finding: the benchmark purpose is not stated first

2.1 Homepage opens with a question, not a purpose
- Live https://bench.virtualmatter.ai/ h1: "How much does the development
  environment matter when AI builds interactive 3D worlds?"
- The lede is a story about one pair: "Both towns kept the features we had
  verified through ten requests. Virtual Matter passed 14 of 15 final checks
  and Three.js passed all 15. We climbed both new lighthouses. In each pair, a
  Virtual Matter app offer sometimes covered the walking pad."
- Clone README.md line 5 opens the same way: "Can a coding agent build a
  playable 3D world and keep it working through ten changes?"
- The one sentence that states the question sits at the bottom of the page:
  live https://bench.virtualmatter.ai/ section "What the experiment measures":
  "Can a coding agent deliver a working world, and keep it working as requests
  accumulate?"
- Clone matterbench/METHODOLOGY.md line 3 states the real question: "Given a
  fixed creative brief, how do tools, representation and infrastructure affect
  an agent's ability to produce a working, attractive and shareable
  experience?"

Rewrite: put the purpose in the first 2 lines:
"Benchmark: can a coding agent build a playable 3D world and keep it working
through 10 changes? We compare Virtual Matter (voxels) against Three.js on the
same briefs, model, and time budget."

2.2 No section telegraphs its purpose
- Homepage sections: "All scored pairs", "Before scoring · Lighthouse
  calibration", "The Evolving World · early trials", "What the experiment
  measures", "Research archive". None has a purpose line; a reader must read
  the paragraphs to learn what the section shows.
- Live https://bench.virtualmatter.ai/phase2/calibration/ starts with "From the
  pier to the lantern" and only later says "This first pair is excluded from
  scoring."
- Live https://bench.virtualmatter.ai/archive.html renders only navigation
  text without scripts: "Read the results without scripts. The interactive
  gallery and Three.js players require JavaScript." It does not state what
  the archive contains.
- Clone matterbench/matterbench/web/index.html line 35 (noscript) says
  "Explore evidence from interactive 3D creation trials. Enable JavaScript for
  the gallery and the Three.js player." — again no purpose line.

Rule: every page and every section starts with 1 line:
"Purpose: <what this page shows> — <how it is measured> — <what it is for>."

3. Finding: benchmark types are not cleanly separated

3.1 One page mixes all types
- Live https://bench.virtualmatter.ai/ one long page contains the scored pair
  table ("All scored pairs"), the calibration pair ("Before scoring ·
  Lighthouse calibration"), excluded early trials ("The Evolving World · early
  trials"), the method text, and the research archive link.
- Live https://bench.virtualmatter.ai/phase2/results/e03/ mixes 10 requests,
  phone tests, voxel checks and two-player tests in one page.
- Clone matterbench/matterbench/web/index.html line 30 nav is "Overview |
  Study | Tasks | Trials | Timeline | Method | Reproduce": one "Trials" tab
  holds every benchmark type.
- No tab separates one-shot small object, iterated small object, iterated
  scene, photo matching, or diff/instruction following.

Rewrite: top-level tabs, 1 per benchmark type, each with its own purpose line:
  Tab 1 One-shot small object — 1 prompt, 1 object (64 objects per model,
    ~2 KB Lua).
  Tab 2 Iterated small object — same object changed by N follow-up requests.
  Tab 3 Iterated scene — multi-turn scene (Lighthouse, Village, Railway,
    Treasure, Evolving World map here; calibration stays marked excluded).
  Tab 4 Photo matching — build the thing in the photo.
  Tab 5 Diff / instruction following — apply a given diff or instruction.
Each tab shows its own graph and table. Calibration and excluded trials get a
separate labeled section, never mixed with scored rows.

4. Finding: what is measured, how, and for what is not stated

4.1 What is measured
- Live homepage shows "14/15" and "15/15" with "118m 56s" and "118m 42s"
  but never states in one place what the 15 checks are, how a check passes,
  or what the score is used for.
- Clone matterbench/matterbench/web/index.html line 8 meta description says
  "Inspect the prompts, failed attempts, source files and behavioral checks
  behind MatterBench" — it lists files, not measures.
- Clone METHODOLOGY.md line 84 defines Elo, but the live site shows no Elo
  rank or graph.

4.2 What is missing as a stated axis
- No model-vs-harness separation: live homepage names only "Virtual Matter"
  and "Three.js"; live /phase2/results/e03/ names only "GPT-6.3 Astra · high
  reasoning" and "Two independent Codex sessions". No fields for harness (pi,
  Claude Code, raw Python baseline, DeepSeek harness), context size (32k, 64k,
  128k), object count (64 objects per model), source size (~2 KB Lua), or
  scaffold mode (coldstart vs run-from-scaffold).
- Clone examples/trials.csv line 1 has model, workflow, environment, task but
  none of those fields. Clone models.json lines 13-17 have max_input null and
  no context-size values.

4.3 For what
- No page states what a reader should decide with the results (e.g. "which
  harness and context size produces a working world at the lowest cost").
- Live homepage "What the experiment measures" ends with "A difference could
  come from any of them." — it names no decision the result supports.

Rewrite: add one "What we measure / How / For what" block at the top of each
tab:
  What: final checks passed out of 15.
  How: automated browser checks on the running world, 1 run per seed, same
    model and brief, time budget 30 minutes.
  For what: to compare harnesses and context sizes on cost to a working world.

5. Finding: vague and vacuous AI boilerplate to delete

Live https://bench.virtualmatter.ai/ (read 2026-12-17; source
origin/research/phase-2-protocol:website/copy/home.toml line 4 for the title,
line 16 for the selection sentence, line 26 for the climb sentence, line 32
for the action-size sentence):
- "We show the first registered pair for each task as results become available,
  including unsuccessful attempts." — delete; the table already shows rows.
- "The preference vote needs outside reviewers and has its own status." —
  delete; show a status label instead.
- "Cells show requirements verified and total creator time. Partial, failed and
  unverified checks count separately in each pair's record." — delete; move
  to column tooltips.
- "Action size varies by tool. A faster beam carries no extra credit." —
  delete; it explains a metric that is not shown.
- "The first pair tested the procedure and is reported separately." — delete;
  the calibration label already says it.
- "The language, tooling, libraries, hosting and runtime change together. A
  difference could come from any of them." — delete; states no measured fact.
- "We climbed both new lighthouses." — delete from the lede; it is narrative,
  not a result.
- "In each pair, a Virtual Matter app offer sometimes covered the walking
  pad." — delete from the lede; move to a phone-test note if it matters.
- "Both towns kept the features we had verified through ten requests." —
  rewrite with the actual count and the link to the check table.
- "The few occupied voxel objects sit far below the houses." — rewrite with
  the count and probe file link, or delete.
- "Counting components would misclassify it." — rewrite: "11 active mesh
  components, 17/17 voxel hits" (already in the table above it); delete the
  sentence.

Live https://bench.virtualmatter.ai/phase2/voxel/ (source
origin/research/phase-2-protocol:website/copy/voxel.toml line 9):
- "Two earlier agents drew polygon towns inside Virtual Matter." — vague
  actor; name the trial IDs (Larkwater, Bellwater) or delete.
- "We aimed five vertical rays at each house, from 18 m above street level to
  4 m below." — keep the numbers, delete the narrative around them.

Live https://bench.virtualmatter.ai/phase2/calibration/ (source
origin/research/phase-2-protocol:website/copy/calibration.toml lines 7 and 9):
- "From the pier to the lantern" — poetic title; replace with "Lighthouse
  calibration: excluded from scoring".
- "Two independent coding agents built two working islands. We followed each
  route to the balcony, sampled the steps and measured the motion of the
  light." — rewrite as 1 measured sentence with the result numbers.

Clone matterbench/README.md line 7:
- "Hosted gameplay and comparative platform performance remain unverified."
  — delete from the landing page; move to a Limitations section.
- "Authored controls, model output and reviewer interventions are labeled
  separately." — keep only if the labels are visible on the page.

6. Language tightening rules
- First line of every page states purpose: what, how, for what.
- First line of every section states its purpose in 1 sentence.
- Delete any sentence that explains the page instead of showing a result.
- Delete any sentence with no number, file link, or check it can be verified
  against.
- Name the actor: not "we", "the agents", or "the system"; write "the runner",
  "the grader", or the trial ID.
- Use "trial" for 1 model run and "comparison" for 2 judged runs; never use
  "pair" without a definition.
- Put filters (model, harness, context size, scaffold mode) above the table
  and label the axis on every graph.
- Keep calibration and excluded trials in their own labeled section.

7. Summary of deletions
Delete from live homepage: "We show the first registered pair...", "The
preference vote needs outside reviewers...", "Cells show requirements
verified...", "Action size varies by tool...", "The first pair tested the
procedure...", "The language, tooling, libraries...", "We climbed both new
lighthouses.", "In each pair, a Virtual Matter app offer...", "Counting
components would misclassify it."
Delete from live /phase2/voxel/: "Two earlier agents drew polygon towns inside
Virtual Matter."
Delete from live /phase2/calibration/: the poetic title and narrative opener.
Delete from clone README.md line 7: the "Hosted gameplay..." sentence.
Replace every "we"/"the system" with the concrete actor (runner, grader,
trial ID).
