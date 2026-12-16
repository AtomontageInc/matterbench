'use strict';

// This local exercise shows what a screenshot leaves out. It never submits or aggregates answers.
const visualPairs = window.MB.visual_pairs || [];
function lookLink() {
  if (!visualPairs.length) return '';
  return `<section class="study visual-invite"><div>${tag('Try a comparison')}<h3>Can you tell which world works?</h3>
    <p>Inspect two builds without their labels, then reveal the checks and try them yourself.</p></div>
    <a class="btn thin" href="#look">Compare two builds</a></section>`;
}

function lookPage(requested) {
  if (!visualPairs.length) return explore();
  const ids = stats.map((t) => t.id).filter((k) => visualPairs.some((p) => p.task === k));
  const tid = ids.includes(requested) ? requested : ids[0];
  const pool = visualPairs.filter((p) => p.task === tid);
  const titleOfTask = task(run(pool[0].ids[0])).title;
  let queue = [],
    last,
    trialPair,
    chosen,
    view,
    revealed;
  const drawIndex = (n) => Math.floor(Math.random() * n);
  function fresh() {
    if (!queue.length) {
      queue = pool.slice();
      for (let i = queue.length - 1; i > 0; i--) {
        const j = drawIndex(i + 1);
        [queue[i], queue[j]] = [queue[j], queue[i]];
      }
      if (queue.length > 1 && queue.at(-1) === last) queue.unshift(queue.pop());
    }
    trialPair = last = queue.pop();
    chosen = trialPair.ids.map(run);
    if (drawIndex(2)) chosen.reverse();
    view = 'overview';
    revealed = false;
  }
  fresh();
  root.innerHTML = `<div class="page field-top">${tag('Visual comparison · Private exercise')}
    <h1>Can you tell which world works?</h1>
    <p class="lead">Two models or two guides, the same request and seed. Look at both camera views before you reveal the results.</p>
    </div>
    ${ids.length > 1 ? `<div class="task-tabs">${ids.map((k) => `<a href="#look/${esc(k)}" ${k === tid ? 'aria-current="page"' : ''}>${esc(taskNames[k] || tasks[k].title)}</a>`).join('')}</div>` : ''}
    <section class="look-area" aria-label="World comparison">
      <div class="head">${h(esc(titleOfTask), pool.length + ' eligible ' + (pool.length === 1 ? 'pair' : 'pairs'))}
      <div class="look-buttons" role="group" aria-label="Viewpoint">
        <button type="button" data-view="overview" aria-pressed="true">Overview</button>
        <button type="button" data-view="ground" aria-pressed="false">Ground level</button>
      </div></div>
      <div id="look-prompt"></div>
      <div class="look-pair"></div>
      <div id="look-answer"></div>
    </section>
    <article class="paper look-method"><h3>How we pair worlds</h3>
    <p>Each pair comes from one experiment. The task, seed, kit, budget and environment match. Only the model configuration or the technical guide differs. Both builds had to reach their final turn, render, supply two common views and receive every automated decision. We exclude pairs with identical files in both views. The trial archive retains all attempts.</p>
    <p>Pair order and left or right placement are randomized here. View names are shared, but scene scale and camera framing can differ. This sample favors projects that rendered. Choices stay in memory until you change pairs. They never enter a ranking. The public data contains the identities, so use the separate private ballots for formal reviews.</p>
    <div class="links">${link('visual-pairs.json', 'Eligible pairs')}${link('#method', 'Scoring method')}${link('REPRODUCIBILITY.md#blinded-evaluation-and-playtests', 'Private ballot instructions')}${link('#explore', 'Every trial')}</div></article>`;

  function images() {
    for (const btn of $$('button[data-view]'))
      btn.setAttribute('aria-pressed', String(btn.dataset.view === view));
    for (const [i, r] of chosen.entries()) {
      const label = i === 0 ? 'A' : 'B';
      const img = $('#look-image-' + label);
      img.alt = `World ${label} · ${view === 'ground' ? 'ground level' : 'overview'}`;
      img.src = path(r) + view + '.png';
    }
  }
  function prompt() {
    const turns = task(chosen[0]).turns;
    const brief =
      turns.length === 1
        ? `<p>${esc(turns[0].prompt)}</p>`
        : `<details><summary>Read all ${turns.length} requests</summary><ol>${turns.map((t) => `<li>${esc(t.prompt)}</li>`).join('')}</ol></details>`;
    $('#look-prompt').innerHTML = brief;
    $('.look-pair').innerHTML = chosen
      .map((r, i) => {
        const label = i === 0 ? 'A' : 'B';
        return `<article><div class="look-image"><img width="960" height="600" id="look-image-${label}" alt=""><b>${label}</b></div><div class="look-outcome" id="look-${label}"></div></article>`;
      })
      .join('');
    images();
    function options(title, id, labels) {
      return `<fieldset><legend>${title}</legend><div class="look-buttons">${['A', 'B', 'tie'].map((k, i) => `<label><input type="radio" name="${id}" value="${k}"><span>${labels[i]}</span></label>`).join('')}</div></fieldset>`;
    }
    $('#look-answer').innerHTML = `<div class="look-choices">
      ${options('Which would you explore?', 'preference', ['World A', 'World B', 'Tie'])}
      ${options('Which passed more checks?', 'prediction', ['World A', 'World B', 'Same count'])}
      <button class="btn" type="button" id="reveal">Reveal results</button>
      </div>
      <p class="note">Both answers are optional. Your choices stay on this page.</p>`;
    $('#reveal').onclick = reveal;
  }
  function reveal() {
    if (revealed) return;
    revealed = true;
    const preference = $('input[name="preference"]:checked')?.value;
    const prediction = $('input[name="prediction"]:checked')?.value;
    const counts = chosen.map((r) => r.grade.checks.filter((c) => c.status === 'pass').length);
    const winning = counts[0] === counts[1] ? 'tie' : counts[0] > counts[1] ? 'A' : 'B';
    for (const [i, r] of chosen.entries()) {
      const code = conf(r),
        label = i === 0 ? 'A' : 'B';
      const observed = r.grade.checks.filter((c) => c.probe !== 'review');
      const pending = r.grade.checks.length - observed.length;
      $('#look-' + label).innerHTML = `<div class="look-result">
        <div class="eyebrow">World ${label} · ${esc(origin(r))}</div><h3>${nameOf(code.model)}</h3>
        <p>${esc(show(code.workflow))} · ${esc(docs(code))} guide${code.sample_seed == null ? '' : ' · seed ' + esc(code.sample_seed)}</p>
        <b>${counts[i]} / ${observed.length} automated checks passed${railSuffix(r.id)}</b>
        ${reviewLink(r.id)}
        <div class="sample-checks">${observed.map((c) => `<span class="test-state ${c.status === 'pass' ? 'pass' : 'fail'}">${c.status === 'pass' ? '✓' : '×'} ${testTitle(c.id)}</span>`).join('')}</div>
        ${pending ? `<p class="note">${pending} more require human review.</p>` : ''}
        <div class="inline">${play(r, true)}${link(detail(r), 'Inspect trial')}</div>
      </div>`;
    }
    const result =
      winning === 'tie'
        ? 'Both worlds passed the same number of checks.'
        : `World ${winning} passed more checks.`;
    const reply =
      preference === 'tie'
        ? 'You rated them equally.'
        : preference
          ? `You preferred World ${preference}.`
          : '';
    const guess = prediction
      ? prediction === winning
        ? 'Your prediction matched the tests.'
        : 'Your prediction differed from the tests.'
      : '';
    $('#look-answer').innerHTML = `<div class="look-reveal" tabindex="-1" role="status"><h3>${result}</h3>
      <p>${reply} ${guess} The checks only cover specific actions. They cannot establish which world you would enjoy more.</p>
      <div class="inline">${pool.length > 1 ? '<button class="btn" type="button" id="another">Next pair</button>' : ''}${link(detail(chosen[0]) + '/' + esc(chosen[1].id), 'Compare the evidence')}${link('#experiment/' + esc(trialPair.experiment), 'Full experiment')}</div></div>`;
    if ($('#another'))
      $('#another').onclick = () => {
        fresh();
        prompt();
        const first = $('[data-view="overview"]');
        first.focus({ preventScroll: true });
        $('.look-area').scrollIntoView({ block: 'start' });
      };
    $('.look-reveal').focus({ preventScroll: true });
    const area = $('.look-pair');
    if (area.getBoundingClientRect().top < 0) area.scrollIntoView({ block: 'start' });
  }
  for (const btn of $$('button[data-view]'))
    btn.onclick = () => {
      view = btn.dataset.view;
      images();
    };
  prompt();
}
