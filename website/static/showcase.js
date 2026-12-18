// PURPOSE: filter and sort the recorded 3D asset showcase cards by their
// recorded tags (model, harness, task, environment, render type) and score.
// No network request: every card is already in the page HTML.
(function () {
  const grid = document.querySelector(".showcase-grid");
  if (!grid) return;
  const cards = Array.from(grid.querySelectorAll("[data-showcase-card]"));
  const filters = Array.from(document.querySelectorAll("[data-showcase-filter]"));
  const sort = document.querySelector("[data-showcase-sort]");
  const clear = document.querySelector("[data-showcase-clear]");
  const count = document.querySelector("[data-showcase-count]");
  const empty = document.querySelector("[data-showcase-empty]");

  function apply() {
    let shown = 0;
    for (const card of cards) {
      let match = true;
      for (const select of filters) {
        const value = select.value;
        const key = select.dataset.showcaseFilter;
        if (value !== "all" && card.dataset[key] !== value) match = false;
      }
      card.hidden = !match;
      if (match) shown += 1;
    }
    const mode = sort ? sort.value : "score";
    const sorted = cards.slice().sort(function (a, b) {
      if (mode === "score") return Number(b.dataset.score) - Number(a.dataset.score);
      if (mode === "task") return a.dataset.task.localeCompare(b.dataset.task);
      if (mode === "model") return a.dataset.model.localeCompare(b.dataset.model);
      if (mode === "harness") return a.dataset.harness.localeCompare(b.dataset.harness);
      return a.querySelector("h3").textContent.localeCompare(b.querySelector("h3").textContent);
    });
    for (const card of sorted) grid.appendChild(card);
    if (count) count.textContent = shown + " recorded asset" + (shown === 1 ? "" : "s");
    if (empty) empty.hidden = shown !== 0;
  }

  for (const select of filters) select.addEventListener("change", apply);
  if (sort) sort.addEventListener("change", apply);
  if (clear) {
    clear.addEventListener("click", function () {
      for (const select of filters) select.value = "all";
      if (sort) sort.value = "score";
      apply();
    });
  }
  apply();
})();
