"""Verify the frozen baseline or compare it to a separately registered release.

Reads local evidence only. No submitted sources are executed. Pass --new the
path of a new protocol.json, --pin its independently published SHA-256 and
--results the new results folder. The registration must use the same briefs,
rubrics, slot labels, model, budgets and web stack. Slots are alignment labels
across releases, never seeds or evidence of equivalent stochastic draws.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
BASE = HERE / "registration-voxel/protocol.json"
audit = runpy.run_path(str(HERE / "audit_results.py"))
check = audit["check"]
digest = audit["digest"]
read = audit["read"]


def registration(path, pin):
    check(digest(path) == pin, "Wrong protocol digest")
    plan = read(path)
    for name, value in plan["checksums"].items():
        audit["member"](name)
        source = path.parent / name
        check(source.resolve().is_relative_to(path.parent.resolve()), "File outside registration")
        check(digest(source) == value, f"Changed registered file {name}")
    return plan


def comparable(old, new):
    check(old["id"] != new["id"], "Give the new condition a distinct ID")
    left, right = old["platform"], new["platform"]
    check(left["vm"]["commit"] != right["vm"]["commit"], "Same engine commit")
    check(left["vm"]["region"] == right["vm"]["region"], "Different host region")
    for key in ("tasks", "minutes", "agent", "pairs"):
        check(old[key] == new[key], f"Different {key}")
    check(left["three"] == right["three"], "Different Three.js environment")
    for key in ("criteria.json", "brief.py", "medium.py", "starter/package-lock.json"):
        check(old["checksums"][key] == new["checksums"].get(key), f"Different {key}")
    return sorted(
        name
        for name in set(old["checksums"]) | set(new["checksums"])
        if old["checksums"].get(name) != new["checksums"].get(name)
    )


def runtime(plan, arm, render):
    if arm == "vm":
        expected = plan["platform"]["vm"]
        live = render.get("engine") or {}
        check(live.get("live") is True, "Missing live engine reading")
        check(live.get("running_commit") == expected["commit"], "Different live engine commit")
        check(live.get("running_iteration") == expected["branch"].split("/")[-1], "Different iteration")
        return live["running_commit"]
    version = plan["platform"]["three"]["browser"]
    check("Chromium " + str(render.get("version")) == version, "Different Chromium build")
    return version


def table(root, plan, pin, arms):
    result = {}
    for slot in plan["pairs"]:
        folder = root / slot
        if not folder.is_dir():
            continue
        task = audit["TASKS"][slot[0]]
        requests = plan["tasks"][task]["requests"]
        history = {arm: {} for arm in arms}
        rules = {}
        turns = sorted(p.name for p in folder.iterdir() if p.is_dir() and p.name.isdigit())
        check(turns == [f"{i:02d}" for i in range(1, len(turns) + 1)], f"Gap in {slot}")
        check(0 < len(turns) <= len(requests), "Unexpected number of requests")
        for i, label in enumerate(turns, 1):
            request = requests[i - 1]
            for row in request["requirements"]:
                rules[row["id"]] = (i, row["criterion"])
            key = f"{slot}/{label}"
            result[key] = {}
            for arm in arms:
                path = folder / label / arm
                files = audit["manifest"](path, False)
                record = read(path / "result.json")
                check(record["protocol"] == pin, f"Mixed condition in {key}")
                for item in (record, record["review"]):
                    check((item["slot"], item["turn"], item["kind"]) == (slot, i, arm), key)
                session = read(path / "session.json")
                check(session == record["session"], "Different session")
                for name in ("model", "effort", "cli"):
                    check(session[name] == record[name] == plan["agent"][name], name)
                check(record["task"] == task, "Wrong brief")
                check(
                    session["allocated_seconds"] == 60 * plan["minutes"]["change" if i > 1 else "initial"],
                    "Budget",
                )
                check(
                    session["user_sha256"] == request["brief_sha256"] == record["review"]["request_sha256"],
                    "Brief",
                )
                check((path / "prompt.txt").read_bytes().startswith(request["brief"].encode()), "Prompt")
                check(record["prompt_sha256"] == session["prompt_sha256"] == files["prompt.txt"], "Prompt")
                check(record["source_sha256"] == files["source.zip"], "Source")
                audit["verify_source"](path)
                audit["verify_activity"](path, record)
                audit["score"](record, rules, files, history[arm])
                runtime(plan, arm, read(path / "render.json"))
                if arm == "three":
                    lockfile = read(path / "source.json")["package-lock.json"]
                    check(lockfile["sha256"] == plan["checksums"]["starter/package-lock.json"], "Lockfile")
                review = record["review"]
                result[key][arm] = {
                    "world": record["title"],
                    "last_request": i == len(requests),
                    "counts": review["counts"],
                    "seconds": session["duration"],
                    "seconds_lower_bound": bool(record.get("interruption")),
                    "tool_failures": session["tool_failures"],
                    "source": record["source_sha256"],
                    "criteria": {k: v["outcome"] for k, v in review["requirements"].items()},
                }
    check(result, "No evidence from the selected condition")
    return result


def display(tables):
    print("Request     " + "   ".join(f"{name:<21}" for name in tables))
    for label in sorted(set().union(*tables.values())):
        cells = []
        for items in tables.values():
            item = items.get(label)
            if item is None:
                cells.append("unavailable")
                continue
            c = item["counts"]
            seconds = (
                f"≥ {int(item['seconds'])}" if item.get("seconds_lower_bound") else f"{item['seconds']:.1f}"
            )
            cells.append(f"{c['verified']}/{c['applicable']} in {seconds} s")
        print(f"{label:<12}" + "   ".join(f"{s:<21}" for s in cells))
    print("Verified checks and seconds for each request. Multiple rows of a town describe one creation.")
    print("Counts include partial and unavailable checks in the denominator when applicable.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, default=HERE / "results")
    parser.add_argument("--new", type=Path)
    parser.add_argument("--pin")
    parser.add_argument("--results", type=Path)
    parser.add_argument("--vm-only", action="store_true", help="Use the historical Three.js column only")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    if any((args.new, args.results, args.pin, args.vm_only)) and not all(
        (args.new, args.results, args.pin)
    ):
        parser.error("Supply --new, --pin and --results together")
    rows = {}
    versions = {}
    old = registration(BASE, audit["VOXEL"])
    changed = []

    def add(source, plan, pin, name, arms):
        data = table(source, plan, pin, arms)
        versions[name] = dict(protocol=pin, environment=plan["platform"], id=plan["id"])
        for arm in arms:
            rows[f"{name} {arm}"] = {k: v[arm] for k, v in data.items()}

    add(args.baseline, old, audit["VOXEL"], "baseline", ("vm", "three"))
    if args.new:
        latest = registration(args.new, args.pin)
        changed = comparable(old, latest)
        add(args.results, latest, args.pin, "new", ("vm",) if args.vm_only else ("vm", "three"))
    if args.json:
        print(json.dumps(dict(versions=versions, changed_files=changed, requests=rows), indent=2))
    else:
        for name, entry in versions.items():
            vm = entry["environment"]["vm"]
            print(name, entry["id"], vm["branch"], vm["commit"], "CLI", vm["cli"])
        if changed:
            print("Changed registration files", ", ".join(changed))
        display(rows)


if __name__ == "__main__":
    main()
