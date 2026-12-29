"""Allocate the paired coordinate-guide follow-up, or print the four scheduled commands."""

import argparse
import json
import shutil
import sys
from pathlib import Path

from matterbench.cli import historical_parser as parser
from matterbench.core import read
from matterbench.offline import checked_weights
from matterbench.plan import allocate, plan
from matterbench.publish import report
from matterbench.runner import execute

# Balance task position across the session. Each plan uses its own seeded job shuffle.
BLOCKS = (("signal", 831), ("village", 851), ("village", 856), ("signal", 836))


def designs():
    for task, seed in BLOCKS:
        yield plan(
            parser().parse_args(
                f"compare --task {task} --environment threejs --model qwen3-4b "
                f"--workflow assembly --track controlled --variant axes-v1 --documentation base,axes "
                f"--seed {seed} --trials 5 --max-time 600".split()
            )
        )


def summary(p):
    return {
        "plan": p["plan_id"],
        "trials": len(p["jobs"]),
        "command": p["command"],
        "order": [[j["task"], j["sample_seed"], j["documentation_variant"]] for j in p["jobs"]],
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--execute", action="store_true")
    cli.add_argument("--json", action="store_true")
    args = cli.parse_args()
    planned = list(designs())
    if not args.execute:
        print(
            json.dumps([summary(p) for p in planned], indent=2)
            if args.json
            else "\n".join(p["command"] for p in planned)
        )
        return
    if not shutil.which("llama-completion"):
        sys.exit("Install llama-completion for the pinned offline model.")
    checked_weights(planned[0]["jobs"][0])
    for n, p in enumerate(planned, 1):
        if shutil.disk_usage(".").free < 1_500_000_000:
            sys.exit("Low storage. Keep the existing allocations.")
        prior = sorted(Path("runs").glob(p["plan_id"] + "-*"))
        if len(prior) > 1:
            sys.exit("Several allocations found. Use an empty checkout for a new replication.")
        root = prior[0] if prior else allocate(p)
        if read(root / "manifest.json")["host"]["runner_sha256"] != p["host"]["runner_sha256"]:
            sys.exit("Restore the original sampling code before resuming.")
        print(f"Block {n}/4 · {root.name} · {p['command']}", flush=True)
        rs = execute(root)
        print(report(root), len(rs), "recorded", flush=True)


if __name__ == "__main__":
    main()
