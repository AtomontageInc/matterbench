"""Reconstruct the field design and calculate the prespecified descriptive endpoints."""

import csv
import io
import statistics
from collections import Counter
from pathlib import Path

from .core import digest, read, requirements, write
from .grading import wilson

MODELS = {
    "qwen-local": "Qwen2.5-Coder 0.5B",
    "qwen-1.5b": "Qwen2.5-Coder 1.5B",
    "qwen3-4b": "Qwen3 4B Instruct 2507",
}
STARTERS = ("lighthouse", "village", "railway", "treasure")
REVISION = "d2b3d8c87e841a79ccb6debfcf86f4fc557f0860"
RUNNER = "03bc1bf376655ebe1203e60ca94d9dca22a957434a5e9edb7ed90cbae065651c"
PROTOCOL = "c1f3ad5b90771d044911453dec8ff1b514c9377c70f146b7b06860d500384887"
DESIGN = "554dd51d54f68235da2051c03c49d22bd70d5a014f9962f87ccc369a75f2f5d4"

STATES = ("pass", "fail", "unobserved")
CHANGES = ("new_pass", "already_passed", "lost", "still_failed", "inconclusive", "manual")
TIMING = ("passed", "later", "failed", "incomplete", "unknown")
CHANGE = {
    ("pass", "pass"): "already_passed",
    ("fail", "pass"): "new_pass",
    ("pass", "fail"): "lost",
    ("fail", "fail"): "still_failed",
}


def plan_data():
    for path, sha in (("docs/field-plan.json", DESIGN), ("docs/FIELD_PROTOCOL.md", PROTOCOL)):
        if digest(Path(path).read_bytes()) != sha:
            raise ValueError(f"Changed field protocol input {path}")
    return read("docs/field-plan.json")


def allocation():
    for model in MODELS:
        for workflow in ("edits", "assembly"):
            for seed in range(711, 721):
                yield model, "signal", workflow, "threejs", seed
        for task in STARTERS:
            for seed in range(731, 736):
                yield model, task, "assembly", "threejs", seed
        for seed in range(751, 756):
            yield model, "evolving", "assembly", "threejs", seed
    for target in ("threejs", "virtualmatter"):
        for seed in range(771, 776):
            yield "qwen3-4b", "signal", "direct", target, seed


def condition(r):
    c = r["configuration"]
    return tuple(c[k] for k in ("model", "task", "workflow", "environment", "sample_seed"))


def verify_block(block, meta, runs, tasks):
    verify_allocation(block, meta, runs, tasks, REVISION, RUNNER, "field-v1")


def verify_allocation(block, meta, runs, tasks, revision, package_sha, variant):
    """Recreate the pre-allocation digest from the archived jobs in scheduled order."""
    host = meta["host"]
    if (
        meta["id"] != block["plan"] + "-001"
        or meta["plan"] != block["plan"]
        or meta["command"] != block["command"]
        or len(meta["runs"]) != block["trials"]
        or host["commit"] != revision
        or host["dirty"] is not False
        or host["runner_sha256"] != package_sha
    ):
        raise ValueError("Study allocation or runner mismatch")
    spec = {
        k: meta[k]
        for k in (
            "schema",
            "version",
            "seed",
            "suite",
            "tasks",
            "instructions",
            "routes",
            "experiment_cost",
            "command",
        )
    }
    spec.update(rules={}, jobs=[])
    for index, key in enumerate(meta["runs"], 1):
        r = runs[key]
        job = r["configuration"].copy()
        if (
            key != f"{meta['id']}-t{index:04}"
            or r["id"] != key
            or job.pop("run") != key
            or r["experiment"] != meta["id"]
            or r["kind"] != "model"
            or job.get("variant") != variant
            or job["agent"] != "source-agent-v1"
            or job["task_sha256"] != digest(tasks[job["task"]])
            or job.get("vm_test")
            or bool(job.get("vm_source_only")) != (job["environment"] == "virtualmatter")
            or job["model_config"]["provider"] != "llama.cpp"
        ):
            raise ValueError(f"Unexpected study job {key}")
        spec["rules"][job["model"]] = job["model_config"]
        spec["jobs"].append(job)
    if "exp-" + digest(spec)[:12] != block["plan"]:
        raise ValueError("Scheduled job content does not reproduce the archived plan ID")


def verified_runs(experiments, records, tasks):
    runs = {r["id"]: r for r in records}
    if len(runs) != len(records):
        raise ValueError("Duplicate run ID")
    selected = []
    for block in plan_data():
        meta = experiments.get(block["plan"] + "-001")
        if not meta:
            raise ValueError("Missing field block " + block["plan"])
        verify_block(block, meta, runs, tasks)
        selected.extend(runs[rid] for rid in meta["runs"])
    marked = {r["id"] for r in records if r["configuration"].get("variant") == "field-v1"}
    if marked != {r["id"] for r in selected} or Counter(map(condition, selected)) != Counter(allocation()):
        raise ValueError("Duplicated, extra or missing field allocations")
    return selected


def counts(values, keys):
    hist = Counter(values)
    if set(hist).difference(keys):
        raise ValueError("Unexpected category")
    return {k: hist[k] for k in keys}


def state(grade, key):
    """Only live observations can demonstrate a behavioral failure or pass."""
    if not grade or not all(
        grade["execution"].get(k) is True for k in ("build", "runtime", "render", "connection")
    ):
        return "unobserved"
    (item,) = (c for c in grade["checks"] if c["id"] == key)
    return item["status"] if item["status"] in ("pass", "fail") else "unobserved"


def at(r, n):
    if n > len(r["steps"]):
        return None
    item = r["steps"][n - 1]
    if item["turn"] != n:
        raise ValueError("Missing or repeated snapshot")
    return item


def batch_request(meta, c):
    task = c["task"]
    prompt = meta["tasks"][task]["turns"][0]["prompt"]
    route = meta["routes"][task]
    if route and route[0]:
        prompt += "\nTechnical route: " + route[0]
    return (
        "Requests issued so far, in order:\n1. "
        + prompt
        + "\nCurrent source:\n(empty)\nApply the latest request as one JSON array of commands."
    )


def check_batch_input(attempt, meta, c, seed):
    (call,) = [a for a in read(attempt / "calls.json") if a["event"] == "request"]
    body = batch_request(meta, c)
    system = meta["instructions"][c["guide_key"]]
    prompt = f"<|im_start|>system\n{system}<|im_end|>\n<|im_start|>user\n{body}<|im_end|>\n<|im_start|>assistant\n"
    if (attempt / "input.txt").read_text() != body or call["prompt"] != prompt or call["seed"] != seed:
        raise ValueError("The recorded request changed beyond the assigned guide")
    return call, digest(body.encode()), digest(prompt.encode())


def session(r, task):
    model, tid, workflow, target, seed = condition(r)
    final = at(r, len(task["turns"]))
    g = final["grade"] if final else None
    execution = g["execution"] if g else {}
    m = r["metrics"]
    auto = [] if workflow == "direct" else [x["id"] for x in requirements(task) if x["probe"] != "review"]
    checks = {k: state(g, k) for k in auto}
    passed = sum(s == "pass" for s in checks.values())
    return {
        "id": r["id"],
        "task": tid,
        "model": model,
        "workflow": workflow,
        "target": target,
        "seed": seed,
        "status": r["status"],
        "seconds": m["wall_seconds"],
        "output_tokens": m["output_tokens"],
        "input_tokens": m["input_tokens"],
        "calls": m["model_calls"],
        "turns": len(r["steps"]),
        "rendered_turns": sum(s["grade"]["execution"].get("render") is True for s in r["steps"]),
        "sha256": final["source_sha256"] if final else None,
        "syntax": execution.get("syntax"),
        "runtime": execution.get("runtime"),
        "render": execution.get("render"),
        "checks": checks,
        "passed": passed,
        "automatic": len(checks),
        "all_automatic": passed == len(checks) if auto else None,
        "manual": sum(req["probe"] == "review" for req in requirements(task)) if auto else None,
    }


def describe(items):
    def median(key):
        values = [r[key] for r in items if r[key] is not None]
        return round(statistics.median(values), 2) if len(values) == len(items) and values else None

    return {
        "n": len(items),
        "ids": [r["id"] for r in items],
        "renders": sum(r["render"] is True for r in items),
        "complete_auto": sum(r["all_automatic"] is True for r in items),
        "distinct_sources": len({r["sha256"] for r in items if r["sha256"]}),
        "outcomes": dict(Counter(r["status"] for r in items)),
        "median_seconds": median("seconds"),
        "median_output": median("output_tokens"),
        "criteria": {k: counts((r["checks"][k] for r in items), STATES) for k in items[0]["checks"]},
    }


def paired(a, b):
    if len(a) != len(b) or not a:
        raise ValueError("Incomplete seed pairs")
    rows = []
    for old, new in zip(a, b, strict=True):
        if (old["seed"], old["model"]) != (new["seed"], new["model"]):
            raise ValueError("Unmatched seed")
        x, y = old["all_automatic"], new["all_automatic"]
        joint = {
            (False, False): "neither",
            (True, False): "edits_only",
            (False, True): "assembly_only",
            (True, True): "both",
        }
        rows.append(
            {
                "model": old["model"],
                "seed": old["seed"],
                "edits": old["id"],
                "assembly": new["id"],
                "joint": joint[x, y],
            }
        )
    hist = counts((x["joint"] for x in rows), ("both", "edits_only", "assembly_only", "neither"))
    return {
        "pairs": rows,
        **hist,
        "difference_pp": round(100 * (hist["assembly_only"] - hist["edits_only"]) / len(a), 2),
    }


def incoming(r, task, transitions):
    """Audit the incoming checks separately from the prior turn's original specification."""
    by_turn = {}
    for n, turn in enumerate(task["turns"][1:], 2):
        before, after = at(r, n - 1), at(r, n)
        report = transitions.get((r["id"], n))
        if (
            bool(report) != bool(after)
            or report
            and (
                report["before_sha256"] != before["source_sha256"]
                or report["after_sha256"] != after["source_sha256"]
                or [i["id"] for i in report["requirements"]] != [i["id"] for i in turn["requirements"]]
            )
        ):
            raise ValueError(f"Missing, mismatched or stale before/after test for {r['id']} turn {n}")
        row = {}
        for j, req in enumerate(turn["requirements"]):
            name = req["id"]
            label = "manual" if req["probe"] == "review" else "inconclusive"
            if report:
                test = report["requirements"][j]
                if label != "manual":
                    pair = (test["before"]["status"], test["after"]["status"])
                    label = CHANGE.get(pair, "inconclusive")
                if label != test["change"]:
                    raise ValueError("Incoming check label disagrees with evidence")
            row[name] = label
        by_turn[str(n)] = row
    return by_turn


def follow_through(r, task):
    """Descriptive follow-up on the original grades. Keep unknowns separate from negative evidence."""
    for n, turn in enumerate(task["turns"][1:], 2):
        for requirement in turn["requirements"]:
            if requirement["probe"] == "review":
                continue
            key = requirement["id"]
            values = {}
            for idx in range(n, len(task["turns"]) + 1):
                step = at(r, idx)
                values[idx] = state(step["grade"] if step else None, key)
            first = next((idx for idx, value in values.items() if value == "pass"), None)
            if values[n] == "unobserved":
                label = "unknown"
            elif first == n:
                label = "passed"
            elif first is not None:
                label = "later"
            elif "unobserved" in values.values():
                label = "incomplete"
            else:
                label = "failed"
            yield {
                "criterion": key,
                "requested": n,
                "at_request": values[n],
                "first_observed_pass": first,
                "timing": label,
                "final": values[len(task["turns"])],
                "missing": sum(v == "unobserved" for v in values.values()),
            }


def longitudinal(runs, task, transitions):
    projects = []
    reasons = Counter()
    affected = 0
    for r in runs:
        rejected = [item["edit_error"] for item in r.get("attempt_log", []) if item.get("edit_error")]
        reasons.update(rejected)
        affected += int(bool(rejected))
        changes = incoming(r, task, transitions)
        preservation = []
        for n in range(2, len(task["turns"]) + 1):
            a, b = at(r, n - 1), at(r, n)
            for req in requirements(task, n - 1):
                key = req["id"]
                if a and state(a["grade"], key) == "pass":
                    next_state = state(b["grade"] if b else None, key)
                    preservation.append({"turn": n, "id": key, "next": next_state})
        projects.append(
            {
                "id": r["id"],
                "changes": changes,
                "prior": preservation,
                "timing": list(follow_through(r, task)),
                "snapshots": len(r["steps"]),
                "rendered": sum(s["grade"]["execution"].get("render") is True for s in r["steps"]),
            }
        )
    incoming_checks = [(k, v) for p in projects for t in p["changes"].values() for k, v in t.items()]
    return {
        "projects": projects,
        "n": len(projects),
        "snapshots": sum(p["snapshots"] for p in projects),
        "rendered": sum(p["rendered"] for p in projects),
        "incoming": counts((v for k, v in incoming_checks), CHANGES),
        "timing": counts((row["timing"] for p in projects for row in p["timing"]), TIMING),
        "editor": {
            "projects_affected": affected,
            "rejected": sum(reasons.values()),
            "reasons": dict(reasons),
        },
        "by_check": {
            key: counts((v for k, v in incoming_checks if k == key), CHANGES)
            for key in dict.fromkeys(k for k, v in incoming_checks)
        },
        "preservation": counts((x["next"] for p in projects for x in p["prior"]), STATES),
    }


def source_inspection(js, lua=None):
    """Keep the qualitative reading attached to the exact archived pair and frame."""
    if (
        js["id"] != "exp-e8f1aafa93a5-001-t0001"
        or js["seed"] != 771
        or js["sha256"] != "ccfee6471ff4844944db86deb44d86b88713e36b63aad3167713c7d14c489cc7"
        or not all(js[k] is True for k in ("syntax", "runtime", "render"))
    ):
        return None
    feature = {
        "id": js["id"],
        "seed": js["seed"],
        "sha256": js["sha256"],
        "title": "Where did the beacon go?",
        "alt": "A brown cylinder ringed by round rocks under a blue sky. No beacon is visible.",
        "text": (
            "The JavaScript creates a beacon and rotates it on every lit frame. "
            "It never adds the beacon mesh to the scene. The point light that does enter the scene "
            "stays in one place. Pressing W lowers the camera because the code changes Y while Z "
            "stays fixed. The submission passed syntax, startup and frame detection. "
            "This reading of one file adds no gameplay score."
        ),
    }
    if (
        lua
        and lua["id"] == "exp-e8f1aafa93a5-001-t0005"
        and lua["seed"] == js["seed"]
        and lua["sha256"] == "93e8bed62887a64c1bc8c227cbacd2a866e6e91c63835ea173cde09ce0d8067e"
        and lua["syntax"] is True
        and lua["runtime"] is None
    ):
        feature["lua"] = {
            "id": lua["id"],
            "sha256": lua["sha256"],
            "text": (
                "The paired Lua file parsed. It computes a rotation matrix but never applies it to "
                "the beacon. It sets onClient to false, then puts the E key handler behind a check "
                "for onClient. These are source observations. We did not run this file in Virtual Matter."
            ),
        }
    return feature


def analyze(records, tasks, transitions):
    rows = [session(r, tasks[r["configuration"]["task"]]) for r in records]
    rows.sort(key=lambda r: (r["task"], r["workflow"], r["model"], r["seed"], r["target"]))

    def group(model, task, workflow="assembly", target="threejs"):
        return [
            r
            for r in rows
            if (r["model"], r["task"], r["workflow"], r["target"]) == (model, task, workflow, target)
        ]

    index = {(t["run"], t["turn"]): t for t in transitions}
    if len(index) != len(transitions):
        raise ValueError("Duplicated incoming check")
    signal, starters, edits = {}, {}, {}
    for model in MODELS:
        old, new = group(model, "signal", "edits"), group(model, "signal")
        signal[model] = paired(old, new)
        for workflow, items in (("edits", old), ("assembly", new)):
            summary = describe(items)
            summary["wilson95"] = wilson(summary["complete_auto"], summary["n"])
            signal[model][workflow] = summary
        starters[model] = {k: describe(group(model, k)) for k in STARTERS}
        town = sorted(
            [r for r in records if condition(r)[:2] == (model, "evolving")], key=lambda r: condition(r)[-1]
        )
        edits[model] = longitudinal(town, tasks["evolving"], index)
        edits[model]["final"] = describe(group(model, "evolving"))
    source = {"pairs": []}
    for target in ("threejs", "virtualmatter"):
        jobs = group("qwen3-4b", "signal", "direct", target)
        source[target] = {
            "n": len(jobs),
            **{
                k: counts(
                    ("pass" if r[k] is True else "fail" if r[k] is False else "unobserved" for r in jobs),
                    STATES,
                )
                for k in ("syntax", "runtime", "render")
            },
        }
    for js, lua in zip(
        group("qwen3-4b", "signal", "direct", "threejs"),
        group("qwen3-4b", "signal", "direct", "virtualmatter"),
        strict=True,
    ):
        if js["seed"] != lua["seed"] or lua["runtime"] is not None or lua["render"] is not None:
            raise ValueError("Unmatched or live source diagnostic")
        if inspection := source_inspection(js, lua):
            source["inspection"] = inspection
        source["pairs"].append(
            {
                "seed": js["seed"],
                "js": js["id"],
                "lua": lua["id"],
                "js_parse": js["syntax"],
                "lua_parse": lua["syntax"],
                "runtime": js["runtime"],
                "render": js["render"],
            }
        )
    controlled = [r for r in rows if r["workflow"] != "direct"]
    return {
        "schema": 1,
        "id": "field-v1",
        "revision": REVISION,
        "runner_sha256": RUNNER,
        "protocol_sha256": PROTOCOL,
        "design_sha256": DESIGN,
        "models": MODELS,
        "totals": {
            "sessions": len(rows),
            "controlled": len(controlled),
            "source": len(rows) - len(controlled),
            "calls": sum(r["calls"] for r in rows),
            "snapshots": sum(r["turns"] for r in rows),
            "seconds": round(sum(r["seconds"] for r in rows), 2),
            "controlled_renders": sum(r["rendered_turns"] for r in controlled),
            "controlled_snapshots": sum(r["turns"] for r in controlled),
            "statuses": dict(Counter(r["status"] for r in rows)),
            "outcomes_controlled": dict(Counter(r["status"] for r in controlled)),
            "outcomes_source": dict(Counter(r["status"] for r in rows if r["workflow"] == "direct")),
        },
        "signal": signal,
        "starters": starters,
        "evolving": edits,
        "source": source,
        "sessions": rows,
    }


def calculate(experiments, records, tasks, transitions):
    return analyze(verified_runs(experiments, records, tasks), tasks, transitions)


def csv_text(rows):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue()


def outputs(report):
    corrections = report.get("review", {}).get("corrections", {})
    sessions = []
    for row in report["sessions"]:
        correction = corrections.get(row["id"])
        sessions.append(
            {
                **{k: v for k, v in row.items() if k != "checks"},
                "reviewed_passed": row["passed"] - int(correction is not None),
                "correction": correction["note"] if correction else "",
            }
        )
    checks = [
        {
            "run": r["id"],
            "task": r["task"],
            "model": r["model"],
            "workflow": r["workflow"],
            "seed": r["seed"],
            "final_turn": 10 if r["task"] == "evolving" else 1,
            "criterion": check,
            "outcome": value,
        }
        for r in report["sessions"]
        for check, value in r["checks"].items()
    ]
    for row in checks:
        correction = corrections.get(row["run"])
        changed = correction and row["criterion"] == correction["criterion"]
        row["reviewed_outcome"] = correction["reviewed"] if changed else row["outcome"]
        row["correction"] = correction["note"] if changed else ""
    incoming_tests = [
        {"run": r["id"], "model": m, "turn": turn, "criterion": name, "change": label}
        for m, g in report["evolving"].items()
        for r in g["projects"]
        for turn, row in r["changes"].items()
        for name, label in row.items()
    ]
    prior = [
        {"run": r["id"], "model": m, "turn": p["turn"], "criterion": p["id"], "next": p["next"]}
        for m, g in report["evolving"].items()
        for r in g["projects"]
        for p in r["prior"]
    ]
    timing = [
        {"run": r["id"], "model": m, **check}
        for m, g in report["evolving"].items()
        for r in g["projects"]
        for check in r["timing"]
    ]
    return {
        "results.json": report,
        "sessions.csv": csv_text(sessions),
        "signal-pairs.csv": csv_text([p for g in report["signal"].values() for p in g["pairs"]]),
        "checks.csv": csv_text(checks),
        "incoming.csv": csv_text(incoming_tests),
        "timing.csv": csv_text(timing),
        "preservation.csv": csv_text(prior) if prior else "run,model,turn,criterion,next\n",
        "source-pairs.csv": csv_text(report["source"]["pairs"]),
    }


def save_report(report, path):
    for name, obj in outputs(report).items():
        write(path / name, obj)
