"""Recount the Signal Rock toolkit comparison using only checks.csv and Python's standard library."""

import argparse
import csv
from collections import Counter
from itertools import product
from pathlib import Path


STUDIES = {
    "field": ("field-v1", ("qwen-local", "qwen-1.5b", "qwen3-4b"), range(711, 721)),
    "family": ("family-v1", ("qwen-1.5b", "smollm2-1.7b"), range(901, 911)),
}
KITS = {"edits": "no-example", "assembly": "base"}
ACTIONS = ("walk", "spin", "switch")


def count(rows, study):
    variant, models, seeds = STUDIES[study]
    expected = set(product(models, KITS, seeds))
    evidence = {cell: {} for cell in expected}
    ids = {}
    for r in rows:
        if r["variant"] != variant or r["task"] != "signal" or r["track"] != "controlled":
            continue
        model, kit, seed = cell = r["model"], r["workflow"], int(r["seed"])
        action, status = r["check"], r["observation"]
        if (
            cell not in evidence
            or r["guide"] != KITS[kit]
            or r["kind"] != "model"
            or r["environment"] != "threejs"
            or r["version"] != "1.0.0"
            or r["turn"] != "1"
            or action not in ACTIONS
            or action in evidence[cell]
            or status not in ("pass", "fail", "unobserved")
            or (status != "unobserved" and (r["recorded"] != "True" or r["recorded_status"] != status))
            or not r["run"]
            or ids.setdefault(cell, r["run"]) != r["run"]
        ):
            raise ValueError(f"Unexpected or duplicate entry for {cell}, {action}")
        evidence[cell][action] = status

    if len(set(ids.values())) != len(expected) or any(len(d) != 3 for d in evidence.values()):
        raise ValueError(f"Expected {len(expected)} distinct {study} trials with three rows per trial")

    result = {}
    for model in models:
        grouped = {}
        passed = {}
        for kit in KITS:
            trials = {seed: evidence[model, kit, seed] for seed in seeds}
            passed[kit] = {seed for seed, d in trials.items() if all(v == "pass" for v in d.values())}
            grouped[kit] = {
                "n": len(trials),
                "complete_auto": len(passed[kit]),
                "criteria": {k: Counter(d[k] for d in trials.values()) for k in ACTIONS},
            }
        a, b = passed["edits"], passed["assembly"]
        result[model] = dict(
            **grouped,
            both=len(a & b),
            edits_only=len(a - b),
            assembly_only=len(b - a),
            neither=len(set(seeds) - (a | b)),
            difference_pp=100 * (len(b) - len(a)) / len(seeds),
        )
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checks", nargs="?", type=Path, default=Path("examples/checks.csv"))
    parser.add_argument("--study", choices=STUDIES, default="field")
    args = parser.parse_args()
    with args.checks.open(encoding="utf-8-sig", newline="") as f:
        results = count(csv.DictReader(f), args.study)
    for name, r in results.items():
        print(name)
        for kit in KITS:
            c = r[kit]
            counts = ", ".join(
                f"{k} {v['pass']}/{v['fail']}/{v['unobserved']}" for k, v in c["criteria"].items()
            )
            print(f"  {kit} {c['complete_auto']}/{c['n']} verified all three")
            print(f"    pass/fail/unobserved by action · {counts}")
        print(
            f"  Both {r['both']}, edits only {r['edits_only']}, assembly only {r['assembly_only']}, neither {r['neither']}"
        )
        print(f"  Assembly minus edits {r['difference_pp']:+g} percentage points")


if __name__ == "__main__":
    main()
