# Browser compatibility replay, version 1

> Historical record from the superseded release. Use commit `0206211` for its code and evidence. See [current native comparisons](COMPARISON_RESULTS.md).

23 December 2026. This separate, exploratory comparison was designed after the
one-factor allocation began. The first lighthouse scenes and the first three
guide timeouts were known. No cross-browser results for those scenes had been
collected. The separate Virtual Matter input sessions concerned a different
object, action and decision rule.

## Question

When a model has supplied a playable scene, does the choice of browser change
the observed interactions? A difference is plausible for pixel visibility,
WebGL initialization and event delivery. Measure agreement per check and
report each setting separately. Avoid ranking engines with this small sample.

## Fixed inputs

Use every Qwen3 4B Instruct 2507 assembly baseline in the one-factor study,
with its base instructions, 1,400 token allowance, tasks Lighthouse, Signal
Rock and Fishing Village and seeds 231, 232 and 233. Preserve the hash of each
exact saved world. Skip a scene on all browsers when that baseline produced
no usable render. Keep that absence in the record. Use no other arm as a
replacement. Identical world hashes are dependent.

For each eligible world run Chromium 147.0.7727.15, Firefox 148.0.2 and WebKit
26.4 through the same local Playwright installation, in that order. Use the
original controlled player, Three.js 0.187.0, device scale factor 1, 960 × 600,
a fresh process and context, intercepted local files and no external network.
Keep the Chromium launch options of the original tester. Use Playwright's own
launch defaults for the other engines. Graphics drivers may differ with browser.
Use the same standard captures and automated actions in the same order within
each task. Do not rank timing. Limit each observation to 120 seconds. No retries.

## Reporting

Compare the input trace and each recorded interaction with the other browsers.
Keep an unavailable session, error, missing measurement or timeout visibly
unobserved. Record any difference in the applied actions. Only compare behavior
for the same action sequence on the same saved world. Do not replace the first
run, regrade generation or pool these checks with the model comparisons.
Desktop browser replay cannot establish phone support or a comparison between
3D engines. Preserve raw local results. Inspect any exported observations and
images before publishing them.
