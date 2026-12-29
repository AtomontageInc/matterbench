"""Print or execute the fixed launch design. No cloud model, platform login or hosted editor."""

import argparse
import json
import random
import shlex
import shutil
import sys
from pathlib import Path
from matterbench.cli import historical_parser as parser
from matterbench.core import read
from matterbench.plan import allocate, plan
from matterbench.publish import report
from matterbench.runner import execute

MODELS = "qwen-local,qwen-1.5b,qwen3-4b"
LABEL = "field-v1"


def design():
    blocks = []
    for seed in (711, 716):
        for workflow in ("edits", "assembly"):
            option = " --documentation no-example" if workflow == "edits" else ""
            blocks.append(f"--task signal --workflow {workflow} --trials 5 --seed {seed}{option}")
    for task in ("lighthouse", "village", "railway", "treasure"):
        blocks.append(f"--task {task} --workflow assembly --trials 5 --seed 731")
    for seed in range(751, 756):
        blocks.append(f"--task evolving --workflow assembly --trials 1 --seed {seed}")
    blocks = [
        f"compare --environment threejs --models {MODELS} --variant {LABEL} {options} --max-time {5400 if 'evolving' in options else 600}"
        for options in blocks
    ]
    blocks.append(
        f"compare --environments virtualmatter,threejs --model qwen3-4b --variant {LABEL} --task signal --track practical --workflow direct --vm-source-only --trials 5 --seed 771 --max-time 600"
    )
    random.Random(112358).shuffle(blocks)
    return blocks


def plans():
    return [plan(parser().parse_args(shlex.split(cmd))) for cmd in design()]


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument(
        "--json", action="store_true", help="Include plan IDs with the installed SDK versions"
    )
    args.add_argument(
        "--execute",
        action="store_true",
        help="Run all blocks once in this checkout, using the offline worker",
    )
    options = args.parse_args()
    if not options.execute and not options.json:
        for cmd in design():
            print("matterbench " + cmd)
        return
    specs = plans()
    if options.json:
        print(
            json.dumps(
                [{"plan": p["plan_id"], "trials": len(p["jobs"]), "command": p["command"]} for p in specs],
                indent=2,
            )
        )
    if not options.execute:
        return
    if not shutil.which("llama-completion") or not all(
        p["host"].get("worker_image_id") for p in specs if p["jobs"][0]["track"] == "practical"
    ):
        sys.exit(
            "Install llama-completion and build the offline Docker worker before collecting this matrix."
        )
    from matterbench.offline import checked_weights

    for model in MODELS.split(","):
        checked_weights({"model": model, "model_config": read("models.json")[model]})
    for i, p in enumerate(specs, 1):
        if shutil.disk_usage(".").free < 1_500_000_000:
            sys.exit("Stopping before the next block due to limited disk space. Keep existing allocations.")
        prior = sorted(Path("runs").glob(p["plan_id"] + "-*"))
        if len(prior) > 1:
            sys.exit("Several allocations exist for one block. Use a fresh checkout for a new replication.")
        root = prior[0] if prior else allocate(p)
        print(f"Block {i}/{len(specs)} · {root.name} · {p['command']}", flush=True)
        if prior and read(root / "manifest.json")["host"]["runner_sha256"] != p["host"]["runner_sha256"]:
            sys.exit("The recorded runner differs. Restore the original checkout before resuming.")
        rs = execute(root)
        print(report(root), len(rs), "recorded", flush=True)


if __name__ == "__main__":
    main()
