"""A script-free, printable presentation of the prespecified study endpoints."""

from html import escape as h

from .articles import article, link
from .study import MODELS, STARTERS, STATES, TIMING
from .core import requirements


def table(title, columns, rows):
    heads = "".join(f'<th scope="col">{h(c)}</th>' for c in columns)
    body = []
    for row in rows:
        assert len(row) == len(columns)
        cells = "".join(f"<td>{h(str(value))}</td>" for value in row[1:])
        body.append(f'<tr><th scope="row">{h(str(row[0]))}</th>{cells}</tr>')
    return f"""<div class="scroll" tabindex="0" role="region" aria-label="{h(title)}"><table>
    <caption>{h(title)}</caption><thead><tr>{heads}</tr></thead><tbody>{"".join(body)}</tbody>
    </table></div>"""


def links(*items):
    return '<div class="readlinks">' + "".join(link(url, title) for url, title in items) + "</div>"


def outcomes(hist):
    return " / ".join(str(hist[k]) for k in STATES)


def signal(report, family=False):
    models = report["models"] if family else MODELS
    seeds = "901–910" if family else "711–720"
    route = "../index.html#family" if family else "../index.html#field/signal"
    filename = "pairs.csv" if family else "signal-pairs.csv"
    change = "The context budget stayed fixed." if family else "The context budget also changed."
    rows, pairs, checks = [], [], []
    for key, model in models.items():
        group = report["signal"][key]
        for kit, title in (("edits", "Primitive"), ("assembly", "Assembly")):
            g = group[kit]
            low, high = g["wilson95"]
            checks.append((model, title, *(outcomes(g["criteria"][k]) for k in ("walk", "spin", "switch"))))
            rows.append(
                (
                    model,
                    title,
                    f"{g['complete_auto']} / {g['n']}",
                    f"{100 * low:.1f}–{100 * high:.1f}%",
                    g["renders"],
                    g["distinct_sources"],
                )
            )
        pairs.append(
            (
                model,
                group["edits_only"],
                group["assembly_only"],
                group["both"],
                group["neither"],
                f"{group['difference_pp']:+g} pp",
            )
        )
    return f"""<section id="signal"><div class="eyebrow">01 / Signal Rock</div>
    <h2>Did the kit affect the chance of finishing?</h2>
    <p>Each model got the same task at ten seeds with each interface. The player had to walk, see the beam rotate and switch the light off and back on. All three checks had to pass in the same trial.</p>
    {table(f"Per condition, seeds {seeds}", ("Model", "Kit", "All three", "95% interval", "Rendered", "Distinct files"), rows)}
    <p>Counts include all scheduled trials. Distinct files use final source hashes. The Wilson intervals describe the individual proportions under a binomial model. Repeated outputs and shared infrastructure limit how far those intervals generalize.</p>
    {table("Same-seed pairs meeting all checks", ("Model", "Primitive only", "Assembly only", "Both", "Neither", "Difference"), pairs)}
    <p>Difference is assembly minus primitive in percentage points. A pair falls under “Neither” if neither run verified all three checks, including missing observations. Matching seed numbers does not make random choices identical.</p>
    {table("Individual checks, shown as pass / fail / unobserved", ("Model", "Kit", "Walk", "Rotate", "Switch"), checks)}
    <p class="caution">The assembly condition changed the available parts, command limit, grammar and guide together. {change} These measurements cannot isolate the effect of any single change.</p>
    {links((route, "See every seed"), (filename, "Download all pairs"))}</section>"""


def starters(report, tasks, walking, review=None):
    rows = []
    details = []
    for key in STARTERS:
        task = tasks[key]
        title = task["title"]
        items = [report["starters"][model][key] for model in MODELS]
        for name, g in zip(MODELS.values(), items, strict=True):
            median = g["median_seconds"]
            rows.append(
                (
                    title,
                    name,
                    g["renders"],
                    g["complete_auto"],
                    "Unknown" if median is None else f"{median:g} s",
                )
            )
        criteria = [r for r in requirements(task) if r["probe"] != "review"]
        correction = ""
        changed = set()
        if key == "railway" and review:
            changed = {r["run"] for r in review["cases"] if r["changed"]}
            correction = (
                f"<p><strong>Grading correction.</strong> The original test credited {review['recorded']} "
                "builds for ending underground. All three started there and never moved. We checked every "
                f"route again. {review['rechecked']} of {len(review['cases'])} descended. The table shows "
                "the reviewed counts. The original field tables and archives preserve the recorded grades.</p>"
                + links(
                    ("../index.html#descent", "Step through the routes"),
                    ("railway-positions.csv", "Player positions"),
                    ("railway-review.json", "Review data"),
                )
            )
        data = []
        for r in criteria:
            counts = []
            for g in items:
                c = dict(g["criteria"][r["id"]])
                if r["id"] == "descend":
                    removed = len(changed.intersection(g["ids"]))
                    c["pass"] -= removed
                    c["fail"] += removed
                counts.append(outcomes(c))
            data.append((r["criterion"], *counts))
        other = len(requirements(task)) - len(criteria)
        details.append(
            f"<h3>{h(title)}</h3><p>{h(task['turns'][0]['prompt'])}</p>"
            + correction
            + table(
                f"{title} · Pass / fail / unobserved, five trials per model",
                ("Behavior", "0.5B", "1.5B", "4B"),
                data,
            )
            + f'<p class="caution">{other} additional criteria require human review. '
            + link("../index.html#field/" + key, "Inspect these trials")
            + "</p>"
        )
        if key == "village" and walking:
            scenes = [t for t in walking if "run" in t and "spawn" in t]
            blocked = sum(t["first_moves"] == 0 for t in scenes)
            details.append(
                f"<p><strong>Follow-up check.</strong> In {blocked} of {len(scenes)} rendered villages, "
                "none of the four walking keys moved the player from the start. In a separate authored case, "
                "moving the whole village 1.5 m east preserved both walking paths and failed the original "
                "interior test. We ran this diagnostic after seeing the results and kept the original grades.</p>"
                + links(
                    ("../index.html#walk", "Explore walking maps"), ("village-walking.json", "Path data")
                )
            )
    return f"""<section id="starters"><div class="eyebrow">02 / Four starter tasks</div>
    <h2>Which behaviors worked?</h2>
    <p>Each model used the assembly kit for five seeds per task. The supplied player implements movement and interactions such as train rides, shared pickups and restart. The model chooses geometry, locations and markers. A sparse build can pass a check, and a valid alternative layout can miss our fixed route.</p>
    {table("Per five sessions, seeds 731–735", ("Task", "Model", "Rendered", "All automated", "Median time"), rows)}
    <p>Elapsed time includes local inference, loading and evaluation. An automated pass covers only the named checks. Unobserved means the test lacked evidence from a running, rendered session. Human review is separate.</p>
    {"".join(details)}
    {links(("checks.csv", "Final checks"), ("../index.html#validation", "Test the grader"))}</section>"""


def town_outcomes(report):
    models = report["evolving"]
    rendered = sum(g["rendered"] for g in models.values())
    turns = sum(g["n"] * 10 for g in models.values())
    rejected = sum(g["editor"]["rejected"] for g in models.values())
    group = models["qwen3-4b"]["final"]
    checks = group["criteria"]
    return (
        f"The player rendered {rendered} of {turns} requested town versions. "
        f"The editor rejected {rejected} batches. On turn ten, the lighting switch worked in "
        f"{checks['night']['pass']} of {group['n']} Qwen3 4B towns. "
        f"Moving townspeople passed the visibility test in {checks['npcs']['pass']}, "
        f"and two clients saw each other move in {checks['join']['pass']}. "
        "The kit provides the lighting switch, patrol motion and communication between pages. "
        "The model chooses which features to enable and where to place the objects."
    )


def history(report):
    incoming, survival, timing, rejected = [], [], [], []
    for k, name in MODELS.items():
        g = report["evolving"][k]
        editor = g["editor"]
        rejected.append(
            (
                name,
                editor["rejected"],
                editor["projects_affected"],
                editor["reasons"].get("Too many dynamic lights", 0),
            )
        )
        x = g["incoming"]
        timing.append((name, *(g["timing"][category] for category in TIMING)))
        incoming.append(
            (name, x["new_pass"], x["already_passed"], x["lost"], x["still_failed"], x["inconclusive"])
        )
        y = g["preservation"]
        survival.append(
            (
                name,
                sum(y.values()),
                y["pass"],
                y["fail"],
                y["unobserved"],
                f"{g['rendered']} / {g['n'] * 10}",
            )
        )
    return f"""<section id="edits"><div class="eyebrow">03 / Evolving World</div>
    <h2>Did a requested edit lead to a new behavior?</h2>
    <p>Five towns per model received ten sequential prompts each. At each change we applied the incoming tests to the versions immediately before and after the edit. A new pass means a visible failure became a verified pass.</p>
    <p>{town_outcomes(report)}</p>
    {table("Incoming checks, turns 2–10, seeds 751–755", ("Model", "New pass", "Already passed", "Lost", "Still failed", "Unknown"), incoming)}
    <p>There are 35 automated opportunities per model. Missing evidence on either version leaves the comparison unknown. Each model also had 25 incoming criteria that require human review.</p>
    {table("Previously passed checks at the following turn", ("Model", "Prior passes", "Kept", "Lost", "Unknown", "Rendered turns"), survival)}
    <h3>Which edits could the kit accept?</h3>
    {table("Editor rejections · 50 scheduled turns per model", ("Model", "Batches rejected", "Projects affected", "Over beam limit"), rejected)}
    <p>The assembly guide allows up to eight rotating beams in a scene. Exceeding that limit rejects the entire batch. The last accepted scene carries forward. A project can encounter the same limit on several turns. The <a href="../edits.csv">edit table</a> records each rejection reason.</p>
    <p class="caution">Each project is one session. Successive turns depend on the same project and can revisit the same behavior. A rejected edit leaves the previous committed state available at the next request.</p>
    <h3>Did a failed feature work later?</h3>
    <p>We examined this question after seeing a late pass in one town. We followed each automatic check from the turn that requested it through turn ten. A later pass needs an observed failure on the requested turn and at least one later success. It earns no credit on the original turn.</p>
    {table("Exploratory follow-up · 35 checks per model", ("Model", "Passed on request", "Passed later", "Always failed", "Incomplete follow-up", "Unknown at request"), timing)}
    <p>Passed on request includes features that already worked. Always failed requires a test on every remaining turn. Incomplete follow-up means an initial failure with gaps and no later confirmed pass. An unknown first observation stays separate. Earlier requests have more time to recover. These counts cannot establish what caused a change.</p>
    {links(("../index.html#field/evolving", "Explore the timelines"), ("incoming.csv", "Incoming checks"), ("preservation.csv", "Previous passes"), ("timing.csv", "First observed passes"))}</section>"""


def source(report):
    rows = []
    feature = ""
    if read := report["source"].get("inspection"):
        rid = h(read["id"])
        feature = f"""<h3>{h(read["title"])}</h3>
        <figure><img src="../data/{rid}/overview.png" alt="{h(read["alt"])}" loading="lazy">
        <figcaption>Qwen3 4B · Three.js · Seed {read["seed"]} · Original browser capture</figcaption></figure>
        <p>{h(read["text"])}</p>
        {links((f"../index.html#task/{rid}", "Inspect seed 771"), (f"../data/{rid}/main.js.txt", "Read the JavaScript"))}"""
        if lua := read.get("lua"):
            href = f"../data/{lua['id']}/World.lua.txt"
            feature += f"<p>{h(lua['text'])}</p>{links((href, 'Read the paired Lua file'))}"
    for k, name in (("threejs", "Three.js · JavaScript"), ("virtualmatter", "Virtual Matter · Lua")):
        d = report["source"][k]
        rows.append((name, *(outcomes(d[c]) for c in ("syntax", "runtime", "render"))))
    return f"""<section id="source"><div class="eyebrow">04 / Source diagnostic</div>
    <h2>How far did direct code generation get?</h2>
    <p>Qwen3 4B received the same Signal Rock request on both targets and the corresponding technical guide. Each target had five seeds and no assembly kit.</p>
    {table("Pass / fail / unobserved, seeds 771–775", ("Target", "Syntax", "Clean runtime", "Frame detected"), rows)}
    <p>Only JavaScript entered a browser. The stock Lua parser cannot test Virtual Matter APIs. A frame check can detect a nonuniform image without any player interaction.</p>
    {links(("../index.html#field/source", "Inspect both files"), ("source-pairs.csv", "Paired records"))}{feature}</section>"""


def floor_observations(replay):
    """Count changed movement and identical captures on the same scenes."""
    amended = [r for r in replay["cases"] if r["amended_sha256"]]
    moved = [r for r in amended if r["recorded"]["walk"] == "fail" and r["replayed"]["walk"] == "pass"]
    identical = sum("ground" in r["unchanged_views"] for r in moved)
    gained = sum(g["changes"]["new"] for g in replay["groups"])
    return (
        f"We added a floor in {len(amended)} scenes. The walking check changed from fail to pass "
        f"in {len(moved)}. In {identical} of those, the eye-level screenshot stayed byte-for-byte identical. "
        f"The added floor brought {gained} builds up to three passes."
    )


def starting_floor(replay):
    if not replay:
        return ""
    rows = []
    for group in replay["groups"]:
        loc = group["placement"]
        rows.append(
            (
                MODELS[group["model"]],
                "Primitive" if group["workflow"] == "edits" else "Assembly",
                loc["no_floor"] + loc["different_height"],
                group["recorded"]["all"]["pass"],
                group["replayed"]["all"]["pass"],
                group["changes"]["new"],
                group["distinct_new"],
                group["changes"]["lost"],
                group["changes"]["unobserved"],
            )
        )
    return f"""<section id="floor"><div class="eyebrow">Follow-up replay · Same 60 beacons</div>
    <h2>Who supplied the floor?</h2>
    <p>After inspecting the first 15 outputs, we tested what would happen if the player started on a solid surface. For each unsupported starting point, we added one visible 3 m square floor at the player's feet. We repeated the checks on those copies. Supported builds stayed unchanged. We kept missing observations in the denominator.</p>
    <p>{floor_observations(replay)}</p>
    {table("All three checks passing out of ten trials per row", ("Model", "Kit", "Floor added", "Original", "Replay", "New", "Distinct new sources", "Lost", "Unobserved"), rows)}
    <p class="caution">The distinct source count uses the original scene hashes of newly passing trials. Repeated outputs stay in the counts. The supplied floor does some of the work the model was asked to do. Any new passes count only in this diagnostic. The regular study results remain unchanged.</p>
    {links(("../index.html#floor", "Compare original and replay"), ("../STARTING_FLOOR.md", "Replay protocol"), ("starting-floor.csv", "Per-trial counts"), ("starting-floor.json", "Replay evidence"))}</section>"""


def render(data):
    study = data["field"]
    n = study["totals"]
    lead = (
        f"{n['sessions']} sessions with three language models. We tested a small beacon, four starter worlds, "
        "a town that changes over ten turns and a pair of source formats."
    )
    body = f"""<p>We ran {n["controlled"]} controlled Three.js sessions and {n["source"]} separate code submissions.
    We recorded {n["calls"]} model calls. The controlled player displayed a frame in {n["controlled_renders"]} of {n["controlled_snapshots"]} recorded turns.
    We report earlier pilots, authored controls, the farm and the two follow-up experiments separately.</p>
    <p>All three models ran locally on one Apple M1 host. The models were Qwen2.5-Coder 0.5B and 1.5B and Qwen3 4B Instruct 2507. We fixed the design in the project history before sampling. The same team ran the tests and rechecked the exported evidence.</p>
    {links(("#signal", "Beacon"), ("#starters", "Starter tasks"), ("#edits", "Ten turns"), ("#source", "Source"), ("#data", "Data"))}
    {signal(study)}{starting_floor(data.get("starting_floor"))}{starters(study, data["tasks"], data.get("village_walking"), data.get("railway_review"))}{history(study)}{source(study)}
    {links(("clients.html", "Check movement from both players’ viewpoints")) if data.get("peer_review") else ""}
    <section id="data"><h2>Data and reproduction</h2>
    <p>Every planned seed remains in the tables. Review the protocol for decoding settings, stopping rules, routing and known limitations. Sessions are the unit of allocation. A missing measurement never counts as a verified success.</p>
    {links(("../FIELD_PROTOCOL.md", "Study protocol"), ("../field-plan.json", "Allocation plan"), ("results.json", "Results JSON"), ("sessions.csv", "Every session"), ("../index.html#field/data", "All data and code"))}
    <p class="caution">Study revision <code>{h(study["revision"])}</code></p></section>"""
    return article("Building interactive worlds", "Field study 01 · December 2026", lead, body, data)


def family_report(data):
    report = data["family"]
    lead = "We repeated the beacon task with Qwen2.5-Coder 1.5B and SmolLM2 1.7B. Each model had the same context and output limits across two toolkits."
    rows = []

    def show(value):
        return "Unknown" if value is None else f"{value:g}"

    for key, model in report["models"].items():
        for kit, title in report["kits"].items():
            g = report["signal"][key][kit]
            rows.append(
                (model, title, show(g["median_seconds"]), show(g["median_input"]), show(g["median_output"]))
            )
    body = f"""<p>All models in the original study belong to the same family. We added a general instruction model from a different family to test whether the same pattern appeared. The 40 allocations used new seeds, one call per attempt, no repairs, 8,192 context tokens and at most 1,400 output tokens.</p>
    {signal(report, True)}
    <section><h2>Comparing the changes</h2>
    <p>Subtracting the Qwen change from the SmolLM2 change gives <strong>{report["change_difference_pp"]:g} percentage points</strong>. Each individual attempt contributes ten percentage points to its condition. This small, exploratory sample uses one brief. An equal count cannot establish equivalent ability.</p>
    {table("Medians across all ten scheduled trials", ("Model", "Kit", "Seconds", "Input tokens", "Output tokens"), rows)}
    <p>We omit a median if any measurement is missing. The models differ in size, training, specialization and tokenizer. Wall time includes loading files and browser checks. These are local CPU runs with no dollar-cost estimate.</p>
    <p>We designed this comparison after inspecting early field trials. It has a smaller assembly context than the main field study. The estimates remain separate.</p>
    {links(("../FAMILY_PROTOCOL.md", "Protocol"), ("../family-plan.json", "Allocation plan"), ("results.json", "Results JSON"), ("sessions.csv", "Every trial"), ("../index.html#family", "Interactive view"))}</section>"""
    return article(
        "Does the toolkit result carry over?", "Model families · Exploratory follow-up", lead, body, data
    )
