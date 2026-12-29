"""Recalculate the public MatterBench hinge measurements with Python 3.11+.

This portable checker uses only the reduced, numeric measurements. The original
observer separately validates geometry, player identity and collision bindings.
"""

import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
from statistics import median

AXES = ("model", "harness", "platform", "effort", "instructions")
FIXED = ("task", "brief", "player", "evaluator", "budget", "density", "start", "input")
COLUMNS = (
    "tick",
    "held",
    "drive_deg_s",
    "force",
    "front",
    "down",
    "scene_deg",
    "twist_deg",
    "plate_mm",
    "plate_deg",
    "attachment_mm",
    "axis_deg",
    "intact",
    "pair_contact",
    "speed_m_s",
    "impulse_ns",
)
DEFAULT = Path(__file__).resolve().parent
if not (DEFAULT / "study.json").exists():
    DEFAULT = DEFAULT.parent / "website/bench/data"


def require(condition, issue):
    if not condition:
        raise ValueError(issue)


def pair(axis, left, right):
    """Fail closed before displaying a side-by-side comparison."""
    require(axis in AXES, "Unknown comparison axis")
    keys = set(AXES + FIXED)
    for value in (left, right):
        require(set(value) == keys, "Missing or unexpected study condition")
        require(all(type(s) is str and s.strip() for s in value.values()), "Unspecified study condition")
        require(
            value["platform"] in ("Virtual Matter 79", "Virtual Matter 80"),
            "Expected a Virtual Matter iteration",
        )
    changes = {key for key in keys if left[key] != right[key]}
    require(changes == {axis}, f"Expected only {axis} to change, got {sorted(changes)}")
    return {k: left[k] for k in AXES + FIXED if k != axis}


def decode_csv(content):
    reader = csv.reader(io.StringIO(content.decode("ascii")), strict=True)
    require(tuple(next(reader, [])) == COLUMNS, "Unknown trace format")
    rows = []
    for line in reader:
        require(len(line) == len(COLUMNS), "Missing or extra measurement")
        row = dict(zip(COLUMNS, map(float, line), strict=True))
        require(all(math.isfinite(x) for x in row.values()), "Non-finite measurement")
        rows.append(row)
    return rows


def observe(rows):
    """Reconstruct angles and eligible contacts without assigning a score."""
    a, b = 24, len(rows) - 120
    require(75 <= b - a <= 120, "Missing input or incomplete observation")
    physical, scene, strikes = [], [], []
    for i, row in enumerate(rows):
        require(row["tick"] == i - a, "Missing or duplicate tick")
        held = a <= i < b
        require(row["held"] == int(held), "Missing or repeated input")
        if held:
            require(row["drive_deg_s"] >= 75 and row["force"] > 0, "No sustained drive")
        else:
            require(abs(row["force"]) < 1e-6, "Motor still engaged")
        require(row["intact"] in (0, 1) and row["pair_contact"] in (0, 1), "Missing physical state")
        require(
            min(row[k] for k in ("plate_mm", "plate_deg", "attachment_mm", "axis_deg")) >= 0, "Bad distance"
        )
        require(0.99 < math.hypot(row["front"], row["down"]) <= 1.00001, "Ill-defined angle")
        angle = math.degrees(math.atan2(row["front"], row["down"]))
        physical.append(angle)
        scene.append(row["scene_deg"])
        require(abs(row["twist_deg"] - angle) <= 1.5, "Joint and body disagree")
        if i < a or b - 12 <= i < b or i >= len(rows) - 12:
            require(abs(scene[-1] - angle) <= 1.5, "Scene and body disagree")
        if i >= b and row["pair_contact"] and abs(angle) <= 5:
            closing = max(physical[max(b - 1, i - 4) : i]) - angle
            if row["speed_m_s"] >= 0.15 and row["impulse_ns"] > 0 and closing >= 0.5:
                strikes.append(row)
    return a, b, physical, scene, strikes


def describe_playback(rows):
    """Supplementary observation only. A playback cannot qualify a build for an edit."""
    a, b, physical, scene, strikes = observe(rows)
    require(max(map(abs, physical[:a] + scene[:a])) > 3, "Expected an off-vertical start")
    fastest = max(
        (i for i in range(b, len(rows)) if rows[i]["pair_contact"]),
        key=lambda i: rows[i]["speed_m_s"],
        default=None,
    )
    return {
        "status": "unverified",
        "rest_deg": round(median(physical[:a]), 6),
        "peak_deg": round(max(physical[a:]), 6),
        "finish_deg": round(median(physical[-12:]), 6),
        "max_gap_mm": round(max(r["attachment_mm"] for r in rows), 6),
        "held_ticks": b - a,
        "ticks": len(rows),
        "fastest_contact_deg": round(physical[fastest], 6) if fastest is not None else None,
        "fastest_contact_m_s": round(rows[fastest]["speed_m_s"], 6) if fastest is not None else None,
        "qualifying_strikes": len(strikes),
    }


def recheck(rows, target):
    """Repeat v3 motion decisions, given target independently of the object."""
    require(target in (35, 60), "Expected a 35 or 60 degree request")
    a, b, physical, scene, strikes = observe(rows)
    require(max(map(abs, physical[:a] + scene[:a])) <= 3, "Unsettled start")
    faults = []
    if any(not r["intact"] for r in rows):
        faults.append("detached")
    if any(r["plate_mm"] > 1.5 or r["plate_deg"] > 0.25 for r in rows):
        faults.append("plate_moved")
    if "detached" not in faults and any(r["attachment_mm"] > 6 or r["axis_deg"] > 1 for r in rows):
        faults.append("detached")
    peak = max(physical[a:] + scene[a:])
    stop = physical[b - 12 : b]
    final = max(map(abs, physical[-12:] + scene[-12:]))
    start = median(physical[:a])
    if max(abs(x - start) for x in physical[a:b]) <= 2 and max(map(abs, physical[a:])) <= 3:
        faults.append("cannot_lift")
    else:
        if peak > target + 2.5:
            faults.append("excess_travel")
        elif peak < target - 2.5:
            faults.append("insufficient_travel")
        elif any(abs(x - target) > 2.5 for x in stop + scene[b - 12 : b]):
            faults.append("unstable_stop")
        if final > 3:
            faults.append("no_return")
        if not strikes:
            faults.append("no_strike")
    hit = strikes[0] if strikes else None
    return {
        "status": "fail" if faults else "pass",
        "faults": faults,
        "peak_deg": round(peak, 6),
        "plateau_deg": round(median(stop), 6),
        "finish_deg": round(final, 6),
        "max_gap_mm": round(max(r["attachment_mm"] for r in rows), 6),
        "held_ticks": b - a,
        "ticks": len(rows),
        "strike_tick": int(hit["tick"]) if hit else None,
        "speed_m_s": round(hit["speed_m_s"], 6) if hit else None,
        "impulse_ns": round(hit["impulse_ns"], 6) if hit else None,
    }


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def read_file(root, name, expected):
    require(name and name == Path(name).name and not name.startswith("."), "Non-local file")
    path = root / name
    require(path.is_file() and not path.is_symlink(), f"Missing or linked file {name}")
    blob = path.read_bytes()
    require(digest(blob) == expected, f"Checksum mismatch for {name}")
    return blob


def check_trace(root, record):
    name = record["id"]
    blob = read_file(root, name + ".csv", record["csv_sha256"])
    rows = decode_csv(blob)
    result = describe_playback(rows) if record["kind"] == "playback" else recheck(rows, record["target"])
    require(result == record["measurement"], f"Different decision or measurement for {name}")
    return rows


def check_clients(clients, run):
    """Recalculate the responsiveness check, independent of the motion score."""
    require(clients["original_sha256"] == run["original_sha256"], "Different saved object")
    require(clients["viewport"] == [1280, 720], "Different viewport")
    require(set(clients) == {"original_sha256", "controls", "viewport"}, "Unexpected device study")
    require(set(clients["controls"]) == {"portrait", "landscape", "desktop"}, "Missing client")
    for mode, row in clients["controls"].items():
        require(
            row["camera_reset"] and row["overview"] and row["walk_m"] > 0.01 and row["turn_deg"] > 1,
            "Camera evidence",
        )
        require(
            set(row["input"]) == ({"key", "mouse"} if mode == "desktop" else {"touch"}), "Missing action"
        )
        for held, released in row["input"].values():
            require(held > 5 and abs(released) > 3, "Changed return observation")


def validate_study(root, doc, *, media=False):
    """Reject omitted controls, changed outcomes, duplicates and confounded pairs."""
    require(doc["schema"] == "matterbench.hinge.public/2", "Unsupported data release")
    require(doc["frequency_hz"] == 60 and doc["protocol"] == "matterbench.m0.hinge/3", "Unknown rules")
    require(
        doc["engine"] == "Virtual Matter iteration 80"
        and doc["engine_revision"] == "28152af6e6bce0e082d5e4677657c099ee5bba4a",
        "Wrong Virtual Matter build",
    )
    require("browser" not in doc, "Unexpected comparison condition")
    traces = {}
    for entry in doc["traces"]:
        name = entry["id"]
        require(name.isascii() and name.replace("-", "").isalnum() and name.islower(), "Invalid trace ID")
        require(name not in traces, f"Repeated measurement {name}")
        require(entry["kind"] in {"creation", "control", "density", "reload", "playback"}, "Unknown cohort")
        require(entry["density"] in (64, 128), "Unsupported resolution")
        check_trace(root, entry)
        if media and "media" in entry:
            require(set(entry["media"]) == {"front.jpg", "profile.jpg", "motion.mp4"}, "Missing evidence")
            folder = root / "media" / name
            require(
                folder.resolve().is_relative_to(root.resolve()) and not folder.is_symlink(),
                "Invalid media directory",
            )
            for file, value in entry["media"].items():
                read_file(folder, file, value)
        traces[name] = entry
    controls = {
        "reference-60": (60, []),
        "unchanged-60": (35, ["excess_travel"]),
        "reference-35": (35, []),
        "locked-35": (35, ["cannot_lift"]),
    }
    require(
        {k for k, v in traces.items() if v["kind"] == "control"} == set(controls), "Incomplete control set"
    )
    for name, (target, faults) in controls.items():
        rec = traces[name]
        require(
            rec["density"] == 128 and rec["target"] == target and rec["measurement"]["faults"] == faults,
            f"Unexpected control decision for {name}",
        )
    runs = {}
    for run in doc["runs"]:
        require(run["id"] not in runs, "Duplicate run")
        require(set(run["setup"]) == set(AXES + FIXED), "Incomplete setup")
        require(run["setup"]["platform"] == "Virtual Matter 80", "Expected Virtual Matter 80")
        require(run["status"] in ("measured", "unverified", "build_failed"), "Unknown run status")
        require(run["status"] == "measured" or not run.get("trace"), "Score without a measurement")
        if "playback" in run:
            playback = traces[run["playback"]]
            require(
                run["status"] == "unverified"
                and playback["kind"] == "playback"
                and playback["density"] == 128
                and playback["target"] == 60,
                "Unscored observation cannot be used as a model result",
            )
            coords = run["origin"]
            require(len(coords["observed_m"]) == len(coords["expected_m"]) == 3, "Missing 3D origin")
            distance = 1000 * math.dist(coords["observed_m"], coords["expected_m"])
            require(
                distance > 6 and round(distance, 6) == coords["offset_mm"],
                "Unexpected origin measurement",
            )
        if run["status"] == "measured":
            trace = traces[run["trace"]]
            require(
                trace["kind"] == "creation" and trace["target"] == 60 and trace["density"] == 128,
                "Invalid initial model result",
            )
        runs[run["id"]] = run
    assignments = [r[k] for r in runs.values() for k in ("trace", "playback") if k in r]
    require(
        len(assignments) == len(set(assignments))
        and set(assignments) == {k for k, v in traces.items() if v["kind"] in ("creation", "playback")},
        "Missing or duplicated creator evidence",
    )
    require(set(doc["native"]) == set(traces) | set(runs), "Missing physical inspection")
    for key, observation in doc["native"].items():
        require(
            observation["branch"] == "release/iteration080"
            and observation["revision"] == doc["engine_revision"],
            "Different engine",
        )
        require(
            set(observation["parts"]) == {"plate", "ring"} and len(observation["inspection_sha256"]) == 64,
            "Missing plate or ring",
        )
        for name, part in observation["parts"].items():
            require(
                part["meshCount"] == 0
                and part["active"]
                and part["voxels"]
                and part["editable"]
                and part["saved"]
                and part["blocks"] > 0
                and part["hits"],
                f"Expected native editable voxels for {key} {name}",
            )
            require(
                part["vpm"] == (traces[key]["density"] if key in traces else 128), "Incorrect voxel density"
            )
    check_clients(doc["clients"], runs["astra-63"])
    seen = set()
    for comparison in doc["comparisons"]:
        axis = comparison["axis"]
        left, right = runs[comparison["left"]], runs[comparison["right"]]
        pair(axis, left["setup"], right["setup"])
        require(left["id"] != right["id"], "Need different runs")
        require(not left.get("trace") or left.get("trace") != right.get("trace"), "Reused result")
        key = (axis, frozenset((left["id"], right["id"])))
        require(key not in seen, "Duplicate comparison")
        seen.add(key)
    require(
        digest(json.dumps(doc, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode())
        == "64d2400788842ab1f1dae97cde3f27ee3745ddc46232eeedb23d786f799a57d0",
        "Different published hinge evidence",
    )
    return traces


def verify(root, *, media=False):
    root = Path(root)
    doc = json.loads((root / "study.json").read_text(encoding="utf-8"))
    traces = validate_study(root, doc, media=media)
    for name, rec in traces.items():
        v = rec["measurement"]
        if rec["kind"] == "playback":
            print(
                f"{name:<27} {rec['target']:>2}°  {v['peak_deg']:z7.3f}°   unverified (separate playback)"
            )
            continue
        reason = " ".join(v["faults"]) or "ok"
        print(f"{name:<27} {rec['target']:>2}°  {v['peak_deg']:z7.3f}°   {v['status']:<4}  {reason}")
    print(
        f"{len(traces)} traces agree, including four controls. {len(doc['comparisons'])} single-variable pairs."
    )
    return doc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, nargs="?", default=DEFAULT)
    parser.add_argument("--media", action="store_true", help="Also check the full-size clips and images")
    args = parser.parse_args()
    try:
        verify(args.folder, media=args.media)
    except (ValueError, KeyError, TypeError, IndexError, OSError, ArithmeticError, csv.Error) as error:
        parser.exit(2, f"Unverified. {error}\n")


if __name__ == "__main__":
    main()
