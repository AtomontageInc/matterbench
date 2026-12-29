(() => {
  "use strict";
  const $ = sel => document.querySelector(sel);
  const all = sel => Array.from(document.querySelectorAll(sel));
  function el(tag, label, cls) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (label != null) node.textContent = label;
    return node;
  }
  function icon(id) {
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    svg.setAttribute("aria-hidden", "true");
    const use = document.createElementNS(ns, "use");
    use.setAttribute("href", "#" + id);
    svg.append(use);
    return svg;
  }
  const pressing = (node, yes) => node.setAttribute("aria-pressed", String(yes));
  const pathRouting = document.documentElement.dataset.routing === "path";
  const imageURL = key => `${pathRouting ? "/" : ""}views/${key}.webp`;
  const movieURL = key => `${pathRouting ? "/" : ""}motion/${key}.mp4`;
  const studiesURL = pathRouting ? "/studies" : "#studies";
  const itemURL = e => pathRouting ? `/props/${e.id}` : `#prop/${e.id}`;
  const pageURL = page => pathRouting ? (page === "activity" ? "/activity" : "/") : "#" + page;
  const titleCase = str => str[0].toUpperCase() + str.slice(1);
  const date = new Intl.DateTimeFormat("en-GB", {
    timeZone: "UTC", day: "numeric", month: "short", year: "numeric"
  });
  const hour = at => at.slice(11, 16);
  const stamp = at => `${date.format(new Date(at))} · ${hour(at)}`;
  function clock(at, text) {
    const time = el("time", text || stamp(at));
    time.dateTime = at;
    time.title = stamp(at) + " UTC";
    return time;
  }
  const normalize = s => s.toLowerCase().normalize("NFD").replace(/\p{Diacritic}/gu, "");
  const names = {
    front: "Front", action: "In use", section: "Cutaway", back: "Back", rider: "Rider", turn: "Turn",
    arrival: "Arrival", active: "Action", mounted: "Mounted", ride: "Riding", view: "Camera"
  };
  const actions = {
    ride: "Ride", cart: "Push cart", sight: "Telescope game", sorter: "Sorting game",
    toggle: "Toggle", latch: "Open and close", spring: "Press and release", index: "Step through positions"
  };
  const statusLabel = {built: "Baked in Studio", verified: "Player checked", ready: "Recipe ready", needs_review: "Needs review"};
  const newest = (a, b) => b.at.localeCompare(a.at) ||
    (a.native && b.native ? a.native.order - b.native.order : a.study && b.study ? a.id - b.id : b.id - a.id);
  const data = FactoryLog;
  const events = data.events.slice().sort(newest);
  const byId = new Map(events.map(e => [e.id, e]));
  const props = data.current.map(id => byId.get(id)).sort(newest);
  const recipes = new Set(document.documentElement.dataset.recipes === "v1" ? props : []);
  if (recipes.size) {
    for (const link of all(".api-link")) {
      link.href = "/api/";
      link.hidden = false;
    }
  }
  const records = typeof Publications === "undefined" ? null : Publications;
  const publication = e => records?.[(e.copy ? byId.get(e.copy.root) : e).origin];
  const author = e => e.copy?.maker || publication(e)?.maker;
  const person = e => author(e) ? "@" + author(e) : method(e);
  const studySource = e => e.copy ? byId.get(e.copy.root) : e;
  const counts = {};
  let installation = null;
  function actionURL(e,mode) {
    const row=installation?.[e?.id];
    if(!row || e.copy || !recipes.has(e) || !/^[a-f0-9]{40}$/.test(row.release) ||
       (mode==="try" && !row.try))return "";
    const url=new URL("https://make.virtualmatter.ai/library");
    url.search=new URLSearchParams({mode,listing:String(e.id),release:row.release});
    return url.href;
  }
  function showActions(e) {
    const buttons=$(".package-actions");
    if(!buttons)return;
    for(const [selector,mode] of [["#try-world","try"],["#add-package","add"]]) {
      const button=$(selector),href=actionURL(e,mode);
      button.hidden=!href;
      if(href)button.href=href;else button.removeAttribute("href");
    }
    const add=$("#add-package");
    add.textContent=e?.study?"Add to project":"Add files to project";
    buttons.hidden=add.hidden;
  }
  const studies = props.filter(e => e.study);
  const families = new Map();
  const design = e => {
    const d = e.remixDesign || data.designs[e.design];
    return e.listing ? {...d,name:e.listing.name || d.name,description:e.listing.description || d.description} : d;
  };
  const photos = e => e.pictures || design(e).pictures;
  const original = e => byId.get(studySource(e).origin);
  const historyOf = e => families.get(studySource(e).origin);
  const gallery = e => e?.study || e?.native;
  const hasImages = e => Boolean(gallery(e) || e.guest);
  const baked = e => ["built", "verified"].includes(e.status);
  const refined = e => Boolean(e.parent) && e.design === e.id && e.status !== "needs_review";
  const review = e => e.status === "needs_review";
  const label = e => {
    if (e.sourceKit) return "Published";
    if (e.copy) return e.copy.publishedAt ? "Remixed" : "Draft";
    if (review(e)) return "Needs review";
    if (e.status === "verified") return "Player checked";
    if (e.status === "built") return "Baked";
    if (refined(e)) return "Refined";
    if (e.parent || e.id !== e.design) return "Recompiled";
    return "Created";
  };
  const tone = e => review(e) ? "amber" : baked(e) ? "green" : refined(e) ? "blue" : "";
  const niceModel = id => id === "gpt-6.3-astra" ? "GPT-6.3 Astra" : id;
  function method(e) {
    if (e.copy) return "Remix";
    const creator = original(e);
    if (e.listing?.model) return niceModel(e.listing.model);
    if (creator.sourceKit) return "Maker export";
    if (creator.author === "workshop") return "Workshop";
    return niceModel(creator.model) || "Imported design";
  }
  function originLabel(creator) {
    if (creator.native) return creator.native.collection;
    if (creator.station) return titleCase(creator.station) + " team";
    return {codex: "Codex", workshop: "Parametric workshop", import: "Imported design"}[creator.author];
  }
  for (const e of events) {
    if (!families.has(e.origin)) families.set(e.origin, []);
    historyOf(e).push(e);
  }
  const texts = new Map();
  for (const e of events) {
    const d = design(e);
    const creator = original(e);
    const fields = [e.id, "#" + e.id, d.name, d.description, d.mode, actions[d.mode], ...d.materials,
      originLabel(creator), person(e), method(e), e.listing?.model || creator.model, e.listing?.brief || creator.brief, ...(e.listing?.tags || []), e.change, label(e),
      statusLabel[e.status], ...(gallery(e)?.keywords || []), gallery(e)?.tuning,
      ...(gallery(e)?.resolution?.groups.flatMap(g => [g.label, ...g.parts.map(p => p[0])]) || []),
      ...(gallery(e)?.views.map(v => v.caption) || []), ...historyOf(e).map(row => design(row).name)];
    texts.set(e.id, normalize(fields.join(" ")));
  }
  const mainFilters = [
    ["all", "All props", () => true],
    ...(records ? [["playable", "Playable now", e => Boolean(actionURL(e,"try"))]] : []),
    ...(props.some(e=>e.native) ? [
      ["cc3d", "Cortex Command 3D", e => e.native?.collection === "Cortex Command 3D"],
      ...[
        ["weapons","Weapons & gear",["gun","gear","tool"]],
        ["units","Characters & robots",["body","mecha","creature"]],
        ["ships","Ships & cargo",["craft","backdrop"]],
        ["squads","Infantry loadouts",["loadout"]],
        ["bases","Bunkers & defenses",["bunker","door","turret","equipment","structure"]],
        ["decor","Furnishings & scenery",["furniture","structure","flora","fauna","remains","sign"]]
      ].map(([id,title,types])=>[id,title,e=>types.includes(e.native?.category)])
    ] : []),
    ...(records ? [["remixes","Remixes",e => Boolean(e.copy)]] : []),
    ...(studies.length ? [["studies", "Detail studies", e => !e.copy && Boolean(e.study)]] : []),
    ["built", "Baked in Studio", baked],
    ["ready", "Recipe ready", e => e.status === "ready"],
    ["rides", "Rides & carts", e => ["ride", "cart"].includes(design(e).mode)],
    ["refined", "Refined", e => e.design !== e.origin],
    ["player", "Player images", e => historyOf(e).some(hasImages)],
    ["codex", "Codex", e => original(e).author === "codex"],
    ["workshop", "Workshop", e => original(e).author === "workshop"],
    ...["cabinets", "machines", "miniatures"].map(k => [k, titleCase(k), e => original(e).station === k])
  ];
  const logFilters = [
    ["all", "All activity", () => true],
    ["created", "Created", e => label(e) === "Created"],
    ["refined", "Refined", refined],
    ["built", "Baked in Studio", baked],
    ["recompiled", "Recompiled", e => label(e) === "Recompiled"],
    ["player", "Player images", hasImages],
    ["review", "Needs review", review]
  ];
  const latest = events[0]?.at;
  const oneDay = latest && latest.slice(0, 10) === events.at(-1).at.slice(0, 10);
  if (latest) $("#latest").append("Updated ", clock(latest), " UTC");
  $("#total").textContent = props.length.toLocaleString();
  $("#baked").textContent = props.filter(baked).length.toLocaleString();
  $("#refined").textContent = events.filter(refined).length.toLocaleString();
  $("#study-count").textContent = studies.length.toLocaleString();
  $("#study-parts").textContent = studies.reduce((n, e) => n + design(e).parts, 0).toLocaleString();
  $("#study-moving").textContent = studies.reduce((n, e) => n + design(e).moving, 0).toLocaleString();
  const results = $("#results"), modal = $("#detail"), zoom = $("#zoom");
  const input = $("#query"), filter = $("#filter"), sort = $("#sort-by"), maker = $("#maker");
  const requestedMaker = () => new URL(location.href).searchParams.get("maker")?.toLowerCase().replace(/^@/,"") || "";
  function fillMakers(value) {
    if (!records) return;
    const handles = new Set(props.map(author).filter(Boolean));
    if (value && /^[a-z0-9-]{1,40}$/.test(value)) handles.add(value);
    maker.replaceChildren(new Option("All makers",""), ...[...handles].sort().map(h => new Option("@"+h,h)));
    maker.value = handles.has(value) ? value : "";
    maker.parentElement.hidden = false;
  }
  fillMakers(requestedMaker());
  if (records) {
    input.placeholder = "Search props or @maker";
    input.setAttribute("aria-label","Search names, makers, models, briefs and materials");
  }
  const playableLink = el("a", null, "playable-filter");
  playableLink.hidden = true;
  playableLink.href = "/?playable=1";
  playableLink.onclick = event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button) return;
    event.preventDefault();
    history.pushState({page:"gallery", playable:true}, "", playableLink.href);
    route();
    filter.focus({preventScroll:true});
  };
  $("#matches").after(playableLink);
  let playableCount = 0;
  const pageSize = 48;
  let mode = "", angle = "front", visible = [], shown = 0, filters;
  let active, focusBeforeOpen, view, pictures;

  function thumbnail(e, pose = "front") {
    const paths = photos(e);
    const key = pose === "front" ? "small" : pose;
    const pic = el("span", null, "shot");
    if (gallery(e)?.views.some(v => v.id === pose && v.kind === "capture") || e.native) pic.classList.add("native");
    if (e.native) pic.classList.add("assembly");
    const img = el("img");
    img.alt = paths[key] ? "" : "Front view only";
    img.width = 436;
    img.height = 305;
    img.loading = "lazy";
    img.decoding = "async";
    img.src = imageURL((key === "small" && e.listing?.cover) || paths[key] || paths.small);
    pic.append(img);
    if (e.copy) pic.append(el("span","Source preview","source-tag"));
    return pic;
  }
  function result(e) {
    const d = design(e);
    const a = el("a");
    a.href = itemURL(e) + (mode === "gallery" && angle !== "front" && (!e.native || photos(e)[angle]) ? "/" + angle : "");
    a.dataset.job = e.id;
    const when = clock(e.at, oneDay ? hour(e.at) : stamp(e.at));
    if (mode === "activity") {
      a.className = "row";
      const what = el("span", label(e), "event");
      what.dataset.tone = tone(e);
      a.append(when, thumbnail(e), el("strong", d.name), what, el("span", person(e), "maker"), el("span", "#" + e.id, "sequence"));
    } else {
      a.className = "card";
      const meta = el("span", null, "card-meta");
      when.className = "at-time";
      const stats = counts[e.copy?.id || publication(e)?.id];
      if (!records) meta.append(when, el("span", "·", "sep"));
      meta.append(el("span",person(e),"by"));
      if (stats?.count) meta.append(el("span","★ " + (stats.total / stats.count).toFixed(1), "rating"));
      if (stats?.comments) meta.append(el("span",String(stats.comments) + (stats.comments === 1 ? " comment" : " comments"),"comments-total"));
      if (e.copy) meta.append(el("span",e.copy.publishedAt ? "Remix" : "Draft","stamp"));
      if (baked(e)) {
        const marker = el("span", null, "stamp");
        marker.append(icon("box"), "Baked");
        marker.title = statusLabel[e.status];
        meta.append(marker);
      }
      a.append(thumbnail(e, angle), el("span", d.name, "card-name"), meta);
    }
    a.setAttribute("aria-label", [d.name, mode === "gallery" ? statusLabel[e.status] : label(e), person(e), method(e), stamp(e.at) + " UTC"].join(", "));
    const launch=mode==="gallery" && actionURL(e,"try");
    if(launch) {
      const tile=el("div",null,"launch-tile");
      const button=el("a",null,"quick-try");
      button.href=launch;
      button.rel="noreferrer";
      button.setAttribute("aria-label","Try "+d.name+" in a new world");
      button.append($("#try-world svg").cloneNode(true),"Try");
      tile.append(a,button);
      return tile;
    }
    return a;
  }

  function more(count = pageSize) {
    const end = Math.min(shown + count, visible.length);
    const fragment = document.createDocumentFragment();
    for (; shown < end; shown++) fragment.append(result(visible[shown]));
    results.append(fragment);
    social?.admin.results(mode,visible);
    $("#more").hidden = shown === visible.length;
    $("#more").textContent = `Show more (${shown} of ${visible.length})`;
  }
  function render(keepSize = false) {
    const matches = filters.find(f => f[0] === filter.value)?.[2] || filters[0][2];
    const query = normalize(input.value.trim()).split(/\s+/).filter(Boolean);
    const grid = mode === "gallery";
    visible = (grid ? props : events).filter(e => matches(e) && (!maker.value || maker.value === author(e)) &&
      query.every(q => q.startsWith("@") ? q.slice(1) === author(e) : texts.get(e.id).includes(q)));
    if (sort.value === "oldest") visible.reverse();
    if (sort.value === "name") visible.sort((a, b) => design(a).name.localeCompare(design(b).name, "en", {numeric: true}));
    const title = grid ? "prop" : "event";
    const unit = visible.length === 1 ? title : title + "s";
    $("#matches").textContent = grid && !query.length && !maker.value && filter.value === "all" ? (studies.length ? "Gallery views" : "Recipe views") :
      `${visible.length} ${unit}` + (grid ? "" : " · UTC");
    $("#clear").hidden = !query.length && !maker.value && filter.value === "all";
    const playableOption = filter.querySelector('option[value="playable"]');
    if (playableOption) playableOption.hidden = playableOption.disabled = !playableCount && filter.value !== "playable";
    playableLink.hidden = !grid || !$("#clear").hidden || !playableCount;
    $("#matches").hidden = !playableLink.hidden;
    $("#empty").hidden = visible.length !== 0;
    $("#angles").hidden = !grid;
    all("[data-angle]").forEach(b => pressing(b, b.dataset.angle === angle));
    results.className = grid ? "grid" : "activity";
    const studyGrid = grid && filter.value === "studies";
    results.classList.toggle("study-grid", studyGrid);
    $("main h1").textContent = studyGrid ? "Detail studies" : "Prop collection";
    $("#study-stats").hidden = !studyGrid;
    $("#collection-stats").hidden = studyGrid;
    if (!active) document.title = $("main h1").textContent + " · MatterLibrary";
    results.replaceChildren();
    const limit = keepSize ? Math.max(pageSize, shown) : pageSize;
    shown = 0;
    more(limit);
  }
  function setMode(newMode) {
    if (newMode === mode) return;
    mode = newMode;
    filters = mode === "gallery" ? mainFilters : logFilters;
    filter.replaceChildren(...filters.map(([id, title]) => new Option(title, id)));
    all("[data-mode]").forEach(a => {
      if (a.dataset.mode === mode) a.setAttribute("aria-current", "page");
      else a.removeAttribute("aria-current");
    });
    render();
  }
  function withMaker(url) {
    return url + (maker.value ? "?maker=" + encodeURIComponent(maker.value) : "");
  }
  function syncCollection() {
    if (!records && mode !== "gallery") return;
    const subset = filter.value === "studies";
    if (records || subset || location.hash === "#studies" || /^\/studies\/?$/.test(location.pathname)) {
      let url = withMaker(subset ? studiesURL : pageURL(mode));
      const playable = filter.value === "playable";
      if (playable) url += (url.includes("?") ? "&" : "?") + "playable=1";
      history.replaceState({page: mode, studies: subset, playable}, "", url);
    }
  }
  function reset() {
    input.value = "";
    filter.value = "all";
    sort.value = "latest";
    maker.value = "";
    syncCollection();
    render();
    input.focus();
  }
  $("#clear").onclick = $("#reset").onclick = reset;
  input.oninput = () => render();
  maker.onchange = filter.onchange = () => { syncCollection(); render(); };
  sort.onchange = () => render();
  $("#more").onclick = () => {
    const start = shown;
    more();
    results.children[start]?.focus({preventScroll: true});
  };
  all("[data-mode]").forEach(a => a.onclick = event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button) return;
    event.preventDefault();
    const page = a.dataset.mode;
    if (page === mode) {
      if (filter.value === "studies" || filter.value === "playable") reset();
      return;
    }
    history.pushState({page}, "", withMaker(pageURL(page)));
    setMode(page);
  });
  all("[data-angle]").forEach(b => b.onclick = () => {
    angle = b.dataset.angle;
    render(true);
  });

  function changeView(next, sync = true) {
    view = next;
    if (gallery(active)) {
      studyView(sync);
      if (sync) history.replaceState(history.state, "", itemURL(active) + (view === "front" ? "" : "/" + view));
      return;
    }
    const source = imageURL(pictures[view]);
    const photo = Boolean(active.guest?.[view]);
    const description = photo ? "In-game screenshot" : "Voxel recipe render";
    const alt = `${design(active).name} · ${names[view]} · ${description}`;
    $("#image").src = source;
    $("#image").alt = alt;
    if (zoom.open) {
      $("#zoom img").src = source;
      $("#zoom img").alt = alt;
    }
    $("#caption").textContent = description + " · #" + active.id;
    all("[data-view]").forEach(b => pressing(b, b.dataset.view === view));
    if (sync) history.replaceState(history.state, "", itemURL(active) + (view === "front" ? "" : "/" + view));
  }
  const layers = {
    capture: ["In game", "Virtual Matter"],
    drawing: ["Drawings", "Recipe drawing"],
    motion: ["Motion", "Recipe animation · silent"],
    variation: ["Variants", "Recipe variation"]
  };
  const film = $("#film"), frames = $("#frames"), strip = $("#frames .strip");
  const groups = $("#views"), enlarged = $("#zoom .angles");
  const still = v => v.kind === "motion" ? pictures[v.poster] : v.key;
  function stopFilm() {
    if (!film.hidden) {
      film.pause();
      film.removeAttribute("src");
      film.removeAttribute("poster");
      film.load();
      film.hidden = true;
    }
  }
  function clearStudy() {
    stopFilm();
    frames.hidden = true;
    strip.replaceChildren();
    delete strip.dataset.layer;
    $("#picture").hidden = false;
    $("#picture").classList.remove("native");
    $("#zoom").classList.remove("native");
    groups.classList.remove("layers");
    enlarged.classList.remove("layers");
  }
  function frameStep(n) {
    const list = gallery(active).views;
    const selected = list.find(v => v.id === view);
    const set = list.filter(v => v.kind === selected.kind);
    const i = set.indexOf(selected);
    changeView(set[(i + n + set.length) % set.length].id);
  }
  $("#frames .rewind").onclick = () => frameStep(-1);
  $("#frames .advance").onclick = () => frameStep(1);
  function studyButtons() {
    const media = gallery(active).views;
    groups.replaceChildren();
    groups.classList.add("layers");
    for (const [kind, labels] of Object.entries(layers)) {
      const first = media.find(v => v.kind === kind);
      if (!first) continue;
      const tab = el("button", labels[0]);
      tab.dataset.kind = kind;
      tab.dataset.view = first.id;
      tab.onclick = () => changeView(tab.dataset.view);
      groups.append(tab);
    }
    const back = el("button", "‹"), next = el("button", "›");
    back.setAttribute("aria-label", "Previous view");
    next.setAttribute("aria-label", "Next view");
    back.onclick = () => frameStep(-1);
    next.onclick = () => frameStep(1);
    enlarged.classList.add("layers");
    enlarged.replaceChildren(back, el("span"), next);
  }
  function studyView(start) {
    const media = gallery(active).views;
    const selected = media.find(v => v.id === view);
    const {kind, caption, key} = selected;
    const list = media.filter(v => v.kind === kind);
    const count = (list.indexOf(selected) + 1) + " / " + list.length;
    const alt = design(active).name + " · " + caption + " · " + layers[kind][1];
    const movie = kind === "motion";
    const native = kind === "capture";
    $("#picture").classList.toggle("native", native);
    $("#zoom").classList.toggle("native", native);
    $("#picture").hidden = movie;
    if (movie) {
      film.hidden = false;
      film.setAttribute("aria-label", alt);
      film.poster = imageURL(still(selected));
      film.src = movieURL(key);
      film.loop = !matchMedia("(prefers-reduced-motion: reduce)").matches;
      if (start && film.loop) film.play().catch(() => {});
    } else {
      stopFilm();
      $("#image").src = imageURL(key);
      $("#image").alt = alt;
      if (zoom.open) {
        $("#zoom img").src = imageURL(key);
        $("#zoom img").alt = alt;
        enlarged.querySelector("span").textContent = count + " · " + caption;
      }
    }
    for (const b of groups.children) {
      pressing(b, b.dataset.kind === kind);
      if (b.dataset.kind === kind) b.dataset.view = view;
    }
    frames.hidden = list.length < 2;
    if (strip.dataset.layer !== kind) {
      strip.dataset.layer = kind;
      strip.replaceChildren();
      for (const v of list) {
        const button = el("button");
        button.dataset.frame = v.id;
        button.title = v.caption;
        button.setAttribute("aria-label", v.caption);
        const thumb = el("img");
        thumb.src = imageURL(still(v));
        thumb.alt = "";
        thumb.loading = "lazy";
        button.append(thumb);
        button.onclick = () => changeView(v.id);
        strip.append(button);
      }
    }
    for (const b of strip.children) {
      const yes = b.dataset.frame === view;
      pressing(b, yes);
      if (yes) b.tabIndex = 0;
      else b.tabIndex = -1;
    }
    const chosen = strip.querySelector("[aria-pressed=true]");
    requestAnimationFrame(() => {
      if (!chosen?.isConnected || frames.hidden) return;
      strip.scrollLeft = chosen.offsetLeft + chosen.offsetWidth / 2 - strip.clientWidth / 2;
    });
    $("#caption").textContent = (list.length > 1 ? count + " · " : "") + (caption === "In Virtual Matter" ? "Captured in Virtual Matter" : caption + " · " + layers[kind][1]);
  }
  function viewButtons() {
    clearStudy();
    if (gallery(active)) return studyButtons();
    for (const container of [$("#views"), $("#zoom .angles")]) {
      container.replaceChildren();
      for (const key of Object.keys(pictures)) {
        if (key === "small") continue;
        const b = el("button");
        b.dataset.view = key;
        if (active.guest?.[key]) {
          b.append(icon("camera"));
          b.setAttribute("aria-label", "In-game screenshot · " + names[key]);
        }
        b.append(names[key]);
        b.onclick = () => changeView(key);
        container.append(b);
      }
    }
  }
  function metadata(key, value) {
    const dd = el("dd");
    dd.append(value);
    $("#metadata").append(el("dt", key), dd);
  }
  function renderResolution(e, d) {
    const panel = $("#resolution");
    const box = $("#resolution .guide");
    const guide = gallery(e)?.resolution;
    panel.open = false;
    box.replaceChildren();
    // The original MF builder writes all parts at 128 voxels/m at unit scale.
    // An unaudited study has its own builder and cannot inherit that assumption.
    panel.hidden = Boolean(gallery(e) && !guide);
    if (panel.hidden) return;
    const base = e.listing?.defaultVpm ?? guide?.defaultVpm ?? 128;
    $("#resolution summary strong").textContent = base + " voxels/m";
    const pitch = Number((1000 / base).toPrecision(6));
    if (e.listing?.defaultVpm) box.append(el("p","Suggested for a new bake. Existing measurements refer to the original build."));
    const applies = guide ? "Base grid" : (d.parts === 1 ? "One part" : "All " + d.parts + " parts");
    box.append(el("p", applies + " · " + pitch + " mm per voxel at recipe size", "pitch"));
    if (!guide) {
      box.append(el("p", "Use the same density for every part. Bake at the intended size. Doubling a baked object’s scale halves its voxels per metre."));
      return;
    }
    box.append(el("p", guide.note));
    if (!guide.groups.length && !guide.layouts?.length) return;
    const differs = guide.groups.some(g => g.parts.some(([, vpm]) => vpm !== g.vpm));
    const groups = el("div", null, "density-groups");
    const labels = el("div", null, "density-head");
    labels.append(el("span", "Part group"), el("span", "Voxels/m"));
    groups.append(labels);
    for (const g of guide.groups) {
      const row = el("details", null, "density-group");
      const summary = el("summary");
      const name = el("span", g.label);
      const n = el("small", " · " + g.parts.length);
      n.setAttribute("aria-label", g.parts.length === 1 ? "1 part" : g.parts.length + " parts");
      name.append(n);
      summary.append(name, el("strong", g.vpm));
      const list = el("dl");
      for (const [part, original] of g.parts) {
        const value = el("dd");
        if (original !== g.vpm) {
          value.append(el("small", original + " → "));
          value.setAttribute("aria-label", "Original " + original + ", suggested " + g.vpm + " voxels per metre");
        }
        value.append(String(g.vpm));
        list.append(el("dt", part), value);
      }
      row.append(summary, list);
      groups.append(row);
    }
    box.append(groups);
    if (differs) {
      const original = new Set(guide.groups.flatMap(g => g.parts.map(p => p[1])));
      const prefix = original.size === 1 ? "Original bake · " + [...original][0] + " voxels/m throughout. " : "";
      box.append(el("p", prefix + "Arrows show original → suggested.", "guide-caption"));
    }
    if (guide.layouts?.length) {
      const table = el("table", null, "layouts");
      table.append(el("caption", "Movement options"));
      const head = table.createTHead().insertRow();
      for (const name of ["Layout", "Objects", "Moving"]) {
        const col = el("th", name);
        col.scope = "col";
        head.append(col);
      }
      const body = table.createTBody();
      guide.layouts.forEach((item, i) => {
        const tr = body.insertRow(), label = el("th", item.label);
        label.scope = "row";
        if (!i) label.append(el("small", " · Original"));
        tr.append(label, el("td", item.objects), el("td", item.moving));
        const detail = body.insertRow().insertCell();
        detail.colSpan = 3;
        detail.textContent = item.detail;
      });
      box.append(table);
    }
    box.append(el("p", "Choose densities before baking. The player can stream less detail at a distance.", "guide-caption"));
  }
  function changes(e) {
    const row = publication(e)?.diffs[e.id];
    if (!row) return null;
    const {diff} = row;
    const container = el("details", null, "diff");
    const keys = ["added","removed","changed"];
    const n = keys.reduce((sum,k) => sum + (diff[k]?.length || 0),0);
    if (!Object.keys(diff).length) return el("p","No design changes from #" + row.previous,"unchanged");
    container.append(el("summary",(n ? n + (n === 1 ? " part" : " parts") : "Design changes") + " · vs #" + row.previous));
    for (const k of ["objects","brushes"]) if (diff[k]) container.append(el("p",titleCase(k)+" · "+diff[k].join(" → ")));
    for (const k of [...keys,"fields"]) if (diff[k]) container.append(el("p",titleCase(k)+" · "+diff[k].join(", ")));
    if (diff.order) container.append(el("p","Part order changed"));
    return container;
  }
  function renderHistory(family) {
    const list = $("#timeline ol");
    const shots = family.some(e => e.guest);
    $("#timeline summary").textContent = `History (${family.length})` + (shots ? " · Player screenshots" : "");
    list.replaceChildren();
    for (const e of family) {
      const li = el("li");
      const a = el("a");
      a.href = itemURL(e);
      a.dataset.job = e.id;
      if (e === active) a.setAttribute("aria-current", "true");
      const name = design(e).name;
      const title = el("span", `${gallery(e) ? "Packaged" : label(e)} · #${e.id}`);
      if (name !== design(active).name) title.append(el("br"), name);
      if (e.guest) title.append(el("br"), "Player screenshots");
      title.append(clock(e.at, stamp(e.at) + " UTC"));
      const img = el("img");
      img.alt = "";
      img.src = imageURL(photos(e).small);
      a.append(img, title);
      li.append(a);
      if (e.change) li.append(el("p", e.change));
      const diff = changes(e);
      if (diff) li.append(diff);
      list.append(li);
    }
  }
  function open(e, keepHistory = false, selected = "front") {
    const index = visible.indexOf(e);
    const d = design(e), creator = original(e), family = historyOf(e);
    const edition = byId.get(e.design);
    const first = family.at(-1);
    if (!modal.open) focusBeforeOpen = document.activeElement;
    active = e;
    $("#position").textContent = index >= 0 ? `${index + 1} of ${visible.length}` : "History";
    $("#previous").disabled = index <= 0;
    $("#next").disabled = index < 0 || index === visible.length - 1;
    $("#name").textContent = d.name;
    document.title = d.name + " · MatterLibrary";
    $("#story").textContent = d.description;
    showActions(e);
    $("#state").textContent = e.copy ? social.statusLabel(e.copy) : statusLabel[e.status];
    $("#state").dataset.tone = tone(e) || "green";
    $("#item-number").textContent = "#" + e.id;
    const recipe = $("#recipe");
    recipe.hidden = $(".access").hidden = !recipes.has(e);
    if (recipes.has(e)) {
      recipe.href = `/api/v1/recipes/${e.id}.zip` + (e.native ? "" : "?studio=1");
      recipe.download = `matterlibrary-${e.id}.zip`;
      $(".access code").textContent = `matterlibrary get ${e.id}`;
    } else {
      recipe.removeAttribute("href");
      recipe.removeAttribute("download");
      $(".access code").textContent = "";
    }
    $("#metadata").replaceChildren();
    if (e.copy) {
      metadata("Remixed", clock(e.copy.created,stamp(e.copy.created) + " UTC"));
      if (e.copy.rev > 1) metadata("Updated", clock(e.at,stamp(e.at) + " UTC"));
    } else {
    metadata(gallery(e) ? "Packaged" : "Created", clock(first.at, stamp(first.at) + " UTC"));
    if (e.study) metadata("Baked", clock(e.study.baked, stamp(e.study.baked) + " UTC"));
    if (edition !== creator && refined(edition)) metadata("Refined", clock(edition.at, stamp(edition.at) + " UTC"));
    if (baked(e) && e !== first) metadata(e.status === "built" ? "Baked" : "Checked", clock(e.at, stamp(e.at) + " UTC"));
    if (review(e)) metadata("Attempt", clock(e.at, stamp(e.at) + " UTC"));
    }
    const pub = publication(e);
    const issued = e.copy || (pub?.id === e.id ? pub : null);
    if (issued?.publisher) {
      metadata("Published by", social.makerLink(issued.publisher));
      metadata("Published", clock(issued.publishedAt, stamp(issued.publishedAt) + " UTC"));
    }
    metadata(e.copy ? "Original workflow" : pub ? "Workflow" : "Creator", originLabel(creator));
    metadata(e.copy ? "Original model" : "Model", e.listing?.model || creator.model || (creator.author === "workshop" ? "No model used" : "Unrecorded"));
    if (creator.native?.keywords.includes("Common Assets")) metadata("Shared models", "CC3D Common Assets");
    metadata("Interaction", actions[d.mode] || titleCase(d.mode));
    const tags=e.copy?.tags||e.listing?.tags;
    if (tags?.length) {
      if (tags.length<=5) metadata("Search tags",tags.join(" · "));
      else {
        const list=el("details");
        list.append(el("summary",tags.length+" tags"),el("p",tags.join(" · ")));
        metadata("Search tags",list);
      }
    }
    renderResolution(e, d);
    $("#brief summary").textContent = creator.shared != null ? "Shared design brief" : "Original brief";
    if (e.study) $("#brief summary").textContent = "Design brief";
    if (e.native) $("#brief summary").textContent = "Packaging brief";
    $("#options summary").textContent = e.native ? "How to use it" : "What can change";
    for (const [id, value] of [["options", gallery(e)?.tuning], ["evidence", gallery(e)?.proof]]) {
      const box = $("#" + id);
      box.hidden = !value;
      box.open = false;
      box.querySelector("p").textContent = value || "";
    }
    if (e.listing?.brief) $("#brief summary").textContent = "Design brief";
    $("#brief p").textContent = e.listing?.brief || data.briefs[creator.shared] || creator.brief || "The original brief was not recorded.";
    $("#construction summary").textContent = `${d.parts} parts · ${d.moving} moving · ${d.materials.length} materials`;
    $("#construction p").textContent = `${d.size.join(" × ")} m · ${d.brushes} voxel brushes`;
    $("#construction p + p").textContent = d.materials.map(titleCase).join(", ");
    const links = $("#related");
    links.hidden = !e.native?.related.length;
    links.open = false;
    links.querySelector("div").replaceChildren();
    if (e.native) {
      const n = e.native;
      const item = (count, label) => count + " " + label + (count === 1 ? "" : "s");
      const size = n.bytes < 1000000 ? Math.ceil(n.bytes / 1000) + " KB" : (n.bytes / 1000000).toFixed(1) + " MB";
      $("#construction summary").textContent = [item(d.parts, "part"),item(n.scripts,"Lua file"),size].join(" · ");
      $("#construction p").textContent = d.size.join(" × ") + " m · " +
        [item(n.files,"file"), n.models && item(n.models,"voxel model"), n.sounds && item(n.sounds,"sound")].filter(Boolean).join(" · ");
      $("#construction p + p").textContent = n.keywords.includes("Common Assets")
        ? "Enable the CC3D Common Assets listed in recipe.json. Read README.md for the preview and game integration steps."
        : "Recipe.lua builds the preview. Use.lua covers integration. Read README.md before importing.";
      for (const id of n.related) {
        const match = byId.get(id);
        if (!match) continue;
        const link = el("a", design(match).name, "item-link");
        link.href = itemURL(match);
        link.dataset.job = match.id;
        links.querySelector("div").append(link);
      }
    }
    $("#brief").hidden=Boolean(e.sourceKit);
    if(e.sourceKit) {
      $("#state").textContent="Source kit";
      $("#construction summary").textContent=e.native.files+" assets · "+Math.ceil(e.native.bytes/1024)+" KiB";
      $("#construction p").textContent="Files include editable source and declared dependencies.";
      $("#construction p + p").textContent="Import the files and attach the roots listed in recipe.json.";
    }
    $("#timeline").open = keepHistory;
    $("#construction").open = $("#brief").open = false;
    renderHistory(family);
    $("#source-preview").hidden = !(e.copy || e.listing?.sourceChanged);
    $("#source-preview").textContent = e.copy
      ? "Preview, measurements and play checks show the original. Bake this remix to see the changes."
      : "Recipe files have changed. The preview, measurements and play checks show the original build.";
    if (e.copy) {
      $("#construction summary").textContent = "Original · " + $("#construction summary").textContent;
      $("#evidence summary").textContent = "Original player checks";
      $("#brief summary").textContent = "Original brief";
    } else $("#evidence summary").textContent = "Tested in Virtual Matter";
    if (social) social.open(e,pub);
    $("#message").textContent = "";
    $("#copy").hidden = location.protocol === "file:";
    pictures = gallery(e) ? Object.fromEntries(gallery(e).views.map(v => [v.id, v.key])) : {...photos(e), ...e.guest};
    viewButtons();
    changeView(Object.hasOwn(pictures, selected) && selected !== "small" ? selected : "front", false);
    if (!modal.open) modal.showModal();
    modal.scrollTop = 0;
  }
  function navigate(e, fromHistory = false) {
    const state = {page: mode, studies: filter.value === "studies", playable: filter.value === "playable", returnHere: Boolean(!modal.open || history.state?.returnHere)};
    const selected = fromHistory && e.guest ? "arrival" : mode === "gallery" && (!e.native || photos(e)[angle]) ? angle : "front";
    history[modal.open ? "replaceState" : "pushState"](state, "", itemURL(e) + (selected === "front" ? "" : "/" + selected));
    open(e, fromHistory, selected);
  }
  function step(n) {
    const i = visible.indexOf(active);
    if (i >= 0 && visible[i + n]) navigate(visible[i + n]);
  }
  function hide() {
    clearStudy();
    if (zoom.open) zoom.close();
    if (modal.open) modal.close();
    document.title = $("main h1").textContent + " · MatterLibrary";
    if (focusBeforeOpen?.isConnected) focusBeforeOpen.focus({preventScroll: true});
    active = null;
    social?.hide();
  }
  function dismiss() {
    if (history.state?.returnHere) history.back();
    else {
      history.replaceState({page: mode}, "", withMaker(pageURL(mode)));
      hide();
    }
  }
  function route() {
    const hash = location.hash;
    if (hash === "#results" && mode) return;
    const match = /^#prop\/([1-9]\d*)(?:\/([a-z]+))?$/.exec(hash) ||
      (pathRouting && /^\/props\/([1-9]\d*)(?:\/([a-z]+))?\/?$/.exec(location.pathname));
    const item = match && byId.get(Number(match[1]));
    const activity = hash === "#activity" || (pathRouting && /^\/activity\/?$/.test(location.pathname));
    const page = activity || (item && history.state?.page === "activity") ? "activity" : "gallery";
    if (zoom.open) zoom.close();
    if (!item && modal.open) hide();
    if (records && !match) { fillMakers(requestedMaker()); if (mode === page) render(true); }
    setMode(page);
    const subset = hash === "#studies" || (pathRouting && /^\/studies\/?$/.test(location.pathname)) ||
      (item && history.state?.studies);
    if (page === "gallery") {
      const playable = records && (item ? history.state?.playable : new URL(location.href).searchParams.get("playable") === "1");
      const wanted = playable ? "playable" : subset && studies.length ? "studies" : null;
      if (wanted && filter.value !== wanted) { filter.value = wanted; render(); }
      else if (!wanted && ["studies","playable"].includes(filter.value)) { filter.value = "all"; render(); }
    }
    if (item) {
      open(item, false, match[2]);
      if (hash === "#resolution" && !$("#resolution").hidden) {
        $("#resolution").open = true;
        $("#resolution").scrollIntoView({block: "start"});
      }
    }
    else if (match) $("#matches").textContent = "Prop unavailable · " + visible.length + " props";
  }
  document.addEventListener("click", event => {
    const a = event.target.closest("a[data-job]");
    if (!a || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button) return;
    event.preventDefault();
    const next = byId.get(Number(a.dataset.job));
    if (next) navigate(next, Boolean(a.closest("#timeline")));
    else location.href = a.href;
  });
  $("#previous").onclick = () => step(-1);
  $("#next").onclick = () => step(1);
  $("#detail .dismiss").onclick = dismiss;
  modal.oncancel = event => {
    event.preventDefault();
    dismiss();
  };
  $("#picture").onclick = () => {
    zoom.showModal();
    changeView(view);
  };
  $("#zoom .dismiss").onclick = () => zoom.close();
  for (const dialog of [modal, zoom]) {
    dialog.addEventListener("click", event => {
      if (event.target !== dialog) return;
      const r = dialog.getBoundingClientRect();
      if (event.clientX < r.left || event.clientX > r.right || event.clientY < r.top || event.clientY > r.bottom) {
        if (dialog === zoom) zoom.close();
        else dismiss();
      }
    });
  }
  document.addEventListener("keydown", event => {
    if (event.altKey || event.ctrlKey || event.metaKey || !modal.open || $("#manage-dialog")?.open) return;
    const direction = {ArrowLeft: -1, ArrowRight: 1}[event.key];
    if (!direction) return;
    if (event.target === film || event.target.closest("input,textarea,select,#fork,#identity,#community")) return;
    event.preventDefault();
    if (gallery(active) && (zoom.open || event.target.closest(".viewer"))) {
      frameStep(direction);
      if (!zoom.open && event.target.closest("[data-frame]")) {
        strip.querySelector("[aria-pressed=true]")?.focus({preventScroll: true});
      }
    } else if (zoom.open || event.target.closest("[data-view]")) {
      const options = Object.keys(pictures).filter(k => k !== "small");
      changeView(options[(options.indexOf(view) + direction + options.length) % options.length]);
      const target = zoom.open ? zoom : modal;
      target.querySelector('[data-view="' + view + '"]').focus({preventScroll: true});
    } else step(direction);
  });
  $("#copy").onclick = async () => {
    const pose = view === "front" ? "" : "/" + view;
    const url = data.library
      ? new URL("https://library.virtualmatter.ai/props/" + active.id + pose)
      : new URL(location.pathname + location.hash, location.href);
    if (data.library && $("#resolution").open) url.hash = "resolution";
    try {
      if (location.protocol === "file:") throw new Error("offline");
      await navigator.clipboard.writeText(url.href);
      $("#message").textContent = "Link copied";
    } catch {
      $("#message").textContent = location.protocol === "file:" ? "Item " + location.hash : url.href;
    }
  };
  function insertPackage(row) {
    if(!records || byId.has(row.id))return;
    const id=row.id,at=row.publishedAt, key=row.preview.split("/").pop().split(".")[0];
    const pictures={front:key,small:key};
    const counts=row.assetCounts||{};
    const e={id,origin:id,design:id,at,sourceKit:true,author:"import",status:"ready",
      listing:{tags:row.tags},
      native:{collection:"Maker export",category:"source",keywords:row.tags,
        views:[{id:"front",kind:"capture",key,caption:"Maker screenshot"}],order:-id,
        resolution:{defaultVpm:row.defaultVpm,note:"The maker’s suggested density for a new build.",groups:[],layouts:[]},
        files:row.parts,bytes:row.bytes,scripts:counts.LuaFile||0,models:counts.VoxelFile||0,sounds:counts.AudioFile||0,
        tuning:row.interaction,related:(row.upstream||[]).map(u=>u.listing)}};
    records[id]={...row,title:row.name,diffs:{}};
    data.designs[id]={name:row.name,description:row.description,mode:"source",parts:row.parts,
      moving:0,materials:[],brushes:0,size:[],pictures};
    byId.set(id,e);families.set(id,[e]);recipes.add(e);props.push(e);events.push(e);
    texts.set(id,normalize([id,"#"+id,row.name,row.description,"@"+row.maker,"maker export",...row.tags].join(" ")));
  }
  function removePackage(e) {
    byId.delete(e.id);texts.delete(e.id);recipes.delete(e);families.delete(e.id);
    delete data.designs[e.id];delete records[e.id];
  }
  function syncIndex(data, target) {
    installation=data.installs||null;
    for(const id of ["#export-package","#manage-packages"])if($(id))$(id).hidden=!installation;
    if(active)showActions(active);
    const live=new Set((data.packages||[]).map(row=>row.id));
    const gone=e=>e.sourceKit && !live.has(e.id);
    for(const e of props.filter(gone))removePackage(e);
    for(const group of [props,events]) {
      for(let n=group.length-1;n>=0;n--)if(gone(group[n]))group.splice(n,1);
    }
    for(const item of data.packages||[])insertPackage(item);
    const old = props.filter(e => e.copy);
    for (const e of old) { byId.delete(e.id); texts.delete(e.id); }
    for (const group of [props,events]) {
      for (let n=group.length-1;n>=0;n--) if (group[n].copy) group.splice(n,1);
    }
    for (const id of Object.keys(counts)) delete counts[id];
    Object.assign(counts,data.counts);
    for (const row of [...data.items,...data.mine]) {
      const base = byId.get(row.root);
      if (!base || byId.has(row.id)) continue;
      const remixDesign = {...design(base),name:row.name,description:row.description};
      const e = {...base,listing:null,id:row.id,status:"ready",at:row.at,copy:row,remixDesign,parent:null};
      byId.set(e.id,e);
      texts.set(e.id,normalize([e.id,"#"+e.id,row.name,row.description,"@"+row.maker,"remix",design(base).name,...(row.tags||[])].join(" ")));
      props.push(e);
      events.push(e);
    }
    props.sort(newest);
    events.sort(newest);
    $("#total").textContent = props.filter(e => !e.copy || e.copy.publishedAt).length.toLocaleString();
    if (events.length) $("#latest").replaceChildren("Updated ",clock(events[0].at)," UTC");
    playableCount = props.filter(e => actionURL(e,"try")).length;
    if (playableCount) {
      playableLink.replaceChildren($("#try-world svg").cloneNode(true), "Playable now", el("span", playableCount.toLocaleString()));
      playableLink.setAttribute("aria-label", "Show playable packages (" + playableCount + ")");
    }
    fillMakers(maker.value);
    render(true);
    if (target && byId.has(target)) {
      if (active?.id === target) open(byId.get(target)); else navigate(byId.get(target));
    } else if ((active?.copy||active?.sourceKit) && !byId.has(active.id)) {
      hide();
      history.replaceState(null,"",pageURL(mode));
    } else if (active?.copy) open(byId.get(active.id));
    else if (!active && /(?:props|#prop)\/[1-9]\d*/.test(location.href)) route();
  }
  const social = records ? createLibrary({
    $,el,clock,stamp,syncIndex,
    snapshot:() => ({query:input.value,filter:filter.value,sort:sort.value,maker:maker.value,angle,shown,y:window.scrollY}),
    resume:state => {
      if (!state || mode!=="gallery") return;
      input.value=state.query;
      if (filters.some(f=>f[0]===state.filter)) filter.value=state.filter;
      sort.value=state.sort;
      fillMakers(state.maker);
      angle=state.angle;
      shown=state.shown;
      render(true);
      if (!active) {
        syncCollection();
        requestAnimationFrame(()=>window.scrollTo(0,state.y));
      }
    },
    getItem:id => byId.get(id),
    onFeedback:(id,value) => {
      counts[id] = value;
      render(true);
    }
  }) : null;
  window.addEventListener("popstate", route);
  route();
  social?.start();
})();
