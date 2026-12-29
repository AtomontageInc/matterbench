"""Produce descriptive, reproducible Phase 2 tables from audited public data.

No network, credential, provider account, checkout of a generated game or package
install is needed. Verify the input with audit_results.py first. Unknown counters
remain null. Consecutive requests by one creator never become additional trials.
"""

from __future__ import annotations

import argparse
import csv
import json
import statistics
import runpy
from pathlib import Path

HERE = Path(__file__).resolve().parent
SLOTS = ("e03", "l01", "v01", "e04", "v02", "l02", "e05", "l03", "v03")
ARMS = ("vm", "three")
CATS = ("docs", "implement", "build", "deploy", "inspect", "diagnose", "budget", "other")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def exact_sum(values):
    values = list(values)
    return sum(values) if values and None not in values else None


def activity(folder, duration):
    with (folder / "activity.csv").open(newline="", encoding="utf-8") as file:
        ledger = list(csv.DictReader(file))
    # Union of wall-clock intervals, including concurrent calls just once.
    ranges = []
    transitions = 0
    saw_a_change = saw_a_check = False
    for row in ledger:
        group = row["category"]
        if group in ("implement", "build", "deploy"):
            if saw_a_change and saw_a_check:
                transitions += 1
            saw_a_change, saw_a_check = True, False
        elif group in ("inspect", "diagnose") and saw_a_change:
            saw_a_check = True
        if row["begin_s"] and row["end_s"]:
            a = max(float(row["begin_s"]), 0)
            b = min(float(row["end_s"]), duration)
            if a <= b:
                ranges.append((a, b))
    covered = end = 0
    for a, b in sorted(ranges):
        covered += max(0, b - max(end, a))
        end = max(end, b)
    return {
        "tool_wall_s": round(covered, 3),
        "untimed_actions": len(ledger) - len(ranges),
        "changes_after_inspection": transitions,
        "failure_actions": sum(
            r["status"] in ("failed", "transport error") or r["cli_exit"] not in ("", "0") for r in ledger
        ),
    }


def request(folder):
    result = read(folder / "result.json")
    r, session = result["review"], result["session"]
    delta = r["measurements"]["source_diff"]
    checks, counts = r["requirements"], r["counts"]
    usage = result["usage"].get("increment") or {}
    turn = result["turn"]
    if result["protocol"] != "653d110e4a30af263a8453c12560e26de016d72e01977545984a438ce8fc5d3a":
        raise ValueError(f"Wrong construction condition in {folder}")
    extra = activity(folder, session["duration"])
    if extra["failure_actions"] != session["tool_failures"]:
        raise ValueError(f"Activity mismatch in {folder}")
    observation = runpy.run_path(str(HERE / "families.py"))["observation"](result)
    state = {
        "condition_id": observation["condition_id"],
        "skill_available": observation["skill_available"],
        "skill_reads": observation["skill_reads"],
        **{
            k: observation[k]
            for k in (
                "model_id",
                "harness_id",
                "max_context_tokens",
                "max_output_tokens",
                "object_count",
                "source_bytes",
                "scaffold_mode",
            )
        },
        "slot": result["slot"],
        "task": result["task"],
        "arm": result["kind"],
        "turn": turn,
        "title": result["title"],
        "verified": counts["verified"],
        "applicable": counts["applicable"],
        "partial": counts["partial"],
        "failed": counts["failed"],
        "unverified": counts["unverified"],
        "pending": counts["pending_preference"],
        "touch": checks["touch"]["outcome"],
        "medium": checks["medium"]["outcome"],
        "world_verified": counts["verified"]
        - sum(checks[k]["outcome"] == "verified" for k in ("touch", "medium")),
        "world_applicable": counts["applicable"] - 2,
        "retained": counts["retained"],
        "previous": counts["prior_verified"],
        "regressions": counts["changes"].get("regression", 0),
        "verification_gaps": counts["changes"].get("verification gap", 0),
        "recovered": counts["changes"].get("recovered", 0),
        "introduced_verified": counts["changes"].get("introduced", 0),
        "became_verified": counts["changes"].get("newly verified", 0),
        "started_utc_s": session["start"],
        "max_s": session["allocated_seconds"],
        "creator_s": session["duration"],
        "creator_s_lower_bound": bool(result.get("interruption")),
        "exit": session.get("exit"),
        "deadline": session["timeout"],
        "actions": session["actions"],
        "screenshots": session["screenshots"],
        "input_tokens": usage.get("input_tokens"),
        "cached_input_tokens": usage.get("cached_input_tokens"),
        "output_tokens": usage.get("output_tokens"),
        "usage_updates": result["usage"].get("usage_updates"),
        "usage_source": result["usage"].get("source"),
        "partial_usage": "partial" in (result["usage"].get("source") or ""),
        "custom_lines": delta.get("current_custom_lines"),
        "added_lines": delta.get("inserted", 0),
        "removed_lines": delta.get("deleted", 0),
        "changed_lines_in_prior_files": delta.get("added_in_existing", 0)
        + delta.get("deleted_in_existing", 0),
        "files_edited": delta.get("edited_files", 0),
        "setup_s": result.get("setup_seconds") if turn == 1 else None,
        "visible_by_s": result.get("early_capture", {}).get("by_seconds"),
        "response_by_s": result.get("early_input", {}).get("by_seconds"),
        "play_link": result.get("play"),
        **extra,
    }
    for kind in CATS:
        state[kind + "_actions"] = session["category"].get(kind, 0)
        state[kind + "_s"] = session["tool_seconds"].get(kind, 0)
    for outcome in ("match", "mixed", "mismatch", "unclear"):
        state["sample_" + outcome] = sum(a["assessment"] == outcome for a in r["sample_audit"])
    return state


def creation(series):
    first, last = series[0], series[-1]
    result = {
        k: last[k]
        for k in (
            "condition_id",
            "skill_available",
            "model_id",
            "harness_id",
            "max_context_tokens",
            "max_output_tokens",
            "object_count",
            "source_bytes",
            "scaffold_mode",
            "slot",
            "task",
            "arm",
            "title",
            "turn",
            "verified",
            "applicable",
            "partial",
            "failed",
            "unverified",
            "pending",
            "touch",
            "medium",
            "world_verified",
            "world_applicable",
            "custom_lines",
            "play_link",
        )
    }
    for k in ("setup_s", "visible_by_s", "response_by_s"):
        result[k] = first[k]
    result["initial_complete"] = first["verified"] == first["applicable"]
    result["complete"] = last["verified"] == last["applicable"]
    result["all_if_unknown_pass"] = last["verified"] + last["unverified"] == last["applicable"]
    result["partial_usage"] = any(t["partial_usage"] for t in series)
    result["time_limits"] = sum(bool(t["deadline"]) for t in series)
    result["recording_interruptions"] = sum(bool(t.get("creator_s_lower_bound")) for t in series)
    result["creator_s_lower_bound"] = bool(result["recording_interruptions"])
    result["medium_verified_states"] = sum(t["medium"] == "verified" for t in series)
    result["touch_verified_states"] = sum(t["touch"] == "verified" for t in series)
    for k in (
        "creator_s",
        "skill_reads",
        "max_s",
        "actions",
        "screenshots",
        "input_tokens",
        "cached_input_tokens",
        "output_tokens",
        "usage_updates",
        "added_lines",
        "removed_lines",
        "files_edited",
        "changed_lines_in_prior_files",
        "retained",
        "previous",
        "regressions",
        "verification_gaps",
        "recovered",
        "tool_wall_s",
        "untimed_actions",
        "changes_after_inspection",
        "failure_actions",
        "sample_match",
        "sample_mixed",
        "sample_mismatch",
        "sample_unclear",
    ) + tuple(c + suffix for c in CATS for suffix in ("_actions", "_s")):
        v = exact_sum(t[k] for t in series)
        result[k] = round(v, 3) if isinstance(v, float) else v
    return result


def compare(root, slots, *, partial=False):
    creations, requests = [], []
    for slot in slots:
        expected = 10 if slot.startswith("e") else 1
        series = {arm: [] for arm in ARMS}
        for turn in range(1, expected + 1):
            folder = root / slot / f"{turn:02d}"
            if not folder.exists() and partial:
                break
            for arm in ARMS:
                row = request(folder / arm)
                if (row["slot"], row["arm"], row["turn"]) != (slot, arm, turn):
                    raise ValueError("Mixed records")
                series[arm].append(row)
                requests.append(row)
        for arm in ARMS:
            if len(series[arm]) == expected:
                creations.append(creation(series[arm]))
            elif not partial:
                raise ValueError(f"Incomplete pair {slot}")
    return {"creations": creations, "requests": requests}


def describe(creations):
    for condition_id in sorted({r["condition_id"] for r in creations}):
        print(f"Setup {condition_id}")
        describe_condition([r for r in creations if r["condition_id"] == condition_id])


def describe_condition(creations):
    for task in ("evolving", "lighthouse", "village"):
        for arm in ARMS:
            rows = [r for r in creations if r["arm"] == arm and r["task"] == task]
            if not rows:
                continue
            seconds = [r["creator_s"] for r in rows]
            qualifier = " (lower bounds)" if any(r["creator_s_lower_bound"] for r in rows) else ""
            print(
                f"{task:11} {arm:5} complete {sum(r['complete'] for r in rows)}/{len(rows)} "
                f"with touch and native construction. Creator seconds{qualifier}, median {statistics.median(seconds):.1f}, "
                f"range {min(seconds):.1f} to {max(seconds):.1f}."
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slots", nargs="*", help="Registration 03 pairs. Defaults to all available pairs.")
    parser.add_argument("--results", type=Path, default=HERE / "results")
    parser.add_argument("--partial", action="store_true", help="Include requests from incomplete pairs.")
    parser.add_argument("--out", type=Path, help="New directory for rows in JSON and CSV format.")
    args = parser.parse_args()
    slots = args.slots or [s for s in SLOTS if (args.results / s).is_dir()]
    if not slots or len(set(slots)) != len(slots) or any(s not in SLOTS for s in slots):
        parser.error("Choose distinct registration 03 pairs with available data.")
    results = compare(args.results, slots, partial=args.partial)
    describe(results["creations"])
    print(f"Counted {len(results['creations'])} creations and {len(results['requests'])} requests.")
    if not args.out:
        return
    args.out.mkdir(parents=True, exist_ok=False)
    for name, rows in results.items():
        (args.out / (name + ".json")).write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
        if rows:
            with (args.out / (name + ".csv")).open("x", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
                writer.writeheader()
                for row in rows:
                    writer.writerow(
                        {
                            k: "'" + v
                            if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@"))
                            else v
                            for k, v in row.items()
                        }
                    )


if __name__ == "__main__":
    main()
