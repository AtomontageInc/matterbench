"""Download a published pair into a new directory and check every file.

Only the public MatterBench HTTPS host is used. No uploaded script is executed.
Use the local audit_results.py on the resulting directory with --full.
"""

from __future__ import annotations

import argparse
import hashlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
from urllib.parse import quote

SOURCE = Path(__file__).resolve().parent / "results"
BASE = "https://bench.virtualmatter.ai/phase2/results/"
SLOTS = ("e01", "e02", "e03", "e04", "e05", "l01", "l02", "l03", "v01", "v02", "v03")
LIMIT = 25 * 1024**2


def check(ok, error):
    if not ok:
        raise ValueError(error)


def records(slot):
    check(slot in SLOTS, "Unknown pair")
    manifests = sorted((SOURCE / slot).glob("[0-9][0-9]/*/sha256.txt"))
    check(0 < len(manifests) <= 20, "No local records for that pair")
    files = {}
    for item in manifests:
        folder = item.parent.relative_to(SOURCE)
        check(folder.name in ("vm", "three"), "Unexpected arm")
        check(item.resolve().is_relative_to(SOURCE) and not item.is_symlink(), str(folder))
        for row in item.read_text(encoding="utf-8").splitlines():
            sha, name = row.split("  ", 1)
            check(re.fullmatch(r"[a-f0-9]{64}", sha), "Invalid checksum")
            check(
                name
                and not PurePosixPath(name).is_absolute()
                and "\\" not in name
                and ":" not in name
                and all(k and not k.startswith(".") for k in name.split("/")),
                name,
            )
            path = folder / name
            check(path not in files and path.name != "sha256.txt", "Duplicate member")
            files[path] = sha
    check(len(files) <= 5000, "Too many files in one pair")
    return manifests, files


def copy_member(base, path, sha):
    source = SOURCE / path
    check(source.resolve().is_relative_to(SOURCE) and not source.is_symlink(), str(path))
    if source.is_file():
        check(source.stat().st_size < LIMIT, str(path))
        data = source.read_bytes()
    else:
        response = subprocess.run(
            [
                "curl",
                "--disable",
                "--proto",
                "=https",
                "--max-filesize",
                str(LIMIT),
                "--max-time",
                "60",
                "--retry",
                "2",
                "--globoff",
                "--fail",
                "--silent",
                "--show-error",
                BASE + quote(path.as_posix(), safe="/"),
            ],
            capture_output=True,
            timeout=220,
        )
        check(response.returncode == 0, f"Download failed for {path}")
        data = response.stdout
    check(len(data) < LIMIT and hashlib.sha256(data).hexdigest() == sha, f"Digest mismatch for {path}")
    target = base / path
    target.parent.mkdir(parents=True, exist_ok=True)
    check(target.resolve().is_relative_to(base), "Unexpected output path")
    with target.open("xb") as stream:
        stream.write(data)


def fetch(slot, out):
    manifests, files = records(slot)
    # Reserve a private destination. Never write into a source checkout by default.
    root = out.expanduser().resolve()
    root.mkdir(mode=0o700, parents=True, exist_ok=False)
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(copy_member, root, path, sha) for path, sha in files.items()]
        for job in jobs:
            job.result()
    for item in manifests:
        shutil.copyfile(item, root / item.relative_to(SOURCE))
    print(f"{slot.upper()} · {len(files)} members verified, {len(manifests)} manifests")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slot", choices=SLOTS)
    parser.add_argument("--out", type=Path, required=True, help="A new destination directory")
    args = parser.parse_args()
    fetch(args.slot, args.out)
