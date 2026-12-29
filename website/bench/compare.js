"use strict";

// The evidence pages are usable without this enhancement, including static
// plots and links to the unmodified measurements and complete recordings.
const one = (parent, query) => parent.querySelector(query);
const all = (parent, query) => Array.from(parent.querySelectorAll(query));
const modal = document.getElementById("detail");
const content = document.getElementById("detail-content");
let active = null;
let previous = null;

function display(title, node, source) {
  previous = source;
  document.getElementById("dialog-title").textContent = title;
  content.replaceChildren(node);
  modal.showModal();
}
one(modal, "[data-close]").addEventListener("click", () => modal.close());
modal.addEventListener("click", e => {
  if (e.target === modal) modal.close();
});
modal.addEventListener("close", () => {
  const film = one(content, "video");
  if (film) film.pause();
  content.replaceChildren();
  previous?.focus({preventScroll: true});
});
for (const trigger of all(document, "[data-open]")) {
  const template = document.getElementById(trigger.dataset.open);
  if (!template) continue;
  trigger.addEventListener("click", () => {
    active?.pause();
    display(template.dataset.title, template.content.cloneNode(true), trigger);
  });
}

function setupPlayback(section) {
  const play = one(section, "[data-play]");
  const cards = all(section, "[data-trace]");
  if (!play || !cards.length) return;
  const videos = cards.map(card => one(card, "video"));
  const visibleVideos = () => videos.filter((v, i) => !cards[i].hidden);
  const views = all(section, "[data-view]");
  const bar = one(section, ".playback");
  const slider = one(bar, "input");
  const speed = one(bar, "[data-speed]");
  const caption = one(bar, "output");
  const alert = one(section, ".play-issue");
  let mode = "front";
  let playing = false;
  let generation = 0;
  let rate = 1;
  let animation = 0;
  const setLabel = label => { one(play, "span").textContent = label; };
  const duration = () => Math.max(0, ...visibleVideos().map(v => v.duration || 0));
  const atEnd = v => v.ended || (v.duration > 0 && v.duration - v.currentTime < .002);

  function render() {
    const length = duration();
    const now = Math.max(0, ...visibleVideos().map(v => v.currentTime));
    slider.value = length ? Math.round(now / length * 1000) : 0;
    slider.setAttribute("aria-valuetext", now.toFixed(2) + " seconds");
    caption.textContent = now.toFixed(1) + " s";
    if (playing) animation = requestAnimationFrame(render);
  }

  function pause() {
    generation++;
    playing = false;
    videos.forEach(v => v.pause());
    cancelAnimationFrame(animation);
    play.classList.remove("playing");
    setLabel(visibleVideos().every(atEnd) ? "Replay" : play.dataset.label);
    if (active === api) active = null;
    render();
  }

  const api = {pause};

  function showStill(card, pose) {
    const image = one(card, ".shot");
    const descriptions = {
      front: "front view", profile: "side view",
      held: "guest holding the lift control", released: "guest after releasing the control"
    };
    const format = pose === "held" || pose === "released" ? ".png" : ".jpg";
    image.src = image.dataset.base + "/" + pose + format;
    image.alt = one(card, "h2").textContent + ", " + descriptions[pose];
    one(card, ".enlarge").href = image.src;
  }

  function view(next) {
    mode = next;
    views.forEach(b => b.setAttribute("aria-pressed", String(b.dataset.view === next)));
    for (const card of all(section, "[data-stills]")) {
      showStill(card, next === "film" ? "profile" : next);
    }
    cards.forEach((card, i) => {
      const shot = one(card, "img");
      const zoom = one(card, ".enlarge");
      const movie = mode === "film";
      shot.hidden = movie;
      videos[i].hidden = !movie;
      if (movie) zoom.href = videos[i].src;
      else showStill(card, mode);
    });
    bar.hidden = next !== "film";
    alert.hidden = true;
  }

  function seek(t) {
    videos.forEach(v => {
      if (Number.isFinite(v.duration)) v.currentTime = Math.min(t, v.duration);
    });
    render();
  }

  // Give paired recordings a common start even if one takes longer to load.
  function prepare(v) {
    if (v.readyState >= 3 || atEnd(v)) return Promise.resolve();
    return new Promise((resolve, reject) => {
      const cleanup = () => {
        clearTimeout(timer);
        v.removeEventListener("canplay", ready);
        v.removeEventListener("error", fail);
      };
      const ready = () => { cleanup(); resolve(); };
      const fail = () => { cleanup(); reject(new Error("Cannot load recording")); };
      const timer = setTimeout(fail, 15000);
      v.addEventListener("canplay", ready);
      v.addEventListener("error", fail);
      if (v.error) fail();
      else v.preload = "auto";
    });
  }

  async function start() {
    if (active && active !== api) active.pause();
    const order = ++generation;
    if (mode !== "film") {
      view("film");
      seek(0);
    }
    const selected = visibleVideos();
    if (!selected.length) return;
    if (selected.every(atEnd)) seek(0);
    active = api;
    playing = true;
    play.classList.add("playing");
    setLabel("Pause");
    videos.forEach(v => { v.playbackRate = rate; });
    try {
      await Promise.all(selected.map(prepare));
      if (order !== generation) return;
      await Promise.all(selected.filter(v => !atEnd(v)).map(v => v.play()));
      if (order !== generation) return;
      cancelAnimationFrame(animation);
      render();
    } catch (e) {
      if (order !== generation) return;
      pause();
      view("profile");
      alert.replaceChildren("Playback unavailable. Download the recordings instead. ");
      cards.forEach((card, i) => {
        if (card.hidden) return;
        const a = document.createElement("a");
        a.href = videos[i].src;
        a.download = card.dataset.trace + ".mp4";
        a.className = "text-link";
        a.textContent = one(card, "h2").textContent;
        alert.append(a);
      });
      alert.hidden = false;
    }
  }

  play.addEventListener("click", () => playing ? pause() : start());
  views.forEach(b => b.addEventListener("click", () => {
    pause();
    view(b.dataset.view);
    setLabel(play.dataset.label);
  }));
  videos.forEach(v => v.addEventListener("ended", () => {
    if (visibleVideos().every(atEnd)) pause();
  }));
  section.addEventListener("model-selection", () => {
    pause();
    if (mode === "film") view("front");
    setLabel(play.dataset.label);
  });
  slider.addEventListener("input", () => {
    const position = slider.valueAsNumber / 1000;
    pause();
    seek(position * duration());
    setLabel(visibleVideos().every(atEnd) ? "Replay" : play.dataset.label);
  });
  speed.addEventListener("click", () => {
    rate = rate === 1 ? 0.5 : rate === 0.5 ? 0.25 : 1;
    videos.forEach(v => { v.playbackRate = rate; });
    speed.textContent = rate + "×";
    speed.setAttribute("aria-label", "Playback speed " + rate + "×. Change speed");
  });
  one(bar, "[data-restart]").addEventListener("click", () => {
    pause();
    seek(0);
    start();
  });

  cards.forEach((card, i) => {
    const zoom = one(card, ".enlarge");
    const picture = one(card, "img");
    zoom.addEventListener("click", e => {
      if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      e.preventDefault();
      pause();
      const movie = mode === "film";
      const full = document.createElement(movie ? "video" : "img");
      full.src = zoom.href;
      const title = one(card, "h2").textContent;
      if (movie) {
        full.controls = true;
        full.muted = true;
        full.playsInline = true;
        full.currentTime = videos[i].ended ? 0 : videos[i].currentTime;
        full.playbackRate = rate;
      } else {
        full.alt = picture.alt;
      }
      display(title, full, zoom);
      if (movie) full.play().catch(() => {});
    });
    picture.addEventListener("click", () => zoom.click());
    videos[i].addEventListener("click", () => play.click());
  });
}

function setupPlot(plot) {
  const graph = one(plot, ".graph");
  const slider = one(graph, "input");
  const cursor = one(graph, ".cursor");
  const lines = all(graph, "polyline");
  const outputs = all(plot, "[data-readout]");
  const names = all(plot, ".legend").map(v => v.textContent.trim());
  const last = Math.max(...lines.map(line => line.points.numberOfItems)) - 1;
  const span = Number(slider.max);
  function show() {
    const tick = Math.min(last,slider.valueAsNumber);
    slider.value = tick;
    cursor.setAttribute("visibility", "visible");
    cursor.setAttribute("transform", "translate(" + (1000 * tick / span) + " 0)");
    const readings = lines.map((line, i) => {
      const value = tick >= line.points.numberOfItems ? "—" :
        ((130 - line.points.getItem(tick).y) / 1.8).toFixed(2).replace(/^-0\.00$/, "0.00") + "°";
      outputs[i].textContent = value;
      return line.hasAttribute("hidden") ? "" : names[i] + " " + value;
    }).filter(Boolean);
    const time = ((tick - 24) / 60).toFixed(2) + " s";
    slider.setAttribute("aria-valuetext", time + ", " + readings.join(", "));
    one(plot, ".caption span").textContent = time + " from press";
  }
  slider.addEventListener("input", show);
  slider.addEventListener("focus", show);
  const section = plot.closest(".models");
  if (section) section.addEventListener("model-selection", () => {
    const cards = all(section, ".model-grid article").filter(c => one(c,".shot"));
    lines.forEach((line, i) => {
      line.toggleAttribute("hidden", cards[i].hidden);
      outputs[i].closest(".legend").hidden = cards[i].hidden;
    });
    show();
    clear();
  });
  slider.addEventListener("pointermove", e => {
    if (e.pointerType !== "mouse" || e.buttons) return;
    const rect = slider.getBoundingClientRect();
    slider.value = Math.round((e.clientX - rect.left) / rect.width * span);
    show();
  });
  function clear() {
    if (slider === document.activeElement) return;
    outputs.forEach(o => { o.textContent = ""; });
    cursor.setAttribute("visibility", "hidden");
    one(plot, ".caption span").textContent = "Time from press · 60 Hz";
  }
  slider.addEventListener("pointerleave", clear);
  slider.addEventListener("blur", clear);
}

all(document, "[data-compare]").forEach(setupPlayback);
all(document, ".plot").forEach(setupPlot);
all(document, "[data-js]").forEach(el => { el.hidden = false; });
document.addEventListener("visibilitychange", () => {
  if (document.hidden) active?.pause();
});

function imageGroup(section, buttons, cards) {
  let latest = 0;
  const error = document.createElement("p");
  error.className = "view-status";
  error.setAttribute("role", "alert");
  error.hidden = true;
  one(section, ".cards").before(error);
  buttons.forEach(button => button.addEventListener("click", async () => {
    const request = ++latest;
    const group = button.parentElement;
    error.hidden = true;
    group.setAttribute("aria-busy","true");
    try {
      // Wait until every frame is ready so the two sides always show the same step.
      const frames = await Promise.all(cards.map(async card => {
        const shot = one(card, ".shot");
        const next = new Image();
        const replay = shot.dataset.replay && ["player", "walk"].includes(button.dataset.pose);
        const base = replay ? shot.dataset.replay : shot.dataset.base;
        next.src = base + "/" + button.dataset.pose + "." + (shot.dataset.extension || "jpg");
        await next.decode();
        return {card, shot, next, replay};
      }));
      if (latest !== request) return;
      buttons.forEach(b => b.setAttribute("aria-pressed", String(b === button)));
      frames.forEach(({card, shot, next, replay}) => {
        shot.src = next.src;
        const label = one(card, "[data-replay-badge]");
        if (label) label.hidden = !replay;
        const age = one(card, "[data-age]");
        if (age) age.hidden = button.dataset.pose !== "first";
        const caption = button.title || button.textContent.trim();
        shot.alt = (card.dataset.title || one(card,"h2").textContent) + ", " + caption +
          (replay ? ", local Studio replay" : "");
        one(card,".enlarge").href = next.src;
      });
    } catch {
      if (latest === request) {
        error.textContent = "Couldn’t load all views. Tap the view again to retry.";
        error.hidden = false;
      }
    } finally {
      if (latest === request) group.removeAttribute("aria-busy");
    }
  }));
  all(section, "[data-case]").forEach(card => {
    const zoom = one(card,".enlarge");
    const picture = one(card,".shot, .end-frame");
    if (!picture || !zoom) return;
    zoom.addEventListener("click", e => {
      if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      e.preventDefault();
      const full = document.createElement("img");
      full.src = picture.src;
      full.alt = picture.alt;
      display(picture.alt, full, zoom);
    });
    picture.addEventListener("click", () => zoom.click());
  });
}
all(document, ".paired").forEach(section => {
  if (one(section, ".cards")) {
    imageGroup(section, all(section,"[data-pose]"), all(section,"[data-case]").filter(c => one(c,".shot")));
  }
});
for (const section of all(document, ".versions")) {
  const filters = all(section, "[data-filter]");
  for (const button of filters) button.addEventListener("click", () => {
    const filter = button.dataset.filter;
    filters.forEach(b => b.setAttribute("aria-pressed", String(b === button)));
    all(section, "[data-group]").forEach(row => {
      row.hidden = filter !== "all" && row.dataset.group !== filter;
    });
  });
}

for (const button of all(document, "[data-picture]")) button.addEventListener("click", () => {
  all(document, "[data-picture]").forEach(b => b.setAttribute("aria-pressed", String(b === button)));
  for (const link of all(document, "[data-drawn]")) {
    const picture = link.dataset[button.dataset.picture];
    link.setAttribute("href", picture);
    one(link, "img").setAttribute("src", picture);
  }
});

for (const link of all(document, ".phone-views a, .prop-four a")) {
  link.addEventListener("click", event => {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    const full = one(link, "img").cloneNode();
    if (link.closest(".phone-views")) full.classList.add("phone-view");
    display(full.alt, full, link);
  });
}

// Keep the selected models across briefs. Start each new set of clips together.
for (const section of all(document, ".models")) {
  const menu = one(section, ".model-select");
  if (!menu) continue;
  const compact = window.matchMedia("(max-width: 970px)");
  const allOption = menu.options[0];
  const options = Array.from(menu.options, opt => opt.value);
  const initial = new URL(location.href).searchParams.get("pair");
  let choice = options.includes(initial) ? initial : "all";
  const cards = all(section, ".model-grid article");
  const context = one(section, ".compare-tools > p");
  const common = context.textContent;
  function showPair() {
    allOption.disabled = allOption.hidden = compact.matches;
    menu.value = compact.matches && choice === "all" ? "astra-opus" : choice;
    const visible = menu.value === "all" ? [] : menu.value.split("-");
    if (visible.length) section.dataset.pair = menu.value;
    else delete section.dataset.pair;
    const matched = all(section, "[data-session-pair]");
    for (const note of matched) note.hidden = note.dataset.sessionPair !== menu.value;
    const sameHarness = matched.some(note => !note.hidden);
    context.textContent = sameHarness ? common.replace("Different coding tools", "Claude Code") : common;
    one(section, "[data-claude-pair]").hidden = !sameHarness;
    one(section, "[data-mixed-pair]").hidden = sameHarness;
    for (const link of all(section, ".task-links a")) {
      const url = new URL(link.href);
      if (choice === "all") url.searchParams.delete("pair");
      else url.searchParams.set("pair", choice);
      link.setAttribute("href", url.pathname + url.search);
    }
    cards.forEach((card, index) => {
      const hidden = visible.length > 0 && !visible.includes(card.dataset.author);
      card.hidden = hidden;
      for (const row of all(section, ".results-table tr")) row.cells[index+1].hidden = hidden;
      for (const item of all(section, "[data-model-index]")) {
        if (Number(item.dataset.modelIndex) === index) item.hidden = hidden;
      }
    });
    if (section.hasAttribute("data-compare")) {
      section.dispatchEvent(new Event("model-selection"));
      const canPlay = cards.some(card => !card.hidden && one(card,"video"));
      const hasStills = cards.some(card => !card.hidden && card.hasAttribute("data-stills"));
      one(section, ".toolbar").hidden = !canPlay && !hasStills;
      one(section, "[data-play]").hidden = !canPlay;
      one(section, ".playback").hidden = !canPlay || !one(section, "video:not([hidden])");
    }
  }
  menu.addEventListener("change", () => {
    choice = menu.value;
    showPair();
    // A copied URL reopens the two selected models, on any screen size.
    const url = new URL(location.href);
    if (choice === "all") url.searchParams.delete("pair");
    else url.searchParams.set("pair", choice);
    history.replaceState(null, "", url);
  });
  compact.addEventListener("change", showPair);
  showPair();
  for (const link of all(section, "[data-reveal]")) {
    link.addEventListener("click", event => {
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      const details = document.getElementById(link.dataset.reveal);
      if (!details) return;
      event.preventDefault();
      details.open = true;
      one(details, "summary").focus({preventScroll: true});
      details.scrollIntoView({block: "start"});
    });
  }
}

// Both runs use the same ordinal. A finished run has no reply in later slots.
for (const section of all(document, ".context-pair")) {
  const panel = one(section, ".step-control");
  const slider = one(panel, "input");
  const articles = all(section, "[data-context]");
  const columns = articles.map(card => ({
    label: card.dataset.context,
    cells: all(card, ".response-grid i"),
    readout: one(card, ".step-readout"),
  }));
  function show() {
    const n = slider.valueAsNumber;
    one(panel, ".step-index").textContent = String(n);
    const descriptions = [];
    for (const {cells, readout, label} of columns) {
      cells.forEach((cell, j) => cell.classList.toggle("current", j === n - 1));
      const title = cells[n - 1].title;
      readout.textContent = title ? title.slice(title.indexOf(" · ") + 3) : "No reply at this step";
      readout.hidden = false;
      descriptions.push(label + " · " + readout.textContent);
    }
    one(panel, "output").textContent = descriptions.join(". ");
  }
  slider.addEventListener("input", show);
  for (const {cells} of columns) {
    cells.forEach((cell, index) => cell.addEventListener("click", () => {
      slider.value = String(index + 1);
      show();
    }));
  }
  section.classList.add("enhanced");
  panel.hidden = false;
  show();
}

// Prop catalogue. Without the data file each card still links to its design sheet.
for (const section of all(document, "[data-catalogue]")) {
  const search = one(section, "[data-search]");
  const family = one(section, "[data-family]");
  const material = one(section, "[data-material]");
  const status = one(section, ".prop-count");
  const cards = all(section, "[data-prop]");
  const make = (tag, text, name) => {
    const node = document.createElement(tag);
    if (text) node.textContent = text;
    if (name) node.className = name;
    return node;
  };
  const makers = {opus: "Claude Opus 5.6", astra: "GPT-6.3 Astra"};
  const trigger = card => card.matches("a") ? card : one(card, "a");
  const versions = p => p.astra ? [["opus", p], ["astra", p.astra]] : [["opus", p]];
  let props = new Map();
  let shown = cards;
  let current = null;

  function filter() {
    const words = search.value.toLowerCase().split(/\s+/).filter(Boolean);
    shown = cards.filter(card => {
      const p = props.get(card.dataset.prop);
      const match = (!family.value || p.fam === family.value) &&
        (!material.value || p.used.has(material.value)) && words.every(w => p.text.includes(w));
      card.hidden = !match;
      return match;
    });
    for (const group of all(section, ".prop-group")) group.hidden = !one(group, "[data-prop]:not([hidden])");
    status.textContent = shown.length ? `${shown.length} of ${cards.length} designs` :
      "No design matches. Try fewer words or clear a filter.";
  }

  function sheet(p) {
    const node = make("div", "", "prop-sheet");
    const bar = make("div", "", "prop-steps");
    for (const [label, step] of [["Previous", -1], ["Next", 1]]) {
      const button = make("button", label);
      button.type = "button";
      button.addEventListener("click", () => move(step));
      bar.append(button);
    }
    const drawing = (key, name) => {
      const scroll = make("div", "", "sheet-scroll");
      scroll.tabIndex = 0;
      scroll.setAttribute("role", "region");
      scroll.setAttribute("aria-label", `Design sheet by ${makers[key]}`);
      const image = make("img");
      image.src = `/media/props/${name}${p.id}.jpg`;
      image.alt = `Design sheet for ${p.label} by ${makers[key]}`;
      scroll.append(image);
      return scroll;
    };
    const list = items => {
      const ul = make("ul");
      items.forEach(item => ul.append(make("li", typeof item === "string" ? item : Object.values(item).join(": "))));
      return ul;
    };
    const materials = v => {
      const parts = make("dl");
      for (const [kind, where, why] of v.mats) {
        parts.append(make("dt", `${kind[0].toUpperCase()}${kind.slice(1)}: ${where}`), make("dd", why));
      }
      return [make("h3", "Materials"), parts];
    };
    const interior = v => {
      const nodes = [make("h3", "Inside"), list(v.inside)];
      if (v.variants.length) nodes.push(make("h3", "Variants"), list(v.variants));
      return nodes;
    };
    const size = p.size.map(v => Number(v).toFixed(2)).join(" × ");
    const facts = make("p", `${p.fam} · ${p.slots} place${p.slots > 1 ? "s" : ""} · ${size} m`, "prop-facts");
    const columns = make("div", "", "prop-columns");
    if (p.astra) {
      const pairs = make("div", "", "prop-columns prop-versions");
      const sheets = make("div", "", "prop-sheets");
      for (const [key, v] of versions(p)) {
        const top = make("div");
        top.append(make("h3", makers[key], `by-${key}`));
        const side = make("div");
        if (v.pair) {
          const image = make("img");
          image.src = `/media/prop-pairs/${key}-${p.id}.jpg`;
          image.alt = `${p.label} by ${makers[key]}, whole and cut open`;
          image.width = 980;
          image.height = 370;
          top.append(image, make("p", v.what));
          side.append(...interior(v), ...materials(v));
          sheets.append(make("h3", `Full sheet by ${makers[key]}`), drawing(key, key === "opus" ? "" : "astra-"));
        } else top.append(make("p", "This model did not deliver the prop."));
        pairs.append(top);
        columns.append(side);
      }
      node.append(bar, pairs, facts, sheets, columns);
    } else {
      const left = make("div");
      left.append(...materials(p));
      const right = make("div");
      right.append(...interior(p));
      columns.append(left, right);
      node.append(bar, make("p", `Made by ${makers.opus}`, "prop-maker"), drawing("opus", ""), make("p", p.what), facts, columns);
    }
    return node;
  }

  function show(card) {
    const p = props.get(card.dataset.prop);
    current = card;
    history.replaceState(null, "", "#" + p.id);
    if (modal.open) {
      previous = trigger(card);
      document.getElementById("dialog-title").textContent = p.label;
      content.replaceChildren(sheet(p));
      modal.scrollTop = 0;
    } else display(p.label, sheet(p), trigger(card));
  }

  function move(step) {
    const list = shown.includes(current) ? shown : cards;
    show(list[(list.indexOf(current) + step + list.length) % list.length]);
    all(content, ".prop-steps button")[step > 0 ? 1 : 0].focus();
  }

  function fromAddress() {
    const card = cards.find(c => c.dataset.prop === location.hash.slice(1));
    if (card) show(card);
  }

  modal.addEventListener("close", () => {
    // A link to another prop can arrive before this event. Keep its address.
    if (!current || modal.open) return;
    const closed = "#" + current.dataset.prop;
    current = null;
    if (location.hash === closed) history.replaceState(null, "", location.pathname);
  });
  document.addEventListener("keydown", event => {
    if (!current || event.target.closest(".sheet-scroll")) return;
    if (event.key === "ArrowRight") move(1);
    if (event.key === "ArrowLeft") move(-1);
  });
  fetch("/data/props.json").then(response => {
    if (!response.ok) throw new Error(String(response.status));
    return response.json();
  }).then(doc => {
    const words = v => v.what ? [v.label, v.what, ...v.mats.flat(), ...v.inside,
      ...v.variants.map(x => typeof x === "string" ? x : JSON.stringify(x))] : [];
    props = new Map(doc.props.map(p => {
      const made = versions(p);
      return [p.id, {...p, used: new Set(made.flatMap(([, v]) => (v.mats || []).map(m => m[0]))),
        text: [p.id, p.fam, ...made.flatMap(([key, v]) => [makers[key], ...words(v)])].join(" ").toLowerCase()}];
    }));
    for (const card of cards) card.addEventListener("click", event => {
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      show(card);
    });
    for (const input of [search, family, material]) input.addEventListener("input", filter);
    section.dataset.ready = "";
    filter();
    fromAddress();
    window.addEventListener("hashchange", fromAddress);
  }).catch(() => {
    one(section, ".prop-filters").hidden = true;
    status.textContent = "Search is unavailable. Each picture still opens its design sheet.";
  });
}
