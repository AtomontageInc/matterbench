"""File formats, provenance and catalog validation. Run from a benchmark checkout."""

import hashlib
import json
import os
import platform
import re
import subprocess
import tempfile
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

from jsonschema import Draft202012Validator

from . import PKG, VERSION

ID = re.compile(r"[a-z0-9][a-z0-9._-]{0,95}")
RUNS = Path("runs")


def ident(value):
    if not isinstance(value, str) or not ID.fullmatch(value):
        raise ValueError(f"Invalid identifier {value!r}")
    return value


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":"))


def digest(obj):
    return hashlib.sha256(obj if isinstance(obj, bytes) else encode(obj).encode()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as fp:
        if not isinstance(data, (str, bytes)):
            data = json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2, sort_keys=True) + "\n"
        fp.write(data.encode() if isinstance(data, str) else data)
    os.replace(fp.name, path)


def append(path, **data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(encode({"time": now(), **data}) + "\n")
        f.flush()
        os.fsync(f.fileno())


def lines(path):
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


def command(args, include_stderr=False, env=None):
    try:
        p = subprocess.run(args, capture_output=True, timeout=8, text=True, env=env)
        return (p.stdout + (p.stderr if include_stderr else "")).strip() if p.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def provenance():
    return {
        "benchmark": VERSION,
        "commit": command(["git", "rev-parse", "HEAD"]),
        "dirty": bool(command(["git", "status", "--porcelain"])),
        "python": platform.python_version(),
        "system": platform.system(),
        "release": platform.release(),
        "architecture": platform.machine(),
        "cpu": command(["sysctl", "-n", "machdep.cpu.brand_string"]) or platform.processor(),
        "logical_cpus": os.cpu_count(),
        "playwright": version("playwright"),
        "pillow": version("pillow"),
        "node": command(["node", "--version"]),
        "cli": command(["virtualmatter", "--version"]),
        "package_lock_sha256": digest(Path("package-lock.json").read_bytes()),
        "python_lock_sha256": digest(Path("uv.lock").read_bytes()) if Path("uv.lock").is_file() else None,
        "three": read("package-lock.json")["packages"]["node_modules/three"]["version"],
        "runner_sha256": digest(
            {
                str(f.relative_to(PKG)): digest(f.read_bytes())
                for f in sorted(PKG.rglob("*"))
                if f.is_file() and "__pycache__" not in f.parts
            }
        ),
    }


def check_task(spec):
    validator = Draft202012Validator(read("task.schema.json"))
    err = next(validator.iter_errors(spec), None)
    if err:
        raise ValueError(f"{err.json_path}: {err.message[:300]}")
    ids = [r["id"] for r in requirements(spec)]
    if not ids or len(set(ids)) != len(ids):
        raise ValueError("Each requirement must have a unique ID across turns")
    return spec


def requirements(task, step=None):
    return [r for t in task["turns"][:step] for r in t["requirements"]]


def catalog():
    tasks = {}
    for path in sorted(Path("tasks").glob("*.json")):
        task = check_task(read(path))
        if path.stem != task["id"] or any(t["number"] == task["number"] for t in tasks.values()):
            raise ValueError(f"Task filename mismatch or duplicate number: {path}")
        tasks[path.stem] = task
    return tasks


ARCHIVE_REVISION = "4346fbbb900b26c11bcf0b2b39dd81ac7d199eca"
ARCHIVE_SHA256 = "5c120868b72465f54e4e570e8f7a01d0c06f4cce414c39d86c1a434347c1c4a5"
ARCHIVE_PATH = Path("docs/history/keyboard")


def archive_catalog():
    """Frozen briefs from the keyboard studies. Never use these for a new allocation."""
    files = {}
    tasks = {}
    for p in sorted(ARCHIVE_PATH.rglob("*")):
        if p.is_symlink() or p.stat().st_size > 100_000:
            raise ValueError("Unexpected archived source")
        if not p.is_file():
            continue
        name = p.relative_to(ARCHIVE_PATH).as_posix()
        if not (name.endswith(".py.txt") or name.endswith(".json")):
            continue
        raw = p.read_bytes()
        files[name] = digest(raw)
        if name.startswith("tasks/"):
            tasks[ident(p.stem)] = raw
    if digest(files) != ARCHIVE_SHA256:
        raise ValueError("Archived source hash mismatch")
    return {k: check_task(json.loads(raw)) for k, raw in tasks.items()}


def suite(name):
    s = read(Path("suites") / (ident(name) + ".json"))
    tasks = catalog()
    if name != s["id"] or not s["tasks"] or len(set(s["tasks"])) != len(s["tasks"]):
        raise ValueError("Invalid suite")
    for tid, v in s["tasks"].items():
        if tid not in tasks or tasks[tid]["version"] != v:
            raise ValueError(f"{name} requires {tid}@{v}")
    return s


def trial(run):
    p = RUNS / ident(run.split("-t")[0]) / ident(run)
    if not (p / "result.json").is_file():
        raise ValueError(f"Unknown or unfinished run {run}")
    return p
