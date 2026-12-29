"""Check walkable destinations on recipe voxel samples, separately from guest checks."""

import json
import shutil
import subprocess

from .design import HERE, SITE, check, digest, encode, need
from .town_kit import Plan


def measure(plan: Plan):
    node = shutil.which("node")
    need(node, "Install Node to check walking routes")
    d = check(plan.recipe)
    need(d["schema"] == SITE and plan.scale == d["placement_scale"], "Expected a scaled building")
    marks = plan.anchors
    need(
        "approach" in marks and ("inside" in marks or "courtyard" in marks),
        "Missing exterior start or interior destination",
    )
    payload = encode(
        dict(
            design=d,
            marks=marks,
            start=marks["approach"],
            stories=[p[1] for p in marks.values()],
            threshold=0.42,
        )
    )
    command = [node, "--max-old-space-size=256", str(HERE / "web/walk.js")]
    proc = subprocess.run(command, input=payload, capture_output=True, timeout=40, text=True, env={})
    need(proc.returncode == 0, "Walking probe failed. " + proc.stderr[:380])
    r = json.loads(proc.stdout)
    need(
        r["schema"] == "matterfactory.walk/1"
        and r["density"] == 128
        and all(set(r[t]["checks"]) == set(marks) for t in ("closed", "open")),
        "Incomplete route test",
    )
    r["design_sha256"] = digest(encode(d))
    r["method_sha256"] = digest(
        b"".join((HERE / "web" / s).read_bytes() for s in ["walk.js", "volume.js", "pages.js"])
    )
    r["missing_when_open"] = [n for n, item in r["open"]["checks"].items() if not item["reachable"]]
    r["accessible_when_shut"] = [
        n
        for n, item in r["closed"]["checks"].items()
        if n not in ("approach", "gateway") and item["reachable"]
    ]
    r["passed"] = not r["missing_when_open"] and not r["accessible_when_shut"]
    return r
