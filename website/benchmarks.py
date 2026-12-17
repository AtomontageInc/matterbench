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
SETUP = {"original-03": "Original 03", "indexed-v1": "Indexed v1", "settled-v1": "Settled control v1"}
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
        partial = "" if r["complete"] else " · In progress"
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
            detail = r["environment"] + (" · In progress" if not r["complete"] else "")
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
            f'{bar}<div class="rate"><strong>{percent}{"%" if b else ""}</strong><small>{a}/{b} · n={len(items)}</small></div></div>'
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
    source = {"trials": trials, "ballots": [r for r in info["ballots"] if r["family"] == key]}
    payload = esc(json.dumps(source, ensure_ascii=False, separators=(",", ":")))
    body = f'''<div class="bench-view" data-benchmark="{key}" data-report="{payload}">
    <section class="intro"><p class="eyebrow">Benchmark {API["FAMILIES"].index(key) + 1:02d} / 05</p>
    <h1>{esc(name)}</h1><p class="lede">{esc(purpose)}</p><dl class="bench-intent">{desc}</dl></section>
    {controls(trials)}
    <div class="row bench-info"><p aria-live="polite" data-count>{len(trials)} trials · {available} complete</p>
    <a href="{ROOT}data.json" download>Download trial data</a><a href="{GITHUB}phase2/FAMILIES.md">Definitions</a></div>
    {plot(trials, "trial", None, metric, empty)}
    <section class="bench-data"><h2>{esc(name)} by model and harness</h2>
    {trial_table(key, trials)}<p data-empty class="bench-empty"{" hidden" if trials else ""}>{empty}</p>
    <p class="sub">One trial is one creation. A comparison matches two trials on a brief. Unrecorded limits and object counts remain unknown. Source size excludes dependency and build output.</p>{extra}</section>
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
    return pages, (json.dumps(report, indent=2, ensure_ascii=False) + "\n").encode()
