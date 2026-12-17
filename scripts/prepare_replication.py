"""Materialize a reviewed sampling runner with current Python dependencies, without running it."""

import argparse
import os
from pathlib import Path, PurePosixPath
import stat
import tempfile
from zipfile import ZipFile

from matterbench.core import digest, read, write
from matterbench.snapshot import RUNNERS, copy_runner


def prepare(study, out):
    if out.exists() or out.is_symlink():
        raise FileExistsError("Choose a new directory for the replication")
    inputs = read("docs/sampling-packages.json")[study]
    plan = f"docs/{study}-plan.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as scratch:
        temp = Path(scratch)
        package = temp / "input.zip"
        if not copy_runner(study, package):
            raise FileNotFoundError("The original sampling package is missing")
        root = temp / "runner"
        root.mkdir()
        with ZipFile(package) as archive:
            members = archive.infolist()
            if len(members) > 250 or sum(m.file_size for m in members) > 10_000_000:
                raise ValueError("Unexpected runner package size")
            for m in members:
                name = PurePosixPath(m.filename)
                if (
                    not name.parts
                    or name.is_absolute()
                    or ".." in name.parts
                    or "\\" in m.filename
                    or ".git" in name.parts
                    or stat.S_ISLNK(m.external_attr >> 16)
                ):
                    raise ValueError("Unexpected runner member")
                if m.is_dir():
                    continue
                target = root.joinpath(*name.parts)
                target.parent.mkdir(parents=True, exist_ok=True)
                with target.open("xb") as stream:
                    stream.write(archive.read(m))
        if digest((root / plan).read_bytes()) != inputs["plan_sha256"]:
            raise ValueError("Sampling plan differs from the release inventory")
        replacements = {}
        for file in ("pyproject.toml", "uv.lock"):
            current = Path(file).read_bytes()
            archived = (root / file).read_bytes()
            if current != archived:
                replacements[file] = {"archived": digest(archived), "replication": digest(current)}
                (root / file).write_bytes(current)
        write(
            root / "replication-inputs.json",
            {
                "study": study,
                "original": inputs,
                "replacement_files": replacements,
                "scope": "Archived runner code with current Python inputs. Record your own runtime versions.",
            },
        )
        if out.exists() or out.is_symlink():
            raise FileExistsError("The destination appeared during preparation")
        os.rename(root, out)
    return replacements


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("study", choices=tuple(RUNNERS))
    cli.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    changes = prepare(args.study, args.out)
    print("Prepared", args.study, "in", args.out)
    print("Updated dependency inputs:", ", ".join(sorted(changes)) or "none")
    print("No model, executable or editor started. Read README.md and replication-inputs.json.")
