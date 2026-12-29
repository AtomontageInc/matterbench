"""Reproduce the published field estimates from the verified archives and paired regrade."""

import argparse
import tempfile
from pathlib import Path
from matterbench import railway
from matterbench.bundles import open_example
from matterbench.core import archive_catalog, digest, read
from matterbench.study import plan_data, calculate, save_report


def regenerate():
    log = read("examples/transitions.json")
    runs, experiments = [], {}
    review = None
    for block in plan_data():
        name = block["plan"] + "-001"
        source = Path("examples") / (name + ".zip")
        if digest(source.read_bytes()) != log["archives"][name]:
            raise ValueError("Archive differs from transition evidence " + name)
        with tempfile.TemporaryDirectory() as tmp:
            directory = open_example(source, Path(tmp) / "evidence")
            meta = read(directory / "experiment.json")
            experiments[name] = meta
            runs.extend(read(directory / rid / "result.json") for rid in meta["runs"])
            if name == railway.experiment_id():
                review = railway.from_release(directory, runs, log["archives"])
    report = calculate(experiments, runs, archive_catalog(), log["transitions"])
    if review is None:
        raise ValueError("Missing railway review")
    return railway.annotate(report, review), review


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="A new or empty results directory")
    args = parser.parse_args()
    if args.out.is_symlink() or args.out.exists() and any(args.out.iterdir()):
        parser.error("Choose a new directory")
    report, review = regenerate()
    save_report(report, args.out)
    railway.save_review(args.out, review)
    print(report["totals"])
    print(
        "Railway descents among 15 sessions ·",
        review["recorded"],
        "original ·",
        review["rechecked"],
        "after review. See railway-review.json.",
    )
