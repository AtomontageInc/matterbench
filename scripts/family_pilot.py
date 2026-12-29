"""Display or run a fixed, equal-context beacon comparison across two model families."""

import argparse
import json
from pathlib import Path
import shutil
import sys

from matterbench.cli import historical_parser as parser
from matterbench.core import read
from matterbench.offline import checked_weights
from matterbench.plan import allocate, plan
from matterbench.publish import report
from matterbench.runner import execute

MODELS = ("qwen-1.5b", "smollm2-1.7b")
BLOCKS = (("edits", 901), ("assembly", 901), ("assembly", 906), ("edits", 906))


def designs():
    for kit, seed in BLOCKS:
        command = (
            f"compare --task signal --environment threejs --model {','.join(MODELS)} "
            f"--workflow {kit} --track controlled --variant family-v1 --seed {seed} "
            "--trials 5 --max-time 600 --local-context 8192"
        )
        if kit == "edits":
            command += " --documentation no-example"
        yield plan(parser().parse_args(command.split()))


def summary(spec):
    return {
        "plan": spec["plan_id"],
        "command": spec["command"],
        "trials": len(spec["jobs"]),
        "order": [[j["model"], j["workflow"], j["sample_seed"]] for j in spec["jobs"]],
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--execute", action="store_true")
    cli.add_argument("--json", action="store_true")
    args = cli.parse_args()
    specs = list(designs())
    schedule = [summary(p) for p in specs]
    if not args.execute:
        print(json.dumps(schedule, indent=2) if args.json else "\n".join(p["command"] for p in specs))
        return
    if not shutil.which("llama-completion"):
        sys.exit("Install llama-completion for the pinned local models.")
    for alias in MODELS:
        checked_weights(next(j for j in specs[0]["jobs"] if j["model"] == alias))
    for index, spec in enumerate(specs, 1):
        if shutil.disk_usage(".").free < 1_500_000_000:
            sys.exit("Low storage. Resume with the existing study files.")
        earlier = sorted(Path("runs").glob(spec["plan_id"] + "-*"))
        if len(earlier) > 1:
            sys.exit("Several allocations found. Use an empty checkout for a new replication.")
        root = earlier[0] if earlier else allocate(spec)
        if read(root / "manifest.json")["host"]["runner_sha256"] != spec["host"]["runner_sha256"]:
            sys.exit("Restore the original sampling code before resuming.")
        print(f"Block {index}/4 · {root.name} · {spec['command']}", flush=True)
        rs = execute(root)
        print(report(root), len(rs), "recorded", flush=True)


if __name__ == "__main__":
    main()
