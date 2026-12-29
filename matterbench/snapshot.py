"""Assemble the public source and exact, minimal release runners without Git history."""

import subprocess
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from . import study
from .core import digest, read

# These IDs are literal source provenance, never inferred from an incoming record.
RUNNERS = {
    "field": (study.REVISION, study.RUNNER, "scripts/public_matrix.py"),
    "farm": (
        "370b0cfe8547ce5243444461591cd690af2e298d",
        "eed9a2020295b8157e8d4c285d56190a085a6cb2fb3891e385007f05be119cca",
        "scripts/farm_pilot.py",
    ),
    "axes": (
        "23ad971abf56f0c2ff298300517604bd53a24b5b",
        "e5932dd3a8bd7eec51ccbecbb038bd44a206d742825ab1426248abca4c67ab28",
        "scripts/axes_pilot.py",
    ),
    "family": (
        "e8f4ec534ea9bdfe6ce56f367443f3fa93d1752e",
        "f568a0ca96317a5eaa8c754cd51cefdb2afa1384e0e050068c924455ea1d896d",
        "scripts/family_pilot.py",
    ),
}
BUILD = (
    "matterbench",
    "suites",
    "tasks",
    "uv.lock",
    "Dockerfile",
    ".dockerignore",
    ".gitignore",
    "benchmark.json",
    "models.json",
    "task.schema.json",
    "package.json",
    "package-lock.json",
    "pyproject.toml",
    "SECURITY.md",
)
PUBLIC_SOURCE = (
    *BUILD,
    "Dockerfile.syntax",
    "phase2",
    "website",
    "scripts",
    "tests",
    "docs",
    "AGENTS.md",
    "LICENSE",
    "NOTICE",
    "THIRD_PARTY.md",
    "README.md",
    "ARCHITECTURE.md",
    "METHODOLOGY.md",
    "ADAPTERS.md",
    "TASKS.md",
    "CONTRIBUTING.md",
    "REPRODUCIBILITY.md",
    "FINDINGS.md",
    "EXECUTIVE_SUMMARY.md",
)


def tracked(ref):
    return set(subprocess.check_output(["git", "ls-tree", "--name-only", ref], text=True).splitlines())


def archive(path, ref, paths):
    subprocess.run(
        ["git", "archive", "--format=zip", "-o", str(path.resolve()), ref, "--", *sorted(paths)],
        check=True,
        capture_output=True,
    )


def current(path, examples):
    available = tracked("HEAD")
    paths = available.intersection(PUBLIC_SOURCE)
    if examples and "examples" in available:
        paths.update("examples/" + k for k in set(examples).intersection(tracked("HEAD:examples")))
    if "runners" in available:
        names = {key + "-runner.zip" for key in RUNNERS}
        paths.update("runners/" + k for k in names.intersection(tracked("HEAD:runners")))
    archive(path / "repository.zip", "HEAD", paths)


def runner_digest(snapshot):
    """Match core.provenance, including templates, schemas, grammar and viewer code."""
    return digest(
        {
            name.removeprefix("matterbench/"): digest(snapshot.read(name))
            for name in sorted(snapshot.namelist())
            if name.startswith("matterbench/") and not name.endswith("/")
        }
    )


def guide(key, revision, sha, entry):
    worker = key in ("field", "farm")
    dependencies = (
        "llama.cpp with `llama-completion` and a local Docker daemon for the restricted worker"
        if worker
        else "llama.cpp with `llama-completion`"
    )
    build = "python scripts/build_worker.py\n" if worker else ""
    note = "A fresh worker build can have a different image identifier." if worker else ""
    return f"""# MatterBench · {key} sampling snapshot

Study revision `{revision}`. Runner package SHA-256 `{sha}`.

This download contains the exact sampling package, task definitions, build inputs, model specifications,
study protocol and commands at the named revision. These instructions were added during packaging.
The study runner is for generating new trials. For the evidence, regrading tools and current documentation,
use a separate [MatterBench checkout](https://github.com/AtomontageInc/matterbench).
Previously recorded trials retain their original environment and commit IDs. Sampling in a ZIP extraction
does not supply Git metadata. Generated outputs can vary across machines.

## Reproduction

Use an isolated machine with Python 3.12, uv, Node 22, npm and {dependencies}.
Read [the isolation notes](SECURITY.md) and check available disk space first.
Run the following from the extracted root. The final command prints the plan.

```sh
npm ci --ignore-scripts
uv sync --frozen --python 3.12
uv run playwright install --only-shell chromium
source .venv/bin/activate
matterbench validate
{build}python {entry}
```

Read [the protocol](docs/{key.upper()}_PROTOCOL.md) before downloading model files and executing the
study. These runs take hours. The plan uses local weights and offline checks. It does not need any paid API
or hosted editor. {note}
"""


def copy_runner(key, target, packages=Path("runners")):
    """Verify a pinned archive as data. Never execute or extract Git objects from it."""
    revision, expected, entry = RUNNERS[key]
    bundle = packages / (key + "-runner.zip")
    if not bundle.exists():
        return False
    details = read("docs/sampling-packages.json")[key]
    if (
        packages.is_symlink()
        or bundle.is_symlink()
        or details["revision"] != revision
        or details["runner_sha256"] != expected
        or digest(bundle.read_bytes()) != details["zip_sha256"]
    ):
        raise ValueError(f"{key} historical package mismatch")
    with ZipFile(bundle) as src:
        if (
            src.comment.decode() != revision
            or entry not in src.namelist()
            or runner_digest(src) != expected
            or src.testzip() is not None
        ):
            raise ValueError(f"{key} historical runner mismatch")
    target.write_bytes(bundle.read_bytes())
    return True


def runners(path):
    """A clone without development history carries the four original sampling packages."""
    info = {}
    for key, (revision, expected, entry) in RUNNERS.items():
        target = path / (key + "-runner.zip")
        if copy_runner(key, target):
            info[key] = {"revision": revision, "runner": expected, "sha256": digest(target.read_bytes())}
            continue
        if subprocess.run(
            ["git", "cat-file", "-e", revision + "^{commit}"], capture_output=True
        ).returncode:
            continue
        protocols = ["field"] if key == "field" else ["field", key]
        archive(
            target,
            revision,
            [
                *BUILD,
                entry,
                "scripts/fetch_model.py",
                "scripts/build_worker.py",
                "scripts/check_worker.py",
                *("docs/" + k.upper() + "_PROTOCOL.md" for k in protocols),
                *("docs/" + k + "-plan.json" for k in protocols),
            ],
        )
        with ZipFile(target, "a") as source:
            if source.comment.decode() != revision or runner_digest(source) != expected:
                raise ValueError(f"{key} historical runner mismatch")
            text = guide(key, revision, expected, entry)
            for name in ("README.md", "REPRODUCIBILITY.md"):
                source.writestr(ZipInfo(name), text.encode(), compress_type=ZIP_DEFLATED)
        info[key] = {"revision": revision, "runner": expected, "sha256": digest(target.read_bytes())}
    return info
