"""Replay the 60 saved field beacons. Change only the starting surface on unsupported builds."""

import argparse
import tempfile
from pathlib import Path

from matterbench import floor_replay as floor
from matterbench import study
from matterbench.budget import Clock
from matterbench.bundles import open_example
from matterbench.core import archive_catalog, digest, encode, read, write
from matterbench.grading import grade
from matterbench.runner import evaluate_attempt


def probe(world, task, folder):
    config = {"task": "signal", "environment": "threejs", "track": "controlled"}
    observation = evaluate_attempt(folder, config, 1, encode(world), Clock(60), None)
    if observation.get("failure") in ("timeout", "infrastructure_error"):
        raise RuntimeError(
            f"Browser recheck interrupted in {folder.name}. Inspect the local browser setup."
        )
    result = grade(task, 1, observation)
    checks = {k: study.state(result, k) for k in floor.CHECKS}
    if floor.outcome(checks) == "unobserved":
        return None
    positions = {t["action"]: t["pos"] for t in observation["trace"] if t["action"] in ("spawn", "ww")}
    return {
        "checks": checks,
        "browser": observation["telemetry"]["browser"],
        "spawn": positions["spawn"],
        "forward": positions["ww"],
        "evidence": {t["id"]: t["evidence"] for t in result["checks"]},
    }


def measure(row, task, directory, out):
    info, original, adjusted = floor.describe(row, directory)
    baseline = diagnostic = None
    frames, unchanged = {}, []
    replayed = info["recorded"]
    if original is not None:
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            baseline = probe(original, task, temp / "baseline")
            if not baseline or baseline["checks"] != info["recorded"]:
                raise ValueError(
                    f"{info['run']} baseline could not be replicated. Inspect it before comparing."
                )
            diagnostic = baseline
            if info["amended_sha256"]:
                diagnostic = probe(adjusted, task, temp / "diagnostic")
                replayed = diagnostic["checks"] if diagnostic else dict.fromkeys(floor.CHECKS, "unobserved")
                for view in floor.VIEWS:
                    frame = temp / "diagnostic/screenshots" / (view + ".png")
                    prior = directory / info["run"] / (view + ".png")
                    if frame.is_file():
                        img = frame.read_bytes()
                        frames[view] = digest(img)
                        if prior.is_file() and prior.read_bytes() == img:
                            unchanged.append(view)
                        else:
                            write(out / "frames" / (frames[view] + ".png"), img)
    return {
        **info,
        "baseline": baseline,
        "diagnostic": diagnostic,
        "frames": frames,
        "unchanged_views": unchanged,
        "replayed": replayed,
    }


def run(out):
    files = floor.inputs()
    tasks = archive_catalog()
    summary = []
    archives = {}
    for block in floor.blocks():
        name = block["plan"] + "-001"
        archive = Path("examples") / (name + ".zip")
        archives[name] = digest(archive.read_bytes())
        with tempfile.TemporaryDirectory() as td:
            directory = open_example(archive, Path(td) / "evidence")
            meta = read(directory / "experiment.json")
            records = {rid: read(directory / rid / "result.json") for rid in meta["runs"]}
            study.verify_block(block, meta, records, tasks)
            for rid in meta["runs"]:
                row = study.session(records[rid], tasks["signal"])
                result = measure(row, tasks["signal"], directory, out)
                summary.append(result)
                print(
                    f"{len(summary):02d}/60",
                    rid,
                    result["placement"],
                    floor.comparison(result["recorded"], result["replayed"]),
                    flush=True,
                )
    if files != floor.inputs():
        raise ValueError("The audit inputs changed during the run")
    report = {
        "scope": "Post hoc diagnostic. A 3 m square starting floor supplied by the evaluator is excluded from all model grades.",
        "inputs": files,
        "archives": archives,
        "groups": floor.summarize(summary),
        "cases": summary,
    }
    write(out / "report.json", report)
    write(out / "measurements.csv", floor.measurements(summary))
    return report


def conclusions(report):
    """No exact PNG, renderer, or evidence string comparisons across hardware."""
    rows = {}
    for r in report["cases"]:
        key = r["run"]
        if key in rows:
            raise ValueError("Repeated trial")
        rows[key] = {
            **{
                k: r[k]
                for k in (
                    "seed",
                    "model",
                    "workflow",
                    "sha256",
                    "placement",
                    "amended_sha256",
                    "recorded",
                    "replayed",
                )
            },
            **{
                phase: {k: r[phase][k] for k in ("spawn", "forward")} if r[phase] else None
                for phase in ("baseline", "diagnostic")
            },
        }
    return {"archives": report["archives"], "groups": report["groups"], "cases": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path, help="A new or empty directory")
    parser.add_argument(
        "--compare-release", action="store_true", help="Check decisions and movement against the release"
    )
    args = parser.parse_args()
    if args.out.is_symlink() or args.out.exists() and any(args.out.iterdir()):
        parser.error("Choose an empty directory")
    result = run(args.out)
    if args.compare_release:
        if conclusions(result) != conclusions(read(floor.LOCATION / "report.json")):
            raise SystemExit("Starting floor replay differs from release")
        print("All decisions and positions match.")
