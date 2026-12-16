"""Reproduce the two-family follow-up, including equal decoding limits and matched requests."""

from collections import Counter
from pathlib import Path
import statistics

from . import study
from .core import digest, read, write
from .grading import wilson
from .offline import WEIGHTS, pinned
from .plan import technical_guide
from .snapshot import RUNNERS

CONDITION = "family-v1"
PROTOCOL = "de541d652451e84d9532984055f7dcb49dc2167d0722a138426cf4fb589e72b4"
DESIGN = "bb7b0ddfff51119002b21025ca1b2345cba6761dc0fe50b1512f997299c5b9ce"
MODELS = {"qwen-1.5b": "Qwen2.5-Coder 1.5B", "smollm2-1.7b": "SmolLM2 1.7B"}
KITS = {"edits": "Primitive", "assembly": "Assembly"}
SEEDS = range(901, 911)


def plan_data():
    for path, sha in (("docs/family-plan.json", DESIGN), ("docs/FAMILY_PROTOCOL.md", PROTOCOL)):
        if digest(Path(path).read_bytes()) != sha:
            raise ValueError(f"Changed cross-family protocol input {path}")
    return read("docs/family-plan.json")


def verify_block(block, meta, runs, tasks):
    rev, sha, _ = RUNNERS["family"]
    study.verify_allocation(block, meta, runs, tasks, rev, sha, CONDITION)
    order = []
    for key in meta["runs"]:
        r = runs[key]
        c = r["configuration"]
        model, kit, seed = c["model"], c["workflow"], c["sample_seed"]
        level = "no-example" if kit == "edits" else "base"
        if model not in MODELS or kit not in KITS or seed not in SEEDS:
            raise ValueError("Unexpected second-family condition")
        guide_key, guide = technical_guide("threejs", "controlled", kit, level)
        if (
            c["task"] != "signal"
            or c["environment"] != "threejs"
            or c["track"] != "controlled"
            or c["seconds"] != 600
            or c["local_context"] != 8192
            or not pinned(model, c["model_config"])
            or c["model_config"]["max_output"] != 1400
            or c.get("documentation_variant", "base") != level
            or guide_key != c["guide_key"]
            or meta["instructions"][guide_key] != guide
            or digest(guide) != c["documentation"]
            or len(r["steps"]) > 1
            or r["metrics"]["model_calls"] > 1
        ):
            raise ValueError(f"Unexpected second-family configuration {key}")
        order.append([model, kit, seed])
    if order != block["order"]:
        raise ValueError("Second-family trials are out of order")


def observation(row, meta, tasks, folder):
    c = row["configuration"]
    info = study.session(row, tasks["signal"])
    step = study.at(row, 1)
    info.update(input_sha256=None, prompt_sha256=None)
    if not step:
        return info
    if step["attempts"] != 1 or step["artifact"] != "steps/01/attempt-1":
        raise ValueError("Unexpected second-family attempt")
    attempt = folder / info["id"] / step["artifact"]
    call, info["input_sha256"], info["prompt_sha256"] = study.check_batch_input(
        attempt, meta, c, info["seed"]
    )
    expected = (
        "--offline --no-display-prompt --no-conversation --no-warmup --no-context-shift "
        f"-ngl 0 --threads 4 -m .cache/{WEIGHTS[c['model']]['filename']} -c 8192 -n 1400 "
        f"-s {info['seed']} --temp 0.45 -f prompt --grammar-file matterbench/guides/{c['workflow']}.gbnf"
    )
    if call["args"] != expected or call["model"] != c["model_config"]["model"]:
        raise ValueError("Recorded inference options differ from the schedule")
    return info


def analyze(rows):
    expected = Counter((model, kit, s) for model in MODELS for kit in KITS for s in SEEDS)
    if (
        Counter((r["model"], r["workflow"], r["seed"]) for r in rows) != expected
        or len({r["id"] for r in rows}) != 40
    ):
        raise ValueError("Missing or repeated second-family assignment")
    if len({r["input_sha256"] for r in rows if r["turns"]}) > 1:
        raise ValueError("Second-family user requests differ")
    for kit in KITS:
        if len({r["prompt_sha256"] for r in rows if r["turns"] and r["workflow"] == kit}) > 1:
            raise ValueError("System prompt changed between models or seeds")
    results = {}
    sessions = sorted(rows, key=lambda s: (s["model"], s["workflow"], s["seed"]))
    for model in MODELS:
        groups = {
            kit: [s for s in sessions if s["model"] == model and s["workflow"] == kit] for kit in KITS
        }
        results[model] = study.paired(groups["edits"], groups["assembly"])
        for kit, items in groups.items():
            d = study.describe(items)
            seen = [s["input_tokens"] for s in items if s["input_tokens"] is not None]
            d.update(
                wilson95=wilson(d["complete_auto"], d["n"]),
                median_input=statistics.median(seen) if len(seen) == d["n"] else None,
                known_input_counts=len(seen),
                known_output_counts=sum(s["output_tokens"] is not None for s in items),
            )
            results[model][kit] = d
    rev, sha, _ = RUNNERS["family"]
    return {
        "schema": 1,
        "id": CONDITION,
        "revision": rev,
        "runner_sha256": sha,
        "protocol_sha256": PROTOCOL,
        "design_sha256": DESIGN,
        "models": MODELS,
        "kits": KITS,
        "context": 8192,
        "sessions": sessions,
        "signal": results,
        "change_difference_pp": round(
            results["smollm2-1.7b"]["difference_pp"] - results["qwen-1.5b"]["difference_pp"], 2
        ),
    }


def calculate(experiments, records, tasks, folder):
    marked = [r for r in records if r["configuration"].get("variant") == CONDITION]
    by_id = {r["id"]: r for r in marked}
    observations = []
    for block in plan_data():
        meta = experiments[block["plan"] + "-001"]
        verify_block(block, meta, by_id, tasks)
        observations.extend(observation(by_id[key], meta, tasks, folder) for key in meta["runs"])
    if len(by_id) != len(marked) or set(by_id) != {r["id"] for r in observations}:
        raise ValueError("Added or duplicated second-family data")
    return analyze(observations)


def save_report(report, path):
    write(path / "results.json", report)
    write(path / "pairs.csv", study.csv_text([p for m in MODELS for p in report["signal"][m]["pairs"]]))
    write(
        path / "sessions.csv",
        study.csv_text(
            [{**{k: v for k, v in r.items() if k != "checks"}, **r["checks"]} for r in report["sessions"]]
        ),
    )
