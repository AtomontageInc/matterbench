'use strict';

const familyReport = window.MB.family;
const familyTrials = new Map((familyReport?.sessions || []).map((s) => [s.id, s]));
function familyLink() {
  if (!familyReport) return '';
  return `<section class="study"><div>${tag('Model families · 40 fresh trials')}<h3>Does the toolkit result carry over?</h3>
    <p>Compare SmolLM2 with Qwen on the same beacon task, using a common context window for both kits.</p></div>
    <a class="btn thin" href="#family">Compare families</a></section>`;
}

function extraStudies() {
  if (!familyReport || !axisReport || !visualPairs.length)
    return lookLink() + coordinateLink() + familyLink();
  return `<section><div class="head">${h('Explore the evidence', 'Further comparisons')}</div>
    <div class="reading-grid">
      <a href="#look"><div class="eyebrow">Try it yourself</div><h3>Can you tell which world works?</h3><p>Choose between two unlabeled builds, reveal the tests and try both.</p></a>
      <a href="#axes"><div class="eyebrow">40 trials</div><h3>Which way is up?</h3><p>We added one paragraph on height and depth. See what happened to the floors.</p></a>
      <a href="#family"><div class="eyebrow">40 trials</div><h3>Do other models behave the same way?</h3><p>Compare Qwen and SmolLM2 on the same beacon task, with equal context limits.</p></a>
    </div></section>`;
}

function familyPage(picked) {
  if (!familyReport) return fieldPage('signal');
  const keys = ['qwen-1.5b', 'smollm2-1.7b'];
  const labels = { edits: 'Primitive', assembly: 'Assembly' };
  const values = keys.flatMap((k) =>
    Object.keys(labels).map((kit) => {
      const d = familyReport.signal[k][kit];
      return [
        nameOf(k),
        labels[kit],
        d.renders + ' / ' + d.n,
        time(d.median_seconds),
        d.median_input == null ? 'Unknown' : quant(d.median_input),
        d.median_output == null ? 'Unknown' : quant(d.median_output),
      ];
    }),
  );
  const diff = familyReport.change_difference_pp;
  root.innerHTML = `<div class="page field-top">${tag('Model families · Exploratory follow-up')}
    <h1>Does the toolkit result carry over?</h1>
    <p class="lead">All three models in the original study were Qwen variants. We repeated the beacon task with Qwen2.5-Coder 1.5B and SmolLM2 1.7B, a general instruction model from a different family.</p>
    <div class="links">${link('family/index.html', 'Full report')}${link('FAMILY_PROTOCOL.md', 'Protocol')}${link('#explore/family', 'All 40 trials')}${link('#field/signal', 'Original study')}</div>
    </div>
    ${signalStudy(picked, true)}
    <div class="head">${h('How much did the change differ?', 'Across families')}${link('family/sessions.csv', 'Trials CSV')}</div>
    <p class="section-intro">The difference between toolkit changes was <b>${diff > 0 ? '+' : ''}${diff} percentage points</b>, subtracting the Qwen change from the SmolLM2 change. Each successful attempt moves its own rate by ten percentage points. A tie cannot establish equivalent ability.</p>
    ${table(['Model', 'Kit', 'Rendered', 'Median time', 'Median input', 'Median output'], values)}
    <p class="note">Time includes loading, CPU inference and browser checks. Input and output are tokens. A median needs all ten observations. The same text can cost different numbers of tokens.</p>
    <article class="paper"><h2>Why keep this separate?</h2>
      <p>We selected the model and question after seeing early field results. We fixed the new seeds, order and analysis before generating any of these 40 trials. Each attempt used an 8,192-token context, at most 1,400 output tokens, a ten-minute limit and one generation. Assembly had twice this context in the original study.</p>
      <p>Within each toolkit the recorded prompt matches across both models. Parameter count, training data, specialization and tokenizer differ. One task and two small models cannot establish a general family advantage.</p>
      <div class="links">${link('family/results.json', 'Analysis JSON')}${link('family-plan.json', 'Study design')}${link('#reproduce', 'Set up the runner')}${snapshotLink('family')}</div>
      ${copy('uv run python scripts/family_report.py --out exports/family')}</article>`;
  const chooser = $('#seed-choice');
  chooser.onchange = () => {
    const y = window.scrollY;
    history.replaceState(null, '', '#family/' + chooser.value);
    familyPage(chooser.value);
    root.dataset.route = location.hash;
    $('#seed-choice').focus({ preventScroll: true });
    window.scrollTo(0, y);
  };
}
