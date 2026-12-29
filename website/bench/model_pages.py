"""One brief per page. Retain every model attempt and label its actual harness and engine."""

from html import escape
from itertools import combinations

from icons import icon
from matterbench.model_trials import EFFORT_INPUTS, EFFORT_PAIRS, GUESTS, PLATFORM_PAIRS
from matterbench.virtual_matter import counts
from native import COPY, LABELS, PHONE, TASKS, cell, picture, route, tasks, views
from render import chart, duration, controls_bar, playback, shell

VIEWS = """<div class="view-switch" data-js hidden role="group" aria-label="Camera view">
    <button type="button" aria-pressed="true" data-pose="player" title="In-game overview">Overview</button>
    <button type="button" aria-pressed="false" data-pose="walk" title="In-game arrival">Arrival</button>
    <button type="button" aria-pressed="false" data-pose="overview" title="Editor overview">Editor</button>
    <button type="button" aria-pressed="false" data-pose="first" title="First creator capture">First capture</button>
</div>"""
AUTHORS = ("astra", "opus", "sonnet", "fable", "nemo")
LABELS_SHORT = ("Astra", "Opus", "Sonnet", "Fable", "Nemo")
TITLES = ("GPT-6.3 Astra", "Claude Opus 5.6", "Claude Sonnet 5.6", "Claude Fable 5.2", "NemoChonk-Nano")


def model_selector():
    options = "".join(
        f'<option value="{AUTHORS[a]}-{AUTHORS[b]}">{LABELS_SHORT[a]} / {LABELS_SHORT[b]}</option>'
        for a, b in combinations(range(len(AUTHORS)), 2)
    )
    return f"""<select class="model-select" aria-label="Models to compare" data-js hidden>
      <option value="all">All models</option>{options}</select>"""


def baselines(task, trials, doc):
    if task == "knocker":
        row = doc["runs"][0]
        return dict(
            id=row["id"],
            elapsed_s=row["seconds"],
            timeout=False,
            model=row["model_id"],
            harness=row["setup"]["harness"],
            effort="xhigh",
            build=doc["server"],
            status=row["status"],
            edit=row["edit"],
            note="The ring started 32.8 mm off its expected position. Playback is unscored.",
            trace=next(r for r in doc["traces"] if r["id"] == row["playback"]),
        )
    return trials["astra-" + task]


def fact(key, html):
    return f"<div><dt>{key}</dt><dd>{html}</dd></div>"


def header(row, index, badge):
    version = row["build"]
    guest = row.get("guest_build", version)
    playback = f" · Player {guest}" if guest != version else ""
    tool = {"astra": "Codex CLI", "nemo": "95B-A7B · 24K context"}.get(AUTHORS[index], "Claude Code")
    return f"""<div class="result-head">
      <div><h2>{TITLES[index]}</h2><span class="detail-note">{tool}</span></div>
      {badge}
    </div><div class="model-build"><span>Virtual Matter {version}{playback}</span></div>"""


def missing(label):
    return f"""<div class="view no-build">{icon("model", 30)}<strong>{escape(label)}</strong></div>"""


def duration_text(row):
    if "interruption" in row:
        return "≈" + duration(row["elapsed_s"])
    return "Time limit" if row["timeout"] else duration(row["elapsed_s"])


def no_submission_facts(row):
    """Keep the loop stop visible without implying a failed play or physics check."""
    rounds = sum(row["tools"].values())
    return (
        fact("Actions", f"{rounds}/160")
        + fact('Files<span class="fact-extra"> written</span>', "0")
        + fact("Time", duration_text(row))
    )


def context_link(row):
    path = route("harness/context", row["task"])
    return f'<a class="play-world" href="{path}">Compare 24K vs 128K {icon("arrow", 14)}</a>'


def world_card(row, i, *, platform=False, effort=False, player=True):
    built = row["status"] == "built"
    title = escape(row["title"])
    text, status = "No build", "pending"
    if built:
        good, total = counts(row)
        text = f"{good}/{total} verified"
        status = "pass" if good == total else "partial"
    if row.get("guest_pending"):
        text, status = "No host score", "pending"
    badge = f'<strong class="badge {status}">{text}</strong>'
    model = TITLES[0] if platform or effort else TITLES[i]
    if effort:
        model += " · " + row["effort"].capitalize() + " effort"
    if built:
        age = duration(row["frames"]["first.jpg"]["elapsed_s"])
        capture = "First editor capture" if effort else "First capture"
        scene = (
            picture(
                row,
                player=player,
                author=("Iteration " + row["build"].split(".")[0] if platform else model),
            )
            + f'<span hidden class="capture-age" data-age>{capture} · {age}</span>'
        )
        if row.get("guest_pending"):
            link = f'<a class="play-world" href="#results" data-reveal="results">Host unavailable {icon("more", 14)}</a>'
        else:
            link = f'''<a class="play-world" target="_blank" rel="noopener noreferrer" href="{row["play"]}"
          aria-label="Play {title} by {model} in Virtual Matter in a new tab">{icon("play", 15)} Play <span>{title}</span>{icon("arrow", 14)}</a>'''
    else:
        # A failed run has a single observation of the editor. It has no guest cameras.
        src = f"/media/vm/{row['id']}/end.jpg"
        alt = f"{model}, final editor view with only the starter objects"
        scene = f'''<div class="view">
          <img class="end-frame" width="1280" height="720" src="{src}" alt="{alt}">
          <span class="capture-age">Starter scene only</span>
          <a class="enlarge square" href="{src}" aria-label="Enlarge final editor view for {model}">{icon("expand", 20)}</a>
        </div>'''
        link = context_link(row)
    if built:
        facts = (
            fact("Voxels", cell(row["checks"]["medium"]))
            + fact("Touch", cell(row["checks"]["touch"]))
            + fact("Time", duration_text(row))
        )
    else:
        facts = no_submission_facts(row)
    if effort:
        caption = '<strong class="caution">Interrupted</strong>' if "interruption" in row else "Completed"
        top = f"""<div class="result-head">
          <div><h2>{row["effort"].capitalize()} effort</h2><span class="detail-note">{caption}</span></div>{badge}
        </div>"""
    elif platform:
        number = row["build"].split(".")[0]
        top = f"""<div class="result-head">
          <div><h2>Iteration {number}</h2><span class="detail-note">{row["tool_count"]} of 49 voxel tools</span></div>{badge}
        </div>"""
    else:
        top = header(row, i, badge)
    return f'''<article class="result side-{i}" data-author="{AUTHORS[0 if platform or effort else i]}" data-case="{row["id"]}" data-title="{model} · {title}">
      {top}
      <div class="model-scene">{scene}</div>
      <dl class="facts">{facts}</dl>{link}</article>'''


def phone_views(row, label):
    local = row.get("guest_pending") and "replay" in row
    if not local and "portrait.jpg" not in row["frames"]:
        return '<td class="absent">—</td>'
    thumbs = []
    for mode in ("portrait", "landscape"):
        folder = "cinder-replay" if local else row["id"]
        src = f"/media/vm/{folder}/{mode}.jpg"
        origin = " (local Studio replay)" if local else ""
        alt = escape(f"{label} · {row['title']} after a two-finger gesture in {mode}{origin}")
        thumbs.append(f'<a href="{src}" aria-label="Enlarge {alt}"><img src="{src}" alt="{alt}"></a>')
    caption = '<span class="detail-note">Local replay</span>' if local else ""
    return '<td><div class="phone-views">' + "".join(thumbs) + "</div>" + caption + "</td>"


def world_details(rows, labels=LABELS_SHORT):
    headings = "".join(f'<th scope="col">{label}</th>' for label in labels)
    checks = []
    for key in rows[0]["checks"]:
        cells = "".join(
            f"<td>{cell(row['checks'][key])}</td>"
            if row["status"] == "built"
            else '<td class="absent">—</td>'
            for row in rows
        )
        checks.append(f'<tr><th scope="row">{LABELS[key]}</th>{cells}</tr>')
    if any("portrait.jpg" in row["frames"] for row in rows):
        phones = "".join(phone_views(r, name) for r, name in zip(rows, labels, strict=True))
        checks.append(f'<tr><th scope="row">Two-finger test</th>{phones}</tr>')
    notes = []
    for i, (name, row) in enumerate(zip(labels, rows, strict=True)):
        note = row["touch"] if row["status"] == "built" else row["note"]
        link = ""
        if row.get("guest_pending") and row.get("replay"):
            note = (
                "The host ran out of capacity. The local Studio replay used the unchanged source. "
                "We climbed the tower and walked the full balcony. Both phone views needed longer presses."
            )
            link = ' <a class="text-link" href="/data/cinder-replay.json">Local check</a>'
        if "visits" in row:
            if "contacts" in row["visits"]:
                taps = row["visits"]["contacts"]["phone"]
                holds = row["visits"]["contacts"]["supp"]
                note += (
                    f" Buttons changed state on {taps['changed']}/{taps['attempts']} taps without a hold and "
                    f"{holds['changed']}/{holds['attempts']} presses set to {holds['requested_ms']} ms. "
                    "Timing varied. The door stayed open with the player in its path."
                )
            link = f' <a class="text-link" href="/data/{row["id"]}-visits.csv" download>Input log {icon("download", 14)}</a>'
            if "reset_view" in row:
                link += ' · <a class="text-link" href="/data/fable-lighthouse-jump.csv" download>Jump readings</a>'
                link += ' · <a class="text-link" href="/media/vm/fable-lighthouse/reset.jpg">Reset below the pier</a>'
        notes.append(f'<p data-model-index="{i}"><b>{name}</b> · {escape(note)}{link}</p>')
    return f"""<details class="fold vm-details" id="results"><summary>All checks and phone tests {icon("more", 15)}</summary>
      <table class="results-table"><thead><tr><th scope="col">Requirement</th>{headings}</tr></thead><tbody>{"".join(checks)}</tbody></table>
      <p>Only verified checks count. Phone tests used emulated touch in portrait and landscape.</p>
      {"".join(notes)}</details>"""


def recording(tr, name):
    base = "/media/" + tr["id"]
    if "motion.mp4" not in tr["media"]:
        return f'''<div class="view">
          <img class="shot" width="1280" height="720" src="{base}/front.jpg" data-base="{base}" alt="{name} door knocker, front view" fetchpriority="high">
          <span class="capture-age">Stills only</span>
          <a class="enlarge square" href="{base}/front.jpg" aria-label="Enlarge {name} door knocker">{icon("expand", 20)}</a>
        </div><noscript><a class="text-link" href="{base}/profile.jpg">Side view</a></noscript>'''
    return f'''<div class="view">
      <img class="shot" width="1280" height="720" src="{base}/front.jpg" data-base="{base}" alt="{name} door knocker, front view" fetchpriority="high">
      <video playsinline muted preload="none" hidden src="{base}/motion.mp4" aria-label="{name} door knocker, silent recording"></video>
      <a class="enlarge square" href="{base}/front.jpg" aria-label="Enlarge {name} door knocker">{icon("expand", 20)}</a>
    </div><noscript><a class="text-link" href="{base}/motion.mp4">View recording</a></noscript>'''


def hinge_card(row, i):
    tr = row["trace"]
    title = TITLES[i]
    key = f'data-trace="{tr["id"]}" data-target="60"' if tr else ""
    if tr and "motion.mp4" not in tr["media"]:
        key = f'data-stills data-case="{tr["id"]}"'
    media = recording(tr, title) if tr else missing("No recording")
    status = row["status"]
    label = {
        "pass": "Pass",
        "fail": "Fail",
        "incomplete": "Motion passed",
        "unverified": "Unverified",
        "no_build": "No build",
    }[status]
    shade = {"pass": "pass", "fail": "fail", "incomplete": "partial"}.get(status, "pending")
    badge = f'<strong class="badge {shade}">{label}</strong>'
    if tr:
        result = tr["measurement"]
        peak = f"{result['peak_deg']:.1f}°"
        strike = "Yes" if result.get("speed_m_s") or result.get("qualifying_strikes") else "No"
        facts = (
            fact('Peak<span class="fact-extra"> angle</span>', peak)
            + fact("Strike", strike)
            + fact("Time", duration_text(row))
        )
    else:
        facts = no_submission_facts(row)
    if not i:
        link = f'<a href="/knocker/" class="play-world">Astra trial {icon("arrow", 14)}</a>'
    elif tr:
        link = f'<a class="play-world" href="/data/{tr["id"]}.csv" download>{icon("download", 15)} Motion CSV</a>'
    else:
        link = context_link(row)
    return f'''<article class="result side-{i}" data-author="{AUTHORS[i]}" {key}>
        {header(row, i, badge)}
        <div class="model-scene">{media}</div>
        <dl class="facts">{facts}</dl>
        <p class="motion-note">{escape(row["note"])}</p>{link}</article>'''


def control_summary(row):
    observations = row.get("control_tests")
    if not observations:
        return ""
    tests = list(observations.values())
    if any(not entry["complete"] for entry in tests):
        return " Some browser checks were incomplete."
    if all(entry["audit_pass"] for entry in tests):
        return " The lift worked with the keyboard, mouse and emulated touch in both orientations."
    if all(
        entry["walk_m"] > 0.05
        and entry["turn_deg"] > 1
        and entry["reset"]
        and entry["overview"]
        and (entry["mode"] == "desktop" or entry["fingers"] == 2)
        and all(action["held"] and action["released"] for action in entry["actions"].values())
        for entry in tests
    ):
        return (
            " Movement, turn, reset and overview worked on desktop and both emulated phone views."
            " The lift input registered, but the motion check failed."
        )
    return " Some desktop or emulated phone controls could not be verified."


def motion_details(rows):
    notes = "".join(
        f'<p data-model-index="{i}"><b>{name}</b> · {escape(row["note"])}{control_summary(row)}</p>'
        for i, (name, row) in enumerate(zip(LABELS_SHORT, rows, strict=True))
    )
    return f"""<details class="fold vm-details" id="results"><summary>Motion checks and follow-up {icon("more", 15)}</summary>
      <p>The player holds the lift control for 1.6 seconds. A strike needs contact within 5° of vertical at 0.15 m/s or faster. The Held and Released photos come from separate desktop checks.</p>
      <p>The 35° edit needs a complete record of the 60° test and a control showing that the unchanged hinge goes too far for 35°. No submission qualified.</p>
      {notes}<a class="text-link" href="/controls/">Check the tester {icon("arrow", 16)}</a></details>"""


def claude_pairs(rows, hinge):
    """Keep the explanation tied to the two selected sessions."""
    notes = []
    for a, b in combinations((1, 2, 3), 2):
        pair = f"{AUTHORS[a]}-{AUTHORS[b]}"
        note = "Both used Claude Code 2.1.357 with the same effort, tools and time limit."
        if not hinge:
            regions = rows[a]["region"] == rows[b]["region"]
            patches = rows[a]["build"] == rows[b]["build"]
            note += {
                (True, True): " The creation patches and regions matched.",
                (True, False): " The regions matched. The creation patches differed.",
                (False, True): " The creation patches matched. The regions differed.",
                (False, False): " The creation patches and regions differed.",
            }[regions, patches]
        notes.append(f'<span data-session-pair="{pair}" hidden>{note}</span>')
    return "".join(notes)


def setup(rows, task):
    hinge = task == "knocker"
    items = []
    for i, row in enumerate(rows):
        version = row["build"]
        effort = {"xhigh": "Extra high", "high": "High", "not configurable": "Fixed"}[row["effort"]]
        desc = f"{escape(row['model'])} · {escape(row['harness'])} · {effort} effort · Virtual Matter {version}"
        if AUTHORS[i] == "fable":
            desc += ' · 24 Dec 2026 · <a class="text-link" href="/data/fable.json">Follow-up</a>'
            if not hinge:
                desc += f'<br>The starter glove had no visible model. <a class="text-link" href="/data/{row["id"]}-starter.csv" download>Initial voxels {icon("download", 14)}</a>'
        if row.get("stop") == "round_limit":
            repeats = row["repetition"]
            desc += f'<br>Of {repeats["repeated"]} repeated requests, {repeats["previous_result_removed"]} came after the last result left the context. <a class="text-link" href="/data/{row["id"]}-actions.csv" download>Action log {icon("download", 14)}</a>'
        if not hinge:
            region = {"EU": "Europe", "NA": "North America", "AS": "Asia"}[row["region"]]
            desc += f" · {region}"
            desc += f' · <a class="text-link" href="/data/{row["id"]}-parts.csv" download>Voxel objects {icon("download", 14)}</a>'
            if row["status"] == "no_build":
                desc += "<br>Only the final editor view is available."
            elif "geometry" in row:
                if "patch_comparison" in row:
                    repeat = row["patch_comparison"]
                    desc += f"<br>Player tests used {row['guest_build']} after a host update. We repeated {repeat['rays']} probes. All hits and misses agreed."
                if "host_recheck" in row:
                    check = row["host_recheck"]
                    desc += (
                        f"<br>Active objects rose from {check['created_objects']} to {check['recovered_objects']}. "
                        "The starter controls reappeared. Sonnet’s camera stayed active. "
                        f'<a class="text-link" href="/data/{row["id"]}-cameras.csv" download>Camera checks {icon("download", 14)}</a>'
                    )
                geo = row["geometry"]
                if "host_incident" in row:
                    desc += f' · <a class="text-link" href="/media/vm/{row["id"]}/host.jpg">Host message {icon("arrow", 14)}</a>'
                desc += f"<br>{geo['walls']} wall hits · {geo['roofs']} roof hits"
                if "spin" in geo:
                    desc += f' · <a class="text-link" href="/data/{row["id"]}-spin.csv" download>Beacon {geo["spin"]["deg_s"]:.1f}°/s {icon("download", 14)}</a>'
                if "treads" in geo:
                    desc += f' · <a class="text-link" href="/data/{row["id"]}-stairs.csv" download>{geo["treads"]} steps {icon("download", 14)}</a>'
                if "hulls" in geo:
                    desc += f'<br>Six overhead probes reached the water inside Gannet. <a class="text-link" href="/data/{row["id"]}-hulls.csv" download>30 hull hits from the sides {icon("download", 14)}</a>'
            if "replay" in row:
                desc += '<br>Separate Studio replay · <a class="text-link" href="/data/cinder-visits.csv" download>Input log</a> · <a class="text-link" href="/data/cinder-paths.csv" download>Walk checks</a>'
            if "visits" in row:
                walk = row["visits"]["route"]
                if walk.get("guided"):
                    desc += " · Guided climb"
                if "interiors" in walk:
                    desc += f" · Interiors entered {walk['interiors']}"
                support = row["visits"]["support"]
                if row["id"] == "sonnet-lighthouse" and "balcony_net_degrees" in walk:
                    desc += f"<br>Balcony · {walk['balcony_sectors_of_12']}/12 sectors · {walk['balcony_net_degrees']:.1f}° net travel before timeout"
                elif "balcony_net_degrees" in walk:
                    desc += f"<br>Balcony · {walk['balcony_sectors_of_12']}/12 sectors · {walk['balcony_net_degrees']:.1f}° net travel"
                desc += f"<br>{support['supported']}/{support['stops']} stops within 30 cm of voxels"
                desc += f' · <a class="text-link" href="/data/{row["id"]}-paths.csv" download>Walk checks {icon("download", 14)}</a>'
                if "offsets" in support:
                    desc += (
                        f"<br>{support['chord_hits']}/{support['chords']} interpolated points supported. "
                        "One stop fell between pier planks. "
                        f'<a class="text-link" href="/data/{row["id"]}-support.csv" download>Follow-up probes {icon("download", 14)}</a>'
                    )
                if "plinth_above_feet_m" in support:
                    desc += f' · <a class="text-link" href="/data/{row["id"]}-plinth.csv" download>Lighthouse step {icon("download", 14)}</a>'
                if "pier_gaps" in support:
                    desc += f' · <a class="text-link" href="/data/{row["id"]}-planks.csv" download>Pier gaps {icon("download", 14)}</a>'
                if "clearance" in support:
                    c = support["clearance"]
                    desc += f'<br>{c["clear"]}/{c["total"]} samples clear above ground. The route crossed a block, a shrub and an anchor base. <a class="text-link" href="/data/{row["id"]}-clearance.csv" download>Clearance {icon("download", 14)}</a> · <a class="text-link" href="/data/{row["id"]}-planks.csv" download>Rechecks {icon("download", 14)}</a>'
                if "landing" in support:
                    desc += f' · <a class="text-link" href="/data/{row["id"]}-landing.csv" download>Stairwell edge {icon("download", 14)}</a>'
        items.append(f'<div data-model-index="{i}"><dt>{LABELS_SHORT[i]}</dt><dd>{desc}</dd></div>')
    common = (
        "Each creator received the same nine files and the same 60° request. The player and 128 voxels per metre were fixed."
        if hinge
        else "The agents used iteration 80, the same brief, project guides and two-pass capture instructions. Server patches and regions can differ. The first capture can show the starter scene."
    )
    return f"""<details class="fold vm-details"><summary>What stayed the same? {icon("more", 15)}</summary>
      <p>{common} <span data-model-index="{AUTHORS.index("nemo")}">Nemo received text only. Its tool loop kept the brief and recent results within a 24K context target.</span></p>
      <p data-claude-pair hidden>{claude_pairs(rows, hinge)}</p>
      <p data-mixed-pair>These runs vary by model and coding tool. <a class="text-link" href="{route("model", task)}?pair=opus-sonnet" data-js hidden>Compare within Claude Code {icon("arrow", 15)}</a></p>
      <dl class="conditions">{"".join(items)}</dl>
      <p data-model-index="{AUTHORS.index("fable")}">A quota limit stopped Fable’s first request before generation. The follow-up used a fresh session for each brief.</p>
      <a class="text-link" href="/data/models.json">Original records {icon("arrow", 15)}</a> ·
      <a class="text-link" href="/data/nemo.json">Nemo records {icon("arrow", 15)}</a></details>"""


def page(task, doc, trials, *, home=False):
    rows = [
        baselines(task, trials, doc),
        trials["claude-" + task],
        trials["sonnet-" + task],
        trials["fable-" + task],
        dict(
            trials["nemo-" + task],
            title="Starter scene",
            note=(
                "Nemo reached 160 tool calls without writing a recipe."
                if task == "knocker"
                else "Nemo reached 160 tool calls without writing a file. The editor still held only the starter objects."
            ),
        ),
    ]
    motion = task == "knocker"
    player = not any(r.get("guest_pending") and not r.get("replay") for r in rows)
    pose = "player" if player else "overview"
    title = "Brass octopus door knocker" if motion else TASKS[task]
    brief = COPY["brief"][task]
    preview = (
        "/media/astra-63-playback/front.jpg"
        if motion
        else next(f"/media/vm/{r['id']}/{pose}.jpg" for r in rows if r["status"] == "built")
    )
    cards = "".join(
        hinge_card(r, i) if motion else world_card(r, i, player=player) for i, r in enumerate(rows)
    )
    toolbar = (
        controls_bar(play_label="Play Astra", guest_views=True)
        if motion
        else (VIEWS if player else views())
    )
    graph = ""
    if motion:
        graph = chart(
            (name, row["trace"]) for name, row in zip(LABELS_SHORT, rows, strict=True) if row["trace"]
        )
    context = (
        "35 min limit · Same player · Different coding tools"
        if motion
        else "30 min limit · Same brief · Different coding tools"
    )
    if not player:
        context = "30 min limit · Editor views · Different coding tools"
    body = f"""<section class="paired models {"motion-models" if motion else "world-models"}" {"data-compare" if motion else ""}>
      <div class="heading"><div><p class="kicker">Virtual Matter · Model benchmarking</p>
        <h1>{title}</h1><p>{escape(brief)}</p></div>{tasks("model", task)}</div>
      <div class="compare-tools">{model_selector()}<p>{context}</p>{toolbar}</div>
      <div class="cards model-grid">{cards}</div>
      {playback() + graph if motion else ""}
      {motion_details(rows) if motion else world_details(rows)}
      {setup(rows, task)}</section>"""
    return shell(
        "model",
        title + " · Models",
        f"{brief} Compare GPT-6.3 Astra, Claude Opus 5.6, Claude Sonnet 5.6, Claude Fable 5.2 and NemoChonk-Nano in Virtual Matter.",
        body,
        preview,
        route="/" if home else route("model", task),
    )


def effort_worlds(task, trials):
    rows = [trials[key] for key in EFFORT_PAIRS[task]]
    labels = tuple(row["effort"].capitalize() for row in rows)
    cards = "".join(world_card(row, i, effort=True) for i, row in enumerate(rows))
    heading, brief = TASKS[task], escape(COPY["brief"][task])
    build = rows[0]["build"]
    differences = EFFORT_INPUTS[task]
    privacy = (
        "<p>First capture shows each editor’s first image. Three earlier guest images remain private because the player displayed a session invitation.</p>"
        if rows[0].get("earlier_guest_frames")
        else ""
    )
    starter = (
        "The host supplied different scene files and metadata."
        if task == "lighthouse"
        else "The medium project also included a starter scene and 20 sound files. Some metadata differed."
    )
    observations = []
    for label, row in zip(labels, rows, strict=True):
        counts_text = f"{sum(row['tools'].values())} project calls"
        if row["output_tokens"] is not None:
            counts_text += f" · {row['output_tokens']:,} output tokens"
        if row["status"] == "built":
            measurements = row["geometry"]
            if task == "lighthouse":
                counts_text += f'<br>{measurements["treads"]} steps · <a class="text-link" href="/data/{row["id"]}-spin.csv" download>Beam {measurements["spin"]["deg_s"]:.1f}°/s {icon("download", 14)}</a>'
            else:
                counts_text += f"<br>{row['visits']['route']['interiors']} interiors entered"
            support = row["visits"]["support"]
            counts_text += f" · {support['supported']}/{support['stops']} stops within 30 cm of voxels"
            counts_text += f' · <a class="text-link" href="/data/{row["id"]}-paths.csv" download>Walk checks {icon("download", 14)}</a>'
            if "pier_gaps" in support:
                counts_text += f' · <a class="text-link" href="/data/{row["id"]}-planks.csv" download>Pier gaps {icon("download", 14)}</a>'
        observations.append(f"<div><dt>{label}</dt><dd>{counts_text}</dd></div>")
    body = f'''<section class="experiment paired worlds effort-pair">
      <div class="heading"><div><p class="kicker">Virtual Matter · Effort benchmarking</p>
        <h1>{heading}</h1><p>{brief}</p></div>{tasks("effort", task)}</div>
      <div class="compare-tools">
        <details class="settings">
          <summary>{icon("lock", 16)}<strong>GPT-6.3 Astra</strong><span class="values"><span>Virtual Matter 80</span><span>30 min limit</span></span>{icon("more", 15)}</summary>
          <div><p>We changed Astra’s reasoning effort. Both runs used Codex CLI 0.178.0, the same brief, nine project tools and a 30-minute limit on Virtual Matter {build} in Europe.</p>
          <p>All 573 Lua and guide files matched. {starter}</p></div>
        </details>{VIEWS}
      </div>
      <div class="cards">{cards}</div>
      <div class="footnote"><p>The medium run stopped after about 26 minutes. We tested the saved build.</p><a class="text-link" href="{route("model", task)}">Compare models {icon("arrow", 16)}</a></div>
      {world_details(rows, labels)}
      <details class="fold vm-details"><summary>Tools and measurements {icon("more", 15)}</summary>
        <p>One attempt per setting. High ran first. Both editors started fresh. {differences["identical"]:,} files matched exactly. Models and Platforms use the same high-effort result.</p>
        <p>The launcher stopped early for an unknown reason. We estimated elapsed time from the last error. The final token count is unavailable.</p>
        {privacy}<dl class="conditions">{"".join(observations)}</dl>
        <a class="text-link" href="/data/effort.json">Medium effort {icon("arrow", 15)}</a> ·
        <a class="text-link" href="/data/models.json">High effort {icon("arrow", 15)}</a>
      </details></section>'''
    return shell(
        "effort",
        heading + " · Effort",
        f"GPT-6.3 Astra at medium and high reasoning effort. {brief}",
        body,
        f"/media/vm/{rows[1]['id']}/player.jpg",
        route=route("effort", task),
    )


def platform_worlds(task, index, trials, tools):
    before, after = PLATFORM_PAIRS[task]
    old, new = tools["iterations"]
    previous = dict(
        index[before],
        frames={**index[before]["frames"], **GUESTS[before]},
        build=old["build"],
        status="built",
        touch=PHONE[before],
        tool_count=len(old["functions"]),
    )
    fresh = dict(trials[after], tool_count=len(new["functions"]))
    rows = [previous, fresh]
    cards = "".join(world_card(row, i, platform=True) for i, row in enumerate(rows))
    guard = fresh["guard_events"]
    rejection = f"It rejected {guard} calls." if guard else "It rejected no calls."
    builds = []
    for row in rows:
        download = "No build"
        if row["status"] == "built":
            download = f'<a class="text-link" href="/data/{row["id"]}-parts.csv" download>Voxel objects {icon("download", 14)}</a>'
        builds.append(fact(row["build"], f"<code>{row['revision'][:12]}</code> · {download}"))
    heading = "Virtual Matter 79 vs 80"
    name = TASKS[task]
    brief = escape(COPY["brief"][task])
    body = f'''<section class="experiment paired worlds platform-pair">
      <div class="heading"><div><p class="kicker">Platform benchmarking · {name}</p>
        <h1>{heading}</h1><p>{brief}</p></div>{tasks("platform", task)}</div>
      <div class="compare-tools">
        <details class="settings">
          <summary>{icon("lock", 16)}<strong>GPT-6.3 Astra</strong><span class="values"><span>High effort</span><span>30 min each</span></span>{icon("more", 15)}</summary>
          <div><p>Both used Codex CLI 0.178.0, the same request, two-pass capture and nine project tools. The counts show which of 49 voxel tools the engine exposed to the agent.</p>
          <p>Iteration 80 added a check for mesh construction and unbounded Lua. {rejection}</p></div>
        </details>{VIEWS}
      </div>
      <div class="cards">{cards}</div>
      <div class="footnote"><p>One attempt per release · 79 ran first</p><a class="text-link" href="/platform/tools/">Compare voxel tools {icon("arrow", 16)}</a></div>
      {world_details(rows, ("Iteration 79", "Iteration 80"))}
      <details class="fold vm-details"><summary>Versions and measurements {icon("more", 15)}</summary>
        <p>One run can vary by chance. We kept both attempts, including any timeouts. The Models tab uses the same iteration 80 result.</p>
        <dl class="conditions">{"".join(builds)}</dl>
        <a class="text-link" href="{route("model", task)}">Compare models {icon("arrow", 16)}</a>
      </details></section>'''
    return shell(
        "platform",
        name + " · " + heading,
        f"GPT-6.3 Astra on both Virtual Matter releases. {brief}",
        body,
        "/media/vm/" + before + "/player.jpg",
        route=route("platform", task),
    )
