"""Farm, prop interior and prop catalogue pages under Models. Scores come from the offline checker."""

from html import escape

from icons import icon
from matterbench import showcase
from native import cell, route, tasks
from render import duration, shell

NAMES = {
    "astra": "GPT-6.3 Astra",
    "fable": "Claude Fable 5.2",
    "opus": "Claude Opus 5.6",
    "sonnet": "Claude Sonnet 5.6",
    "haiku": "Claude Haiku 5.5",
}
SHORT = {"astra": "Astra", "fable": "Fable", "opus": "Opus", "sonnet": "Sonnet", "haiku": "Haiku"}
FARM_VIEWS = (
    ("arrival", "Arrival"),
    ("overview", "Overview"),
    ("barn", "Barn"),
    ("cow", "Cow"),
    ("eating", "Feeding"),
)
FARM_LABELS = {
    "setting": "Farm setting",
    "crops": "Crops and apple tree",
    "barn": "Barn you can enter",
    "species": "Recognizable animals",
    "behavior": "Animal behavior",
    "audio": "Animal sounds",
    "refill": "Fill the trough",
    "approach": "Hungry cow walks over",
    "eat": "Cow eats and leaves",
    "repeat": "Second feeding",
    "style": "Consistent style",
    "touch": "Phone controls",
    "medium": "Native editable voxels",
}
PROPS = {
    "safe": "Pay-office safe",
    "stove": "Pot-belly stove",
    "vending": "Chocolate machine",
    "compressor": "Air compressor",
    "piano": "Upright piano",
    "beehive": "Beehive",
}


def heading(task, title, text, kicker="Model benchmarking"):
    return f"""<div class="heading"><div><p class="kicker">Virtual Matter · {kicker}</p>
      <h1>{title}</h1><p>{text}</p></div>{tasks("model", task)}</div>"""


def farm_card(row, index):
    author = row["id"].partition("-")[0]
    name = NAMES[author]
    good, total = showcase.score(row)
    base = "/media/farm/" + row["id"]
    links = " · ".join(f'<a href="{base}/{k}.jpg">{label}</a>' for k, label in FARM_VIEWS[1:])
    time = "Time limit" if row["timeout"] else duration(row["elapsed_s"])
    facts = "".join(
        f"<div><dt>{label}</dt><dd>{value}</dd></div>"
        for label, value in (
            ("Voxels", cell(row["checks"]["medium"])),
            ("Touch", cell(row["checks"]["touch"])),
            ("Time", time),
        )
    )
    return f"""<article class="result side-{index}" data-author="{author}" data-case="{row["id"]}" data-title="{name} farm">
      <div class="result-head"><div><h2>{name}</h2><span class="detail-note">{escape(row["harness"])}</span></div>
        <strong class="badge {"pass" if good == total else "partial"}">{good}/{total} verified</strong></div>
      <div class="model-build"><span>Virtual Matter {row["build"]}</span></div>
      <div class="model-scene"><div class="view">
        <img class="shot" width="1280" height="720" src="{base}/arrival.jpg" data-base="{base}" alt="{name} farm, arrival" fetchpriority="high">
        <a class="enlarge square" href="{base}/arrival.jpg" aria-label="Enlarge {name} farm">{icon("expand", 20)}</a>
      </div><noscript><div class="fallback">{links}</div></noscript></div>
      <dl class="facts">{facts}</dl>
      <a class="play-world" target="_blank" rel="noopener noreferrer" href="{row["play"]}"
        aria-label="Play the {name} farm in Virtual Matter in a new tab">{icon("play", 15)} Play <span>this farm</span>{icon("arrow", 14)}</a>
    </article>"""


def farm_page(rows, doc):
    notes = doc["notes"]
    cards = "".join(farm_card(row, i) for i, row in enumerate(rows.values()))
    keys = [k.partition("-")[0] for k in rows]
    head = "".join(f'<th scope="col">{SHORT[k]}</th>' for k in keys)
    body = "".join(
        f'<tr><th scope="row">{label}</th>'
        + "".join(f"<td>{cell(row['checks'][key])}</td>" for row in rows.values())
        + "</tr>"
        for key, label in FARM_LABELS.items()
    )
    phones = ""
    for key, row in zip(keys, rows.values(), strict=True):
        shots = "".join(
            f'<a href="/media/farm/{row["id"]}/{mode}.jpg" aria-label="Enlarge {SHORT[key]} farm in {mode}">'
            f'<img src="/media/farm/{row["id"]}/{mode}.jpg" alt="{SHORT[key]} farm on an emulated phone in {mode}"></a>'
            for mode in ("portrait", "landscape")
        )
        phones += f'<td><div class="phone-views">{shots}</div></td>'
    summary = "".join(
        f"<div><h2>{NAMES[k]}</h2><p>{escape(notes[row['id']]['summary'])}</p></div>"
        for k, row in zip(keys, rows.values(), strict=True)
    )
    evidence = "".join(
        f"<div><dt>{SHORT[k]}</dt><dd>{escape(notes[row['id']]['detail'])}</dd></div>"
        for k, row in zip(keys, rows.values(), strict=True)
    )
    views = "".join(
        f'<button type="button" aria-pressed="{"true" if i == 0 else "false"}" data-pose="{key}">{label}</button>'
        for i, (key, label) in enumerate(FARM_VIEWS)
    )
    text = "Build a playable farm with a barn, a cow, a pig and a hen. Fill the trough and the hungry cow walks over to eat."
    page = f"""<section class="paired models world-models farm-models">
      {heading("farm", "Farm", text)}
      <div class="compare-tools"><p>30 min limit · Same brief · Different coding tools</p>
        <div class="view-switch" data-js hidden role="group" aria-label="Camera view">{views}</div></div>
      <div class="cards model-grid">{cards}</div>
      <div class="findings">{summary}</div>
      <details class="fold vm-details" id="results"><summary>All checks and phone tests {icon("more", 15)}</summary>
        <table class="results-table"><thead><tr><th scope="col">Requirement</th>{head}</tr></thead>
          <tbody>{body}<tr><th scope="row">Phone views</th>{phones}</tr></tbody></table>
        <p>Only verified checks count. We played each farm signed out on desktop and on emulated phones, in portrait and landscape. No physical phone was used.</p>
        <dl class="conditions">{evidence}</dl></details>
      <details class="fold vm-details"><summary>What stayed the same? {icon("more", 15)}</summary>
        <p>Each model had one attempt, the same request apart from the clock, high effort, 16 project tools and a fresh Virtual Matter 80 project in Europe. No repairs or feedback. One farm each cannot rank the models.</p>
        <p>{escape(notes["conditions"])}</p>
        <a class="text-link" href="/data/farm.json">Evidence for every check {icon("arrow", 15)}</a></details></section>"""
    return shell(
        "model",
        "Farm · Models",
        "GPT-6.3 Astra, Claude Opus 5.6 and Claude Sonnet 5.6 each built a playable voxel farm from one brief.",
        page,
        f"/media/farm/{next(iter(rows))}/arrival.jpg",
        route=route("model", "farm"),
    )


SIDES = (("outside", "Outside"), ("inside", "Inside"))


def bar(label, counts):
    spans = "".join(
        f'<span class="part-{kind} share-{n}">{n}</span>'
        for kind, n in zip(("win", "tie", "loss"), counts, strict=True)
        if n
    )
    words = "{} wins, {} ties, {} losses".format(*counts)
    return f'<div class="score-row"><b>{label}</b><div class="score-bar" role="img" aria-label="{label}: {words}">{spans}</div></div>'


def prop_figure(row, prop, record=""):
    """The drawing the judges saw, on a dark sheet, with the engine picture behind a switch."""
    model = row["model"]
    title = f"{PROPS[prop]} by {NAMES[model]}"
    if row["status"] == "built":
        drawn, engine = (f"/media/cutaway/{kind}{model}-{prop}.jpg" for kind in ("drawn-", ""))
        shot = f"""<a class="zoom" href="{drawn}" data-drawn="{drawn}" data-engine="{engine}" aria-label="Enlarge {title}"><img width="1280" height="520" loading="lazy"
          src="{drawn}" alt="{title}, whole on the left and cut open on the right"></a>"""
    else:
        shot = '<div class="no-prop">Did not build. It used a material that does not exist.</div>'
    return (
        f'<figure><figcaption><b class="by-{model}">{NAMES[model]}</b>{record}</figcaption>{shot}</figure>'
    )


def times(n):
    return "won 1" if n == 1 else f"won {n}"


def prop_page(answers, results):
    total = {m: [showcase.standing(results, m, side) for side, _ in SIDES] for m in showcase.CONTEST}
    order = sorted(showcase.CONTEST, key=lambda m: -sum(2 * w + t for w, t, _ in total[m]))
    games = sum(total[order[0]][0])
    leads = []
    for i, (_, label) in enumerate(SIDES):
        best = max(order, key=lambda m: total[m][i])
        leads.append(f"{label}, {SHORT[best]} won the most, with {total[best][i][0]} of {games}.")
    split = []
    for side, label in SIDES:
        votes = [[v[side] for v in row["judges"].values()] for row in results.values()]
        same = sum(a == b for a, b in votes)
        opposed = sum(a != b and "tie" not in (a, b) for a, b in votes)
        split.append(
            f"{label}: same verdict on {same} of {len(votes)} pairs, opposite winners on {opposed}."
        )
    sections = []
    for prop, name in PROPS.items():
        figures = ""
        for model in order:
            won = [showcase.standing(results, model, side, prop)[0] for side, _ in SIDES]
            record = f"<span>Outside {times(won[0])} of 3 · Inside {times(won[1])} of 3</span>"
            figures += prop_figure(answers[prop, model], prop, record)
        sections.append(
            f'<section class="prop-row"><h2>{name}</h2><div class="prop-four">{figures}</div></section>'
        )
    panels = "".join(
        f'<div><h3 class="by-{m}">{NAMES[m]}</h3>{"".join(bar(label, c) for (_, label), c in zip(SIDES, total[m], strict=True))}</div>'
        for m in order
    )
    judges = ""
    for m in order:
        cells = "".join(
            "<td>{} · {} · {}</td>".format(*showcase.standing(results, m, side, judge=judge))
            for judge in showcase.CUTAWAY_JUDGES
            for side, _ in SIDES
        )
        judges += f'<tr><th scope="row">{NAMES[m]}</th>{cells}</tr>'
    head = "".join(
        f'<th scope="col">{label}, by {judge}</th>'
        for judge in ("Opus 5.5", "GPT-6.2 Astra")
        for _, label in SIDES
    )
    haiku = "".join(prop_figure(answers[prop, "haiku"], prop) for prop in PROPS)
    rejected = {
        m: sum(answers[p, m]["engine"]["rejected"] for p in PROPS if answers[p, m]["status"] == "built")
        for m in order
    }
    lost = ", ".join(f"{SHORT[m]} {n}" for m, n in rejected.items())
    text = "Astra, Opus, Sonnet and Fable wrote the same six props from text alone. Each prop needed a believable inside."
    page = f"""<section class="cutaway">
      {heading("props", "Six props, cut open", text)}
      <div class="score-panel four"><div class="score-intro"><h2>Who won the most pairs?</h2>
        <p class="score-lead">{" ".join(leads)}</p>
        <p>Every model met the other three on all six props, {games} pairs each. Two judges compared unlabelled drawings, one from each maker. Neither was competing.</p>
        <p class="score-key"><i class="part-win"></i>Won <i class="part-tie"></i>Tied <i class="part-loss"></i>Lost</p></div>
        <div class="score-four">{panels}</div></div>
      <div class="compare-tools"><p>Whole on the left, cut open on the right</p>
        <div class="view-switch" data-js hidden role="group" aria-label="Picture type">
          <button type="button" aria-pressed="true" data-picture="drawn">Drawing</button>
          <button type="button" aria-pressed="false" data-picture="engine">In the engine</button></div></div>
      {"".join(sections)}
      <details class="fold vm-details"><summary>How we compared them {icon("more", 15)}</summary>
        <p>One answer per prop and model, with no pictures, tools, repairs or second tries. All got the same words. Astra ran in Codex CLI and the others in Claude Code, each at its default effort. This describes 24 answers. It cannot rank the models.</p>
        <p>Claude Opus 5.5 and GPT-6.2 Astra judged each pair twice, with the order swapped. A judge names a winner only when both readings agree. A model wins the pair when one judge names it and the other does not name its opponent. {" ".join(split)}</p>
        <table class="results-table by-judge"><thead><tr><th scope="col">Won · tied · lost</th>{head}</tr></thead><tbody>{judges}</tbody></table>
        <p>The judges saw the same drawings on a pale sheet, with a second cut from the side. The engine leaves unpainted cuts white. Some operations did not land there: {lost}. Most were soft-edged paint, which our brief offered but our kit could not apply. That fault is ours, and the judged drawings do not have it.</p>
        <p>The safe’s brief gave a depth that only fits a closed door, so every model missed its size.</p>
        <a class="text-link" href="/data/cutaway.json">Every judgement and measurement {icon("arrow", 15)}</a></details>
      <details class="fold vm-details"><summary>The first round, with Haiku 5.5 {icon("more", 15)}</summary>
        <p>On 24 December, Opus, Sonnet and Haiku answered the same briefs and Claude Fable 5.2 judged. Opus beat Sonnet on three outsides, tied one and lost two. Cut open, each won two and two tied. Both beat Haiku on all six props, so Haiku was not judged again. Its beehive never built. When Fable joined the contest, we replaced it as judge and judged every pair again.</p>
        <div class="prop-four">{haiku}</div></details></section>"""
    return shell(
        "model",
        "Six props, cut open · Models",
        "GPT-6.3 Astra, Claude Opus 5.6, Sonnet 5.6 and Fable 5.2 each built six voxel props with working insides from text.",
        page,
        f"/media/cutaway/drawn-{order[0]}-safe.jpg",
        route=route("model", "props"),
    )


def prop_card(p):
    """One design by one model. The model is named on every card."""
    return (
        f'<a class="prop" href="/media/props/{p["id"]}.jpg" data-prop="{p["id"]}">'
        f'<img loading="lazy" width="400" height="302" src="/media/prop-thumbs/{p["id"]}.jpg" alt="">'
        f"<b>{escape(p['label'])}</b><small>By {NAMES[p['model']]}</small></a>"
    )


def versus_card(p):
    """The same request answered by both models, whole and cut open."""
    sides = ""
    for key, side in (("opus", p), ("astra", p["astra"])):
        if "pair" in side:
            sheet = f"/media/props/{'' if key == 'opus' else 'astra-'}{p['id']}.jpg"
            shot = (
                f'<a href="{sheet}"><img loading="lazy" width="980" height="370" src="/media/prop-pairs/{key}-{p["id"]}.jpg" '
                f'alt="{escape(p["label"])} by {NAMES[key]}, whole and cut open"></a>'
            )
        else:
            shot = '<div class="no-prop">Not delivered</div>'
        sides += f'<figure><figcaption class="by-{key}">{NAMES[key]}</figcaption>{shot}</figure>'
    return f"""<article class="prop versus" data-prop="{p["id"]}"><h3>{escape(p["label"])}</h3><div class="versus-pair">{sides}</div></article>"""


def catalogue_page(doc):
    props = doc["props"]
    both = showcase.compared(props)
    alone = [p for p in props if "astra" not in p]
    study = doc["comparison"]

    def options(label, values):
        return f'<option value="">{label}</option>' + "".join(
            f'<option value="{escape(v)}">{escape(v.capitalize())}</option>' for v in values
        )

    families = options("All families", dict.fromkeys(p["fam"] for p in [*both, *alone]))
    materials = options("All materials", sorted({m[0] for p in props for m in p["mats"]}))
    text = (
        f"Claude Opus 5.6 made all {len(props)} of these props for Slab, a city built in Virtual Matter. "
        f"GPT-6.3 Astra made {len(both)} of the same props from the same request, so you can compare them."
    )
    checks = "".join(
        f'<tr><th scope="row">{label}</th><td>{escape(opus)}</td><td>{escape(astra)}</td></tr>'
        for label, opus, astra in study["table"]
    )
    notes = "".join(f"<p>{escape(n)}</p>" for n in study["notes"])
    page = f"""<section class="catalogue" data-catalogue>
      {heading("catalogue", "Slab prop catalogue", text)}
      <div class="prop-filters" data-js hidden>
        <input type="search" placeholder="Search name, part or note" aria-label="Search props" data-search>
        <select aria-label="Family" data-family>{families}</select>
        <select aria-label="Material" data-material>{materials}</select></div>
      <p class="prop-count" role="status">{len(props)} designs</p>
      <section class="prop-group"><h2>Opus and Astra, side by side</h2>
        <p>{len(both)} props. Each picture shows the whole prop, then the same prop cut open.</p>
        <div class="versus-grid">{"".join(map(versus_card, both))}</div></section>
      <section class="prop-group"><h2>Made by Claude Opus 5.6 only</h2>
        <p>{len(alone)} props with no second version yet.</p>
        <div class="prop-grid">{"".join(map(prop_card, alone))}</div></section>
      <details class="fold vm-details"><summary>How the two were compared {icon("more", 15)}</summary>
        <table class="results-table"><thead><tr><th scope="col">Across {len(both)} props</th><th scope="col">Opus</th><th scope="col">Astra</th></tr></thead>
          <tbody>{checks}</tbody></table>
        {notes}
        <p>These sheets are offline drawings. In the engine, bare metals shine more, and brass and bronze can look silver under an empty sky.</p>
        <a class="text-link" href="/data/props.csv" download>Every part and material, by model {icon("download", 14)}</a></details></section>"""
    return shell(
        "model",
        "Slab prop catalogue · Models",
        f"{len(props)} voxel props by Claude Opus 5.6, {len(both)} of them beside a GPT-6.3 Astra version.",
        page,
        "/media/prop-pairs/opus-tramcar.jpg",
        route=route("model", "catalogue"),
    )


def pages(farm, doc, answers, results, catalogue):
    yield "model/farm/index.html", farm_page(farm, doc)
    yield "model/props/index.html", prop_page(answers, results)
    yield "model/catalogue/index.html", catalogue_page(catalogue)
