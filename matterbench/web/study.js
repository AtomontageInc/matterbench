'use strict';

// All views read the same verified release as the trial inspector. No analytics, API or remote assets.
const fieldReport = reviewedStudy(window.MB.field);
const fieldTrials = new Map((fieldReport?.sessions || []).map((s) => [s.id, s]));
const validationRows = window.MB.validation || [];
const taskNames = {
  signal: 'Signal Rock',
  lighthouse: 'Lighthouse',
  village: 'Fishing Village',
  railway: 'Railway',
  treasure: 'Treasure Island',
  evolving: 'Evolving World',
};
const testNames = {
  walk: 'Walk forward',
  spin: 'Beam sweep',
  switch: 'Light switch',
  enter: 'Enter tower',
  stairs: 'Climb steps',
  balcony: 'Reach balcony',
  interiors: 'Enter two houses',
  descend: 'Descend',
  board: 'Board train',
  travel: 'Ride train',
  exit: 'Exit station',
  join: 'Two players',
  puzzle: 'Two plates',
  collect: 'Ten pickups',
  counter: 'Shared count',
  win: 'Victory',
  reset: 'Restart',
  bridges: 'Cross bridges',
  tunnels: 'Use tunnels',
  train: 'Ride train',
  npcs: 'Moving NPCs',
  night: 'Night switch',
  participate: 'Shared pickups',
};
const modelNames = {
  'qwen-local': 'Qwen2.5-Coder 0.5B',
  'qwen-1.5b': 'Qwen2.5-Coder 1.5B',
  'qwen3-4b': 'Qwen3 4B',
};
const nameOf = (key) =>
  Object.hasOwn(modelNames, key)
    ? modelNames[key]
    : key === 'smollm2-1.7b'
      ? 'SmolLM2 1.7B'
      : key === 'qwen3-4b-long'
        ? 'Qwen3 4B · 4,096 tokens'
        : esc(key);
const modelKeys = Object.keys(modelNames);
const testTitle = (k) => (Object.hasOwn(testNames, k) ? testNames[k] : show(k));
const refRun = (tid) =>
  runs.find(
    (r) =>
      conf(r).task === tid &&
      r.kind === 'fixture' &&
      hasWorld(r) &&
      r.captures.includes('overview') &&
      conf(r).variant === 'expanded',
  ) ||
  runs.find(
    (r) => conf(r).task === tid && r.kind === 'fixture' && hasWorld(r) && r.captures.includes('overview'),
  );
const origin = (r) =>
  r.kind === 'fixture'
    ? 'Authored control'
    : fieldTrials.has(r.id)
      ? 'Field study'
      : conf(r).variant === 'farm-source-v1'
        ? 'Farm pilot'
        : conf(r).variant === 'axes-v1'
          ? 'Coordinate study'
          : conf(r).variant === 'family-v1'
            ? 'Model families'
            : studies.length
              ? 'Model pilot'
              : 'Model';
const quant = (n) => Number(n).toLocaleString('en-US');
const autoCount = (s) => `${s.passed} / ${s.automatic} automatic${railSuffix(s.id)}`;
const pp = (x) => `${x > 0 ? '+' : ''}${x} pp`;
const rateText = (s) => `${s.complete_auto} / ${s.n}`;
const openValidation = () => (validationRows.length ? '<a href="#validation">Test the grader</a>' : '');
function assessText(s) {
  const values = Object.values(s.checks);
  const a = values.filter((x) => x === 'pass').length,
    f = values.filter((x) => x === 'fail').length,
    u = values.length - a - f;
  return [
    a + ' passed',
    f ? f + ' failed' : '',
    u ? u + ' unobserved' : '',
    s.manual ? s.manual + ' for review' : '',
  ]
    .filter(Boolean)
    .join(' · ');
}

function fieldSample(task, model = 'qwen3-4b') {
  return fieldReport.sessions.find(
    (s) =>
      s.task === task &&
      s.model === model &&
      s.workflow === 'assembly' &&
      s.render === true &&
      hasWorld(run(s.id)),
  );
}

function homeStudy() {
  const data = fieldReport,
    controls = runs.filter((r) => r.kind === 'fixture').length;
  const samples = ['village', 'lighthouse', 'signal', 'railway', 'treasure', 'evolving'].map((t) => {
    const row =
      fieldSample(t) ||
      data.sessions.find((s) => s.task === t && s.model === 'qwen3-4b' && s.workflow === 'assembly');
    return run(row.id);
  });
  const pairs = modelKeys.map((model) => data.signal[model]);
  const top = data.signal['qwen3-4b'].assembly;
  const lights = top.ids.filter((id) =>
    ['spin', 'switch'].every((key) => fieldTrials.get(id).checks[key] === 'pass'),
  ).length;
  const score =
    pairs.every((row) => !row.edits.complete_auto && !row.assembly.complete_auto) &&
    lights === 10 &&
    top.n === 10 &&
    top.criteria.walk.fail === 10
      ? 'No build passed all three checks. With the larger kit, Qwen3 4B passed both light tests in all ten trials and the walking test in none.'
      : 'Each Qwen model had ten attempts per kit. Can you walk, see the beam rotate and switch it off and on?';
  const first = runs.filter((r) => origin(r) === 'Model pilot').length;
  const starter = Object.values(window.MB.edition?.starter_tasks || {});
  const count = (key) => starter.reduce((n, group) => n + group[key], 0);
  const lead = starter.length
    ? `Three local models took on a lighthouse, a fishing village, a railway and a treasure hunt. They rendered a scene in ${count('rendered')} of ${count('n')} trials. ${count('all') || 'None'} passed every automated check.`
    : 'Our field study gave three local models six 3D briefs, from a working beacon to a town revised over ten turns. Play the builds and see which requests survived testing.';
  root.innerHTML = `<section class="hero"><div>${tag('Interactive 3D benchmark · v' + esc(setup.version))}
    <h1>Can AI agents build <em>playable worlds?</em></h1>
    <p>${lead}</p>
    <div class="inline"><a class="btn" href="${window.MB.edition ? 'results/index.html' : '#field'}">Read the results</a><a href="#explore" class="link">Browse all trials</a></div>
    </div><div class="hero-art" id="featured">${feature()}</div></section>
    <div class="stats">${[
      ['Task briefs', stats.length],
      ['Recorded trials', runs.length],
      ['Model trials', runs.length - controls],
      ['Authored controls', controls],
    ]
      .map(([k, n]) => `<div class="stat"><small>${k}</small><b>${quant(n)}</b></div>`)
      .join('')}</div>
    <div class="scope-line"><strong>Scope</strong><span>Playable trials use Three.js and supplied building tools. Virtual Matter results cover Lua syntax only. Atomontage, the maker of Virtual Matter, ran and sponsored these studies. ${link('#method', 'Method and limits')}</span></div>
    <section class="home-finding"><div><div class="eyebrow">Primary test · Signal Rock</div>
    <h2>Did a bigger toolkit help?</h2>
    <p>${score} Select any square to inspect both builds.</p>
    <a class="link" href="#field/signal">Compare matched attempts</a></div>
    ${signalPanel(false)}</section>
    <section><div class="head">${h('Play model builds', 'Qwen3 4B · Assembly kit')}<a class="link" href="#explore/field">All study trials</a></div>
    <p class="section-intro">The first rendered seed in each brief, ordered by seed number. A working preview can still fail a check. The full archive includes failed builds and missing frames.</p>
    <div class="grid">${samples.map(card).join('')}</div></section>
    ${extraStudies()}
    ${farmLink()}
    <section><div class="head">${h('Look beyond the score', 'Research notes')}</div>
    <div class="reading-grid">
      <a href="#field/evolving"><h3>What survived ten turns?</h3><p>Follow each town through new requests. Compare the same behavior immediately before and after each change.</p></a>
      <a href="#validation"><h3>Can you fool the grader?</h3><p>A bare slab passes the beacon test. A shifted village fails. Try both worlds and inspect ${validationRows.filter((v) => v.kind === 'fault').length} intentional faults.</p></a>
      <a href="#field/source"><h3>What did the code do?</h3><p>Read the Lua and JavaScript side by side. See where a valid program stopped before a player could use it.</p></a>
    </div></section>
    <section><div class="head">${h('Earlier work', 'Pilot archive')}<a class="link" href="#findings">Read pilot findings</a></div>
      <p class="section-intro">${first} earlier model trials and ${controls} authored controls informed this study. They remain separate from its estimates.</p>
      <div class="links">${link('#controls', 'Replay the camera experiment')}${link('#explore/controls', 'Play authored controls')}${link('#history', 'Track results over time')}${link('#reproduce', 'Reproduce the measurements')}</div></section>`;
}

const signalViews = { all: 'All three', walk: 'Walk', spin: 'Rotate', switch: 'Switch' };
function signalPanel(family) {
  const choices = Object.entries(signalViews)
    .map(
      ([k, label]) =>
        `<button type="button" aria-pressed="${k === 'all'}" data-signal-view="${k}">${label}</button>`,
    )
    .join('');
  return `<div class="beacon-panel" data-study="${family ? 'family' : 'field'}">
    <div class="beacon-select" role="group" aria-label="Show outcomes by beacon check">${choices}</div>
    <div class="beacon-plot">${signalMatrix(family, 'all')}</div>
  </div>`;
}
function signalMatrix(family, view) {
  const report = family ? familyReport : fieldReport;
  const keys = family ? ['qwen-1.5b', 'smollm2-1.7b'] : modelKeys;
  const trials = family ? familyTrials : fieldTrials;
  const rows = keys.map((key) => report.signal[key]);
  const all = view === 'all';
  const cell = (group, other) =>
    `<div class="dot-group"><div class="dot-line">${group.ids
      .map((id, i) => {
        const s = trials.get(id);
        const status = all
          ? s.all_automatic
            ? 'pass'
            : Object.values(s.checks).includes('fail')
              ? 'fail'
              : 'unobserved'
          : s.checks[view];
        const kind = status === 'pass' ? 'hit' : status === 'fail' ? 'miss' : 'na';
        const label = `${nameOf(s.model)}, ${s.workflow === 'edits' ? 'primitive' : 'assembly'}, seed ${s.seed}, ${all ? assessText(s) : testTitle(view) + ' · ' + status}`;
        return `<a class="${kind}" href="#task/${esc(id)}/${esc(other.ids[i])}" title="${esc(label)}" aria-label="${esc(label)}">${kind === 'hit' ? '✓' : kind === 'miss' ? '×' : '?'}</a>`;
      })
      .join('')}</div><b>${all ? group.complete_auto : group.criteria[view].pass}/${group.n}</b></div>`;
  return `<div class="signal-matrix"><span class="col">Model</span><span class="col">Primitive kit</span><span class="col">Assembly kit</span>
    ${rows.map((r, i) => `<strong>${nameOf(keys[i])}</strong>${cell(r.edits, r.assembly)}${cell(r.assembly, r.edits)}`).join('')}</div>
    <div class="dot-key"><span><i class="hit">✓</i> ${all ? 'All three passed' : 'Passed'}</span><span><i class="miss">×</i> ${all ? 'Failed a check' : 'Failed'}</span><span><i class="na">?</i> Missing evidence</span></div>`;
}

function chooseBeacon(button) {
  const view = button.dataset.signalView;
  if (!Object.hasOwn(signalViews, view)) return;
  const panel = button.closest('.beacon-panel');
  panel
    .querySelectorAll('[data-signal-view]')
    .forEach((choice) => choice.setAttribute('aria-pressed', String(choice === button)));
  panel.querySelector('.beacon-plot').innerHTML = signalMatrix(panel.dataset.study === 'family', view);
}

const fieldPanels = [
  ['signal', 'Beacon test'],
  ['village', 'Starter tasks'],
  ['evolving', 'Ten turns'],
  ['source', 'Source code'],
  ['data', 'Study data'],
];
const fieldStarter = ['village', 'lighthouse', 'railway', 'treasure'];
function fieldPage(requested, picked) {
  if (!fieldReport) return findings();
  const task = [...fieldPanels.map((x) => x[0]), ...fieldStarter].includes(requested)
    ? requested
    : 'signal';
  const page = fieldStarter.includes(task) ? 'village' : task;
  root.innerHTML = `<div class="page field-top">${tag('Field study 01 · December 2026')}
    <h1>Building interactive worlds</h1>
    <p class="lead">${fieldReport.totals.sessions} model sessions. Three local Qwen models. Six fixed briefs. We tested specific actions in a supplied Three.js player and checked source files separately.</p>
    <div class="links">${window.MB.edition ? link('results/index.html', 'Results at a glance') : ''}${link('field/index.html', 'Full report')}${link('FIELD_PROTOCOL.md', 'Study protocol')}${openValidation()}${link('#method', 'Limitations')}</div>
  </div>
  <div class="subnav" aria-label="Study sections">${fieldPanels.map(([id, text]) => `<a href="#field/${id}" ${page === id ? 'aria-current="page"' : ''}>${text}</a>`).join('')}</div>
  <section id="field-panel">${page === 'signal' ? signalStudy(picked) : page === 'village' ? starterStudy(task, picked) : page === 'evolving' ? editStudy(picked) : page === 'source' ? sourceStudy(picked) : fieldData()}</section>
  <div class="study-end"><p>Atomontage Inc. develops Virtual Matter and ran this study. All model sessions used local quantized weights. Hosted Virtual Matter gameplay, human preference and dollar cost remain unmeasured.</p><div class="links">${link('#method', 'Read the method')}${link('#reproduce', 'Repeat the study')}${link('#findings', 'Earlier pilots')}</div></div>`;
  const chooser = $('#seed-choice');
  if (chooser)
    chooser.onchange = () => {
      const top = window.scrollY;
      history.replaceState(null, '', '#field/' + task + '/' + chooser.value);
      fieldPage(task, chooser.value);
      root.dataset.route = location.hash;
      $('#seed-choice').focus({ preventScroll: true });
      window.scrollTo(0, top);
    };
}
function picker(task, seeds, requested) {
  const seed = seeds.includes(Number(requested)) ? Number(requested) : seeds[0];
  return {
    seed,
    html: `<label class="seed-chooser"><span>Seed</span><select id="seed-choice" aria-label="Matched seed for ${taskNames[task] || 'source code'}">${seeds.map((n) => option(n, n, n === seed)).join('')}</select></label>`,
  };
}
function introText(tid, turn = 0) {
  return `<blockquote class="brief"><b>${turn ? 'Request ' + (turn + 1) : 'Original prompt'}</b><p>${esc(tasks[tid].turns[turn].prompt)}</p></blockquote>`;
}
function seedCard(s, compareId = null, label = '') {
  const r = run(s.id),
    href = detail(r) + (compareId ? '/' + esc(compareId) : '');
  const capture = r.captures.includes('overview');
  return `<article class="card sample">
    <div class="thumb ${!capture ? 'missing' : ''}">${capture ? `<a href="${href}"><img loading="lazy" src="${path(r)}overview.png" alt="${nameOf(s.model)}, seed ${s.seed}"></a>` : `<a class="unavailable" href="${href}">${show(r.status)} · View trace</a>`}${hasWorld(r) ? play(r) : ''}</div>
    <div class="pad"><div class="inline"><h3>${nameOf(s.model)}${label ? ' · ' + esc(label) : ''}</h3></div>
    <div class="sample-checks">${Object.entries(s.checks)
      .map(
        ([k, v]) =>
          `<span class="test-state ${v}">${v === 'pass' ? '✓' : v === 'fail' ? '×' : '?'} ${testTitle(k)}</span>`,
      )
      .join('')}</div>
    <span class="note">${esc(assessText(s))}${railSuffix(s.id)}</span>${reviewLink(s.id)}
    <div class="bottom"><span>${time(s.seconds)}</span>${link(href, 'Inspect trial')}</div>${s.task === 'evolving' ? `<a class="link" href="#history/${esc(s.id)}">Follow the ten turns</a>` : ''}</div>
  </article>`;
}
function signalStudy(picked, family = false) {
  const report = family ? familyReport : fieldReport;
  const keys = family ? ['qwen-1.5b', 'smollm2-1.7b'] : modelKeys;
  const trials = family ? familyTrials : fieldTrials;
  const rows = keys.map((k) => report.signal[k]);
  const { seed, html } = picker(
    'signal',
    rows[0].pairs.map((p) => p.seed),
    picked,
  );
  const interval = (s) => s.wilson95.map((n) => (n * 100).toFixed(1) + '%').join(' – ');
  return `<div class="head">${h('One beacon, two toolkits', family ? 'Signal Rock · 40 sessions' : 'Signal Rock · 60 sessions')}</div>
    ${introText('signal')}
    <p class="section-intro">Success means all three actions worked in one attempt. Walk at least 0.6 m, see a rotating amber beam and switch it off and on. Every allocation counts, including rejected output. Follow a square to compare the same model and seed across kits.</p>
    <div class="paper matrix-paper">${signalPanel(family)}<p class="note">Within each kit the seeds run from ${family ? '901 to 910' : '711 to 720'}, reading across each row. Matching a seed identifies two trials. Different grammars still change the sample.</p></div>
    <div class="head"><h3>Inspect the matched builds</h3>${html}</div>
    <div class="paired-samples ${family ? 'by-family' : ''}">${rows
      .map((row) => {
        const p = row.pairs.find((x) => x.seed === seed);
        return `<div>${seedCard(trials.get(p.edits), p.assembly, 'Primitive')}${seedCard(trials.get(p.assembly), p.edits, 'Assembly')}</div>`;
      })
      .join('')}</div>
    <div class="head"><h3>How much uncertainty remains?</h3>${link(family ? 'family/pairs.csv' : 'field/signal-pairs.csv', 'Paired results CSV')}</div>
    ${table(
      ['Model', 'Primitive kit', '95% interval', 'Assembly kit', '95% interval', 'Difference'],
      rows.map((r, i) => [
        nameOf(keys[i]),
        rateText(r.edits),
        interval(r.edits),
        rateText(r.assembly),
        interval(r.assembly),
        pp(r.difference_pp),
      ]),
    )}
    <p class="note">Difference in percentage points, assembly minus primitive. Wilson intervals use a simple binomial approximation. Each condition repeats one prompt ten times. Shared prompts and repeated outputs limit generalization. Each interval describes an individual rate.</p>
    ${table(
      ['Model', 'Both passed', 'Primitive only', 'Assembly only', 'Neither', 'Distinct sources¹'],
      rows.map((r, i) => [
        nameOf(keys[i]),
        r.both,
        r.edits_only,
        r.assembly_only,
        r.neither,
        r.edits.distinct_sources + ' / ' + r.assembly.distinct_sources,
      ]),
    )}
    <p class="note">¹ Different final source hashes for the primitive and assembly kits, respectively. Repeated outputs remain in the denominator.</p>
    <div class="head"><h3>Which actions worked?</h3></div>
    ${signalChecks(rows, keys)}
    <article class="paper"><h3>What changed with the kit?</h3><p>The smaller interface permits 12 primitive edits. The larger one allows 40 commands, includes preset structures and tells the model the beam thresholds. Its guide, grammar and command history also differ. ${family ? 'The context window stayed fixed.' : 'The context window also changed.'} This comparison measures all those changes together.</p><p>Both kits supply the renderer, camera, input controls and interaction code. Models place geometry and enable behavior. A bare platform can pass all three checks. There was no visual judging.</p>
    <div class="links">${link('#validation/signal-minimal', 'Play the bare platform')}${visualPairs.length ? link('#look/signal', 'Compare without labels') : ''}${link('#field/village', 'Explore starter tasks')}${link(family ? 'FAMILY_PROTOCOL.md' : 'FIELD_PROTOCOL.md', 'Check the design')}</div></article>${family ? '' : floorLink() + familyLink() + coordinateLink('signal')}`;
}

function stateTable(groups, task, labels = modelKeys.map(nameOf)) {
  const automated = tasks[task].turns.flatMap((t) => t.requirements).filter((q) => q.probe !== 'review');
  return `<div class="check-counts">${table(
    ['Behavior', ...labels],
    automated.map((req) => [
      `<b title="${esc(req.criterion)}">${testTitle(req.id)}</b>`,
      ...groups.map((g) => {
        const c = g.criteria[req.id];
        return `<span class="split-count"><b>${c.pass} / ${g.n}</b> <span>${c.fail} failed · ${c.unobserved} unknown${c.recorded ? ` · ${c.recorded} originally passed` : ''}</span></span>`;
      }),
    ]),
  )}</div>
  <details class="definition"><summary>Read the task requirements and test routes</summary>${tasks[
    task
  ].turns
    .map(
      (t, i) => `<h4>${tasks[task].turns.length > 1 ? 'Turn ' + (i + 1) : 'Brief'}</h4>
    <p>${esc(t.prompt)}</p><ul>${t.requirements.map((q) => `<li>${q.probe === 'review' ? 'Human review' : testTitle(q.id)} · ${esc(q.criterion)}</li>`).join('')}</ul>`,
    )
    .join('')}
    <h4>Input route instructions</h4>${(experiments[run(groups[0].ids[0]).experiment].routes[task] || [])
      .filter(Boolean)
      .map((s) => `<p>${esc(s)}</p>`)
      .join('')}</details>`;
}
function starterStudy(task, picked) {
  const groups = modelKeys.map((m) => fieldReport.starters[m][task]);
  const { seed, html } = picker(
    task,
    groups[0].ids.map((id) => fieldTrials.get(id).seed),
    picked,
  );
  const items = groups.map((g) => g.ids.map((id) => fieldTrials.get(id)).find((r) => r.seed === seed));
  const pending = tasks[task].turns[0].requirements.filter((r) => r.probe === 'review').length;
  return `<div class="head">${h('Four one-turn tasks', 'Assembly kit · 60 sessions')}</div>
    <div class="task-tabs">${fieldStarter.map((t) => `<a href="#field/${t}/${seed}" ${task === t ? 'aria-current="page"' : ''}>${taskNames[t]}</a>`).join('')}</div>
    ${introText(task)}
    ${task === 'railway' ? railBanner() : ''}
    <div class="head"><h3>Same brief, same seed</h3>${html}</div>
    <div class="grid studies-grid">${items.map((s) => seedCard(s)).join('')}</div>
    <div class="head">${h('What worked across all five seeds?', 'One attempt per seed')}${link('field/checks.csv', 'Original and reviewed checks')}</div>
    <p class="section-intro">Each cell counts verified passes out of five scheduled trials. A failure means a test ran and missed its target. Unknown means the test had no usable observation. Another ${pending} requirements in this brief need human judgment.</p>
    ${stateTable(groups, task)}
    ${task === 'village' && walkCases.length ? `<div class="study"><div><h3>Could the player move?</h3><span>Try four directions from the starting point. Inspect the paths to each house and see where a fixed route can miss a valid layout.</span></div><a class="btn thin" href="#walk">Explore walking maps</a></div>` : ''}
    ${task === 'village' ? coordinateLink('village') : ''}
    <div class="head"><h3>Coverage and timing</h3></div>
    ${table(
      ['Model', 'Rendered', 'All automatic checks', 'Distinct sources', 'Median time', 'Median output'],
      groups.map((g, i) => [
        nameOf(modelKeys[i]),
        g.renders + ' / ' + g.n,
        rateText(g),
        g.distinct_sources,
        time(g.median_seconds),
        g.median_output == null ? 'Unknown' : quant(g.median_output) + ' tokens',
      ]),
    )}
    <p class="note">Time includes local CPU inference, reading model files and browser checks, including attempts that ended early. A rendered frame can show an empty island. Manual requirements prevent a full completion claim.</p>
    <div class="links">${link('#experiment/' + esc(run(items[0].id).experiment), 'See all 15 trials')}${refRun(task) ? link(detail(refRun(task)) + '/' + esc(items[2].id), 'Compare with the authored control') : ''}${openValidation()}</div>`;
}

function editStudy(picked) {
  const groups = modelKeys.map((m) => fieldReport.evolving[m]);
  const { seed, html } = picker(
    'evolving',
    groups[0].final.ids.map((id) => fieldTrials.get(id).seed),
    picked,
  );
  const items = groups.map((g) =>
    g.final.ids.map((id) => fieldTrials.get(id)).find((r) => r.seed === seed),
  );
  const total = (key) => groups.reduce((a, g) => a + g[key], 0);
  const denom = groups.reduce((a, g) => a + g.n, 0) * 10;
  const gain = (key) => groups.reduce((a, g) => a + g.incoming[key], 0);
  const auto = (g) => Object.values(g.incoming).reduce((a, b) => a + b, 0) - g.incoming.manual;
  const stats = groups.map((g, i) => [
    nameOf(modelKeys[i]),
    g.rendered + ' / ' + g.n * 10,
    `<b>${g.incoming.new_pass} / ${auto(g)}</b>`,
    g.incoming.already_passed,
    g.incoming.still_failed,
    g.incoming.lost,
    g.incoming.inconclusive,
  ]);
  const keep = groups.map((g, i) => [
    nameOf(modelKeys[i]),
    Object.values(g.preservation).reduce((a, b) => a + b, 0),
    g.preservation.pass,
    g.preservation.fail,
    g.preservation.unobserved,
  ]);
  const timing = groups.map(({ timing: t }, i) => [
    nameOf(modelKeys[i]),
    t.passed,
    t.later,
    t.failed,
    t.incomplete,
    t.unknown,
  ]);
  const later = groups.flatMap((g, i) =>
    g.projects.flatMap((project) =>
      project.timing
        .filter((row) => row.timing === 'later')
        .map((row) => {
          const observed = (turn, text) =>
            link(
              '#history/' + esc(project.id) + '/' + turn + '-' + esc(row.criterion),
              text + ' on turn ' + turn,
            );
          return [
            nameOf(modelKeys[i]),
            fieldTrials.get(project.id).seed,
            testTitle(row.criterion),
            observed(row.requested, 'Failed'),
            observed(row.first_observed_pass, 'Passed'),
            row.final === 'unobserved'
              ? 'Unknown'
              : observed(10, row.final === 'pass' ? 'Passed' : 'Failed'),
          ];
        }),
    ),
  );
  return `<div class="head">${h('A town through ten requests', 'Evolving World · 15 projects')}</div>
    <p class="section-intro">Start with five houses. Add a river, tunnels, a train, pedestrians, night lighting, a scavenger hunt, a district and a second player. Finish with a visual polish request. Each model saw only the requests issued so far.</p>
    <article class="paper evidence-numbers">
      <div><b>${total('rendered')} / ${denom}</b><span>Scheduled turns rendered</span></div>
      <div><b>${gain('new_pass')} / ${groups.reduce((a, g) => a + auto(g), 0)}</b><span>Newly passing behaviors</span></div>
      <div><b>${gain('manual')}</b><span>Edit requirements awaiting review</span></div>
    </article>
    <div class="head"><h3>Compare the last requested turn</h3>${html}</div>
    <div class="grid studies-grid">${items.map((s) => seedCard(s)).join('')}</div>
    <div class="head"><h3>What changed when requested?</h3>${link('field/incoming.csv', 'Incoming checks CSV')}</div>
    <p class="section-intro">We tested each new behavior on both the previous and current versions. A gain requires a failure immediately before the request and a pass afterward. Seven automatic checks appear after turn one, with two on turn nine.</p>
    ${table(['Model', 'Turns rendered', 'Gains', 'Already passed', 'Still failed', 'Lost', 'Unknown'], stats)}
    <p class="note">The gain denominator includes every scheduled automatic opportunity, even when a test could not run. Five other requirements per project after turn one are manual. The same project contributes several observations.</p>
    ${window.MB.peer_review ? `<div class="study"><div><h3>Did both players move?</h3><span>One avatar stood still during the original check. See how each client responded to a different first step.</span></div><a class="btn thin" href="field/clients.html">Inspect the two clients</a></div>` : ''}
    <div class="head"><h3>Which behaviors appeared?</h3></div>
    ${table(
      ['Incoming check', ...modelKeys.map(nameOf)],
      Object.entries(groups[0].by_check)
        .filter(([, v]) => !v.manual)
        .map(([k]) => [
          testTitle(k),
          ...groups.map((g) => {
            const x = g.by_check[k];
            return `${x.new_pass} / ${g.n} gained · ${x.inconclusive} unknown`;
          }),
        ]),
    )}
    <div class="head"><h3>Did earlier passes survive?</h3>${link('field/preservation.csv', 'Retention CSV')}</div>
    <p class="section-intro">Each previous pass gets one follow-up at the next request. The same walk test can recur nine times. These counts describe the history of the builds and give no independent sample size for an effect estimate.</p>
    ${table(['Model', 'Earlier passes', 'Retained', 'Lost', 'Unknown'], keep)}
    <div class="head"><h3>Which edits did the kit reject?</h3>${link('edits.csv', 'Edit log CSV')}</div>
    ${table(
      ['Model', 'Batches rejected', 'Projects affected', 'Over beam limit'],
      groups.map(({ editor: e }, i) => [
        nameOf(modelKeys[i]),
        e.rejected,
        e.projects_affected,
        e.reasons['Too many dynamic lights'] || 0,
      ]),
    )}
    <p class="note">Each model had 50 scheduled turns. The guide permits eight rotating beams in a scene. Going over that limit rejects the entire batch and leaves the previous scene in place. Rejections can repeat in one project. Each rejected turn has no live test.</p>
    <div class="head"><h3>Did a failed feature work later?</h3>${link('field/timing.csv', 'First passes CSV')}</div>
    <p class="section-intro">We followed each automatic check from its requested turn to turn ten. We added this analysis after seeing a late pass in one town. It does not change any score.</p>
    ${table(['Model', 'Passed on request', 'Passed later', 'Always failed', 'Incomplete follow-up', 'Unknown at request'], timing)}
    <p class="note">Each row covers 35 checks. A pass on request can include an existing behavior. A later pass needs an observed failure on the requested turn. Incomplete follow-up means an initial failure, missing observations and no later confirmed pass. Earlier requests have more time to recover.</p>
    ${later.length ? `<h4>All observed late passes</h4>${table(['Model', 'Seed', 'Behavior', 'Request', 'First pass', 'Final check'], later, 'late-passes')}` : ''}
    <div class="head"><h3>All 15 histories</h3></div>
    ${table(
      ['Seed', ...modelKeys.map(nameOf)],
      groups[0].projects.map((p, i) => [
        fieldTrials.get(p.id).seed,
        ...groups.map((g) => {
          const project = g.projects[i];
          return link('#history/' + esc(project.id), project.rendered + '/10 rendered · timeline');
        }),
      ]),
    )}
    <div class="head"><h3>Final checks across five projects per model</h3></div>
    ${stateTable(
      groups.map((g) => g.final),
      'evolving',
    )}`;
}

function sourceStudy(picked) {
  const data = fieldReport.source;
  const inspection = data.inspection;
  const observed = inspection && run(inspection.id);
  const lua = inspection?.lua && run(inspection.lua.id);
  const pairedReading =
    lua && lua.steps[0].source_sha256 === inspection.lua.sha256
      ? `<p>${esc(inspection.lua.text)}</p>${link(path(lua) + 'World.lua.txt', 'Read the paired Lua file')}`
      : '';
  const feature =
    observed?.captures.includes('overview') && inspection.sha256 === observed.steps[0].source_sha256
      ? `<section class="split source-reading">
        <div class="frame"><img loading="lazy" width="960" height="600" src="${path(observed)}overview.png" alt="${esc(inspection.alt)}"></div>
        <div><div class="eyebrow">File review · Three.js · Seed ${inspection.seed}</div>
        <h3>${esc(inspection.title)}</h3><p>${esc(inspection.text)}</p>
        <div class="links">${link(detail(observed), 'Inspect seed 771')}${link(path(observed) + 'main.js.txt', 'Read JavaScript')}</div>
        </div>${pairedReading ? `<div class="lua-reading">${pairedReading}</div>` : ''}</section>`
      : '';
  const { seed, html } = picker(
    'source',
    data.pairs.map((p) => p.seed),
    picked,
  );
  const pair = data.pairs.find((p) => p.seed === seed);
  const flag = (v) => (v == null ? 'Unobserved' : v ? 'Yes' : 'No');
  const display = (target, key) =>
    `${target[key].pass} / ${target.n} <span class="note">· ${target[key].unobserved} unobserved</span>`;
  return `<div class="head">${h('What happens without the building kit?', 'Source diagnostic · 10 submissions')}</div>
    <p class="section-intro">Qwen3 4B wrote Lua for Virtual Matter and JavaScript for Three.js from the same five seed numbers. We parsed both languages. Only JavaScript ran in a restricted browser worker. A Lua syntax check cannot establish whether a Virtual Matter world starts or works.</p>
    ${introText('signal')}
    ${table(
      ['Target', 'Syntax accepted', 'Runtime clean', 'Frame detected'],
      [
        [
          'Three.js · JavaScript',
          display(data.threejs, 'syntax'),
          display(data.threejs, 'runtime'),
          display(data.threejs, 'render'),
        ],
        [
          'Virtual Matter · Lua',
          display(data.virtualmatter, 'syntax'),
          'No hosted session',
          'No hosted session',
        ],
      ],
    )}
    ${feature}
    <div class="head"><h3>Read the two submissions</h3>${html}</div>
    <div class="split code-pair">${[run(pair.js), run(pair.lua)].map((r) => `<article class="paper"><div class="eyebrow">${env(conf(r))} · ${syntaxLabel(r)}</div>${sourceText(r) ? rawCard(r) : '<p>Source unavailable.</p>'}${link(detail(r), 'Inspect execution and logs')}</article>`).join('')}</div>
    <div class="head"><h3>All matched pairs</h3>${link('field/source-pairs.csv', 'Source pairs CSV')}</div>
    ${table(
      ['Seed', 'JS parsed', 'Lua parsed', 'JS runtime clean', 'JS frame', 'Files'],
      data.pairs.map((p) => [
        p.seed,
        flag(p.js_parse),
        flag(p.lua_parse),
        flag(p.runtime),
        flag(p.render),
        link('#task/' + esc(p.js) + '/' + esc(p.lua), 'Compare'),
      ]),
    )}
    <p class="note">The worker looks for a canvas and pixel variation in the first screenshot. A clean runtime or a frame alone cannot establish gameplay. The two targets have different execution coverage, so these rows cannot rank platforms.</p>
    <div class="links">${link('#experiment/' + esc(run(pair.js).experiment), 'Full source experiment')}${link('#controls', 'Earlier camera import diagnostic')}</div>`;
}
function fieldData() {
  const files = [
    [
      'field/results.json',
      'All study estimates',
      'Counts, intervals, per-session evidence, seeds and provenance',
    ],
    ...(floorStudy
      ? [
          [
            'field/starting-floor.csv',
            'Starting floor comparison',
            'Three original and replayed actions on each of 60 builds',
          ],
          [
            'field/starting-floor.json',
            'Starting floor evidence',
            'Placement, browser trace summaries and hashes for the supplied floors',
          ],
        ]
      : []),
    ...(window.MB.peer_review
      ? [
          ['field/peer-motion.csv', 'Two-client movements', 'One row per player for each tested turn'],
          [
            'field/peer-motion.json',
            'Movement evidence',
            'Original inputs and reciprocal positions after reset',
          ],
        ]
      : []),
    ...(railReview
      ? [
          [
            'field/railway-review.json',
            'Railway correction',
            'Original and rechecked verdicts for all fifteen builds',
          ],
          [
            'field/railway-positions.csv',
            'Railway positions',
            'Start and twelve forward inputs in each build',
          ],
        ]
      : []),
    ['field/sessions.csv', 'Sessions', 'One row per model allocation with its final execution state'],
    [
      'field/checks.csv',
      'Final checks',
      'Original and reviewed outcomes by automatic criterion on the last requested turn',
    ],
    ['field/signal-pairs.csv', 'Matched beacon outcomes', 'Two toolkit conditions by model and seed'],
    ['field/incoming.csv', 'Incoming requirements', 'Before and after evidence classifications for edits'],
    [
      'field/timing.csv',
      'First observed passes',
      'Exploratory follow-up on each requested behavior across later edits',
    ],
    ['field/preservation.csv', 'Preservation', 'What happened to each earlier pass on the next turn'],
    ['field/source-pairs.csv', 'Source pairs', 'Lua and JavaScript diagnostics by seed'],
    ['field-plan.json', 'Allocation plan', '14 blocks, commands and plan IDs'],
    [
      'transitions.json',
      'Before and after evidence',
      'Full transition evidence including earlier pilots and controls',
    ],
    ['independent-audits.json', 'Regrade log', 'Same-team rerun from exported scene data'],
    ['validation/results.json', 'Grader controls', 'Predictions, observations and scene hashes'],
    ['trials.csv', 'Full trial inventory', 'Every released model trial and authored control'],
    [
      'checks.csv',
      'Checks by turn',
      'Every scheduled criterion, with its recorded grade and whether it could be observed',
    ],
    ['calls.csv', 'Model calls', 'Timing, tokens, context limits, prompt hashes and missing responses'],
    ['COLUMNS.md', 'Data dictionary', 'Identifiers, units, denominators and missing measurements'],
    ['edits.csv', 'Command reconstruction', 'Generated commands, model calls and resulting scene digests'],
    ['SHA256SUMS', 'Archive checksums', 'SHA-256 for each experiment download'],
  ];
  return `<div class="head">${h('Data and provenance', 'Field study 01')}</div>
  <p class="section-intro">The trial archives include the original request, submitted source, traces, images and recorded grades where available. Unobserved measurements stay empty. A repeated seed is a pairing key. Repeated outputs are included.</p>
  ${railBanner()}
  ${table(
    ['Download', 'Description', 'Format'],
    files.map(([url, label, detail]) => [
      fileLink(url, label),
      detail,
      url.includes('.') ? url.split('.').at(-1).toUpperCase() : 'Text',
    ]),
  )}
  <article class="paper"><h3>Recount the beacon results</h3>
  <p>Unpack the source snapshot and run this check in its top folder with Python 3.12. It uses only the standard library and the included checks.csv. No installation, model or archive download is required after that.</p>
  ${copy('python3 scripts/count_signal.py' + (familyReport ? '\npython3 scripts/count_signal.py --study family' : ''))}
  <p>The script checks the assigned seeds and counts a trial only when walking, rotation and switching all passed. It reports unobserved actions separately and keeps all ten assigned seeds in each denominator. This checks the arithmetic. Replaying a world is a separate test.</p>
  <div class="links">${source ? link('repository.zip', 'Source snapshot') : ''}${window.MB.linked_guides ? link('scripts/count_signal.py.txt', 'Read the counting script') : ''}${link('checks.csv', 'All scheduled checks')}</div></article>
  <article class="paper"><h3>Recreate the tables</h3><p>Unpack the source snapshot, install the pinned dependencies and run these commands from its root. The downloader accepts only the files and hashes listed in that snapshot.</p>
  ${copy('uv run python scripts/fetch_examples.py\nuv run python scripts/field_report.py --out exports/field')}
  <div class="links">${source ? link('repository.zip', 'Source snapshot') : ''}${snapshotLink('field')}${link('#reproduce', 'Full instructions')}${link('#findings', 'All experiment downloads')}</div>
  <p class="note">Study runner revision <code>${esc(fieldReport.revision)}</code>. The source snapshot also includes subsequent reporting and audit tools.</p></article>`;
}

function validationPage(key) {
  if (!validationRows.length) return methods();
  const code = (r) => r.task + '-' + r.variant;
  const name = (k) => esc(taskNames[k]);
  const cases = validationRows.filter((r) => r.kind === 'boundary');
  const narratives = {
    'railway-start-below':
      'The player starts at the underground station. Checking only the final height gave credit for going down. The revised check requires a supported surface start and a measured drop of at least two metres.',
    'signal-minimal':
      'The kit provides the camera, movement and toggle logic. A slab and a floating bar are enough to pass. The test cannot judge a believable rocky coast.',
    'signal-exact':
      'The rule requires a length greater than 0.8 m. A visible, moving bar at exactly 0.8 m misses the cutoff and also fails the dependent switch test.',
    'village-translated':
      'Moving the entire scene and player 1.5 m east preserves the walk to both interiors. The grader still checks the original world coordinates and fails the route.',
    'village-shell':
      'Open-topped walls satisfy the interior checks. A roof, furnishings and a convincing village still require a human judgment.',
    'treasure-blocked-left':
      'A wall stops the first player going left. Two different final positions still satisfy the original rule. The new test sees each player take a step to the right and confirms that the other client received the movement.',
  };
  const row = validationRows.find((r) => code(r) === key) || cases[0];
  const base = 'validation/' + esc(code(row)) + '/';
  const launch = (r) =>
    `<button class="btn light" data-play="validation/${esc(code(r))}/play.html" data-title="${esc(r.description)}" aria-label="Play ${esc(r.description)}">${icon} Play world</button>`;
  const group = (k) => validationRows.filter((r) => r.kind === k);
  const hits = (k) => group(k).filter((r) => r.as_predicted).length + ' / ' + group(k).length;
  const options = validationRows
    .map((r) => option(code(r), taskNames[r.task] + ' · ' + r.description, r === row))
    .join('');
  root.innerHTML = `<div class="page field-top">${tag('Methodology · Calibration')}<h1>What can the grader miss?</h1>
   <p class="lead">We exercised each automatic check on a reference build and a deliberately broken version. Another ${cases.length} cases test the boundaries. All scenes here are authored controls, excluded from model results.</p>
   <div class="links">${link('validation/results.json', 'Predictions and observations')}${window.MB.peer_review ? link('field/clients.html', 'Two-client recheck') : ''}${railReview ? link('#descent', 'Railway correction') : ''}${link('#method', 'Methodology')}${walkCases.length ? link('#walk', 'Walking maps') : ''}${fieldReport ? link('#field', 'Study results') : ''}</div></div>
   <div class="paper evidence-numbers">
     <div><b>${hits('reference')}</b><span>Reference builds as predicted</span></div>
     <div><b>${hits('fault')}</b><span>Fault cases as predicted</span></div>
     <div><b>${hits('boundary')}</b><span>Boundary cases as predicted</span></div>
   </div>
   <div class="head"><h2>Try a case</h2></div>
   <label class="validation-select"><span>Choose from all ${validationRows.length} cases</span><select id="case-choice">${options}</select></label>
   <section class="paper case-detail">
   <div class="eyebrow">${name(row.task)} · ${show(row.kind)}</div><h3>${esc(row.description)}</h3>
   <p>${esc(narratives[code(row)] || 'The targets below were specified before execution. Other checks can change as a consequence of this edit.')}</p>
   <div class="inline">${launch(row)}${link(base + 'play.html', 'Open player')}${link(base + 'world.json', 'Scene data')}${row.kind !== 'reference' ? link('validation/' + esc(row.task) + '-intact/play.html', 'Play original') : ''}</div>
   ${table(
     ['Test', 'Prediction', 'Observed', 'Evidence'],
     Object.entries(row.observed).map(([k, v]) => [
       testTitle(k),
       row.expected[k] ? pulse(row.expected[k]) : 'Unspecified',
       pulse(v),
       esc(row.evidence[k]),
     ]),
     'proof-table',
   )}
   ${row.positions_relative_to_offset ? `<p>After subtracting the 1.5 m offset, the spawn and door-route endpoints were <code>${esc(JSON.stringify(row.positions_relative_to_offset))}</code>.</p>` : ''}
   </section>
   <div class="head">${h('Where the checks can mislead', 'Boundary cases')}</div>
   <div class="split boundary-grid">${cases
     .map(
       (
         r,
       ) => `<article class="card"><div class="thumb"><a href="#validation/${esc(code(r))}"><img src="validation/${esc(code(r))}/overview.png" loading="lazy" alt="${esc(r.description)}"></a>${launch(r)}</div>
   <div class="pad"><h3>${link('#validation/' + esc(code(r)), esc(r.description))}</h3><p>${esc(narratives[code(r)])}</p><a class="link" href="#validation/${esc(code(r))}">Inspect the tests</a></div></article>`,
     )
     .join('')}</div>
   <article class="paper"><h2>How to read these cases</h2>
   <p>We recorded predictions before running the browser. The six intact scenes target 26 automated requirements. The ${group('fault').length} fault cases cover each requirement at least once. We added the underground start and two multiplayer cases after inspecting field results. Some mutations affect several behaviors. A fault case matches if every targeted check fails in a rendered scene with a clean runtime.</p>
   <p>The team that wrote the probes also designed these cases. They check specific failures and cannot estimate real-world accuracy. An unrelated implementation or another valid path could change the result. We report the boundary examples separately.</p>
   <h3>Run the checks</h3><p>Use the setup on the reproduction page. Browser versions can change individual pixels. Compare predicted and observed behaviors before comparing screenshot hashes.</p>
   ${copy('uv run python scripts/probe_controls.py --out exports/probe-controls.json')}
   <div class="links">${link('#reproduce', 'Set up the runner')}${link('validation/results.json', 'Recorded results')}</div></article>`;
  $('#case-choice').onchange = () => {
    const key = $('#case-choice').value,
      top = window.scrollY;
    history.replaceState(null, '', '#validation/' + key);
    validationPage(key);
    root.dataset.route = location.hash;
    $('#case-choice').focus({ preventScroll: true });
    window.scrollTo(0, top);
  };
}

function studyPlans() {
  const available = window.MB.supplements || [];
  const plans = [
    [
      'field',
      'Field study',
      145,
      'Three models face six briefs. We compare two toolkits, measure changes across ten turns and check raw source separately.',
      fieldReport,
      '#field',
    ],
    [
      'farm',
      'Litterbox Two',
      10,
      'One model writes the same farm for two targets. We check syntax and observe the JavaScript runtime. The playable farm is an authored reference.',
      window.MB.farm_pilot,
      '#farm',
    ],
    [
      'axes',
      'Coordinate study',
      40,
      'Early village and beacon failures led to this follow-up. We change one paragraph about height and depth for half of 20 fresh seed pairs.',
      axisReport,
      '#axes',
    ],
    [
      'family',
      'Model families',
      40,
      'Qwen2.5-Coder and SmolLM2 use the same context and output limits on Signal Rock across both toolkits.',
      familyReport,
      '#family',
    ],
  ].filter(
    ([key]) =>
      available.includes(key + '-plan.json') && available.includes(key.toUpperCase() + '_PROTOCOL.md'),
  );
  if (!plans.length) return '';
  return `<article class="paper"><h2>Study designs and evidence</h2>
  <p>These are the planned sample sizes. The gallery counts only released trials. We fixed the instructions, conditions and seeds for each study in our project history before sampling it. The plans have no external registration. The sponsor selected the tasks and models.</p>
  ${plans
    .map(([key, title, n, description, released, route]) => {
      const file = window.MB.sampling_snapshots?.[key];
      return `<section class="study-design"><div class="eyebrow">${n} planned trials · ${released ? 'Results available' : 'Protocol available'}</div><h3>${title}</h3>
      <p>${description}</p>
      <div class="links">${released ? link(route, 'Results') : ''}${link(key.toUpperCase() + '_PROTOCOL.md', 'Protocol')}${link(key + '-plan.json', 'Allocation JSON')}${snapshotLink(key)}</div>
      ${file ? `<details><summary>Identify the sampling code</summary><p class="mono">Revision ${esc(file.revision)}<br>Runner package SHA-256 ${esc(file.runner)}<br>Download SHA-256 ${esc(file.sha256)}</p></details>` : ''}</section>`;
    })
    .join('')}</article>`;
}

function signalChecks(rows, keys) {
  function count(c, n) {
    return `<span class="split-count"><b>${c.pass} / ${n}</b><span>${c.fail} failed · ${c.unobserved} unknown</span></span>`;
  }
  return `<div class="check-counts">${table(
    ['Model', 'Kit', 'Walk forward', 'Beam sweep', 'Light switch'],
    rows.flatMap((r, i) =>
      ['edits', 'assembly'].map((kit) => {
        const d = r[kit];
        return [
          nameOf(keys[i]),
          kit === 'edits' ? 'Primitive' : 'Assembly',
          ...['walk', 'spin', 'switch'].map((k) => count(d.criteria[k], d.n)),
        ];
      }),
    ),
  )}</div>
  <p class="note">Each row counts all ten trials. A failed action was tested. Unknown means the player test lacked usable evidence. Individual actions can pass in different builds.</p>`;
}
