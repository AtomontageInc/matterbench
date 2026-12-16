"""Report the supported-descent recheck separately from the original railway scores."""

from pathlib import Path

from .browser import descent_trace
from .core import digest, ident, read, write
from .study import csv_text, plan_data
from .world import validate

NOTE = "Descent overturned. The player started below the surface and never moved."


def experiment_id():
    return next(b["plan"] for b in plan_data() if "--task railway " in b["command"]) + "-001"


def case(folder, original, snapshot):
    """Match both recorded endpoints and all other verdicts before describing a correction."""
    key = ident(original["id"])
    path = folder / key
    (step,) = original["steps"]
    if step["artifact"] != "steps/01/attempt-1":
        raise ValueError(f"Unexpected railway history {key}")
    trial = path / step["artifact"]
    observation = read(trial / "observation.json")
    first, last = observation["trace"][:2]
    world = validate(read(trial / "world.json"))
    floors = [p for p in world["parts"] if p[-1] == "floor"]
    recorded = {t["id"]: t["status"] for t in step["grade"]["checks"]}
    route = snapshot["descent"]
    points = route["positions"]
    if (
        first["action"] != "spawn"
        or last["action"] != "w" * 12
        or world["spawn"] != first["pos"]
        or points[0] != first["pos"]
        or points[-1] != last["pos"]
        or route != descent_trace(points, floors)
        or snapshot["run"] != key
        or snapshot["turn"] != 1
        or snapshot["source_sha256"] != step["source_sha256"]
        or digest((trial / "world.json").read_bytes()) != step["source_sha256"]
        or step["grade"] != original["grade"]
        or snapshot["status"] != original["status"]
        or recorded["descend"] != ("pass" if route["endpoint_only"] else "fail")
    ):
        raise ValueError(f"Railway source, endpoints or grade changed for {key}")
    current = {**recorded, "descend": "pass" if route["passed"] else "fail"}
    expected = {"checks": {"reported": recorded, "observed": current}} if current != recorded else {}
    if snapshot["changes"] != expected:
        raise ValueError(f"Unexpected railway grade difference {key}")
    c = original["configuration"]
    return {
        "run": key,
        "seed": c["sample_seed"],
        "model": c["model"],
        "source_sha256": step["source_sha256"],
        "recorded": recorded["descend"],
        "rechecked": current["descend"],
        "changed": current != recorded,
        **route,
    }


def review(folder, rows, audit, archive_sha):
    name = experiment_id()
    reviewed = {r["run"]: r for r in audit["snapshots"]}
    selected = [r for r in rows if r["experiment"] == name]
    if (
        audit["experiment"] != name
        or len(selected) != 15
        or len(reviewed) != 15
        or len(audit["snapshots"]) != 15
        or audit["skipped"]
        or {r["id"] for r in selected} != set(reviewed)
    ):
        raise ValueError("Incomplete railway recheck")
    cases = [case(folder, r, reviewed[r["id"]]) for r in sorted(selected, key=lambda row: row["id"])]
    changed = [r for r in cases if r["changed"]]
    if len(changed) != audit["differences"]:
        raise ValueError("Railway recheck totals disagree")
    return {
        "scope": "Post hoc check of the twelve-step railway route. Original records remain unchanged.",
        "experiment": name,
        "archive_sha256": archive_sha,
        "recorded": sum(r["recorded"] == "pass" for r in cases),
        "rechecked": sum(r["rechecked"] == "pass" for r in cases),
        "changes": len(changed),
        "cases": cases,
    }


def csv_rows(data):
    for case in data["cases"]:
        for n, (pos, standing) in enumerate(zip(case["positions"], case["support"], strict=True)):
            yield {
                "run": case["run"],
                "model": case["model"],
                "seed": case["seed"],
                "w_presses": n,
                "x": pos[0],
                "height": pos[1],
                "z": pos[2],
                "supported": standing,
                "original_descent": case["recorded"],
                "rechecked_descent": case["rechecked"],
                "changed": case["changed"],
            }


def from_release(folder, rows, archives):
    key = experiment_id()
    audits = read("docs/independent-audits.json")
    (audit,) = (r for r in audits if r["experiment"] == key)
    return review(folder, rows, audit, archives[key])


def annotate(report, result):
    """Keep the original field estimates and identify all observed changes for CSV users."""
    sessions = {r["id"]: r for r in report["sessions"]}
    corrections = {}
    for r in result["cases"]:
        original = sessions[r["run"]]
        if (
            original["task"] != "railway"
            or original["sha256"] != r["source_sha256"]
            or original["checks"]["descend"] != r["recorded"]
        ):
            raise ValueError(f"Different field measurement for {r['run']}")
        if r["changed"]:
            if (r["recorded"], r["rechecked"], r["moves"], r["surface"]) != ("pass", "fail", 0, False):
                raise ValueError(f"Unexpected descent correction for {r['run']}")
            corrections[r["run"]] = {"criterion": "descend", "reviewed": "fail", "note": NOTE}
    return {
        **report,
        "review": {
            "scope": "The original estimates retain the collected grades. Apply corrections for reviewed counts.",
            "evidence": "railway-review.json",
            "corrections": corrections,
        },
    }


def save_review(path, result):
    write(path / "railway-review.json", result)
    write(path / "railway-positions.csv", csv_text(list(csv_rows(result))))


def released_corrections(path=Path("docs/independent-audits.json")):
    """Provide explicit annotations for the original tables, without overwriting values."""
    if not path.is_file():
        return {}
    corrections = {}
    for report in read(path):
        for s in report["snapshots"]:
            if not s["changes"]:
                continue
            d = s.get("descent")
            if (
                not d
                or not d["endpoint_only"]
                or d["passed"]
                or d["surface"]
                or d["moves"] != 0
                or d["drop_m"] != 0
                or report["experiment"] != experiment_id()
                or s["run"] in corrections
                or s["turn"] != 1
            ):
                raise ValueError(f"Inspect regrade differences in {s['run']} before publishing")
            c = s["changes"].get("checks", {})
            if (
                set(s["changes"]) != {"checks"}
                or c["reported"].get("descend") != "pass"
                or c["observed"] != {**c["reported"], "descend": "fail"}
            ):
                raise ValueError(f"Unexpected additional change in {s['run']}")
            corrections[s["run"]] = s["source_sha256"]
    return corrections


def annotated_rows(result, edits, checks, corrections):
    """Keep archived verdicts and append reviewed fields to the flat tables."""
    rid = result["id"]
    changed = rid in corrections
    if changed:
        (descent,) = (row for row in checks if row["check"] == "descend")
        if (
            result["configuration"]["task"] != "railway"
            or result["experiment"] != experiment_id()
            or len(result["steps"]) != 1
            or len(edits) != 1
            or edits[0]["source_sha256"] != corrections[rid]
            or result["steps"][0]["source_sha256"] != corrections[rid]
            or descent["source_sha256"] != corrections[rid]
            or descent["observation"] != "pass"
            or descent["recorded_status"] != "pass"
        ):
            raise ValueError(f"Unmatched descent correction for {rid}")
    for row in checks:
        overturned = changed and row["check"] == "descend"
        row["reviewed_observation"] = "fail" if overturned else row["observation"]
        row["correction"] = NOTE if overturned else ""
    for row in edits:
        row["reviewed_passed"] = row["passed"] - int(changed)
        row["correction"] = NOTE if changed else ""
    return edits, checks
