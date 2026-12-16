'use strict';

const axisReport = window.MB.axes;
const coordinateTrials = new Map((axisReport?.sessions || []).map((s) => [s.id, s]));
const guideNames = { base: 'Original', axes: 'Clarified' };
const supportIcons = { pass: '✓', fail: '×', unobserved: '?' };
const supportNames = { pass: 'Supported', fail: 'Unsupported', unobserved: 'Unobserved' };

function coordinateLink(task = 'signal') {
  if (!axisReport) return '';
  return `<div class="study"><div><div class="eyebrow">Follow-up · 40 fresh trials</div><h3>Can clearer instructions put the floor in the right place?</h3>
    <p>One added paragraph explains which way is up. See how the same model placed the ground in two tasks.</p></div>
    <a class="btn thin" href="#axes/${task}">Compare the guides</a></div>`;
}

function supportCaption(s) {
  if (s.support === 'unobserved') return 'This build had no usable observation.';
  if (!s.covering_floors) return 'No floor covers the starting point.';
  const gap = s.nearest_top_y - s.foot_y;
  if (gap === 0) return 'The floor meets the player’s feet.';
  const distance = Math.abs(gap) < 0.001 ? 'less than 0.001' : Number(Math.abs(gap).toFixed(3));
  return `The nearest floor is ${distance} m ${gap > 0 ? 'above' : 'below'} the player’s feet.`;
}

function supportStrip(stats, task, seed) {
  const keys = ['base', 'axes'];
  const header = stats.pairs.map((row) => `<span aria-hidden="true">${row.seed}</span>`).join('');
  return `<div class="axis-grid"><b>Seed</b>${header}${keys
    .map(
      (k) =>
        `<b>${guideNames[k]}</b>${stats.pairs
          .map((row) => {
            const s = coordinateTrials.get(row[k]);
            const text = guideNames[k] + ' guide, seed ' + row.seed + ', ' + supportNames[s.support];
            return `<a class="test-state ${s.support}" data-axis="${k}" href="#axes/${task}/${row.seed}" aria-label="${text}" title="${text}" ${row.seed === seed ? 'aria-current="true"' : ''}>${supportIcons[s.support]}</a>`;
          })
          .join('')}`,
    )
    .join('')}</div>
  <div class="dot-key">${Object.keys(supportNames)
    .map((k) => `<span><i class="test-state ${k}">${supportIcons[k]}</i> ${supportNames[k]}</span>`)
    .join('')}</div>`;
}

function coordinatePage(requested, picked) {
  if (!axisReport) return briefsPage();
  const task = requested === 'village' ? requested : 'signal';
  const stats = axisReport.tasks[task];
  const order = ['base', 'axes'];
  const { seed, html } = picker(
    task,
    stats.pairs.map((r) => r.seed),
    picked,
  );
  const item = stats.pairs.find((p) => p.seed === seed);
  const ids = order.map((k) => item[k]);
  const joint = stats.joint;
  const interval = (g) => g.wilson95.map((n) => (n * 100).toFixed(1) + '%').join(' – ');
  const setupList = order.map((k) => stats[k]);
  const statement = `We verified a floor under the player in <b>${stats.base.support.pass} of 10</b> attempts with the original guide and <b>${stats.axes.support.pass} of 10</b> with the clarification.`;
  const changed =
    stats.difference_pp === 0
      ? 'The counts were equal.'
      : `The difference was ${stats.difference_pp > 0 ? '+' : ''}${stats.difference_pp} percentage points.`;
  root.innerHTML = `<div class="page field-top">${tag('Coordinate study · Exploratory follow-up')}
    <h1>Which way is up?</h1>
    <p class="lead">Some worlds put the floor metres above the player. We gave Qwen3 4B one extra paragraph on height and depth, then repeated two tasks with fresh seeds.</p>
    <div class="links">${link('axes/index.html', 'Full report')}${link('#walk', 'Village walking maps')}${link('AXES_PROTOCOL.md', 'Protocol')}${link('#explore/axes', 'All 40 trials')}</div>
  </div>
  <blockquote class="brief"><b>Added to the technical guide</b><p>${esc(axisReport.added_guidance)}</p></blockquote>
  <div class="task-tabs">${['signal', 'village'].map((t) => `<a href="#axes/${t}" ${task === t ? 'aria-current="page"' : ''}>${taskNames[t]}</a>`).join('')}</div>
  <div class="head">${h('Did the player start on solid ground?', taskNames[task] + ' · 10 matched pairs')}</div>
  <p class="section-intro">${statement} ${changed} Select a seed to compare both builds.</p>
  ${supportStrip(stats, task, seed)}
  <div class="head"><h3>Compare seed ${seed}</h3>${html}</div>
  <div class="axis-pair">${order
    .map((k, i) => {
      const s = coordinateTrials.get(ids[i]);
      return `<div><div class="axis-caption"><b>${guideNames[k]} guide</b> <span class="test-state ${s.support}">${supportNames[s.support]}</span></div>
      <p class="note">${supportCaption(s)}</p>${seedCard(s, ids[1 - i])}</div>`;
    })
    .join('')}</div>
  <div class="links">${link('#task/' + esc(item.base) + '/' + esc(item.axes), 'Inspect both traces')}${link('#field/' + task, 'Original field study')}</div>
  <div class="head">${h('All scheduled trials', 'Primary measure')}${link('axes/pairs.csv', 'Pairs CSV')}</div>
  ${table(
    [
      'Guide',
      'Supported',
      'Unsupported',
      'Unobserved',
      '95% Wilson interval',
      'Distinct sources',
      'Input tokens',
    ],
    order.map((k) => {
      const g = stats[k];
      return [
        guideNames[k],
        g.support.pass + ' / ' + g.n,
        g.support.fail,
        g.support.unobserved,
        interval(g),
        g.distinct_sources,
        g.input_tokens === null
          ? 'Unknown'
          : quant(g.input_tokens) +
            (g.measured_inputs === g.n ? '' : ' in ' + g.measured_inputs + ' recorded inputs'),
      ];
    }),
  )}
  <p class="section-intro">Both guides had verified support for ${joint.both} seeds. Only the original did for ${joint.base_only}, only the clarified guide did for ${joint.axes_only}, and neither did for ${joint.neither}. Missing observations stay in the denominator.</p>
  <div class="head">${h('Could the player complete the actions?', 'Secondary checks')}${link('axes/sessions.csv', 'Trials CSV')}</div>
  <p class="section-intro">A floor alone cannot guarantee a path. ${task === 'signal' ? `All three actions passed together in ${stats.base.complete_auto} of 10 original and ${stats.axes.complete_auto} of 10 clarified attempts.` : 'The test follows a fixed route into two houses. Seven more requirements need human review.'}</p>
  ${stateTable(
    setupList,
    task,
    order.map((k) => guideNames[k]),
  )}
  <article class="paper"><h2>How to read this experiment</h2>
  <p>Each pair uses the same user request, route, sampling seed, assembly kit and output budget. The original guide already says that Y points up. The new text changes emphasis, length and token positions together. Matching seeds does not guarantee independent or equivalent outputs.</p>
  <p>We check that the starting point falls within a floor’s horizontal bounds and its top is less than 5 cm from the height of the player’s feet. A rejected or unrendered world supplies no measurement. The test only checks initial support.</p>
  <p>Atomontage selected these tasks and the model after examining early results. We fixed the new sample and measures before the next set of calls. The intervals describe small samples. Repeated outputs can make the evidence weaker than the counts suggest.</p>
  <div class="links">${link('axes/results.json', 'Analysis JSON')}${link('axes-plan.json', 'Study design')}${link('#reproduce', 'Set up the runner')}${snapshotLink('axes')}</div>
  ${copy('uv run python scripts/axes_report.py --out exports/axes')}</article>`;
  function selectSeed(next, focus) {
    const y = window.scrollY;
    history.replaceState(null, '', '#axes/' + task + '/' + next);
    coordinatePage(task, next);
    root.dataset.route = location.hash;
    $(focus)?.focus({ preventScroll: true });
    window.scrollTo(0, y);
  }
  $('#seed-choice').onchange = (e) => selectSeed(e.target.value, '#seed-choice');
  for (const a of $$('[data-axis]'))
    a.onclick = (e) => {
      if (e.ctrlKey || e.shiftKey || e.metaKey || e.altKey || e.button !== 0) return;
      e.preventDefault();
      selectSeed(a.hash.split('/').pop(), '[data-axis="' + a.dataset.axis + '"][aria-current="true"]');
    };
}
