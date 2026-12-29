"""Rebuild one follow-up from the released archives with no model or browser needed."""

import argparse
from pathlib import Path
import tempfile

from matterbench.bundles import open_example
from matterbench.core import archive_catalog, digest, read


def regenerate(study):
    sealed = read("examples/transitions.json")["archives"]
    experiments, runs = {}, []
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for block in study.plan_data():
            name = block["plan"] + "-001"
            path = Path("examples") / (name + ".zip")
            if digest(path.read_bytes()) != sealed[name]:
                raise ValueError(f"Archive differs from released evidence {name}")
            bundle = open_example(path, folder / name)
            meta = read(bundle / "experiment.json")
            experiments[name] = meta
            for key in meta["runs"]:
                runs.append(read(bundle / key / "result.json"))
                (bundle / key).rename(folder / key)
        return study.calculate(experiments, runs, archive_catalog(), folder)


def rebuild(study, description):
    cli = argparse.ArgumentParser(description=description)
    cli.add_argument("--out", type=Path, required=True, help="A new or empty results directory")
    args = cli.parse_args()
    if args.out.is_symlink() or args.out.exists() and any(args.out.iterdir()):
        cli.error("Choose a new directory")
    report = regenerate(study)
    study.save_report(report, args.out)
    return report
