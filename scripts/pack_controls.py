"""Recreate the data-only control set. Optionally re-render the boundary examples."""

import argparse
import gzip
import tempfile
from pathlib import Path
from probe_controls import definitions, scene
from matterbench.browser import inspect
from matterbench.core import digest, encode, read, write


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--capture", action="store_true", help="Refresh browser frames and check their hashes"
    )
    options = parser.parse_args()
    source = read("docs/probe-controls.json")
    root = Path("docs/probe-worlds")
    worlds = {}
    for case, record in zip(definitions(), source["records"], strict=True):
        task, key, _, kind, expected = case
        step, w = scene(task, key)
        if (task, key, kind, expected, digest(w)) != (
            record["task"],
            record["variant"],
            record["kind"],
            record["expected"],
            record["world_sha256"],
        ):
            raise ValueError(f"Case differs from control record {task}/{key}")
        name = f"{task}-{key}"
        worlds[name] = w
        if options.capture and kind == "boundary":
            with tempfile.TemporaryDirectory() as tmp:
                o = inspect(w, Path(tmp), task, step)
                raw = (Path(tmp) / "overview.png").read_bytes()
                if (
                    digest(raw) != record["overview_sha256"]
                    or {k: v["status"] for k, v in o["probes"].items()} != record["observed"]
                ):
                    raise ValueError(f"Frame or check differs for {name}")
                write(root / f"{name}.png", raw)
                print(name, "verified")
    write(root / "cases.json.gz", gzip.compress(encode(worlds).encode(), mtime=0))
    print(len(worlds), "bounded worlds")


if __name__ == "__main__":
    main()
