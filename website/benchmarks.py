"""Static, filterable benchmark pages. Never run creator code in the publishing process."""

from collections import defaultdict
from html import escape as esc
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
API = runpy.run_path(str(HERE.parent / "phase2/families.py"))
ROOT = "/phase2/benchmarks/"
GITHUB = "https://github.com/AtomontageInc/matterbench/blob/research/phase-2-protocol/"
SETUP = {
    "objects-01": "Object pilot",
    "original-03": "Original 03",
    "indexed-v1": "Indexed v1",
    "settled-v1": "Settled control v1",
}
FILTERS = [
    ("model_id", "Model"),
    ("harness_id", "Harness"),
    ("max_context_tokens", "Context limit"),
    ("scaffold_mode", "Starting code"),
    ("environment", "Environment"),
    ("condition_id", "Setup"),
]
LAST = {
    "object": ("Object score", "All checks passed"),
    "iteration": ("Requests", "Earlier checks retained"),
    "scene": ("Requests", "Verified / due", "Guides opened"),
    "photo": ("Reference", "Render", "Match"),
    "changes": ("Applied", "Unchanged", "Failed"),
}


def label(value):
    if value is None:
        return "Unrecorded"
    if isinstance(value, int):
        return f"{value:,}"
    return esc(SETUP.get(value, value))


def nav(path):
    tabs = []
    for key in API["FAMILIES"]:
        url = ROOT + key + "/"
        current = ' aria-current="page"' if path == url else ""
        tabs.append(f'<a href="{url}"{current}>[[families.{key}_name]]</a>')
    return '<nav class="benchmark-tabs wrap" aria-label="Benchmarks">' + "".join(tabs) + "</nav>"


def controls(trials):
    fields = []
    for k, title in FILTERS:
        values = {row[k] for row in trials}
        if k == "scaffold_mode":
            values.update(API["STARTS"])
        if k == "max_context_tokens":
            values.update(API["WINDOWS"])
        if k == "harness_id":
            values.update(API["HARNESS"])
        options = ['<option value="">All</option>']
        for val in sorted(values, key=lambda v: (v is None, v)):
            n = sum(r[k] == val for r in trials)
            token = "unknown" if val is None else str(val)
            options.append(f'<option value="{esc(token)}">{label(val)} ({n})</option>')
        fields.append(f'<label>{title}<select data-dimension="{k}">{"".join(options)}</select></label>')
    return (
        '<div class="bench-controls" role="group" aria-label="Filter trials">'
        + "".join(fields)
        + '<button type="button" data-clear>Clear filters</button></div>'
    )


def ratio(row):
    return f"{row['earned']}/{row['possible']}" if row["possible"] else "Unavailable"


def image_ref(path, text):
    if not path:
        return "Unavailable"
    return f'<a href="{esc(path)}"><img loading="lazy" src="{esc(path)}" alt="{esc(text)}" width="160"></a>'


def trial_table(key, trials):
    names = (
        "Trial · evidence",
        "Model",
        "Harness",
        "Context cap",
        "Output cap",
        "Starting code",
        "Objects",
        "Source bytes",
        *LAST[key],
    )
    lines = []
    for r in trials:
        id_ = esc(r["trial_id"])
        partial = progress_label(r)
        title = esc(r["title"])
        attrs = [
            f'<a href="{esc(r["url"])}">{title}</a><small>{esc(r["comparison"].upper())} · {esc(r["task"])}{partial}</small>'
            f'<small>{esc(r["environment"])} · {label(r["condition_id"])}</small><a class="record" href="{esc(r["record"])}">Record</a>',
            label(r["model_id"]),
            label(r["harness_id"]),
            label(r["max_context_tokens"]),
            label(r["max_output_tokens"]),
            label(r["scaffold_mode"]),
            label(r["object_count"]),
            label(r["source_bytes"]),
        ]
        if key == "scene":
            attrs += [
                str(r["turn"]),
                ratio(r),
                str(r["skill_reads"]) if r["skill_available"] else "No index",
            ]
        elif key == "object":
            attrs += [ratio(r), "Yes" if r["earned"] == r["possible"] and r["possible"] else "No"]
        elif key == "iteration":
            attrs += [str(r["turn"]), ratio(r)]
        elif key == "photo":
            attrs += [
                image_ref(r["photo"], "Input photo"),
                image_ref(r["render"], "Rendered object"),
                ratio(r),
            ]
        else:
            attrs += [str(r[k]) for k in ("applied", "unchanged", "failed")]
        lines.append(
            f'<tr data-trial="{id_}"><th scope="row">{attrs[0]}</th>'
            + "".join(f"<td>{value}</td>" for value in attrs[1:])
            + "</tr>"
        )
    return (
        '<div class="bench-scroll" role="region" aria-label="Trial results" tabindex="0">'
        '<table class="bench-table"><thead><tr>'
        + "".join(f'<th scope="col">{s}</th>' for s in names)
        + "</tr></thead><tbody>"
        + "".join(lines)
        + "</tbody></table></div>"
    )


def rows(trials, axis=None, measure="Checks passed"):
    groups = defaultdict(list)
    for r in trials:
        # Keep distinct tasks, environments and documentation conditions apart.
        if axis and (not r["complete"] or r[axis] is None or not r["possible"]):
            continue
        if not axis:
            code = r["comparison"].upper()
            title = code + " · " + r["title"].removesuffix(" · " + code)
            detail = r["environment"] + " · " + r["scaffold_mode"] + progress_label(r)
            group = (title, detail, r["trial_id"])
        else:
            group = tuple(
                r[k]
                for k in dict.fromkeys(
                    (
                        axis,
                        "task",
                        "environment",
                        "condition_id",
                        "model_id",
                        "harness_id",
                        "max_context_tokens",
                        "scaffold_mode",
                    )
                )
            )
        groups[group].append(r)
    if not groups:
        return ""
    html = []
    ordered = sorted(groups.items(), key=lambda g: (g[0][0], str(g[0]))) if axis else groups.items()
    for group, items in ordered:
        r = items[0]
        if axis:
            title = label(group[0])
            if axis == "max_context_tokens":
                title = label(r["model_id"]) + " · " + title
            extra = [
                label(r[k])
                for k in (
                    "task",
                    "environment",
                    "condition_id",
                    "model_id",
                    "harness_id",
                    "max_context_tokens",
                    "scaffold_mode",
                )
                if k != axis and not (k == "model_id" and axis == "max_context_tokens") and r[k] is not None
            ]
            detail = " · ".join(extra)
        else:
            title, detail = map(esc, group[:2])
        ids = " ".join(x["trial_id"] for x in items)
        a, b = (sum(x[k] for x in items) for k in ("earned", "possible"))
        percent = f"{100 * a / b:.1f}".removesuffix(".0") if b else "—"
        tone = "amber" if r["environment"] == "Three.js" else "green"
        bar = f'<progress aria-label="{title} · {measure}" value="{a}" max="{b}"></progress>' if b else ""
        html.append(
            f'<div class="bench-bar {tone}" data-items="{esc(ids)}"><div><b>{title}</b><small>{detail}</small></div>'
            f'{bar or "<span></span>"}<div class="rate"><strong>{percent}{"%" if b else ""}</strong><small>{str(a) + "/" + str(b) if b else "No prior pass"} · n={len(items)}</small></div></div>'
        )
    return "".join(html)


def plot(trials, name, axis, metric, blank):
    bars = rows(trials, axis, metric)
    return (
        f'<section class="bench-chart" data-chart><h3>{esc(metric)} by {esc(name)}</h3>'
        '<p class="scale"><span>0%</span><span>50%</span><span>100%</span></p>'
        + bars
        + f'<p class="bench-empty" data-none{" hidden" if bars else ""}>{esc(blank)}</p></section>'
    )


def elo(key, info, trials):
    ratings = [r for r in info["ratings"] if r["family"] == key]
    comparisons = [c for c in info["ballots"] if c["family"] == key]
    excluded = info["excluded"].get(key, 0)
    count = sum(x["votes"] for x in ratings) // 2
    table, bars = [], []
    maximum = max([1600] + [r["rating"] for r in ratings])
    for r in ratings:
        title = esc(r["title"])
        pool = esc(r["comparison"].upper())
        table.append(
            f'<tr><th scope="row">{pool} · {title}</th><td>{r["rating"]}</td><td>{r["votes"]}</td></tr>'
        )
        bars.append(
            f'<div class="bench-bar"><b>{pool} · {title}</b><progress aria-label="{title} Elo" value="{r["rating"]}" max="{maximum}"></progress><span>{r["rating"]} · n={r["votes"]}</span></div>'
        )
    empty = (
        ""
        if ratings
        else '<p class="bench-empty">No eligible votes. Ratings begin after the first consistent decision.</p>'
    )
    review = ""
    if comparisons:
        options = "".join(
            f'<option value="{esc(m["comparison"])}">{esc(m["task"])} · {esc(m["comparison"].upper())}</option>'
            for m in comparisons
        )
        review = f"""<details class="vote-panel" data-review><summary>Compare two unlabeled views</summary>
        <p>Which view has better visual composition and atmosphere? Judge the two images in both orders. The artwork can reveal its origin.</p>
        <div class="vote-form"><label>Comparison<select data-match>{options}</select></label>
        <label>Reviewer code<input autocomplete="off" placeholder="Use a pseudonym" data-judge maxlength="48"></label>
        <button type="button" data-begin>Start review</button></div><p role="status" data-step-note></p>
        <div data-election hidden><div class="vote-shots"></div><div class="vote-actions">
        <button type="button" data-choice="A">Prefer A</button><button type="button" data-choice="B">Prefer B</button>
        <button type="button" data-choice="tie">Tie</button><button type="button" data-choice="uncertain">Unsure</button></div></div>
        <a data-save hidden download="matterbench-vote.json">Download review</a>
        <p class="sub">The file stays on this device. A reviewer’s identity, independence and unique submission need separate verification before inclusion.</p></details>"""
    return f'''<section class="block" id="preference"><div class="row heading"><h2>Preference Elo by creation</h2>
      <span class="label">{count} eligible · {excluded} excluded</span></div>
      <p>Each comparison has its own rating pool. A reviewer sees both orders. Agreement counts once, a tie scores ½, and inconsistent or uncertain answers are excluded.</p>
      <div class="bench-duo"><div><h3>Elo by matched trial</h3>{"".join(bars)}{empty}</div>
      <table><thead><tr><th scope="col">Comparison · creation</th><th scope="col">Elo</th><th scope="col">Votes</th></tr></thead><tbody>{"".join(table)}</tbody></table></div>
      <p class="sub">Start 1,500 · K = 24 · <a href="{GITHUB}METHODOLOGY.md">Rating method</a> · <a href="{GITHUB}phase2/family-votes.json">Reviewed votes</a>. Trial filters leave these pools intact.</p>{review}</section>'''


GUIDES = {
    "index": "Guide index",
    "lua-authoring/01": "Script and file rules",
    "lua-authoring/02": "Client and server",
    "lua-authoring/03": "Remote procedure calls",
    "lua-authoring/04": "Scenes and objects",
    "lua-authoring/05": "Voxel editing API",
    "lua-authoring/06": "Input and client prediction",
    "lua-authoring/07": "Physics and rigid bodies",
    "lua-authoring/08": "Timing and diagnostics",
    "lua-authoring/09": "Windows and widgets",
    "lua-authoring/10": "Common engine issues",
    "lua-authoring/12": "Generated sound cleanup",
    "run-and-debug/01": "Run a Lua check",
    "run-and-debug/02": "Errors and logs",
    "run-and-debug/06": "Screenshots",
    "world-files/02": "Project push",
    "world-files/03": "Fetch and conflicts",
    "assets/05": "Real-world scale",
}


def guide_use(info, words):
    """Show individual receipts only to the extent recorded for a published request."""
    rows = []
    for row in info["scene_requests"]:
        if not row["skill_available"]:
            continue
        events = []
        for event in row["guide_log"]:
            topic = event["topic"]
            name = GUIDES.get(topic, "Unknown topic")
            status = "" if event["received"] else "<strong>Failed · </strong>"
            code = f" <code>{esc(topic)}</code>" if topic and topic != "index" else ""
            events.append(
                f"<li><span>{event['elapsed_s']:.2f} s</span> <div>{status}{esc(name)}{code}</div></li>"
            )
        observations = "<ul>" + "".join(events) + "</ul>" if events else '<p class="sub">No lookup</p>'
        title = f"{row['comparison'].upper()} · Request {row['turn']}"
        record = row["record"]
        activity = record.removesuffix("result.json") + "activity.csv"
        anchor = f"guide-{row['comparison']}-{row['turn']}"
        rows.append(f"""<div class="guide-row" data-guide-id="{esc(row["trial_id"])}" id="{esc(anchor)}">
        <div><a href="{esc(row["url"])}">{esc(title)}</a>
        <span class="sub">{esc(row["title"])}</span></div>{observations}
        <div class="links"><a href="{esc(record)}">Record</a><a href="{esc(activity)}">Activity CSV</a></div>
        </div>""")
    if not rows:
        return ""
    return f"""<section class="block" id="guide-use" data-guide-use>
    <h2>{words.html("families.lookup_heading")}</h2><p>{words.html("families.lookup_intro")}</p>
    {"".join(rows)}
    <p class="sub">{words.html("families.lookup_limits")}</p>
    </section>"""


def documentation(info, words):
    groups = []
    by_id = {row["trial_id"]: row for row in info["trials"]}

    def cell(title, trial_id):
        row = by_id.get(trial_id)
        code = trial_id.split("-")[0].upper()
        name = f"<h4>{esc(title)} · {esc(code)}</h4>"
        if not row:
            return f'<div>{name}<p class="sub">No published result</p></div>'
        read = ""
        if row["skill_available"]:
            read = f" · {row['skill_reads']} successful lookups"
            if row["lookup_errors"]:
                read += f" · {row['lookup_errors']} failed"
        flags = [f"{row[k]} {k}" for k in ("partial", "failed", "unverified") if row[k]]
        status = " · " + " · ".join(flags) if flags else ""
        return f'''<div>{name}
        <div data-doc-id="{esc(trial_id)}"><a href="{esc(row["url"])}">{row["verified"]}/{row["applicable"]} verified{status}</a>
        <p class="sub">Touch {esc(row["touch"])} · construction {esc(row["construction"])}{read}</p></div>
        <p class="sub" hidden>Hidden by filters</p></div>'''

    for g in info["documentation"]:
        diff = g["indexed_minus_control_checks"]
        if diff is None:
            label = ""
        else:
            gap = g["gap_between_starts_seconds"]
            first = esc(g["first"].split("-")[0].upper())
            label = f"{diff:+d} verified checks with the index · {first} started first · {gap / 3600:.2f} h between starts"
            if diff == 0:
                label = f"Same number verified · {first} started first · {gap / 3600:.2f} h between starts"
        groups.append(f"""<article data-documentation>
            <h3>{esc(g["task"])}</h3>
            <div class="doc-brief">{cell("Indexed guides", g["indexed"])}{cell("Original guides", g["control"])}</div>
            <p class="sub" data-doc-diff>{label}</p>
        </article>""")
    return f'''<section class="block documentation" id="documentation" data-doc-panel>
    <h2>{words.html("families.doc_heading")}</h2><p>{words.html("families.doc_method")}</p>
    {"".join(groups)}
    <p class="sub">{words.html("families.doc_limits")} <a href="{GITHUB}phase2/indexed/DESIGN.md">Study design</a></p>
    </section>'''


def schedule(report, words):
    """Count both environments in every slot. No scores or forecasts."""
    x = report["scene_progress"]
    title = words.html("families.schedule", saved=x["published_requests"], planned=x["planned_requests"])
    note = words.html(
        "families.schedule_detail", at_end=x["at_final_request"], worlds=x["planned_creations"]
    )
    cards = []
    for group in x["comparisons"]:
        s = group["slot"]
        name = f"{s.upper()} · {esc(group['task'])}"
        if group["published_requests"]:
            name = f'<a href="/phase2/results/{s}/">{name}</a>'
        total = group["planned_requests"]
        saved = group["published_requests"]
        text = f"{saved} / {total}"
        detail = label(group["condition_id"])
        if total > 2 and saved:
            latest = saved // 2
            link = words.html("families.town_step", latest=latest, total=total // 2)
            detail += f' · <a href="/phase2/results/{s}/#stage-{latest}" data-town-step="{s}">{link}</a>'
        cards.append(f"""<li><div>{name}<b>{text}</b></div>
        <span class="sub">{detail}</span>
        <progress value="{saved}" max="{total}" aria-label="{s.upper()} published requests">{text}</progress></li>""")
    return f"""<details class="schedule" id="progress" data-schedule><summary>{title}</summary>
    <p>{note}</p><ul>{"".join(cards)}</ul></details>"""


def coverage_details(key, info):
    """Report available settings across the family, independent of filters or scores."""
    groups = [g for g in info["configuration_coverage"] if g["family"] == key]
    if not groups:
        return ""
    records = {t["trial_id"]: t for t in info["trials"] if t["family"] == key}
    items = []
    for group in groups:
        model = group["model_id"]
        other = defaultdict(int)
        for tid in group["unmatched"]:
            row = records[tid]
            other[row["harness_id"], row["max_context_tokens"]] += 1
        recorded = []
        for (harness, window), count in sorted(other.items(), key=lambda x: str(x[0])):
            context = "context limit unrecorded" if window is None else f"{window:,} tokens"
            noun = "trial" if count == 1 else "trials"
            name = {
                "codex": "Codex",
                "claude-code": "Claude Code",
                "raw-python-baseline": "the Python baseline",
                "deepseek-harness": "DeepSeek harness",
            }.get(harness, harness)
            recorded.append(f"{count} {noun} with {esc(name)} ({context})")
        note = " Outside this plan, the results include " + " and ".join(recorded) + "." if recorded else ""
        final = ""
        if group["observed"] > group["completed"]:
            final = f" Trials reached the last request in {group['completed']} of those settings."
        items.append(
            f"<li><strong>{esc(model)}</strong> · {group['observed']} of {group['requested']} planned settings tested.{final}{note}</li>"
        )
    return f"""<details class="config-coverage"><summary>Which settings have been tested?</summary>
    <p>The plan combines four harnesses (pi, Claude Code, DeepSeek harness and a Python baseline), three context limits (32,768, 65,536 and 131,072 tokens) and two starts (empty or scaffold). Counts include all trials on this tab. Each setting counts once.</p>
    <ul>{"".join(items)}</ul>
    <p>Find the matching trial IDs and gaps in <code>configuration_coverage</code> in the <a href="{ROOT}data.json" download>trial data</a>. Untested settings have no score.</p></details>"""


def build(key, info, words, page):
    trials = [r for r in info["trials"] if r["family"] == key]
    name = words.plain(f"families.{key}_name")
    metric = words.plain(f"families.{key}_metric")
    purpose = words.plain(f"families.{key}_purpose")
    desc = "".join(
        f"<div><dt>{t}</dt><dd>{words.html(f'families.{key}_{k}')}</dd></div>"
        for t, k in (("Measure", "measure"), ("Test", "method"), ("Use", "decision"))
    )
    empty = "No matching trials." if trials else "No scored trials have been recorded for this benchmark."
    available = len([r for r in trials if r["complete"]])
    axes = "".join(
        plot(trials, t, k, metric, f"No completed trials with recorded {t} in this selection.")
        for k, t in (
            ("model_id", "model"),
            ("harness_id", "harness"),
            ("max_context_tokens", "model and context limit (tokens)"),
            ("object_count", "requested object count"),
            ("source_bytes", "submitted source size (bytes)"),
        )
    )
    starts = "".join(
        plot(
            [r for r in trials if r["scaffold_mode"] == mode],
            mode,
            "scaffold_mode",
            metric,
            f"No completed {mode} trials in this selection.",
        )
        for mode in API["STARTS"]
    )
    extra = ""
    if key == "scene":
        extra = """<p class="sub">The Lighthouse and Fishing Village each use one request. Evolving World has an initial build and nine changes. Each world counts once. The starting files differ by environment, so their effect cannot be isolated here.</p>"""
    elif trials:
        extra = f"""<p class="sub">The <a href="{GITHUB}phase2/objects/PROTOCOL.md">object pilot</a> uses a common Three.js player. Each model response supplies an editable list of parts. The model reports its token limits. The experiment sets no separate token caps. These small samples cannot establish a model or scaffold advantage.</p>"""
        if key == "iteration":
            extra += "<p>Both sequences stopped after unreadable output. Three later requests could not run. One sequence reached an edit with one prior pass. The other had no prior pass to assess.</p>"
    source = {"trials": trials, "ballots": [r for r in info["ballots"] if r["family"] == key]}
    payload = esc(json.dumps(source, ensure_ascii=False, separators=(",", ":")))
    body = f'''<div class="bench-view" data-benchmark="{key}" data-report="{payload}">
    <section class="intro"><p class="eyebrow">Benchmark {API["FAMILIES"].index(key) + 1:02d} / 05</p>
    <h1>{esc(name)}</h1><p class="lede">{esc(purpose)}</p><dl class="bench-intent">{desc}</dl></section>
    {schedule(info, words) if key == "scene" else ""}
    {controls(trials)}
    <div class="row bench-info"><p aria-live="polite" data-count>{len(trials)} trials · {available} complete</p>
    <a href="{ROOT}data.json" download>Download trial data</a><a href="{GITHUB}phase2/FAMILIES.md">Definitions</a></div>
    {plot(trials, "trial", None, metric, empty)}
    <section class="bench-data"><h2>{esc(name)} by model and harness</h2>
    {trial_table(key, trials)}<p data-empty class="bench-empty"{" hidden" if trials else ""}>{empty}</p>
    <p class="sub">One trial is one creation. A comparison matches two trials on a brief. Unrecorded limits and object counts remain unknown. Source size excludes dependency and build output.</p>{extra}</section>
    {coverage_details(key, info)}
    {documentation(info, words) if key == "scene" else ""}
    {guide_use(info, words) if key == "scene" else ""}
    <section class="block"><h2>Scores by model, harness and task size</h2><p>Only completed trials with a recorded value enter each chart. Each bar reports the checks passed and the number of trials (n) for that task, environment and setup.</p>
    <div class="bench-duo">{axes}</div><h2 class="start-title">Coldstart and scaffold by environment</h2><div class="bench-duo">{starts}</div></section>
    {elo(key, info, trials)}'''
    if key == "scene":
        body += """<section class="block"><h2>Calibration and excluded trials</h2><p>Separate rules apply to the calibration, earlier towns and authored controls.</p>
        <div class="links"><a href="/phase2/calibration/">Lighthouse calibration</a><a href="/phase2/results/e01/">Town E01 · keyboard</a><a href="/phase2/results/e02/">Town E02 · touch</a>
        <a href="/archive.html#tasks">Underground Railway and Cooperative Treasure Island · archive</a></div></section>"""
    doc = page(ROOT + key + "/", name, purpose, body + "</div>")
    return doc.replace("</head>", '<script defer src="/phase2/benchmarks/filters.js"></script></head>')


def render(words, page):
    report = API["data"]()
    pages = {}
    for key in API["FAMILIES"]:
        pages[f"phase2/benchmarks/{key}/index.html"] = build(key, report, words, page)
    for row in report["trials"]:
        if row["condition_id"] == "objects-01":
            doc = object_page(row, words, page)
            pages[row["url"][1:] + "index.html"] = doc
    return pages, (json.dumps(report, indent=2, ensure_ascii=False) + "\n").encode()


def progress_label(r):
    if r["complete"]:
        return "" if r.get("valid", True) else " · Unreadable output"
    if r.get("valid") is False:
        return " · Stopped early"
    return " · In progress"


def object_files():
    import hashlib
    import re

    base = HERE.parent / "phase2/objects"
    for line in (base / "sha256.txt").read_text().splitlines():
        sha, path = line.split("  ", 1)
        if not re.fullmatch(
            r"reference\.jpg|inputs\.json|PROTOCOL\.md|results/(?:object|photo|changes|iteration)-[12]/(?:summary\.json|[123]/(?:(?:checked|receipt|controls|geometry|silhouette)\.json|(?:source|prompt)\.txt|(?:render|desktop|portrait|landscape)\.jpg))",
            path,
        ):
            raise ValueError("Unregistered pilot file")
        file = base / path
        if file.resolve() != file or file.stat().st_size > 1000000:
            raise ValueError(path)
        payload = file.read_bytes()
        if hashlib.sha256(payload).hexdigest() != sha:
            raise ValueError(path)
        yield "phase2/objects/" + path, payload
    yield "phase2/objects/sha256.txt", (base / "sha256.txt").read_bytes()


def object_page(row, words, page):
    family = row["family"]
    url = row["url"]
    if url != f"/phase2/objects/results/{row['trial_id']}/" or row["record"] != url + "summary.json":
        raise ValueError(url)
    summary = API["read"](HERE.parent / row["record"][1:])
    if any(summary[k] != v for k, v in row.items()):
        raise ValueError("Trial index disagrees with evidence")
    name = words.html(f"families.{family}_name")
    description = row["review"]
    cover = None
    header = f'''<section class="intro"><p class="eyebrow"><a href="{ROOT}{family}/">{name}</a> / Controlled pilot</p>
        <h1>{esc(row["title"])}</h1><p class="lede">{esc(description)}</p>
        <div class="meta"><span>{label(row["model_id"])}</span><span>{label(row["harness_version"])}</span>
        <span>{label(row["scaffold_mode"])}</span><span>{row["turn"]} of {row["planned"]} requests run</span></div></section>'''
    body = []
    for req in summary["history"]:
        turn = req["turn"]
        prefix = url + str(turn) + "/"

        def link(path, caption):
            return f'<a href="{prefix}{path}">{caption}</a>'

        def frame(path, caption):
            return f'<figure><a href="{path}"><img src="{path}" alt="{esc(caption)}" width="640"></a><figcaption>{esc(caption)}</figcaption></figure>'

        links = [
            link("prompt.txt", "Full request"),
            link("source.txt", "Raw response"),
            link("receipt.json", "Run record"),
            link("checked.json", "Checks"),
        ]
        shots = []
        if family == "photo":
            shots.append(frame(row["photo"], "Input photograph · Michael Malak, public domain"))
        if req["valid"]:
            cover = prefix + "render.jpg"
            shots.append(frame(cover, "Measured view in the shared player"))
            links.extend(
                [
                    link("geometry.json", "Parts and rays"),
                    link("controls.json", "Control traces"),
                    link("desktop.jpg", "Desktop"),
                    link("portrait.jpg", "Portrait"),
                    link("landscape.jpg", "Landscape"),
                ]
            )
            if family == "photo":
                links.append(link("silhouette.json", "Outline measurements"))
        checks = []
        for k, v in req["checks"].items():
            decision = "Pass" if v is True else "Miss" if v is False else esc(v.capitalize())
            checks.append(f"<li><span>{esc(k.capitalize())}</span><b>{decision}</b></li>")
        if not checks:
            checks.append(
                "<li>The player could not parse the part list. No render, input test or geometry observation was possible.</li>"
            )
        if req["previous"]:
            checks.append(f"<li>Earlier features retained<b>{req['retained']}/{req['previous']}</b></li>")
        prompt = HERE.parent / prefix[1:] / "prompt.txt"
        brief = esc(prompt.read_text().split("\n\n", 1)[0])
        body.append(f'''<section class="block shot-trial" data-request="{turn}">
        <h2>Request {turn} · {req["verified"]}/{req["applicable"]} checks passed</h2>
        <p>{brief}</p><div class="shot-grid">{"".join(shots)}</div>
        <ul class="shot-list">{"".join(checks)}</ul>
        <p class="sub">{req["source_bytes"]} bytes of source · {req["output_tokens"]} output tokens · {req["duration_s"]:.2f} seconds</p>
        <div class="links">{"".join(links)}</div></section>''')
    if summary["unrun"]:
        remaining = ", ".join(str(t) for t in summary["unrun"])
        body.append(f"<p>Requests left unrun ({remaining}) required an earlier, readable construction.</p>")
    notes = f'''<section class="block"><h2>How to read this trial</h2>
        <p>The model supplied the part list. The shared Three.js player supplied controls and lighting. For readable responses, the evaluator tried walking, turning, overview and reset on desktop and in two emulated phone layouts. No physical phone was used.</p>
        <div class="links"><a href="{esc(row["record"])}">Trial record</a><a href="{GITHUB}phase2/objects/PROTOCOL.md">Pilot protocol</a><a href="/phase2/objects/sha256.txt">Checksums</a><a href="{ROOT}{family}/">All trials in this benchmark</a></div></section>'''
    return page(
        url,
        row["title"],
        description,
        '<div class="bench-view">' + header + "".join(body) + notes + "</div>",
        cover or row.get("photo") or "/mark.svg",
    )
