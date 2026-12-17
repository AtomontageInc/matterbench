"""Read the released guides offline. Render only named, reviewed project documents."""

from html import escape as h
import posixpath
import re
from urllib.parse import unquote, urlsplit

from markdown_it import MarkdownIt

from .core import write

# Order follows a reader from inspection to replication. No run-provided Markdown is interpreted.
SECTIONS = {
    "Understand the results": {
        "EXECUTIVE_SUMMARY.md": (
            "Findings",
            "What worked, where the agents failed and which questions remain open.",
        ),
        "METHODOLOGY.md": (
            "Evaluation protocol",
            "How we define a trial, count a pass and handle incomplete evidence.",
        ),
        "COLUMNS.md": (
            "Data dictionary",
            "Identifiers, units, denominators and missing values in the public tables.",
        ),
        "downloads/README.md": (
            "Experiment archives",
            "What each ZIP contains and how to verify its contents.",
        ),
        "docs/VERIFICATION.md": (
            "Verification record",
            "Which checks we repeated and what the evidence can establish.",
        ),
    },
    "Repeat an experiment": {
        "README.md": ("Quickstart", "Run the smallest example locally and inspect the resulting scene."),
        "REPRODUCIBILITY.md": (
            "Reproduction guide",
            "Rebuild a report, rerun a check or sample a fresh trial.",
        ),
        "SECURITY.md": (
            "Isolation and budgets",
            "How the runner handles credentials, untrusted programs and spending limits.",
        ),
        "docs/ONBOARDING.md": (
            "Virtual Matter setup",
            "Which CLI paths we exercised and where authenticated testing stops.",
        ),
    },
    "Inspect the study designs": {
        "FIELD_PROTOCOL.md": (
            "Field study",
            "Sample, seeds and planned analysis for six world-building briefs.",
        ),
        "FARM_PROTOCOL.md": (
            "Litterbox Two",
            "A common farm brief, a source pilot and a hands-on test of animal behavior.",
        ),
        "AXES_PROTOCOL.md": (
            "Coordinate guidance",
            "A matched test of one change to the instructions for placing a floor.",
        ),
        "FAMILY_PROTOCOL.md": (
            "Model families",
            "A second comparison of two toolkits with the same context budget.",
        ),
        "STARTING_FLOOR.md": (
            "Starting floor replay",
            "Which scenes we changed and how we kept the diagnostic separate from scores.",
        ),
        "RAILWAY_REVIEW.md": (
            "Descent correction",
            "How starting underground fooled a test and how to check the original grades.",
        ),
        "PEER_REVIEW.md": (
            "Two-way movement",
            "How we test whether both clients see each other move.",
        ),
    },
    "Trace the early pilots": {
        "PILOT_RESULTS.md": ("Pilot findings", "What we observed in the first local model trials."),
        "docs/MODEL_PILOT.md": (
            "Matched model pilot",
            "What stayed fixed across the small model comparison.",
        ),
        "docs/EDIT_PILOT.md": (
            "Incremental construction",
            "How we tested the effect of working with an edit language.",
        ),
        "docs/GUIDE_PILOT.md": ("Technical examples", "What changed when a worked example was removed."),
        "docs/SOURCE_PILOT.md": (
            "Code generation",
            "The original protocol for paired JavaScript and Lua submissions.",
        ),
        "docs/SOURCE_GUIDE_PILOT.md": (
            "Code generation guides",
            "A follow-up on how platform-specific instructions affected the code.",
        ),
        "docs/SOURCE_RESULTS.md": (
            "Source observations",
            "Syntax, startup and browser observations for each sample.",
        ),
        "docs/CONTROLS_REPLAY.md": (
            "Camera controls",
            "Replaying the same nine scripts with three different library setups.",
        ),
    },
    "Extend the benchmark": {
        "THIRD_PARTY.md": (
            "Dependencies and rights",
            "Public packages, optional tools and upstream licenses.",
        ),
        "AGENTS.md": (
            "Coding agent guide",
            "Orient a new agent, run local controls and prepare a reproducible contribution.",
        ),
        "TASKS.md": ("Task authoring", "Write a new brief with observable requirements."),
        "ADAPTERS.md": ("Adapter contracts", "Interfaces for platforms, models and evaluation tools."),
        "ARCHITECTURE.md": ("Runner architecture", "How a plan becomes a public result."),
        "CONTRIBUTING.md": ("Contributing", "What to include with a reproducible submission."),
        "FINDINGS.md": (
            "Developer experience",
            "Setup findings, related work and recommendations for Virtual Matter.",
        ),
        "docs/BACKLOG.md": ("Next experiments", "Which missing evidence a future study could address."),
    },
}


def pages(folder):
    paths = {}
    for group in SECTIONS.values():
        for name in group:
            file = folder / name
            if file.is_file() and not file.is_symlink() and file.resolve().is_relative_to(folder.resolve()):
                stem = posixpath.basename(name)[:-3].lower().replace("_", "-")
                if name == "downloads/README.md":
                    stem = "archives"
                paths[name] = f"guides/{stem}.html"
    if len(set(paths.values())) != len(paths):
        raise ValueError("Duplicate handbook page")
    return paths


def target(folder, source, href, paths):
    ref = urlsplit(href)
    if ref.scheme == "https" and ref.hostname and not ref.username:
        return href
    if ref.scheme or ref.netloc or ref.query:
        return None
    raw = unquote(ref.path)
    if "\\" in raw or "\x00" in raw or raw.startswith("/"):
        return None
    name = posixpath.normpath(posixpath.join(posixpath.dirname(source), raw)) if raw else source
    path = (folder / name).resolve()
    if not path.is_relative_to(folder.resolve()) or not path.is_file():
        return None
    if name == "downloads/COLUMNS.md" and "COLUMNS.md" in paths:
        name = "COLUMNS.md"
    dest = paths.get(name, name)
    anchor = "#" + ("topic-" if name in paths else "") + ref.fragment if ref.fragment else ""
    return posixpath.relpath(dest, "guides") + anchor


def render(folder, name, paths):
    """Produce heading links and resolve citations against the distributed files only."""
    md = MarkdownIt("commonmark", {"html": False, "linkify": False}).enable("table")
    tokens = md.parse((folder / name).read_text(encoding="utf-8"))
    if not tokens or tokens[0].tag != "h1":
        raise ValueError(f"{name} needs a title")
    items, anchors = [], set()
    body = tokens[3:]
    for i, t in enumerate(body):
        if t.type == "heading_open":
            if t.tag == "h1":
                raise ValueError(f"Unexpected second title in {name}")
            headline = "".join(
                child.content for child in body[i + 1].children if child.type in ("text", "code_inline")
            )
            key = "topic-" + re.sub(r"[^\w -]", "", headline.lower()).replace(" ", "-")
            anchor = key
            num = 0
            while anchor in anchors:
                num += 1
                anchor = f"{key}-{num}"
            t.attrSet("id", anchor)
            anchors.add(anchor)
            if t.tag == "h2":
                items.append(f'<li><a href="#{anchor}">{h(headline)}</a></li>')
        if t.type == "th_open":
            t.attrSet("scope", "col")
        if t.type != "inline":
            continue
        inactive = False
        for child in t.children:
            if child.type == "image":
                # Never embed remote media, local files or data URLs referenced from a document.
                child.type, child.tag, child.attrs, child.children = "text", "", {}, None
                continue
            if child.type == "link_open":
                href = target(folder, name, child.attrGet("href"), paths)
                if href:
                    child.attrSet("href", href)
                else:
                    # An address such as the local preview server is useful as text only.
                    child.attrs.clear()
                    child.tag = "span"
                    inactive = True
            elif child.type == "link_close" and inactive:
                child.tag = "span"
                inactive = False
    output = md.renderer.render(body, md.options, {})
    tables = iter(range(1, output.count("<table>") + 1))
    output = re.sub(
        "<table>",
        lambda _: (
            f'<div class="scroll" tabindex="0" role="group" aria-label="Reference table {next(tables)}"><table>'
        ),
        output,
    ).replace("</table>", "</table></div>")
    toc = (
        f'<div class="contents"><h2>On this page</h2><ol>{"".join(items)}</ol></div>'
        if len(items) > 1
        else ""
    )
    return toc + '<div class="reference">' + output + "</div>"


def install(folder, data, article):
    paths = data.get("handbook")
    if not paths:
        return
    listing = []
    for group, docs in SECTIONS.items():
        rows = []
        for name, (title, summary) in docs.items():
            if name not in paths:
                continue
            file = paths[name]
            rows.append(
                f'<li><a href="{posixpath.basename(file)}">{h(title)}</a><span>{h(summary)}</span></li>'
            )
            body = f"""<div class="readlinks"><a href="index.html">All guides</a><a href="../{name}" download>Download Markdown</a></div>
            {render(folder, name, paths)}
            <div class="readlinks"><a href="#study">Back to top</a><a href="index.html">All guides</a></div>"""
            write(folder / file, article(title, group, summary, body, data))
        if rows:
            listing.append(
                f'<section><h2>{h(group)}</h2><ul class="guide-index">{"".join(rows)}</ul></section>'
            )
    write(
        folder / "guides/index.html",
        article(
            "Handbook",
            "MatterBench documentation",
            "Follow a result back to its source, run an experiment or design a new task. Every guide is available as Markdown.",
            "".join(listing),
            data,
        ),
    )
