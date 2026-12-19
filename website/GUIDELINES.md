# MatterBench website guidelines

This file states why the website exists and the rules every page, chart,
number and line of code must follow. Read it before changing the website.
The code comments in `pages.py` and `benchmarks.py` point here.

## 1. WHY THE SITE EXISTS

MatterBench answers one question: **is AI ready for production work on 3D
worlds and 3D assets in video-game art workflows?** It is a readiness
benchmark for the video-game industry, not a general chatbot leaderboard.

Every page serves that question. A reader must be able to tell, without
prior context, what was tested, what was counted, what the unit is, and
whether the result answers the production-readiness question.

## 2. COMMUNICATION PRINCIPLES

### 2.1 Every number carries a unit, denominator and context

- Never show a bare percentage such as "100%" or a bare ratio such as "6/6".
- Write the count, the total and the unit together: "6 of 6 checks",
  "7 of 8 checks across 2 trials", "32,768 tokens", "190 bytes of
  submitted source".
- Counts of discrete things use discrete tokens: one square per counted
  item. A passing check is a green or blue square; a missed check is a dark
  square. A row with 6 checks shows exactly 6 squares, not a 100% bar.
- A percentage may appear only beside its denominator and a named unit,
  for example "45.2% of the image height". If the denominator is missing,
  remove the percentage or write the count instead.
- Label sample size with its noun: "1 trial", "2 trials", "3 votes", not
  "n=1".
- Show context windows in k tokens: 32k, 64k, 128k, 1,000k. Write the exact
  number only when it is not a round multiple of 1,024.
- A trial follows one project through its recorded requests. A scene
  can have ten requests in one creator conversation.
- A filter dropdown lists only values that occur in the recorded data, with
  the trial count beside each value. A zero-count option is omitted.

### 2.2 Minimize the context a reader must hold

- Each section must explain itself in its heading and first sentence. Do
  not rely on an earlier paragraph or a hidden tooltip.
- Headings name the concrete object and measure: "Object checks passed by
  model and harness", not "Scores" or "Overview".
- Replace vague labels ("Measure", "Test", "Use") with the question each
  field answers: "What is counted", "How it is scored", "What this tells
  you", "What it does not tell you".
- Short sentences. One fact per sentence. Put the result first.
- Name the thing: "bytes of the model's submitted source files, excluding
  libraries", not "bytes".

### 2.3 Relevance

- Every sentence must help the reader judge AI readiness for a 3D world or
  asset workflow. Delete a sentence that does not.
- No marketing filler, no restating the obvious, no unexplained jargon.
- Every code block, chart and table must have a stated purpose. Code with
  no purpose is deleted.

### 2.4 Telegraphing and tone

- State what the data supports and what it does not. Do not hint at a
  conclusion the numbers do not show.
- Placeholder values are labeled "placeholder" in the page text and in the
  code. Never present a placeholder as a measurement.
- Recorded values stay exact: model name, harness, context window, counts,
  durations. Missing values read "unrecorded".

## 3. LAYOUT PRINCIPLES

### 3.1 Navigation: three rows on every page

1. **Row 1 — primary:** 3D worlds (`/#experiments`), 3D asset showcase
   (`/phase2/showcase/`), Tasks, Protocol, Archive.
2. **Row 2 — benchmarks:** Small object benchmark, Iterated small object,
   Iterated scene, Photo matching, Diff / instruction following.
3. **Row 3 — rankings:** Model ranking (`/phase2/rankings/#model`),
   Harness ranking (`/phase2/rankings/#harness`), Harness and model ranking
   (`/phase2/rankings/#combined`).

The current page carries `aria-current="page"`. Rows never mix benchmarks
with rankings.

### 3.2 Homepage order, top to bottom

1. **WHY IT EXISTS:** is AI ready for production for 3D worlds and 3D
   assets in game art workflows? One-sentence readiness benchmark title
   and statement.
2. **3D asset showcase:** the gallery of recorded assets, with tags and
   sorting.
3. **Individual benchmarks:** links and short descriptions of the five
   benchmark pages.
4. **Model, harness and combined rankings:** summary and link to the
   ranking page.
5. Results tables, calibration and archive material.

### 3.3 Benchmark page order

1. Benchmark name and the production question it answers.
2. "What is counted", "How it is scored", "What this tells you", "What it
   does not tell you" — each concrete and unit-bearing.
3. Preference vote status and a link to the matched comparisons.
4. Discrete check tokens by model, harness, context, task size and source
   size.
5. Trial table, coverage and documentation notes.
6. Visual preference Elo.

### 3.4 Ranking page

`/phase2/rankings/` shows the trial counts for three categories.

- Model ranking (each model across harnesses and context windows).
- Harness ranking (each harness across models and context windows).
- Harness and model ranking (each model + harness pair, with context
  windows).

Only list configurations present in the recorded trials. Keep missing
limits unrecorded. Show ratings within matched comparisons once eligible
votes exist. No overall model or harness ranking follows from those votes.

### 3.5 Showcase page

`/phase2/showcase/` lists only recorded assets from `phase2/` and
`website/media/`. Each card shows the recorded image, model, harness, task,
environment, render type and score. Tags filter the gallery; sort controls
order it by pass fraction, task, model or harness. The homepage selects
the first six views by pass fraction. Exclude the earlier E01 and E02
towns and keep their original history links.

## 4. ARCHITECTURE PRINCIPLES

- `website/preview.py` builds every page from recorded data under
  `phase2/`. Rendering never runs model or creator code.
- Page text lives in `website/copy/*.toml`. Structure, identifiers and
  units live in `website/pages.py` and `website/benchmarks.py`.
- Images are verified against recorded SHA-256 digests before they enter
  the build. A missing image is a build error, never a placeholder.
- CSS lives in `website/static/`. Each block starts with a PURPOSE comment.
- Every function and non-obvious block added or changed carries a comment
  that states its PURPOSE and why the site needs it.
- Delete code that serves no stated purpose.
- Run `python3 -I website/preview.py --check` before every commit.

## 5. REVIEW RECORD

- 2026-12-18: Guidelines written and reviewed against the live benchmark
  page feedback. Applied changes: unit tokens replace percentage bars;
  ratios state "N of M checks"; copy fields renamed to concrete questions;
  three-row navigation; homepage WHY IT EXISTS order; showcase and ranking
  pages; PURPOSE comments in changed code. Context windows display as
  32k/64k/128k tokens; trial defined on first use; filter options list only
  recorded values; benchmark copy fields state what is counted, how it is
  scored, what the result tells the reader and what it does not.

## 6. COHERENCE, SETTINGS, TYPOGRAPHY AND SUPER-SAMPLING (2026-12-18)

- Navigation has exactly three rows on every page. Row 1 starts with
  "Showcase · best of generation" and links the 3D asset showcase, then
  3D worlds, Tasks, Protocol and Archive. Row 2 holds the five benchmark
  tabs. Row 3 holds Model ranking, Harness ranking and Harness and model
  ranking.
- Homepage order: WHY IT EXISTS, Showcase · best of generation, Individual
  benchmarks, Rankings, Recorded evidence.
- Rankings are keyed on settings `(model, context window, harness,
  workflow)`. Workflow is the recorded benchmark workflow plus starting-code
  mode. Inference settings are never fixed per model. Unrecorded values stay
  visible and labeled. Elo values are labeled placeholder until eligible
  votes are recorded.
- Typography uses the bundled JetBrains Mono woff2 files (regular and bold)
  with its OFL license in `website/static/`. No network font is loaded.
- Super-sampling: `website/static/supersample.js` renders each output pixel
  with 16 jittered samples downsampled by average or median. It runs in a
  live game-like WebGL2 scene at `/phase2/supersample-test/` and on recorded
  showcase renders with a before/after toggle. Recorded evidence images are
  never modified.

## 7. SUPER-SAMPLING TECHNIQUE GRID (2026-12-18)

- The live game-like WebGL2 scene is re-rendered at 16× linear resolution
  (1280×720 pixels for an 80×45 target) and read back from the GPU; the
  technique grid is computed from that high-resolution buffer, not from a
  screenshot. The recorded showcase render is sampled from its full
  resolution (960×720 for a 60×45 target).
- Grid cells compare: before (1 centre sample); progressive 16→8→4→2→1
  averaging stages (2×2 average at each stage); random 16 texels from each
  16×16 block; 4×4 jittered average; 4×4 median; tent filter; Gaussian filter.
- Every cell caption states the technique and pixel resolution. The test page
  `/phase2/supersample-test/` shows both grids; the showcase page shows the
  recorded-render grid. Example screenshots live in `supersample-examples/`.

## 8. LUMINANCE AND COLOR POLICIES (2026-12-19)

- Physical luminance is the linear-light quantity Y = 0.2126 R + 0.7152 G +
  0.0722 B (BT.709 weights) on decoded values. Scene pixels are decoded with
  `pow(c, 2.2)`, the inverse of the scene shader's encode `pow(c, 0.4545)`
  (1/2.2 rounded to 4 decimals; the round trip changes no 8-bit code); the
  recorded render is decoded with the sRGB transfer function.
- `website/static/supersample.js` computes six policies, each from all 256
  texels of a 16×16 block: A RGB average in gamma scale; B RGB average in
  linear light, gamma at end; C luminance average in linear light with chroma
  averaged in gamma scale; D as C with the chroma of the centre texel;
  E luminance average in gamma scale; F luminance median in linear light.
  Chroma is the color divided by its luminance in the same domain. B, C, D
  and F build a linear-light color from the averaged luminance and a
  unit-luminance chroma, then apply the source gamma once, at the end. A
  black texel counts in no chroma average.
- Every policy cell caption states the policy, the luminance domain, the
  resolution, the mean linear luminance of the cell as a share of the
  256-texel linear-light reference, and the count of output pixels within 1%
  of the reference luminance. Each grid has a color, a luminance and a
  luminance error view.
