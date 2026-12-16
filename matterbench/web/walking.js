'use strict';

const walkCases = window.MB.village_walking || [];
const walkCode = (r) => r.run || r.control;
const walkName = (r) =>
  r.run
    ? nameOf(r.model) + ' · seed ' + r.seed
    : r.control === 'village-intact'
      ? 'Reference village'
      : 'Reference shifted 1.5 m east';

function walkPlan(row) {
  const scale = 23;
  const [sx, , sz] = row.spawn;
  const corners = [
    [sx - 3, sz - 3],
    [sx + 3, sz + 3],
  ];
  for (const [, x, , z, width, , depth] of row.obstacles) {
    corners.push([x - width / 2, z - depth / 2], [x + width / 2, z + depth / 2]);
  }
  const xs = corners.map((p) => p[0]),
    zs = corners.map((p) => p[1]);
  const minX = Math.floor(Math.min(...xs)) - 1,
    minZ = Math.floor(Math.min(...zs)) - 1,
    width = Math.ceil(Math.max(...xs)) - minX + 1,
    depth = Math.ceil(Math.max(...zs)) - minZ + 1;
  const unit = Math.max(width, depth) / 18;
  const mapX = (v) => ((v - minX) * scale).toFixed(2);
  const mapZ = (v) => ((v - minZ) * scale).toFixed(2);
  const shapes = ['water', 'floor', 'wall']
    .map((kind) =>
      row.obstacles
        .filter((p) => p[0] === kind)
        .map(
          ([, x, y, z, w, h, d]) =>
            `<rect class="map-${kind}" x="${mapX(x - w / 2)}" y="${mapZ(z - d / 2)}" width="${w * scale}" height="${d * scale}"><title>${kind} · top ${+(y + h / 2).toFixed(2)} m</title></rect>`,
        )
        .join(''),
    )
    .join('');
  const reached = row.other_positions.map(([x, , z]) => `M${mapX(x)} ${mapZ(z)}h0.01`).join('');
  const targets = row.targets
    .map(
      ({ center: [x, , z], keys }) =>
        `<circle class="target-dot" cx="${mapX(x)}" cy="${mapZ(z)}" r="${8 * unit}"><title>${keys ? 'Reachable center' : 'No walking path to center'}</title></circle>`,
    )
    .join('');
  const directions = { w: 'v-' + scale / 2, a: 'h-' + scale / 2, s: 'v' + scale / 2, d: 'h' + scale / 2 };
  const paths = row.targets.filter((t) => t.keys);
  const routes = paths
    .map(({ keys }, index) => {
      const legs = [...keys].map((k) => directions[k]).join(' ');
      return `<path class="walk-path" data-line-index="${index}" ${index ? 'hidden' : ''} d="M${mapX(sx)} ${mapZ(sz)} ${legs}" stroke-width="${4 * unit}"/>`;
    })
    .join('');
  const pathButtons = paths
    .map(({ keys }, i) => {
      const summary = keys
        .match(/(.)\1*/g)
        .map((group) => group[0].toUpperCase() + (group.length > 1 ? ' × ' + group.length : ''))
        .join(' → ');
      return `<button type="button" class="btn thin" aria-pressed="${i === 0}" data-path-index="${i}">${esc(summary)}</button>`;
    })
    .join('');
  const title = `Top view of ${walkName(row)}. ${row.first_moves} of 4 directions moved the player. ${row.positions_including_spawn} distinct positions including the start.`;
  return `<div class="plan-wrap">
    <svg role="img" aria-label="${esc(title)}" viewBox="0 0 ${width * scale} ${depth * scale}" class="walk-plan">
      ${shapes}
      <path class="map-reach" d="${reached}" stroke-width="${Math.max(3, 3.8 * unit)}"/>
      ${targets}
      ${routes}
      <circle cx="${mapX(sx)}" cy="${mapZ(sz)}" r="${6 * unit}" class="map-start"/>
    </svg>
    <div class="plan-legend"><span>Start</span><span>Walking positions</span><span>House centers</span><span>Walls</span><span>Floor</span></div>
    ${pathButtons ? `<div class="path-buttons">${pathButtons}</div><p class="note">Select a path to highlight it. In the player, press R to reset before trying each route.</p>` : ''}
    </div>`;
}

function walkDetails(row) {
  const record = row.run ? run(row.run) : null;
  const inspect = record
    ? link(detail(record), 'Original trial')
    : link('#validation/' + row.control, 'Original test');
  if (!row.spawn)
    return `<article class="paper"><h2>No walkable scene to test</h2><p>The edit batch was rejected. This trial stays in the inventory and has no movement observations.</p>${inspect}</article>`;
  const playNow = record
    ? play(record, true)
    : `<button type="button" class="btn" data-play="validation/${row.control}/play.html" data-title="${walkName(row)}">${icon} Play reference</button>`;
  const destinations = row.targets.filter((t) => t.keys);
  const keys = Object.entries(row.endpoints)
    .filter(([, pos]) => pos.some((v, i) => v !== row.spawn[i]))
    .map(([k]) => k.toUpperCase());
  const floor = row.underfoot_heights_m;
  const min = floor.length ? Math.min(...floor.map((h) => Math.abs(row.spawn[1] - h))) : null;
  const gap =
    min == null
      ? 'No floor covers the starting coordinates.'
      : min >= 0.305
        ? `The nearest floor at the starting coordinates is ${+min.toFixed(2)} m from foot level.`
        : 'A floor at the starting coordinates is within the step height.';
  const walkLabel =
    keys.length === 4
      ? 'All four keys moved the player.'
      : keys.length === 0
        ? 'No key moved the player.'
        : keys.join(', ') + ' moved the player.';
  return `<div class="walk-focus">
     ${walkPlan(row)}
     <div class="walk-text"><div class="eyebrow">${row.run ? 'Model trial' : 'Authored control'}</div><h2>${walkName(row)}</h2>
      <p>${walkLabel} ${gap} The largest step the player can climb is about 0.30 m.</p>
      <dl>
        <div><dt>Reachable positions including start</dt><dd>${quant(row.positions_including_spawn)}</dd></div>
        <div><dt>Starting height</dt><dd>${+row.spawn[1].toFixed(2)} m</dd></div>
        <div><dt>Floor heights at start</dt><dd>${floor.length ? floor.map((n) => +n.toFixed(2)).join(', ') + ' m' : 'None'}</dd></div>
        <div><dt>Centers within reach</dt><dd>${row.targets.length ? destinations.length + ' / ' + row.targets.length : 'None placed'}</dd></div>
        <div><dt>Original interior test</dt><dd>${pulse(row.fixed_route)}</dd></div>
      </dl>
      <div class="inline">${playNow}${inspect}</div>
    </div>
    </div>`;
}
function walkingPage(requested) {
  if (!walkCases.length) return fieldReport ? fieldPage('village') : methods();
  const controls = walkCases.filter((c) => c.control);
  const cases = walkCases
    .filter((c) => c.run)
    .sort((a, b) => modelKeys.indexOf(a.model) - modelKeys.indexOf(b.model) || a.seed - b.seed);
  const builds = cases.filter((c) => c.spawn);
  const stuck = builds.filter((c) => c.first_moves === 0);
  const selected =
    walkCases.find((c) => walkCode(c) === requested) ||
    controls.find((c) => c.control === 'village-translated');
  const alt = cases.find((c) => c.model === 'qwen3-4b' && c.seed === 731);
  const routes = walkCases.reduce((a, b) => a + (b.browser_confirmed_routes || 0), 0);
  root.innerHTML = `<div class="page field-top">
    ${tag('Fishing Village · Follow-up analysis')}<h1>Could the player move?</h1>
    <p class="lead">${stuck.length} of ${builds.length} rendered villages left the player stuck at the start. We tried all four walking keys and searched for other ways to reach two houses.</p>
    <div class="links">${link('#field/village', 'Main study')}${link('field/village-walking.json', 'Measurements')}${link('#validation/village-translated', 'Grader controls')}</div>
    </div>
    <article class="paper walk-lab">
      <label class="validation-select"><span>Inspect a village</span><select id="walk-choice">${[...controls, ...cases].map((c) => option(walkCode(c), walkName(c), c === selected)).join('')}</select></label>
      <div id="walk-evidence" aria-live="polite">${walkDetails(selected)}</div>
      <p class="note">W moves up the map. The plan combines all heights. Dots show distinct walking positions projected onto the ground. Stacked floors and coincident points can overlap. Decorations are hidden.</p>
    </article>
    <div class="head">${h('A fixed route can miss a valid layout', 'Authored comparison')}</div>
    <p class="section-intro">Moving the reference village and its player 1.5 metres east kept both houses reachable. The original check required exact coordinates and marked the shifted village as a failure. Compare that to a model build where the floor starts three metres above the player.</p>
    <div class="links">${link('#walk/village-intact', 'Original layout')}${link('#walk/village-translated', 'Shifted layout')}${alt ? link('#walk/' + alt.run, 'Three-metre gap') : ''}</div>
    <div class="head">${h('All scheduled villages', 'Model trials only')}</div>
    ${table(
      ['Model and seed', 'Keys that moved', 'Positions¹', 'House centers²', 'Fixed test'],
      cases.map((c) => [
        link('#walk/' + c.run, walkName(c)),
        c.spawn ? c.first_moves + ' / 4' : 'No scene',
        c.spawn ? quant(c.positions_including_spawn) : '—',
        !c.spawn
          ? '—'
          : c.targets.length
            ? c.targets.filter((t) => t.keys).length + ' / ' + c.targets.length
            : 'None placed',
        pulse(c.fixed_route),
      ]),
    )}
    <p class="note">¹ Includes the start. ² Reached out of placed cabin centers. Starting inside a cabin can put its center within a single step. These counts cannot establish a walk through the door.</p>
    <article class="paper">
    <h2>How we checked</h2>
    <p>We added this analysis after seeing the results. The original scores are unchanged. We searched all states reachable with W, A, S and D in half-metre steps, using the player’s floor, step, wall and water rules. For each scene we also tried each first key from a reset in Chromium. For each reachable center we checked the endpoint of one shortest route in the browser. The browser confirmed ${routes} endpoints, including those in the two authored controls.</p>
    <p>Each target is a point within 0.5 m of a cabin center on both horizontal axes and 0.05 m in elevation. It must differ from the start. The model cases use only the kit’s cabin locations. The two references use the intended interior centers. We excluded trains, hatches, other movement modes and judgments of what counts as an inhabitable building. This is a check of the supplied player’s movement, which can step past thin walls.</p>
    <div class="links">${link('#reproduce', 'Set up the runner')}${link('field/village-walking.json', 'Results JSON')}</div>
    ${copy('uv run python scripts/inspect_village.py --out exports/village-walking.json')}</article>${coordinateLink('village')}`;
  $('#walk-evidence').onclick = (event) => {
    const pick = event.target.closest('[data-path-index]');
    if (!pick) return;
    for (const b of $$('[data-path-index]')) b.setAttribute('aria-pressed', String(b === pick));
    for (const line of $$('[data-line-index]'))
      line.toggleAttribute('hidden', line.dataset.lineIndex !== pick.dataset.pathIndex);
  };
  $('#walk-choice').onchange = () => {
    const choice = walkCases.find((c) => walkCode(c) === $('#walk-choice').value);
    history.replaceState(null, '', '#walk/' + walkCode(choice));
    root.dataset.route = location.hash;
    $('#walk-evidence').innerHTML = walkDetails(choice);
  };
}
