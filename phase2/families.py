"""Trial dimensions, registered scene observations and independent preference pools."""

import argparse
from collections import Counter, defaultdict
import hashlib
from itertools import product
import json
import math
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
FAMILIES = ("object", "iteration", "scene", "photo", "changes")
HARNESS = ("pi", "claude-code", "deepseek-harness", "raw-python-baseline")
WINDOWS = (32768, 65536, 131072)
STARTS = ("coldstart", "scaffold")
PHASE = "653d110e4a30af263a8453c12560e26de016d72e01977545984a438ce8fc5d3a"
SLOTS = ("e03", "l01", "v01", "e04", "v02", "l02", "e05", "l03", "v03")
LABEL = {"vm": "Virtual Matter", "three": "Three.js"}
TASKS = {"lighthouse": "Lighthouse", "evolving": "Evolving World", "village": "Fishing Village"}
DIMENSIONS = (
    "model_id",
    "harness_id",
    "max_context_tokens",
    "max_output_tokens",
    "object_count",
    "source_bytes",
    "scaffold_mode",
)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def require(test, message):
    if not test:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dimensions(r):
    """The VM starter includes examples. The locked npm project includes no scene source."""
    return dict(
        model_id=r["model"],
        harness_id="codex",
        max_context_tokens=None,
        max_output_tokens=None,
        object_count=None,
        source_bytes=r["review"]["measurements"]["source_diff"].get("current_custom_bytes"),
        scaffold_mode="scaffold" if r["kind"] == "vm" else "coldstart",
    )


def valid_axes(row):
    require(all(k in row for k in DIMENSIONS), "Missing trial dimension")
    for key in ("model_id", "harness_id"):
        require(
            isinstance(row[key], str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:/+-]{0,100}", row[key]),
            key,
        )
    require(row["harness_id"] in (*HARNESS, "codex"), "Unknown harness")
    require(row["scaffold_mode"] in STARTS, "Invalid starting files")
    for k in ("max_context_tokens", "max_output_tokens", "object_count", "source_bytes"):
        v = row[k]
        require(v is None or (type(v) is int and v >= (0 if k == "source_bytes" else 1)), k)


def amendment(record):
    slot, arm = record["slot"], record["kind"]
    path = HERE / "indexed/lock.json"
    frozen = read(path)
    require(frozen["protocol_sha256"] == PHASE and record["protocol"] == PHASE, "Unknown registration")
    expected = frozen["comparisons"].get(slot, "original-03")
    a = record.get("amendment")
    if expected == "original-03":
        require(a is None, "Original conversation changed")
        return expected
    indexed = expected == "indexed-v1" and arm == "vm"
    require(
        a and a["condition_id"] == expected and a["amendment_sha256"] == digest(path), "Wrong amendment"
    )
    require(record["session"]["bridge_sha256"] == frozen["inputs"]["project.py"], "Wrong project bridge")
    require(
        a["skill_available"] is indexed and a["settled_vm_capture"] is (arm == "vm"), "Wrong tool access"
    )
    require(a["library_sha256"] == (frozen["library_sha256"] if indexed else None), "Unexpected library")
    require(
        isinstance(a["skill_reads"], list) and (indexed or not a["skill_reads"]), "Ineligible skill call"
    )
    for item in a["skill_reads"]:
        require(
            type(item["received"]) is bool
            and all(
                type(value) in (int, float) and math.isfinite(value) and value >= 0
                for value in (item["elapsed_s"], item["duration_s"])
            ),
            "Invalid tool event",
        )
        topic = item["topic"]
        require(
            (not item["received"] and topic is None)
            or (
                isinstance(topic, str)
                and re.fullmatch(
                    r"index|lua-authoring/(?:0[1-9]|10|12)|assets/05|run-and-debug/0[126]|world-files/0[23]",
                    topic,
                )
            ),
            "Unregistered topic",
        )
    return expected


def guide_log(record):
    """Only public, validated receipt fields. An empty list means the tool went unused."""
    require(amendment(record) == "indexed-v1" and record["kind"] == "vm", "Guide access")
    events = record["amendment"]["skill_reads"]
    require(len(events) == record["session"]["tools"].get("skill", 0), "Lookup count mismatch")
    keys = ("topic", "received", "elapsed_s", "duration_s")
    return [{key: event[key] for key in keys} for event in events]


def observation(r):
    condition = amendment(r)
    values = dimensions(r)
    valid_axes(values)
    if "amendment" in r or "dimensions" in r:
        require(r.get("dimensions") == values, "Trial dimension mismatch")
    a = r.get("amendment") or {}
    s, arm, n = r["slot"], r["kind"], r["turn"]
    c = r["review"]["counts"]
    root = f"/phase2/results/{s}/{n:02d}/{arm}/"
    usage = (r.get("usage") or {}).get("increment") or {}
    return {
        **values,
        "harness_version": r["cli"],
        "trial_id": f"{s}-{arm}",
        "family": "scene",
        "comparison": s,
        "task": TASKS[r["task"]],
        "turn": n,
        "title": r["title"],
        "complete": r["task"] != "evolving" or n == 10,
        "environment": LABEL[arm],
        "condition_id": condition,
        "skill_available": a.get("skill_available", False),
        "skill_reads": len([x for x in a.get("skill_reads", []) if x["received"]]),
        "lookup_errors": sum(not x["received"] for x in a.get("skill_reads", [])),
        "started_utc_seconds": r["session"]["start"],
        "budget_seconds": r["session"]["allocated_seconds"],
        "recording_interrupted": bool(r.get("interruption")),
        "effort": r["effort"],
        "touch": r["review"]["requirements"]["touch"]["outcome"],
        "construction": r["review"]["requirements"]["medium"]["outcome"],
        "verified": c["verified"],
        "applicable": c["applicable"],
        "partial": c["partial"],
        "failed": c["failed"],
        "unverified": c["unverified"],
        "pending": c["pending_preference"],
        "retained": c["retained"],
        "previous": c["prior_verified"],
        "output_tokens": usage.get("output_tokens"),
        "brief_sha256": r["session"]["user_sha256"],
        "record": root + "result.json",
        "url": f"/phase2/results/{s}/#stage-{n}",
        "prompt": root + "prompt.txt",
        "render": root + "overview.jpg",
    }


def scenes(folder):
    requests, trials = [], []
    for slot in SLOTS:
        if not (folder / slot).exists():
            continue
        for arm in LABEL:
            sequence = []
            for n, file in enumerate(sorted((folder / slot).glob(f"[0-9][0-9]/{arm}/result.json")), 1):
                r = read(file)
                require((r["slot"], r["kind"], r["turn"]) == (slot, arm, n), "Out of order")
                row = observation(r)
                if row["skill_available"]:
                    row["guide_log"] = guide_log(r)
                if "  overview.jpg" not in file.with_name("sha256.txt").read_text():
                    row["render"] = None
                requests.append(row)
                sequence.append(row)
            require(sequence, "Missing comparison")
            last = sequence[-1]
            trial = {
                **{k: v for k, v in last.items() if k != "guide_log"},
                "skill_reads": sum(x["skill_reads"] for x in sequence),
                "started_utc_seconds": sequence[0]["started_utc_seconds"],
                "budget_seconds": sum(x["budget_seconds"] for x in sequence),
                "lookup_errors": sum(x["lookup_errors"] for x in sequence),
                "recording_interrupted": any(x["recording_interrupted"] for x in sequence),
                "earned": last["verified"],
                "possible": last["applicable"],
            }
            values = [x["output_tokens"] for x in sequence]
            trial["output_tokens"] = None if None in values else sum(values)
            trials.append(trial)
        require(trials[-1]["turn"] == trials[-2]["turn"], "Mismatched request")
    return trials, requests


def matrix(models, families=FAMILIES, windows=WINDOWS):
    require(models and len(models) == len(set(models)), "Choose distinct model IDs")
    require(set(families) <= set(FAMILIES), "Invalid family")
    require(len(windows) == len(set(windows)), "Repeated context")
    for family, model, harness, window, start in product(families, models, HARNESS, windows, STARTS):
        row = dict(
            family=family,
            model_id=model,
            harness_id=harness,
            max_context_tokens=window,
            scaffold_mode=start,
            max_output_tokens=None,
            object_count=1 if family in ("object", "iteration") else None,
            source_bytes=None,
        )
        valid_axes(row)
        yield row | {"status": "planned"}


def coverage(trials, families=FAMILIES, windows=WINDOWS):
    """Match published configurations by exact family, model, harness, window and starting files."""
    require(
        families and set(families) <= set(FAMILIES) and len(families) == len(set(families)),
        "Invalid families",
    )
    require(
        windows and all(type(w) is int and w > 0 for w in windows) and len(windows) == len(set(windows)),
        "Invalid windows",
    )
    groups = defaultdict(list)
    seen = set()
    for trial in trials:
        valid_axes(trial)
        require(trial["trial_id"] not in seen, "Duplicate trial ID")
        seen.add(trial["trial_id"])
        require(trial["family"] in FAMILIES and type(trial["complete"]) is bool, "Invalid trial status")
        if trial["family"] in families:
            groups[trial["family"], trial["model_id"]].append(trial)
    fields = ("harness_id", "max_context_tokens", "scaffold_mode")

    def setting(row):
        return tuple(row[k] for k in fields)

    report = []
    for (family, model), actual in sorted(groups.items()):
        targets = {setting(r): {k: r[k] for k in fields} for r in matrix([model], [family], windows)}
        found = defaultdict(list)
        other = []
        for t in actual:
            if setting(t) in targets:
                found[setting(t)].append(t)
            else:
                other.append(t["trial_id"])
        matches = []
        missing = []
        for key, config in targets.items():
            if key not in found:
                missing.append(config)
                continue
            matches.append(
                dict(
                    **config,
                    trials=sorted(t["trial_id"] for t in found[key]),
                    at_final_request=any(t["complete"] for t in found[key]),
                )
            )
        report.append(
            dict(
                family=family,
                model_id=model,
                requested=len(targets),
                observed=len(matches),
                completed=sum(x["at_final_request"] for x in matches),
                matches=matches,
                missing=missing,
                unmatched=sorted(other),
            )
        )
    return report


def pool_key(row):
    return (row["family"], row["task"], row["condition_id"], row["turn"], row["brief_sha256"])


def possible_ballots(trials):
    groups = defaultdict(list)
    for row in trials:
        if row["complete"] and row["render"]:
            groups[row["comparison"]].append(row)
    result = []
    for key, rows in groups.items():
        if len(rows) == 2 and pool_key(rows[0]) == pool_key(rows[1]):
            result.append(
                {
                    "comparison": key,
                    "family": rows[0]["family"],
                    "task": rows[0]["task"],
                    "brief_sha256": rows[0]["brief_sha256"],
                    "order": [r["trial_id"] for r in rows],
                }
            )
    return result


def rankings(trials, votes):
    """Update within matched pools in reviewed file order, one consistent reversal per judge."""
    index = {x["trial_id"]: x for x in trials}
    require(len(index) == len(trials), "Duplicate trial ID")
    matches = {(x["family"], x["comparison"]): x for x in possible_ballots(trials)}
    seen, seen_ids = set(), set()
    score, count, excluded = defaultdict(lambda: 1500.0), Counter(), Counter()
    for v in votes:
        require(
            set(v)
            == {"version", "id", "judge", "family", "comparison", "brief_sha256", "orders", "choices"},
            "Unknown ballot format",
        )
        require(
            v["version"] == "mb-preference-1"
            and isinstance(v["id"], str)
            and re.fullmatch(r"[a-f0-9-]{16,48}", v["id"]),
            "Invalid vote ID",
        )
        require(
            isinstance(v["judge"], str) and re.fullmatch(r"[a-zA-Z0-9_-]{3,48}", v["judge"]),
            "Expected a reviewer code",
        )
        key = (v["family"], v["comparison"])
        match = matches.get(key)
        require(
            match and match["brief_sha256"] == v["brief_sha256"], "Mismatched or unavailable comparison"
        )
        repeat = (*key, v["judge"])
        require(repeat not in seen and v["id"] not in seen_ids, "Repeated judge or ballot")
        seen.add(repeat)
        seen_ids.add(v["id"])
        orders, choices = v["orders"], v["choices"]
        possible = [match["order"], match["order"][::-1]]
        require(orders == possible or orders == possible[::-1], "Must present both orders")
        require(
            type(choices) is list
            and len(choices) == 2
            and all(c in ("A", "B", "tie", "uncertain") for c in choices),
            "Missing decision",
        )
        winners = [
            order[int(c == "B")] if c in ("A", "B") else c for order, c in zip(orders, choices, strict=True)
        ]
        if winners[0] != winners[1] or "uncertain" in winners:
            excluded[v["family"]] += 1
            continue
        a, b = orders[0]
        expected = 1 / (1 + 10 ** ((score[b] - score[a]) / 400))
        delta = 24 * ((0.5 if winners[0] == "tie" else float(winners[0] == a)) - expected)
        score[a] += delta
        score[b] -= delta
        count.update([a, b])
    ranking = [
        {
            "trial_id": k,
            "family": index[k]["family"],
            "comparison": index[k]["comparison"],
            "title": index[k]["title"],
            "task": index[k]["task"],
            "condition_id": index[k]["condition_id"],
            "rating": round(score[k], 2),
            "votes": count[k],
        }
        for k in sorted(score, key=lambda x: (pool_key(index[x]), -score[x], x))
    ]
    return ranking, dict(excluded)


def check_trial(row):
    valid_axes(row)
    family = row["family"]
    require(family in FAMILIES, "Unknown benchmark family")
    require(
        type(row["complete"]) is bool and type(row["turn"]) is int and row["turn"] >= 1, "Invalid progress"
    )
    for k in ("trial_id", "comparison", "condition_id"):
        require(isinstance(row[k], str) and re.fullmatch(r"[a-zA-Z0-9_-]{1,70}", row[k]), k)
    require(re.fullmatch(r"[a-f0-9]{64}", row["brief_sha256"]), "Missing brief hash")
    for k in ("url", "record", "prompt", "render", "photo"):
        v = row.get(k)
        if v is not None:
            require(
                re.fullmatch(r"/phase2/[a-zA-Z0-9_.#/-]+", v) and ".." not in v and "//" not in v,
                "Unsafe reference",
            )
    for k in ("title", "task", "environment", "record", "url", "prompt"):
        require(isinstance(row[k], str) and row[k], k)
    if family in ("object", "iteration"):
        require(row["object_count"] == 1, "Expect one target object")
    if family == "photo":
        require(row.get("photo"), "Missing reference image")
    if family == "changes":
        keys = ("applied", "unchanged", "failed")
        require(all(type(row[k]) is int and row[k] >= 0 for k in keys), "Invalid change counts")
        require(
            row["earned"] == row["applied"] and row["possible"] == sum(row[k] for k in keys),
            "Change totals",
        )
    if family == "iteration":
        require(row["earned"] == row["retained"] and row["possible"] == row["previous"], "Retention totals")
    require(
        all(type(row[k]) is int for k in ("earned", "possible")) and 0 <= row["earned"] <= row["possible"],
        "Invalid score",
    )


def documentation(trials):
    """Compare only the two registered changes of documentation within Virtual Matter."""
    groups = []
    by_id = {row["trial_id"]: row for row in trials}
    for task, indexed, control in (
        ("Fishing Village", "v02-vm", "v03-vm"),
        ("Lighthouse", "l03-vm", "l02-vm"),
    ):
        present = []
        for trial_id, setup in ((indexed, "indexed-v1"), (control, "settled-v1")):
            row = by_id.get(trial_id)
            if row is None:
                continue
            require(
                row["environment"] == "Virtual Matter"
                and row["task"] == task
                and row["condition_id"] == setup
                and row["skill_available"] is (setup == "indexed-v1")
                and row["turn"] == 1
                and row["complete"] is True,
                "Invalid documentation comparison",
            )
            present.append(row)
        gap = None
        first = None
        difference = None
        if len(present) == 2:
            a, b = present
            for key in (
                "brief_sha256",
                "harness_id",
                "harness_version",
                "model_id",
                "scaffold_mode",
                "max_context_tokens",
                "max_output_tokens",
                "budget_seconds",
                "effort",
                "applicable",
            ):
                require(a[key] == b[key], f"Different {key} in documentation comparison")
            start = min(present, key=lambda x: x["started_utc_seconds"])
            first = start["trial_id"]
            gap = round(abs(a["started_utc_seconds"] - b["started_utc_seconds"]), 3)
            difference = a["verified"] - b["verified"]
        groups.append(
            dict(
                task=task,
                indexed=indexed,
                control=control,
                reported=[x["trial_id"] for x in present],
                first=first,
                gap_between_starts_seconds=gap,
                indexed_minus_control_checks=difference,
                all_verified={r["trial_id"]: r["verified"] == r["applicable"] for r in present},
            )
        )
    return groups


def scene_progress(requests):
    """Count published requests without treating intermediate saves as independent trials."""
    path = HERE / "registration-voxel/protocol.json"
    require(digest(path) == PHASE, "Unknown schedule")
    plan = read(path)
    conditions = read(HERE / "indexed/lock.json")["comparisons"]
    by_code = {"e": "evolving", "l": "lighthouse", "v": "village"}
    schedule = {s: len(plan["tasks"][by_code[s[0]]]["requests"]) for s in plan["pairs"]}
    require(len(schedule) * len(LABEL) == plan["creations"], "World allocation")
    require(sum(schedule.values()) * len(LABEL) == plan["planned_requests"], "Request allocation")
    observed = defaultdict(list)
    for r in requests:
        s = r["comparison"]
        require(
            s in schedule and r["task"] == TASKS[by_code[s[0]]] and r["family"] == "scene",
            "Different schedule",
        )
        require(r["condition_id"] == conditions.get(s, "original-03"), "Unexpected study condition")
        require(type(r["turn"]) is int and 1 <= r["turn"] <= schedule[s], "Unexpected request")
        require(r["environment"] in LABEL.values(), "Unknown environment")
        observed[s, r["environment"]].append(r["turn"])
    comparisons = []
    for s, planned in schedule.items():
        vm, web = (sorted(observed[s, k]) for k in LABEL.values())
        require(vm == web == list(range(1, len(vm) + 1)), "Duplicate, unpaired or skipped request")
        comparisons.append(
            dict(
                slot=s,
                task=TASKS[by_code[s[0]]],
                condition_id=conditions.get(s, "original-03"),
                planned_requests=planned * len(LABEL),
                published_requests=len(vm) * len(LABEL),
                remaining_requests=(planned - len(vm)) * len(LABEL),
            )
        )
    return dict(
        planned_creations=plan["creations"],
        started_creations=len(LABEL) * sum(c["published_requests"] > 0 for c in comparisons),
        at_final_request=len(LABEL) * sum(c["remaining_requests"] == 0 for c in comparisons),
        planned_requests=plan["planned_requests"],
        published_requests=len(requests),
        remaining_requests=plan["planned_requests"] - len(requests),
        comparisons=comparisons,
    )


def data():
    scene, requests = scenes(HERE / "results")
    trials = scene + read(HERE / "family-trials.json")
    for trial in trials:
        check_trial(trial)
    votes = read(HERE / "family-votes.json")
    ranking, excluded = rankings(trials, votes)
    return dict(
        schema=1,
        trials=trials,
        scene_requests=requests,
        scene_progress=scene_progress(requests),
        configuration_coverage=coverage(trials),
        documentation=documentation(scene),
        ballots=possible_ballots(trials),
        votes=votes,
        ratings=ranking,
        excluded=excluded,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--plan", nargs="+", metavar="MODEL")
    mode.add_argument(
        "--progress", action="store_true", help="Count published requests and worlds at their final request"
    )
    mode.add_argument(
        "--coverage",
        action="store_true",
        help="Show measured settings and missing configurations by family and model",
    )
    mode.add_argument("--check-votes", type=Path, nargs="+")
    mode.add_argument(
        "--documentation",
        action="store_true",
        help="Compare indexed guides with the capture-matched controls",
    )
    parser.add_argument("--family", choices=FAMILIES)
    parser.add_argument("--contexts", nargs="+", type=int, default=WINDOWS)
    args = parser.parse_args()
    if args.plan:
        print(
            json.dumps(
                list(matrix(args.plan, [args.family] if args.family else FAMILIES, args.contexts)), indent=2
            )
        )
        return
    report = data()
    if args.coverage:
        report = coverage(report["trials"], [args.family] if args.family else FAMILIES, args.contexts)
    if args.progress:
        report = report["scene_progress"]
    if args.documentation:
        trials = {r["trial_id"]: r for r in report["trials"]}
        for group in report["documentation"]:
            group["evidence"] = [trials[k] for k in group["reported"]]
        report = report["documentation"]
    if args.check_votes:
        require(
            all(p.is_file() and p.stat().st_size <= 8192 for p in args.check_votes),
            "Expected small local ballot files",
        )
        report = dict(
            zip(
                ("ratings", "excluded"),
                rankings(report["trials"], report["votes"] + [read(p) for p in args.check_votes]),
                strict=True,
            )
        )
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
