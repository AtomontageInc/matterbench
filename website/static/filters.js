"use strict";
(() => {
  const box = document.querySelector("[data-benchmark]");
  if (!box) return;
  const schedule = document.querySelector("details[data-schedule]");
  if (schedule) {
    const showProgress = () => {
      if (location.hash === "#progress") schedule.open = true;
    };
    showProgress();
    addEventListener("hashchange", showProgress);
  }
  const {trials, ballots} = JSON.parse(box.dataset.report);
  const fields = [...box.querySelectorAll("[data-dimension]")];
  const count = box.querySelector("[data-count]");
  const empty = box.querySelector("[data-empty]");
  const label = n => n === 1 ? "trial" : "trials";
  const noFilter = v => !v || v === "all";
  function refresh() {
    const matches = trials.filter(t => fields.every(f =>
      noFilter(f.value) || f.value === String(t[f.dataset.dimension] ?? "unknown")));
    const ids = new Set(matches.map(t => t.trial_id));
    let message = matches.length + " of " + trials.length + " " + label(trials.length)
      + " · " + matches.filter(t => t.complete).length + " complete";
    if (box.dataset.benchmark === "object") {
      const known = matches.filter(t => t.complete && t.possible);
      const full = known.filter(t => t.earned === t.possible).length;
      message += known.length ? " · " + full + " of " + known.length + " objects passed all checks" : " · No object checks recorded";
    }
    count.textContent = message;
    empty.hidden = !!matches.length;
    box.querySelectorAll("[data-trial]").forEach(r => { r.hidden = !ids.has(r.dataset.trial); });
    const panel = box.querySelector("[data-doc-panel]");
    if (panel) {
      const filtering = fields.some(field => !noFilter(field.value));
      let shown = 0;
      for (const group of panel.querySelectorAll("[data-documentation]")) {
        const entries = [...group.querySelectorAll("[data-doc-id]")];
        for (const entry of entries) {
          entry.hidden = !ids.has(entry.dataset.docId);
          entry.nextElementSibling.hidden = !entry.hidden;
        }
        group.hidden = filtering && !entries.some(entry => !entry.hidden);
        group.querySelector("[data-doc-diff]").hidden = entries.some(entry => entry.hidden);
        if (!group.hidden) shown++;
      }
      panel.hidden = !shown;
    }
    const guides = box.querySelector("[data-guide-use]");
    if (guides) {
      const rows = [...guides.querySelectorAll("[data-guide-id]")];
      for (const row of rows) row.hidden = !ids.has(row.dataset.guideId);
      guides.hidden = rows.every(row => row.hidden);
    }
    for (const chart of box.querySelectorAll("[data-chart]")) {
      let visible = false;
      for (const bar of chart.querySelectorAll("[data-items]")) {
        // Bars have one fixed value of every filter dimension.
        bar.hidden = !bar.dataset.items.split(" ").some(id => ids.has(id));
        if (!bar.hidden) visible = true;
      }
      chart.querySelector("[data-none]").hidden = visible;
    }
  }
  for (const field of fields) field.addEventListener("change", refresh);
  box.querySelector("[data-clear]").addEventListener("click", () => {
    fields.forEach(field => { field.value = "all"; });
    refresh();
  });
  refresh();

  const review = box.querySelector("[data-review]");
  if (!review) return;
  const pick = sel => review.querySelector(sel);
  const match = pick("[data-match]"), judge = pick("[data-judge]"), start = pick("[data-begin]");
  const note = pick("[data-step-note]"), election = pick("[data-election]"), save = pick("[data-save]");
  const buttons = [...review.querySelectorAll("[data-choice]")];
  const panel = pick(".vote-shots");
  let vote, generation = 0;
  function show() {
    const index = vote.choices.length, token = ++generation;
    note.textContent = "View " + (index + 1) + " of 2. Wait for both images.";
    election.hidden = false;
    buttons.forEach(b => { b.disabled = true; });
    panel.replaceChildren();
    const images = vote.orders[index].map((id, i) => {
      const img = document.createElement("img");
      img.alt = "View " + (i ? "B" : "A");
      const fig = document.createElement("figure"), caption = document.createElement("figcaption");
      caption.textContent = img.alt;
      fig.append(img, caption);
      panel.append(fig);
      img.src = trials.find(t => t.trial_id === id).render;
      return img.decode();
    });
    Promise.all(images).then(() => {
      if (token !== generation) return;
      note.textContent = "Decision " + (index + 1) + " of 2. Choose a view, a tie or unsure.";
      buttons.forEach(b => { b.disabled = false; });
    }).catch(() => {
      if (token === generation) note.textContent = "A view could not load. Restart when both records are available.";
    });
  }
  start.addEventListener("click", () => {
    const code = judge.value.trim();
    if (!/^[a-zA-Z0-9_-]{3,48}$/.test(code)) {
      note.textContent = "Enter a reviewer code with 3 to 48 letters, digits, dashes or underscores.";
      judge.focus();
      return;
    }
    if (!save.hidden) URL.revokeObjectURL(save.href);
    save.hidden = true;
    const target = ballots.find(b => b.comparison === match.value);
    const order = [...target.order];
    if (crypto.getRandomValues(new Uint8Array(1))[0] % 2) order.reverse();
    vote = {version: "mb-preference-1", id: crypto.randomUUID(), judge: code,
      family: target.family, comparison: target.comparison, brief_sha256: target.brief_sha256,
      orders: [order, [...order].reverse()], choices: []};
    match.disabled = judge.disabled = true;
    start.textContent = "Restart review";
    show();
  });
  buttons.forEach(button => button.addEventListener("click", () => {
    if (!vote || vote.choices.length >= 2 || button.disabled) return;
    vote.choices.push(button.dataset.choice);
    if (vote.choices.length === 1) return show();
    election.hidden = true;
    match.disabled = judge.disabled = false;
    start.textContent = "Start review";
    save.href = URL.createObjectURL(new Blob([JSON.stringify(vote, null, 2) + "\n"], {type:"application/json"}));
    save.hidden = false;
    note.textContent = "Both decisions recorded locally. Download the file to keep them.";
    save.focus();
  }));
})();
