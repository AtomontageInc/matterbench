'use strict';

const farmDemo = window.MB.farm_reference;
const farmPlay = (label = 'Play reference') =>
  `<button type="button" class="btn" data-play="farm/index.html" data-title="Litterbox Two · authored reference">${icon} ${label}</button>`;
const listFor = (tid) => runs.filter((r) => conf(r).task === tid);
const trialSearch = (tid) => '#explore/q/' + new URLSearchParams({ Task: tasks[tid].title });
const farmReady = () => Boolean(farmDemo?.captures?.includes('overview'));
const farmRecording = () =>
  farmDemo?.recording ? '<a href="farm/watch.html" class="link">Watch 1:22</a>' : '';

function farmLink() {
  if (!farmReady()) return '';
  return `<section class="new-task">
   <a class="promo-shot" href="#farm"><img src="farm/overview.png" width="960" height="600" alt="The reference farm with a cow, pig, hen and open barn" loading="lazy"><span class="taskno">Authored reference</span></a>
   <div><div class="eyebrow">Task 006 · Simulation</div><h2>${link('#farm', 'Litterbox Two')}</h2>
   <p>Can a farm respond to a player’s actions? Follow a hungry cow from pasture to trough and back, then try a second refill.</p>
   <div class="inline">${farmPlay()}${farmRecording()}${link('#farm', 'Inspect the brief')}</div></div></section>`;
}
function briefsPage() {
  const controls = stats.map((t) => {
    const ref = refRun(t.id),
      farm = t.id === 'farm' && farmReady(),
      trials = listFor(t.id);
    const modelN = trials.filter((r) => r.kind === 'model').length;
    const url = farm ? '#farm' : trials.length ? trialSearch(t.id) : '#method';
    const img = farm ? 'farm/overview.png' : ref ? path(ref) + 'overview.png' : null;
    const playButton = farm ? farmPlay('Play') : ref ? play(ref) : '';
    const follow =
      fieldReport && Object.hasOwn(taskNames, t.id) ? link('#field/' + esc(t.id), 'Study results') : '';
    return `<article class="card task-card">
      ${img ? `<div class="thumb"><a href="${url}"><img width="960" height="600" src="${img}" loading="lazy" alt="${esc(t.title)} · authored example"></a><span class="taskno">Authored reference</span>${playButton}</div>` : ''}
      <div class="pad"><span class="label">Task ${esc(t.number)} · v${esc(t.version)} · ${esc(t.turns.length)} ${t.turns.length === 1 ? 'turn' : 'turns'}</span>
      <h2 class="compact">${link(url, esc(t.title))}</h2>
      <p>${esc(t.turns[0].prompt)}</p>
      ${
        t.turns.length > 1
          ? `<details><summary>Read the next ${t.turns.length - 1} requests</summary><ol start="2">${t.turns
              .slice(1)
              .map((q) => `<li>${esc(q.prompt)}</li>`)
              .join('')}</ol></details>`
          : ''
      }
      <details><summary>${t.turns.flatMap((q) => q.requirements).length} requirements</summary><ol>${t.turns
        .flatMap((q) => q.requirements)
        .map(
          (q) =>
            `<li>${esc(q.criterion)} <small>${q.probe === 'review' ? 'Human review' : 'Controlled check'}</small></li>`,
        )
        .join('')}</ol></details>
      <div class="links">${t.id === 'farm' && farmReady() ? link('#farm', 'Farm task') : ''}${trials.length ? link(trialSearch(t.id), 'All trials (' + trials.length + ')') : ''}${follow}${link('briefs/' + esc(t.id) + '.json', 'Task JSON')}</div>
      <p class="note">${modelN ? modelN + ' model trials' : 'No model trials in this gallery'} · ${esc(t.kind)} · ${esc(t.assets)}</p></div>
    </article>`;
  });
  root.innerHTML =
    head(
      'Task library',
      'Read the requests and criteria before comparing builds. Each picture below shows an authored reference. The trials include raw model output and unsuccessful attempts.',
      'Versioned briefs · ' + stats.length + ' tasks',
    ) +
    `<div class="links">${farmReady() ? link('#farm', 'Litterbox Two') : ''}${openValidation()}${link('#method', 'Method and limitations')}${link('TASKS.md', 'Create a task')}</div>
    <div class="grid brief-grid">${controls.join('')}</div>`;
}
function farmSource() {
  const results = window.MB.farm_pilot;
  if (!results) return '';
  const trials = listFor('farm').filter((r) => r.kind === 'model' && conf(r).variant === 'farm-source-v1');
  if (!trials.length) return '';
  const pick = (target) => trials.filter((r) => conf(r).environment === target);
  const scripts = pick('threejs'),
    lua = pick('virtualmatter');
  const coverage = results.coverage;
  const describeSyntax = (what, target) => {
    const c = coverage[target];
    return `${what} · ${c.syntax.pass} accepted, ${c.syntax.fail} rejected, ${c.syntax.unobserved} unobserved`;
  };
  const flag = (val) => (val == null ? 'Unobserved' : val ? 'Yes' : 'No');
  const pairs = [...new Set(trials.map((r) => conf(r).sample_seed))]
    .sort((a, b) => a - b)
    .map((seed) => {
      const a = scripts.find((r) => conf(r).sample_seed === seed),
        b = lua.find((r) => conf(r).sample_seed === seed);
      return [
        seed,
        a ? link(detail(a), syntaxLabel(a)) : 'Missing',
        b ? link(detail(b), syntaxLabel(b)) : 'Missing',
        flag(a?.grade.execution.runtime),
        flag(a?.grade.execution.render),
        a && b ? link(detail(a) + '/' + esc(b.id), 'Both files') : 'Unpaired',
      ];
    });
  return `<section class="farm-records"><div class="head">${h('How far did the model get?', 'Separate source pilot · ' + trials.length + ' trials')}</div>
   <p class="section-intro">We gave Qwen3 4B the same farm brief, the technical guide for each platform and up to 4,096 output tokens per submission. Only JavaScript was eligible for browser tests. Lua went to a local parser. No hosted Virtual Matter session ran.</p>
   <div class="split farm-summary"><p>${describeSyntax('JavaScript', 'threejs')}</p><p>${describeSyntax('Lua', 'virtualmatter')}</p></div>
   ${table(['Seed', 'Three.js', 'Virtual Matter', 'JS runtime clean', 'JS frame', 'Inspect'], pairs)}
   <p class="note">Every scheduled seed is included. Source acceptance and frame detection cannot establish the feeding behavior. None of the eleven player requirements have human ratings. These are exploratory trials, outside the six-brief field study.</p>
   <div class="links">${link(trialSearch('farm'), 'All farm records')}${link('#experiment/' + esc(trials[0].experiment), 'Experiment details')}${link('farm/source.csv', 'Source results CSV')}${link('farm/results.json', 'Full results JSON')}${link('farm-plan.json', 'Allocation plan')}${link(expFile(trials[0]), 'Raw evidence ZIP')}</div></section>`;
}

function farmPage() {
  if (!farmReady()) return briefsPage();
  const t = tasks.farm,
    parts = t.turns[0].requirements;
  const labels = {
    overview: 'Farm',
    herd: 'Animals',
    barn: 'Inside the barn',
    refill: 'Refill',
    eating: 'Eating',
    departure: 'Departure',
  };
  const ref = farmDemo.checks;
  root.innerHTML = `<section class="hero farm-hero">
    <div>${tag('Task 006 · v' + esc(t.version) + ' · Simulation')}
    <h1>Litterbox Two</h1>
    <p>A farm should react when you put out food. Watch what happens before a refill, while the cow eats and after the trough empties. Then try again without restarting.</p>
    <div class="inline">${farmPlay()}${farmRecording()}<a href="farm/index.html" class="link">Full-page player</a></div>
    <p class="note">This example was authored specifically for the inspection procedure. The model receives the written brief and technical instructions. We withhold this scene and its assets.</p></div>
    <div><div class="hero-art"><img id="farm-shot" src="farm/overview.png" alt="Authored reference farm" width="960" height="600">
    <div class="hero-label"><span class="tag">Authored reference</span></div></div>
    <div class="farm-shots">${farmDemo.captures.map((name, i) => `<button data-capture="${esc(name)}" aria-pressed="${i === 0}">${labels[name]}</button>`).join('')}</div></div>
    </section>
    <div class="farm-guide"><div><b>Explore</b><span>Walk with WASD, or tap Walk for touch controls. Drag to turn. Follow the path through the barn doors.</span></div>
    <div><b>Feed</b><span>Choose Herd for a closer look. Press E or tap Refill trough. Let the cow leave before trying again.</span></div>
    <div><b>Listen</b><span>Turn sound on to hear synthesized calls from the cow, pig and hen. Sound starts off. R resets the scene.</span></div></div>
    <div class="head">${h('One brief for both platforms', 'Practical track · From scratch')}</div>
    ${introText('farm')}
    <p class="section-intro">Any geometry, material system, camera and documented input can satisfy the request. The test focuses on three animals, a walkable interior and one repeatable interaction. This task sits outside the original starter suite.</p>
    <div class="links">${link('farm/task.json', 'Task JSON')}${link('FARM_PROTOCOL.md', 'Evaluation protocol')}${link('#tasks', 'All briefs')}</div>
    ${farmSource()}
    <section><div class="head">${h('Try the inspection yourself', 'Player checklist')}</div>
    <p class="section-intro">Watch for 30 seconds with the trough empty. Feed the cow twice, allowing up to 30 seconds for each cycle. This practice checklist is private to the page. It clears when you leave and contributes no benchmark scores.</p>
    <div class="paper farm-criteria">${parts
      .map(
        (
          q,
          i,
        ) => `<label class="criterion-row"><span><small>${String(i + 1).padStart(2, '0')}</small>${esc(q.criterion)}</span>
      <select aria-label="${esc(q.id)} observation" data-criterion="${esc(q.id)}">${option('', 'Unobserved')}${option('seen', 'Observed')}${option('missed', 'Missed')}</select></label>`,
      )
      .join('')}
      <div class="check-total"><span id="farm-tally" role="status"></span><button id="farm-clear" class="btn thin">Clear checklist</button></div></div></section>
    <article class="paper"><h2>How the reference was tested</h2>
    <p>Keyboard input drove the Three.js example with a fixed simulation clock. The browser recorded joint positions, camera movement and the visible hay geometry. A separate check counted audio oscillators with the output muted. That checks the sound trigger, leaving listening quality to a person.</p>
    ${table(
      ['Meal', 'Distance before', 'At trough', 'Distance after', 'Feed level over time'],
      ref.feeding.map((r, i) => [
        i + 1,
        r.cow_distance_before + ' m',
        r.distance_at_meal + ' m',
        r.distance_after + ' m',
        r.fill_fraction.map(pct).join(' · '),
      ]),
    )}
    <p class="note">Distances are measured to the cow’s standing position at the trough. These observations describe only the authored example. There are no human ratings.</p>
    <div class="links">${link('farm/checks.json', 'Browser evidence')}${snapshotLink('farm')}${source ? link('repository.zip', 'Source including farm reference') : ''}${link('#reproduce', 'Reproduce')}</div>
    ${copy('uv run python scripts/check_farm.py --out exports/farm-check')}</article>`;
  $$('[data-capture]').forEach(
    (button) =>
      (button.onclick = () => {
        $('#farm-shot').src = 'farm/' + button.dataset.capture + '.png';
        $('#farm-shot').alt = 'Authored reference · ' + labels[button.dataset.capture];
        $$('[data-capture]').forEach((b) => b.setAttribute('aria-pressed', String(b === button)));
      }),
  );
  const criteria = $$('[data-criterion]');
  function tally() {
    const n = (key) => criteria.filter((c) => c.value === key).length;
    $('#farm-tally').textContent = `${n('seen')} observed · ${n('missed')} missed · ${n('')} unobserved`;
  }
  criteria.forEach((c) => (c.onchange = tally));
  $('#farm-clear').onclick = () => {
    criteria.forEach((c) => (c.value = ''));
    tally();
  };
  tally();
}
