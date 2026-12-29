"""Portable, inert evidence bundles. Keep raw experiments private."""

import json
import re
import shutil
import statistics
import subprocess
import tempfile
import zipfile
from pathlib import Path
from . import PKG, VERSION
from .adapters import filename
from .core import digest, encode, ident, lines, read, requirements, write
from .privacy import redact
from .runner import records
from .world import assets, validate

CAPTURES = (
    "overview",
    "ground",
    "interior",
    "detail",
    "night",
    "balcony",
    "sweep",
    "off",
    "transit",
    "plates",
    "won",
)
SAFE_TYPES = {".json", ".jsonl", ".txt", ".png"}


def reject_links(folder):
    if folder.is_symlink() or any(p.is_symlink() for p in folder.rglob("*")):
        raise ValueError(f"Refusing symbolic links under {folder}")


def fingerprint(folder):
    return {
        f.relative_to(folder).as_posix(): digest(f.read_bytes())
        for f in sorted(folder.rglob("*"))
        if f.is_file() and f != folder / "checksums.json"
    }


def verify(folder):
    if folder.is_file():
        with tempfile.TemporaryDirectory() as td:
            path = open_example(folder, Path(td) / "bundle")
            return len(read(path / "experiment.json")["runs"])
    reject_links(folder)
    if not (folder / "checksums.json").is_file() or read(folder / "checksums.json") != fingerprint(folder):
        raise ValueError("Bundle inventory or SHA-256 mismatch")
    if any(f.suffix not in SAFE_TYPES for f in folder.rglob("*") if f.is_file()):
        raise ValueError("Unexpected file type")
    meta = read(folder / "experiment.json")
    if meta.get("schema") != 1 or not meta.get("runs"):
        raise ValueError("Empty experiment")
    ident(meta["id"])
    if len(set(meta["runs"])) != len(meta["runs"]):
        raise ValueError("Duplicate run")
    for run in meta["runs"]:
        path = folder / ident(run)
        result = read(path / "result.json")
        if result["id"] != run or result["experiment"] != meta["id"]:
            raise ValueError("Inconsistent run")
        if not run.startswith(meta["id"] + "-t") or result["configuration"]["run"] != run:
            raise ValueError("Inconsistent run ID")
        if read(path / "task.json") != meta["tasks"][result["configuration"]["task"]]:
            raise ValueError("Inconsistent brief")
        spec = meta["tasks"][result["configuration"]["task"]]
        final = result["grade"]
        checks = final["checks"]
        if result["configuration"].get("vm_source_only") and (
            result["configuration"]["environment"] != "virtualmatter"
            or result["configuration"].get("vm_test")
            or final["passed"]
            or final["failed"]
            or any(
                final["execution"].get(k) is not None
                for k in ("runtime", "render", "connection", "publication")
            )
        ):
            raise ValueError("Source-only records cannot claim execution or behavior")
        if (
            result["status"] != final["status"]
            or final["total"] != len(checks)
            or any(
                sum(x["status"] == status for x in checks) != final[key]
                for status, key in (("pass", "passed"), ("fail", "failed"), ("review", "review"))
            )
            or any(x["status"] not in ("pass", "fail", "review") for x in checks)
        ):
            raise ValueError("Inconsistent grade totals")
        if result["status"] == "success" and (
            len(result["steps"]) != len(spec["turns"])
            or [x["id"] for x in checks] != [x["id"] for x in requirements(spec)]
            or final["passed"] != final["total"]
            or any(final["execution"][k] is not True for k in ("build", "render", "runtime", "connection"))
            or final != result["steps"][-1]["grade"]
        ):
            raise ValueError("Incomplete success claim")
        for i, step in enumerate(result["steps"], 1):
            if step["turn"] != i or step["attempts"] not in (1, 2):
                raise ValueError("Invalid snapshot order")
            if step["artifact"] != f"steps/{i:02}/attempt-{step['attempts']}":
                raise ValueError("Invalid snapshot reference")
        if result.get("source") not in (
            None,
            "world.json",
            "world.json.txt",
            "World.lua.txt",
            "main.js.txt",
        ):
            raise ValueError("Invalid source reference")
        if not set(result.get("captures", [])) <= set(CAPTURES):
            raise ValueError("Invalid view reference")
        for attempt in result.get("attempt_log", []):
            if not re.fullmatch(r"steps/[0-9]{2,5}/attempt-[12]", attempt["path"]):
                raise ValueError("Invalid attempt reference")
        if (path / "world.json").exists():
            validate(read(path / "world.json"))
    return len(meta["runs"])


def portable(root, destination, reviewed=False):
    reject_links(root)
    p = read(root / "manifest.json")
    rs = records(root)
    if len(rs) != len(p["jobs"]):
        raise ValueError("Partial experiment. Resume before export.")
    destination.mkdir(parents=True, exist_ok=False)
    write(
        destination / "experiment.json",
        redact(
            {
                "id": p["id"],
                "plan": p["plan_id"],
                "schema": 1,
                "version": VERSION,
                "started": p["started"],
                "suite": p["suite"],
                "command": p["command"],
                "seed": p["seed"],
                "host": p["host"],
                "experiment_cost": p["experiment_cost"],
                "runs": [r["id"] for r in rs],
                "instructions": p["instructions"],
                "routes": p["routes"],
                "tasks": p["tasks"],
            }
        ),
    )
    write(destination / "reproduction-models.json", redact(p["rules"]))
    for r in rs:
        run = ident(r["id"])
        path = root / run
        out = destination / run
        c = r["configuration"]
        trusted = c["agent"] == "fixture" and c["environment"] == "threejs" and c["track"] == "controlled"
        include = trusted or reviewed
        public = redact(r)
        public["media"] = include
        public["captures"] = []
        public["source"] = None
        public["kind"] = "fixture" if c["agent"] == "fixture" else "model"
        write(out / "task.json", redact(read(path / "task.json")))
        write(out / "events.json", redact(lines(path / "execution/events.jsonl")))
        public["attempt_log"] = []
        public["ratings"] = {}
        for layer in ("visual", "player"):
            votes = [
                read(f)["raw"]["scores"] for f in (path / "evaluation/reviews").glob(layer + "-*.json")
            ]
            if votes:
                public["ratings"][layer] = {
                    "count": len(votes),
                    "dimensions": {k: statistics.mean(v[k] for v in votes) for k in votes[0]},
                }
        steps = {s["turn"]: s for s in r["steps"]}
        for source in sorted((path / "steps").glob("*/attempt-*")):
            relative = source.relative_to(path).as_posix()
            if not re.fullmatch(r"steps/[0-9]{2,5}/attempt-[12]", relative):
                continue
            n = int(source.parent.name)
            step = steps.get(n)
            attempt = int(source.name.split("-")[-1])
            dest = out / relative
            final = bool(step and step == r["steps"][-1] and attempt == step["attempts"])
            public["attempt_log"].append(
                {
                    "path": relative,
                    "turn": n,
                    "attempt": attempt,
                    "status": read(source / "grade.json")["status"]
                    if (source / "grade.json").exists()
                    else r["status"],
                    "trace": (source / "observation.json").exists(),
                    "calls": (source / "calls.jsonl").exists(),
                    "tools": (source / "tools.jsonl").exists(),
                    "completed_turn": bool(step),
                }
            )
            for f in ("grade.json", "observation.json"):
                if (source / f).exists():
                    write(dest / f, redact(read(source / f)))
            for log in ("tools", "calls"):
                if (source / (log + ".jsonl")).exists():
                    rows = lines(source / (log + ".jsonl"))
                    if not include:
                        for row in rows:
                            row.pop("prompt", None)
                            row.pop("system", None)
                    if log == "tools":
                        for row in rows:
                            if row.get("tool") == "edit_scene" and row.get("status") == "build_error":
                                public["attempt_log"][-1]["edit_error"] = redact(
                                    str(row.get("response", ""))
                                )[:300]
                    write(dest / (log + ".json"), redact(rows))
            if not include:
                continue
            for view in CAPTURES:
                image = source / "screenshots" / (view + ".png")
                if not image.exists():
                    continue
                data = image.read_bytes()
                if not data.startswith(b"\x89PNG\r\n\x1a\n") or len(data) > 16_000_000:
                    raise ValueError("Invalid screenshot")
                # Final captures have a single canonical copy at the run root.
                write((out if final else dest) / (view + ".png"), data)
                if final:
                    public["captures"].append(view)
                public["attempt_log"][-1].setdefault("captures", {})[view] = (
                    ("" if final else relative + "/") + view + ".png"
                )
            name = filename(c)
            if (source / "response.txt").is_file():
                public["attempt_log"][-1]["response"] = True
                write(dest / "response.txt", redact((source / "response.txt").read_text()))
            if (source / "input.md").is_file():
                write(dest / "input.txt", redact((source / "input.md").read_text()))
            if not (source / "source" / name).exists():
                continue
            raw = (source / "source" / name).read_text()
            if step and digest(raw.encode()) != step["source_sha256"] and attempt == step["attempts"]:
                raise ValueError("Source changed since evaluation")
            text = redact(raw)
            dstname = name + ".txt"
            if name == "world.json":
                try:
                    world = validate(json.loads(raw))
                    if "goal" in world and redact(world["goal"]) != world["goal"]:
                        world["goal"] = redact(world["goal"])
                        text = encode(world)
                    elif text != raw:
                        raise ValueError("Redacted world must stay inert")
                    dstname = "world.json"
                except (ValueError, TypeError, RecursionError, OverflowError):
                    pass
            public["attempt_log"][-1]["source"] = dstname
            public["attempt_log"][-1]["source_redacted"] = raw != text
            write(dest / dstname, text)
            if final:
                public["source"] = dstname
                write(out / dstname, text)
        write(out / "result.json", public)
    write(destination / "checksums.json", fingerprint(destination))
    verify(destination)
    return destination


def archive(src, out):
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for path in sorted(src.rglob("*")):
            if path.is_file():
                z.write(path, path.relative_to(src))


def make_viewer(directory):
    directory.mkdir(exist_ok=True, parents=True)
    source = assets()
    # Only the distributed gallery gets the fallback UI. The test runner still
    # loads the exact authored viewer, so fallback imagery cannot earn a pass.
    code = source["player.js"].rstrip()
    shell = PKG / "web"
    # Give the distributed touch panel access to the existing walk and camera
    # functions. The frozen grader loads player.js directly, without this panel.
    hook = b"  if (auto) {"
    if not code.endswith(b"\nstart();") or code.count(hook) != 1:
        raise ValueError("Check gallery controls against the current viewer")
    controls = (
        b"  if (!auto) enablePhone({canvas, move, key, setView, has, "
        b"current: () => ({view, yaw, aboard, atEnd, moving, on, night})});\n"
    )
    source["player.js"] = (
        code.removesuffix(b"start();").replace(hook, controls + hook)
        + (shell / "standalone-player.js").read_bytes()
    )
    source["viewer.css"] += b"\n" + (shell / "standalone-player.css").read_bytes()
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        for k, b in source.items():
            write(tmp / k, b)
        bundle = subprocess.run(
            [
                "node_modules/.bin/esbuild",
                str(tmp / "player.js"),
                "--bundle",
                "--minify",
                "--format=iife",
                "--legal-comments=inline",
                "--log-level=error",
            ],
            capture_output=True,
            check=True,
        )
    write(directory / "player.js", bundle.stdout)
    for k in ("viewer.css", "THREE-LICENSE.txt"):
        write(directory / k, source[k])


def playable(world, out, relative):
    page = (PKG / "viewer" / "index.html").read_text()
    images = [name for name in CAPTURES if (out.parent / (name + ".png")).is_file()]
    links = "".join(f'<a href="{name}.png">{name.title()} image</a>' for name in images)
    if (out.parent / "world.json").is_file():
        links += '<a href="world.json" download>World JSON</a>'
    thumbnail = (
        f'<template><img src="{images[0]}.png" alt="Saved image of this build ({images[0]})"></template>'
        if images
        else ""
    )
    poster = f"""<main id="world-poster"><section>{thumbnail}
<h1 aria-live="polite">World preview</h1>
<p>Interactive playback requires JavaScript and WebGL 2. If the scene does not open, try a browser with graphics acceleration.</p>
<div>{links}</div></section></main>"""
    page = page.replace(", user-scalable=no", "").replace("<body>", "<body>\n" + poster)
    safe = encode(validate(world)).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    page = page.replace('href="viewer.css"', f'href="{relative}viewer.css"').replace(
        '<script type="module" src="player.js"></script>',
        f'<script type="application/json" id="world">{safe}</script><script src="{relative}player.js"></script>',
    )
    write(out, page)


def export(root, reviewed):
    target = Path("exports") / ident(root.name)
    if target.exists() or target.with_suffix(".zip").exists():
        for i in range(2, 10000):
            next_path = target.with_name(target.name + f"-v{i}")
            if not next_path.exists() and not next_path.with_suffix(".zip").exists():
                target = next_path
                break
        else:
            raise FileExistsError("Too many existing exports")
    portable(root, target, reviewed)
    archive(target, target.with_suffix(".zip"))
    return target


def open_example(zip_path, destination):
    """Unpack only a bounded set of inert regular files. Never follow archive links."""
    destination.mkdir(parents=True, exist_ok=False)
    with zipfile.ZipFile(zip_path) as z:
        size = sum(item.file_size for item in z.infolist())
        if size > 150_000_000 or len(z.infolist()) > 15000:
            raise ValueError("Example too large")
        if shutil.disk_usage(destination).free < size + 96_000_000:
            raise ValueError("Insufficient space to examine archive")
        names = set()
        for item in z.infolist():
            p = Path(item.filename)
            if (
                not re.fullmatch(r"[a-zA-Z0-9._/-]{1,240}", item.filename)
                or p.is_absolute()
                or ".." in p.parts
                or p.suffix not in SAFE_TYPES
                or item.filename != p.as_posix()
                or len(p.parts) > 8
                or item.filename.casefold() in names
                or (item.external_attr >> 16) & 0o170000 not in (0, 0o100000)
                or item.file_size > 32_000_000
            ):
                raise ValueError("Unexpected archive path")
            names.add(item.filename.casefold())
            write(destination / p, z.read(item))
    verify(destination)
    return destination
