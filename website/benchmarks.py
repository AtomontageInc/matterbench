"""Static, filterable benchmark pages. Never run creator code in the publishing process.

Follows website/GUIDELINES.md: every number states its unit and denominator,
discrete check tokens replace percentage bars, and every changed function has a
PURPOSE comment.
"""

from collections import defaultdict
from html import escape as esc
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
API = runpy.run_path(str(HERE.parent / "phase2/families.py"))
ROOT = "/phase2/benchmarks/"
SLUGS = {
    "object": "small-object-benchmark",
    "iteration": "iterated-small-object",
    "scene": "iterated-scene",
    "photo": "photo-matching",
    "changes": "diff-instruction-following",
}
PLACEHOLDER_MODELS = ("gpt-6.3-astra", "claude-opus", "claude-sonnet-5", "deepseek", "qwen")


def family_url(key):
    return ROOT + SLUGS[key] + "/"


# PURPOSE: show context windows in k tokens (32k, 64k, 128k) as readers name them.
def context_label(value):
    if value is None:
        return "Unrecorded"
    if isinstance(value, int):
        if value >= 1024 and value % 1024 == 0:
            return f"{value // 1024}k tokens"
        return f"{value:,} tokens"
    return esc(SETUP.get(value, value))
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
    "object": ("Checks passed", "All checks passed"),
    "iteration": ("Requests", "Earlier checks retained"),
    "scene": ("Requests", "Checks passed of checks due", "Guides opened"),
    "photo": ("Reference", "Render", "Match"),
    "changes": ("Applied", "Unchanged", "Failed"),
}


def label(value):
    if value is None:
        return "Unrecorded"
    if isinstance(value, int):
        return f"{value:,}"
    return esc(SETUP.get(value, value))


# PURPOSE: rows 2 and 3 of the three-row navigation: benchmark pages, then
# ranking categories. Row 1 (3D worlds, showcase, tasks, protocol, archive)
# lives in pages.py.
def nav(path):
    tabs = []
    for key in API["FAMILIES"]:
        url = family_url(key)
        current = ' aria-current="page"' if path == url else ""
        tabs.append(f'<a href="{url}"{current}>[[families.{key}_name]]</a>')
    rank = (
        '<nav class="benchmark-tabs ranking-tabs wrap" aria-label="[[navigation.rankings]]">'
        '<a href="/phase2/rankings/#model">Model ranking</a>'
        '<a href="/phase2/rankings/#harness">Harness ranking</a>'
        '<a href="/phase2/rankings/#combined">Harness and model ranking</a></nav>'
    )
    return '<nav class="benchmark-tabs wrap" aria-label="Benchmarks">' + "".join(tabs) + "</nav>" + rank


# PURPOSE: build one filter per recorded field. A dropdown lists only values
# that occur in the recorded trials, each with its trial count; a zero-count
# option would be meaningless.
def controls(trials):
    fields = []
    titles = {
        "model_id": "Model",
        "harness_id": "Harness",
        "max_context_tokens": "Context window",
        "scaffold_mode": "Starting code",
        "environment": "Environment",
        "condition_id": "Setup",
    }
    for k, title in FILTERS:
        counts = defaultdict(int)
        for row in trials:
            counts[row[k]] += 1
        values = sorted(counts, key=lambda v: (v is None, v))
        options = []
        for val in values:
            n = counts[val]
            if k == "max_context_tokens":
                shown = context_label(val)
            else:
                shown = label(val)
            token = "unknown" if val is None else str(val)
            options.append(
                f'<option value="{esc(token)}">{shown} ({n} {"trial" if n == 1 else "trials"})</option>'
            )
        fields.append(
            f'<label>{titles[k]}<select data-dimension="{k}">'
            f'<option value="all">All {titles[k].lower()} values</option>'
            + "".join(options)
            + "</select></label>"
        )
    return (
        '<div class="bench-controls" role="group" aria-label="Filter trials">'
        + "".join(fields)
        + '<button type="button" data-clear>Clear filters</button></div>'
    )


# PURPOSE: format one trial score as "N of M checks" so no table cell shows a
# bare ratio or percentage.
def ratio(row):
    return f"{row['earned']} of {row['possible']} checks" if row["possible"] else "Unavailable"


def image_ref(path, text):
    if not path:
        return "Unavailable"
    return f'<a href="{esc(path)}"><img loading="lazy" src="{esc(path)}" alt="{esc(text)}" width="160"></a>'


# PURPOSE: render the filterable trial table with unit-bearing headers and values.
def trial_table(key, trials):
    names = (
        "Model run (trial) · evidence",
        "Model",
        "Harness",
        "Context window",
        "Max output tokens",
        "Starting code",
        "Object count",
        "Submitted source size (bytes)",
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
            context_label(r["max_context_tokens"]),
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


# PURPOSE: group recorded trials into chart rows and render one discrete square
# per counted check so no unitless percentage appears.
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
        tone = "amber" if r["environment"] == "Three.js" else "green"
        # PURPOSE: show one discrete square per counted item (check) so a ratio
        # such as 6/6 never appears as a unitless 100%. Filled = passed, empty = missed.
        tokens = "".join(
            f'<span class="unit-token {"on" if i < a else "off"}" data-unit-token="item" aria-hidden="true"></span>'
            for i in range(b)
        )
        n = len(items)
        noun = "trial" if n == 1 else "trials"
        detail_text = (
            f'<strong>{a} of {b} {esc(measure.lower())}</strong><small>{esc(measure)} · {n} {noun}</small>'
            if b
            else '<strong>No prior pass</strong><small>0 counted items</small>'
        )
        html.append(
            f'<div class="bench-bar {tone}" data-items="{esc(ids)}"><div><b>{title}</b><small>{detail}</small></div>'
            f'<div class="unit-tokens" aria-label="{a} of {b} {esc(measure.lower())}">{tokens}</div>'
            f'<div class="rate">{detail_text}</div></div>'
        )
    return "".join(html)


# PURPOSE: wrap one chart with its heading, unit legend and empty-state note.
def plot(trials, name, axis, metric, blank):
    bars = rows(trials, axis, metric)
    return (
        f'<section class="bench-chart" data-chart><h3>{esc(metric)} by {esc(name)}</h3>'
        f'<p class="scale"><span>Each square = 1 check (one pass/fail test of a stated requirement) for “{esc(metric)}”; filled = passed</span></p>'
        + bars
        + f'<p class="bench-empty" data-none{" hidden" if bars else ""}>{esc(blank)}</p></section>'
    )


# PURPOSE: render the visual preference Elo section; ratings stay empty until
# eligible votes are recorded.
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
            f'<div class="bench-bar"><b>{pool} · {title}</b><progress aria-label="{title} Elo" value="{r["rating"]}" max="{maximum}"></progress><span>{r["rating"]} Elo · {r["votes"]} votes</span></div>'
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
    return f'''<section class="block" id="preference"><div class="row heading"><h2>Visual preference Elo by matched pair of builds (placeholder)</h2>
      <span class="label">{count} eligible · {excluded} excluded</span></div>
      <p>Each comparison has its own rating pool. A reviewer sees both orders. Agreement counts once, a tie scores ½, and inconsistent or uncertain answers are excluded.</p>
      <div class="bench-duo"><div><h3>Elo by matched pair of builds</h3>{"".join(bars)}{empty}</div>
      <table><thead><tr><th scope="col">Comparison · creation</th><th scope="col">Elo</th><th scope="col">Votes</th></tr></thead><tbody>{"".join(table)}</tbody></table></div>
      <p class="sub">Start 1,500 Elo · K = 24 Elo points per update · <a href="{GITHUB}METHODOLOGY.md">Rating method</a> · <a href="{GITHUB}phase2/family-votes.json">Reviewed votes</a>. Trial filters leave these pools intact.</p>{review}</section>'''


# PURPOSE: compare Virtual Matter trials with and without indexed guides.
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

    # PURPOSE: render one guide documentation cell with its verified check count
    # and denominator ("N of M checks verified").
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
        flags = [
            f"{row[k]} {k} {'check' if row[k] == 1 else 'checks'}"
            for k in ("partial", "failed", "unverified")
            if row[k]
        ]
        status = " · " + " · ".join(flags) if flags else ""
        return f'''<div>{name}
        <div data-doc-id="{esc(trial_id)}"><a href="{esc(row["url"])}">{row["verified"]} of {row["applicable"]} checks verified{status}</a>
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
        text = f"{saved} of {total} requests published"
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
    <p>The plan combines four harnesses (pi, Claude Code, DeepSeek harness and a Python baseline), three context windows (32k, 64k and 128k tokens) and two starts (empty or scaffold). Counts include all trials on this tab. Each setting counts once.</p>
    <ul>{"".join(items)}</ul>
    <p>Find the matching trial IDs and gaps in <code>configuration_coverage</code> in the <a href="{ROOT}data.json" download>trial data</a>. Untested settings have no score.</p></details>"""


# PURPOSE: build the exact model/size/harness/context rows for the Elo section;
# Elo and instruction-following values stay labeled placeholder.
def ranking_rows(trials):
    """Exact model, size, harness and max context; Elo and instruction following are placeholders."""
    rows, seen = [], set()
    for r in trials:
        key = (r["model_id"], r["harness_id"], r["max_context_tokens"])
        if key in seen:
            continue
        seen.add(key)
        context = context_label(r["max_context_tokens"])
        rows.append(
            (r["model_id"], "unrecorded", r["harness_id"], context, 1500, "placeholder")
        )
    for model in PLACEHOLDER_MODELS:
        for window in API["WINDOWS"]:
            key = (model, "placeholder", window)
            if key in seen or (model, "placeholder", window) in seen:
                continue
            rows.append(
                (model, "placeholder", "placeholder", context_label(window), 1500, "placeholder")
            )
    return rows


# PURPOSE: top-of-page linear Elo chart, table and A vs B list for one benchmark.
def ranking_section(trials):
    rows = ranking_rows(trials)
    bars, cells, pairs = [], [], []
    for model, size, harness, context, elo, follow in rows:
        label_text = f"{model} · size {size} · {harness} · max context {context}"
        pct = (elo - 1000) / 1000 * 100
        bars.append(
            f'<div class="elo-row"><b>{esc(label_text)}</b>'
            f'<div class="elo-track"><span class="elo-bar" style="width:{pct:.1f}%"></span></div>'
            f'<span class="elo-score">{elo:,} Elo <small>placeholder</small></span></div>'
        )
        cells.append(
            f'<tr><th scope="row">{esc(model)}</th><td>{esc(size)}</td><td>{esc(harness)}</td>'
            f'<td>{esc(context)}</td><td>{elo:,} Elo <small>placeholder</small></td><td>{esc(follow)}</td></tr>'
        )
    labels = [
        f"{model} · size {size} · {harness} · max context {context}"
        for model, size, harness, context, _elo, _follow in rows
    ]
    for i, a in enumerate(labels):
        for b in labels[i + 1 :]:
            pairs.append(f"<li>{esc(a)} vs {esc(b)} — placeholder</li>")
    return f'''<section class="block bench-elo" id="ranking" data-elo-chart="linear">
      <div class="row heading"><h2>Model and harness Elo ranking (placeholder)</h2><span class="label">placeholder</span></div>
      <p class="sub" data-elo-note>Linear Elo scale from 1,000 to 2,000 Elo. Bars show placeholder values (1,500 Elo) until pairwise votes are recorded. The Y label and table use exact recorded model names, harnesses and max context; the Size column shows the recorded model size when present and unrecorded/placeholder when the source data has no size field. Max context is shown separately as 32k, 64k and 128k tokens.</p>
      <div class="elo-axis"><span>1,000</span><span>1,250</span><span>1,500</span><span>1,750</span><span>2,000</span></div>
      {"".join(bars)}
      <div class="bench-scroll"><table class="elo-table"><thead><tr><th scope="col">Model</th><th scope="col">Size</th><th scope="col">Harness</th><th scope="col">Max context (tokens)</th><th scope="col">Elo score</th><th scope="col">Instruction following</th></tr></thead><tbody>{"".join(cells)}</tbody></table></div>
      <h3>Pairwise A vs B comparisons (placeholder)</h3><ul class="elo-pairs">{"".join(pairs)}</ul>
      </section>'''


def redirect_page(target, page):
    doc = page(
        target,
        "Moved",
        f"This benchmark moved to {target}.",
        f'<section class="intro"><p class="lede">This benchmark moved to <a href="{esc(target)}">{esc(target)}</a>.</p></section>',
    )
    return doc.replace(
        "</head>",
        f'<meta http-equiv="refresh" content="0; url={esc(target)}"><meta name="robots" content="noindex"></head>',
    )


# PURPOSE: render one benchmark page from recorded trials, with concrete copy
# fields, discrete check tokens, filters, trial table and ranking section.
def build(key, info, words, page):
    trials = [r for r in info["trials"] if r["family"] == key]
    name = words.plain(f"families.{key}_name")
    metric = words.plain(f"families.{key}_metric")
    purpose = words.plain(f"families.{key}_purpose")
    # PURPOSE: replace the vague Measure/Test/Use labels with the four questions
    # a reader needs answered before reading any chart.
    desc = "".join(
        f"<div><dt>{t}</dt><dd>{words.html(f'families.{key}_{k}')}</dd></div>"
        for t, k in (
            ("What is counted", "measure"),
            ("How it is scored", "method"),
            ("What this tells you", "decision"),
            ("What it does not tell you", "limit"),
        )
    )
    empty = "No matching trials." if trials else "No scored trials have been recorded for this benchmark."
    available = len([r for r in trials if r["complete"]])
    axes = "".join(
        plot(trials, t, k, metric, f"No completed trials with recorded {t} in this selection.")
        for k, t in (
            ("model_id", "model"),
            ("harness_id", "harness"),
            ("max_context_tokens", "model and context window"),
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
    <section class="intro"><p class="eyebrow">Benchmark {API["FAMILIES"].index(key) + 1:02d} of 05</p>
    <h1>{esc(name)}</h1><p class="lede">{esc(purpose)}</p><dl class="bench-intent">{desc}</dl></section>
    {ranking_section(trials)}
    {schedule(info, words) if key == "scene" else ""}
    {controls(trials)}
    <div class="row bench-info"><p aria-live="polite" data-count>{len(trials)} trials · {available} complete. A trial is one model run that answers one prompt.</p>
    <a href="{ROOT}data.json" download>Download trial data</a><a href="{GITHUB}phase2/FAMILIES.md">Definitions</a></div>
    {plot(trials, "one model run (trial)", None, metric, empty)}
    <section class="bench-data"><h2>{esc(name)}: every trial by model and harness</h2>
    {trial_table(key, trials)}<p data-empty class="bench-empty"{" hidden" if trials else ""}>{empty}</p>
    <p class="sub">One trial is one creation. A comparison matches two trials on a brief. Unrecorded limits and object counts remain unknown. Source size excludes dependency and build output.</p>{extra}</section>
    {coverage_details(key, info)}
    {documentation(info, words) if key == "scene" else ""}
    {guide_use(info, words) if key == "scene" else ""}
    <section class="block"><h2>Checks passed by model, harness and task size</h2><p>Only completed trials with a recorded value enter each chart. Each row shows the checks passed out of the checks due, with the number of trials in words.</p>
    <div class="bench-duo">{axes}</div><h2 class="start-title">Checks passed by starting code and environment</h2><div class="bench-duo">{starts}</div></section>
    {elo(key, info, trials)}'''
    if key == "scene":
        body += """<section class="block"><h2>Calibration and excluded trials</h2><p>Separate rules apply to the calibration, earlier towns and authored controls.</p>
        <div class="links"><a href="/phase2/calibration/">Lighthouse calibration</a><a href="/phase2/results/e01/">Town E01 · keyboard</a><a href="/phase2/results/e02/">Town E02 · touch</a>
        <a href="/archive.html#tasks">Underground Railway and Cooperative Treasure Island · archive</a></div></section>"""
    doc = page(family_url(key), name, purpose, body + "</div>")
    return doc.replace("</head>", '<script defer src="/phase2/benchmarks/filters.js"></script></head>')


# PURPOSE: collect recorded 3D overview renders for the showcase gallery.
# Only images that exist in website/media and match a recorded result.json are
# returned; no fabricated card enters the list.
def showcase_records():
    project = HERE.parent
    records = []
    for result_path in sorted((project / "phase2/results").glob("*/*/*/result.json")):
        result = json.loads(result_path.read_text(encoding="utf-8"))
        folder = result_path.parent
        image = HERE / "media" / folder.relative_to(project) / "overview.jpg"
        if not image.is_file():
            continue
        counts = result.get("review", {}).get("counts", {})
        verified = counts.get("verified")
        applicable = counts.get("applicable")
        if not isinstance(verified, int) or not isinstance(applicable, int):
            continue
        kind = result.get("kind", folder.name)
        records.append(
            {
                "title": result.get("title", folder.parent.parent.name.upper()),
                "slot": result.get("slot", folder.parent.parent.name),
                "turn": result.get("turn", 1),
                "task": result.get("task", "unrecorded"),
                "model": result.get("model", "unrecorded"),
                "harness": result.get("cli", "unrecorded"),
                "environment": "Virtual Matter" if kind == "vm" else "Three.js",
                "render": "overview render",
                "verified": verified,
                "applicable": applicable,
                "url": f"/phase2/results/{result.get('slot', folder.parent.parent.name)}/",
                "image": "/" + str(image.relative_to(HERE / "media").as_posix()),
            }
        )
    # Include recorded object-pilot renders (phase2/objects/results) so the
    # render-type tag has real values: overview render and object render.
    for summary_path in sorted((project / "phase2/objects/results").glob("*/summary.json")):
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        trial_id = summary.get("trial_id", summary_path.parent.name)
        for req in summary.get("history", []):
            turn = req.get("turn")
            image = summary_path.parent / str(turn) / "render.jpg"
            if not image.is_file():
                continue
            verified = req.get("verified")
            applicable = req.get("applicable")
            if not isinstance(verified, int) or not isinstance(applicable, int):
                continue
            records.append(
                {
                    "title": summary.get("title", trial_id),
                    "slot": trial_id,
                    "turn": turn,
                    "task": summary.get("task", "unrecorded"),
                    "model": summary.get("model_id", "unrecorded"),
                    "harness": summary.get("harness_id", "unrecorded"),
                    "environment": summary.get("environment", "Three.js"),
                    "render": "object render",
                    "verified": verified,
                    "applicable": applicable,
                    "url": f"/phase2/objects/results/{trial_id}/",
                    "image": "/" + str(image.relative_to(project).as_posix()),
                }
            )
    records.sort(key=lambda r: (-r["verified"] / max(r["applicable"], 1), r["slot"], r["turn"]))
    return records


# PURPOSE: one showcase card with the recorded image and its exact tags so a
# reader sees which model, harness, task, environment and render type produced it.
def showcase_card(r):
    harness_short = r["harness"].split(" ")[0]
    return f'''<article class="showcase-card" data-showcase-card data-model="{esc(r["model"])}" data-harness="{esc(harness_short)}" data-task="{esc(r["task"])}" data-environment="{esc(r["environment"])}" data-render="{esc(r["render"])}" data-score="{r["verified"]}">
  <a class="showcase-shot" href="{esc(r["image"])}" target="_blank" rel="noopener"><img loading="lazy" src="{esc(r["image"])}" alt="{esc(r["title"])} overview render" width="320" height="180"></a>
  <div class="showcase-meta">
    <h3>{esc(r["title"])} · request {r["turn"]}</h3>
    <p class="showcase-score"><strong>{r["verified"]} of {r["applicable"]} checks passed</strong></p>
    <ul class="showcase-tags">
      <li>Model: {esc(r["model"])}</li>
      <li>Harness: {esc(r["harness"])}</li>
      <li>Task: {esc(r["task"])}</li>
      <li>Environment: {esc(r["environment"])}</li>
      <li>Render: {esc(r["render"])}</li>
    </ul>
    <a href="{esc(r["url"])}">Open recorded result</a>
  </div>
</article>'''


# PURPOSE: homepage preview of the 3D asset showcase; shows the best recorded
# overview renders and links to the full filterable gallery.
def showcase_section(limit=6):
    records = showcase_records()
    cards = "".join(showcase_card(r) for r in records[:limit])
    return f'''<section class="block" id="showcase">
  <div class="row heading"><h2>[[home.showcase_title]]</h2><a href="/phase2/showcase/">[[home.showcase_all]]</a></div>
  <p class="sub">[[home.showcase_intro]]</p>
  <div class="showcase-grid">{cards}</div></section>'''


# PURPOSE: full 3D asset showcase page with tag filters and sorting controls.
# Reads only recorded overview renders; controls live in static/showcase.js.
def showcase_page(words, page):
    records = showcase_records()
    cards = "".join(showcase_card(r) for r in records)
    models = sorted({r["model"] for r in records})
    harnesses = sorted({r["harness"].split(" ")[0] for r in records})
    tasks = sorted({r["task"] for r in records})
    envs = sorted({r["environment"] for r in records})
    renders = sorted({r["render"] for r in records})

    # PURPOSE: build filter options from the recorded tag values only.
    def options(values):
        return "".join(f'<option value="{esc(v)}">{esc(v)}</option>' for v in values)

    controls = f'''<div class="showcase-controls" role="group" aria-label="Filter and sort showcase assets">
  <label>Model<select data-showcase-filter="model"><option value="all">All models</option>{options(models)}</select></label>
  <label>Harness<select data-showcase-filter="harness"><option value="all">All harnesses</option>{options(harnesses)}</select></label>
  <label>Task<select data-showcase-filter="task"><option value="all">All tasks</option>{options(tasks)}</select></label>
  <label>Environment<select data-showcase-filter="environment"><option value="all">All environments</option>{options(envs)}</select></label>
  <label>Render type<select data-showcase-filter="render"><option value="all">All render types</option>{options(renders)}</select></label>
  <label>Sort by<select data-showcase-sort>
    <option value="score">Score: most checks passed first</option>
    <option value="task">Task name</option>
    <option value="model">Model name</option>
    <option value="harness">Harness name</option>
    <option value="title">Title</option>
  </select></label>
  <button type="button" data-showcase-clear>Clear filters</button>
</div>'''
    body = f'''<div class="bench-view">
  <section class="intro"><p class="eyebrow">MatterBench · recorded 3D builds</p>
  <h1>3D asset showcase</h1>
  <p class="lede">Best recorded 3D builds from MatterBench runs, across models, harnesses, tasks, environments and render types. Every card links to its recorded result. Nothing in the gallery is generated for display.</p>
  <p class="sub">Each score states the checks passed out of the checks due. A check is one pass/fail test of a stated requirement. A trial is one model run that answers one prompt.</p></section>
  {controls}
  <p class="sub" data-showcase-count>{len(records)} recorded assets</p>
  <div class="showcase-grid">{cards}</div>
  <p class="bench-empty" data-showcase-empty hidden>No recorded asset matches these filters.</p></div>'''
    doc = page(
        "/phase2/showcase/",
        "3D asset showcase",
        "Recorded 3D assets from MatterBench runs with model, harness, task, environment and render tags.",
        body,
    )
    return doc.replace("</head>", '<script defer src="/phase2/showcase.js"></script></head>')


# PURPOSE: ranking page with the three categories (model, harness, harness and
# model) and linear Elo charts. Values are placeholders until pairwise votes
# are recorded; recorded model, harness and context names stay exact.
def ranking_page(info, page):
    trials = info["trials"]
    recorded_models = sorted({r["model_id"] for r in trials if r.get("model_id")})
    models = list(dict.fromkeys([*recorded_models, *PLACEHOLDER_MODELS]))
    recorded_harnesses = sorted({r["harness_id"] for r in trials if r.get("harness_id")})
    harnesses = list(dict.fromkeys([*recorded_harnesses, *API["HARNESS"], "placeholder"]))
    windows = [f"{w // 1024}k tokens" for w in API["WINDOWS"]] + ["1,000k tokens"]
    windows = list(dict.fromkeys(windows))

    # PURPOSE: render one linear Elo chart with placeholder bars and the shared 1,000-2,000 axis.
    def chart(title, labels):
        bars = "".join(
            f'<div class="elo-row"><b>{esc(label)}</b>'
            f'<div class="elo-track"><span class="elo-bar" style="width:50.0%"></span></div>'
            f'<span class="elo-score">1,500 Elo <small>placeholder</small></span></div>'
            for label in labels
        )
        return (
            f'<h3>{esc(title)}</h3>'
            '<div class="elo-axis"><span>1,000</span><span>1,250</span><span>1,500</span><span>1,750</span><span>2,000</span></div>'
            + bars
        )

    model_labels = [f"{m} · max context {', '.join(windows)}" for m in models]
    harness_labels = [f"{h} · max context {', '.join(windows)}" for h in harnesses]
    combined_labels = [f"{m} · {h} · max context {', '.join(windows)}" for m in models for h in harnesses[:2]]

    # PURPOSE: render one ranking table with the exact recorded names and labeled placeholders.
    def table(headers, rows):
        head = "".join(f'<th scope="col">{esc(h)}</th>' for h in headers)
        body = "".join(
            "<tr>" + "".join(f"<td>{esc(c)}</td>" for c in row) + "</tr>" for row in rows
        )
        return f'<div class="bench-scroll"><table class="elo-table"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'

    body = f'''<div class="bench-view">
  <section class="intro"><p class="eyebrow">MatterBench · ranking categories</p>
  <h1>Model, harness and combined rankings</h1>
  <p class="lede">Compare models, harnesses, and model + harness pairs on the same 1,000-2,000 linear Elo scale. Elo and instruction-following values are placeholders until pairwise votes and instruction-following trials are recorded. Model names, harness names and context windows are exact recorded values.</p>
  <nav class="benchmark-tabs wrap" aria-label="Ranking categories"><a href="#model">Model ranking</a><a href="#harness">Harness ranking</a><a href="#combined">Harness and model ranking</a></nav></section>
  <section class="block bench-elo" id="model" data-elo-chart="linear">
    <h2>Model ranking</h2>
    <p class="sub">Each model across its harnesses and context windows. Bars are placeholder 1,500 Elo.</p>
    {chart("Model Elo ranking (placeholder)", model_labels)}
    {table(["Model", "Context windows", "Elo score", "Instruction following"], [[m, ", ".join(windows), "1,500 Elo (placeholder)", "placeholder"] for m in models])}
  </section>
  <section class="block bench-elo" id="harness" data-elo-chart="linear">
    <h2>Harness ranking</h2>
    <p class="sub">Each harness across models and context windows. Bars are placeholder 1,500 Elo.</p>
    {chart("Harness Elo ranking (placeholder)", harness_labels)}
    {table(["Harness", "Context windows", "Elo score", "Instruction following"], [[h, ", ".join(windows), "1,500 Elo (placeholder)", "placeholder"] for h in harnesses])}
  </section>
  <section class="block bench-elo" id="combined" data-elo-chart="linear">
    <h2>Harness and model ranking</h2>
    <p class="sub">Each model + harness pair, with context windows listed. Bars are placeholder 1,500 Elo.</p>
    {chart("Harness and model Elo ranking (placeholder)", combined_labels)}
    {table(["Model", "Harness", "Context windows", "Elo score", "Instruction following"], [[m, h, ", ".join(windows), "1,500 Elo (placeholder)", "placeholder"] for m in models for h in harnesses[:2]])}
  </section>
</div>'''
    return page("/phase2/rankings/", "Model, harness and combined rankings", "Model ranking, harness ranking and harness and model ranking with linear Elo charts.", body)


# PURPOSE: render the five benchmark pages, redirects, object trial pages,
# showcase gallery and ranking page from the recorded report.
def render(words, page):
    report = API["data"]()
    pages = {}
    for key in API["FAMILIES"]:
        pages[f"phase2/benchmarks/{SLUGS[key]}/index.html"] = build(key, report, words, page)
        pages[f"phase2/benchmarks/{key}/index.html"] = redirect_page(family_url(key), page)
    for row in report["trials"]:
        if row["condition_id"] == "objects-01":
            doc = object_page(row, words, page)
            pages[row["url"][1:] + "index.html"] = doc
    pages["phase2/showcase/index.html"] = showcase_page(words, page)
    pages["phase2/rankings/index.html"] = ranking_page(report, page)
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


# PURPOSE: render one controlled object trial with concrete labels and units
# for source size, output tokens, build time and each requirement check.
def object_page(row, words, page):
    family = row["family"]
    url = row["url"]
    if url != f"/phase2/objects/results/{row['trial_id']}/" or row["record"] != url + "summary.json":
        raise ValueError(url)
    summary = API["read"](HERE.parent / row["record"][1:])
    if any(summary[k] != v for k, v in row.items()):
        raise ValueError("Trial index disagrees with evidence")
    name = words.html(f"families.{family}_name")
    # PURPOSE: give the recorded overlap percentage its denominator on the page
    # without editing the recorded evidence file.
    description = row["review"].replace(
        "Its orange outline is 45.2% as wide as it is high, compared with 65.7% in the photo. Normalizing the two outlines separately gives 91.4% overlap and hides much of this difference.",
        "Its orange outline width is 45.2% of its height, compared with 65.7% of its height in the photo. Normalizing the two outlines separately gives 91.4% of the outline area overlapping and hides much of this difference.",
    )
    cover = None
    header = f'''<section class="intro"><p class="eyebrow"><a href="{family_url(family)}">{name}</a> / Controlled pilot</p>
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
            link("prompt.txt", "Prompt text"),
            link("source.txt", "Model response source"),
            link("receipt.json", "Run record (receipt.json)"),
            link("checked.json", "Requirement checks"),
        ]
        shots = []
        if family == "photo":
            shots.append(frame(row["photo"], "Input photograph · Michael Malak, public domain"))
        if req["valid"]:
            cover = prefix + "render.jpg"
            shots.append(frame(cover, "Submitted object render (shared Three.js player)"))
            links.extend(
                [
                    link("geometry.json", "Part list and ray tests"),
                    link("controls.json", "Input control traces"),
                    link("desktop.jpg", "Desktop view"),
                    link("portrait.jpg", "Portrait phone view"),
                    link("landscape.jpg", "Landscape phone view"),
                ]
            )
            if family == "photo":
                links.append(link("silhouette.json", "Outline measurements"))
        checks = []
        for k, v in req["checks"].items():
            decision = "Pass" if v is True else "Miss" if v is False else esc(v.capitalize())
            checks.append(f"<li><span>Check: {esc(k.capitalize())}</span><b>{decision}</b></li>")
        if not checks:
            checks.append(
                "<li>The player could not parse the part list. No render, input test or geometry observation was possible.</li>"
            )
        if req["previous"]:
            checks.append(f"<li>Earlier features retained<b>{req['retained']} of {req['previous']} checks</b></li>")
        prompt = HERE.parent / prefix[1:] / "prompt.txt"
        brief = esc(prompt.read_text().split("\n\n", 1)[0])
        body.append(f'''<section class="block shot-trial" data-request="{turn}">
        <h2>Request {turn}: {req["verified"]} of {req["applicable"]} checks passed (one check = one pass/fail requirement)</h2>
        <p>{brief}</p><div class="shot-grid">{"".join(shots)}</div>
        <ul class="shot-list">{"".join(checks)}</ul>
        <p class="sub">Source size: {req["source_bytes"]} bytes of submitted source files · Model output: {req["output_tokens"]} tokens · Build time: {req["duration_s"]:.2f} seconds</p>
        <div class="links">{"".join(links)}</div></section>''')
    if summary["unrun"]:
        remaining = ", ".join(str(t) for t in summary["unrun"])
        body.append(f"<p>Requests left unrun ({remaining}) required an earlier, readable construction.</p>")
    notes = f'''<section class="block"><h2>How to read this trial</h2>
        <p>The model supplied the part list. The shared Three.js player supplied controls and lighting. For readable responses, the evaluator tried walking, turning, overview and reset on desktop and in two emulated phone layouts. No physical phone was used.</p>
        <div class="links"><a href="{esc(row["record"])}">Full trial record (summary.json)</a><a href="{GITHUB}phase2/objects/PROTOCOL.md">Pilot protocol</a><a href="/phase2/objects/sha256.txt">Checksums</a><a href="{family_url(family)}">All trials in this benchmark</a></div></section>'''
    return page(
        url,
        row["title"],
        description,
        '<div class="bench-view">' + header + "".join(body) + notes + "</div>",
        cover or row.get("photo") or "/mark.svg",
    )
