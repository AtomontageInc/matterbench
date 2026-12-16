"""Choose label-hidden teaching examples without using grades to pick winners."""

from collections import defaultdict
from itertools import combinations

from .core import ident, digest, requirements, write

VIEWS = ("overview", "ground")
MODEL = {"model", "model_config"}
GUIDE = {"guide_key", "documentation", "documentation_variant"}


def eligible(row, task):
    c = row["configuration"]
    if (
        row["kind"] != "model"
        or c["environment"] != "threejs"
        or c["track"] != "controlled"
        or row["source"] != "world.json"
        or not all(v in row["captures"] for v in VIEWS)
        or len(row["steps"]) != len(task["turns"])
        or c["task_sha256"] != digest(task)
    ):
        return False
    grade = row["grade"]
    if not all(grade["execution"].get(k) is True for k in ("build", "runtime", "connection", "render")):
        return False
    auto = {r["id"] for r in requirements(task) if r["probe"] != "review"}
    observed = {r["id"] for r in grade["checks"] if r["status"] in ("pass", "fail")}
    return bool(auto) and observed == auto


def axis(left, right):
    changed = {k for k in (left.keys() | right.keys()) - {"run"} if left.get(k) != right.get(k)}
    if "model" in changed and changed <= MODEL:
        return "model"
    if "documentation" in changed and changed <= GUIDE:
        return "guide"
    return None


def pairs(experiments, rows, folder):
    groups = defaultdict(list)
    images = {}
    for r in rows:
        c = r["configuration"]
        exp = r["experiment"]
        task = experiments[exp]["tasks"][c["task"]]
        seed = c.get("sample_seed")
        if type(seed) is not int or not eligible(r, task):
            continue
        groups[exp, c["task"], seed].append(r)
        root = folder / ident(r["id"])
        images[r["id"]] = [digest((root / (v + ".png")).read_bytes()) for v in VIEWS]

    selected = []
    for (exp, task, seed), group in sorted(groups.items()):
        for a, b in combinations(sorted(group, key=lambda x: x["id"]), 2):
            kind = axis(a["configuration"], b["configuration"])
            left, right = a["id"], b["id"]
            if not kind or images[left] == images[right]:
                continue
            selected.append(
                {
                    "experiment": exp,
                    "task": task,
                    "seed": seed,
                    "contrast": kind,
                    "ids": [left, right],
                }
            )
    return selected


def publish(path, data):
    matched = pairs(data["experiments"], data["runs"], path / "data")
    if matched:
        data["visual_pairs"] = matched
        write(path / "visual-pairs.json", matched)
