"""A short, script-free account of the whole edition, with every number taken from its records."""

from html import escape as h

from .articles import article, link
from .core import digest, ident
from .field_article import floor_observations, links, table, town_outcomes
from .study import MODELS, STARTERS


def starter_counts(field):
    """Count worlds, not checks. Apply the railway review to both partial and complete results."""
    corrections = field["review"]["corrections"]
    groups = {key: {"n": 0, "rendered": 0, "any": 0, "all": 0} for key in STARTERS}
    for r in field["sessions"]:
        if r["task"] not in groups:
            continue
        group = groups[r["task"]]
        checks = dict(r["checks"])
        if change := corrections.get(r["id"]):
            checks[change["criterion"]] = change["reviewed"]
        passed = sum(value == "pass" for value in checks.values())
        group["n"] += 1
        group["rendered"] += int(r["render"] is True)
        group["any"] += int(passed > 0)
        group["all"] += int(bool(checks) and passed == len(checks))
    return groups


def inventory(folder, data):
    if not all(
        data.get(k)
        for k in (
            "field",
            "family",
            "axes",
            "starting_floor",
            "railway_review",
            "farm_pilot",
            "village_walking",
        )
    ):
        return None
    runs = data["runs"]
    studies = {
        "field": data["field"]["sessions"],
        "guide": data["axes"]["sessions"],
        "family": data["family"]["sessions"],
        "farm": data["farm_pilot"]["sessions"],
    }
    ids = [r.get("id") or r["run"] for rows in studies.values() for r in rows]
    models = {r["id"] for r in runs if r["kind"] == "model"}
    controls = {r["id"] for r in runs if r["kind"] == "fixture"}
    if (
        len(ids) != len(set(ids))
        or not set(ids) <= models
        or models & controls
        or len(models | controls) != len(runs)
    ):
        raise ValueError("Edition studies must describe separate model trials")
    return {
        "version": data["setup"]["version"],
        "latest_start_utc": max(r["started"] for r in runs),
        "trials": len(runs),
        "models": len(models),
        "controls": len(controls),
        "pilots": len(models - set(ids)),
        "experiments": len(data["experiments"]),
        "calls": sum(r["metrics"]["model_calls"] for r in runs),
        "allocations": {key: len(rows) for key, rows in studies.items()},
        "archive_manifest_sha256": digest((folder / "SHA256SUMS").read_bytes()),
    }


def example(data):
    """This motivates the diagnostic and is explicitly identified as the discovery sample."""
    (trial,) = (
        r
        for r in data["starting_floor"]["cases"]
        if r["workflow"] == "assembly" and r["model"] == "qwen3-4b" and r["seed"] == 716
    )
    if (
        trial["recorded"] != {"walk": "fail", "switch": "pass", "spin": "pass"}
        or trial["replayed"] != {"walk": "pass", "switch": "pass", "spin": "pass"}
        or trial["baseline"]["forward"] != trial["spawn"]
        or trial["diagnostic"]["forward"] != [0, 0, 4]
        or trial["spawn"] != [0, 0, 5]
        or "ground" not in trial["unchanged_views"]
        or "overview" in trial["unchanged_views"]
    ):
        raise ValueError("Revisit the opening example before describing its results")
    return ident(trial["run"])


def beacon_rows(report, models):
    return [
        (
            name,
            label,
            f"{row['complete_auto']} / {row['n']}",
            *(row["criteria"][action]["pass"] for action in ("walk", "spin", "switch")),
            row["distinct_sources"],
        )
        for k, name in models.items()
        for key, label in (("edits", "Primitive"), ("assembly", "Assembly"))
        for row in [report["signal"][k][key]]
    ]


def history_rows(field):
    rows = []
    for key, label in MODELS.items():
        g = field["evolving"][key]
        inc, prior = g["incoming"], g["preservation"]
        scheduled = sum(v for k, v in inc.items() if k != "manual")
        rows.append(
            (
                label,
                f"{inc['new_pass']} / {scheduled}",
                inc["still_failed"],
                inc["already_passed"],
                inc["lost"],
                inc["inconclusive"],
                f"{prior['pass']} / {sum(prior.values())}" if sum(prior.values()) else "No prior passes",
            )
        )
    return rows


def picture(key, title, alt, amended=False):
    base = "../" + ("field/floors/" if amended else "data/") + key + "/"
    return f"""<figure><a href="{base}play.html"><img src="{base}overview.png" width="960" height="600" alt="{h(alt)}"></a>
    <figcaption>{h(title)} · {link(base + "play.html", "Play this version")}</figcaption></figure>"""


def late_example(data):
    """Illustrate an observed sequence while retaining uncertainty at the end of the run."""
    for r in data["runs"]:
        config = r["configuration"]
        if (
            config.get("variant") != "field-v1"
            or config["task"] != "evolving"
            or config["model"] != "qwen3-4b"
            or config["sample_seed"] != 754
        ):
            continue
        from .study import state

        observed = [state(s["grade"], "npcs") for s in r["steps"][4:]]
        if observed != ["fail", "pass", "pass", "fail", "unobserved", "unobserved"]:
            return ""
        key = "../index.html#history/" + ident(r["id"]) + "/"
        return f"""<p>Some checks passed late. In the Qwen3 4B town at seed 754, we asked for moving townspeople on turn five. Too few were visible to pass. The check passed on turns six and seven, then failed on turn eight. The final two tests were inconclusive. The fixed camera limits what the test can see.</p>
        {links((key + "5-npcs", "Original request"), (key + "6-npcs", "First pass"), (key + "8-npcs", "Later failure"), (key + "10-npcs", "Final observation"))}"""
    return ""


def render(data):
    size = data["edition"]
    counts = size["allocations"]
    field = data["field"]
    starter = size["starter_tasks"]
    names_by_task = {k: data["tasks"][k]["title"] for k in STARTERS}
    key = example(data)
    assembly = next(
        g
        for g in data["starting_floor"]["groups"]
        if g["model"] == "qwen3-4b" and g["workflow"] == "assembly"
    )
    axes = data["axes"]["tasks"]
    farm = data["farm_pilot"]["coverage"]
    js, lua = farm["threejs"], farm["virtualmatter"]
    names = ("Model", "Kit", "All three", "Walk", "Rotate", "Switch", "Distinct files")
    lead = "At eye level, these two worlds looked identical. From above, you can see why only one player could walk."
    grade = data["railway_review"]
    walk = [r for r in data["village_walking"] if "run" in r and "spawn" in r]
    body = f"""<div class="edition-comparison">
    {picture(key, "Original · 2 of 3 checks", "Character floating over water below the beacon")}
    {picture(key, "Supplied floor · 3 of 3", "Same view with a teal platform under the character", True)}
    </div>
    <p>In Qwen3 4B’s original build, the light rotated and the switch worked. Pressing W twice left the player suspended over the water. We added a three-meter square underfoot and repeated the test. The player moved a meter. Only the original counts toward the model’s score.</p>
    <p>{
        floor_observations(data["starting_floor"])
    } We kept the original scores for all 60 beacon trials.</p>
    <p class="caution">We picked this example from the first 15 builds, which prompted our follow-up. Across the ten Qwen3 4B assembly trials, {
        assembly["changes"]["new"]
    } passed all three tests only with our help. Those new passes came from {
        assembly["distinct_new"]
    } distinct original files. Different seeds can produce identical output.</p>
    {
        links(
            ("../index.html#floor/" + key, "Compare both camera views"),
            ("../field/starting-floor.csv", "All 60 replays"),
            ("../STARTING_FLOOR.md", "Replay method"),
        )
    }

    <section><h2>What did we test?</h2>
    <p>MatterBench records how AI agents build and edit interactive 3D scenes. This edition contains <strong>{
        size["models"]
    } model trials</strong> and {size["controls"]} authored controls across {
        size["experiments"]
    } experiments. We tested specific actions in a local Three.js player. Virtual Matter coverage ends at offline Lua parsing. We cannot rank the two environments.</p>
    <p>{
        h(data["setup"]["sponsor"])
    } makes Virtual Matter and ran this study. Each design has its own sample and question. We kept failures, blocked runs and repeated outputs. We excluded replays from the trial count.</p>
    {
        table(
            "Where the trials come from",
            ("Study", "Model trials", "Question"),
            [
                ("Field study", counts["field"], "Can agents build and revise worlds?"),
                ("Coordinate guidance", counts["guide"], "Does a clearer guide help?"),
                ("Second model family", counts["family"], "Do the kit results repeat?"),
                ("Litterbox Two", counts["farm"], "What can source checks tell us?"),
                ("Earlier pilots", size["pilots"], "Where did the first tests fail?"),
            ],
        )
    }
    {
        links(
            ("../index.html#tasks", "Seven task briefs"),
            ("../index.html#explore", "Browse every trial"),
            ("../pilots/index.html", "Pilot results"),
        )
    }</section>

    <section><h2>Did the larger kit help?</h2>
    <p>Signal Rock asks for a walkable island with a rotating light and a working switch. A pass requires all three behaviors in one trial. The primitive kit permits 12 basic edits. The assembly kit permits 40 commands, supplies structures and describes the beam thresholds. Both include the player and controls.</p>
    {table("Primary test · Ten paired seeds per model", names, beacon_rows(field, MODELS))}
    <p>The primary result is “All three.” The action columns count individual passes out of ten. The final column counts distinct source files, including rejected output. A working light can still leave the player stranded.</p>
    <p>The field study also changed the context window. We ran a second exploratory comparison at a common 8,192-token limit on fresh seeds, adding a model outside the Qwen family.</p>
    {
        table(
            "Separate follow-up · Ten new paired seeds per model",
            names,
            beacon_rows(data["family"], data["family"]["models"]),
        )
    }
    <p>Ten attempts on one brief give a narrow view. One more pass changes a rate by ten percentage points. The kit differences bundle several changes. The individual reports give the intervals, repeated sources and action counts.</p>
    {
        links(
            ("../field/index.html#signal", "Field study"),
            ("../family/index.html", "Family comparison"),
            ("../index.html#field/signal", "Play matched outputs"),
        )
    }</section>

    <section><h2>From a visible scene to a working game</h2>
    <p>We gave each model five attempts at each of four larger tasks with the assembly kit. The lighthouse test checks a rotating beam, entry, stairs and access to a balcony. The village test checks one route into two houses. The different numbers of checks make direct comparisons between tasks difficult.</p>
    {
        table(
            "Reviewed outcomes · 15 trials per task",
            ("Task", "Rendered", "Passed at least one check", "Passed every check"),
            [(names_by_task[k], row["rendered"], row["any"], row["all"]) for k, row in starter.items()],
        )
    }
    <p>These are automated checks only. The table includes the railway corrections described below. A missed route can hide a working feature. We did not score visual quality or player enjoyment.</p>
    {
        links(
            ("../field/index.html#starters", "Results by model"),
            *[("../index.html#field/" + k, names_by_task[k]) for k in STARTERS],
        )
    }</section>

    <section><h2>What if only the instructions changed?</h2>
    <p>We added a paragraph about height and depth for Qwen3 4B and tested ten fresh seeds per brief with each guide. We checked whether a surface supported the player at the start. A supported start can still leave the player stuck.</p>
    {
        table(
            "Original versus clarified guide · Supported starts out of ten",
            ("Brief", "Original", "Clarified", "Original only", "Clarified only"),
            [
                (
                    name,
                    g["base"]["support"]["pass"],
                    g["axes"]["support"]["pass"],
                    g["joint"]["base_only"],
                    g["joint"]["axes_only"],
                )
                for t, name in [("signal", "Signal Rock"), ("village", "Fishing Village")]
                for g in [axes[t]]
            ],
        )
    }
    {
        links(
            ("../axes/index.html", "Guide comparison"),
            ("../index.html#axes/village", "Check the coordinates"),
        )
    }</section>

    <section><h2>What survived ten edits?</h2>
    <p>{town_outcomes(field)}</p>
    <p>Each model developed five towns over ten requests. We tested new requirements against both the previous and current worlds. A new pass means the feature failed before the edit and worked afterward.</p>
    {
        table(
            "New requests and previously working features",
            (
                "Model",
                "Gained",
                "Still failed",
                "Already worked",
                "Lost",
                "Unknown",
                "Previous passes kept",
            ),
            history_rows(field),
        )
    }
    <p>Gained uses all scheduled automatic checks on new requests. A check that passed before could keep working or be lost. Missing observations count as unknown. The final column tracks earlier requirements that passed on the preceding turn. Repeated checks within a project are related.</p>
    {late_example(data)}
    {
        links(("../field/clients.html", "Did both players move? See the two-client recheck"))
        if data.get("peer_review")
        else ""
    }
    {
        links(
            ("../index.html#field/evolving", "Explore the timelines"),
            ("../field/incoming.csv", "New requests"),
            ("../field/preservation.csv", "Earlier passes"),
            ("../field/timing.csv", "When checks first passed"),
        )
    }</section>

    <section><h2>Where the tests can go wrong</h2>
    <p><strong>Railway correction.</strong> The first grader credited {
        grade["recorded"]
    } of 15 builds for descending. Their players started underground and never moved. We checked every step of all 15 paths. {
        grade["rechecked"]
    } showed a supported descent. The downloadable records preserve the original decisions alongside the corrections.</p>
    <p><strong>Missed routes.</strong> In {sum(r["first_moves"] == 0 for r in walk)} of {
        len(walk)
    } rendered villages, no movement key moved the player from spawn. A fixed sequence can also fail in a working world. Moving an authored village 1.5 m east left both houses reachable and made the fixed test fail.</p>
    {
        links(
            ("../index.html#descent", "Replay the descent test"),
            ("../index.html#walk", "Inspect walking paths"),
            ("../index.html#validation", "Try the grader controls"),
        )
    }</section>

    <section><h2>Litterbox Two</h2>
    <p>The farm brief calls for three moving animals, a refillable feeding station and a cow that comes back to eat. We asked for five JavaScript and five Lua submissions. The parsers accepted {
        js["syntax"]["pass"]
    } of five JavaScript files and {
        lua["syntax"]["pass"]
    } of five Lua files. We observed a nonuniform browser frame in {
        js["frame"]["pass"]
    } of five JavaScript trials. We have no Lua runtime observations.</p>
    <p>Parsing or drawing a frame cannot establish feeding behavior. The playable farm is a separate authored example of the test procedure. No model received credit for its behavior.</p>
    {
        links(
            ("../index.html#farm", "Farm prompt and source"),
            ("../farm/index.html", "Play the authored farm"),
            *(
                [("../farm/watch.html", "Watch both meals")]
                if data.get("farm_reference", {}).get("recording")
                else []
            ),
            ("../FARM_PROTOCOL.md", "Test procedure"),
        )
    }</section>

    <section id="cite"><h2>Reproduce or cite this edition</h2>
    <p>{h(data["setup"]["sponsor"])} · MatterBench v{h(size["version"])} · December 2026 · {
        size["trials"]
    } recorded trials · {
        size["calls"]
    } model calls. The dataset includes the experiment archives listed in the checksum file. This identifier is its SHA-256 digest.</p>
    <p><code>{h(size["archive_manifest_sha256"])}</code></p>
    {
        links(
            ("../SHA256SUMS", "Archive checksums"),
            ("../checks.csv", "Check history"),
            ("../calls.csv", "Model calls"),
            ("../COLUMNS.md", "Data dictionary"),
            ("../REPRODUCIBILITY.md", "Setup instructions"),
        )
    }
    </section>"""
    return article(
        "What a screenshot can’t tell you", "MatterBench results · December 2026", lead, body, data
    )
