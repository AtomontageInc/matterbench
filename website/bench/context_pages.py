"""Paired, checked NemoChonk context trials and their original response order."""

from html import escape

from icons import icon
from matterbench.model_trials import CONTEXT_PAIRS
from model_pages import fact
from native import COPY, TASKS, harness_switch, route, tasks
from render import duration, shell


def describe(row):
    """Separate an observed editor change from a delivered, playable world."""
    if row["stop"] == "round_limit":
        item = "recipe" if row["task"] == "knocker" else "world"
        return dict(
            row,
            outcome="No build",
            tone="pending",
            summary=f"Used all 160 replies without creating a {item}.",
        )
    if row["task"] == "knocker":
        return dict(
            row,
            outcome="No build",
            tone="pending",
            summary=f"Timed out without a recipe. {row['empty_cutoffs']} replies hit the token limit with no action.",
        )
    if row["task"] == "village":
        result = "Saved three files. The editor showed flat ground. All 103 checks for buildings, boats and the pier missed."
    else:
        result = "Shaped a hill in the editor. Time ran out before it built a tower."
    return dict(row, outcome="Terrain only", tone="partial", summary=result)


def evidence(row):
    replay = row["search_replay"]
    counts = f"""<p>Replaying the {replay["directory_errors"]} failed directory {"search" if replay["directory_errors"] == 1 else "searches"} offline with the fixed tool returned matches for {replay["matched"]}. The agent never saw those results.</p>"""
    if row["task"] == "knocker":
        return (
            "<p>The 128K run timed out during a final request. With no recipe, the hinge test and edit could not run.</p>"
            + counts
        )
    if row["task"] == "village":
        detail = "The submitted Lua file described five buildings, three boats and a pier. The agent never ran it. Only a 12 m patch of ground appeared. The two round spawn pads came from the starter."
    else:
        detail = "The 128K run timed out during a final request. Direct Lua calls left a hill in the terrain layer. Its summit measured 3.34 m above the editor origin."
    links = " · ".join(
        f'<a href="/data/{row["id"]}-{name}.csv" download>{label}</a>'
        for name, label in (("origin", "Centre"), ("terrain", "Terrain"), ("proposal", "Landmarks"))
        if name != "proposal" or row["task"] == "village"
    )
    return f"<p>{detail}</p><p>128K measurements · {links}</p>" + counts


def activity(row):
    """Use one slot per service reply, including responses that ran out of tokens."""
    tiles = []
    for step in row["steps"]:
        number = int(step["round"])
        name = step["action"]
        style = "new"
        if name == "response_limit":
            style = "limit"
        elif name == "finish":
            style = "finish"
        elif int(step["first"]) < number:
            style = "repeat"
        tool = "Reply cut off" if style == "limit" else name.replace("_", " ").capitalize()
        if style == "repeat":
            tool += f" · Repeat of {step['first']}"
        if step["ok"] == "0" and style != "limit":
            tool += " · Error"
        history = int(step["history_groups"])
        detail = f"{tool} · {int(step['input_tokens']):,} input tokens · {history} prior exchange{'s' if history != 1 else ''}"
        tiles.append(f'<i class="step-{style}" title="{number} · {escape(detail)}"></i>')
    tiles += ['<i class="step-unused"></i>'] * (160 - len(tiles))
    return '<div class="response-grid" aria-hidden="true">' + "".join(tiles) + "</div>"


def experiment_card(row, i):
    label = ("24K", "128K")[i]
    stats = row["activity"]
    status = row["outcome"]
    clock = duration(row["budget_s"] if row["timeout"] else row["elapsed_s"])
    history = f"{stats['median_history']:g}"
    facts = (
        fact("Repeats", f"{stats['repeated']}/{stats['tools']}")
        + fact("File writes", str(stats["writes"]))
        + fact("Time limit" if row["timeout"] else "Time", clock)
    )
    return f"""<article class="result side-{i}" data-context="{label}">
      <div class="result-head">
        <div><h2>{label} context</h2><span class="detail-note">{history} prior exchanges · median</span></div>
        <strong class="badge {row["tone"]}">{escape(status)}</strong>
      </div>
      {end_view(row, label)}
      {activity(row)}
      <dl class="facts">{facts}</dl>
      <p class="step-readout" hidden></p>
      <p class="run-outcome">{escape(row["summary"])}</p>
    </article>"""


def table(rows):
    properties = (
        ("Service replies", "responses"),
        ("Tool calls", "tools"),
        ("Repeated calls", "repeated"),
        ("Earlier answer dropped", "removed"),
        ("Tool errors", "errors"),
        ("Successful writes", "writes"),
        ("Median history", "median_history"),
        ("Peak input tokens", "peak_input"),
        ("Output tokens", "output_tokens"),
        ("Replies cut off", "cutoffs"),
    )
    parts = []
    for name, key in properties:
        cells = "".join(f"<td>{r['activity'][key]:,}</td>" for r in rows)
        parts.append(f'<tr><th scope="row">{name}</th>{cells}</tr>')
    links = "".join(
        f'<td><a class="text-link" href="/data/{row["id"]}-actions.csv" download aria-label="Download {size}K actions">CSV {icon("download", 14)}</a></td>'
        for row, size in zip(rows, (24, 128), strict=True)
    )
    return f"""<details class="fold vm-details"><summary>All counts and downloads {icon("more", 15)}</summary>
      <table class="results-table"><thead><tr><th scope="col">Measurement</th><th scope="col">24K</th><th scope="col">128K</th></tr></thead>
      <tbody>{"".join(parts)}<tr><th scope="row">Actions</th>{links}</tr></tbody></table>
      <p>History counts earlier replies kept with their tool results or error messages. A repeat uses the same tool and arguments. Writes include successful saves, edits and appends. A single Lua command can also change the world.</p>
      <p>“Earlier answer dropped” counts repeats after the last identical exchange left the window. A reply cut off at the output limit ran no tool.</p>
      {evidence(rows[1])}
    </details>"""


def end_view(row, label):
    if row["task"] == "knocker":
        return ""
    src = f"/media/vm/{row['id']}/end.jpg"
    if row["stop"] == "round_limit":
        subject = "Starter scene at the end of the run"
    elif row["task"] == "village":
        subject = "Flat patch of ground and two round starter pads"
    else:
        subject = "Flat-topped hill without a tower"
    alt = f"{label} context · {subject}"
    return f"""<figure class="context-frame" data-case="{row["id"]}">
          <div class="view"><img class="end-frame" src="{src}" width="1280" height="720" alt="{escape(alt)}">
            <a class="enlarge square" href="{src}" aria-label="Enlarge {label} editor view">{icon("expand", 20)}</a></div>
          </figure>"""


def page(task, trials):
    rows = [describe(trials[k]) for k in CONTEXT_PAIRS[task]]
    title = "Brass octopus door knocker" if task == "knocker" else TASKS[task]
    brief = COPY["brief"][task]
    minutes = rows[0]["budget_s"] // 60
    build = rows[0]["build"]
    detail = (
        "Both received the same nine starter files."
        if task == "knocker"
        else "Both started in fresh European editors. All 573 Lua and guide files matched. An autosave and 69 metadata files differed."
    )
    cards = "".join(experiment_card(r, i) for i, r in enumerate(rows))
    states = {
        "new": "New call",
        "repeat": "Repeat",
        "limit": "Cut off",
        "finish": "Handoff",
        "unused": "Unused",
    }
    legend = "".join(
        f'<span><i class="step-{k}"></i>{v}</span>'
        for k, v in states.items()
        if f'class="step-{k}"' in cards
    )
    question = "Does keeping more history reduce repeated tool calls?"
    body = f"""<section class="paired worlds context-pair">
      <div class="heading">
        <div><p class="kicker">Virtual Matter · Harness benchmarking</p>
          <h1>{title}</h1><p>{question}</p></div>
        {tasks("harness/context", task)}
      </div>
      <div class="compare-tools">
        {harness_switch(task, context=True)}
        <details class="settings">
          <summary>{icon("lock", 16)}<strong>NemoChonk-Nano</strong><span class="values"><span>Virtual Matter 80</span><span>{minutes} min</span></span>{icon("more", 15)}</summary>
          <div><p>{escape(brief)}</p>
          <p>Both used the same text-only tools, brief and {minutes}-minute limit on Virtual Matter {build}. Each allowed 160 replies and up to 6,144 output tokens per reply. {detail}</p>
          <p>The tool loop kept the brief and as many recent results as fit its estimated budget of 24,576 or 131,072 tokens. One run per setting. The 24K run came first.</p></div>
        </details>
      </div>
      <div class="step-key"><b>One slot per reply</b>{legend}</div>
      <div class="cards">{cards}</div>
      <div class="step-control" hidden>
        <label for="response">Reply <span class="step-index">1</span></label>
        <input type="range" min="1" max="160" value="1" step="1" id="response" aria-describedby="reply-info">
        <output for="response" class="selection-info" id="reply-info"></output>
      </div>
      <div class="footnote"><p>One attempt per setting · {minutes} min limit</p>
        <a class="text-link" href="{route("model", task)}?pair=astra-nemo">Compare models {icon("arrow", 16)}</a></div>
      {table(rows)}
    </section>"""
    preview = "/media/vm/" + rows[1]["id"] + "/end.jpg" if task != "knocker" else "/mark.svg"
    return shell(
        "harness",
        title + " · 24K vs 128K",
        f"NemoChonk-Nano on Virtual Matter 80. {question}",
        body,
        preview,
        route=route("harness/context", task),
    )
