"""Optional offline check of moving part clearance and connected components."""

import json
from pathlib import Path
import shutil
import subprocess

from .design import HERE, check, digest, encode, need


def sample_motion(d, *, fine=True, extended=False):
    node = shutil.which("node")
    if not node:
        return None
    data = encode(check(d)).encode()
    report = subprocess.run(
        [
            node,
            "--max-old-space-size=256",
            str(HERE / "web/sweep.js"),
            *(["--fine"] if fine else []),
            *(["--extended"] if extended else []),
        ],
        input=data,
        capture_output=True,
        timeout=160 if extended else 25,
        check=True,
        env={},
    )
    result = json.loads(report.stdout)
    need(
        result.get("schema") == "matterfactory.sweep/1"
        and (33 < result["poses"] <= 1000 and "span" in result if extended else result["poses"] == 33)
        and set(result["parts"]) == {p["id"] for p in d["parts"]},
        "Incomplete motion sample",
    )
    result["design_sha256"] = digest(data)
    if extended:
        result["method_sha256"] = digest(
            b"".join((HERE / "web" / name).read_bytes() for name in ("sweep.js", "volume.js", "pages.js"))
        )
    return result


def examine(d, path: Path):
    try:
        measured = sample_motion(d)
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
        try:
            measured = sample_motion(d, fine=False)
            measured["warnings"].append(
                "Fine sampling was unavailable. The coarse check can miss small joints."
            )
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            measured = {"unavailable": type(exc).__name__}
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        measured = {"unavailable": type(exc).__name__}
    if measured is None:
        measured = {"unavailable": "Node runtime missing"}
    with path.open("x") as f:
        json.dump(measured, f, indent=2)
    return measured


def stock(d, path: Path):
    """Measure material-filled cores and axis clearances on each body in isolation."""
    node = shutil.which("node")
    data = encode(check(d)).encode()
    tool = HERE / "web/stock.js"
    report = {"unavailable": "Node runtime missing"}
    if node:
        try:
            run = subprocess.run(
                [node, "--max-old-space-size=256", str(tool)],
                input=data,
                capture_output=True,
                timeout=22,
                check=True,
                env={},
            )
            result = json.loads(run.stdout)
            need(
                result.get("schema") == "matterfactory.stock/1"
                and result.get("density") == 128
                and set(result["parts"]) == {p["id"] for p in d["parts"]},
                "Incomplete material measurement",
            )
            report = result
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            report = {"unavailable": type(exc).__name__}
    report["design_sha256"] = digest(data)
    report["method_sha256"] = digest(
        tool.read_bytes() + (HERE / "web/volume.js").read_bytes() + (HERE / "web/pages.js").read_bytes()
    )
    with path.open("x") as f:
        json.dump(report, f, indent=2)
    return report


def observation(directory: Path, kind: str, design_sha256: str):
    """Prefer a separately saved fine retry. The first reading stays where it was."""
    schema = {"stock": "matterfactory.stock/1", "movement": "matterfactory.sweep/1"}[kind]
    for suffix in ("-128", ""):
        path = directory / (kind + suffix + ".json")
        if not (path.is_file() and path.resolve() == path and path.stat().st_size < 120000):
            continue
        try:
            result = json.loads(path.read_bytes())
        except ValueError:
            continue
        if (
            not isinstance(result, dict)
            or result.get("schema") != schema
            or result.get("design_sha256") != design_sha256
        ):
            continue
        if suffix and result.get("density") != 128:
            continue
        return result
    return None


def support_paths(d):
    """Measure gaps in moving assemblies. Intended free travel needs review."""
    node = shutil.which("node")
    need(node, "Install Node for moving support checks")
    raw = encode(check(d)).encode()
    report = subprocess.run(
        [node, "--max-old-space-size=176", str(HERE / "web/sweep.js"), "--fine", "--extended", "--support"],
        input=raw,
        env={},
        timeout=45,
        capture_output=True,
        check=True,
    )
    data = json.loads(report.stdout)
    ids = {p["id"] for p in d["parts"]}
    need(
        data.get("schema") == "matterfactory.support/1"
        and data["density"] == 128
        and data["reach"] == 6
        and data["floorHeight"] == 2
        and 33 < data["poses"] <= 1000
        and 0 <= data["unlinked"] <= data["poses"]
        and bool(data["issues"]) == bool(data["unlinked"])
        and all(
            m["part"] in ids
            and 0 <= m["first"] <= m["last"] < data["poses"]
            and 0 < m["counts"] <= data["unlinked"]
            for m in data["issues"]
        ),
        "Invalid support observations",
    )
    data["design_sha256"] = digest(raw)
    data["method_sha256"] = digest(
        b"".join(
            (HERE / "web" / name).read_bytes()
            for name in ("sweep.js", "support.js", "volume.js", "pages.js")
        )
    )
    return data
