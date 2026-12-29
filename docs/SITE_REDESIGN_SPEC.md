Bench site redesign spec — https://bench.virtualmatter.ai/
Date: 2026-12-17

1. Purpose
This spec replaces the current vague layout and wording of bench.virtualmatter.ai
with benchmark tabs that name what is measured, and defines the missing benchmark
axes and the data the site must record to show them.

2. Critique of the current site (evidence)

2.1 The page does not state its purpose first
- Live https://bench.virtualmatter.ai/ headline asks "How much does the
  development environment matter when AI builds interactive 3D worlds?" and the
  lede narrates one pair ("After ten requests, both towns kept every feature we
  had verified... This is one pair."). A visitor cannot tell what the site is
  for or what to do first.
- The clone meta description (matterbench/matterbench/web/index.html line 8)
  reads "Play interactive 3D worlds made by language models. Inspect the prompts,
  failed attempts, source files and behavioral checks behind MatterBench by
  Atomontage."
- README.md line 5 opens with a question ("Can a coding agent build a playable
  3D world and keep it working through ten changes?").

2.2 Navigation mixes pages and benchmark families
- Live https://bench.virtualmatter.ai/ nav is "Worlds | Tasks | Protocol |
  Archive"; the homepage also carries "All scored pairs", "Before scoring ·
  Lighthouse calibration", "The Evolving World · early trials", "What the
  experiment measures", "Research archive" on one long page.
- Clone nav (matterbench/matterbench/web/index.html line 30) is
  "Overview | Study | Tasks | Trials | Timeline | Method | Reproduce".
- No tab separates one-shot small object, iterated small object, iterated scene,
  photo matching, or diff/instruction following. All trials are one "Trials"
  list.

2.3 The comparison is not named
- Live homepage table "All scored pairs" compares "Virtual Matter" and
  "Three.js" only. It never names a model, a harness, or a context size.
- Live /phase2/results/e03/ names only "GPT-6.3 Astra · high reasoning" and
  "Two independent Codex sessions"; it does not separate model from harness.

2.4 Superfluous and unclear wording
- Live homepage text such as "We show the first registered pair for each task as
  results become available, including unsuccessful attempts." and "Cells show
  requirements verified and total creator time. Partial, failed and unverified
  checks count separately in each pair's record." explains the page instead of
  showing the result.
- The word "pair" is used for both a model trial and a platform pair without a
  definition.

2.5 No graphs and no Elo
- The live homepage shows no chart; results are tables and screenshots.
- The clone defines an exploratory Elo only in prose:
  METHODOLOGY.md line 84 states "Begin at 1500, K = 24, expected score
  1 / (1 + 10^((opponent − self)/400)), tie = 0.5." The live site shows no Elo
  rank or graph.

3. New information architecture: benchmark tabs

Top-level tabs, one per benchmark family, each with a one-line purpose, a graph
of the main score, and a table:

Tab 1: One-shot small object
- One prompt, one object. Size is recorded per model (example: 64 objects per
  model) and source size is recorded (example: ~2 KB Lua).
- Shows score per object, pass rate, and output size.

Tab 2: Iterated small object
- Same small object changed by N follow-up instructions. Shows survival of
  earlier features across turns.

Tab 3: Iterated scene
- Multi-turn scene building. Maps the existing trials:
  - Lighthouse (calibration) -> iterated scene, calibration only
  - Fishing Village -> iterated scene
  - Underground Railway -> iterated scene
  - Cooperative Treasure Island -> iterated scene
  - Evolving World (E01-E03) -> iterated scene, multi-request

Tab 4: Photo matching
- "Make the thing in this photo." Shows input photo, output render, and match
  score per model and harness.

Tab 5: Diff / instruction following
- Given a source world and an instruction or diff, apply it correctly. Shows
  applied/unchanged/failed change counts.

Each tab is a separate page; no benchmark family shares a table with another.

4. Missing benchmark axes and required data fields

Every trial record must record these fields separately. The clone today has
model, environment, workflow, guide, task, and seed in examples/trials.csv
(header line 1), but none of the fields below.

4.1 Model vs harness
- `model_id`: the model name and version (e.g. DeepSeek, Qwen, GPT).
- `harness_id`: the agent harness that ran the model. Required values include:
  - `pi`
  - `claude-code` (Claude Code)
  - `deepseek-harness` (DeepSeek harness)
  - `raw-python-baseline` (raw Python baseline, no agent harness)
- A model score and a harness score are never merged. The site shows one filter
  for model and one for harness, and a graph for each.

4.2 Context size
- `max_context_tokens`: the max context window used for the run. Required values
  include 32k, 64k, 128k, and larger.
- `max_output_tokens`: completion cap (already `output_limit` in trials.csv).
- The site shows a graph of score against context size per model.

4.3 Task size
- `object_count`: number of objects requested (example: 64 objects per model).
- `source_bytes`: size of the generated source (example: ~2 KB Lua).
- The site shows score against object count and source size.

4.4 Scaffold
- `scaffold_mode`: one of:
  - `coldstart` (no example code, agent writes from empty)
  - `scaffold` (agent starts from existing example/scaffold code)
- The site shows coldstart and scaffold results side by side.

4.5 Pairwise Elo ranking
- Record every pair comparison (judge, order, winner or tie) and compute Elo
  with the formula in METHODOLOGY.md line 84 (start 1500, K = 24, tie = 0.5).
- The site shows an Elo ranking table and an Elo graph per benchmark tab.

4.6 Graphs
- Each tab must show at least one graph of its main metric.
- The axis graphs (score vs context size, score vs object count, score vs source
  bytes) are line or bar charts with labeled axes and sample sizes.

5. Wording and layout rules
- The first line of every page states the page purpose in one sentence:
  "This page compares <X> across <models> and <harnesses>."
- Remove narrative prose that explains the page instead of showing the data.
- Name the comparison dimension in the heading of every table and graph
  (model vs model, harness vs harness, model x context size).
- Never use "pair" without a definition. Use "trial" for one model run and
  "comparison" for two runs judged together.
- Put filters (model, harness, context size, scaffold mode) above the table.
- Keep calibration and excluded trials in a separate labeled section.

6. Data gaps in the clone today (2026-12-17)
- harness_id: absent. examples/trials.csv line 1 has model and workflow but no
  harness. METHODOLOGY.md line 75 names "harness" as a matching dimension only.
- max_context_tokens: absent. models.json lines 13-17 have provider, model,
  max_input (null) and max_output only; no 32k/64k/128k values.
- object_count and source_bytes: absent from examples/trials.csv line 1.
- scaffold_mode / coldstart: absent (grep for "coldstart", "cold start",
  "scaffold" in the clone finds no trial field).
- Elo data: no recorded pairwise ballot data in the clone; METHODOLOGY.md line 84
  only defines the formula.
- Benchmark tabs and graphs: absent. The live site has no tab per benchmark
  family and no charts.

7. What must be measured to fill the gaps
- Run each model under each harness (pi, Claude Code, DeepSeek harness, raw
  Python baseline) at each context size (32k, 64k, 128k) and both scaffold modes
  (coldstart, run-from-scaffold).
- Record object_count (e.g. 64 objects per model) and source_bytes (e.g. ~2 KB
  Lua) for the small-object tasks.
- Run the photo matching and diff/instruction following tasks.
- Record pairwise votes and compute Elo per tab.

8. AI gibberish and unverifiable wording to delete or remove

Live https://bench.virtualmatter.ai/ (read 2026-12-17):
- "This is one pair." (intro lede) — delete; it names no result.
- "We show the first registered pair for each task as results become available,
  including unsuccessful attempts." — delete; replace with a filter label.
- "The preference vote needs outside reviewers and has its own status." — delete;
  a status label alone states the fact.
- "Cells show requirements verified and total creator time. Partial, failed and
  unverified checks count separately in each pair's record." — delete; move the
  column definition to a tooltip on the column header.
- "Action size varies by tool. A faster beam carries no extra credit." — delete;
  it explains a metric that is not shown.
- "The first pair tested the procedure and is reported separately." — delete;
  the calibration section already says it.
- "The language, tooling, libraries, hosting and runtime change together. A
  difference could come from any of them." — delete; it states no measured fact.
- "Hosted gameplay and comparative platform performance remain unverified."
  (clone matterbench/README.md line 7) — delete from the landing page; move to
  the limitations section.
- "Explore 65 earlier records, including 19 authored controls." — keep the
  number only if the source file is linked beside it; otherwise delete.

Rule: delete any sentence that explains the page instead of showing a result,
any sentence with no source number or link, and any claim about a benchmark
axis (harness, context size, model, scaffold) that no recorded field supports.
