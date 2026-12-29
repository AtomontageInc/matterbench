"""Public views of the reviewed native builds and the two release branches."""

from html import escape
from pathlib import Path
import tomllib

from icons import icon
from native_plot import relief
from matterbench import virtual_matter as vm
from render import CATEGORIES, duration, shell, measurement

BASE = Path(__file__).parent
COPY = tomllib.loads((BASE / "copy.toml").read_text())
TASKS = {"lighthouse": "Lighthouse", "village": "Fishing village"}
ARMS = {
    "instructions": ("Project guides", "Indexed guides"),
    "harness": ("Original capture", "Two-pass capture"),
}
LABELS = {
    "tower": "Tower and lantern",
    "spin": "Rotating beam",
    "enter": "Open entrance",
    "stairs": "Climb the stairs",
    "balcony": "Step onto the balcony",
    "wrap": "Wraparound balcony",
    "cottage": "Keeper’s cottage",
    "pier": "Wooden pier",
    "plants": "Coastal planting",
    "touch": "Phone controls",
    "medium": "Native editable voxels",
    "buildings": "Five buildings",
    "harbor": "Harbor and pier",
    "boats": "Three fishing boats",
    "square": "Gathering space",
    "paths": "Connected paths",
    "interiors": "Two interiors",
    "story": "Fishing details",
    "style": "Consistent style",
}
PHONE = {
    "l01": "One portrait test had no usable reading. A host prompt covered the walking pad in landscape.",
    "l02": "A host prompt covered the walking pad after the gesture in two sessions.",
    "l03": "Walking, turning, climbing, changing views and resetting worked in both orientations.",
    "v01": "A host prompt blocked Reset in portrait. The camera stayed in overview.",
    "v02": "Overview and Reset were unreliable in the hosted player.",
    "v03": "In landscape, a tap on Overview opened the host app link.",
}


def route(axis, task):
    return f"/{axis}/" if task == "lighthouse" else f"/{axis}/{task}/"


def tasks(axis, current):
    choices = dict(TASKS)
    if axis in ("model", "effort", "harness/context"):
        choices["knocker"] = "Door knocker"
    if axis == "model":
        choices |= {"farm": "Farm", "props": "Prop interiors", "catalogue": "Prop catalogue"}
    if axis == "platform":
        choices["tools"] = "Voxel tools"

    def link(key):
        active = ' aria-current="page"' if key == current else ""
        return f'<a href="{route(axis, key)}"{active}>{choices[key]}</a>'

    return (
        f'<div class="task-links choices-{len(choices)}" role="group" aria-label="Choose brief">'
        + "".join(map(link, choices))
        + "</div>"
    )


def harness_switch(task, *, context=False):
    """Keep the brief when switching experiments that measured the same task."""
    alternate = task if task in TASKS else "lighthouse"
    modes = [
        ("Capture timing", route("harness", alternate)),
        ("Context size", route("harness/context", task)),
    ]
    links = []
    for i, (name, href) in enumerate(modes):
        state = ' aria-current="page"' if i == int(context) else ""
        links.append(f'<a href="{href}"{state}>{name}</a>')
    return (
        '<div class="harness-switch" role="group" aria-label="Harness comparison">'
        + "".join(links)
        + "</div>"
    )


def views():
    return """<div class="view-switch" data-js hidden role="group" aria-label="Camera view">
        <button type="button" aria-pressed="true" data-pose="overview">Overview</button>
        <button type="button" aria-pressed="false" data-pose="arrival">Arrival</button>
        <button type="button" aria-pressed="false" data-pose="first" title="First creator capture">First capture</button>
    </div>"""


def picture(row, *, player=False, author=""):
    default = "player" if player else "overview"
    arrival = "walk" if player else "arrival"
    key = row["id"]
    root = "/media/vm/" + key
    name = escape(f"{author} · {row['title']}" if author else row["title"])
    editor = f'<a href="{root}/overview.jpg">Editor</a> · ' if player else ""
    local = player and "replay" in row and row.get("guest_pending")
    game = "/media/vm/cinder-replay" if local else root
    replay = f' data-replay="{game}"' if local else ""
    badge = '<span class="capture-age" data-replay-badge>Local replay</span>' if local else ""
    caption = "local Studio replay" if local else "overview in Virtual Matter"
    return f'''<div class="view">
      <img class="shot" width="1280" height="720" src="{game}/{default}.jpg" data-base="{root}"{replay} data-extension="jpg" alt="{name}, {caption}" fetchpriority="high">{badge}
      <a class="enlarge square" href="{game}/{default}.jpg" aria-label="Enlarge {name}">{icon("expand", 20)}</a>
    </div><noscript><div class="fallback"><a href="{game}/{arrival}.jpg">Arrival</a> · {editor}<a href="{root}/first.jpg">First capture</a></div></noscript>'''


def cell(state):
    if state == "verified":
        return f'<span class="ok">{icon("check", 16)}Verified</span>'
    return f'<span class="caution">{escape(state.capitalize())}</span>'


def card(row, label, side):
    key = row["id"]
    good, total = vm.counts(row)
    title = escape(row["title"])
    timeout = '<span class="caution">Time limit</span>' if row["timeout"] else duration(row["elapsed_s"])
    status = "pass" if good == total else "partial"
    return f'''<article class="result side-{side}" data-case="{key}" data-title="{title}">
      <div class="result-head">
        <div><h2>{label}</h2><span class="detail-note">{title} · {key.upper()}</span></div>
        <strong class="badge {status}">{good}/{total} verified</strong>
      </div>
      {picture(row)}
      <dl class="facts">
        <div><dt>Editable voxels</dt><dd>{cell(row["checks"]["medium"])}</dd></div>
        <div><dt>Touch</dt><dd>{cell(row["checks"]["touch"])}</dd></div>
        <div><dt>Build time</dt><dd>{timeout}</dd></div>
      </dl>
      <a class="play-world" target="_blank" rel="noopener noreferrer" href="{row["play"]}" aria-label="Play {title} in Virtual Matter in a new tab">{icon("play", 15)} Play <span>in Virtual Matter</span>{icon("arrow", 14)}</a>
    </article>'''


def comparison_checks(rows, labels):
    def line(key):
        cells = "".join(f"<td>{cell(r['checks'][key])}</td>" for r in rows)
        return f'<tr><th scope="row">{LABELS[key]}</th>{cells}</tr>'

    headers = "".join(f'<th scope="col">{escape(label)}</th>' for label in labels)
    notes = "".join(f"<p><b>{escape(r['title'])}</b> · {PHONE[r['id']]}</p>" for r in rows)
    return f"""<details class="fold vm-details"><summary>All checks and touch results {icon("more", 15)}</summary>
      <table class="results-table"><thead><tr><th scope="col">Requirement</th>{headers}</tr></thead>
      <tbody>{"".join(line(key) for key in vm.CHECKS[rows[0]["task"]])}</tbody></table>
      <p>Phone checks used emulated touch in portrait and landscape.</p>{notes}
    </details>"""


def construction(rows):
    panels = []
    for row in rows:
        key = row["id"]
        evidence = vm.inspect(row, lambda name: (BASE / "data" / name).read_bytes())
        parts = evidence["inspected_parts"]
        counts = f"{evidence['hits']} of {evidence['rays']} probes"
        samples = f"{evidence['roofs']} roof hits · {evidence['walls']} wall hits"
        panels.append(f"""<div><h3>{escape(row["title"])}</h3>
        <dl class="conditions">
          {measurement("Occupied volumes", str(row["inventory"]["editable"]))}
          {measurement("Project meshes", f"0 in {parts} inspected parts")}
          {measurement("Editable hits", counts)}
          {measurement("Roofs and walls", samples)}
        </dl><a class="text-link" href="/data/{key}-parts.csv" download>{icon("download", 16)} {key.upper()} parts</a></div>""")
    return f"""<details class="fold vm-details"><summary>How we checked the voxels {icon("more", 15)}</summary>
      <p>We checked construction code, active server volumes and points on walls and roofs. Probes include gaps such as doorways. The server’s 11 editor and inspection meshes are separate from the builds.</p>
      <div class="proof">{"".join(panels)}</div></details>"""


def pair_page(axis, task, index):
    rows = [index[k] for k in vm.PAIRS[axis][task]]
    title = TASKS[task]
    names = ARMS[axis]
    cards = "".join(card(r, n, i) for i, (r, n) in enumerate(zip(rows, names, strict=True)))
    contrast = (
        "Registered guide comparison" if axis == "instructions" else "Exploratory workflow comparison"
    )
    question = COPY["question"][axis]
    setup = ["GPT-6.3 Astra", "High effort", "Virtual Matter 79", "30 min"]
    if axis == "instructions":
        setup.append("Two-pass capture")
    else:
        setup.append("Project guides")
    setup_html = "".join(f"<span>{v}</span>" for v in setup)
    other = "harness" if axis == "instructions" else "instructions"
    extra = (
        "One build reached the time limit. Its saved result is included."
        if any(r["timeout"] for r in rows)
        else ""
    )
    body = f'''<section class="experiment paired worlds">
      <div class="heading">
        <div><p class="kicker">Virtual Matter · {CATEGORIES[axis]} benchmarking</p>
        <h1>{title}</h1><p>{question}</p></div>
        {tasks(axis, task)}
      </div>
      <div class="compare-tools">
        {harness_switch(task) if axis == "harness" else ""}
        <details class="settings">
          <summary>{icon("lock", 16)}<strong>Held constant</strong><span class="values">{setup_html}</span>{icon("more", 15)}</summary>
          <div><p>{COPY["brief"][task]}</p><p>Both used Codex CLI 0.178.0, GPT-6.3 Astra at high effort, a fresh Virtual Matter 79 project and a 30-minute budget. Both received the same touch and native voxel requirements.</p>
          <p>{COPY["detail"][axis]}</p></div>
        </details>{views()}
      </div>
      <div class="cards">{cards}</div>
      <div class="footnote"><p>{contrast} · One run per setting. {extra}</p>
        <a class="text-link" href="{route(other, task)}">Compare {"guides" if other == "instructions" else "capture tools"} {icon("arrow", 16)}</a></div>
      {comparison_checks(rows, names)}
      {construction(rows)}
      <details class="fold vm-details"><summary>Brief and capture timing {icon("more", 15)}</summary>
        <p>{COPY["brief"][task]} {COPY["detail"][axis]}</p>
        <p>Play opens the current hosted project. The images here are from the recorded trial.</p><p>Overview and Arrival use each project’s saved camera after a warm-up and at least two seconds of settling. First capture shows the creator’s earliest image, {duration(rows[0]["frames"]["first.jpg"]["elapsed_s"])} and {duration(rows[1]["frames"]["first.jpg"]["elapsed_s"])} after starting, respectively.</p>
        <a class="text-link" href="/method/">How we count each check {icon("arrow", 16)}</a>
      </details>
    </section>'''
    return shell(
        axis,
        title + " · " + CATEGORIES[axis],
        question,
        body,
        "/media/vm/" + rows[0]["id"] + "/overview.jpg",
        route=route(axis, task),
    )


def effort_knocker(doc):
    axis, task = "effort", "knocker"
    tested = "Extra high effort"
    heading = "Brass octopus door knocker"
    run = doc["runs"][0]
    preview = "/media/astra-63-playback/front.jpg"
    detail = "The ring rested 32.8 mm from its expected origin. The test stopped before input."
    context = "Virtual Matter 80 · Codex CLI 0.180.0"
    result = "Unverified"
    shot = f'<a class="single-shot" href="/knocker/"><img src="{preview}" width="1280" height="720" alt="Brass octopus door knocker"><span class="watch">{icon("play")} View playback</span></a>'
    more = '<a class="text-link" href="/knocker/">Trial and motion trace ' + icon("arrow", 16) + "</a>"
    note = "One attempt · " + duration(run["seconds"])
    body = f"""<section class="paired worlds single">
      <div class="heading"><div><p class="kicker">Virtual Matter · {CATEGORIES[axis]} benchmarking</p>
        <h1>{heading}</h1><p>Astra tried this brief at one effort level.</p></div>{tasks(axis, task)}</div>
      <div class="compare-tools"><p>{context} · GPT-6.3 Astra</p></div>
      <div class="cards one-build">
        {shot}
        <div class="single-note"><h2>{tested}</h2><p>{note}</p>
          <strong class="incomplete">{result}</strong><p>{detail}</p>{more}</div>
      </div></section>"""
    return shell(
        axis,
        heading + " · " + CATEGORIES[axis],
        f"{tested} in {heading}. One observed effort level.",
        body,
        preview,
        route=route(axis, task),
    )


def platform_page(tools):
    left, right = tools["iterations"]
    a, b = (set(row["functions"]) for row in (left, right))
    shared = a & b
    available = a | b
    extra = b - a
    groups = [
        ("Basic brushes", {"Box", "Sphere", "Cylinder", "Capsule", "Polyhedron"}),
        (
            "Voxel editing",
            {name for name in available if name.startswith("Vox:")},
        ),
        (
            "Rings, arcs and profiles",
            {"Shape:" + s for s in ("Torus", "Arc", "Extrude", "Revolve", "Heightfield")},
        ),
        (
            "Combine and blend",
            {
                "Shape:" + s
                for s in (
                    "Union",
                    "Intersect",
                    "Subtract",
                    "SmoothUnion",
                    "SmoothIntersect",
                    "SmoothSubtract",
                )
            },
        ),
        (
            "Deform and transform",
            {
                "Shape:" + s
                for s in (
                    "Clip",
                    "Cut",
                    "Displace",
                    "Elongate",
                    "Mirror",
                    "Move",
                    "Rotate",
                    "Round",
                    "Scale",
                    "Shell",
                    "Taper",
                    "Twist",
                )
            },
        ),
        (
            "Surface and material",
            {
                "Shape:" + s
                for s in ("Color", "Material", "Metallicity", "Roughness", "Texture", "TriplanarTexture")
            },
        ),
        ("Noise sampling", {name for name in available if name.startswith("Noise:")}),
    ]
    vm.require(
        set.union(*(s for _, s in groups)) == available
        and sum(len(s) for _, s in groups) == len(available),
        "Check tool categories",
    )

    def version(i, item, calls):
        count = len(calls)
        number = tuple(vm.REVISIONS)[i]
        squares = "".join(
            '<i class="'
            + ("added" if v in calls and v in extra else "shared" if v in calls else "missing")
            + '"></i>'
            for v in sorted(available, key=lambda key: (key not in shared, key))
        )
        first, again = item["observations"]
        vm.require(first == again, "Different repeated measurement")
        edits = len(first["ring"])
        method = "Cylinder cutout" if edits == 2 else "Torus brush"
        detail = (
            "Add a cylinder, then cut out its center." if edits == 2 else "Draw the ring in one operation."
        )
        chart = relief(
            first["depth"], f"Iteration {number}, measured voxel depth. " + method + ". " + detail
        )
        return f"""<article class="result side-{i} version">
          <div class="result-head"><div><h2>Iteration {number}</h2><span class="detail-note">{item["branch"]}</span></div>
          <div class="total"><b>{count}</b> tools</div></div>
          <div class="scan">{chart}<div><h3>{method}</h3>
            <span>{edits} voxel {"edits" if edits != 1 else "edit"}</span><p>{detail}</p></div></div>
          <div class="blocks" aria-hidden="true">{squares}</div>
          <div class="release-id"><span>{len(calls & shared)} shared{f" · {len(calls - shared)} added" if calls - shared else ""}</span><code>{item["revision"][:8]}</code></div>
        </article>"""

    def status(group, calls):
        found = group & calls
        if not found:
            return '<span class="absent"><span aria-hidden="true">—</span><span class="sr">Absent</span></span>'
        return f'<span class="ok">{icon("check", 16)} {len(found)}</span>'

    def api_name(name):
        # The API declaration file uses colons for all callables. Lua factories use dot notation.
        if name.startswith("Shape:"):
            method = name.split(":")[1]
            if method in {
                "Torus",
                "Arc",
                "Extrude",
                "Heightfield",
                "Revolve",
                "Union",
                "Subtract",
                "Intersect",
                "SmoothUnion",
                "SmoothSubtract",
                "SmoothIntersect",
            }:
                return "Shape." + method
            return "shape:" + method
        if name.startswith("Noise:"):
            return name.replace("Noise:", "Noise.perlin:")
        return name

    def group_row(label, group):
        change = "new" if group & extra else "shared"
        chunks = "".join(f"<code>{api_name(name)}</code>" for name in sorted(group))
        return f'''<tr data-group="{change}"><th scope="row"><details>
          <summary>{icon("more", 15)}{label}</summary><div class="calls">{chunks}</div>
          </details></th><td>{status(group, a)}</td><td>{status(group, b)}</td></tr>'''

    rows = "".join(group_row(*g) for g in groups)
    body = f"""<section class="experiment versions">
      <div class="heading"><div><p class="kicker">Platform benchmarking</p>
        <h1>Virtual Matter 79 vs 80</h1><p>{COPY["question"]["platform"]}</p></div>
        {tasks("platform", "tools")}</div>
      <div class="cards">{version(0, left, a)}{version(1, right, b)}</div>
      <div class="scan-caption"><span>Measured ring surfaces · Two runs per release</span>
        <a class="text-link" href="/data/ring-probe.txt">View script {icon("arrow", 15)}</a></div>
      <div class="tool-summary"><div><strong>{len(extra)} new tools in 80</strong> including Torus, Extrude and SmoothUnion.</div>
        <div class="view-switch" role="group" aria-label="Tool groups" hidden data-js>
          <button type="button" data-filter="all" aria-pressed="true">All tools</button>
          <button type="button" data-filter="new" aria-pressed="false">New in 80</button>
          <button type="button" data-filter="shared" aria-pressed="false">Shared</button>
        </div></div>
      <table class="results-table tools">
        <caption class="sr">Selected voxel tools found on each server. Open each category for exact names.</caption>
        <thead><tr><th scope="col">Voxel tools</th><th scope="col">Iteration 79</th><th scope="col">Iteration 80</th></tr></thead>
        <tbody>{rows}</tbody>
      </table>
      <details class="fold vm-details"><summary>How the ring test works {icon("more", 15)}</summary>
        <p>One hand-written script asks for a 50 cm ring. It uses the torus tool if available. Otherwise it hollows out a cylinder. The different profiles show what this recipe does with each toolset.</p>
        <p>Each ring was an editable native volume with no meshes. Four surface checks hit its rim. A fifth passed through the center. The plots use 5,037 depth samples per ring, shaded by surface slope. Both runs on each version gave identical measurements.</p>
        <p>The <a class="text-link" href="/platform/">world comparison</a> gives Astra the same brief on each version. The tool test uses a fixed script.</p>
        <a class="text-link" href="/data/depth-probe.txt">Read the depth probe {icon("arrow", 16)}</a>
      </details>
      <details class="fold vm-details"><summary>What the counts cover {icon("more", 15)}</summary>
        <p>Each Studio server ran the same five brush constructors. We also checked 44 methods on the voxel, shape and noise interfaces. A dash means none in that group were exposed. The count measures availability. Only the ring recipe tests the shape these tools produce.</p>
        <p>Studio {left["build"]} exposed Vox:SharpNormals even though its API declaration file omitted it. We counted it as shared with Studio {right["build"]}. Both builds used fresh, isolated projects.</p>
        <a class="text-link" href="/data/iterations.json" download>{icon("download", 16)} Revisions and tool lists</a>
      </details>
      <div class="footnote"><p>Same ring script · 128 voxels/m</p><a class="text-link" href="/platform/">Compare Astra builds {icon("arrow", 16)}</a></div>
    </section>"""
    return shell(
        "platform",
        "Voxel tools · Virtual Matter 79 vs 80",
        COPY["question"]["platform"],
        body,
        route="/platform/tools/",
    )


def pages(index, tools, doc, trials):
    from context_pages import page as context_page
    from model_pages import effort_worlds, page as model_page, platform_worlds

    yield "index.html", model_page("lighthouse", doc, trials, home=True)
    for axis, cases in vm.PAIRS.items():
        for task in cases:
            yield route(axis, task).lstrip("/") + "index.html", pair_page(axis, task, index)
    for task in (*TASKS, "knocker"):
        yield route("model", task).lstrip("/") + "index.html", model_page(task, doc, trials)
        yield route("harness/context", task).lstrip("/") + "index.html", context_page(task, trials)
        effort = effort_knocker(doc) if task == "knocker" else effort_worlds(task, trials)
        yield route("effort", task).lstrip("/") + "index.html", effort
    for task in TASKS:
        yield (
            route("platform", task).lstrip("/") + "index.html",
            platform_worlds(task, index, trials, tools),
        )
    yield "platform/tools/index.html", platform_page(tools)
