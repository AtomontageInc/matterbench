"""Portable offline verifier for the native Virtual Matter comparisons. Standard library only."""

import argparse
import csv
from hashlib import sha256
import io
import json
import math
from pathlib import Path
import re

NAME = "Virtual Matter"
STUDY = "matterbench.vm.worlds/1"
TOOLS = "matterbench.vm.iterations/2"
SDK = "matterbench.vm.iterations/1"
BASIC = {"Box", "Capsule", "Cylinder", "Polyhedron", "Sphere"}
DEPTH = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_"
REVISIONS = {79: "eec79663d50788b23f8558b28c30138dbd866c69", 80: "28152af6e6bce0e082d5e4677657c099ee5bba4a"}
PROTOCOL = "653d110e4a30af263a8453c12560e26de016d72e01977545984a438ce8fc5d3a"
AMENDMENT = "b0ce2f7326b29dee6cc5f2e6231646e20da59879b21c0baeaa92e63b484e2d96"
BRIDGES = (
    "7fdfc11cea062e3af3761b465d066aecd1974408f0a7b9d57bdf58ea477c3bae",
    "354aedf042847cb005c42438898c8e697fe8c3f278cf4d8aa592b406d7c7e3a8",
)
BRIEFS = {
    "lighthouse": "150708913c6ed46b0a96f54a1006c055d7776da4b03bad400ad0b37c92f57af3",
    "village": "0cab68145de6c93be1b1f408cdf123d577aa71ba81a66aab22d68bb4336c4c5c",
}
SLOTS = {
    "l01": "original",
    "l02": "settled-v1",
    "l03": "indexed-v1",
    "v01": "original",
    "v02": "indexed-v1",
    "v03": "settled-v1",
}
CHECKS = {
    "lighthouse": "tower spin enter stairs balcony wrap cottage pier plants touch medium".split(),
    "village": "buildings harbor boats square paths interiors story style touch medium".split(),
}
PAIRS = {
    "instructions": {"lighthouse": ("l02", "l03"), "village": ("v03", "v02")},
    "harness": {"lighthouse": ("l01", "l02"), "village": ("v01", "v03")},
}
DEFAULT = Path(__file__).resolve().parent
if not (DEFAULT / "worlds.json").exists():
    DEFAULT = DEFAULT.parent / "website/bench/data"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(blob):
    return sha256(blob).hexdigest()


def valid_hash(value):
    return bool(re.fullmatch(r"[a-f0-9]{64}", value))


def fingerprint(record):
    return digest(json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode())


def sdk_only(tools):
    rows = []
    for item in tools["iterations"]:
        record = {k: item[k] for k in ("branch", "revision", "api_sha256", "voxel_guide_sha256")}
        rows.append({**record, "functions": item["declared"]})
    return {"schema": SDK, "platform": NAME, "iterations": rows}


def verify_ring(record, number):
    edits = ["Add cylinder", "Cut center"] if number == 79 else ["Add torus"]
    require(record["ring"] == edits, "Different brush path")
    inspection = record["inspect"]
    require(
        inspection["pending"] == 0
        and inspection["mesh_count"] == 0
        and inspection["occupied"]
        and inspection["editable"]
        and inspection["density"] == 128,
        "Ring is not editable native voxel data",
    )
    require(
        inspection["origin"] == [0, 20, 0]
        and math.dist(inspection["size"], [0.5, 0.125, 0.5]) < 0.025
        and math.dist(inspection["center"], [0, 0, 0]) < 0.016,
        "Unexpected ring bounds",
    )
    radius = 0.1875
    rim = inspection["samples"]
    require(
        len(rim) == 5 and rim[0]["hit"] is False and rim[0]["from"] == [0, 20.5, 0], "Missing ring opening"
    )
    for row, (x, z) in zip(rim[1:], [(radius, 0), (-radius, 0), (0, radius), (0, -radius)], strict=True):
        require(
            row["from"] == [x, 20.5, z] and row["hit"] and math.dist(row["hit"], [x, 20.0625, z]) < 0.008,
            "Missing rim",
        )
    grid = record["depth"]
    require(
        len(grid) == 69 and all(len(row) == 73 and set(row) <= set(DEPTH + ".") for row in grid),
        "Bad depth map",
    )
    require(
        grid[0] == grid[-1] == "." * 73 and all(row[0] == row[-1] == "." for row in grid),
        "Clipped measurements",
    )
    require(grid[34][36] == "." and grid[34][12] != "." and grid[34][60] != ".", "Missing projected ring")
    require(sum(len(row) - row.count(".") for row in grid) > 1900, "Too few native hits")


def validate_iterations(tools):
    require(tools["platform"] == NAME and tools["schema"] == TOOLS, "Expected Virtual Matter iterations")
    require(len(tools["iterations"]) == 2, "Incomplete iteration comparison")
    require(
        set(tools["probe_sha256"]) == {"tools", "ring", "inspect", "depth"}
        and all(valid_hash(v) for v in tools["probe_sha256"].values()),
        "Missing shared Lua probes",
    )
    selected = set().union(*(row["declared"] for row in tools["iterations"]))
    for (number, revision), item in zip(REVISIONS.items(), tools["iterations"], strict=True):
        require(
            item["branch"] == f"release/iteration{number:03}" and item["revision"] == revision,
            "Incorrect engine branch or revision",
        )
        require(
            valid_hash(item["api_sha256"]) and valid_hash(item["voxel_guide_sha256"]),
            "Missing SDK evidence",
        )
        calls = item["functions"]
        require(
            calls == sorted(set(calls))
            and all(
                re.fullmatch(r"(?:Shape|Vox|Noise)[:.]\w+|Box|Sphere|Capsule|Cylinder|Polyhedron", c)
                for c in calls
            ),
            "Unexpected API inventory",
        )
        require(
            {"Box", "Sphere", "Cylinder", "Capsule", "Polyhedron", "Vox:Add", "Vox:Remove", "Vox:Paint"}
            <= set(calls),
            "Missing core voxel tools",
        )
        require(("Shape:Torus" in calls) == (number == 80), "Unexpected shape support")
        require("Vox:SharpNormals" in calls, "Missing live normal tool")
        require(
            item["build"] == {79: "79.0.21824", 80: "80.0.21948"}[number]
            and len(item["observations"]) == 2,
            "Different Studio run",
        )
        for record in item["observations"]:
            observed = record["tools"]
            require(
                set(observed) == selected
                and set(observed.values()) <= {"constructed", "function", "absent"},
                "Incomplete tool inspection",
            )
            require(
                {k for k, v in observed.items() if v == "constructed"} == BASIC,
                "Unverified voxel constructors",
            )
            require(
                sorted(k for k, v in observed.items() if v != "absent") == calls,
                "Tool list differs from running engine",
            )
            verify_ring(record, number)

    require(
        fingerprint(sdk_only(tools)) == "d96e2c797201f9b8993f238a22c67215945b73b8fdb4f57c2807ae13dfe667f5",
        "Changed SDK comparison",
    )
    require(
        fingerprint(tools) == "927e9817c77cc5b69f1346f15fb01ffee41ce9fae49aef25bccc77ef759d3469",
        "Changed runtime evidence",
    )


def pair(axis, left, right):
    """Only these factors may differ. The harness includes its usage directions."""
    require(axis in PAIRS and (left["id"], right["id"]) in PAIRS[axis].values(), "Unregistered contrast")
    for key in (
        "platform",
        "revision",
        "branch",
        "task",
        "protocol_sha256",
        "brief_sha256",
        "budget_s",
        "model",
        "cli",
        "effort",
    ):
        require(left[key] == right[key], f"Different {key}")
    require(
        left["platform"] == NAME
        and left["branch"] == "release/iteration079"
        and left["revision"] == REVISIONS[79],
        "Expected iteration 79",
    )
    require(left["source_sha256"] != right["source_sha256"], "Reused output")
    require(left["prompt_sha256"] != right["prompt_sha256"], "Identical tool instructions")
    require(
        (left["bridge_sha256"] == right["bridge_sha256"]) == (axis == "instructions"),
        "Incorrect capture harness",
    )
    conditions = ("settled-v1", "indexed-v1") if axis == "instructions" else ("original", "settled-v1")
    require((left["condition"], right["condition"]) == conditions, "Wrong comparison arms")


def inspect(run, get):
    key = run["id"]
    inventory = run["inventory"]
    require(
        inventory["scope"] == "server"
        and inventory["unreadable"] == 0
        and inventory["editable"] == inventory["nonempty"] > 0,
        "Invalid native occupancy",
    )
    files = run["measurements"]
    names = ["landmarks"] if run["task"] == "lighthouse" else ["landmarks-0", "landmarks-1"]
    require(
        set(files) == {key + "-" + n + ".csv" for n in ["parts", "inventory", *names]},
        "Incomplete voxel measurements",
    )

    def rows(name):
        filename = f"{key}-{name}.csv"
        data = get(filename)
        require(digest(data) == files[filename], f"Different {filename}")
        return list(csv.DictReader(io.StringIO(data.decode("utf-8")), strict=True))

    parts = rows("parts")
    require(parts and all(p["meshes"] == "0" for p in parts), "Mesh in project parts")
    occupied = [p for p in parts if p["nonempty"] == "1" and p["active"] == "1"]
    require(
        len(occupied) == inventory["editable"]
        and all(p["volume"] == p["editable"] == p["active"] == "1" for p in occupied),
        "Non-editable project volume",
    )
    volumes = rows("inventory")
    require(
        len(volumes) == inventory["editable"] and all(p["editable"] == "1" for p in volumes),
        "Inventory mismatch",
    )
    hits = [r for f in names for r in rows(f)]
    solids = [r for r in hits if r["flag_editable"] == "1"]
    require(len(solids) == sum(bool(r["hit_y"]) for r in hits), "Non-editable hit")
    for r in solids:
        point = [float(r["hit_" + a]) for a in "xyz"]
        base = [float(r[a]) for a in "xyz"]
        require(
            all(math.isfinite(x) for x in point + base)
            and abs(math.dist(base, point) - float(r["distance"])) < 0.02,
            "Inconsistent landmark position",
        )
    roofs = [r for r in solids if r["group"].endswith("-roof")]
    walls = [r for r in solids if r["group"].endswith(("-wall", "-side"))]
    require(
        len(roofs) >= 10 and len(walls) >= 10 and all(r["kind"] == "3" for r in roofs + walls),
        "Missing editable roof or wall",
    )
    return {
        "inspected_parts": len(parts),
        "occupied_rows": len(occupied),
        "roofs": len(roofs),
        "walls": len(walls),
        "hits": len(solids),
        "rays": len(hits),
    }


def counts(row):
    return list(row["checks"].values()).count("verified"), len(row["checks"])


def table(study):
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    cols = (
        "id",
        "task",
        "title",
        "branch",
        "revision",
        "model",
        "cli",
        "effort",
        "condition",
        "budget_s",
        "elapsed_s",
        "timeout",
        "guide_calls",
    )
    writer.writerow([*cols, "editable_volumes", "touch", "verified", "applicable"])
    for row in study["runs"]:
        writer.writerow(
            [*(row[k] for k in cols), row["inventory"]["editable"], row["checks"]["touch"], *counts(row)]
        )
    return out.getvalue().encode()


def validate(study, tools, get, *, media=False):
    validate_iterations(tools)
    require(
        study["schema"] == STUDY and study["platform"] == NAME and study["amendment_sha256"] == AMENDMENT,
        "Unknown study",
    )
    require([r["id"] for r in study["runs"]] == list(SLOTS), "Missing, extra, or repeated run")
    index = {}
    for row in study["runs"]:
        k = row["id"]
        task = "lighthouse" if k[0] == "l" else "village"
        slug = "fishing-village" if task == "village" else "lighthouse"
        require(
            re.fullmatch(
                r"https://play\.virtualmatter\.ai/p/matterbench-" + slug + "-" + k + "-[a-z0-9]{8}",
                row["play"],
            ),
            "Untrusted project address",
        )
        require(
            row["task"] == task
            and row["brief_sha256"] == BRIEFS[task]
            and row["protocol_sha256"] == PROTOCOL,
            "Unexpected brief",
        )
        require(
            row["platform"] == NAME
            and row["branch"] == "release/iteration079"
            and row["revision"] == REVISIONS[79],
            "Wrong platform",
        )
        require(
            row["condition"] == SLOTS[k] and row["bridge_sha256"] == BRIDGES[SLOTS[k] != "original"],
            "Unexpected tool condition",
        )
        require(row["guide_calls"] == (2 if SLOTS[k] == "indexed-v1" else 0), "Different guide use")
        require(
            row["budget_s"] == 1800
            and row["model"] == "gpt-6.3-astra"
            and row["cli"] == "codex-cli 0.178.0"
            and row["effort"] == "high",
            "Different run settings",
        )
        require(row["timeout"] is (k == "v03") and row["elapsed_s"] > 0, "Unexpected completion state")
        require(
            row["recipe_sha256"]
            and all(valid_hash(h) for h in row["recipe_sha256"])
            and all(
                valid_hash(row[field + "_sha256"]) for field in ("prompt", "source", "result", "inspection")
            ),
            "Missing source inspection",
        )
        require(
            set(row["checks"]) == set(CHECKS[task]) and row["checks"]["medium"] == "verified",
            "Native construction unverified",
        )
        require(
            all(v in ("verified", "partial", "failed", "unverified") for v in row["checks"].values()),
            "Bad outcome",
        )
        inspect(row, get)
        require(set(row["frames"]) == {"first.jpg", "arrival.jpg", "overview.jpg"}, "Incomplete captures")
        for file, frame in row["frames"].items():
            require(valid_hash(frame["sha256"]), "Missing frame digest")
            if file != "first.jpg":
                require(
                    frame["wait_ms"] >= 2000 and valid_hash(frame["warmup_sha256"]) and frame["pose"],
                    "Missing settled capture",
                )
            if media:
                data = get(f"media/vm/{k}/{file}")
                require(
                    data.startswith(b"\xff\xd8") and digest(data) == frame["sha256"], "Different VM capture"
                )
        index[k] = row
    for axis, scenarios in PAIRS.items():
        for left, right in scenarios.values():
            pair(axis, index[left], index[right])
    require(get("worlds.csv") == table(study), "Changed table")
    require(
        fingerprint(study) == "382e1f7458596488ea8947f64c7948a93553e94291e36c803e244837b3ac6ade",
        "Different registered evidence",
    )
    return index


def verify(root=DEFAULT, *, media=False):
    root = Path(root)

    def get(name):
        file = root / name
        require(not file.is_symlink() and file.resolve().is_relative_to(root.resolve()), "Invalid path")
        return file.read_bytes()

    index = validate(json.loads(get("worlds.json")), json.loads(get("iterations.json")), get, media=media)
    print(
        f"{len(index)} native Virtual Matter worlds. Two guide pairs, two exploratory capture pairs. Iterations 79 and 80 checked."
    )
    return index


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DEFAULT)
    parser.add_argument("--media", action="store_true")
    args = parser.parse_args()
    verify(args.data, media=args.media)
