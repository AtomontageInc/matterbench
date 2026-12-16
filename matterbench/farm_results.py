"""Verify the separate paired farm source pilot and record observation coverage."""

from collections import Counter
from pathlib import Path

from .core import digest, read, write
from .snapshot import RUNNERS
from .study import csv_text, verify_allocation

PROTOCOL = "ac65d57e82bc33528442e234d23c00f45bd38382df73942c39ba438c246f93d1"
DESIGN = "4846b2173a0afcee351ad822032104f9b72ff46d2af743064593b1e0971e4254"
CONDITION = "farm-source-v1"
TARGETS = ("threejs", "virtualmatter")


def plan_data():
    for path, sha in (("docs/farm-plan.json", DESIGN), ("docs/FARM_PROTOCOL.md", PROTOCOL)):
        if digest(Path(path).read_bytes()) != sha:
            raise ValueError(f"Changed farm protocol input {path}")
    return read("docs/farm-plan.json")


def verify_pilot(meta, rows, tasks):
    p = plan_data()
    revision, sha, _ = RUNNERS["farm"]
    verify_allocation(p, meta, rows, tasks, revision, sha, CONDITION)
    expected = {(target, seed) for target in TARGETS for seed in range(811, 816)}
    observed = []
    weights = []
    for key in meta["runs"]:
        r = rows[key]
        c = r["configuration"]
        if (
            c["model"] != "qwen3-4b-long"
            or c["model_config"]["max_output"] != 4096
            or c["workflow"] != "direct"
            or c["task"] != "farm"
            or c["track"] != "practical"
            or c["task_sha256"] != p["task_sha256"]
            or c["seconds"] != 2100
            or len(r["steps"]) > 1
            or r["metrics"]["model_calls"] > 1
        ):
            raise ValueError(f"Unexpected farm configuration {key}")
        observed.append([c["environment"], c["sample_seed"]])
        weights.append(digest(c["model_config"]))
    if (
        observed != p["order"]
        or set(map(tuple, observed)) != expected
        or len(set(weights)) != 1
        or meta["routes"]["farm"]
        or set(rows) != set(meta["runs"])
    ):
        raise ValueError("Farm allocation is missing, unpaired or out of order")


def observation(row):
    c = row["configuration"]
    metrics = row["metrics"]
    steps = row["steps"]
    e = steps[0]["grade"]["execution"] if steps else {}
    if c["environment"] == "virtualmatter" and any(
        e.get(k) is not None for k in ("runtime", "render", "connection", "publication")
    ):
        raise ValueError("Unexpected hosted observation in the offline source study")
    return {
        "seed": c["sample_seed"],
        "target": c["environment"],
        "run": row["id"],
        "status": row["status"],
        "source_sha256": steps[0].get("source_sha256") if steps else None,
        "calls": metrics["model_calls"],
        "input_tokens": metrics["input_tokens"],
        "output_tokens": metrics["output_tokens"],
        "wall_seconds": metrics["wall_seconds"],
        "syntax": e.get("syntax"),
        "runtime": e.get("runtime"),
        "frame": e.get("render"),
    }


def coverage(rows):
    observed = {}
    for target in TARGETS:
        items = [r for r in rows if r["target"] == target]
        facts = {}
        for check in ("syntax", "runtime", "frame"):
            results = Counter(
                "unobserved" if r[check] is None else "pass" if r[check] is True else "fail" for r in items
            )
            facts[check] = {k: results[k] for k in ("pass", "fail", "unobserved")}
        observed[target] = {"n": len(items), **facts}
    return observed


def calculate(experiments, records, tasks):
    pilot = [r for r in records if r["configuration"].get("variant") == CONDITION]
    rows = {r["id"]: r for r in pilot}
    name = plan_data()["plan"] + "-001"
    if len(rows) != len(pilot) or name not in experiments:
        raise ValueError("Missing or repeated farm study data")
    meta = experiments[name]
    verify_pilot(meta, rows, tasks)
    sessions = sorted((observation(r) for r in rows.values()), key=lambda r: (r["seed"], r["target"]))
    return {
        "schema": 1,
        "id": CONDITION,
        "experiment": name,
        "revision": meta["host"]["commit"],
        "runner_sha256": meta["host"]["runner_sha256"],
        "protocol_sha256": PROTOCOL,
        "design_sha256": DESIGN,
        "task_sha256": plan_data()["task_sha256"],
        "model": "qwen3-4b-long",
        "coverage": coverage(sessions),
        "sessions": sessions,
        "player_ratings": None,
        "hosted_gameplay": None,
    }


def save_report(report, path):
    write(path / "results.json", report)
    write(path / "source.csv", csv_text(report["sessions"]))
