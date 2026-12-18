"""Compare measured surface points with the same rays from request one.

The distance flag is for inspection only. A matching point cannot establish
the identity of a wall. A new decoration can intercept a ray above the old roof.
"""

import argparse
import json
import math
from pathlib import Path
import re
import runpy

HERE = Path(__file__).resolve().parent
land = runpy.run_path(str(HERE / "landmarks.py"))
read = land["read"]
evidence = runpy.run_path(str(HERE / "audit_village.py"))["evidence"]
SLOTS = ("e03", "e04", "e05")


def intersections(rows, layers, meshes):
    """Match up to four ordered surface returns, including duplicate triangle contacts."""
    if type(meshes) is not int or meshes < 1 or layers["limit_per_ray"] != 4:
        raise ValueError("Invalid intersection export")
    output = {}
    for row, ray, stack in zip(rows, layers["rays"], layers["surfaces"], strict=True):
        origin, delta = land["point"](row), land["point"](row, "d")
        key = (row["group"], *origin, *delta)
        if tuple(ray) != key or key in output or len(stack) != min(4, int(row["intersections"])):
            raise ValueError("Ray or length mismatch")
        if not stack and row["ordinal"]:
            raise ValueError("Spurious mesh")
        if stack:
            first = stack[0]
            if (
                tuple(first["point"]) != land["point"](row, "hit_")
                or first["distance"] != float(row["distance"])
                or any(
                    str(first[k] if first[k] is not None else "") != row[k]
                    for k in ("ordinal", "face", "instance")
                )
            ):
                raise ValueError("Disagreement on first intersection")
        previous = 0
        length = math.hypot(*delta)
        if length <= 0:
            raise ValueError("Zero-length ray")
        for item in stack:
            distance = item["distance"]
            ordinal = item["ordinal"]
            if type(ordinal) is not int or not 0 <= ordinal < meshes:
                raise ValueError("Unknown mesh")
            if not previous <= distance <= length + 1e-5:
                raise ValueError("Intersections out of order or out of range")
            expected = [x + dx * distance / length for x, dx in zip(origin, delta, strict=True)]
            if not math.dist(item["point"], expected) <= 1e-4:
                raise ValueError("Off-ray intersection")
            previous = distance
        output[key] = stack
    return output


def load(root, slot, turn, arm):
    """Use one distinct, reviewed table and verify its relationship to the submitted source."""
    folder = root / slot / f"{turn:02d}" / arm
    manifest = land["audit"]["manifest"](folder, False)
    doc = read(folder / "result.json")
    if doc["protocol"] != land["audit"]["VOXEL"]:
        raise ValueError("Unexpected protocol")
    fetch = evidence(folder, slot, turn)
    report = doc["review"]
    medium = report["requirements"]["medium"]
    tables = {}
    for path in medium["evidence"]:
        if path.endswith("/landmarks.csv"):
            tables.setdefault(manifest[path], path)
    if not tables or "homes.json" not in report["evidence_digest"]:
        return None
    if len(tables) != 1:
        raise ValueError("Choose the house table explicitly when several surveys are available")
    path = next(iter(tables.values()))
    lot = fetch("homes.json")
    rows = fetch(path)
    land["town_sample"](folder, rows, read(folder / "source.json"))
    points = {}
    surfaces = {}
    names = {}
    if slot == "e05" and arm == "three":
        prefix = path.removesuffix(".csv")
        surfaces = intersections(
            rows, fetch(prefix + "-intersections.json"), fetch(prefix + "-geometry.json")["mesh_objects"]
        )
    for row in rows:
        group = row["group"]
        if not re.fullmatch("(?:home|side|wall|front)[1-5]", group):
            continue
        key = (group, *land["point"](row), *land["point"](row, "d"))
        if key in points:
            raise ValueError(f"Duplicate house query {key}")
        hit = land["measured"](row, arm)
        if slot == "e05" and arm == "vm":
            if bool(row["object"]) != (hit is not None):
                raise ValueError("Object label disagrees with ray")
            names[key] = row["object"]
        points[key] = land["point"](row, "hit_") if hit is not None else None
    return {
        "arm": arm,
        "slot": slot,
        "sites": lot["placements"],
        "points": points,
        "path": path,
        "surfaces": surfaces,
        "names": names,
    }


def compare(first, current):
    if first is None or current is None:
        return {"available": False}
    if (first["slot"], first["arm"]) != (current["slot"], current["arm"]):
        raise ValueError("Different creation")
    a, b = first["points"], current["points"]
    common = a.keys() & b.keys()
    distances = {k: math.dist(a[k], b[k]) for k in common if a[k] is not None and b[k] is not None}
    flags = [
        dict(
            group=key[0],
            origin=key[1:4],
            direction=key[4:],
            before=a[key],
            after=b[key],
            distance_m=distances[key],
            original_object=first.get("names", {}).get(key),
            current_object=current.get("names", {}).get(key),
            current_intersections=current.get("surfaces", {}).get(key),
        )
        for key in sorted(distances)
        if distances[key] >= 0.03
    ]
    return dict(
        available=True,
        unchanged_sites=sum(site in current["sites"] for site in first["sites"]),
        both_hit=len(distances),
        both_missed=sum(a[k] is None and b[k] is None for k in common),
        lost=sum(a[k] is not None and b[k] is None for k in common),
        gained=sum(a[k] is None and b[k] is not None for k in common),
        new_rays=len(b.keys() - a.keys()),
        missing_rays=len(a.keys() - b.keys()),
        different_points=flags,
        max_m=max(distances.values(), default=None),
    )


def deeper_rows(replay, rays, files, probe):
    """Check the file hashes and all visible hits in an additional saved-player replay."""
    if replay["files"] != files or replay["probe"] != probe:
        raise ValueError("Different player or observer")
    stacks = {}
    for row, ray in zip(replay["rows"], rays, strict=True):
        key = (row["key"], *row["origin"], *row["direction"])
        stack = row["intersections"]
        length = math.hypot(*row["direction"])
        if tuple(ray) != key or key in stacks or length <= 0 or len(stack) != min(32, row["count"]):
            raise ValueError("Different replay ray or return count")
        previous = 0
        for obs in stack:
            distance = obs["distance"]
            expected = [
                x + dx * distance / length for x, dx in zip(row["origin"], row["direction"], strict=True)
            ]
            if not previous <= distance <= length + 1e-5 or not math.dist(obs["point"], expected) <= 1e-4:
                raise ValueError("Replay point outside the segment or out of order")
            previous = distance
        stacks[key] = [item["distance"] for item in stack]
    return stacks


def facade_replay(root, turn, first, current):
    """Inspect apparent changes behind foreground detail without discarding first hits."""
    path = root / "e05" / f"{turn:02d}" / "three"
    fetch = evidence(path, "e05", turn)
    observer = read(path / "result.json")["review"]["evidence_digest"]["facades/observer.js"]
    rays = fetch("facades/rays.json")
    stacks = []
    for n, table in ((1, first), (turn, current)):
        source = read(root / "e05" / f"{n:02d}" / "three/source.json")
        files = {p: source["dist/" + p]["sha256"] for p in ("alder.js", "index.html")}
        replay = fetch(f"facades/turn-{n}.json")
        if replay["turn"] != n:
            raise ValueError("Different archived request")
        stack = deeper_rows(replay, rays, files, observer)
        fronts = {k for k in table["points"] if k[0].startswith("front")}
        if {k for k in stack if k[0].startswith("front")} != fronts:
            raise ValueError("Different set of frontage rays")
        for key in fronts:
            recorded = [v["distance"] for v in table["surfaces"][key]]
            if recorded != stack[key][:4]:
                raise ValueError("Archived and repeated intersections differ")
        stacks.append(stack)
    a, b = stacks
    shared = []
    for key in a:
        if not key[0].startswith("front") or not a[key] or not b[key]:
            continue
        matches = [old for old in a[key] if any(abs(old - new) < 0.00001 for new in b[key])]
        shared.append(
            {
                "group": key[0],
                "origin": key[1:4],
                "original_first_m": a[key][0],
                "current_first_m": b[key][0],
                "common_hits_m": matches,
            }
        )
    support = fetch("network/floor-support.csv")
    extra = []
    for point in support:
        if not point["hit_y"] or abs(float(point["hit_y"]) - float(point["foot_y"])) <= 0.30:
            continue
        y = float(point["foot_y"])
        key = (f"road-{point['frame']}", float(point["x"]), y + 0.65, float(point["z"]), 0, -1.4, 0)
        hits = b[key]
        if not hits or abs(y + 0.65 - hits[0] - float(point["hit_y"])) > 1e-5:
            raise ValueError("Different road hit")
        extra.append(
            dict(frame=int(point["frame"]), distances_m=hits, heights_above_feet_m=[0.65 - v for v in hits])
        )
    return {"fronts": shared, "road": extra}


def series(root, slot, arm):
    items = sorted((root / slot).glob(f"[0-9][0-9]/{arm}/result.json"))
    first = None
    for i, record in enumerate(items, 1):
        if record.parent.parent.name != f"{i:02d}":
            raise ValueError("Missing request in continuing town")
        current = load(root, slot, i, arm)
        if i == 1:
            first = current
        report = compare(first, current)
        if (slot, arm, i) == ("e05", "three", 2) or (
            (slot, arm) == ("e05", "three")
            and "facades/rays.json" in read(record)["review"]["evidence_digest"]
        ):
            report["saved_player_replay"] = facade_replay(root, i, first, current)
        yield dict(
            slot=slot,
            arm=arm,
            turn=i,
            table=current["path"] if current else None,
            **report,
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--town", choices=SLOTS)
    parser.add_argument("--json", action="store_true", help="Include every changed point and ray")
    args = parser.parse_args()
    towns = (args.town,) if args.town else SLOTS
    rows = [row for slot in towns for arm in ("vm", "three") for row in series(HERE / "results", slot, arm)]
    if not rows:
        parser.error("No published requests for this town")
    if args.json:
        print(json.dumps(rows, allow_nan=False, indent=2))
        return
    columns = {
        "Same sites": "unchanged_sites",
        "Both hit": "both_hit",
        "Both missed": "both_missed",
        "Lost": "lost",
        "Gained": "gained",
        "Removed": "missing_rays",
        "Added": "new_rays",
    }
    print("Town  Arm     Step", *columns, ">=3cm   Max (m)")
    for r in rows:
        label = f"{r['slot']}   {r['arm']:5} {r['turn']:6}"
        if not r["available"]:
            print(label, "  No comparable table")
            continue
        maximum = f"{r['max_m']:.5f}" if r["max_m"] is not None else "unknown"
        print(
            label,
            *(str(r[k]).rjust(len(title)) for title, k in columns.items()),
            f"{len(r['different_points']):5} {maximum:>9}",
        )
    print(
        "All comparisons use the initial request in the same town. Inspect changed hits in context before drawing conclusions."
    )


if __name__ == "__main__":
    main()
