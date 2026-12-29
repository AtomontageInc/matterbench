"""Allocate the practical farm source pilot. No live editor or hosted model."""

import argparse
import shutil
import sys
from pathlib import Path
from matterbench.cli import historical_parser as parser
from matterbench.core import read
from matterbench.plan import plan, allocate
from matterbench.publish import report
from matterbench.runner import execute
from matterbench.offline import checked_weights

COMMAND = (
    "compare --task farm --environments virtualmatter,threejs --model qwen3-4b-long "
    "--workflow direct --track practical --variant farm-source-touch-v2 --vm-source-only "
    "--trials 5 --seed 811 --max-time 2100"
)


def design():
    return plan(parser().parse_args(COMMAND.split()))


def summary(spec):
    return {
        "command": spec["command"],
        "plan": spec["plan_id"],
        "trials": len(spec["jobs"]),
        "task_sha256": spec["jobs"][0]["task_sha256"],
        "order": [[j["environment"], j["sample_seed"]] for j in spec["jobs"]],
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--execute", action="store_true")
    args = cli.parse_args()
    p = design()
    if not args.execute:
        import json

        print(json.dumps(summary(p), indent=2))
        return
    if not p["host"].get("worker_image_id") or not shutil.which("llama-completion"):
        sys.exit("Install llama-completion and build the offline worker")
    checked_weights(p["jobs"][0])
    if shutil.disk_usage(".").free < 1_500_000_000:
        sys.exit("Insufficient local storage")
    existing = sorted(Path("runs").glob(p["plan_id"] + "-*"))
    if existing:
        sys.exit(
            "An allocation exists. Use matterbench resume <experiment-id> to keep its original attempts."
        )
    if read("tasks/farm.json") != p["tasks"]["farm"]:
        sys.exit("Farm task changed before launch")
    print(p["command"], flush=True)
    root = allocate(p)
    results = execute(root)
    print(report(root), len(results), "recorded")


if __name__ == "__main__":
    main()
