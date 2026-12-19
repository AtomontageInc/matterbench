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
        "Project (trial) · evidence",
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
    return f'''<section class="block" id="preference"><div class="row heading"><h2>Visual preference Elo by matched pair of builds</h2>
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


def ranking_section(trials, ratings):
    """Report only the settings observed in this family and keep each ballot pool separate."""
    present = {t["trial_id"] for t in trials}
    votes = sum(r["votes"] for r in ratings if r["trial_id"] in present) // 2
    status = (
        f"{votes} eligible preference {'vote' if votes == 1 else 'votes'} in matched comparisons."
        if votes
        else "No eligible preference votes yet."
    )
    return (
        '<section class="block" id="ranking"><h2>Visual preference</h2>'
        f'<p>{status} <a href="#preference">See matched comparisons and voting rules</a></p></section>'
    )


def redirect_page(target, page):
    doc = page(
        target,
        "Moved",
        f"This benchmark moved to {target}.",
        f'<section class="intro"><p class="lede">This benchmark moved to <a data-benchmark-redirect href="{esc(target)}">{esc(target)}</a>.</p></section>',
    )
    return doc.replace(
        "</head>",
        f'<noscript><meta http-equiv="refresh" content="0; url={esc(target)}"></noscript><meta name="robots" content="noindex"></head>',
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
    {ranking_section(trials, info["ratings"])}
    {schedule(info, words) if key == "scene" else ""}
    {controls(trials)}
    <div class="row bench-info"><p aria-live="polite" data-count>{len(trials)} trials · {available} complete. A trial follows one project through its recorded requests.</p>
    <a href="{ROOT}data.json" download>Download trial data</a><a href="{GITHUB}phase2/FAMILIES.md">Definitions</a></div>
    {plot(trials, "project (trial)", None, metric, empty)}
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
        # Include only registered comparisons. Earlier towns have different rules.
        if result_path.parent.parent.parent.name not in API["SLOTS"]:
            continue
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
                "url": f"/phase2/results/{result['slot']}/#stage-{result['turn']}",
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
    return f'''<article class="showcase-card" data-showcase-card data-model="{esc(r["model"])}" data-harness="{esc(harness_short)}" data-task="{esc(r["task"])}" data-environment="{esc(r["environment"])}" data-render="{esc(r["render"])}" data-score="{r["verified"] / max(r["applicable"], 1)}">
  <a class="showcase-shot" href="{esc(r["image"])}" target="_blank" rel="noopener"><img loading="lazy" src="{esc(r["image"])}" alt="{esc(r["title"])} · {esc(r["render"])}" width="320" height="180"></a>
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
# PURPOSE: 16-sample super-sampling demo markup. The image demo shows a
# recorded showcase render before (1 sample) and after (16-texel average or
# median downsample). The scene demo renders a live game-like WebGL2 scene with
# the same 16-sample shader and before/average/median buttons.
def supersample_image_demo(image_src, caption):
    return f'''<div class="supersample-image" data-supersample-image data-src="{esc(image_src)}">
  <div class="supersample-controls">
    <span class="label">View:</span>
    <button type="button" data-supersample-view="both" class="active">Before + after</button>
    <button type="button" data-supersample-view="before">Before only</button>
    <button type="button" data-supersample-view="after">After only</button>
    <span class="label">16-sample filter:</span>
    <button type="button" data-supersample-method="average" class="active">Average</button>
    <button type="button" data-supersample-method="median">Median</button>
  </div>
  <div class="supersample-canvases">
    <figure data-supersample-figure="before"><canvas data-supersample-before></canvas><figcaption>Before: 1 sample per output pixel (nearest)</figcaption></figure>
    <figure data-supersample-figure="after"><canvas data-supersample-after></canvas><figcaption>After: 16 samples per output pixel (average or median)</figcaption></figure>
  </div>
  <p class="sub">{esc(caption)}</p>
  <p class="sub" data-supersample-status aria-live="polite">Loading recorded image…</p>
</div>'''


# PURPOSE: live game-like WebGL2 scene markup for the 16-sample super-sampling
# shader test. The scene is procedural; it uses no recorded asset.
def supersample_scene_demo():
    return '''<div class="supersample-scene">
  <div class="supersample-controls">
    <span class="label">Render mode:</span>
    <button type="button" data-supersample-scene-mode="before">Before: 1 sample</button>
    <button type="button" data-supersample-scene-mode="average" class="active">After: 16-sample average</button>
    <button type="button" data-supersample-scene-mode="median">After: 16-sample median</button>
  </div>
  <canvas data-supersample-scene width="640" height="360"></canvas>
  <p class="sub" data-supersample-scene-status aria-live="polite">Starting WebGL2 scene…</p>
</div>'''


# PURPOSE: markup for the technique comparison grid containers. The scene grid
# is filled from a 16× linear resolution WebGL2 re-render; the image grid is
# filled by sampling the recorded render at its full resolution.
def supersample_grid_scene():
    return '''<div class="ss-grid" data-supersample-grid-scene data-target-w="80" data-target-h="45"></div>
  <p class="sub" data-supersample-grid-scene-status aria-live="polite">Rendering the scene at 16× linear resolution (1280×720 for 80×45 output)…</p>'''


# PURPOSE: markup for the recorded-render comparison grid container.
def supersample_grid_image(image_src):
    return f'''<div class="ss-grid" data-supersample-grid-image data-src="{esc(image_src)}"></div>
  <p class="sub" data-supersample-grid-image-status aria-live="polite">Sampling the recorded render at 16× lower target resolution…</p>'''


# PURPOSE: the six luminance and color policies in words. The test page states
# these definitions beside its policy grids.
POLICY_COPY = """<ol class="sub" data-supersample-policy-list>
  <li>A · RGB average in gamma scale: the 256 gamma-coded texels of the block are averaged per channel. This is the current behaviour of the technique grid.</li>
  <li>B · RGB average in linear light: each texel is decoded, the 256 linear-light values are averaged per channel, and gamma is applied at the end.</li>
  <li>C · Luminance average in linear light: the 256 linear luminances are averaged. Chroma (each texel's linear-light RGB divided by its linear luminance) is encoded to gamma scale, averaged over the texels that have a chroma, decoded, and multiplied by the averaged luminance; gamma is applied at the end.</li>
  <li>D · Luminance average in linear light, chroma from the centre texel: as C, with the chroma of the texel at offset (8, 8) in the block in place of the averaged chroma.</li>
  <li>E · Luminance average in gamma scale: no decode. Gamma-coded luma and gamma-coded chroma (gamma-coded RGB divided by gamma-coded luma) are averaged in gamma scale and multiplied back.</li>
  <li>F · Luminance median in linear light: as C, with the median of the 256 linear luminances in place of the mean.</li>
</ol>"""


# PURPOSE: markup for the luminance and color policy grid of the live scene.
def supersample_policy_scene():
    return policy_grid_markup("scene", "")


# PURPOSE: markup for the luminance and color policy grid of a recorded render.
def supersample_policy_image(image_src):
    return policy_grid_markup("image", f' data-src="{esc(image_src)}"')


# PURPOSE: shared markup of one policy grid: the view buttons, the grid that
# supersample.js fills with one reference cell and six policy cells, and a
# status line. The buttons switch every cell between the color view, the
# luminance view (encoded linear luminance as gray) and the luminance error view.
def policy_grid_markup(source, extra_attributes):
    return f'''<div class="supersample-policy" data-supersample-policy data-view="color">
  <div class="supersample-controls">
    <span class="label">View:</span>
    <button type="button" data-supersample-policy-view="color" class="active">Color</button>
    <button type="button" data-supersample-policy-view="luminance">Luminance only</button>
    <button type="button" data-supersample-policy-view="error">Luminance error</button>
  </div>
  <div class="ss-grid" data-supersample-policy-{source}{extra_attributes}></div>
  <p class="sub" data-supersample-policy-{source}-status aria-live="polite">Computing the six luminance and color policies from all 256 texels of each 16×16 block…</p>
</div>'''


# PURPOSE: standalone test page that renders the live game-like WebGL2 scene
# and the recorded showcase image with the 16-sample average/median shader,
# plus the technique comparison grid and the luminance and color policy grid
# for both sources.
def supersample_page(words, page):
    records = showcase_records()
    image_src = records[0]["image"] if records else "/phase2/calibration/vm/overview.jpg"
    body = f'''<div class="bench-view">
  <section class="intro"><p class="eyebrow">MatterBench · render test</p>
  <h1>Super-sampling test: 16× linear resolution and technique grid</h1>
  <p class="lede">Compare a single-sample render with 16 samples per output pixel downsampled by average or median. Then compare the 16× linear resolution re-render across progressive 16→8→4→2→1 averaging stages, random 16-texel sampling, 4×4 jittered average, 4×4 median, tent and Gaussian filters in the labeled grid. Then compare six luminance and color policies that average physical luminance in gamma scale or in linear light.</p></section>
  <section class="block"><h2>Game-like WebGL2 scene</h2>
  <p class="sub">A procedural village scene. Before uses one centre sample per pixel; after renders 16 jittered samples and downsamples with average or median.</p>
  {supersample_scene_demo()}</section>
  <section class="block"><h2>Technique comparison grid: live scene (re-rendered at 16× linear resolution)</h2>
  <p class="sub">The scene is re-rendered at 16× linear resolution (1280×720 pixels for an 80×45 target), then each technique is computed from that high-resolution buffer.</p>
  {supersample_grid_scene()}</section>
  <section class="block"><h2>Recorded showcase render</h2>
  {supersample_image_demo(image_src, "Recorded image: " + image_src)}
  </section>
  <section class="block"><h2>Technique comparison grid: recorded showcase render</h2>
  <p class="sub">The recorded render is sampled at its full resolution (960×720 pixels for a 60×45 target, 16× linear) across the same technique set.</p>
  {supersample_grid_image(image_src)}</section>
  <section class="block" id="policies"><h2>Luminance and color policies: live scene</h2>
  <p class="sub">Physical luminance is the linear-light quantity Y = 0.2126 R + 0.7152 G + 0.0722 B (BT.709 weights) computed on decoded values. Scene pixels are decoded with pow(c, 2.2), the inverse of the scene shader's encode pow(c, 0.4545): a round trip through both changes no 8-bit code and stays within 0.0094 of one code for all 256 codes. The recorded render is decoded with the sRGB transfer function. Every policy uses all 256 texels of each 16×16 block and writes one gamma-coded output pixel. Policies B, C, D and F build a linear-light color and apply the source gamma once, at the end, so the luminance of each written pixel equals the averaged luminance up to 8-bit rounding and clamping to the 0–255 range. A black texel has no chroma and counts in no chroma average.</p>
  {POLICY_COPY}
  <p class="sub">Each caption states the mean linear luminance of the cell as a share of the 256-texel linear-light reference, and the count of output pixels within 1% of the reference luminance; both are measured on the written 8-bit output pixels. The luminance view shows the output luminance as gray. In the luminance error view 50% gray is a match and a luminance error of −25% or +25% is black or white.</p>
  {supersample_policy_scene()}</section>
  <section class="block"><h2>Luminance and color policies: recorded showcase render</h2>
  <p class="sub">The recorded render (960×720 pixels, sRGB-coded) is downsampled to 60×45 with the same six policies.</p>
  {supersample_policy_image(image_src)}</section></div>'''
    doc = page(
        "/phase2/supersample-test/",
        "Super-sampling test",
        "16-sample average/median super-sampling, a technique grid and six luminance and color policies for a live WebGL2 scene and a recorded showcase render.",
        body,
    )
    return doc.replace("</head>", '<script defer src="/phase2/supersample.js"></script></head>')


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
    <option value="score">Highest fraction of checks passed</option>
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
  <p class="lede">Each image shows a recorded request from a registered world or the controlled object pilot. The gallery excludes the early E01 and E02 town studies.</p>
  <p class="sub">Cards start in order of the fraction of checks passed. The requirements vary across tasks and requests. Several images can come from the same trial.</p></section>
  <section class="block" id="supersample"><h2>Super-sampling render test</h2>
  <p class="sub">Before vs 16-sample after on a recorded render. <a href="/phase2/supersample-test/">Open the game-like WebGL2 scene test</a>.</p>
  {supersample_image_demo(records[0]["image"] if records else "/phase2/calibration/vm/overview.jpg", "Recorded showcase render with 16-sample average/median downsampling.")}
  <h3>Technique comparison grid (recorded showcase render)</h3>
  {supersample_grid_image(records[0]["image"] if records else "/phase2/calibration/vm/overview.jpg")}
  <h3>Luminance and color policies (recorded showcase render)</h3>
  <p class="sub">Six policies downsample the recorded render (960×720 pixels, sRGB-coded) to 60×45 from all 256 texels of each 16×16 block: A RGB average in gamma scale · B RGB average in linear light · C luminance average in linear light · D luminance average in linear light with the chroma of the centre texel · E luminance average in gamma scale · F luminance median in linear light. The <a href="/phase2/supersample-test/#policies">test page</a> defines each policy.</p>
  {supersample_policy_image(records[0]["image"] if records else "/phase2/calibration/vm/overview.jpg")}</section>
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
    return doc.replace("</head>", '<script defer src="/phase2/showcase.js"></script><script defer src="/phase2/supersample.js"></script></head>')


# PURPOSE: rankings page with the three categories (model, harness, model +
# harness). Every row is a recorded setting (model, context window, harness,
# workflow); inference settings are not fixed per model, unrecorded values stay
# visible, and Elo values are labeled placeholders until votes are recorded.
def ranking_page(info, page, words=None):
    fallback_names = {
        "object": "Small object benchmark",
        "iteration": "Iterated small object",
        "scene": "Iterated scene",
        "photo": "Photo matching",
        "changes": "Diff / instruction following",
    }
    family_names = {
        key: (words.plain(f"families.{key}_name") if words else fallback_names[key])
        for key in API["FAMILIES"]
    }

    def workflow_label(trial):
        family = trial.get("family")
        name = family_names.get(family, str(family) if family else "unrecorded")
        start = trial.get("scaffold_mode") or "unrecorded"
        return f"{name} · {start} starting code"

    def setting_key(trial):
        return (
            trial.get("model_id") or "unrecorded",
            context_label(trial.get("max_context_tokens")),
            trial.get("harness_id") or "unrecorded",
            workflow_label(trial),
        )

    def elo_chart(title, labels):
        bars = "".join(
            f'<div class="elo-row"><b>{esc(label)}</b>'
            '<div class="elo-track"><span class="elo-bar" style="width:50.0%"></span></div>'
            '<span class="elo-score">1,500 Elo <small>placeholder</small></span></div>'
            for label in labels
        )
        return (
            f'<h3>{esc(title)}</h3>'
            '<div class="elo-axis"><span>1,000</span><span>1,250</span><span>1,500</span><span>1,750</span><span>2,000</span></div>'
            + bars
        )

    sections = []
    for key, title, headers, fields in (
        (
            "model",
            "Model ranking",
            ("Model", "Context window", "Harness", "Workflow", "Trials"),
            ("model_id", "context", "harness_id", "workflow"),
        ),
        (
            "harness",
            "Harness ranking",
            ("Harness", "Model", "Context window", "Workflow", "Trials"),
            ("harness_id", "model_id", "context", "workflow"),
        ),
        (
            "combined",
            "Harness and model ranking",
            ("Model", "Harness", "Context window", "Workflow", "Trials"),
            ("model_id", "harness_id", "context", "workflow"),
        ),
    ):
        settings = defaultdict(int)
        for trial in info["trials"]:
            model, context, harness, workflow = setting_key(trial)
            values = {
                "model_id": model,
                "context": context,
                "harness_id": harness,
                "workflow": workflow,
            }
            settings[tuple(values[f] for f in fields)] += 1
        rows = "".join(
            '<tr><th scope="row">' + esc(values[0]) + "</th>"
            + "".join(f"<td>{esc(v)}</td>" for v in values[1:-1])
            + f"<td>{values[-1]}</td></tr>"
            for values in sorted(settings)
        )
        labels = [" · ".join(values[:-1]) for values in sorted(settings)]
        head = "".join(f'<th scope="col">{esc(h)}</th>' for h in headers)
        sections.append(
            f'<section class="block bench-elo" id="{key}" data-elo-chart="linear" data-setting="model-context-harness-workflow">'
            f'<h2>{title}</h2>'
            '<p class="sub">Linear Elo scale 1,000 to 2,000 Elo. Bars are placeholder 1,500 Elo until eligible pairwise votes are recorded.</p>'
            + elo_chart(f"{title} Elo (placeholder)", labels)
            + f'<div class="bench-scroll"><table class="elo-table"><thead><tr>{head}</tr></thead>'
            f'<tbody>{rows}</tbody></table></div></section>'
        )
    status = (
        "Reviewed ratings are available within matched comparisons."
        if info["ratings"]
        else "No eligible preference votes yet. Elo values are placeholders."
    )
    title = "Rankings · settings (model, context, harness, workflow)"
    body = (
        '<div class="bench-view"><section class="intro"><p class="eyebrow">MatterBench</p>'
        f'<h1>{title}</h1><p class="lede">{status} Each comparison rates builds on the same brief. '
        'A setting is one recorded combination of model, context window, harness and workflow. '
        'Inference settings are not fixed per model; unrecorded values stay visible and labeled.</p></section>'
        '<p>The tables count trials, including incomplete trials. Each trial counts once per table. '
        'An unrecorded value means the run did not specify it.</p>'
        + "".join(sections)
        + "</div>"
    )
    return page(
        "/phase2/rankings/",
        title,
        "Rankings by setting (model, context window, harness, workflow) from recorded trials.",
        body,
    )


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
    pages["phase2/rankings/index.html"] = ranking_page(report, page, words)
    pages["phase2/supersample-test/index.html"] = supersample_page(words, page)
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
            link("prompt.txt", "Full request"),
            link("source.txt", "Raw response"),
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
