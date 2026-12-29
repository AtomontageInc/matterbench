"""Static pages generated from checked hinge measurements. No data fetching at run time."""

from html import escape
import math
from pathlib import Path
from string import Template

from icons import icon
from matterbench import PKG, hinge

HERE = Path(__file__).resolve().parent
BASE = Template((HERE / "base.html").read_text())
SITE_HEADER = (PKG / "web/site-header.css").read_bytes()
NAMES = dict(
    model="Models", harness="Harnesses", platform="Platforms", effort="Effort", instructions="Instructions"
)
CATEGORIES = dict(
    model="Model", harness="Harness", platform="Platform", effort="Effort", instructions="Instructions"
)
LABELS = {
    "cannot_lift": "Couldn’t lift",
    "excess_travel": "Lifted too far",
    "insufficient_travel": "Lifted too little",
    "unstable_stop": "Unstable stop",
    "no_return": "Didn’t return",
    "no_strike": "No strike",
    "plate_moved": "Plate moved",
    "detached": "Came loose",
}


def url(axis):
    return f"/{axis}/"


def shell(
    axis,
    title,
    description,
    body,
    preview="/media/reference-60/profile.jpg",
    *,
    active=None,
    route=None,
    navs=None,
):
    if navs is None and route:
        # Keep the same brief selected on every tab that has a corresponding result.
        if route.endswith("/village/"):
            navs = {name: url(name) + "village/" for name in NAMES}
        elif route.endswith("/knocker/"):
            navs = {name: url(name) + "knocker/" for name in ("model", "effort")}
            navs["harness"] = "/harness/context/knocker/"
        if route.startswith("/harness/context/"):
            navs = {**(navs or {}), "harness": route}

    def nav(item):
        current = ' aria-current="page"' if item == (active or axis) else ""
        return (
            f'<a href="{(navs or {}).get(item, url(item))}"{current} title="{CATEGORIES[item]} benchmarking">'
            f"{icon(item, 19)}<span>{NAMES[item]}</span></a>"
        )

    return BASE.substitute(
        title=escape(title),
        description=escape(description),
        permalink=route or url(axis),
        preview=escape(preview),
        css_version=hinge.digest((HERE / "bench.css").read_bytes())[:12],
        header_version=hinge.digest(SITE_HEADER)[:12],
        js_version=hinge.digest((HERE / "compare.js").read_bytes())[:12],
        menu="".join(map(nav, hinge.AXES)),
        body=body,
        book=icon("method"),
        download=icon("download"),
        close=icon("close", 22),
        mark='<img src="/mark.svg" width="25" height="25" alt="">',
        method_active='aria-current="page"' if axis == "method" else "",
        dataset=dataset(axis, route),
    ).encode()


def dataset(axis, route):
    if axis == "harness" and route and route.startswith("/harness/context/"):
        return "/data/context.json"
    if axis == "effort":
        return "/data/study.json" if route == "/effort/knocker/" else "/data/effort.json"
    if axis == "model" and route in ("/model/farm/", "/model/props/", "/model/catalogue/"):
        return {"farm": "/data/farm.json", "props": "/data/cutaway.json", "catalogue": "/data/props.json"}[
            route.split("/")[2]
        ]
    if axis == "model" or (axis == "platform" and route != "/platform/tools/"):
        return "/data/models.json"
    if axis == "platform":
        return "/data/iterations.json"
    if axis in {"knocker", "controls"}:
        return "/data/study.json"
    return "/data/worlds.json"


def badge(outcome):
    if not outcome or outcome["status"] == "unverified":
        return '<span class="badge pending">Unverified</span>'
    passed = outcome["status"] == "pass"
    text = "Pass" if passed else "Fail"
    mark = icon("check" if passed else "close", 15)
    return f'<span class="badge {outcome["status"]}" aria-label="Motion test {text}">{mark}{text}</span>'


def duration(secs):
    if secs is None:
        return "—"
    mins, secs = divmod(round(secs), 60)
    return f"{mins}m {secs:02d}s" if mins else f"{secs}s"


def angle(v, digits=2):
    return f"{v:z.{digits}f}°"


def fault(v):
    return ", ".join(LABELS[f] for f in v["faults"]) if v["faults"] else "Lifted, returned and struck"


def measurement(label, value):
    return f"<div><dt>{escape(label)}</dt><dd>{escape(value)}</dd></div>"


def controls_bar(pair=True, *, play_label=None, guest_views=False):
    label = play_label or ("Play both" if pair else "Play")
    extra = (
        """<button type="button" aria-pressed="false" data-view="held" title="Guest holding the lift control">Held</button>
        <button type="button" aria-pressed="false" data-view="released" title="Guest after releasing the control">Released</button>"""
        if guest_views
        else ""
    )
    return f'''<div class="toolbar" data-js hidden>
      <div class="view-switch" role="group" aria-label="Camera view">
        <button type="button" aria-pressed="true" data-view="front">{icon("front", 16)} Front</button>
        <button type="button" aria-pressed="false" data-view="profile">{icon("profile", 16)} Side</button>
        {extra}
      </div>
      <button class="primary" data-play type="button" data-label="{label}">{icon("play", 17)}{icon("pause", 17)}<span>{label}</span></button>
    </div>'''


def measured_card(title, record, *, time=None, hint="", index=0, is_control=False):
    key, v = record["id"], record["measurement"]
    root = "/media/" + key
    hit = v["speed_m_s"]
    target = record["target"]
    metrics = [
        measurement("Peak lift", angle(v["peak_deg"], 3)),
        measurement("Strike speed", f"{hit:.2f} m/s" if hit else "No strike"),
        measurement("Target", f"{target}°") if is_control else measurement("Creator time", duration(time)),
    ]
    text = fault(v)
    src = f"{root}/front.jpg"
    desc = escape(f"{title} · {hint}" if hint else title)
    summary = f'<span class="detail-note">{escape(hint)}</span>' if hint else ""
    return f'''<article class="result side-{index}" data-trace="{key}" data-target="{target}">
      <div class="result-head">
        <div><h2>{escape(title)}</h2>{summary}</div>{badge(v)}
      </div>
      <div class="view">
        <img class="shot" width="1280" height="720" src="{src}" data-base="{root}" alt="{desc}, front view" fetchpriority="high">
        <video playsinline muted preload="none" hidden src="{root}/motion.mp4" aria-label="{desc}, silent recording"></video>
        <a class="enlarge square" href="{src}" title="Open full view" aria-label="Enlarge {desc}">{icon("expand", 20)}</a>
      </div>
      <dl class="stats">{"".join(metrics)}</dl>
      <div class="outcome"><span class="{v["status"]}">{icon("check" if not v["faults"] else "close", 16)}{text}</span><a href="/data/{key}.csv" download aria-label="Download {desc} measurements">{icon("download", 15)} CSV</a></div>
      <noscript><a class="text-link" href="{root}/motion.mp4">View recording</a></noscript>
    </article>'''


def trace_graph(record):
    rows = hinge.check_trace(hinge.DEFAULT, record)
    points = []
    for r in rows:
        degrees = math.degrees(math.atan2(r["front"], r["down"]))
        x, y = (r["tick"] + 24) / 240 * 1000, 130 - 1.8 * degrees
        points.append(f"{x:.4f},{y:.6f}")
    return " ".join(points)


def chart(items):
    lines, legends = [], []
    for idx, (title, rec) in enumerate(items):
        points = trace_graph(rec)
        lines.append(
            f'<polyline class="line line-{idx}" points="{points}" vector-effect="non-scaling-stroke"/>'
        )
        legends.append(
            f'<span class="legend side-{idx}"><i></i>{escape(title)} <output data-readout="{idx}"></output></span>'
        )
    return f"""<section class="plot">
      <div class="plot-title"><h2>{icon("plot", 20)} Ring angle</h2><div class="legends">{"".join(legends)}</div></div>
      <div class="chart">
        <div class="axis-y" aria-hidden="true"><span>60°</span><span>35°</span><span>0°</span></div>
        <div class="graph">
          <svg viewBox="0 0 1000 160" preserveAspectRatio="none" role="img" aria-label="Measured rotation at 60 hertz. Times are relative to the lift input.">
            <rect x="100" y="0" width="400" height="160" class="window"/>
            <path d="M0 22H1000M0 67H1000M0 130H1000" class="grid" vector-effect="non-scaling-stroke"/>
            <path d="M100 0V160M350 0V160M600 0V160M850 0V160" class="minor" vector-effect="non-scaling-stroke"/>
            {"".join(lines)}
            <path class="cursor" d="M0 0V160" visibility="hidden" vector-effect="non-scaling-stroke"/>
          </svg>
          <div class="axis-x" aria-hidden="true"><span>0s</span><span>1s</span><span>2s</span><span>3s</span></div>
          <input type="range" min="0" max="240" value="24" step="1" aria-label="Inspect measured angle by physics tick" hidden data-js>
        </div>
      </div>
      <div class="caption"><span>Time from press · 60 Hz</span><span><i></i> 1.6 s input window</span></div>
    </section>"""


def playback():
    return f"""<div class="playback" hidden>
      <button type="button" class="square" data-restart aria-label="Restart footage">{icon("reset")}</button>
      <input type="range" aria-label="Seek in recordings" min="0" max="1000" value="0">
      <output>0.0 s</output>
      <button type="button" data-speed aria-label="Change playback speed">1×</button>
    </div><p class="play-issue" role="status" hidden></p>"""


def bench(cards, *, pair=True):
    return f'<div class="cards{" solo" if not pair else ""}">{"".join(cards)}</div>{playback()}'


def controls(doc):
    records = {r["id"]: r for r in doc["traces"]}
    groups = [
        (
            "reference-60",
            "unchanged-60",
            "One hinge, two targets",
            "The 60° hinge passed its own test. It swung too far when asked to stop at 35°.",
            ("60° target", "35° target"),
        ),
        (
            "reference-35",
            "locked-35",
            "What if the hinge can’t move?",
            "The second copy kept its geometry and received the same input. Only its joint was locked.",
            ("35° hinge", "Locked copy"),
        ),
        (
            "reference-60",
            "coarse-60",
            "Half the voxel density",
            "Both builds hit the plate. The wider voxels shifted the contact point and the strike slowed down.",
            ("128 voxels/m", "64 voxels/m"),
        ),
        (
            "reference-35",
            "coarse-35",
            "The 35° hinge at both densities",
            "The plate widened by 15.625 mm. Both pieces stayed separate.",
            ("128 voxels/m", "64 voxels/m"),
        ),
    ]
    sections = []
    for index, (left, right, title, intro, names) in enumerate(groups):
        data = [(names[0], records[left]), (names[1], records[right])]
        cards = [measured_card(n, r, index=i, is_control=True) for i, (n, r) in enumerate(data)]
        sections.append(f'''<section class="experiment control" data-compare id="{left}-{right}">
        <div class="heading"><div><h2>{title}</h2><p>{intro}</p></div>{controls_bar()}</div>
        {bench(cards)}
        <details class="fold"><summary>Motion traces{icon("more")}</summary>{chart(data)}</details>
        </section>''')
    return shell(
        "controls",
        "Control tests",
        "Check four hand-built hinges and the effect of halving the voxel density.",
        f"""<div class="section-title"><p class="kicker">Virtual Matter 80 · Tester validation</p><h1>Control tests</h1>
        <p>Four hand-built cases produced all four expected decisions. Two were designed to fail. These checks do not count as model trials.</p></div>
        {"".join(sections)}""",
    )


def setup_details(setup, axis, *, paired=True):
    label = "Held constant" if paired else "Run settings"
    keys = [k for k in hinge.AXES if k != axis]
    summary = "".join(f"<span>{escape(setup[k])}</span>" for k in keys)
    rows = "".join(measurement(CATEGORIES[k], setup[k]) for k in keys)
    return f"""<details class="settings">
    <summary>{icon("lock", 16)}<strong>{label}</strong><span class="values">{summary}</span>{icon("more", 15)}</summary>
    <div><dl class="conditions">{rows}
    <div><dt>Input</dt><dd>{escape(setup["input"])}</dd></div>
    <div><dt>Budget</dt><dd>{escape(setup["budget"])}</dd></div>
    <div><dt>Start</dt><dd>{escape(setup["start"])}</dd></div></dl>
    <a class="text-link" href="/method/">How we measure motion {icon("arrow", 16)}</a></div>
    </details>"""


def knocker_page(doc):
    run = next(x for x in doc["runs"] if x["id"] == "astra-63")
    record = next(x for x in doc["traces"] if x["id"] == run["playback"])
    v = record["measurement"]
    key = record["id"]
    root = "/media/" + key
    title = run["setup"]["model"]
    label = "Brass octopus door knocker"
    metrics = "".join(
        measurement(k, angle(v[entry]))
        for k, entry in (
            ("At rest", "rest_deg"),
            ("Peak lift", "peak_deg"),
            ("After release", "finish_deg"),
        )
    )
    controls = []
    for mode, c in doc["clients"]["controls"].items():
        label_mode = mode.title() if mode == "desktop" else mode.title() + " touch"
        modes = " · ".join(
            f"{k.title()} {angle(raised)} → {angle(released)}"
            for k, (raised, released) in c["input"].items()
        )
        controls.append(measurement(label_mode, modes))
    body = f'''<section class="experiment knocker" data-compare>
      <div class="heading">
        <div><p class="kicker">Model trial · Virtual Matter 80</p>
        <h1>{label}</h1>
        <p>Build a ring that lifts to 60° and strikes the plate on release. <button class="inline" data-open="brief" type="button" hidden data-js>Brief{icon("next", 14)}</button></p></div>
        {controls_bar(False)}
      </div>
      <template id="brief" data-title="Creator brief"><p>Make a brass octopus door knocker on a round backplate. One tentacle forms a hinged ring. I should be able to lift it up to 60 degrees from rest, then let go and have it strike the plate. The plate stays fixed.</p><p>The creator also received the shared desktop, touch and native voxel requirements. The kit supplies the player.</p></template>
      {setup_details(run["setup"], "model", paired=False)}
      <div class="knocker-body">
        <article class="result side-0" data-trace="{key}" data-target="60">
          <div class="result-head"><h2>{title}</h2>{badge(v)}</div>
          <div class="view">
            <img class="shot" width="1280" height="720" src="{root}/front.jpg" data-base="{root}" alt="Octopus and hinged ring, front view" fetchpriority="high">
            <video playsinline muted preload="none" hidden src="{root}/motion.mp4" aria-label="Unscored playback of the knocker"></video>
            <a class="enlarge square" href="{root}/front.jpg" aria-label="Enlarge the original capture">{icon("expand", 20)}</a>
          </div>
          <div class="outcome"><span>{icon("clock", 16)} {duration(run["seconds"])} to create</span>
            <a href="/data/{key}.csv" download>{icon("download", 16)} Playback CSV</a></div>
          <noscript><a class="text-link" href="{root}/motion.mp4">View recording</a></noscript>
        </article>
        <div class="diagnosis">
          <h2>Why the check stopped</h2>
          <p>After reload, the ring’s origin sat <strong>{run["origin"]["offset_mm"]:.1f} mm</strong> from its expected position. The limit was 6 mm. The 35° edit was skipped.</p>
          <h2>Separate playback</h2>
          <p>The unchanged ring moved, but no impact met the strike rule. This replay is unscored.</p>
          <dl class="stats">{metrics}</dl>
          <a href="/platform/tools/" class="text-link">See iteration 80 tools {icon("arrow", 17)}</a>
        </div>
      </div>
      {playback()}
      {chart([("Unscored playback", record)])}
      <details class="fold"><summary>Measurements and phone controls{icon("more")}</summary>
        <p>The build saved two editable voxel bodies at 128 voxels per metre. The recipe applied a brass tint to bronze. The engine reported bronze at every solid sample. The plate stayed fixed. The largest measured separation at the hinge during playback was {v["max_gap_mm"]:.2f} mm. The body origin and hinge attachment are different points.</p>
        <p>Angles are measured from vertical. The fastest contact on return was {v["fastest_contact_m_s"]:.2f} m/s at {angle(v["fastest_contact_deg"])}. A qualifying strike needs at least 0.15 m/s within 5° of vertical. The recording and {v["ticks"]} physics steps come from one later press.</p>
        <p>Keyboard, mouse and emulated phone inputs raised and released the ring. It settled outside the 3° return tolerance each time. Both touch orientations allowed simultaneous walking and turning, reset and overview. No physical phone was tested.</p>
        <dl class="conditions">{"".join(controls)}</dl>
      </details>
      <div class="footnote"><a class="text-link" href="/model/knocker/">Compare model attempts {icon("arrow", 16)}</a>
        <a href="/controls/" class="text-link">Check the tester {icon("arrow", 16)}</a></div>
    </section>'''
    return shell(
        "knocker",
        title + " · Door knocker",
        "See the saved voxel bodies and the unscored playback of the brass octopus trial.",
        body,
        root + "/front.jpg",
        active="model",
    )


def pages(doc):
    yield "knocker/index.html", knocker_page(doc)
    yield "controls/index.html", controls(doc)
    method = Template((HERE / "method.html").read_text()).substitute(
        arrow=icon("arrow"),
        more=icon("more"),
        download=icon("download"),
        **{k: escape(doc[k]) for k in ("player", "server")},
    )
    yield (
        "method/index.html",
        shell(
            "method",
            "Method",
            "How MatterBench compares native editable Virtual Matter builds and measures play.",
            method,
        ),
    )
    yield (
        "404.html",
        shell(
            "404",
            "Page unavailable",
            "The requested page is unavailable.",
            f'<section class="section-title narrow empty"><p class="kicker">404</p><h1>This page is unavailable</h1><p>Explore the current benchmark and the recorded trials.</p><a class="primary" href="/">View comparisons {icon("arrow")}</a></section>',
        ),
    )
