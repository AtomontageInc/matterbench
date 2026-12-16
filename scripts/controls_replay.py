"""Replay nine fixed reviewed JavaScript programs in the offline worker. No other sources accepted."""

import argparse
from collections import Counter
import json
from pathlib import Path
import random
import tempfile
import time

from matterbench.adapters import IMAGE, practical
from matterbench.budget import Clock
from matterbench.bundles import open_example
from matterbench.core import command, digest, provenance, read, write
from matterbench.runner import fail


ARCHIVES = {
    "exp-6fe88aefa036-001": "851602a0dbe14d84315ace86bdbceb4003f36dc325c219e44b362befa5d966fe",
    "exp-2caecb3b10a1-001": "d780a3565d4f910cdcde4b7a5df8a93daba2da391eb74e1dd049f7d3b07a1f50",
}
LAYOUTS = ("core", "mapped", "namespace")


def sources():
    cases = {}
    for exp, checksum in ARCHIVES.items():
        path = Path("examples") / (exp + ".zip")
        if path.is_symlink() or path.stat().st_size > 1_000_000:
            raise ValueError("Unexpected archive")
        data = path.read_bytes()
        if digest(data) != checksum:
            raise ValueError("The reviewed archive has changed. No execution allowed.")
        with tempfile.TemporaryDirectory() as temp:
            copy = Path(temp) / path.name
            write(copy, data)
            folder = open_example(copy, Path(temp) / "bundle")
            for rid in read(folder / "experiment.json")["runs"]:
                r = read(folder / rid / "result.json")
                cfg = r["configuration"]
                if cfg["environment"] != "threejs":
                    continue
                js = (folder / rid / "main.js.txt").read_bytes()
                if cfg["track"] != "practical" or digest(js) != r["steps"][0]["source_sha256"]:
                    raise ValueError("Invalid source in reviewed archive")
                cases[rid] = (js.decode(), cfg)
    if len(cases) != 9:
        raise ValueError("Expected the nine reviewed files")
    return cases


def replay(out):
    image = command(["docker", "image", "inspect", "--format", "{{.Id}}", IMAGE])
    if not image:
        raise ValueError("Build and check the isolated worker first")
    cases = sources()
    out.mkdir(parents=True, exist_ok=False)
    order = [(rid, layout) for rid in cases for layout in LAYOUTS]
    random.Random(721).shuffle(order)
    results = []
    report = dict(
        seed=721,
        archives=ARCHIVES,
        worker_image_id=image,
        host=provenance(),
        order=order,
        results=results,
        scope="Supplemental replays on the same nine submitted files. No gameplay grading or new model calls.",
    )
    write(out / "replay.json", report)
    for i, (rid, layout) in enumerate(order, 1):
        js, c = cases[rid]
        folder = out / rid / layout
        start = time.monotonic()
        try:
            observation = practical(js, folder, Clock(60), controls=None if layout == "core" else layout)
        except Exception as error:
            observation = fail(error)
        if observation.get("probes"):
            raise ValueError("Unexpected score from an untrusted program")
        frames = {p.name: digest(p.read_bytes()) for p in sorted(folder.glob("*.png"))}
        row = {
            "run": rid,
            "layout": layout,
            "sample_seed": c["sample_seed"],
            "documentation": c.get("documentation_variant", "base"),
            "source_sha256": digest(js.encode()),
            "seconds": round(time.monotonic() - start, 4),
            "frames": frames,
            "observation": observation,
        }
        results.append(row)
        write(out / "replay.json", report)
        print(
            f"{i:02}/{len(order)} {rid} {layout}",
            observation.get("runtime"),
            observation.get("render"),
            flush=True,
        )
    by_layout = {
        layout: dict(
            attempts=sum(row["layout"] == layout for row in results),
            runtime=sum(
                row["observation"].get("runtime") is True for row in results if row["layout"] == layout
            ),
            render=sum(
                row["observation"].get("render") is True for row in results if row["layout"] == layout
            ),
            failures=dict(
                Counter(
                    row["observation"]["failure"]
                    for row in results
                    if row["layout"] == layout and row["observation"].get("failure")
                )
            ),
        )
        for layout in LAYOUTS
    }
    report["summary"] = by_layout
    write(out / "replay.json", report)
    print(json.dumps(by_layout, indent=2))
    return int(any(d["failures"] for d in by_layout.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out", type=Path, required=True, help="A new folder for the 27 observations and captures"
    )
    args = parser.parse_args()
    raise SystemExit(replay(args.out))
