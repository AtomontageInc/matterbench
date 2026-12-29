"""A starter-kit diagnostic on saved Signal Rock outputs. Original grades never change."""

from collections import Counter
from pathlib import Path

from . import axes, study
from .bundles import playable
from .core import ARCHIVE_PATH, digest, encode, ident, read, write
from .world import assets, validate

PROTOCOL = "b63a19d72dfea9fe46e341c02361677a1664c00318d07bfbf88e30932b9ff459"
CHECKS = ("walk", "spin", "switch")
VIEWS = ("overview", "ground")
KITS = ("edits", "assembly")
STATES = ("both", "new", "lost", "neither", "unobserved")
LOCATION = Path("docs/floor-replay")


def inputs(*, historical=False):
    """Bind the descriptive evidence to the tools, task and documented replay rule."""
    names = (
        "docs/STARTING_FLOOR.md",
        "scripts/inspect_floor.py",
        "tasks/signal.json",
        "matterbench/axes.py",
        "matterbench/floor_replay.py",
        "matterbench/browser.py",
        "matterbench/grading.py",
        "matterbench/world.py",
    )

    # Replays always use the pre-mobile task. Fresh runs record their current drivers.
    def source(name):
        if name.startswith("tasks/"):
            return ARCHIVE_PATH / name
        if historical and name in ("scripts/inspect_floor.py", "matterbench/floor_replay.py"):
            return ARCHIVE_PATH / (name + ".txt")
        return Path(name)

    files = {k: digest(source(k).read_bytes()) for k in names}
    if files["docs/STARTING_FLOOR.md"] != PROTOCOL:
        raise ValueError("Restore the documented starting floor protocol")
    return {"files": files, "assets": {k: digest(v) for k, v in assets().items()}}


def blocks():
    return [
        b
        for b in study.plan_data()
        if "--task signal " in b["command"] and "--track controlled " in b["command"]
    ]


def amended(world):
    """Provide one visible floor for an unsupported start. No location or other part changes."""
    validate(world)
    if axes.floor_support(world)["support"] == "pass":
        return world
    x, y, z = world["spawn"]
    floor = ["box", x, y - 0.1, z, 3, 0.2, 3, "#1a9988", 0, 0, 0, "floor"]
    return validate({**world, "parts": [*world["parts"], floor]})


def outcome(values):
    if set(values) != set(CHECKS) or not set(values.values()) <= set(study.STATES):
        raise ValueError("Signal Rock requires three known checks")
    if "unobserved" in values.values():
        return "unobserved"
    return "pass" if set(values.values()) == {"pass"} else "fail"


def comparison(original, replayed):
    a, b = outcome(original), outcome(replayed)
    if "unobserved" in {a, b}:
        return "unobserved"
    if a == "pass":
        return "both" if b == "pass" else "lost"
    return "new" if b == "pass" else "neither"


def describe(row, folder):
    """Derive the intervention from geometry, regardless of pass counts."""
    rid = ident(row["id"])
    if row["task"] != "signal" or row["target"] != "threejs" or row["workflow"] not in KITS:
        raise ValueError(f"Different task or toolkit for {rid}")
    checks = row["checks"]
    info = {
        "run": rid,
        "seed": row["seed"],
        "model": row["model"],
        "workflow": row["workflow"],
        "sha256": row["sha256"],
        "recorded": checks,
        "placement": "unobserved",
        "spawn": None,
        "amended_sha256": None,
    }
    if outcome(checks) == "unobserved":
        return info, None, None
    source = folder / rid / "world.json"
    if digest(source.read_bytes()) != row["sha256"]:
        raise ValueError(f"Wrong original source for {rid}")
    world = validate(read(source))
    updated = amended(world)
    support = axes.floor_support(world)
    info.update(spawn=world["spawn"], nearest_top_y=support["nearest_top_y"])
    if world == updated:
        info["placement"] = "supported"
    else:
        info["placement"] = "different_height" if support["covering_floors"] else "no_floor"
        info["amended_sha256"] = digest(updated)
    return info, world, updated


def coverage(rows):
    keys = [(r["model"], r["workflow"], r["seed"]) for r in rows]
    expected = [(m, k, s) for m in study.MODELS for k in KITS for s in range(711, 721)]
    if Counter(keys) != Counter(expected) or len({r["run"] for r in rows}) != len(expected):
        raise ValueError("Starting floor diagnostic needs all 60 matched field trials")


def summarize(rows):
    coverage(rows)
    groups = []
    for model in study.MODELS:
        for kit in KITS:
            subset = [r for r in rows if r["model"] == model and r["workflow"] == kit]
            counts = {}
            for name in ("recorded", "replayed"):
                states = [{**r[name], "all": outcome(r[name])} for r in subset]
                counts[name] = {
                    k: study.counts((x[k] for x in states), study.STATES) for k in (*CHECKS, "all")
                }
            groups.append(
                {
                    "model": model,
                    "workflow": kit,
                    "n": len(subset),
                    "distinct_sources": len({r["sha256"] for r in subset if r["sha256"]}),
                    "distinct_new": len(
                        {r["sha256"] for r in subset if comparison(r["recorded"], r["replayed"]) == "new"}
                    ),
                    "placement": study.counts(
                        (r["placement"] for r in subset),
                        ("supported", "no_floor", "different_height", "unobserved"),
                    ),
                    "changes": study.counts(
                        (comparison(r["recorded"], r["replayed"]) for r in subset), STATES
                    ),
                    **counts,
                }
            )
    return groups


def measurements(rows):
    flat = []
    for r in rows:
        item = {
            k: r[k] for k in ("run", "model", "workflow", "seed", "sha256", "placement", "amended_sha256")
        }
        for source in ("recorded", "replayed"):
            for key in CHECKS:
                item[f"{source}_{key}"] = r[source][key]
            item[f"{source}_all"] = outcome(r[source])
        item["change"] = comparison(r["recorded"], r["replayed"])
        flat.append(item)
    return study.csv_text(flat)


def image_bytes(entry, folder, saved):
    """Identical captures reuse the archived PNG. Other PNGs are addressed by content."""
    unchanged = set(entry["unchanged_views"])
    if not unchanged <= entry["frames"].keys() <= set(VIEWS):
        raise ValueError("Unexpected starting floor camera")
    for view, sha in entry["frames"].items():
        original = folder / ident(entry["run"]) / (view + ".png")
        capture = original if view in unchanged else saved / "frames" / (ident(sha) + ".png")
        img = capture.read_bytes()
        if not img.startswith(b"\x89PNG\r\n\x1a\n") or digest(img) != sha:
            raise ValueError("Changed starting floor capture")
        if (view in unchanged) != (original.is_file() and img == original.read_bytes()):
            raise ValueError("Incorrect starting floor image comparison")
        yield view, img


def validate_report(log, sessions, folder, archives, saved):
    if log["inputs"] not in (inputs(historical=True), inputs()) or log["archives"] != {
        b["plan"] + "-001": archives[b["plan"] + "-001"] for b in blocks()
    }:
        raise ValueError("Starting floor evidence needs its original runner and archives")
    expected = {r["id"]: r for r in sessions if r["task"] == "signal" and r["workflow"] in KITS}
    rows = log["cases"]
    coverage(rows)
    if set(expected) != {r["run"] for r in rows} or log["groups"] != summarize(rows):
        raise ValueError("Incomplete starting floor evidence or changed counts")
    frames = {sha + ".png" for r in rows for v, sha in r["frames"].items() if v not in r["unchanged_views"]}
    if frames != {p.name for p in (saved / "frames").glob("*.png")}:
        raise ValueError("Unexpected or missing starting floor captures")
    modified = {}
    for entry in rows:
        key = ident(entry["run"])
        info, original, adjusted = describe(expected[key], folder)
        if any(entry[k] != v for k, v in info.items()):
            raise ValueError(f"Unexpected replay allocation or geometry for {key}")
        if not info["amended_sha256"]:
            if entry["replayed"] != entry["recorded"] or entry["frames"] or entry["unchanged_views"]:
                raise ValueError(f"No intervention expected for {key}")
        else:
            modified[key] = adjusted
            views = {v for v, _ in image_bytes(entry, folder, saved)}
            if views != set(VIEWS) and outcome(entry["replayed"]) != "unobserved":
                raise ValueError(f"Missing starting floor capture for {key}")
        for scene, phase, verdict in [
            (original, "baseline", "recorded"),
            (adjusted, "diagnostic", "replayed"),
        ]:
            evidence = entry[phase]
            if outcome(entry[verdict]) == "unobserved":
                if evidence is not None:
                    raise ValueError(f"Do not infer missing replay observations for {key}")
                continue
            if not scene or evidence["checks"] != entry[verdict] or evidence["spawn"] != scene["spawn"]:
                raise ValueError(f"Missing or inconsistent starting floor evidence for {key}")
            supported = axes.floor_support(scene)["support"] == "pass"
            walk = supported and evidence["spawn"][2] - evidence["forward"][2] >= 0.6
            if walk != (evidence["checks"]["walk"] == "pass"):
                raise ValueError(f"Walking result disagrees with player movement for {key}")
    return modified


def publish_worlds(path, log, modified, saved):
    """Keep evaluator-supplied copies apart from the original player and data folders."""
    rows = {r["run"]: r for r in log["cases"]}
    for key, scene in modified.items():
        dest = path / "field" / "floors" / ident(key)
        write(dest / "world.json", encode(scene))
        for view, img in image_bytes(rows[key], path / "data", saved):
            write(dest / (view + ".png"), img)
        page = dest / "play.html"
        playable(scene, page, "../../../player/")
        html = page.read_text().replace(
            "<title>World player</title>", "<title>Replay with a supplied floor</title>"
        )
        marker = '<div class="goals">'
        if html.count(marker) != 1:
            raise ValueError("Missing space for floor replay notice")
        write(
            page,
            html.replace(
                marker,
                marker + "<strong data-floor-notice>Replay · Floor supplied by MatterBench</strong><br>",
            ),
        )
    write(path / "field/starting-floor.json", log)
    write(path / "field/starting-floor.csv", measurements(log["cases"]))


def publish(path, data, archives):
    if not (LOCATION / "report.json").is_file():
        return
    log = read(LOCATION / "report.json")
    modified = validate_report(log, data["field"]["sessions"], path / "data", archives, LOCATION)
    publish_worlds(path, log, modified, LOCATION)
    data["starting_floor"] = log
