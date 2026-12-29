"""Independent verification of portable records. Only local graders and bounded data run."""

import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

from .budget import Clock
from .bundles import open_example
from .core import (
    ARCHIVE_REVISION,
    archive_catalog,
    catalog,
    check_task,
    digest,
    ident,
    now,
    provenance,
    read,
    write,
)
from .grading import grade
from .runner import evaluate_attempt

PILOT_REVISION = "9e8b5b6c294d5f9ca3e9bcf4c03a657df74c89b1"
PILOT_CATALOG_SHA256 = "17eb0f8c726d0eb4e3ea14c8d15ae45473bc7b1c97a8e5bf7b3ae0b6d61bef2c"


def compare_checks(claimed, observed):
    def evidence(g):
        return {
            "status": g["status"],
            "checks": {x["id"]: x["status"] for x in g["checks"]},
            **{k: g["execution"].get(k) for k in ("build", "runtime", "render", "connection")},
        }

    a, b = evidence(claimed), evidence(observed)
    return {k: {"reported": a[k], "observed": b[k]} for k in a if a[k] != b[k]}


def historical_task(revision, name):
    """Load pinned data from the release, or JSON from an explicitly selected local commit."""
    if not re.fullmatch(r"[a-f0-9]{40}", revision):
        raise ValueError("Provide the full 40-character local commit ID for --task-revision")
    if revision == ARCHIVE_REVISION:
        task = archive_catalog().get(ident(name))
        if not task or task["id"] != name:
            raise ValueError("Task missing from the historical catalog")
        return task
    saved = Path("docs/history") / f"{revision}.json"
    if revision == PILOT_REVISION and saved.is_file():
        if saved.is_symlink() or saved.stat().st_size > 100_000:
            raise ValueError("Unexpected historical task catalog")
        raw = saved.read_bytes()
        if digest(raw) != PILOT_CATALOG_SHA256:
            raise ValueError("Historical task catalog hash mismatch")
        task = json.loads(raw).get(ident(name))
        if not task or task["id"] != name:
            raise ValueError("Task missing from the historical catalog")
        return check_task(task)
    environment = {"GIT_NO_LAZY_FETCH": "1"}
    environment["PATH"] = os.environ.get("PATH", os.defpath)
    blob = subprocess.run(
        ["git", "cat-file", "blob", f"{revision}:tasks/{ident(name)}.json"],
        env=environment,
        capture_output=True,
        timeout=10,
    )
    if blob.returncode:
        raise ValueError("Task missing from the requested local revision")
    task = check_task(json.loads(blob.stdout))
    if task["id"] != name:
        raise ValueError("Inconsistent historical task")
    return task


def snapshot_source(trial, turn, snapshot):
    attempt = trial / "steps" / f"{turn:02}" / f"attempt-{snapshot['attempts']}"
    source = attempt / "world.json"
    if not source.is_file():
        source = attempt / "world.json.txt"
    if not source.is_file() or source.stat().st_size > 1_500_000:
        return None
    data = source.read_bytes()
    return data.decode() if digest(data) == snapshot["source_sha256"] else None


def observation_for(grade, name):
    """No conclusion can be attributed to an edit if either build failed to execute."""
    if not grade:
        return {"status": "unavailable"}
    if not all(grade["execution"].get(key) is True for key in ("build", "runtime", "render", "connection")):
        return {"status": "unavailable", "reason": grade["status"]}
    check = next(c for c in grade["checks"] if c["id"] == name)
    return {k: check[k] for k in ("status", "evidence")}


def incoming_changes(requirements, before, after):
    """Apply the same incoming tests on both sides. Status is evidence, not intent."""
    labels = {
        ("pass", "pass"): "already_passed",
        ("fail", "pass"): "new_pass",
        ("pass", "fail"): "lost",
        ("fail", "fail"): "still_failed",
    }
    out = []
    for req in requirements:
        key = req["id"]
        a, b = observation_for(before, key), observation_for(after, key)
        label = labels.get((a["status"], b["status"]), "inconclusive")
        if req["probe"] == "review":
            label = "manual"
        out.append({"id": key, "before": a, "after": b, "change": label})
    return out


def transition(trial, snapshots, task, trusted, n, dest, current):
    prev = snapshots[n - 2]
    raw = snapshot_source(trial, n - 1, prev)
    incoming = task["turns"][n - 1]["requirements"]
    earlier = None
    motion = None
    if raw is not None and any(r["probe"] != "review" for r in incoming):
        base = dest / "before"
        obs = evaluate_attempt(base, trusted, n, raw, Clock(60), None)
        motion = obs.get("peer_motion")
        earlier = grade(task, n, obs)
        write(base / "grade.json", earlier)
    return {
        "run": trial.name,
        "turn": n,
        "before_sha256": prev["source_sha256"],
        "after_sha256": snapshots[n - 1]["source_sha256"],
        **({"before_peer_motion": motion} if motion else {}),
        "requirements": incoming_changes(incoming, earlier, current),
    }


def audit(archive, run=None, step=None, task_revision=None, transitions=False, *, evidence_dir=None):
    """No submitted code, prompts, commands, URLs or scoring logic are executed."""
    if step is not None and (not run or step < 1):
        raise ValueError("--step requires one --run and a positive turn")
    tasks = catalog()
    archived = None
    root = Path("exports/audits") if evidence_dir is None else Path(evidence_dir)
    output = root / now().replace(":", "").replace("+", "-")
    result = {"host": provenance(), "snapshots": [], "skipped": []}
    if transitions:
        result["transitions"] = []
    if task_revision:
        result["task_revision"] = task_revision
    with tempfile.TemporaryDirectory() as td:
        folder = open_example(archive, Path(td) / "bundle")
        experiment = read(folder / "experiment.json")
        result["experiment"] = experiment["id"]
        result["inventory_sha256"] = digest((folder / "checksums.json").read_bytes())
        if run and run not in experiment["runs"]:
            raise ValueError("Selected trial is absent from the archive")
        for rid in [run] if run else experiment["runs"]:
            trial = folder / ident(rid)
            r = read(trial / "result.json")
            config = r["configuration"]
            name = config["task"]
            task = historical_task(task_revision, name) if task_revision else tasks.get(name)
            if not task_revision and task and digest(task) != config["task_sha256"]:
                # Select only a trusted local specification. The submitted task still has to match.
                if archived is None:
                    archived = archive_catalog()
                old = archived.get(name)
                if old and digest(old) == config["task_sha256"]:
                    task = old
                    result.setdefault("archived_tasks", {})[name] = ARCHIVE_REVISION
            reason = None
            if config["environment"] != "threejs" or config["track"] != "controlled":
                reason = "Requires unsupported external execution"
            elif not task or digest(task) != config["task_sha256"] or task != read(trial / "task.json"):
                reason = "No identical task in this checkout"
            elif not r["steps"]:
                reason = "No completed snapshot"
            if reason:
                result["skipped"].append({"run": rid, "reason": reason})
                continue
            if step and step > len(r["steps"]):
                raise ValueError("Turn absent from this trial")
            previous = None
            for n, s in enumerate(r["steps"], 1):
                if n > len(task["turns"]):
                    raise ValueError("Too many turns")
                if step and n != step:
                    continue
                source = snapshot_source(trial, n, s)
                if source is None:
                    result["skipped"].append(
                        {"run": rid, "turn": n, "reason": "Missing, oversized or redacted source"}
                    )
                    previous = None
                    continue
                dest = output / rid / f"{n:02}"
                # Local limits, adapter and exact local task only. The submitted budget is ignored.
                trusted = {"task": name, "environment": "threejs", "track": "controlled"}
                obs = evaluate_attempt(dest, trusted, n, source, Clock(60), None)
                previous = grade(task, n, obs, previous)
                write(dest / "grade.json", previous)
                if transitions and n > 1:
                    result["transitions"].append(
                        transition(trial, r["steps"], task, trusted, n, dest, previous)
                    )
                result["snapshots"].append(
                    {
                        "run": rid,
                        "turn": n,
                        "source_sha256": s["source_sha256"],
                        "status": previous["status"],
                        "changes": compare_checks(s["grade"], previous),
                        **({"beacon": obs["beacon"]} if "beacon" in obs else {}),
                        **({"descent": obs["descent"]} if "descent" in obs else {}),
                        **({"peer_motion": obs["peer_motion"]} if "peer_motion" in obs else {}),
                    }
                )
    result["differences"] = sum(bool(x["changes"]) for x in result["snapshots"])
    write(output / "audit.json", result)
    return output / "audit.json", result
