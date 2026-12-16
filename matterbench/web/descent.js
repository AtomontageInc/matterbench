'use strict';

// Derive display values once. The downloadable catalog and archived outputs keep the grading at collection.
const railReview = window.MB.railway_review;
const railCases = new Map((railReview?.cases || []).map((r) => [r.run, r]));
const railChanges = (railReview?.cases || []).filter((r) => r.changed);
const railChanged = (id) => Boolean(railCases.get(id)?.changed);
const railSuffix = (id) => (railChanged(id) ? ' after review' : '');
const railNote =
  'The player started underground and never moved. The original test counted only the final height.';

function reviewedRun(r) {
  if (!railChanged(r.id)) return r;
  const grade = {
    ...r.grade,
    passed: r.grade.passed - 1,
    failed: r.grade.failed + 1,
    checks: r.grade.checks.map((c) =>
      c.id === 'descend' ? { ...c, status: 'fail', evidence: railNote } : c,
    ),
  };
  return { ...r, grade, steps: r.steps.map((s) => ({ ...s, grade })) };
}

function reviewedGroup(g) {
  if (g.experiment !== railReview?.experiment) return g;
  const removed = railChanges.filter((c) => c.model === g.configuration.model).length;
  if (!removed) return g;
  const passed = g.passed - removed;
  return {
    ...g,
    passed,
    verified_fraction: passed / g.requirements,
    requirements_per_minute:
      g.requirements_per_minute == null ? null : (g.requirements_per_minute * passed) / g.passed,
    reviewed: true,
  };
}

function reviewedStudy(report) {
  if (!railChanges.length || !report) return report;
  const starters = { ...report.starters };
  for (const [model, item] of Object.entries(starters)) {
    const group = item.railway;
    const removed = group.ids.filter(railChanged).length;
    if (!removed) continue;
    const before = group.criteria.descend;
    const descend = {
      ...before,
      pass: before.pass - removed,
      fail: before.fail + removed,
      recorded: before.pass,
    };
    starters[model] = { ...item, railway: { ...group, criteria: { ...group.criteria, descend } } };
  }
  const sessions = report.sessions.map((s) =>
    railChanged(s.id)
      ? { ...s, passed: s.passed - 1, all_automatic: false, checks: { ...s.checks, descend: 'fail' } }
      : s,
  );
  return { ...report, starters, sessions };
}

function reviewLink(id) {
  return railCases.has(id)
    ? `<a class="link rail-link" href="#descent/${esc(id)}">${railChanged(id) ? 'Why the descent grade changed' : 'Inspect all 12 steps'}</a>`
    : '';
}

function railBanner() {
  if (!railReview) return '';
  return `<div class="study rail-banner"><div><h3>Railway correction · ${railReview.rechecked} of ${railCases.size} descended</h3>
    <p>The original test credited ${railReview.recorded} builds for finishing underground. All three started there and never moved. The site shows the reviewed counts. Field tables include both grades. Archives retain the original result.</p></div>
    <a class="btn thin" href="#descent">Inspect the replay</a></div>`;
}

const railID = (r) => r.run || r.control;
const railName = (r) =>
  r.run
    ? nameOf(r.model) + ' · seed ' + r.seed
    : r.control === 'railway-intact'
      ? 'Reference stairs'
      : 'Underground start';
const metres = (n) => Number(n.toFixed(3)).toString().replace('-', '−') + ' m';
const testWord = (b) => (b ? 'Pass' : 'Fail');

function routeProfile(selected, reference) {
  const values = selected.positions.map((p) => p[1]);
  const low = Math.min(-3, ...values),
    high = Math.max(0, ...values);
  const x = (i) => 65 + i * 42,
    y = (n) => 24 + (161 * (high - n)) / (high - low);
  const markLine = (row, name) =>
    `<polyline points="${row.positions.map((p, i) => x(i) + ',' + y(p[1])).join(' ')}" class="${name}"/>`;
  const ticks = Array.from(
    { length: Math.min(5, Math.round(high - low)) + 1 },
    (_, i) => high + ((low - high) * i) / Math.min(5, Math.round(high - low)),
  );
  const svg = `<svg class="rail-profile" viewBox="0 0 600 233" role="img" aria-label="Height in metres for each forward input. ${esc(railName(selected))} starts at ${metres(values[0])} and ends at ${metres(values.at(-1))}. The reference staircase descends three metres.">
    ${ticks.map((n) => `<path d="M65 ${y(n)}H569"/><text x="54" y="${y(n) + 5}" text-anchor="end">${Number(n.toFixed(1))}</text>`).join('')}
    ${markLine(reference, 'reference-height')}
    ${markLine(selected, 'selected-height')}
    ${values.map((n, i) => `<circle cx="${x(i)}" cy="${y(n)}" r="3.8"/><text class="rail-tick-${i % 2}" x="${x(i)}" y="216" text-anchor="middle">${i}</text>`).join('')}
    <line id="rail-cursor" x1="65" x2="65" y1="13" y2="196"/>
    <circle id="rail-point" cx="65" cy="${y(values[0])}" r="7"/>
    </svg>`;
  return { svg, x, y };
}

function descentPage(id) {
  if (!railReview || !railCases.size) return fieldPage('railway');
  const controls = ['intact', 'start-below'].map((variant) => {
    const row = validationRows.find((r) => r.task === 'railway' && r.variant === variant);
    return { ...row.descent, control: 'railway-' + variant };
  });
  const trials = [...railCases.values()].sort(
    (a, b) =>
      Number(b.changed) - Number(a.changed) ||
      modelKeys.indexOf(a.model) - modelKeys.indexOf(b.model) ||
      a.seed - b.seed,
  );
  const selected = [...trials, ...controls].find((r) => railID(r) === id) || trials[0];
  const key = railID(selected);
  const options = (rows) =>
    rows
      .map((r) => option(railID(r), railName(r) + (r.changed ? ' · corrected' : ''), railID(r) === key))
      .join('');
  const profile = routeProfile(selected, controls[0]);
  const start = selected.positions[0],
    end = selected.positions.at(-1);
  const gradeLabel = selected.changed ? 'Pass → Fail' : testWord(selected.passed);
  const context = selected.run
    ? selected.changed
      ? railNote
      : 'The original and revised tests agree on this trial.'
    : selected.passed
      ? 'These authored stairs show what a supported descent looks like.'
      : 'This authored player starts at the lower station and stays on that level. The original test would give credit.';
  const controlPath = 'validation/' + esc(key) + '/play.html';
  root.innerHTML = `<div class="page"><a class="link" href="#field/railway/${selected.seed || 731}">← Railway study</a></div>
    ${head('Did the player go downstairs?', `The original test looked only at the final height. It credited ${railReview.recorded} of ${trials.length} builds. We replayed every route from the same scene data. All three players started underground and never moved. None of the ${trials.length} descended.`, 'Grader correction · Underground Railway')}
    <label class="validation-select"><span>Choose a route</span><select id="rail-choice"><optgroup label="Model trials">${options(trials)}</optgroup><optgroup label="Authored controls">${options(controls)}</optgroup></select></label>
    <section class="paper rail-layout">
      <div>
        <div class="eyebrow">Height in metres · W presses</div>
        <h2>${railName(selected)}</h2>
        <div class="rail-legend"><span>Selected route</span><span>Reference stairs</span></div>
        ${profile.svg}
        <div class="rail-slider"><button class="btn thin" id="rail-back" aria-label="Previous step">−</button>
        <label><span id="rail-label">Forward inputs</span><input id="rail-step" type="range" min="0" max="12" value="0" step="1" aria-labelledby="rail-label"></label>
        <button class="btn thin" id="rail-next" aria-label="Next step">+</button></div>
        <output for="rail-step" id="rail-position" aria-live="polite"></output>
      </div>
      <div>
        <div class="eyebrow">${selected.run ? 'Model trial' : 'Authored control'} · Descent</div>
        <h3 id="rail-verdict">${gradeLabel}</h3>
        <p>${context}</p>
        <dl class="rail-stats">${[
          ['Height', metres(start[1]) + ' → ' + metres(end[1])],
          ['Drop', metres(selected.drop_m)],
          ['Moves', selected.moves + ' of 12'],
          ['On a floor', selected.support.filter(Boolean).length + ' of 13 positions'],
          ['Surface start', selected.surface ? 'Yes' : 'No'],
          ['Final height test', testWord(selected.endpoint_only)],
          ['Revised test', testWord(selected.passed)],
        ]
          .map(([label, v]) => `<div><dt>${label}</dt><dd>${v}</dd></div>`)
          .join('')}</dl>
        <div class="inline">${
          selected.run
            ? play(run(key), true) + link(detail(run(key)), 'Inspect trial')
            : `<button class="btn light" data-play="${controlPath}" data-title="${railName(selected)}">Play control</button>${link('#validation/' + esc(key), 'Inspect test')}`
        }</div>
      </div>
    </section>
    <div class="head">${h('All railway trials', 'Corrected trials first')}</div>
    ${table(
      ['Model', 'Seed', 'Start', 'Finish', 'Moves', 'Original', 'Revised', 'Route'],
      trials.map((r) => [
        nameOf(r.model),
        r.seed,
        metres(r.positions[0][1]),
        metres(r.positions.at(-1)[1]),
        r.moves,
        testWord(r.endpoint_only),
        r.changed ? '<strong class="rail-alert">Fail · corrected</strong>' : testWord(r.passed),
        `<a href="#descent/${esc(r.run)}" aria-label="View route for ${esc(railName(r))}" ${key === r.run ? 'aria-current="true"' : ''}>${key === r.run ? 'Selected' : 'View steps'}</a>`,
      ]),
    )}
    <article class="paper">
      <h3>How the rule changed</h3>
      <p>At collection, a height of −2 m or lower after twelve forward inputs counted as a pass. The test did not require a change in height. We revised the rule after seeing the results, then rechecked the original sources and matched both endpoints against the saved observations.</p>
      <p>The new rule requires a surface start within 5 cm of zero, floor support at all 13 positions and a net drop of at least 2 m. Every move must go forward 0.5 m and change height by less than 30.5 cm. A blocked input still counts as a press.</p>
      <p>This measures a fixed route. It can miss stairs in another direction. The two authored controls illustrate the test and are excluded from the fifteen trials. No boarding, travel, exit or session outcome changed.</p>
      <div class="links">${link('field/railway-positions.csv', '195 positions · CSV')}${link('field/railway-review.json', 'Full review · JSON')}${link('downloads/' + esc(railReview.experiment) + '.zip', 'Original records')}${link('#validation/railway-start-below', 'Try the underground start')}</div>
    </article>`;
  $('#rail-choice').onchange = (e) => {
    location.hash = 'descent/' + e.target.value;
  };
  const slider = $('#rail-step');
  function select(index) {
    const i = Math.min(12, Math.max(0, index));
    slider.value = String(i);
    const [x, y, z] = selected.positions[i];
    $('#rail-cursor').setAttribute('x1', profile.x(i));
    $('#rail-cursor').setAttribute('x2', profile.x(i));
    $('#rail-point').setAttribute('cx', profile.x(i));
    $('#rail-point').setAttribute('cy', profile.y(y));
    $('#rail-label').textContent = `Step ${i} of 12`;
    $('#rail-back').disabled = i === 0;
    $('#rail-next').disabled = i === 12;
    $('#rail-position').textContent =
      `X ${metres(x)} · Y ${metres(y)} · Z ${metres(z)} · ${selected.support[i] ? 'Supported' : 'No floor'}`;
  }
  slider.oninput = () => select(slider.valueAsNumber);
  $('#rail-back').onclick = () => select(slider.valueAsNumber - 1);
  $('#rail-next').onclick = () => select(slider.valueAsNumber + 1);
  select(0);
}
