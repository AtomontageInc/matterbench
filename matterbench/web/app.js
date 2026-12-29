'use strict';

const { tasks, setup, experiments, source } = window.MB;
const runs = window.MB.runs.map(reviewedRun),
  groups = window.MB.groups.map(reviewedGroup);
const $ = (s) => document.querySelector(s),
  $$ = (s) => [...document.querySelectorAll(s)];
const root = $('#content'),
  dialog = $('#play');
const esc = (s) =>
  String(s ?? '').replace(
    /[<>&"']/g,
    (c) => ({ '<': '&lt;', '>': '&gt;', '&': '&amp;', '"': '&quot;', "'": '&#39;' })[c],
  );
const unique = (arr) => [...new Set(arr)];
const conf = (r) => r.configuration,
  run = (id) => runs.find((r) => r.id === id);
const task = (r) => experiments[r.experiment].tasks[conf(r).task];
const hasWorld = (r) => r?.source === 'world.json';
const env = (c) => (c.environment === 'threejs' ? 'Three.js' : 'Virtual Matter');
const docs = (c) => c.documentation_variant || 'base';
const condition = (c) =>
  c.workflow +
  (c.documentation_variant ? ' · ' + docs(c) : '') +
  (c.local_context ? ' · ' + Number(c.local_context).toLocaleString('en-US') + ' context' : '') +
  (c.vm_source_only ? ' · source only' : '');
const sourceText = (r) => window.MB.excerpts?.[r.id] || '';
const sourceTitle = (r) => (conf(r).environment === 'threejs' ? 'main.js' : 'World.lua');
const rawCard = (r) => {
  const content = sourceText(r)
    .split('\n')
    .map(
      (line, i) =>
        `<span data-line="${i + 1}" class="${/^\s*(?:--|\/\/)/.test(line) ? 'comment' : ''}">${esc(line)}</span>`,
    )
    .join('');
  return `<section class="source-preview"><b>${sourceTitle(r)} · read only</b><pre tabindex="0" aria-label="${sourceTitle(r)} code">${content}</pre></section>`;
};
const syntaxLabel = (r) =>
  r.grade.execution.syntax == null
    ? 'No parser result'
    : r.grade.execution.syntax
      ? 'Syntax accepted'
      : 'Syntax rejected';
const show = (s) => esc(s).replaceAll('_', ' ');
const pct = (n) => (n == null ? '—' : Math.round(n * 100) + '%');
const usd = (n) => (n == null ? 'Unknown' : '$' + Number(n).toFixed(4));
const time = (n) => (n == null ? '—' : n < 60 ? n.toFixed(1) + ' s' : (n / 60).toFixed(1) + ' min');
const cost = (m) => (m.cost_kind === 'no_inference' ? 'No inference' : usd(m.inference_usd));
const pulse = (s) => `<span class="badge ${esc(s)}">${show(s)}</span>`;
const icon =
  '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3 1.8q0-1.6 1.45-.85l10.1 6.1q1.42.95 0 1.88l-10.1 6.1Q3 15.8 3 14.2Z"/></svg>';
const tag = (s) => `<div class="eyebrow">${s}</div>`;
const h = (s, k = '') => `<div>${k ? tag(k) : ''}<h2>${s}</h2></div>`;
const head = (title, body, kicker) =>
  `<div class="page">${tag(kicker)}<h1>${title}</h1><p class="lead">${body}</p></div>`;
const note = () => {
  const scope = window.MB.replay_scope;
  const extra = scope
    ? ` The before-and-after replay covers the pilots. The ${esc(scope.original_only_trials)} field trials show their original measurements.`
    : '';
  return `<div class="note"><strong>${runs.filter((r) => r.kind === 'fixture').length} authored controls.</strong> We use these builds to test the benchmark. All model measurements are reported separately.${extra}</div>`;
};
const option = (v, label, selected = false) =>
  `<option value="${esc(v)}"${selected ? ' selected' : ''}>${esc(label)}</option>`;
const copy = (s) => `<div class="copy"><code>${esc(s)}</code><button data-copy>Copy command</button></div>`;
const expFile = (r) => `downloads/${esc(r.experiment)}.zip`;
const path = (r) => `data/${esc(r.id)}/`;
const detail = (r) => `#task/${esc(r.id)}`;
// Some archived negative probes described the target even when it was missed.
// Keep the original text in the record and identify its role here.
const evidence = (check) => {
  if (
    check.status === 'fail' &&
    [
      'E twice: visible → hidden → visible for the same rotating light',
      'Separate page contexts, observed reciprocal player translations via BroadcastChannel',
    ].includes(check.evidence)
  )
    return 'Expected behavior was absent. See the probe trace for the recorded states.';
  return check.evidence;
};
const totals = (r) =>
  conf(r).vm_source_only
    ? syntaxLabel(r)
    : `${r.grade.passed} / ${r.grade.total} verified${railSuffix(r.id)}`;
const title = (r) => esc(task(r).title);
const handbook = window.MB.handbook || {};
const link = (url, txt) =>
  `<a href="${Object.hasOwn(handbook, url) ? esc(handbook[url]) : url}">${txt}</a>`;
const fileLink = (url, txt) =>
  Object.hasOwn(handbook, url) ? link(url, txt) : `<a href="${esc(url)}" download>${txt}</a>`;
const guideIndex = () => (window.MB.handbook ? link('guides/index.html', 'Handbook') : '');
const play = (r, big = false, from = path(r)) =>
  `<button class="${big ? 'btn light' : 'play'}" aria-label="Play ${title(r)}" data-play="${from}play.html" data-title="${title(r)}">${icon}${big ? ' Play world' : ''}</button>`;
const stats = Object.values(tasks).sort((a, b) => a.number.localeCompare(b.number));
const featured = stats.flatMap((t) => {
  const preferred = refRun(t.id);
  return preferred
    ? [preferred]
    : runs.filter((r) => task(r).id === t.id && hasWorld(r) && r.captures.includes('overview')).slice(0, 1);
});
featured.sort((a, b) => (task(a).number === '000') - (task(b).number === '000'));
let activeImage = 0,
  heroModel = false;
$$('.brand-name').forEach((e) => (e.textContent = setup.name));
if (fieldReport) $('#study-nav').hidden = false;
else if (studiesAvailable()) {
  $('#study-nav').href = '#findings';
  $('#study-nav').textContent = 'Pilots';
  $('#study-nav').hidden = false;
}
function studiesAvailable() {
  return Boolean(window.MB.studies?.length);
}
$('#sponsor').textContent = 'Sponsored by ' + setup.sponsor;

function feature() {
  const control = featured[activeImage];
  const sample =
    fieldReport && control && control.kind === 'fixture' ? fieldSample(conf(control).task) : null;
  const r = sample && heroModel ? run(sample.id) : control;
  if (!r) return '<div class="empty">Run a controlled world to populate this gallery.</div>';
  const label = r.kind === 'fixture' ? 'Authored reference' : nameOf(conf(r).model) + ' · model';
  return `<img src="${path(r)}overview.png" alt="${title(r)} overview by ${label}" width="960" height="600" fetchpriority="high">
   <div class="hero-label">${sample ? `<div class="hero-toggle" role="group" aria-label="Build type"><button data-build="control" aria-pressed="${!heroModel}">Authored reference</button><button data-build="model" aria-pressed="${heroModel}">Model output</button></div>` : `<span class="tag">${label}</span>`}
   <div class="chips-hero">${
     featured.length > 1
       ? `<button class="icon" aria-label="Previous world" data-delta="-1"><svg viewBox="0 0 16 16"><path d="M10 3 5 8l5 5"/></svg></button>
   <button class="icon" aria-label="Next world" data-delta="1"><svg viewBox="0 0 16 16"><path d="m6 3 5 5-5 5"/></svg></button>`
       : ''
   }</div></div>
   <div class="hero-bottom"><div><span class="tag">${r.kind === 'fixture' ? 'Task ' + esc(task(r).number) + ' · Three.js' : nameOf(conf(r).model) + ' · seed ' + esc(conf(r).sample_seed)}</span>
   <h2>${link(detail(r), title(r))}</h2></div>${play(r, true)}</div>`;
}
function card(r) {
  const c = conf(r),
    available = r.captures.includes('overview') && (r.grade.execution.render || !sourceText(r));
  return `<article class="card">
   <div class="thumb ${available ? '' : 'missing'}">${available ? `<a href="${detail(r)}"><img loading="lazy" decoding="async" width="960" height="600" src="${path(r)}overview.png" alt="Inspect ${title(r)}"></a>` : sourceText(r) ? `<a class="source-tile" href="${detail(r)}"><code>${esc(sourceText(r).slice(0, 320))}</code><span class="unavailable">${sourceTitle(r)} · ${syntaxLabel(r)}</span></a>` : '<span class="unavailable">No public capture</span>'}
   <span class="taskno">${esc(task(r).number)} · ${esc(origin(r))}</span>${hasWorld(r) ? play(r) : ''}</div>
   <div class="pad"><div class="inline"><span class="label">${env(c)} · ${esc(condition(c))}</span>${pulse(r.status)}</div>
   <h3>${link(detail(r), title(r))}</h3><span class="mono">${nameOf(c.model)}${c.sample_seed == null ? '' : ' · seed ' + esc(c.sample_seed)} · ${time(r.metrics.wall_seconds)}</span>
   <div class="bottom"><span>${fieldTrials.has(r.id) && c.track === 'controlled' ? autoCount(fieldTrials.get(r.id)) : totals(r)}</span>${link(detail(r), 'Inspect trial')}</div></div></article>`;
}
function table(headers, rows, style = '') {
  return `<div class="scroll ${esc(style)}" tabindex="0" role="group" aria-label="${esc(headers.slice(0, 3).join(', '))} table"><table><thead><tr>${headers.map((x) => `<th scope="col">${x}</th>`).join('')}</tr></thead><tbody>${rows.map((a) => `<tr>${a.map((v, i) => `<td data-label="${esc(headers[i])}">${v}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
}
const results = (rs) =>
  table(
    [
      'Task',
      'Origin',
      'Seed',
      'Environment',
      'Model / workflow',
      'Outcome',
      'Checks',
      'Wall time',
      'Inference',
      'UTC date',
    ],
    rs.map((r) => [
      link(detail(r), title(r)),
      esc(origin(r)),
      esc(conf(r).sample_seed ?? '—'),
      env(conf(r)),
      esc(conf(r).model + ' / ' + condition(conf(r))),
      pulse(r.status),
      totals(r),
      time(r.metrics.wall_seconds),
      cost(r.metrics),
      esc(r.started.slice(0, 10)),
    ]),
  );
// Interpretation is supplied only for the complete, reviewed set of source archives.
const studies = window.MB.studies || [];
function findingCard(study) {
  const r = run(study.run),
    ex = experiments[r.experiment];
  const view = '#' + study.view + '/' + esc(r.id);
  return `<article class="finding">
    <div><figure>${sourceText(r) ? rawCard(r) : `<div class="frame"><img src="${path(r)}overview.png" alt="${title(r)} · model output, sampling seed ${conf(r).sample_seed}">${hasWorld(r) ? play(r, true) : ''}</div>`}
      <figcaption>Selected model output · seed ${esc(conf(r).sample_seed)} · ${totals(r)}</figcaption></figure></div>
    <div>${tag(esc(study.axis) + ' &nbsp; / &nbsp; ' + ex.runs.length + ' trials')}
    <h3>${esc(study.title)}</h3><p>${esc(study.finding)}</p><p class="note">${esc(study.limit)}</p>
    <div class="links">${link(view, esc(study.link) + '')}${link('#experiment/' + esc(ex.id), 'All ' + ex.runs.length + ' trials →')}</div></div></article>`;
}
// Supplemental observations never replace the archived grades.
const replay = window.MB.controls_replay;
const hasReplay = (r) => replay?.results.some((e) => e.run === r.id);
const replayUrl = (r) => '#controls/' + esc(r.id) + '/namespace';
function controls(id, layout) {
  if (!replay) return explore();
  const names = { core: 'Core only', mapped: 'Standard imports', namespace: 'Custom export' };
  const labels = Object.keys(names);
  const primary = replay.results.find((e) => e.observation.render) || replay.results[0];
  const programs = unique(replay.results.map((e) => e.run))
    .map(run)
    .sort(
      (a, b) => conf(a).sample_seed - conf(b).sample_seed || docs(conf(a)).localeCompare(docs(conf(b))),
    );
  const get = (rid, key) => replay.results.find((e) => e.run === rid && e.layout === key);
  let picked = programs.find((r) => r.id === id) || run(primary.run);
  let mode = labels.includes(layout) ? layout : primary.layout;
  const label = (r) => 'Seed ' + conf(r).sample_seed + ' · ' + docs(conf(r)) + ' guide';
  const tally = (key) => replay.summary[key];
  const count = (k, n) => tally(k)[n] + ' / ' + tally(k).attempts;
  root.innerHTML =
    '<div class="page"><a class="link" href="#findings">← All findings</a></div>' +
    head(
      'What did the missing add-on change?',
      'We replayed the same nine JavaScript files under three setups. The model wrote each file once. All original results remain unchanged.',
      'Three.js · supplemental replays',
    ) +
    `<div class="replay-grid">${labels.map((key) => `<article class="panel"><div class="label">${names[key]}</div><h2>${count(key, 'runtime')} started cleanly</h2><div>${count(key, 'render')} had a nonuniform image</div></article>`).join('')}</div>
    <p class="note">The standard import map exposes the official OrbitControls add-on. The custom version also exports it on the THREE namespace that eight files expected. The ninth requested a separate package.</p>
    <section class="study replay-form">
      <label class="field"><span>Model output</span><select id="replay-run">${programs.map((r) => option(r.id, label(r), r === picked)).join('')}</select></label>
      <label class="field"><span>Library setup</span><select id="replay-mode">${labels.map((key) => option(key, names[key], key === mode)).join('')}</select></label>
      <a id="replay-original" class="link" href="${detail(picked)}">Original trial and source</a>
    </section>
    <div id="replay-evidence" aria-live="polite"></div>
    <div class="head">${h('All nine modules', 'Select any observation')}</div>
    ${table(
      ['Model output', ...Object.values(names)],
      programs.map((r) => [
        esc(label(r)),
        ...labels.map((key) => {
          const o = get(r.id, key).observation;
          return link(
            '#controls/' + esc(r.id) + '/' + key,
            pulse(o.render ? 'visible' : o.runtime ? 'uniform' : 'runtime_error'),
          );
        }),
      ]),
      'by-seed replay-table',
    )}
    <article class="paper"><h3>How to read this replay</h3><p>This is a follow-up to repeated initialization errors. The experiment changes the starter after generation. Neither setup repairs the model’s file. All nine scripts ran in a separate offline worker for each setup. A nonuniform image is a minimal rendering check. It cannot verify walking, rotation, switching or quality.</p><p>Under the custom export, the only nonuniform scene shows a cropped red cylinder over a gray box. All 27 image pairs were byte-identical before and after the key sequence. These runs added no gameplay points or independent trials.</p>
    <div class="links">${link('controls-replay/replay.json', 'Replay log and frame hashes')}${link('#reproduce', 'Reproduce locally')}</div></article>`;
  function showEvidence() {
    picked = run($('#replay-run').value);
    mode = $('#replay-mode').value;
    const r = get(picked.id, mode),
      o = r.observation;
    $('#replay-original').href = detail(picked);
    const path = 'controls-replay/' + esc(picked.id) + '/' + mode + '/';
    const frame = (name, label) =>
      `<figure><figcaption class="label">${label}</figcaption><a href="${path + name}"><img width="960" height="600" src="${path + name}" alt="${esc(label)} · ${o.render ? 'nonuniform' : 'uniform'} browser capture"/></a></figure>`;
    $('#replay-evidence').innerHTML =
      `<div class="inline">${pulse(o.runtime ? 'runtime_ok' : 'runtime_error')}${pulse(o.render ? 'visible' : 'uniform')} <span class="mono">${r.frames['overview.png'] === r.frames['ground.png'] ? 'Identical frames' : 'Different frames'} · 960 × 600</span></div>
      ${o.errors.map((e) => `<p class="error">${esc(e)}</p>`).join('')}
      <div class="replay-frames">${frame('overview.png', 'Before input')}${frame('ground.png', 'After W and E')}</div>
      <p class="note">${o.render ? 'The frame shows nonuniform pixels. The two captures alone cannot establish gameplay.' : 'The flat frames are the recorded browser output. No render was detected.'}</p>`;
  }
  function chooseReplay() {
    showEvidence();
    history.replaceState(null, '', '#controls/' + picked.id + '/' + mode);
    root.dataset.route = location.hash;
  }
  $('#replay-run').onchange = chooseReplay;
  $('#replay-mode').onchange = chooseReplay;
  showEvidence();
}

function findings() {
  if (!studies.length) return explore();
  const supplements = window.MB.supplements || [];
  const files = [
    ['trials.csv', 'Trial table'],
    ['checks.csv', 'Checks by turn'],
    ['calls.csv', 'Model calls'],
    ['COLUMNS.md', 'Data dictionary'],
    ['edits.csv', 'Reconstructed edits'],
    ['summary.json', 'Grouped metrics'],
    ['transitions.json', 'Before and after checks'],
    ['SHA256SUMS', 'Archive hashes'],
  ];
  for (const name of supplements)
    files.push([
      name,
      {
        'PILOT_RESULTS.md': 'Pilot results',
        'RAILWAY_REVIEW.md': 'Railway correction',
        'STARTING_FLOOR.md': 'Starting floor replay',
        'source-audits.json': 'Parser rechecks',
        'independent-audits.json': 'Regrades',
        'field-plan.json': 'Study plan',
        'FIELD_PROTOCOL.md': 'Study protocol',
        'FARM_PROTOCOL.md': 'Farm protocol',
        'farm-plan.json': 'Farm study plan',
        'AXES_PROTOCOL.md': 'Coordinate study protocol',
        'axes-plan.json': 'Coordinate study plan',
        'family-plan.json': 'Model family plan',
        'FAMILY_PROTOCOL.md': 'Model family protocol',
        'probe-controls.json': 'Grader controls',
      }[name] || name,
    ]);
  const rows = Object.values(experiments)
    .sort((a, b) => b.started.localeCompare(a.started))
    .map((ex) => {
      const trial = run(ex.runs[0]),
        rows = ex.runs.map(run);
      return [
        link('#experiment/' + esc(ex.id), esc(ex.id)),
        esc(trial.kind),
        esc(ex.suite?.id || task(trial).title),
        esc(unique(rows.map((r) => conf(r).model)).join(' / ')),
        esc(unique(rows.map((r) => condition(conf(r)))).join(' / ')),
        ex.runs.length,
        link(expFile(trial), 'ZIP'),
      ];
    });
  root.innerHTML =
    head(
      'What the pilots found',
      'These local studies cover working scenes, failed attempts and source checks. Virtual Matter scripts were parsed offline. No hosted comparison, visual preference ranking or dollar-cost estimate is available.',
      'Research notes · ' + esc(studies.length) + ' comparisons and pilots',
    ) +
    `<div class="links"><a href="pilots/index.html">Printable report</a><a href="downloads/report.html">All experiment tables</a></div>
    <div class="study"><div><h2>Read the underlying evidence</h2><div class="links">${files.map(([url, label]) => fileLink(url, esc(label))).join('')}</div></div></div>
    ${replay ? `<article class="paper finding-summary"><div class="eyebrow">Three.js · controlled replay of a setup change</div><h3>Eight started cleanly. One produced a visible image.</h3><p>We replayed nine identical files across three library setups. Adding a custom export removed eight startup errors. Seven of those eight programs still displayed a flat color.</p><a class="link" href="#controls">Inspect all 27 replays</a></article>` : ''}
    <p class="note">Each image or source excerpt shows an individual case. Each study links to its full allocation, including failures. Technical instructions, toolkits and task versions differ across studies.</p>
    ${studies.map(findingCard).join('')}
    <div class="head">${h('All experiments', 'Complete collection')}</div>${note()}
    ${table(['Experiment', 'Type', 'Task or suite', 'Model', 'Workflow / guide', 'Trials', 'Archive'], rows)}
    <div class="links">${link('#method', 'Methodology')}${link('#reproduce', 'Reproduce these runs')}</div>`;
}

function home() {
  if (fieldReport) return homeStudy();
  const modelRuns = runs.filter((r) => r.kind === 'model');
  const recent = modelRuns.filter((r) => r.experiment === modelRuns[0]?.experiment);
  const axis = unique(recent.map((r) => docs(conf(r)))).length > 1 ? ' · Technical guide test' : '';
  const breakdown = unique(recent.map((r) => r.status))
    .map((k) => {
      const count = recent.filter((r) => r.status === k).length;
      const outcome = k === 'success' ? 'pass' : show(k);
      const plural =
        count === 1 ? '' : k === 'success' ? 'es' : /(error|failure|timeout)$/.test(k) ? 's' : '';
      return count + ' ' + outcome + plural;
    })
    .join(' · ');
  const example = recent.find(hasWorld) || recent[0];
  const pairedSources = recent.some((r) => conf(r).vm_source_only);
  const sourcePair = pairedSources && recent.some((r) => conf(r).environment === 'threejs');
  const jsOnly =
    !pairedSources &&
    recent.length &&
    recent.every((r) => conf(r).track === 'practical' && conf(r).environment === 'threejs');
  const recentLabel = sourcePair
    ? 'Source comparison'
    : pairedSources
      ? 'Lua source checks'
      : jsOnly
        ? 'JavaScript runtime checks'
        : recent.filter((r) => r.status === 'success').length + ' of ' + recent.length + ' passed';
  const recentNote = sourcePair
    ? 'Lua and JavaScript syntax checked offline. Only JavaScript had a runtime test.'
    : pairedSources
      ? 'Offline syntax checks. No editor or hosted runtime was used.'
      : jsOnly
        ? recent.filter((r) => r.grade.execution.runtime).length +
          ' of ' +
          recent.length +
          ' started without errors. Player behavior remains untested.'
        : breakdown;
  const summary = [
    ['Task briefs', stats.length],
    ['Recorded trials', runs.length],
    ['World previews', runs.filter(hasWorld).length],
    ['Model trials', runs.filter((r) => r.kind === 'model').length],
  ];
  root.innerHTML = `<section class="hero"><div>${tag('Interactive 3D benchmark · v' + esc(setup.version))}
 <h1>Can AI agents build <em>playable worlds?</em></h1>
 <p>How much does the development environment matter? Try the worlds, see what broke and trace each result to the prompt and the tests.</p>
 <div class="inline"><a class="btn" href="#explore">Explore results</a>${studies.length ? '<a href="#findings" class="link">Read the findings</a>' : '<a href="#method" class="link">How it works</a>'}</div></div>
 <div class="hero-art" id="featured">${feature()}</div></section>
 <div class="stats">${summary.map(([n, v]) => `<div class="stat"><small>${n}</small><b>${v}</b></div>`).join('')}</div>
 ${note()}
 ${recent.length ? `<section class="study"><div>${tag('Latest model experiment · ' + esc(unique(recent.map((r) => conf(r).model)).join(' / ')) + axis)}<h3>${title(example)} &nbsp; / &nbsp; ${recentLabel}</h3><span>${recentNote}</span></div><div class="inline"><a href="#experiment/${esc(example.experiment)}" class="btn thin">${recent.length === 1 ? 'Inspect experiment' : 'Compare all ' + recent.length + ' trials'}</a>${recent.some(hasReplay) ? '<a href="#controls" class="link">Test the library setup</a>' : '<a href="#history" class="link">All cohorts</a>'}</div></section>` : ''}
 ${farmLink()}
 ${lookLink()}
 <section><div class="head">${h('World gallery', 'Inside the trials')}<a class="link" href="#explore">All results (${runs.length})</a></div>
 <div class="grid">${featured.map(card).join('')}</div></section>
 <section><div class="head">${h('Latest results', 'Trial log')}<a class="link" href="#history">Progress over time</a></div>${results(runs.slice(0, 8))}</section>`;
}

const fields = {
  Environment: (r) => env(conf(r)),
  Model: (r) => conf(r).model,
  Task: (r) => task(r).title,
  Category: (r) => task(r).categories,
  Workflow: (r) => conf(r).workflow,
  Guide: (r) => docs(conf(r)),
  'SDK version': (r) => conf(r).sdk,
  Date: (r) => r.started.slice(0, 10),
  Outcome: (r) => r.status,
  Track: (r) => conf(r).track,
  Origin: (r) => origin(r),
};
const values = (key, r) => [fields[key](r)].flat().map(String);
const visibleFields = ['Task', 'Model', 'Origin'];
const otherFields = Object.keys(fields).filter((key) => !visibleFields.includes(key));
function searchTrial(r, text) {
  if (!text) return true;
  const c = conf(r);
  const number = text.match(/^(?:seed[ =]+)?(\d{1,10})$/);
  if (number) return c.sample_seed != null && Number(number[1]) === c.sample_seed;
  if (/^[0-9a-f]{8,64}$/.test(text) && r.steps.some((s) => s.source_sha256?.startsWith(text))) return true;
  const terms = [
    r.id,
    task(r).title,
    c.task,
    c.model,
    nameOf(c.model),
    c.variant,
    c.workflow,
    docs(c),
    origin(r),
    env(c),
    r.status,
  ];
  return terms.some((v) => String(v).toLowerCase().includes(text));
}
function explore(preset = '', query = '') {
  const params = new URLSearchParams(query);
  const filters = {};
  let text = (params.get('find') || '').slice(0, 128);
  let preview = params.get('preview') === '1',
    models = params.get('models') === '1';
  if (preset === 'field') filters.Origin = 'Field study';
  if (preset === 'axes') filters.Origin = 'Coordinate study';
  if (preset === 'family') filters.Origin = 'Model families';
  if (preset === 'farm') filters.Origin = 'Farm pilot';
  if (preset === 'controls') filters.Origin = 'Authored control';
  if (preset === 'q')
    for (const [k, v] of params) {
      if (Object.hasOwn(fields, k) && runs.some((r) => values(k, r).includes(v))) filters[k] = v;
    }
  let tableMode = params.get('view') === 'table';
  function remember() {
    const choices = new URLSearchParams(Object.entries(filters).filter(([, v]) => v));
    if (text.trim()) choices.set('find', text.trim());
    if (preview) choices.set('preview', '1');
    if (models) choices.set('models', '1');
    if (tableMode) choices.set('view', 'table');
    history.replaceState(null, '', choices.size ? '#explore/q/' + choices : '#explore');
    root.dataset.route = location.hash;
  }
  const selectFields = (keys) =>
    keys
      .map(
        (k) =>
          `<label class="field"><span>${k}</span><select data-filter="${k}">${
            option('', 'All') +
            unique(runs.flatMap((r) => values(k, r)))
              .sort()
              .map((v) => option(v, v.replaceAll('_', ' '), filters[k] === v))
              .join('')
          }</select></label>`,
      )
      .join('');
  const active = () => otherFields.filter((k) => filters[k]).length;
  const controlCount = runs.filter((r) => r.kind === 'fixture').length;
  root.innerHTML = `<div class="trials-heading">
    <div><h1>Results explorer</h1>
    <p>${runs.length - controlCount} model trials and ${controlCount} <a href="#explore/controls">authored controls</a>. <span id="sort-order"></span></p></div>
    ${studies.length ? `<div class="links">${visualPairs.length ? link('#look', 'Blind comparison') : ''}${fieldReport ? link('#field/data', 'Study data') : link('#findings', 'Findings')}<a href="trials.csv" download>Trials CSV</a></div>` : ''}
    </div>
    <section class="panel trial-filters" aria-label="Filter trials">
      <div class="top-filters"><label class="field trial-query"><span>Find a trial</span>
      <input id="find-trial" type="search" autocapitalize="off" autocomplete="off" spellcheck="false" maxlength="128" placeholder="Trial ID, seed or source hash" value="${esc(text)}"></label>
      ${selectFields(visibleFields)}</div>
      <div class="filter-options">
        <label><input id="only-models" type="checkbox" ${models ? 'checked' : ''}> Model trials only</label>
        <label><input id="only-preview" type="checkbox" ${preview ? 'checked' : ''}> Has 3D preview</label>
        <button id="other-filters" type="button" aria-expanded="${!!active()}" aria-controls="more-filters"></button>
        <button class="btn thin" id="clear">Clear filters</button></div>
      <div id="more-filters" ${active() ? '' : 'hidden'}>${selectFields(otherFields)}</div>
    </section>
 <div class="head trial-count"><h2 class="compact" id="count" aria-live="polite"></h2><div class="chips"><button id="grid">Gallery</button><button id="table">Table</button></div></div><div id="matches"></div>`;
  function update() {
    const term = text
      .trim()
      .toLowerCase()
      .replace(/\.zip$/, '');
    const rs = runs.filter(
      (r) =>
        (!models || r.kind === 'model') &&
        (!preview || hasWorld(r)) &&
        searchTrial(r, term) &&
        Object.entries(filters).every(([k, v]) => !v || values(k, r).includes(v)),
    );
    $('#other-filters').textContent =
      ($('#more-filters').hidden ? 'More filters' : 'Fewer filters') +
      (active() ? ' (' + active() + ')' : '');
    $('#count').textContent = rs.length + ' of ' + runs.length + ' trials';
    $('#sort-order').textContent = tableMode ? 'Newest trials first.' : '3D previews first.';
    $('#grid').setAttribute('aria-pressed', String(!tableMode));
    $('#table').setAttribute('aria-pressed', String(tableMode));
    $('#grid').className = tableMode ? '' : 'on';
    $('#table').className = tableMode ? 'on' : '';
    const rank = (r) =>
      fieldTrials.has(r.id) && hasWorld(r)
        ? 0
        : hasWorld(r) && r.kind === 'model'
          ? 1
          : hasWorld(r)
            ? 2
            : 3;
    const previews = [...rs].sort((a, b) => rank(a) - rank(b));
    $('#matches').innerHTML = rs.length
      ? tableMode
        ? results(rs)
        : `<div class="grid">${previews.map(card).join('')}</div>`
      : '<div class="empty">No trials match. Clear a filter or search for a different trial.</div>';
  }
  $('#other-filters').onclick = () => {
    const list = $('#more-filters');
    list.hidden = !list.hidden;
    $('#other-filters').setAttribute('aria-expanded', String(!list.hidden));
    update();
  };
  const search = $('#find-trial');
  search.oninput = () => {
    text = search.value;
    remember();
    update();
  };
  $('#only-models').onchange = (e) => {
    models = e.target.checked;
    remember();
    update();
  };
  $('#only-preview').onchange = (e) => {
    preview = e.target.checked;
    remember();
    update();
  };
  $$('[data-filter]').forEach(
    (s) =>
      (s.onchange = () => {
        filters[s.dataset.filter] = s.value;
        remember();
        update();
      }),
  );
  $('#clear').onclick = () => {
    for (const k of Object.keys(filters)) delete filters[k];
    text = '';
    preview = models = false;
    remember();
    explore('q', tableMode ? 'view=table' : '');
    $('#find-trial').focus({ preventScroll: true });
  };
  $('#grid').onclick = () => {
    tableMode = false;
    remember();
    update();
  };
  $('#table').onclick = () => {
    tableMode = true;
    remember();
    update();
  };
  update();
}

// Each turn links to its own recorded evidence. Only validated scene data gets a live preview.
// Compare incoming tests on consecutive versions without overwriting original grades.
const transitions = new Map((window.MB.transitions || []).map((s) => [s.run + '/' + s.turn, s]));
function changesFor(r, s) {
  const row = transitions.get(r.id + '/' + s.turn);
  if (
    !row ||
    row.after_sha256 !== s.source_sha256 ||
    row.before_sha256 !== r.steps[s.turn - 2]?.source_sha256
  )
    return '';
  const labels = {
    already_passed: 'Passed before this edit',
    new_pass: 'New pass since previous turn',
    lost: 'Passed before, now failed',
    still_failed: 'Failed before and after',
    manual: 'Human review required',
    inconclusive: 'Insufficient evidence',
  };
  return `<div class="delta"><b>Incoming checks on both versions</b>
  ${row.requirements.map((req) => `<div><span>${esc(req.id)}</span> ${esc(labels[req.change])}</div>`).join('')}
  <a class="link" href="transitions.json" download>Before and after evidence</a></div>`;
}
const behaviorStatus = (step, check) =>
  ['build', 'runtime', 'render', 'connection'].every((k) => step.grade.execution[k] === true)
    ? check.status
    : 'unobserved';

function behaviorMap(r) {
  if (!r || r.steps.length < 2) return '';
  const marks = { pass: '✓', fail: '×', review: '?', unobserved: '–' };
  const last = r.steps.at(-1).grade.checks;
  const header = r.steps.map((s) => `<th scope="col">${s.turn}</th>`).join('');
  const rows = last
    .map((c) => {
      const cells = r.steps
        .map((s) => {
          const match = s.grade.checks.find((q) => q.id === c.id);
          if (!match) return '<td><span class="future" aria-label="Not requested">·</span></td>';
          const observed = behaviorStatus(s, match);
          const label = `Turn ${s.turn} · ${c.id} · ${observed}`;
          return `<td><button class="metric-cell ${esc(observed)}" data-select-turn="${s.turn - 1}" data-check="${esc(c.id)}" aria-label="${esc(label)}" title="${esc(label + ' · ' + evidence(match))}">${marks[observed]}</button></td>`;
        })
        .join('');
      return `<tr><th scope="row" title="${esc(c.criterion)}">${esc(c.id)}</th>${cells}</tr>`;
    })
    .join('');
  return `<section class="matrix panel">
  <div class="inline"><div>${tag('Behavior by turn')}<h3>Which checks survived?</h3></div>
  <a class="link" href="${detail(r)}">Inspect trial</a></div>
  <p>Each column is a saved version. Select a result to inspect its evidence. A dot means the requirement had yet to be issued. A dash means the program did not run through the test.</p>
  <div class="legend"><span>✓ &nbsp; Passed</span><span>× &nbsp; Failed</span><span>? &nbsp; Needs review</span><span>– &nbsp; Unobserved</span></div>
  <div class="matrix-scroll"><table aria-label="Original functional evidence by turn"><thead><tr><th scope="col">Criterion</th>${header}</tr></thead><tbody>${rows}</tbody></table></div></section>`;
}

function timeline(r) {
  if (!r || r.steps.length < 2) return '';
  const attempts = r.steps.map((s) =>
    r.attempt_log?.find((o) => o.turn === s.turn && o.attempt === s.attempts),
  );
  const items = r.steps
    .map((s, i) => {
      const image = attempts[i]?.captures?.overview;
      return `<button type="button" class="turn" data-turn="${i}" aria-label="View turn ${s.turn}" aria-pressed="${i === r.steps.length - 1}">
    ${image ? `<img loading="lazy" src="${path(r) + esc(image)}" alt="">` : ''}
    <span>${String(s.turn).padStart(2, '0')}</span></button>`;
    })
    .join('');
  const last = r.steps.length - 1;
  return `<section class="timeline panel" data-run="${esc(r.id)}">
  <div class="inline"><div>${tag('Saved snapshots · ' + esc(r.kind))}<h2>${title(r)} over ${r.steps.length} turns</h2></div>
  <div class="inline">${window.MB.edit_table && ['edits', 'assembly'].includes(conf(r).workflow) ? '<a href="edits.csv" download class="link">Edit records</a>' : ''}<a class="link" href="${expFile(r)}">Experiment ZIP</a></div></div>
  <div class="sequence" role="group" aria-label="Turn snapshots">${items}</div>
  <div class="version" aria-live="polite">${turnPanel(r, last)}</div></section>`;
}
function turnPanel(r, i) {
  const s = r.steps[i],
    g = s.grade,
    history = g.preservation;
  const o = r.attempt_log?.find((a) => a.turn === s.turn && a.attempt === s.attempts);
  const root = path(r),
    folder = root + esc(s.artifact) + '/';
  const image = o?.captures?.overview;
  const totals = history.previous_passes;
  const geom = s.geometry;
  const facts = [
    ['Verified', g.passed + ' / ' + g.total],
    [
      'Prior passes retained',
      totals ? history.retained.length + ' / ' + totals : i ? 'No prior passes' : 'Initial build',
    ],
    [
      'Unchanged parts',
      geom?.previous_parts && geom?.unchanged_parts != null
        ? geom.unchanged_parts + ' / ' + geom.previous_parts
        : '—',
    ],
    ['Turn time', time(s.seconds)],
    ['Inference', r.metrics.cost_kind === 'no_inference' ? 'No inference' : usd(s.usd)],
    ['Errors to date', s.cumulative_errors],
    ['Latest request', String(g.latest).replaceAll('_', ' ')],
    ['Full scene', String(g.status).replaceAll('_', ' ')],
  ];
  return `<div class="frame">${image ? `<img src="${root + esc(image)}" alt="Turn ${s.turn} overview">` : '<p class="empty">Capture unavailable</p>'}
   ${o?.source === 'world.json' ? play(r, true, folder) : ''}</div>
   <div class="change"><div class="inline"><h3>Turn ${s.turn} of ${r.steps.length}</h3> ${pulse(g.execution.build && g.execution.render && g.execution.runtime ? g.latest : g.status)}</div>
   <p>${esc(task(r).turns[i].prompt)}</p>
   <div class="data">${facts.map(([k, v]) => `<div><span class="label">${k}</span>${esc(v)}</div>`).join('')}</div>
   ${o?.edit_error ? `<p class="error">Edit rejected · ${esc(o.edit_error)}. Previous source retained.</p>` : ''}
   ${changesFor(r, s)}
   <div class="links">${link(folder + 'grade.json', 'Criteria and evidence')}${o?.response ? link(folder + 'response.txt', 'Model output') : ''}${o?.tools ? link(folder + 'tools.json', 'Tools') : ''}${o?.source ? link(folder + esc(o.source), 'Turn source') : ''}
   ${o?.trace ? link(folder + 'observation.json', 'Trace') : ''}</div></div>`;
}

function compare(id, other) {
  const a = run(id);
  if (!a) return explore();
  const peers = runs.filter((r) => conf(r).task_sha256 === conf(a).task_sha256);
  const b =
    peers.find((r) => r.id === other && r !== a) ||
    peers.find(
      (r) =>
        r.experiment === a.experiment &&
        r !== a &&
        conf(r).sample_seed === conf(a).sample_seed &&
        (condition(conf(r)) !== condition(conf(a)) ||
          conf(r).model !== conf(a).model ||
          env(conf(r)) !== env(conf(a))),
    ) ||
    peers.find((r) => env(conf(r)) !== env(conf(a))) ||
    peers.find((r) => r !== a);
  const t = task(a);
  function panel(r, side) {
    const c = conf(r),
      g = r.grade,
      m = r.metrics,
      base = path(r),
      e = g.execution,
      ex = experiments[r.experiment];
    const options = peers
      .map((q) =>
        option(
          q.id,
          [
            env(conf(q)),
            conf(q).model,
            condition(conf(q)),
            conf(q).track,
            conf(q).sample_seed == null ? 'unseeded' : 'seed ' + conf(q).sample_seed,
            q.id.slice(-5),
            q.experiment.slice(4, 9),
          ].join(' / '),
          q === r,
        ),
      )
      .join('');
    const metrics = [
      ...(e.compiler
        ? [
            ['Parser', esc(e.compiler)],
            ['Syntax', e.syntax ? 'Accepted' : 'Rejected'],
            ['Rendering', e.render == null ? 'Untested' : e.render ? 'Detected' : 'Absent'],
          ]
        : []),
      ['Build', e.build == null ? 'Unknown' : e.build ? 'Pass' : 'Fail'],
      ['Runtime', e.runtime == null ? 'Untested' : e.runtime ? 'Pass' : 'Fail'],
      ['Guest access', e.publication == null ? 'Unverified' : e.publication ? 'Pass' : 'Fail'],
      ['Wall time', time(m.wall_seconds)],
      ['Inference', cost(m)],
      ['Tokens in / out', m.input_tokens == null ? 'Unknown' : m.input_tokens + ' / ' + m.output_tokens],
      ['Tool calls', m.tool_calls],
      ['Revisions', r.attempt_log?.filter((x) => x.attempt > 1).length ?? m.retries],
      ['Visual review', r.ratings?.visual ? r.ratings.visual.count + ' reviews' : 'Unrated'],
    ];
    const log = r.steps.at(-1),
      trace = log ? base + log.artifact + '/observation.json' : '';
    const files = [
      ['#experiment/' + esc(r.experiment), 'Full experiment'],
      [base + 'result.json', 'Record'],
      [base + 'task.json', 'Brief'],
      [base + 'events.json', 'Execution log'],
      [expFile(r), 'Experiment ZIP'],
    ];
    if (trace && r.attempt_log?.some((t) => t.path === log.artifact && t.trace))
      files.unshift([trace, 'Probe trace']);
    if (r.source) files.unshift([base + r.source, 'Source']);
    if (hasReplay(r)) files.unshift([replayUrl(r), 'Replay with alternate library setups']);
    const route = (ex.routes[c.task] || []).filter(Boolean).join('\n');
    return `<article class="compare panel">
    <label class="field"><span>${side} · Select trial</span><select data-side="${side}">${options}</select></label>
    <div class="inline">${pulse(r.status)}<span class="mono">${esc(r.kind)} / ${esc(r.id)}</span></div>
    ${
      sourceText(r)
        ? rawCard(r) +
          (r.captures.length
            ? `<details class="only-capture" ${e.render ? 'open' : ''}><summary>Browser captures · ${e.render ? 'render detected' : 'no render detected'}</summary><div class="frame"><img src="${base}overview.png" alt="${title(r)} browser capture"></div><div class="chips">${r.captures.map((v) => `<button data-img="${base + v}.png" class="${v === 'overview' ? 'on' : ''}">${esc(v)}</button>`).join('')}</div></details>`
            : '')
        : r.captures.length
          ? `<div class="frame"><img src="${base}overview.png" alt="${title(r)} capture">${hasWorld(r) ? play(r, true) : ''}</div>
    <div class="chips">${r.captures.map((v) => `<button data-img="${base + v}.png" class="${v === 'overview' ? 'on' : ''}">${esc(v)}</button>`).join('')}</div>`
          : '<p class="empty">No public screenshot or playable artifact for this trial.</p>'
    }
    ${c.vm_source_only ? '<p class="note">Source only. No editor, engine execution or player input.</p>' : ''}
    <div class="metrics">${metrics.map(([k, v]) => `<div><span class="label">${k}</span>${v}</div>`).join('')}</div>
    <p class="mono">SDK ${esc(c.sdk)} · ${c.sample_seed != null ? 'seed ' + esc(c.sample_seed) + ' · ' : ''}${esc(c.variant)} · ${esc(c.track)} · ${esc(c.seconds)} s / ${usd(c.max_cost)} limit</p>
    ${g.errors.map((err) => `<p class="error">${esc(typeof err === 'string' ? err : JSON.stringify(err))}</p>`).join('')}
    <h2 class="compact">${c.vm_source_only ? 'Player checks untested' : totals(r)}</h2>
    ${reviewLink(r.id)}${floorTrialLink(r.id)}
    ${g.checks.map((x) => `<div class="check">${pulse(x.status)}<div>${esc(x.criterion)}<small>${esc(evidence(x))}</small></div></div>`).join('')}
    ${Object.entries(r.ratings || {})
      .map(
        ([layer, votes]) =>
          `<details><summary>${esc(layer)} · ${votes.count} human reviews</summary>${table(
            ['Dimension', 'Mean / 5'],
            Object.entries(votes.dimensions).map(([name, value]) => [esc(name), Number(value).toFixed(2)]),
          )}</details>`,
      )
      .join('')}
    <h3>Artifacts &amp; evidence</h3>
    <div class="links">${files.map(([url, label]) => link(url, label)).join('')}</div>
    ${
      r.attempt_log?.length
        ? `<details ${r.status === 'timeout' ? 'open' : ''}><summary>All ${r.attempt_log.length} generation attempts</summary>${r.attempt_log
            .map((o) => {
              const prefix = base + o.path + '/';
              return `<p>Turn ${o.turn} · attempt ${o.attempt} &nbsp; ${pulse(o.status)}${o.edit_error ? ' · ' + esc(o.edit_error) : ''}</p><div class="links">${o.source ? link(prefix + o.source, 'Source') : ''}${o.trace ? link(prefix + 'observation.json', 'Trace') : ''}${o.calls ? link(prefix + 'calls.json', 'Model calls') : ''}${o.response ? link(prefix + 'response.txt', 'Model output') : ''}${o.tools ? link(prefix + 'tools.json', 'Tools') : ''}</div>`;
            })
            .join('')}</details>`
        : ''
    }
    ${
      r.steps.length > 1
        ? `<h3>Version history</h3>${table(
            ['Turn', 'Time', 'Verified', 'Retention', 'Preview'],
            r.steps.map((s) => {
              const src = base + s.artifact + '/';
              return [
                link(src + 'grade.json', 'Turn ' + s.turn),
                time(s.seconds),
                s.grade.passed + '/' + s.grade.total,
                pct(s.grade.preservation.retention),
                r.attempt_log?.some((o) => o.path === s.artifact && o.source === 'world.json')
                  ? link(src + 'play.html', 'Play')
                  : '—',
              ];
            }),
          )}`
        : ''
    }
    <details><summary>Technical instructions</summary><pre>${esc(ex.instructions[c.guide_key || c.environment])}\n${esc(route)}</pre></details>
    <details><summary>Configuration &amp; hardware</summary><pre>${esc(JSON.stringify({ configuration: c, host: ex.host, telemetry: m.telemetry }, null, 2))}</pre></details>
    <details><summary>Reproduce this experiment</summary>${copy(r.command)}<p>${link('#reproduce', 'Install and verify the runner')} before running any commands. Review estimates and use an isolated test service where applicable.</p></details>
   </article>`;
  }
  root.innerHTML =
    `<div class="page"><a class="link" href="#explore">← All trials</a></div>` +
    head(
      title(a),
      esc(t.categories.join(' · ')) + ' &nbsp; / &nbsp; Difficulty ' + t.difficulty + ' of 5',
      'Task ' + esc(t.number) + ' / v' + esc(t.version),
    ) +
    `${timeline(a)}
 <div class="paper">${t.turns.length > 1 ? '<details><summary>All original requests</summary>' : '<h2 class="brief-title">Original brief</h2>'}${t.turns.map((tr, i) => `<p>${t.turns.length > 1 ? `<b>${i + 1}.</b> ` : ''}${esc(tr.prompt)}</p>`).join('')}
 ${t.turns.length > 1 ? '</details>' : ''}<details><summary>Review protocol &amp; visual rubric</summary><p>${esc(t.evaluation)}</p><p>${esc(t.rubric.join(' · '))}</p></details></div>
 ${b && conf(b).track !== conf(a).track ? '<p class="review-text">These tracks supply different tools. Treat this as inspection only.</p>' : ''}
 <div class="split ${b ? '' : 'one'}">${panel(a, 'A')}${b ? panel(b, 'B') : ''}</div>`;
  $$('[data-side]').forEach(
    (s) =>
      (s.onchange = () => {
        const ids = $$('[data-side]').map((n) => n.value);
        location.hash = 'task/' + ids.join('/');
      }),
  );
}
function experimentPage(id) {
  const ex = experiments[id];
  if (!ex || !Array.isArray(ex.runs)) return explore();
  const rs = ex.runs.map(run),
    cohort = groups.filter((g) => g.experiment === id);
  const first = rs[0],
    same = (name) => unique(rs.map((r) => conf(r)[name])).length === 1;
  const docStudy = same('model') && same('workflow') && unique(rs.map((r) => docs(conf(r)))).length > 1;
  const modelStudy =
    same('workflow') &&
    same('documentation') &&
    !same('model') &&
    same('agent') &&
    rs.every((r) => r.kind === 'model');
  const sourceStudy = rs.some((r) => conf(r).vm_source_only);
  const jsDiagnostics = rs.every(
    (r) => conf(r).track === 'practical' && conf(r).environment === 'threejs' && r.kind === 'model',
  );
  const environmentStudy = same('model') && same('agent') && same('workflow') && !same('environment');
  const level = (r) =>
    environmentStudy
      ? env(conf(r))
      : docStudy
        ? docs(conf(r))
        : modelStudy
          ? conf(r).model
          : conf(r).workflow;
  const levels = unique(rs.map(level)).sort();
  const seeds = unique(rs.map((r) => conf(r).sample_seed)).sort((a, b) => a - b);
  const matched =
    levels.length > 1 &&
    seeds.every(Number.isInteger) &&
    (environmentStudy || (same('environment') && same('sdk'))) &&
    ['task_sha256', 'track', 'seconds', 'max_cost', 'assets', 'variant'].every(same) &&
    (modelStudy || same('model')) &&
    seeds.every((seed) =>
      levels.every(
        (flow) => rs.filter((r) => conf(r).sample_seed === seed && level(r) === flow).length === 1,
      ),
    );
  const interpretation = studies.find((note) => ex.runs.includes(note.run));
  const schedule = matched
    ? table(
        ['Sampling seed', ...levels.map(show)],
        seeds.map((seed) => [
          esc(seed),
          ...levels.map((flow) => {
            const r = rs.find((r) => conf(r).sample_seed === seed && level(r) === flow);
            return sourceStudy
              ? link(
                  detail(r),
                  pulse(
                    r.grade.execution.syntax == null
                      ? 'unknown'
                      : r.grade.execution.syntax
                        ? 'accepted'
                        : 'rejected',
                  ),
                )
              : link(detail(r), pulse(r.status)) + ' &nbsp; ' + time(r.metrics.wall_seconds);
          }),
        ]),
        'by-seed',
      )
    : '';
  const summary = table(
    [
      'Task',
      'Environment',
      'Model / workflow',
      'n',
      'First try',
      ...(cohort.some((g) => g.parser_observed) ? ['Syntax'] : []),
      'Build',
      'Runtime',
      'Success',
      '95% Wilson',
      'Checks',
      'Per success',
      'Retained',
    ],
    cohort.map((g) => {
      const c = g.configuration;
      return [
        esc(c.task),
        env(c),
        esc(c.model + ' / ' + condition(c)),
        g.n,
        pct(g.first_attempt_success_rate),
        ...(cohort.some((row) => row.parser_observed)
          ? [g.parser_observed ? g.parsed + '/' + g.parser_observed : '—']
          : []),
        c.vm_source_only ? '—' : g.builds + '/' + g.n,
        c.vm_source_only ? '—' : g.runtimes + '/' + g.n,
        c.vm_source_only ? '—' : g.successes + '/' + g.n,
        g.wilson95 ? g.wilson95.map(pct).join(' – ') : '—',
        c.vm_source_only ? '—' : g.passed + '/' + g.requirements,
        g.cost_kind.includes('no_inference') ? 'No inference' : usd(g.cost_per_success_usd),
        pct(g.cumulative_retention),
      ];
    }),
  );
  const hasModel = rs.some((r) => r.kind === 'model');
  const story = same('task_sha256') ? title(first) : esc(ex.suite?.id || 'Mixed tasks') + ' suite';
  const types = hasModel
    ? rs.every((r) => r.kind === 'model')
      ? 'Model experiment'
      : 'Mixed controls and model trials'
    : 'Authored engineering controls';
  const gallery = rs.filter((r) => r.captures.includes('overview') && r.grade.execution.render);
  const subtitle =
    unique(rs.map((r) => env(conf(r))))
      .map(esc)
      .join(' and ') +
    ' · ' +
    unique(rs.map((r) => conf(r).model))
      .map(esc)
      .join(', ') +
    ' · ' +
    esc(ex.started.slice(0, 10));
  const wins = rs.filter((r) => r.status === 'success').length;
  const options = Object.values(experiments)
    .sort((a, b) => b.started.localeCompare(a.started))
    .map((e) => {
      const r = run(e.runs[0]);
      return option(
        e.id,
        [
          e.started.slice(0, 16).replace('T', ' '),
          e.suite?.id || task(r).title,
          unique(e.runs.map((x) => conf(run(x)).model)).join(' + '),
          e.id,
        ].join(' / '),
        e.id === id,
      );
    })
    .join('');
  const counts = [
    ['Allocated trials', rs.length],
    ['Model calls', rs.reduce((n, r) => n + r.metrics.model_calls, 0)],
    sourceStudy
      ? ['Syntax accepted', rs.filter((r) => r.grade.execution.syntax).length + ' / ' + rs.length]
      : jsDiagnostics
        ? ['Runtime without errors', rs.filter((r) => r.grade.execution.runtime).length + ' / ' + rs.length]
        : ['Fully verified', wins + ' / ' + rs.length],
    ['Wall time · summed', time(rs.reduce((n, r) => n + r.metrics.wall_seconds, 0))],
  ];
  root.innerHTML =
    `<div class="page"><a class="link" href="#explore">← All results</a></div>` +
    head(story, subtitle, types) +
    `<section class="study">
 <label class="field"><span>Select experiment · UTC</span><select id="experiment">${options}</select></label>
 <a href="${expFile(first)}" class="btn thin" download>Experiment ZIP</a></section>
 <div class="stats">${counts.map(([k, v]) => `<div class="stat"><small>${k}</small><b>${v}</b></div>`).join('')}</div>
 <div class="note">${hasModel ? 'All recorded outcomes are included. A small sample cannot establish a general advantage.' : 'These authored controls exercise the harness. They do not measure model capability.'}
  ${rs.some((r) => r.metrics.cost_kind === 'local_unpriced') ? 'Local compute cost is unknown.' : ''}
  ${sourceStudy ? 'Lua files were parsed only. No engine execution or player checks took place.' + (environmentStudy ? ' The worker also attempted to run JavaScript that parsed. These runtime and wall-time measurements cannot rank the two environments.' : '') : jsDiagnostics ? 'Browser liveness is observable. All player behavior needs review.' : rs.some((r) => r.status === 'blocked') ? 'Blocked sessions are untested.' : ''}</div>
 ${id === railReview?.experiment ? railBanner() : ''}
 ${rs.some(hasReplay) ? '<p><a class="link" href="#controls">What changed with a different camera setup? See all 27 replays</a></p>' : ''}
 ${interpretation ? `<article class="paper finding-summary"><h2>${esc(interpretation.title)}</h2><p>${esc(interpretation.finding)}</p><p class="note">${esc(interpretation.limit)}</p><a class="link" href="#findings">More findings</a></article>` : ''}
 ${
   matched
     ? `<div class="head">${h(sourceStudy ? 'Did the file parse?' : 'Matched attempts', sourceStudy ? 'Paired syntax checks' : environmentStudy ? 'Environment comparison' : docStudy ? 'Documentation comparison' : modelStudy ? 'Model comparison' : 'Workflow comparison')}</div>${schedule}
 <p class="note">Select an outcome to inspect its evidence. Conditions in each row share a sampling seed. ${sourceStudy ? 'Syntax acceptance gives no credit for gameplay or SDK compatibility.' : 'Times include unsuccessful attempts.'}</p>`
     : ''
 }
 ${
   matched && docStudy
     ? `<article class="paper"><h3>What changed?</h3><p>The model receives the same creative brief and tool access. Compare the technical instructions supplied to each group below.</p>${levels
         .map((level) => {
           const job = conf(rs.find((r) => docs(conf(r)) === level));
           return `<details><summary>${esc(level)} · ${esc(job.documentation.slice(0, 12))}</summary><pre>${esc(ex.instructions[job.guide_key || job.environment])}</pre></details>`;
         })
         .join('')}</article>`
     : ''
 }
 <div class="head">${h('Configuration results', 'Experimental conditions')}</div>${summary}
 <p class="note">${cohort.some((g) => g.parser_observed) ? 'Syntax counts accepted files out of observed parser results. A dash means unmeasured. ' : ''}Build and runtime count confirmed final outcomes. Missing runtime evidence stays in the denominator for executable trials. The Wilson interval is descriptive. Cost per success includes failed attempts.</p>
 <div class="head">${h('All trials', 'Allocation order')}</div>${results(rs)}
 <article class="paper"><h3>Reproduce the allocation</h3>
 <p class="mono">${esc(ex.id)} · ${esc(ex.host.commit || 'No recorded commit')}${ex.host.dirty ? ' · Uncommitted changes' : ''}</p>
 ${copy(ex.command)}<p>${link('#reproduce', 'Read the setup guide')} before running any command. Check credentials, costs and hosted service scope.</p></article>
 ${gallery.length ? `<div class="head">${h('Captured worlds', 'Available renders')}</div><div class="grid">${gallery.map(card).join('')}</div>` : ''}`;
  $('#experiment').onchange = (e) => (location.hash = 'experiment/' + e.target.value);
}

function chart(title, values, fmt, axis, minimum = 0, scatter = false) {
  const pts = values.filter((p) => p[1] != null && p[0] != null);
  const caption = `<h3>${esc(title)}</h3><div class="note">${esc(axis)}</div>`;
  if (!pts.length) return '';
  const max = Math.max(minimum, 0.001, ...pts.map((p) => p[1])),
    lo = Math.min(...pts.map((p) => p[0])),
    hi = Math.max(...pts.map((p) => p[0]));
  const x = (v) => (hi === lo ? 242 : 60 + (369 * (v - lo)) / (hi - lo)),
    y = (v) => 164 - (140 * v) / max;
  const dots = pts
    .map(
      ([a, b, label]) =>
        `<circle cx="${x(a)}" cy="${y(b)}" r="5"><title>${esc(label)} · ${fmt(b)}</title></circle>`,
    )
    .join('');
  const line = scatter
    ? ''
    : `<polyline class="series" points="${pts.map(([a, b]) => x(a) + ',' + y(b)).join(' ')}"/>`;
  const grid = [0, max / 2, max]
    .map(
      (v) =>
        `<text x="0" y="${y(v) + 4}">${fmt(v)}</text><line x1="58" x2="434" y1="${y(v)}" y2="${y(v)}" class="gridline"/>`,
    )
    .join('');
  return `<div class="panel figure">${caption}<svg viewBox="0 0 450 196" role="img" aria-label="${esc(title + ' ' + pts.map((p) => p[2] + ' ' + fmt(p[1])).join(', '))}">${grid + line + dots}
 <text x="60" y="188">${esc(pts[0][2])}</text>${pts.length > 1 ? `<text x="432" y="188" text-anchor="end">${esc(pts.at(-1)[2])}</text>` : ''}</svg></div>`;
}
function historyPage(requested) {
  const groupsByKey = new Map();
  for (const r of runs.slice().reverse()) {
    const c = conf(r),
      key = [
        task(r).title + ' v' + c.task_version,
        c.environment,
        c.track,
        c.model,
        condition(c),
        c.seconds + 's',
        usd(c.max_cost),
        c.task_sha256.slice(0, 6),
      ].join(' · ');
    if (!groupsByKey.has(key)) groupsByKey.set(key, []);
    groupsByKey.get(key).push(r);
  }
  const keys = [...groupsByKey.keys()];
  const preferred =
    keys.find((k) => groupsByKey.get(k).some((r) => r.id === requested)) ||
    keys.findLast((k) => groupsByKey.get(k).some((r) => r.steps.length > 1)) ||
    keys[0];
  root.innerHTML =
    head(
      'Progress over time',
      'Select a cohort to see recorded attempts in order. Controls are repeatable software tests. Their success rates cannot estimate model capability.',
      'Longitudinal results',
    ) +
    note() +
    `<label class="field"><span>Matched task, environment, track, model, workflow and budget</span><select id="cohort">${keys.map((k, i) => option(i, k, k === preferred)).join('')}</select></label><div id="charts"></div>
 <div class="head">${h('Configuration summary', 'All cohorts')}</div>${table(
   [
     'Experiment',
     'Task',
     'Environment',
     'Model / workflow',
     'SDK / variant',
     'Track',
     'Budget',
     'n',
     'Success',
     '95% Wilson',
     'Per success',
     'Verified',
     'Regressions',
     'Pareto',
   ],
   groups.map((g) => {
     const c = g.configuration;
     return [
       link('#experiment/' + esc(g.experiment), esc(g.experiment.slice(4, 11)) + ''),
       esc(c.task + ' ' + c.task_version),
       env(c),
       esc(c.model + ' / ' + condition(c)),
       esc(c.sdk + ' / ' + c.variant),
       esc(c.track),
       c.seconds + 's · ' + usd(c.max_cost),
       g.n,
       pct(g.success_rate),
       g.wilson95 ? g.wilson95.map(pct).join(' – ') : '—',
       g.cost_kind.includes('no_inference') ? 'No inference' : usd(g.cost_per_success_usd),
       c.vm_source_only ? '—' : g.passed + '/' + g.requirements,
       g.regressions,
       g.pareto == null ? '—' : g.pareto ? 'Yes' : 'No',
     ];
   }),
 )}
 ${railReview ? '<p class="note">Railway counts include the <a href="#descent">descent correction</a>.</p>' : ''}
 <p class="note">Each row groups matched factors. All allocated outcomes stay in the denominator once recorded. Missing prices and zero successful creations make cost per success unavailable. Compare performance only on matched hardware.</p>`;
  function draw(selected = requested) {
    const rs = groupsByKey.get(keys[+$('#cohort').value]) || [];
    const byExperiment = unique(rs.map((r) => r.experiment)).map((e) =>
      rs.filter((r) => r.experiment === e),
    );
    const series = (fn) =>
      byExperiment.map((v, i) => [i + 1, fn(v), v[0].started.slice(0, 10) + ' · ' + (i + 1)]);
    const allEdits = rs.filter((r) => r.steps.length > 1);
    const sequence = allEdits.find((r) => r.id === selected) || allEdits.at(-1);
    const chooser =
      allEdits.length > 1
        ? `<label class="field"><span>Inspect one sequence</span><select id="sequence-select">${allEdits.map((r) => option(r.id, (conf(r).sample_seed == null ? 'Unseeded' : 'Seed ' + conf(r).sample_seed) + ' · ' + r.id + ' · ' + totals(r), r === sequence)).join('')}</select></label>`
        : '';
    const mods = sequence?.steps.slice(1) || [];
    const acc = (v) => v.filter((r) => r.status === 'success').length;
    const sourceStudy = rs.every((r) => conf(r).vm_source_only);
    // Hold all recorded non-budget factors fixed at the latest selected cell.
    function budgetCurve(axis, other, fmt) {
      if (!rs.length || sourceStudy) return [];
      const ref = conf(rs.at(-1)),
        rows = new Map();
      for (const trial of runs) {
        const c = conf(trial);
        if (
          c.vm_source_only ||
          trial.kind !== 'model' ||
          (axis === 'max_cost' && c.model_config.provider === 'llama.cpp')
        )
          continue;
        if (
          ![
            'task_sha256',
            'track',
            'environment',
            'sdk',
            'cli',
            'agent',
            'model',
            'workflow',
            'workflow_version',
            'local_context',
            'variant',
            'documentation',
            'assets',
            'harness',
            other,
          ].every((k) => c[k] === ref[k])
        )
          continue;
        if (JSON.stringify(c.model_config) !== JSON.stringify(ref.model_config)) continue;
        if (!rows.has(c[axis])) rows.set(c[axis], []);
        rows.get(c[axis]).push(trial);
      }
      return [...rows]
        .sort(([a], [b]) => a - b)
        .map(([v, group]) => [v, acc(group) / group.length, fmt(v) + ' · n=' + group.length]);
    }
    const label = 'UTC date · experiment number';
    const clock = (v) => {
      const ts = v
        .filter((r) => r.status === 'success')
        .map((r) => r.metrics.wall_seconds)
        .sort((a, b) => a - b);
      return ts.length ? (ts[Math.floor(ts.length / 2)] + ts[Math.floor((ts.length - 1) / 2)]) / 2 : null;
    };
    const allTimes = (v) => {
      const ts = v.map((r) => r.metrics.wall_seconds).sort((a, b) => a - b);
      return (ts[Math.floor(ts.length / 2)] + ts[Math.floor((ts.length - 1) / 2)]) / 2;
    };
    const versions = byExperiment.map((v, i) => [
      i + 1,
      sourceStudy ? null : acc(v) / v.length,
      conf(v[0]).sdk +
        ' / ' +
        (conf(v[0]).model_config.model || conf(v[0]).model) +
        ' / ' +
        conf(v[0]).variant,
    ]);
    const graphs = [
      chart(
        sourceStudy ? 'Source files accepted by the parser' : 'Success rate',
        series((v) =>
          sourceStudy ? v.filter((r) => r.grade.execution.syntax).length / v.length : acc(v) / v.length,
        ),
        pct,
        label,
        1,
      ),
      chart('Median trial time', series(allTimes), time, 'All outcomes, including timeouts'),
      unique(versions.map((p) => p[2])).length > 1
        ? chart('Success across releases', versions, pct, 'SDK / model / variant in experiment order', 1)
        : '',
      chart(
        'Verified criteria by turn',
        sequence?.steps.map((s) => [s.turn, s.grade.passed, 'Turn ' + s.turn]) || [],
        String,
        'Passes · requirements accumulate over time',
      ),
      chart(
        'Time per change',
        mods.map((s) => [s.turn, s.seconds, 'Turn ' + s.turn]),
        time,
        'Modifications only · selected sequence',
      ),
      chart(
        'Geometry retained',
        mods.map((s) => [
          s.turn,
          s.geometry?.previous_parts && s.geometry?.unchanged_parts != null
            ? s.geometry.unchanged_parts / s.geometry.previous_parts
            : null,
          'Turn ' + s.turn,
        ]),
        pct,
        'Exact part matches · behavior assessed separately',
        1,
      ),
      chart('Median completion time', series(clock), time, 'Successful trials only'),
      chart(
        'Cost per success',
        series((v) =>
          !acc(v) ||
          v.some((r) => r.metrics.cost_kind === 'no_inference' || r.metrics.inference_usd == null)
            ? null
            : v.reduce((s, r) => s + r.metrics.inference_usd, 0) / acc(v),
        ),
        usd,
        'All attempts, including failed ones',
      ),
      chart(
        'Verified fraction vs cost',
        rs
          .filter((r) => r.metrics.cost_kind !== 'no_inference')
          .map((r) => [
            r.metrics.inference_usd,
            r.grade.passed / r.grade.total,
            usd(r.metrics.inference_usd),
          ]),
        pct,
        'Objective coverage only · USD on horizontal axis',
        1,
        true,
      ),
      chart(
        'Visual appeal vs cost',
        rs
          .filter(
            (r) =>
              r.ratings?.visual &&
              r.metrics.inference_usd != null &&
              r.metrics.cost_kind !== 'no_inference',
          )
          .map((r) => [
            r.metrics.inference_usd,
            r.ratings.visual.dimensions['visual appeal'],
            usd(r.metrics.inference_usd),
          ]),
        (v) => v.toFixed(1),
        'Human mean / 5 · USD on horizontal axis',
        5,
        true,
      ),
      chart(
        'Success by trial allowance',
        budgetCurve('max_cost', 'seconds', usd),
        pct,
        'Matched model trials · USD cap',
        1,
        true,
      ),
      chart(
        'Success by time limit',
        budgetCurve('seconds', 'max_cost', time),
        pct,
        'Matched model trials · time cap',
        1,
        true,
      ),
      chart(
        'Regression frequency',
        mods.map((s) => [s.turn, s.grade.preservation.regression_rate, 'Turn ' + s.turn]),
        pct,
        'Lost / rechecked passes · selected sequence',
        1,
      ),
      chart(
        'Functionality retained',
        mods.map((s) => [s.turn, s.grade.preservation.retention, 'Turn ' + s.turn]),
        pct,
        'Reconfirmed / prior passes · selected sequence',
        1,
      ),
    ];
    $('#charts').innerHTML =
      `${chooser}${timeline(sequence)}${behaviorMap(sequence)}<div class="split plotrow">${graphs.join('')}</div>
    <p class="note">Charts include only available observations. A successful completion needs a fully verified trial. Price and visual comparisons require cost data or independent ratings. Versions appear when multiple releases are recorded.</p>
    <div class="head"><h3>Selected trials</h3></div>${results(rs)}`;
    if (chooser) $('#sequence-select').onchange = (e) => draw(e.target.value);
  }
  $('#cohort').onchange = () => draw();
  draw();
}

function methods() {
  root.innerHTML =
    head(
      'How we measure',
      'The question is how much a development environment changes what the same agent can build, how often it works, and what it costs.',
      'Methodology',
    ) +
    studyPlans() +
    lookLink() +
    (validationRows.length
      ? `<div class="study"><div><h3>How the grader behaves</h3><span>Try ${validationRows.length} authored cases, including valid layouts the route misses and sparse builds that pass.</span></div><a class="btn thin" href="#validation">Test the grader</a></div>`
      : '') +
    (fieldReport
      ? `<article class="paper"><h2>What this release covers</h2><p>The field study used three quantized Qwen models on one Apple M1 computer. ${familyReport ? 'The model family follow-up added SmolLM2. ' : ''}Each model saw one request at a time. Controlled trials use a constrained command language, prewritten interactions and a Three.js renderer. The separate source experiment includes JavaScript execution and a Lua parser. A hosted Virtual Matter session would be required to test the platform itself.</p><p>Evidence comes from the sponsor. The field study protocol specifies the tasks, model configurations, seed assignments and analysis. We committed it to the project history before that study began. We designed the follow-ups after seeing some early results. This is a public record of a sponsor-run experiment. No external team registered the design or certified the findings.</p><div class="links">${link('FIELD_PROTOCOL.md', 'Study protocol')}<a href="#field/data">Data and provenance</a>${axisReport ? link('#axes', 'Coordinate study') : ''}${familyReport ? link('#family', 'Model families') : ''}${window.MB.farm_pilot ? link('#farm', 'Farm pilot') : ''}</div></article>`
      : '') +
    `<div class="split"><article class="paper"><h2>Practical creation</h2><p>Start from a blank module or a new hosted editor. Use the normal public platform primitives. Hosted services count as practical leverage. This prototype restricts networking, accounts and automatic publication, so it only covers part of that journey.</p></article>
 <article class="paper"><h2>Controlled creation</h2><p>Use a fixed brief and explicit routes. Three.js gets a supplied data-driven renderer and game controls. Virtual Matter gets a Lua entry point and the service template. This asymmetry is a confound. A matched starter remains an open research task.</p></article></div>
 <article class="paper"><h2>Four separate kinds of evidence</h2>
 <h3>01 &nbsp; Execution</h3><p>Inspect project initialization, errors, connectivity and rendered frames. A private editor, local browser playback and verified guest publication are distinct. A blank screen or build error cannot be a successful world.</p>
 <h3>02 &nbsp; Behavior</h3><p>Drive keyboard input and inspect transforms, shared state and controls from outside the generated project. A fixed path may reject another valid layout. Manual checks cover uninstrumented goals. A pass requires all objective checks to be confirmed. Review is an unresolved outcome.</p>
 ${railReview ? '<p><a class="link" href="#descent">Railway correction</a> · Replay all 15 builds and inspect the three original false positives.</p>' : ''}
 <h3>03 &nbsp; Visual quality</h3><p>Use matching views and a disclosed rubric. Randomize candidates and repeat with reversed positions. Report disagreement and calibrate AI preferences against human votes. An Elo rating describes preference only.</p>
 <h3>04 &nbsp; Player experience</h3><p>Independent players rate clarity, interaction, enjoyment, willingness to continue and share, and preference. No browser event establishes enjoyment.</p>
 <hr><h2>Interpret results cautiously</h2>
 <p>Separate infrastructure blocks, timeouts, budget stops, faulty artifacts and missing evidence. The denominator includes unsuccessful attempts. The runner reserves the maximum configured call estimate before dispatch. Cost per successful creation includes spend on failed attempts. Unknown usage stays unknown.</p>
 <p>Hardware, deployment, engine versions, prior knowledge, camera choice, kit functionality and exact control mappings all matter. Historical trials use two tabs on one origin. A separate local replay uses independent browser processes on one computer. Neither establishes Internet multiplayer. Repeat independent model trials before making comparisons.</p>
 <h3>Disclosure</h3><p>${esc(setup.sponsor)} sponsors this project and develops Virtual Matter. We wrote the control worlds to test our checks. We report all attempts, including blocks, and keep execution, usability, preference and cost separate. The sponsor has no verified hosted gameplay result here. This 3D study is unrelated to <a href="https://prysmfoundry.com/matterbench/">Prysm’s legal evaluation</a> of the same name.</p>
 <div class="links">${fileLink('METHODOLOGY.md', 'Full protocol')}${fileLink('ADAPTERS.md', 'Adapter contracts')}${fileLink('FINDINGS.md', 'Research notes')}${guideIndex()}</div></article>`;
}
function snapshotLink(key) {
  return window.MB.sampling_snapshots?.[key]
    ? link(
        key + '-runner.zip',
        key === 'family'
          ? 'Model family runner'
          : key === 'farm'
            ? 'Farm pilot runner'
            : key === 'axes'
              ? 'Coordinate study runner'
              : 'Original study runner',
      )
    : '';
}
function reproduce() {
  const commands =
    'npm ci --ignore-scripts\nuv sync --frozen --python 3.12\nuv run playwright install --only-shell chromium\nuv run matterbench doctor\nuv run matterbench run --suite smoke\nuv run matterbench site';
  root.innerHTML =
    head(
      'Reproduce a trial',
      'The local smoke path needs no API key or platform account. Use the pinned tools, inspect the output, then run the checks again.',
      'Developer guide',
    ) +
    `<article class="paper"><h2>01 &nbsp; Install the runner</h2><p>Use Node 22, npm, uv and Python 3.12. Open a shell in the source checkout. Linux may require Chromium system libraries. See the reproduction guide for the full setup.</p>
 <div class="links">${source ? link('repository.zip', 'Source snapshot') : ''}${fileLink('REPRODUCIBILITY.md', 'Reproduction guide')}${fileLink('TASKS.md', 'Author a task')}${guideIndex()}</div>
 ${copy(commands)}
 ${window.MB.sampling_snapshots ? '<p class="note">The original study ZIPs preserve historical dependency versions. For a new run, start in the current source checkout and prepare the chosen study with updated Python dependencies.</p>' + copy('uv run python scripts/prepare_replication.py field --out exports/field-runner') : ''}
 <h2>02 &nbsp; Inspect the evidence</h2><p>Open site/index.html. Each trial has a machine-readable record, a checklist and its own diagnostic traces. Compare results and inspect the versioned task before repeating an experiment.</p>
  ${studies.length ? `<div class="links"><a href="#findings">Experiment index and evidence</a><a href="trials.csv" download>Trial table</a><a href="checks.csv" download>Checks by turn</a><a href="calls.csv" download>Model calls</a>${fileLink('COLUMNS.md', 'Data dictionary')}</div>` : ''}
 ${fieldReport ? `<h2>Rebuild the study tables</h2><p>The public release contains the checksums, analysis code and original task catalog. Download every verified archive, rebuild the estimates and rerun the available scene checks. The final command replays each eligible snapshot in a local browser. It saves the decisions and discards temporary screenshots after each archive. Leave off <code>--summary-only</code> to keep the new captures.</p>${copy('uv run python scripts/fetch_examples.py\nuv run python scripts/field_report.py --out exports/field\nuv run python scripts/recheck_examples.py --out exports/recheck --compare-release --summary-only')}${railReview ? '<p>The recheck compares against the published audit, including the <a href="#descent">three corrected railway descents</a>. Without <code>--compare-release</code> it returns a nonzero exit code for those differences.</p>' : ''}<p>For fresh model sampling, use the original runner snapshot with the pinned model files. Local timings and generations can vary.</p><div class="links">${snapshotLink('field')}${link('#field/data', 'Published tables')}</div>` : ''}
 ${fieldReport ? `<h3>Check the source files</h3><p>After downloading the archives, follow the <a href="${esc(handbook['SECURITY.md'] || 'SECURITY.md')}">isolation instructions</a> to build the optional worker. Compare the saved requests, replies and parser results with the trial table. This command never runs a submitted program.</p>${copy('uv run python scripts/check_syntax.py --release')}` : ''}
 ${axisReport ? `<h3>Coordinate study</h3><p>After downloading the archives, recompute the floor height and check the recorded requests. The following command processes only the 40 new guide trials.</p>${copy('uv run python scripts/axes_report.py --out exports/axes')}<div class="links">${snapshotLink('axes')}${link('#axes', 'Compare the guides')}${link('axes/results.json', 'Results JSON')}</div>` : ''}
 ${window.MB.farm_pilot ? `<h3>Litterbox Two</h3><p>Run the site build with the archives in place to regenerate the farm observations. The separate reference check opens a browser and measures two feeding cycles.</p>${copy('uv run matterbench site --examples\nuv run python scripts/check_farm.py --out exports/farm')}<div class="links">${snapshotLink('farm')}${link('#farm', 'Farm pilot')}${link('farm/results.json', 'Source results JSON')}</div>` : ''}
 ${familyReport ? `<h3>Model families</h3><p>Verify the same prompt and context budget across models and recompute each toolkit change.</p>${copy('uv run python scripts/family_report.py --out exports/family')}<div class="links">${snapshotLink('family')}${link('#family', 'Compare the families')}${link('family/results.json', 'Results JSON')}</div>` : ''}
 <h2>03 &nbsp; Repeat a recorded experiment</h2><p>Choose an experiment below. Commands begin with the installed CLI. Activate the virtual environment first. Downloads include the model configuration and checksums. Inspect paid and hosted flags before execution. Provider calls, GPU output and external services may differ on replay.</p>
 ${Object.values(experiments)
   .map(
     (ex) =>
       `<details><summary>${esc(ex.id)} · ${ex.runs.length} trials</summary><p class="mono">Commit ${esc(ex.host.commit || 'uncommitted')} · ${esc(ex.started)}</p>${copy(ex.command)}<div class="links">${link('downloads/' + esc(ex.id) + '.zip', 'Download experiment')}${link('#experiment/' + esc(ex.id), 'Inspect all trials')}</div></details>`,
   )
   .join('')}</article>`;
}
// Include wide tables in the tab order only when the keyboard can scroll them.
const tableResizes = new ResizeObserver((entries) => {
  for (const { target } of entries) {
    const box = target.closest('.scroll');
    if (!box) continue;
    if (box.scrollWidth > box.clientWidth) box.tabIndex = 0;
    else box.removeAttribute('tabindex');
  }
});
function trackTables() {
  tableResizes.disconnect();
  $$('.scroll, .scroll > table').forEach((t) => tableResizes.observe(t));
}
new MutationObserver(trackTables).observe(root, { childList: true, subtree: true });

function render() {
  const [name, id, b] = location.hash.slice(1).split('/');
  const current =
    name === 'findings' && !fieldReport
      ? 'findings'
      : ['explore', 'task', 'experiment', 'findings', 'controls', 'look'].includes(name)
        ? 'explore'
        : name === 'validation'
          ? 'method'
          : name === 'farm'
            ? 'tasks'
            : name === 'walk' ||
                name === 'descent' ||
                name === 'floor' ||
                name === 'axes' ||
                name === 'family'
              ? 'field'
              : name || 'home';
  $$('nav a').forEach((l) => {
    l.classList.toggle('active', l.hash === '#' + current);
    if (l.hash === '#' + current) l.setAttribute('aria-current', 'page');
    else l.removeAttribute('aria-current');
  });
  if (dialog.open) dialog.close();
  const routes = {
    look: lookPage,
    axes: coordinatePage,
    family: familyPage,
    walk: walkingPage,
    descent: descentPage,
    floor: floorPage,
    tasks: briefsPage,
    farm: farmPage,
    field: fieldPage,
    validation: validationPage,
    explore,
    findings,
    controls,
    task: compare,
    experiment: experimentPage,
    history: historyPage,
    method: methods,
    reproduce,
    home,
  };
  const route = Object.hasOwn(routes, name) ? routes[name] : null;
  if (typeof route === 'function') route(id, b);
  else home();
  root.dataset.route = location.hash;
  document.title = setup.name + ' · ' + ($('main h1')?.textContent || 'Worlds');
  window.scrollTo(0, 0);
  if (name === 'history' && b && $('.timeline')?.dataset.run === id) {
    const target = /^([1-9]\d?)-([a-z0-9_]+)$/.exec(b);
    if (target) {
      const cell = $(
        '.metric-cell[data-select-turn="' + (Number(target[1]) - 1) + '"][data-check="' + target[2] + '"]',
      );
      cell?.click();
    }
  }
}
root.addEventListener('click', async (e) => {
  const b = e.target.closest('button');
  if (!b) return;
  if (b.dataset.signalView) chooseBeacon(b);
  if (b.hasAttribute('data-select-turn')) {
    const turn = $('.timeline .turn[data-turn="' + b.dataset.selectTurn + '"]');
    if (turn) {
      turn.click();
      const seq = run(turn.closest('.timeline').dataset.run);
      const step = seq.steps[Number(b.dataset.selectTurn)];
      const item = step.grade.checks.find((q) => q.id === b.dataset.check);
      if (item) {
        b.setAttribute('aria-current', 'true');
        const status = behaviorStatus(step, item);
        const source = '#history/' + esc(seq.id) + '/' + step.turn + '-' + esc(item.id);
        const note =
          status === 'unobserved' ? 'No live test. The original grade was ' + item.status + '. ' : '';
        const card = document.createElement('div');
        card.className = 'audit-detail';
        card.tabIndex = -1;
        card.innerHTML = `${pulse(status)} <strong>${esc(item.criterion)}</strong><div>${esc(note)}${esc(evidence(item))}</div>
        <a class="link" href="${source}">Turn ${step.turn} · Link to this check</a>`;
        $('.timeline .version .change').append(card);
        card.focus({ preventScroll: true });
        card.scrollIntoView({ block: 'center' });
      }
    }
  }
  if (b.hasAttribute('data-turn')) {
    const scene = b.closest('.timeline');
    $$('.metric-cell[aria-current]').forEach((btn) => btn.removeAttribute('aria-current'));
    scene.querySelectorAll('.turn').forEach((t) => t.setAttribute('aria-pressed', String(t === b)));
    scene.querySelector('.version').innerHTML = turnPanel(run(scene.dataset.run), Number(b.dataset.turn));
  }
  if (b.dataset.build) {
    heroModel = b.dataset.build === 'model';
    $('#featured').innerHTML = feature();
    $('#featured [aria-pressed="true"]')?.focus({ preventScroll: true });
  }
  if (b.dataset.delta) {
    activeImage = (activeImage + Number(b.dataset.delta) + featured.length) % featured.length;
    $('#featured').innerHTML = feature();
    $('#featured [data-delta="' + b.dataset.delta + '"]')?.focus({ preventScroll: true });
  }
  if (b.dataset.play) {
    $('#playing').textContent = b.dataset.title;
    $('#open').href = b.dataset.play;
    const iframe = document.createElement('iframe');
    iframe.title = b.dataset.title;
    iframe.allowFullscreen = true;
    iframe.src = b.dataset.play;
    $('#frame').replaceChildren(iframe);
    dialog.showModal();
    iframe.onload = () => iframe.focus();
  }
  if (b.dataset.img) {
    const f = b.closest('.compare');
    f.querySelector('.frame img').src = b.dataset.img;
    f.querySelectorAll('[data-img]').forEach((x) => x.classList.toggle('on', x === b));
  }
  if (b.hasAttribute('data-copy')) {
    const code = b.previousElementSibling;
    try {
      await navigator.clipboard.writeText(code.textContent);
      b.textContent = 'Copied ✓';
    } catch {
      const rng = document.createRange();
      rng.selectNodeContents(code);
      getSelection().removeAllRanges();
      getSelection().addRange(rng);
      b.textContent = 'Selected · copy manually';
    }
  }
});
$('#close').onclick = () => dialog.close();
dialog.onclose = () => $('#frame').replaceChildren();
dialog.onclick = (e) => {
  if (e.target === dialog) dialog.close();
};
$('.skip').addEventListener('click', (e) => {
  e.preventDefault();
  root.focus();
});
addEventListener('hashchange', () => {
  render();
  if (!document.activeElement?.classList.contains('audit-detail')) root.focus({ preventScroll: true });
});
render();
