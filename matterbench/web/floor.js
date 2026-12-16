'use strict';

const floorStudy = window.MB.starting_floor;
const floorCases = new Map((floorStudy?.cases || []).map((r) => [r.run, r]));
const kitLabel = (k) => (k === 'edits' ? 'Primitive' : 'Assembly');
const floorTitle = (r) => `${nameOf(r.model)} · ${kitLabel(r.workflow)} · seed ${r.seed}`;
const floorPlacement = {
  no_floor: 'No floor covered the starting point.',
  different_height: 'A floor covered the starting point at the wrong height.',
  supported: 'The original floor already supported the player. We left the scene unchanged.',
  unobserved: 'The original trial had no complete observation. We kept it in the counts and added nothing.',
};
const floorMarks = {
  new: ['+', 'Pass only with the supplied floor'],
  lost: ['−', 'Passed only before'],
  both: ['✓', 'Passed both'],
  neither: ['×', 'Passed neither'],
  unobserved: ['?', 'Incomplete evidence'],
};
function floorTrialLink(id) {
  return floorCases.has(id)
    ? `<a class="link rail-link" href="#floor/${esc(id)}">Inspect the starting floor replay</a>`
    : '';
}
function floorLink() {
  if (!floorStudy) return '';
  const { moved, identical } = floorNumbers();
  return `<div class="study"><div><div class="eyebrow">Replay · Same 60 model outputs</div>
    <h3>Who supplied the floor?</h3>
    <p>Adding a floor let ${moved} more players walk. In ${identical} cases, both eye-level screenshots were identical.</p></div>
    <a class="btn thin" href="#floor">Compare the builds</a></div>`;
}
function floorNumbers() {
  const amended = [...floorCases.values()].filter((r) => r.amended_sha256);
  const moved = amended.filter((r) => r.recorded.walk === 'fail' && r.replayed.walk === 'pass');
  return {
    amended: amended.length,
    moved: moved.length,
    identical: moved.filter((r) => r.unchanged_views.includes('ground')).length,
    gained: amended.filter((r) => floorResult(r) === 'new').length,
  };
}
function floorResult(r) {
  const before = Object.values(r.recorded),
    after = Object.values(r.replayed);
  if ([...before, ...after].includes('unobserved')) return 'unobserved';
  const a = before.every((v) => v === 'pass'),
    b = after.every((v) => v === 'pass');
  return a ? (b ? 'both' : 'lost') : b ? 'new' : 'neither';
}
function floorCard(item, changed, view) {
  const adjusted = changed && item.amended_sha256;
  const r = run(item.run);
  const title = adjusted
    ? 'With supplied floor'
    : changed
      ? item.baseline
        ? 'No change'
        : 'No replay'
      : 'Model output';
  const base = adjusted ? 'field/floors/' + esc(item.run) + '/' : path(r);
  const observed = changed ? item.diagnostic : item.baseline;
  const actions = changed ? item.replayed : item.recorded;
  const image = adjusted ? item.frames[view] : r.captures.includes(view);
  const moved = observed ? metres(observed.spawn[2] - observed.forward[2]) : null;
  const notice = changed && !adjusted ? floorPlacement[item.placement] : '';
  return `<article class="card floor-card">
    <div class="pad"><div class="eyebrow">${changed ? 'Diagnostic replay' : 'Original trial'}</div><h2 class="compact">${title}</h2></div>
    ${
      notice
        ? `<div class="floor-skip">${notice}</div>`
        : `<div class="thumb">${image ? `<img src="${base}${view}.png" alt="${title}, ${view} view">` : '<span class="unavailable">No capture</span>'}
       ${adjusted || hasWorld(r) ? `<button type="button" class="play" aria-label="Play ${title}" data-title="${title} · Signal Rock" data-play="${base}play.html">${icon}</button>` : ''}</div>`
    }
    <div class="pad"><div class="sample-checks">${['walk', 'spin', 'switch'].map((k) => `<span class="test-state ${actions[k]}">${supportIcons[actions[k]]} ${testTitle(k)}</span>`).join('')}</div>
    <p class="note">${moved ? `Forward distance after two inputs · ${moved}` : 'Movement unobserved'}</p>
    <div class="links">${adjusted ? link(base + 'world.json', 'Modified scene JSON') : !changed ? link(detail(r), 'Inspect original trial') : ''}
    ${!notice && image ? link(base + view + '.png', 'Full capture') : ''}</div></div></article>`;
}
function floorGrid(groups, rows, selected) {
  const mark = (key) => `<span class="floor-mark ${key}" aria-hidden="true">${floorMarks[key][0]}</span>`;
  return `<div class="floor-grid-wrap">
    <div class="floor-grid"><span class="floor-keys">Seed</span>${Array.from({ length: 10 }, (_, i) => `<span>${711 + i}</span>`).join('')}
    ${groups
      .map(
        (g) => `<strong>${nameOf(g.model)} <span>${kitLabel(g.workflow)}</span></strong>
    ${rows
      .filter((r) => r.model === g.model && r.workflow === g.workflow)
      .map((r) => {
        const key = floorResult(r),
          title = esc(floorTitle(r) + ' · ' + floorMarks[key][1]);
        return `<a href="#floor/${esc(r.run)}" data-floor-run="${esc(r.run)}" aria-label="${title}" title="${title}" ${selected === r.run ? 'aria-current="true"' : ''}>${mark(key)}</a>`;
      })
      .join('')}`,
      )
      .join('')}</div>
    <div class="floor-key">${Object.entries(floorMarks)
      .map(([k, v]) => `<span>${mark(k)} ${v[1]}</span>`)
      .join('')}</div>
    </div>`;
}
function floorPage(id) {
  if (!floorStudy) return fieldPage('signal');
  const groups = floorStudy.groups;
  const totals = floorNumbers();
  const rows = [...floorCases.values()].sort(
    (a, b) =>
      modelKeys.indexOf(a.model) - modelKeys.indexOf(b.model) ||
      b.workflow.localeCompare(a.workflow) ||
      a.seed - b.seed,
  );
  const selected =
    floorCases.get(id) ||
    rows.find((r) => r.model === 'qwen3-4b' && r.workflow === 'assembly' && r.seed === 716) ||
    rows[0];
  const explanation =
    floorPlacement[selected.placement] +
    (selected.amended_sha256 ? ' We placed a 3 m square at foot height.' : '');
  const pair = (g, k) => `${g.recorded[k].pass} → ${g.replayed[k].pass}`;
  root.innerHTML = `<div class="page"><a class="link" href="#field/signal/${selected.seed}">← Original beacon test</a></div>
    ${head('Who supplied the floor?', `We added a square floor to ${totals.amended} scenes. It let ${totals.moved} more players walk. In ${totals.identical} of those, the eye-level screenshot stayed byte-for-byte identical. The original model scores stay unchanged.`, 'Starter kit diagnostic · 60 existing trials')}
    <label class="validation-select"><span>Choose a trial</span><select id="floor-choice">${rows.map((r) => option(r.run, floorTitle(r), r.run === selected.run)).join('')}</select></label>
    <p class="floor-caption"><b id="floor-outcome">${floorMarks[floorResult(selected)][1]}.</b> ${explanation}</p>
    ${selected.amended_sha256 ? `<div class="floor-views"><div class="chips" role="group" aria-label="Compare camera views"><button data-floor-view="overview">Overview</button><button data-floor-view="ground">Ground</button></div><span id="floor-image-match" aria-live="polite"></span></div>` : ''}
    <div class="floor-pair"></div>
    <div class="head">${h('Did all three checks pass?', 'Original → replay')}</div>
    <p class="section-intro">The ${totals.gained} plus signs mark builds that passed all three tests only with the added floor. Select any square to inspect the two views. The counts include trials with missing observations.</p>
    ${floorGrid(groups, rows, selected.run)}
    ${table(
      [
        'Model',
        'Kit',
        'Floor added',
        'All three',
        'New passes',
        'Distinct new sources',
        'Lost passes',
        'Unobserved',
      ],
      groups.map((g) => [
        nameOf(g.model),
        kitLabel(g.workflow),
        g.placement.no_floor + g.placement.different_height + ' / ' + g.n,
        `<b>${pair(g, 'all')}</b>`,
        g.changes.new,
        g.distinct_new,
        g.changes.lost,
        g.changes.unobserved,
      ]),
    )}
    <p class="note">Two seeds can produce exactly the same scene. The distinct source count uses the original scene hashes of newly passing trials. Repeats stay in the trial counts.</p>
    <div class="head">${h('Which actions changed?', 'Passes out of ten · Original → replay')}</div>
    ${table(
      ['Model', 'Kit', 'Walk', 'Rotate', 'Switch', 'No floor here', 'Wrong height'],
      groups.map((g) => [
        nameOf(g.model),
        kitLabel(g.workflow),
        pair(g, 'walk'),
        pair(g, 'spin'),
        pair(g, 'switch'),
        g.placement.no_floor,
        g.placement.different_height,
      ]),
    )}
    <p class="note">The final two columns refer to the original starting point. “No floor here” means no walkable surface at any height at those X and Z coordinates. “Wrong height” means there was a surface, but the player’s feet missed it.</p>
    <article class="paper">
      <h3>What this comparison tells us</h3>
      <p>We designed this replay after inspecting the first 15 of 60 builds. We used the original scenes, input sequence and light thresholds. Only unsupported starts received a visible teal floor. We left the player position, camera and every model-authored part in place. The new surface can still float or overlap a wall.</p>
      <p>Walking is one of the tested behaviors. Providing the floor supplies part of the solution. A gain here is credit for the starter kit. It cannot tell us how a model would use a different template, how a hosted engine performs or whether a human would enjoy the scene.</p>
      <h3>Reproduce the diagnostic</h3><p>After downloading the archives, rerun the original and modified scenes in local Chromium. This command makes no model calls.</p>
      ${copy('uv run python scripts/inspect_floor.py --out exports/floor --compare-release')}
      <div class="links">${link('STARTING_FLOOR.md', 'Protocol')}${link('field/starting-floor.csv', 'All 60 pairs · CSV')}${link('field/starting-floor.json', 'Evidence · JSON')}${link('#reproduce', 'Set up the runner')}${link('#field/signal', 'Original results')}${axisReport ? link('#axes/signal', 'Change only the guide') : ''}</div>
    </article>`;
  function setView(view) {
    $('.floor-pair').innerHTML = floorCard(selected, false, view) + floorCard(selected, true, view);
    for (const button of $$('[data-floor-view]')) {
      const shown = button.dataset.floorView === view;
      button.setAttribute('aria-pressed', String(shown));
      button.classList.toggle('on', shown);
    }
    const match = $('#floor-image-match');
    if (match)
      match.textContent = !selected.frames[view]
        ? 'No replay capture'
        : selected.unchanged_views.includes(view)
          ? 'Identical PNGs in this view'
          : 'The captures differ in this view';
  }
  $$('[data-floor-view]').forEach((button) => (button.onclick = () => setView(button.dataset.floorView)));
  setView('overview');
  $('#floor-choice').onchange = (e) => {
    location.hash = 'floor/' + e.target.value;
  };
}
