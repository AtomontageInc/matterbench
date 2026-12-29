"""Recompute the published comparisons from the evidence that accompanies each pair.

This checks the reported measurements and transitions. It never executes a submitted
game or grants a score on the basis of byte identity alone. It uses no network.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import random
import runpy
from collections import Counter
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

REGISTRATION = "e882d216cc52c7bc3864c2fdfc4f0e9192bf2e5f90e0912a9da44b517ae57827"
VOXEL = "653d110e4a30af263a8453c12560e26de016d72e01977545984a438ce8fc5d3a"
MOBILE = "f5d01d87fb8901e2706e99bc348c397fdbb0abf5cbe9fd50c2a5c8c989ff48b6"
HERE = Path(__file__).resolve().parent
TASKS = {"l": "lighthouse", "e": "evolving", "v": "village"}
ARMS = ("vm", "three")
TASK_SLOTS = ("e01", "e02", "e03", "e04", "e05", "l01", "l02", "l03", "v01", "v02", "v03")
PENDING = "pending independent review"
OUTCOMES = ("verified", "partial", "failed", "unverified")


def check(ok: bool, tag: str) -> None:
    if not ok:
        raise ValueError(tag)


def rows(path: Path):
    with path.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def read(path: Path):
    return json.loads(path.read_bytes())


def digest(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def member(name: str) -> None:
    check(
        bool(name)
        and not PurePosixPath(name).is_absolute()
        and "\\" not in name
        and ":" not in name
        and all(part and not part.startswith(".") for part in name.split("/")),
        f"Unexpected path {name!r}",
    )


def manifest(folder: Path, full: bool):
    files = {}
    for line in (folder / "sha256.txt").read_text(encoding="utf-8").splitlines():
        checksum, name = line.split("  ", 1)
        member(name)
        check(name not in files and len(bytes.fromhex(checksum)) == 32, name)
        files[name] = checksum
    actual = {f.relative_to(folder).as_posix() for f in folder.rglob("*") if f.is_file()}
    actual.discard("sha256.txt")
    check(
        {"prompt.txt", "result.json", "session.json", "source.json", "activity.csv", "usage.json"}
        <= actual,
        "Missing records for this request",
    )
    check(actual <= set(files), f"Unlisted files in {folder}")
    if full:
        check(actual == set(files), f"Incomplete evidence in {folder}")
    for name in actual:
        file = folder / name
        check(not file.is_symlink() and file.resolve().is_relative_to(folder.resolve()), name)
        check(digest(file) == files[name], f"Digest mismatch in {folder.name}/{name}")
    return files


def verify_source(folder: Path) -> None:
    index = read(folder / "source.json")
    for key in index:
        member(key)
    if not (folder / "source.zip").is_file():
        return
    with ZipFile(folder / "source.zip") as archive:
        check(sorted(archive.namelist()) == sorted(index), "Unexpected or duplicate ZIP entries")
        for record in archive.infolist():
            name = record.filename
            info = index[name]
            check(record.file_size == info["bytes"] < 25 * 1024**2, name)
            with archive.open(record) as raw:
                check(hashlib.file_digest(raw, "sha256").hexdigest() == info["sha256"], name)


def transition(key, now, earlier):
    if not earlier:
        return "introduced" if now == "verified" else "new requirement"
    if earlier[-1] == "verified":
        if now == "verified":
            return "retained"
        return "verification gap" if now == "unverified" else "regression"
    if now == "verified":
        return "recovered" if "verified" in earlier else "newly verified"
    return "unchanged" if earlier[-1] == now else "changed evidence"


def score(record, rules, files, history):
    review = record["review"]
    data = review["requirements"]
    check(set(data) == set(rules), "Missing or unexpected criterion")
    grades = Counter()
    changes = Counter()
    prior = 0
    for name, value in review["evidence_digest"].items():
        check(files.get(name) == value, name)
    for key, (introduced, criterion) in rules.items():
        row = data[key]
        now = row["outcome"]
        check(row["criterion"] == criterion and row["introduced"] == introduced, key)
        if key == "polish":
            check(now == PENDING, "Preference belongs to outside raters")
        else:
            check(now in OUTCOMES, key)
        for link in row["evidence"]:
            check(link in files and link in review["evidence_digest"], link)
        if now == "verified":
            check(bool(row["evidence"]), f"Verification needs evidence for {key}")
        past = history.setdefault(key, [])
        last = past[-1] if past else None
        check(row["previous"] == last, key)
        prior += int(last == "verified")
        change = transition(key, now, past)
        check(row["transition"] == change, f"Transition mismatch for {key}")
        past.append(now)
        changes[change] += 1
        grades[now] += 1
    counts = dict(
        applicable=len(rules) - grades[PENDING],
        verified=grades["verified"],
        partial=grades["partial"],
        failed=grades["failed"],
        unverified=grades["unverified"],
        pending_preference=grades[PENDING],
        upper=grades["verified"] + grades["unverified"],
        prior_verified=prior,
        retained=changes["retained"],
        changes=dict(changes),
    )
    check(review["counts"] == counts, f"Grade discrepancy for {record['slot']}")
    return counts


def verify_interruption(folder, record):
    """Distinguish a missing recorder tail from a normal exit or a deadline."""
    receipt = record.get("interruption")
    turn = record["turn"]
    required = record["slot"] == "e05" and turn in (1, 7)
    if not receipt and not required:
        return
    check(required and isinstance(receipt, dict), "Missing or unexpected recording interruption")
    check(receipt == read(folder / "recovery.json"), "Recovery receipt")
    check(
        digest(folder / "recovery.json") == record["review"]["evidence_digest"]["recovery.json"],
        "Recovery digest",
    )
    s = record["session"]
    check(
        (receipt["slot"], receipt["arm"], receipt["turn"]) == ("e05", folder.name, turn),
        "Wrong recovery record",
    )
    check(
        s["start"] == receipt["started"]
        and receipt["limit_s"] == s["allocated_seconds"] == (1800 if turn == 1 else 600),
        "Recovery window",
    )
    check(s["exit"] is None and not s["timeout"] and s["usage"] is None, "Missing final status")
    check(
        receipt["exit"] is None and not receipt["handoff_received"] and not receipt["usage_returned"],
        "Invented handoff",
    )
    check(
        "partial" in (record["usage"].get("source") or "") or record["usage"]["increment"] is None,
        "Incomplete token record",
    )
    last = receipt["final_tool"]
    last_tool_end = last["started"] + last["duration_s"]
    check(
        s["duration"] == receipt["elapsed_s"]
        and 0 < receipt["last_recorded_event_s"] <= s["duration"] < s["allocated_seconds"],
        "Wrong interruption time",
    )
    if turn == 7:
        # The last complete stream row in this request follows the last logged tool response.
        vm = folder.name == "vm"
        kind = "run_lua" if vm else "preview"
        event = dict(
            type="item.started" if vm else "item.completed",
            tool=kind,
            status="in_progress" if vm else "failed",
        )
        expected = ["run_lua", "errors", "run_lua"] if vm else []
        pending = receipt["pending_tool_starts"]
        times = [r["at_s"] for r in pending]
        check(
            receipt["final_event"] == event and last["name"] == kind and last["failed"] == (not vm),
            "Wrong final event",
        )
        check(
            [x["name"] for x in pending] == expected
            and times == sorted(set(times))
            and (not times or (times[0] > 0 and times[-1] == s["duration"])),
            "Incomplete tool calls",
        )
        check(
            0 <= s["ended"] - last_tool_end < 0.02
            and abs(s["ended"] - s["start"] - s["duration"]) < 0.00051
            and receipt["last_recorded_event_s"] == s["duration"],
            "Last stream time",
        )
        check(
            receipt["tool_records_on_bridge"]
            == receipt["tool_completions_in_stream"]
            == s["actions"] - s["tools"].get("shell", 0),
            "Completed project calls",
        )
        return
    check(abs(s["ended"] - last_tool_end) < 0.001, "Last tool time")
    check(abs(last["started"] - s["start"] - receipt["last_recorded_event_s"]) < 0.002, "Last tool start")
    check(
        receipt["tool_records_on_bridge"] == receipt["tool_completions_in_stream"] + 1, "Missing final tool"
    )
    check(
        all(len(bytes.fromhex(receipt[k])) == 32 for k in ("stream_sha256", "tool_log_sha256")),
        "Private stream digests",
    )


def verify_activity(folder, record):
    verify_interruption(folder, record)
    session = record["session"]
    turn = record["turn"]
    actions = rows(folder / "activity.csv")
    check([int(a["no"]) for a in actions] == list(range(1, len(actions) + 1)), "Action order")
    check(len(actions) == session["actions"], "Action count")
    for field in ("tool", "category"):
        key = "tools" if field == "tool" else field
        check(dict(Counter(a[field] for a in actions)) == session[key], field)
    check(sum(a["note"] == "image" for a in actions) == session["screenshots"], "Captures")
    failures = sum(
        a["cli_exit"] not in ("", "0") or a["status"] in ("failed", "transport error") for a in actions
    )
    check(failures == session["tool_failures"], "Nonzero tool outcomes")
    sample = sorted(
        random.Random(15001 + turn).sample(range(len(actions)), min(6 if turn == 1 else 2, len(actions)))
    )
    audit = record["review"]["sample_audit"]
    check([i + 1 for i in sample] == [r["action"] for r in audit] == session["audit_events"], "Sample")
    for i, row in zip(sample, audit, strict=True):
        check(all(actions[i][f] == row[f] for f in ("category", "tool")), "Sample labels")
    check(abs(session["ended"] - session["start"] - session["duration"]) < 0.02, "Elapsed time")
    use = record["usage"]
    check(use == read(folder / "usage.json"), "Usage copy")
    increment = use.get("increment")
    check(increment == record["review"]["measurements"]["usage"], "Increment")
    if use.get("counters_reconcile"):
        summed = use["sum_of_new_updates"]
        delta = {k: use["thread_end"].get(k, 0) - use["thread_start"].get(k, 0) for k in summed}
        check(delta == summed and min(delta.values()) >= 0, "Inconsistent usage")
        if increment is not None:
            check(increment == delta, "Cumulative count used for resumed request")
    elif turn > 1:
        check(increment is None, "Unreconciled resumed request")
    if (folder / "changes.json").exists():
        diff = read(folder / "changes.json")
        check(diff["summary"] == record["review"]["measurements"]["source_diff"], "File changes")
        for metric, field in (("inserted", "added"), ("deleted", "removed")):
            count = sum(r.get(field, 0) for r in diff["files"] if r["category"] == "code")
            check(count == diff["summary"].get(metric, 0), metric)


def version_for(slot):
    return {"e01": REGISTRATION, "e02": MOBILE}.get(slot, VOXEL)


def verify_pair(folder, plan, slot, full=False, partial=False):
    check(slot in TASK_SLOTS and slot in plan["pairs"], slot)
    task = TASKS[slot[0]]
    prompts = plan["tasks"][task]["requests"]
    indexes = sorted(p.name for p in (folder / slot).iterdir() if p.is_dir() and p.name.isdigit())
    check(0 < len(indexes) <= len(prompts), slot)
    check(indexes == [f"{i:02d}" for i in range(1, len(indexes) + 1)], slot)
    if not partial:
        check(len(indexes) == (4 if slot in ("e01", "e02") else len(prompts)), f"Partial run {slot}")
    rules = {}
    history = {arm: {} for arm in ARMS}
    records = []
    for i, num in enumerate(indexes, 1):
        request = prompts[i - 1]
        for rule in request["requirements"]:
            rules[rule["id"]] = (i, rule["criterion"])
        for arm in ARMS:
            dest = folder / slot / num / arm
            files = manifest(dest, full)
            record = read(dest / "result.json")
            check(record["protocol"] == version_for(slot) and record["task"] == task, slot)
            for info in (record, record["review"]):
                check((info["slot"], info["turn"], info["kind"]) == (slot, i, arm), num)
            check(record["session"] == read(dest / "session.json"), "Session copy")
            session = record["session"]
            for key in ("model", "cli", "effort"):
                check(record[key] == session[key] == plan["agent"][key], key)
            cap = plan["minutes"]["initial" if i == 1 else "change"] * 60
            check(math.isclose(session["allocated_seconds"], cap, abs_tol=0.01), "Budget")
            expected = request["brief_sha256"]
            check(hashlib.sha256(request["brief"].encode()).hexdigest() == expected, "Brief digest")
            check(expected == session["user_sha256"] == record["review"]["request_sha256"], "Brief")
            check((dest / "prompt.txt").read_bytes().startswith(request["brief"].encode()), "Prompt")
            check(record["prompt_sha256"] == session["prompt_sha256"] == files["prompt.txt"], "Prompt")
            if version_for(slot) == VOXEL:
                families = runpy.run_path(str(HERE / "families.py"))
                families["observation"](record)
                if "amendment" in record:
                    amendment = record["amendment"]
                    text = (dest / "prompt.txt").read_text(encoding="utf-8")
                    check(
                        ("Use project.skill with topic=" in text) == amendment["skill_available"],
                        "Indexed prompt",
                    )
                    check(
                        ("The guest tool waits at least two seconds" in text) == (arm == "vm"),
                        "Camera guidance",
                    )
                    check(
                        session["tools"].get("skill", 0) == len(amendment["skill_reads"]),
                        "Documentation receipts",
                    )
                heading = {"vm": "Virtual Matter", "three": "Three.js"}[arm]
                text = (dest / "prompt.txt").read_text(encoding="utf-8")
                check("Required construction medium for " + heading in text, "Assigned medium")
                check("phone in portrait and landscape" in text, "Touch requirement")
            check(record["source_sha256"] == files["source.zip"], "Source digest")
            verify_source(dest)
            verify_activity(dest, record)
            score(record, rules, files, history[arm])
            records.append(record)
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "pairs", nargs="*", help="Pair IDs, such as e01 or l02. Defaults to all saved pairs."
    )
    parser.add_argument("--results", type=Path, default=HERE / "results")
    parser.add_argument("--registration", type=Path, help="Specify one registration explicitly.")
    parser.add_argument("--full", action="store_true", help="Require every listed file, including media.")
    parser.add_argument("--partial", action="store_true", help="Allow incomplete town sequences.")
    args = parser.parse_args()
    if args.registration:
        check(digest(args.registration) in {REGISTRATION, MOBILE, VOXEL}, "Registration changed")
        candidates = read(args.registration)["pairs"]
        candidates = [s for s in candidates if version_for(s) == digest(args.registration)]
    else:
        candidates = TASK_SLOTS
    pairs = args.pairs or [p for p in candidates if (args.results / p).is_dir()]
    check(pairs and len(pairs) == len(set(pairs)), "Missing or duplicate pairs")
    total = 0
    for p in pairs:
        check(p in candidates, "Unknown pair")
        folder = {"e01": "registration", "e02": "registration-mobile"}.get(p, "registration-voxel")
        path = args.registration or HERE / folder / "protocol.json"
        check(digest(path) == version_for(p), "Wrong registration")
        plan = read(path)
        trials = verify_pair(args.results, plan, p, args.full, args.partial)
        print(f"{p.upper()}    {len(trials)} request records checked")
        total += len(trials)
    print(
        f"Checked {total} recorded requests. The status of a feature still needs the supporting evidence."
    )


if __name__ == "__main__":
    main()
