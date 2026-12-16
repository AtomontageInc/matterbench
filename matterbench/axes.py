"""Verify the paired coordinate-guide follow-up and recompute spawn support from world files."""

from pathlib import Path

from . import study
from .core import digest, read, write
from .grading import wilson
from .plan import technical_guide
from .snapshot import RUNNERS

CONDITION = "axes-v1"
PROTOCOL = "36464bd48e2dcca6f9684ba19bc22ad3952cdfcc3289dcf28afbffab14540a30"
DESIGN = "bcab29933efd6ece6aad5b4a6de8419d730788b0f50e222a54296bbc7ef4ef5d"
TASKS = {"signal": range(831, 841), "village": range(851, 861)}
GUIDES = ("base", "axes")
JOINT = ("both", "base_only", "axes_only", "neither")


def plan_data():
    for path, sha in (("docs/axes-plan.json", DESIGN), ("docs/AXES_PROTOCOL.md", PROTOCOL)):
        if digest(Path(path).read_bytes()) != sha:
            raise ValueError(f"Changed coordinate guide study input {path}")
    return read("docs/axes-plan.json")


def verify_block(block, meta, runs, tasks):
    rev, sha, _ = RUNNERS["axes"]
    study.verify_allocation(block, meta, runs, tasks, rev, sha, CONDITION)
    observed = []
    for key in meta["runs"]:
        r = runs[key]
        c = r["configuration"]
        level = c["documentation_variant"]
        name, guide = technical_guide("threejs", "controlled", "assembly", level)
        if (
            c["model"] != "qwen3-4b"
            or c["model_config"]["max_output"] != 1400
            or c["workflow"] != "assembly"
            or c["environment"] != "threejs"
            or c["track"] != "controlled"
            or c["seconds"] != 600
            or name != c["guide_key"]
            or meta["instructions"][name] != guide
            or digest(guide) != c["documentation"]
            or len(r["steps"]) > 1
            or r["metrics"]["model_calls"] > 1
        ):
            raise ValueError(f"Unexpected coordinate study configuration {key}")
        observed.append([c["task"], c["sample_seed"], level])
    if observed != block["order"]:
        raise ValueError("Coordinate study allocations are out of order")


def floor_support(world):
    """Match the viewer's floor roles and the original walk probe's exact inequalities."""
    x, y, z = world["spawn"]
    tops = [
        p[2] + p[5] / 2
        for p in world["parts"]
        if p[11] == "floor" and abs(x - p[1]) <= p[4] / 2 and abs(z - p[3]) <= p[6] / 2
    ]
    # Retain subtraction order from browser.py, even at floating point boundaries.
    supported = any(
        p[11] == "floor"
        and abs(x - p[1]) <= p[4] / 2
        and abs(z - p[3]) <= p[6] / 2
        and abs(y - p[2] - p[5] / 2) < 0.05
        for p in world["parts"]
    )
    return {
        "support": "pass" if supported else "fail",
        "foot_y": y,
        "covering_floors": len(tops),
        "nearest_top_y": min(tops, key=lambda top: abs(top - y)) if tops else None,
    }


def observation(row, meta, tasks, folder):
    c = row["configuration"]
    info = study.session(row, tasks[c["task"]])
    step = study.at(row, 1)
    info.update(
        guide=c["documentation_variant"],
        support="unobserved",
        foot_y=None,
        covering_floors=None,
        nearest_top_y=None,
        input_sha256=None,
        prompt_sha256=None,
    )
    if not step:
        return info
    if step["attempts"] != 1 or step["artifact"] != "steps/01/attempt-1":
        raise ValueError("Unexpected coordinate study attempt")
    attempt = folder / info["id"] / step["artifact"]
    _, info["input_sha256"], info["prompt_sha256"] = study.check_batch_input(attempt, meta, c, info["seed"])
    execution = step["grade"]["execution"]
    if all(execution.get(k) is True for k in ("build", "runtime", "connection", "render")):
        scene = attempt / "world.json"
        if digest(scene.read_bytes()) != info["sha256"]:
            raise ValueError("World differs from the measured snapshot")
        info.update(floor_support(read(scene)))
    return info


def summary(items):
    result = study.describe(items)
    support = study.counts((x["support"] for x in items), study.STATES)
    tokens = [x["input_tokens"] for x in items if x["input_tokens"] is not None]
    result.update(
        support=support,
        wilson95=wilson(support["pass"], len(items)),
        input_tokens=sum(tokens) if tokens else None,
        measured_inputs=len(tokens),
    )
    return result


def compare(items, seeds):
    slots = {(r["seed"], r["guide"]): r for r in items}
    if len(slots) != len(items) or set(slots) != {(s, g) for s in seeds for g in GUIDES}:
        raise ValueError("Missing or repeated guide assignment")
    pairs = []
    for seed in seeds:
        base, axes = (slots[seed, g] for g in GUIDES)
        if base["turns"] and axes["turns"] and base["input_sha256"] != axes["input_sha256"]:
            raise ValueError("Unmatched task requests")
        a, b = base["support"] == "pass", axes["support"] == "pass"
        joint = "both" if a and b else "base_only" if a else "axes_only" if b else "neither"
        pairs.append(
            {
                "task": base["task"],
                "seed": seed,
                "base": base["id"],
                "axes": axes["id"],
                "base_support": base["support"],
                "axes_support": axes["support"],
                "joint": joint,
            }
        )
    freq = study.counts((p["joint"] for p in pairs), JOINT)
    return {
        **{g: summary([slots[s, g] for s in seeds]) for g in GUIDES},
        "pairs": pairs,
        "joint": freq,
        "difference_pp": round(100 * (freq["axes_only"] - freq["base_only"]) / len(pairs), 2),
    }


def calculate(experiments, records, tasks, folder):
    marked = [r for r in records if r["configuration"].get("variant") == CONDITION]
    by_id = {r["id"]: r for r in marked}
    observations = []
    for block in plan_data():
        meta = experiments[block["plan"] + "-001"]
        verify_block(block, meta, by_id, tasks)
        observations.extend(observation(by_id[key], meta, tasks, folder) for key in meta["runs"])
    if (
        len(observations) != len(marked)
        or {o["id"] for o in observations} != set(by_id)
        or {o["task"] for o in observations} != set(TASKS)
    ):
        raise ValueError("Unexpected coordinate study allocation")
    rev, sha, _ = RUNNERS["axes"]
    variant = read("matterbench/guides/variants.json")["axes"]
    return {
        "schema": 1,
        "id": CONDITION,
        "added_guidance": variant["replacement"].removeprefix(variant["find"]).strip(),
        "revision": rev,
        "runner_sha256": sha,
        "protocol_sha256": PROTOCOL,
        "design_sha256": DESIGN,
        "model": "qwen3-4b",
        "tasks": {k: compare([r for r in observations if r["task"] == k], v) for k, v in TASKS.items()},
        "sessions": sorted(observations, key=lambda r: (r["task"], r["seed"], r["guide"] != "base")),
    }


def save_report(report, path):
    write(path / "results.json", report)
    write(path / "pairs.csv", study.csv_text([p for t in report["tasks"].values() for p in t["pairs"]]))
    write(
        path / "sessions.csv",
        study.csv_text(
            [
                {
                    **{k: v for k, v in r.items() if k != "checks"},
                    **{k: r["checks"].get(k) for k in ("walk", "spin", "switch", "interiors")},
                }
                for r in report["sessions"]
            ]
        ),
    )
