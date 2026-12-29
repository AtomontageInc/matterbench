"""Static, linkable versions of the study notes. Also readable without JavaScript."""

from html import escape as h
import re

from .core import ident, write


def link(url, label):
    return f'<a href="{h(url)}">{h(label)}</a>'


def repository_link(setup):
    """Only show a maintainer-configured public repository, never a Git remote."""
    url = setup.get("repository")
    if not url:
        return None
    if not isinstance(url, str) or not re.fullmatch(
        r"https://[A-Za-z0-9.-]+(?:/[\w.-]+){2,}/?", url, re.ASCII
    ):
        raise ValueError("Use a public HTTPS repository URL without credentials or query parameters")
    return url, "GitHub" if url.startswith("https://github.com/") else "Repository"


def source_navigation(markup, data):
    repo = repository_link(data["setup"])
    if repo:
        url, label = repo
        markup = markup.replace(
            'id="repo" href="repository.zip" download>Source',
            f'id="repo" href="{h(url)}">{label}',
        )
        if data.get("source"):
            markup = markup.replace(
                '<a href="catalog.json" download>',
                '<a href="repository.zip" download>Source ZIP</a><a href="catalog.json" download>',
            )
    elif not data.get("source"):
        markup = markup.replace('id="repo" href="repository.zip" download', 'id="repo" hidden')
    return markup


def article(title, label, lead, body, data):
    navigation = [
        ("../index.html", "Gallery"),
        ("../pilots/index.html", "Pilots"),
    ]
    if data.get("edition"):
        navigation.insert(1, ("../results/index.html", "Results"))
    if data.get("field"):
        navigation.append(("../field/index.html", "Field study"))
    if data.get("axes"):
        navigation.append(("../axes/index.html", "Coordinates"))
    if data.get("family"):
        navigation.append(("../family/index.html", "Model families"))
    navigation.append(("../downloads/report.html", "Experiments"))
    guides = data.get("handbook", {})
    if guides:
        navigation.append(("../guides/index.html", "Handbook"))
    if data.get("source"):
        navigation.append(("../repository.zip", "Source ZIP"))
    if repository := repository_link(data["setup"]):
        navigation.append(repository)
    nav = "".join(link(*item) for item in navigation)
    text = f"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{h(title)} · MatterBench</title>
<meta name="description" content="{h(lead)}">
<meta name="theme-color" content="#101416"><meta name="color-scheme" content="dark">
<link rel="icon" href="../mark.svg" type="image/svg+xml">
<link rel="stylesheet" href="../style.css"><link rel="stylesheet" href="../article.css">
</head><body>
<a class="skip" href="#study">Skip navigation</a>
<header><div class="readbar"><a class="brand" href="../index.html"><img src="../mark.svg" width="38" height="38" alt="">MatterBench</a><div class="readlinks">{nav}</div></div></header>
<main id="study" tabindex="-1">
<div class="eyebrow">{h(label)}</div>
<h1>{h(title)}</h1><p class="lead">{h(lead)}</p>
{body}
<footer>
<h2>Scope and sponsorship</h2>
<p>{h(data["setup"]["sponsor"])} sponsors MatterBench and develops Virtual Matter. We ran these experiments locally with quantized language models. We tested Three.js in a browser and checked Lua syntax offline. We have no measurements of hosted Virtual Matter gameplay, independent player ratings, public multiplayer or monetary cost. The results cannot rank platforms.</p>
<div class="readlinks">{link("../METHODOLOGY.md", "Method")}{link("../REPRODUCIBILITY.md", "Reproduction")}{link("../trials.csv", "Trial table")}{link("../SHA256SUMS", "Archive checksums")}</div>
</footer></main></body></html>"""

    def handbook_link(match):
        destination = guides.get(match[1], match[1])
        return f'href="../{h(destination)}"'

    return re.sub(r'href="\.\./([A-Z_]+\.md)"(?! download)', handbook_link, text)


def pilot_notes(data):
    runs = {r["id"]: r for r in data["runs"]}
    pilot = [
        r
        for r in runs.values()
        if r["kind"] == "model"
        and r["configuration"]["variant"] not in ("field-v1", "farm-source-v1", "axes-v1", "family-v1")
    ]
    controls = sum(r["kind"] == "fixture" for r in runs.values())
    lead = (
        f"{len(pilot)} local model trials with two sizes of Qwen2.5-Coder. "
        "We tested how the edit tools, technical instructions and starting code affected what a player could do."
    )
    n = sum(r["status"] == "success" for r in pilot)
    body = f"""<p>We verified every requirement in <strong>{n} of {len(pilot)} model trials</strong>. Some attempts failed an action. Others lacked the evidence to verify one. We used {controls} additional authored controls to check the benchmark itself. The controls are excluded from the model results.</p>
    <p>These are exploratory studies. They reuse some seeds and involve different tasks and tools. Each finding below links to the original evidence. The interactive views and players require JavaScript.</p>"""
    if scope := data.get("replay_scope"):
        body += (
            f"<p>The before-and-after replay covers the {len(scope['replayed_archives'])} pilot "
            f"archives. The tables also include original measurements for {scope['original_only_trials']} "
            "later field trials. Those trials have no paired replay in this edition.</p>"
        )
    for i, record in enumerate(data["studies"], 1):
        run = runs[record["run"]]
        rid = ident(run["id"])
        detail = f"../index.html#{ident(record['view'])}/{rid}"
        illustration = ""
        if run["source"] == "world.json" and "overview" in run["captures"]:
            image = f"../data/{rid}/overview.png"
            task = data["tasks"][run["configuration"]["task"]]["title"]
            caption = f"{task} · Model output · Seed {run['configuration']['sample_seed']}"
            illustration = f"""<figure><img src="{image}" alt="{h(caption)}" width="960" height="600" loading="lazy">
                <figcaption>{h(caption)} · {link(f"../data/{rid}/play.html", "Try this world")}</figcaption></figure>"""
        body += f"""<section>
        <div class="eyebrow">{i:02} / {h(record["axis"])}</div>
        <h2>{h(record["title"])}</h2><p>{h(record["finding"])}</p>{illustration}
        <p class="caution">{h(record["limit"])}</p>
        <div class="readlinks">{link(detail, record["link"])}{link(f"../data/{rid}/result.json", "Trial record")}{link("../downloads/" + ident(run["experiment"]) + ".zip", "Experiment ZIP")}</div></section>"""
    if data.get("controls_replay"):
        body += """<section><div class="eyebrow">Follow-up replay</div>
        <h2>What changed when the camera controls were available?</h2>
        <p>We replayed the same nine JavaScript files under three library configurations. Providing the missing name let eight start cleanly. One displayed a nonuniform image. No scene visibly changed after the movement and interaction keys. An application can start without giving the player anything to do.</p>
        <div class="readlinks"><a href="../index.html#controls">Compare frames</a><a href="../controls-replay/replay.json">All 27 observations</a></div></section>"""
    return article("What the first trials revealed", "Pilot studies · December 2026", lead, body, data)


def farm_recording(data):
    clip = data["farm_reference"]["recording"]
    size = clip["bytes"] / 1_000_000
    body = f"""<video class="farm-recording" controls playsinline preload="none" poster="herd.png"
    aria-label="Farm walkthrough with synthesized animal calls" aria-describedby="timeline"
    width="1024" height="640"><source src="walkthrough.mp4" type="video/mp4">
    <track kind="captions" label="English" src="walkthrough.vtt" srclang="en"></video>
    <div class="readlinks">{link("index.html", "Play the farm")}{link("../index.html#farm", "Read the task")}
    <a download href="walkthrough.mp4">Download MP4 · {size:.1f} MB</a>{link("walkthrough.vtt", "Captions")}</div>
    <h2>What happens in the recording?</h2>
    <dl id="timeline" class="farm-events">
    <dt>00:00</dt><dd>The camera looks over the farm. Sound comes on at one second. A low moo, paired grunts and a series of clucks distinguish the cow, pig and hen.</dd>
    <dt>00:07</dt><dd>The player switches to a walking view, enters the barn, looks around and backs out through the doorway.</dd>
    <dt>00:18</dt><dd>The view returns to the farm and then moves in on the animals. The trough stays empty for another 30 seconds. The cow moves and grazes without a refill.</dd>
    <dt>00:48</dt><dd>The player clicks Refill trough. A chime sounds. The cow walks to the hay, lowers its head and eats. The feed runs out and the cow leaves.</dd>
    <dt>01:07.5</dt><dd>The player presses E. The chime sounds again, the same cow returns and the feed runs out a second time. The counter reaches two meals.</dd>
    </dl>
    <h2>How to check it</h2>
    <p>These are 1,640 consecutive frames from a single Chromium session. The driver advances the farm clock in 50 ms steps and uses the ordinary buttons, keyboard and pointer. The farm’s Web Audio synthesizer uses the same clock through an offline audio context. The captions identify {clip["sounds"]} sound events. The recording measures simulated time. It cannot tell you the frame rate or sound latency on a player’s device.</p>
    <p>Use the project setup and FFmpeg with H.264 and AAC support. Run <code>uv run python scripts/record_farm.py --out exports/walkthrough</code>. Browser and encoder versions can affect the pixels, waveform and file size.</p>
    <div class="readlinks">{link("walkthrough.json", "Inputs, observations and file hashes")}{link("checks.json", "Separate motion checks")}{link("../FARM_PROTOCOL.md", "Inspection protocol")}</div>"""
    return article(
        "Two meals in one visit",
        "Litterbox Two · Authored reference · 1 min 22 s",
        "Watch one uninterrupted session in the example farm. The team built this scene to illustrate the task. It earns no model credit.",
        body,
        data,
    )


def install(folder, data):
    if not data.get("studies"):
        return
    from . import handbook, results_article

    extra = ""
    if data.get("linked_guides"):
        data["handbook"] = handbook.pages(folder)
    edition = results_article.inventory(folder, data)
    if edition:
        data["edition"] = edition
        edition["starter_tasks"] = results_article.starter_counts(data["field"])
        write(folder / "results" / "index.html", results_article.render(data))
        extra = link("results/index.html", "Results at a glance")
    write(folder / "pilots" / "index.html", pilot_notes(data))
    if data.get("field"):
        from .field_article import render

        write(folder / "field" / "index.html", render(data))
        if data.get("peer_review"):
            from .peers import report

            write(folder / "field" / "clients.html", report(data))
        extra += link("field/index.html", "Read the field study")
    if data.get("axes"):
        from .axes_article import render as coordinate_study

        write(folder / "axes" / "index.html", coordinate_study(data))
        extra += link("axes/index.html", "Read the coordinate study")
    if data.get("family"):
        from .field_article import family_report

        write(folder / "family" / "index.html", family_report(data))
        extra += link("family/index.html", "Compare model families")
    if data.get("handbook"):
        handbook.install(folder, data, article)
        extra += link("guides/index.html", "Handbook")
    if data.get("farm_reference", {}).get("recording"):
        write(folder / "farm" / "watch.html", farm_recording(data))
        extra += link("farm/watch.html", "Watch the example farm")
    index = folder / "index.html"
    fallback = f"""<p>Read the results without scripts. The interactive gallery and Three.js players require JavaScript.</p>
      <div class="links">{extra}{link("pilots/index.html", "Read pilot findings")}{link("downloads/report.html", "All experiments")}{link("catalog.json", "Trial data")}</div>"""
    previous = index.read_text()
    start = previous.index("</h1>", previous.index("<noscript>")) + len("</h1>")
    end = previous.index("</article>", start)
    output = previous[:start] + fallback + previous[end:]
    if data.get("handbook"):
        output = output.replace(
            '<a href="#method">Limitations</a>',
            link("guides/index.html", "Handbook") + '<a href="#method">Limitations</a>',
        )
    write(index, output)
