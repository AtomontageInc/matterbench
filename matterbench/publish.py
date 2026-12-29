"""Static presentation. A localhost player serves only a disposable, validated world."""

import gzip
import json
import posixpath
import re
import shutil
import subprocess
import tempfile
from html import escape as h
from pathlib import Path
from zipfile import ZipFile
from . import PKG, VERSION
from .bundles import archive, export, make_viewer, playable, portable, verify
from .core import ARCHIVE_PATH, RUNS, archive_catalog, catalog, digest, encode, ident, read, write
from .grading import aggregate
from .experiment_index import experiment_index
from .runner import records
from . import (
    articles,
    axes,
    family,
    farm_results,
    floor_replay,
    railway,
    snapshot,
    study,
    visual_pairs,
    walking,
)

INDEX_FILES = (
    "trials.csv",
    "calls.csv",
    "checks.csv",
    "edits.csv",
    "COLUMNS.md",
    "summary.json",
    "SHA256SUMS",
)
EXAMPLE_SOURCES = (*INDEX_FILES, "README.md", "studies.json", "transitions.json", "report.html")
# The field archives were added after the pilot replay. A locally restored set
# must match the released tables exactly to use the original-only field view.
PILOT_FIELD_INVENTORY = "d6701e14090f788521fd953850144ff95e23d5803c786546cfdab796c518e390"


def link_guides(path, supplements):
    """Keep local citations usable in an extracted example gallery.

    Only read the project's own Git snapshot and the already verified gallery files.
    A reference in a guide never authorizes reading another path on the host.
    """
    locations = {"site/index.html": "index.html", **{"docs/" + k: k for k in supplements}}
    for z in (path / "downloads").glob("exp-*.zip"):
        locations["examples/" + z.name] = "downloads/" + z.name
    with ZipFile(path / "repository.zip") as snapshot:
        files = {
            name
            for name in snapshot.namelist()
            if re.fullmatch(r"[\w./-]+", name) and not {"", ".", ".."}.intersection(name.split("/"))
        }
        folders = {}
        for name in files:
            parent, _, child = name.rpartition("/")
            while parent:
                folders.setdefault(parent, set()).add(child)
                parent, _, child = parent.rpartition("/")
            if name in locations:
                continue
            if name.startswith("examples/") and name.removeprefix("examples/") in EXAMPLE_SOURCES:
                locations[name] = "downloads/" + name.removeprefix("examples/")
            elif name.startswith("docs/controls-replay/") and name.endswith((".png", ".json")):
                locations[name] = name.removeprefix("docs/")
            elif name in ("website/static/OFL.txt", "phase2/settled-views.patch") or re.fullmatch(
                r"website/copy/[\w-]+\.toml", name
            ):
                locations[name] = name
            elif name in ("website/bench/copy.toml", "website/bench/data/scenes.csv"):
                locations[name] = name
            elif name in ("website/bench/base.html", "website/bench/method.html"):
                locations[name] = name + ".txt"
            elif name.startswith("phase2/") and name.endswith((".txt", ".zip", ".csv")):
                locations[name] = name
            elif name.endswith((".md", ".json", ".png")):
                locations[name] = name
            elif name.endswith((".py", ".mjs", ".js", ".lua", ".gbnf")):
                locations[name] = name + ".txt"

        pending = {n for n in locations if n.endswith(".md") and "/" not in n}
        pending.update("docs/" + k for k in supplements if k.endswith(".md"))
        pending.update("examples/" + k for k in EXAMPLE_SOURCES if "examples/" + k in locations)
        written = set()
        while pending:
            src = pending.pop()
            if src in written:
                continue
            written.add(src)
            dest = path / locations[src]
            if not src.endswith(".md"):
                if not dest.exists():
                    write(dest, snapshot.read(src))
                continue

            def relative(match, base=locations[src]):
                target, _, anchor = match[1].partition("#")
                key = posixpath.normpath(posixpath.join(posixpath.dirname(src), target))
                if src.startswith("phase2/") and target.startswith("/phase2/"):
                    return "](https://bench.virtualmatter.ai" + match[1] + ")"
                if target and key in folders and key not in locations:
                    # GitHub opens a directory's README even when the link has no trailing slash.
                    index = key + "/README.md"
                    if index in locations:
                        key = index
                    else:
                        # Keep images, templates and scripts in the ZIP and list their names.
                        listing = key + "/contents.txt"
                        body = f"Open repository.zip and browse to {key}/\n\n"
                        write(path / listing, body + "\n".join(sorted(folders[key])) + "\n")
                        return "](" + posixpath.relpath(listing, posixpath.dirname(base) or ".") + ")"
                if not target or target.startswith("/") or key not in locations:
                    return match[0]
                pending.add(key)
                ref = posixpath.relpath(locations[key], posixpath.dirname(base) or ".")
                return "](" + ref + ("#" + anchor if anchor else "") + ")"

            content = snapshot.read(src).decode()
            write(dest, re.sub(r"\]\(([^)]+)\)", relative, content))
            if src == "examples/COLUMNS.md":
                # The root and downloads copies have distinct relative paths.
                write(
                    path / "COLUMNS.md",
                    re.sub(r"\]\(([^)]+)\)", lambda m: relative(m, "COLUMNS.md"), content),
                )


def validation_cases(path, data):
    """Release replayable cases verified against their original scene and capture hashes."""
    root = Path("docs/probe-worlds")
    if not Path("docs/probe-controls.json").is_file():
        return
    log = read("docs/probe-controls.json")
    for key, sha in log["inputs"].items():
        if not re.fullmatch(r"(matterbench|scripts|tasks)/[\w/.-]+", key) or ".." in key.split("/"):
            raise ValueError("Unexpected validation source path")
        source = ARCHIVE_PATH / key if key.startswith("tasks/") else Path(key)
        if key == "matterbench/browser.py":
            # The replay added opt-in browser selection. Preserve the measured
            # Chromium-only version as inert data, as with the original tasks.
            source = Path("docs/history/probe-browser.py.txt")
        if source.is_symlink() or digest(source.read_bytes()) != sha:
            raise ValueError(f"Grader validation input changed {key}")
        if key == "matterbench/browser.py":
            write(path / "validation/browser.py.txt", source.read_bytes())
    with gzip.open(root / "cases.json.gz", "rb") as stream:
        worlds = json.loads(stream.read(4_000_000))
    for row in log["records"]:
        name = ident(row["task"]) + "-" + ident(row["variant"])
        world = worlds.pop(name)
        if digest(world) != row["world_sha256"]:
            raise ValueError("Grader case changed")
        dest = path / "validation" / name
        write(dest / "world.json", world)
        if row["kind"] == "boundary":
            png = (root / f"{name}.png").read_bytes()
            if digest(png) != row["overview_sha256"]:
                raise ValueError("Grader validation image changed")
            write(dest / "overview.png", png)
        playable(world, dest / "play.html", "../../player/")
    if worlds:
        raise ValueError("Unexpected grader cases")
    write(path / "validation" / "results.json", log)
    data["validation"] = log["records"]


def replay_scope(observed, available):
    """Return original-only IDs, or None for a partial copy of the replay set."""
    expected = observed["archives"]
    if observed["schema"] != 1 or any(
        expected[k] != available[k] for k in expected.keys() & available.keys()
    ):
        raise ValueError("Stale transition evidence. Recheck the archive versions.")
    extra = available.keys() - expected.keys()
    if not extra:
        return set() if available.keys() == expected.keys() else None
    inventory = "".join(f"{sha}  {key}.zip\n" for key, sha in sorted(available.items()))
    if (
        extra != {b["plan"] + "-001" for b in study.plan_data()}
        or digest(inventory.encode()) != PILOT_FIELD_INVENTORY
        or observed != read("docs/history/pilot-transitions.json")
    ):
        raise ValueError("Unrecognized archives outside the pilot replay")
    return extra


def example_evidence(path, roots, data):
    """Keep the supplied interpretations and tables associated with their exact source archives."""
    examples = Path("examples")
    transitions = examples / "transitions.json"
    if not transitions.is_file():
        return
    observed = read(transitions)
    available = {r.stem: digest(r.read_bytes()) for r in roots}
    original_only = replay_scope(observed, available)
    if original_only is None:
        return
    inventory = examples / "SHA256SUMS"
    expected = "".join(f"{sha}  {key}.zip\n" for key, sha in sorted(available.items()))
    if inventory.exists() and inventory.read_text(encoding="ascii") != expected:
        if original_only:
            raise ValueError("The field and pilot archive manifest changed")
        # A partial checkout can show individual records without the full tables.
        return
    if original_only:
        field = study.verified_runs(data["experiments"], data["runs"], data["tasks"])
        data["replay_scope"] = {
            "replayed_archives": sorted(observed["archives"]),
            "original_only_archives": sorted(original_only),
            "original_only_trials": len(field),
        }
    data["transitions"] = observed["transitions"]
    shutil.copyfile(transitions, path / "transitions.json")
    visual_pairs.publish(path, data)
    validation_cases(path, data)
    if "farm" in data["tasks"]:
        from .reference import include_farm

        data["farm_reference"] = include_farm(path, data["tasks"]["farm"])
    if not original_only and any(r["configuration"].get("variant") == "field-v1" for r in data["runs"]):
        data["field"] = study.calculate(
            data["experiments"], data["runs"], data["tasks"], data["transitions"]
        )
        review = railway.from_release(path / "data", data["runs"], observed["archives"])
        data["railway_review"] = review
        data["field"] = railway.annotate(data["field"], review)
        study.save_report(data["field"], path / "field")
        railway.save_review(path / "field", review)
        from .peers import publish as publish_peers

        publish_peers(path, data)
        walking.publish(path, data, observed["archives"])
        floor_replay.publish(path, data, observed["archives"])
    if any(r["configuration"].get("variant") == farm_results.CONDITION for r in data["runs"]):
        data["farm_pilot"] = farm_results.calculate(data["experiments"], data["runs"], data["tasks"])
        farm_results.save_report(data["farm_pilot"], path / "farm")
    if any(r["configuration"].get("variant") == axes.CONDITION for r in data["runs"]):
        data["axes"] = axes.calculate(data["experiments"], data["runs"], data["tasks"], path / "data")
        axes.save_report(data["axes"], path / "axes")
    if any(r["configuration"].get("variant") == family.CONDITION for r in data["runs"]):
        data["family"] = family.calculate(data["experiments"], data["runs"], data["tasks"], path / "data")
        family.save_report(data["family"], path / "family")
    for name in INDEX_FILES:
        if not (examples / name).is_file():
            return
    for name in INDEX_FILES:
        shutil.copyfile(examples / name, path / name)
        shutil.copyfile(examples / name, path / "downloads" / name)
    write(
        path / "downloads/report.html",
        experiment_index(data["experiments"], data["runs"], data["groups"], True),
    )
    data["edit_table"] = True
    if not (examples / "studies.json").is_file():
        return
    studies = read(examples / "studies.json")
    by_id = {r["id"]: r for r in data["runs"]}
    for entry in studies:
        trial = by_id[ident(entry["run"])]
        if (
            trial["kind"] != "model"
            or entry["view"] not in ("task", "history")
            or ("overview" not in trial["captures"] and entry["run"] not in data["excerpts"])
        ):
            raise ValueError("Study reference needs a reviewed model capture or source.")
    data["studies"] = studies
    replay = Path("docs/controls-replay")
    if (replay / "replay.json").is_file():
        records = read(replay / "replay.json")
        for key, sha in records["archives"].items():
            if observed["archives"].get(key) != sha:
                raise ValueError("The camera-controls replay uses different sources")
        dest = path / "controls-replay"
        seen = set()
        for item in records["results"]:
            run, layout = ident(item["run"]), ident(item["layout"])
            if (
                layout not in ("core", "mapped", "namespace")
                or (run, layout) in seen
                or by_id[run]["steps"][0]["source_sha256"] != item["source_sha256"]
            ):
                raise ValueError("Invalid replay or source checksum")
            seen.add((run, layout))
            for name in ("overview.png", "ground.png"):
                image = replay / run / layout / name
                if image.is_symlink() or digest(image.read_bytes()) != item["frames"][name]:
                    raise ValueError("Changed replay capture")
                write(dest / run / layout / name, image.read_bytes())
        if len(seen) != 3 * len({run for run, _ in seen}):
            raise ValueError("Incomplete set of replay conditions")
        write(dest / "replay.json", records)
        data["controls_replay"] = records
    for name in (
        "independent-audits.json",
        "PILOT_RESULTS.md",
        "RAILWAY_REVIEW.md",
        "PEER_REVIEW.md",
        "STARTING_FLOOR.md",
        "source-audits.json",
        "FIELD_PROTOCOL.md",
        "FARM_PROTOCOL.md",
        "AXES_PROTOCOL.md",
        "axes-plan.json",
        "FAMILY_PROTOCOL.md",
        "family-plan.json",
        "farm-plan.json",
        "field-plan.json",
        "probe-controls.json",
    ):
        if (Path("docs") / name).is_file():
            shutil.copyfile(Path("docs") / name, path / name)
            data.setdefault("supplements", []).append(name)


def report(root):
    rs = records(root)
    config = read("benchmark.json")
    plan = read(root / "manifest.json")
    brand = h(config["name"])
    styles = (PKG / "web" / "report.css").read_text()

    def html(title, content):
        return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{brand} · {h(title)}</title><style>{styles}</style><main><b>{brand} / {VERSION}</b><h1>{h(title)}</h1>{content}</main></html>"""

    rows = []
    for r in rs:
        c = r["configuration"]
        g = r["grade"]
        m = r["metrics"]
        name = plan["tasks"][c["task"]]["title"]
        flag = "Authored fixture" if c["agent"] == "fixture" else "Model output"
        cost = (
            "No inference"
            if m["cost_kind"] == "no_inference"
            else f"{m['inference_usd']} USD"
            if m["inference_usd"] is not None
            else "Unknown"
        )
        label = f"{name} · {c['environment']} · {c['model']} · {c['workflow']}"
        if "documentation_variant" in c:
            label += " · guide " + c["documentation_variant"]
        body = f'<b>{h(flag)} / {h(c["track"])}</b><h2 class="{ident(r["status"])}">{h(r["status"].replace("_", " "))}</h2>'
        if c.get("vm_source_only"):
            body += "<p>Source only. No Virtual Matter execution.</p>"
        if "compiler" in g["execution"]:
            parse = g["execution"]
            body += (
                f"<p>{h(parse['compiler'])} · syntax {'accepted' if parse['syntax'] else 'rejected'}</p>"
            )
        body += f"<p>{g['passed']} / {g['total']} verified · {g['review']} pending · {m['wall_seconds']:.2f} s · {h(cost)}</p>"
        loc = root / ident(r["id"])
        img = (
            '<img src="screenshots/overview.png" alt="Overview">'
            if (loc / "screenshots/overview.png").exists()
            else ""
        )
        rows.append(
            f'<a class="card" href="{r["id"]}/report.html">{img.replace("screenshots/", r["id"] + "/screenshots/")}<h3>{h(label)}</h3>{body}</a>'
        )
        checks = "".join(
            f'<li class="{ident(x["status"])}">{h(x["status"])} · {h(x["criterion"])}<small>{h(x["evidence"])}</small></li>'
            for x in g["checks"]
        )
        steps = "".join(
            f'<li><a href="steps/{s["turn"]:02}/snapshot.json">Turn {s["turn"]}</a> · {s["attempts"]} attempt(s) · {s["seconds"]:.2f} s · {s["grade"]["passed"]} verified</li>'
            for s in r["steps"]
        )
        msg = "".join("<p>" + h(str(e)) + "</p>" for e in g["errors"])
        write(
            loc / "report.html",
            html(
                label,
                f'<a href="../report.html">← Experiment</a> · <a href="result.json">Record</a> · <a href="task.json">Task</a> · <a href="execution/events.jsonl">Log</a>{body}{msg}{img}<h2>Requirements</h2><ul>{checks}</ul><h2>Snapshots</h2><ol>{steps}</ol><pre>{h(r["command"])}</pre>',
            ),
        )
    write(root / "summary.json", aggregate(rs))
    write(
        root / "report.html",
        html(
            f"Experiment · {root.name}",
            f'<a href="manifest.json">Manifest</a> · <a href="summary.json">Grouped metrics</a><p>{len(rs)} recorded / {len(plan["jobs"])} allocated. Review and blocked outcomes do not establish success. A fixture is not a model trial.</p><div>{"".join(rows)}</div><pre>{h(plan["command"])}</pre>',
        ),
    )
    return root / "report.html"


def build_site(out, experiments=None, reviewed=(), examples=False, *, public_repository=None):
    if (
        out.resolve() == Path.cwd()
        or out.resolve() in Path.cwd().parents
        or any(
            p.resolve() == out.resolve() or p.resolve() in out.resolve().parents
            for p in (
                RUNS,
                Path("private"),
                Path("exports"),
                Path("ballots"),
                Path("examples"),
                Path(".git"),
            )
        )
    ):
        raise ValueError("Unsafe output directory")
    marker = out / ".matterbench"
    if out.is_symlink() or (
        out.exists()
        and (
            not out.is_dir()
            or (
                any(out.iterdir())
                and (
                    marker.is_symlink()
                    or not marker.is_file()
                    or marker.read_text() != "generated by matterbench\n"
                )
            )
        )
    ):
        raise ValueError("Select an empty or previously generated site directory")
    if examples and (experiments or reviewed):
        raise ValueError("Choose local experiments or bundled examples")
    roots = (
        [RUNS / ident(s) for s in experiments]
        if experiments
        else sorted(f.parent for f in RUNS.glob("*/manifest.json"))
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        path = Path(tmp) / "site"
        path.mkdir()
        for asset in (
            "app.js",
            "article.css",
            "axes.js",
            "briefs.js",
            "descent.js",
            "family.js",
            "floor.js",
            "index.html",
            "look.js",
            "mark.svg",
            "report.css",
            "style.css",
            "study.css",
            "study.js",
            "walking.js",
        ):
            source = PKG / "web" / asset
            if source.is_symlink():
                raise ValueError("Gallery assets must be regular files")
            shutil.copyfile(source, path / asset)
        write(path / ".matterbench", "generated by matterbench\n")
        make_viewer(path / "player")
        for family in ("public-sans",):
            src = Path("node_modules/@fontsource-variable") / family
            shutil.copyfile(
                src / "files" / (family + "-latin-wght-normal.woff2"), path / (family + ".woff2")
            )
            shutil.copyfile(src / "LICENSE", path / (family + "-LICENSE.txt"))
        runs = []
        excerpts = {}
        tasks = archive_catalog() if examples else catalog()
        for tid, task in tasks.items():
            write(path / "briefs" / (ident(tid) + ".json"), task)
        experiments = {}
        if examples:
            roots = sorted(Path("examples").glob("exp-*.zip"))
            if not roots:
                raise ValueError("No reference archives found in examples/")
        for root in roots:
            if examples:
                from .bundles import open_example

                exp = ident(root.stem)
                bundle = open_example(root, Path(tmp) / exp)
            else:
                p = read(root / "manifest.json")
                exp = ident(p["id"])
                if exp != root.name:
                    raise ValueError("Experiment ID mismatch")
                bundle = portable(root, Path(tmp) / exp, reviewed=exp in reviewed)
            experiments[exp] = read(bundle / "experiment.json")
            if experiments[exp]["id"] != exp:
                raise ValueError("Experiment ID mismatch")
            download = path / "downloads" / (exp + ".zip")
            if examples:
                download.parent.mkdir(exist_ok=True)
                shutil.copyfile(root, download)
            else:
                archive(bundle, download)
            for rid in experiments[exp]["runs"]:
                r = read(bundle / rid / "result.json")
                dest = path / "data" / rid
                dest.parent.mkdir(exist_ok=True)
                (bundle / rid).rename(dest)
                if r.get("media") and r.get("source") in ("World.lua.txt", "main.js.txt"):
                    # Preserve a text preview for file:// browsing. Never load these as scripts.
                    with (dest / r["source"]).open(encoding="utf-8") as program:
                        text = program.read(12001)
                    excerpts[rid] = text[:12000] + (
                        "\n… See the full source file." if len(text) > 12000 else ""
                    )
                if (dest / "world.json").exists():
                    playable(read(dest / "world.json"), dest / "play.html", "../../player/")
                for step in r["steps"]:
                    folder = dest / "steps" / f"{step['turn']:02}" / f"attempt-{step['attempts']}"
                    if (folder / "world.json").exists():
                        playable(
                            read(folder / "world.json"), folder / "play.html", "../../../../../player/"
                        )
                runs.append(r)
        runs.sort(key=lambda r: r["started"], reverse=True)
        setup = read("benchmark.json")
        if public_repository:
            setup["repository"] = public_repository
        data = {
            "setup": setup,
            "tasks": tasks,
            "runs": runs,
            "experiments": experiments,
            "groups": aggregate(runs),
            "excerpts": excerpts,
        }
        if examples:
            example_evidence(path, roots, data)
        for src in (
            "README.md",
            "METHODOLOGY.md",
            "REPRODUCIBILITY.md",
            "ADAPTERS.md",
            "TASKS.md",
            "FINDINGS.md",
            "EXECUTIVE_SUMMARY.md",
            "SECURITY.md",
        ):
            if Path(src).exists():
                shutil.copyfile(src, path / src)
        # A tracked, source-only snapshot makes reproduction possible without a public remote.
        if (
            Path(".git").exists()
            and shutil.which("git")
            and subprocess.run(["git", "rev-parse", "--verify", "HEAD"], capture_output=True).returncode
            == 0
        ):
            snapshot.current(path, EXAMPLE_SOURCES if examples else ())
            data["source"] = True
            if examples and data.get("studies"):
                data["sampling_snapshots"] = snapshot.runners(path)
                link_guides(path, data.get("supplements", []))
                data["linked_guides"] = True
        articles.install(path, data)
        index = path / "index.html"
        write(index, articles.source_navigation(index.read_text(), data))
        write(path / "catalog.json", data)
        write(path / "records.js", "window.MB=" + encode(data).replace("<", "\\u003c") + ";\n")
        if out.exists():
            shutil.rmtree(out)
        path.rename(out)
    return out / "index.html"


def dispatch_public(a):
    if a.command == "site":
        print(build_site(a.out, a.experiment, a.reviewed, a.examples))
    if a.command == "replay":
        from .replay import replay

        replay(a.run, a.step, a.port, a.archive, a.shared)
    if a.command == "export":
        print(export(RUNS / ident(a.experiment), a.reviewed))
    if a.command == "verify":
        print(verify(a.folder), "verified run records")
