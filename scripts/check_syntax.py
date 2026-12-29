"""Recheck archived model submissions in the isolated parsers without executing their programs."""

import argparse
import csv
import json
import re
import tempfile
from pathlib import Path

from matterbench.adapters import IMAGE, SYNTAX_IMAGE, isolated_parse
from matterbench.budget import Clock
from matterbench.bundles import open_example
from matterbench.core import command, digest, read, write
from matterbench.offline import strip_wrapping


def release_sources(folder):
    """Resolve the complete practical model cohort without relying on fixed experiment IDs."""
    manifest = {}
    for line in (folder / "SHA256SUMS").read_text(encoding="ascii").splitlines():
        match = re.fullmatch(r"([0-9a-f]{64})  (exp-[0-9a-f]{12}-[0-9]{3})\.zip", line)
        if not match or match[2] in manifest:
            raise ValueError("Invalid archive checksum list")
        manifest[match[2]] = match[1]
    wanted = {}
    with (folder / "trials.csv").open(newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            if row["track"] != "practical" or row["kind"] != "model":
                continue
            name, key = row["experiment"], row["run"]
            if name not in manifest or key in wanted or not key.startswith(name + "-"):
                raise ValueError("Malformed practical model allocation")
            wanted[key] = row
    if not wanted:
        raise ValueError("No practical model trials in this release")
    paths = []
    for name in sorted({row["experiment"] for row in wanted.values()}):
        path = folder / (name + ".zip")
        if path.is_symlink() or not path.is_file() or digest(path.read_bytes()) != manifest[name]:
            raise ValueError(f"Missing or changed archive {name}. Run scripts/fetch_examples.py")
        paths.append(path)
    return paths, wanted


def verify_rows(rows, reports):
    observed = set()
    for group in reports:
        for item in group["results"]:
            key = item["run"]
            if key not in rows or key in observed or rows[key]["experiment"] != group["experiment"]:
                raise ValueError("Missing or repeated source assignment")
            row = rows[key]
            if item["state"] == "match" and (
                str(item["syntax"]) != row["syntax"]
                or item["compiler"] != row["compiler"]
                or item["source_sha256"] != row["last_step_source_sha256"]
                or item["target"] != row["environment"]
                or str(item["seed"]) != row["seed"]
            ):
                raise ValueError(f"Source recheck disagrees with trials.csv for {key}")
            observed.add(key)
    if observed != set(rows):
        raise ValueError("Missing practical model trial")


def check(archive, *, parser_only=False):
    tag = SYNTAX_IMAGE if parser_only else IMAGE
    image = command(["docker", "image", "inspect", "--format", "{{.Id}}", tag])
    if not image:
        raise ValueError("Build the trusted offline worker image first")
    results = []
    with tempfile.TemporaryDirectory() as td:
        folder = open_example(archive, Path(td) / "bundle")
        meta = read(folder / "experiment.json")
        for run in meta["runs"]:
            trial = folder / run
            result = read(trial / "result.json")
            config = result["configuration"]
            execution = result["grade"]["execution"]
            entry = dict(run=run, seed=config["sample_seed"], target=config["environment"])
            results.append(entry)
            if config["track"] != "practical" or len(result["steps"]) != 1 or "syntax" not in execution:
                entry["state"] = "unavailable"
                continue
            language, source = {
                "threejs": ("javascript", "main.js.txt"),
                "virtualmatter": ("lua", "World.lua.txt"),
            }[config["environment"]]
            step = result["steps"][0]
            filename = trial / source
            if (
                result["source"] != source
                or not filename.is_file()
                or filename.stat().st_size > 1_500_000
                or digest(filename.read_bytes()) != step["source_sha256"]
            ):
                entry["state"] = "source missing or changed"
                continue
            raw = filename.read_bytes().decode("utf-8")
            evidence = trial / step["artifact"]
            entry.update(language=language, source_sha256=step["source_sha256"])
            if config["model_config"]["provider"] == "llama.cpp":
                request, response = read(evidence / "calls.json")
                entry["generation_seconds"] = response["seconds"]
                system = meta["instructions"][config.get("guide_key", config["environment"])]
                prompt = (evidence / "input.txt").read_text()
                expected = f"<|im_start|>system\n{system}<|im_end|>\n<|im_start|>user\n{prompt}<|im_end|>\n<|im_start|>assistant\n"
                entry["call_matches"] = (
                    digest(system) == config["documentation"]
                    and request["prompt"] == expected
                    and request["seed"] == config["sample_seed"]
                    and raw == strip_wrapping((evidence / "response.txt").read_text())
                )
            parsed = isolated_parse(raw, language, Clock(30), parser_only=parser_only)
            entry.update(parsed)
            entry["state"] = (
                "match"
                if (
                    parsed["syntax"] is execution["syntax"]
                    and parsed["compiler"] == execution["compiler"]
                    and entry.get("call_matches", True)
                )
                else "changed"
            )
    return dict(
        experiment=meta["id"],
        archive_sha256=digest(archive.read_bytes()),
        worker_image_id=image,
        original_worker_image_id=meta["host"].get("worker_image_id"),
        results=results,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, nargs="*")
    parser.add_argument(
        "--release",
        action="store_true",
        help="Check all practical model submissions and compare trials.csv",
    )
    parser.add_argument("--log", type=Path)
    parser.add_argument(
        "--parser-only", action="store_true", help="Use the local image built from Dockerfile.syntax"
    )
    options = parser.parse_args()
    if options.release == bool(options.archive):
        parser.error("Choose --release or supply one or more ZIP paths")
    if options.log and options.log.exists():
        raise SystemExit("Use a new log path")
    archives, rows = release_sources(Path("examples")) if options.release else (options.archive, None)
    report = [check(path, parser_only=options.parser_only) for path in archives]
    if rows is not None:
        verify_rows(rows, report)
    if options.log:
        if options.log.exists():
            raise SystemExit("Use a new log path")
        write(options.log, report)
    print(json.dumps(report, indent=2))
    raise SystemExit(int(any(e["state"] != "match" for group in report for e in group["results"])))
