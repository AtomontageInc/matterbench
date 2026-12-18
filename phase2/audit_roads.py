"""Recheck E05 road observations against controller positions and building sites.

A camera sample, an interpolation and a simulated walker have different meanings.
A nearby door does not prove that the player entered a house.
"""

import argparse
import json
import math
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
routes = runpy.run_path(str(HERE / "routes.py"))
houses = runpy.run_path(str(HERE / "audit_houses.py"))
land = houses["land"]


def nearest(points, sites):
    """Minimum horizontal distance to a doorway centre using measured samples only."""
    found = []
    for site in sites:
        half = site["d"] / 2
        door = (site["x"] + half * math.sin(site["a"]), site["z"] + half * math.cos(site["a"]))
        distance, frame = min(
            (math.dist(door, (x, z)), int(p["frame"]))
            for p in points
            for x, _, z in [routes["location"](p)]
        )
        found.append(dict(name=site["name"], frame=frame, metres=distance))
    return found


def verify_ray(row, name, start, delta, arm):
    if (
        row["group"] != name
        or math.dist(start, land["point"](row)) > 1e-5
        or math.dist(delta, land["point"](row, "d")) > 1e-5
    ):
        raise ValueError(f"Recorded segment differs at {name}")
    hit = land["measured"](row, arm)
    if hit is not None and hit[1] > 0.01:
        raise ValueError(f"Hit outside segment at {name}")
    return hit


def verify_path(points, rays, eye, arm):
    if len(points) < 2 or len(points) > len(rays):
        raise ValueError("Missing surface samples")
    probes = []
    segments = []
    coords = [routes["location"](p) for p in points]
    for i, point in enumerate(points):
        x, y, z = coords[i]
        frame = int(point["frame"])
        if i and int(points[i - 1]["frame"]) >= frame:
            raise ValueError("Unordered samples")
        hit = verify_ray(rays[i], f"foot-{frame}", (x, y + 0.65, z), (0, -1.4, 0), arm)
        probes.append(dict(x=x, z=z, foot_y=y, hit_y=hit[0] if hit else None))
        if i + 1 < len(coords) and math.dist(coords[i], coords[i + 1]) > 0.0001:
            delta = [a - b for a, b in zip(coords[i + 1], coords[i], strict=True)]
            segments.append((f"head-{frame}", (x, y + eye, z), delta))
    blocked = []
    for row, (name, start, delta) in zip(rays[len(points) :], segments, strict=True):
        if verify_ray(row, name, start, delta, arm) is not None:
            blocked.append(name)
    return dict(
        walk=routes["walk"](points), floor=routes["support"](probes), segments=len(segments), hits=blocked
    )


def flagged(points, rays, report):
    """Select initial misses, unusually high or low returns and eye-level contacts."""
    selected = set(report["hits"])
    for i in report["floor"]["inspect_indices"]:
        selected.add(f"foot-{int(points[i]['frame'])}")
    found = {row["group"]: row for row in rays if row["group"] in selected}
    if set(found) != selected:
        raise ValueError("Missing surface observation")
    return found


def named_hits(rows, original, *, same_time):
    """Verify ray identity. A later intersection cannot identify an earlier object."""
    if len(original) != len(rows) or set(original) != {r["key"] for r in rows}:
        raise ValueError("Different set of cast segments")
    hits = {}
    for row in rows:
        key = row["key"]
        source = original[key]
        start = land["point"](source)
        delta = land["point"](source, "d")
        if tuple(row["origin"]) != start or tuple(row["direction"]) != delta:
            raise ValueError("Different segment")
        length = math.hypot(*delta)
        count = row["count"]
        stack = row["intersections"]
        if type(count) is not int or count < 0 or len(stack) != min(count, 32) or length <= 0:
            raise ValueError("Invalid intersection count")
        previous = 0
        for obs in stack:
            distance = obs["distance"]
            expected = [x + d * distance / length for x, d in zip(start, delta, strict=True)]
            if not previous <= distance <= length + 1e-5 or not math.dist(obs["point"], expected) <= 1e-4:
                raise ValueError("Out-of-order intersection or invalid position")
            previous = distance
        first = stack[0] if stack else None
        if same_time:
            if count != int(source["intersections"]) or (
                first
                and (
                    math.dist(first["point"], land["point"](source, "hit_")) > 1e-5
                    or first["face"] != int(source["face"])
                )
            ):
                raise ValueError("Original scene and immediate observation disagree")
        hits[key] = (
            None
            if first is None
            else dict(point=first["point"], object=first["object"], parents=first["parents"])
        )
    return hits


def surfaces(tag, original, files, load):
    initial = {
        k: dict(hit=bool(row["hit_y"]), object=row.get("object") or None) for k, row in original.items()
    }
    out = {"initial": initial, "repeats": {}}
    owner = f"{tag}/owners.json"
    if owner in files:
        out["immediate"] = named_hits(load(owner)["rows"], original, same_time=True)
    for path in sorted(files):
        if not path.startswith("figures-") or not path.endswith("-" + tag + "/identities.json"):
            continue
        extra = load(path)
        if extra["source"] != tag:
            raise ValueError("Different road")
        frames = []
        for r in extra["samples"]:
            elapsed = r["seconds"]
            if not math.isfinite(elapsed) or (elapsed <= frames[-1]["seconds"] if frames else elapsed != 0):
                raise ValueError("Unexpected cast time")
            frames.append(dict(seconds=elapsed, first=named_hits(r["rows"], original, same_time=False)))
        out["repeats"][path] = frames
    return out


def survey(folder, turn, tag, sites):
    arm = folder.name
    load = houses["evidence"](folder, "e05", turn)
    points = load(tag + "/positions.csv")
    files = read_files(folder)
    path = tag + "/route-rays"
    if path + ".csv" in files:
        rays = load(path + ".csv")
    else:
        pieces = [k for k in files if k.startswith(path + "-") and k.endswith(".csv")]
        rays = [r for i in range(len(pieces)) for r in load(f"{path}-{i}.csv")]
    result = verify_path(points, rays, 1.65 if arm == "vm" else 1.63, arm)
    if result["walk"] != load(tag + "/length.json") or result["floor"] != load(tag + "/floor-support.json"):
        raise ValueError(f"Route summary differs at {tag}")
    result["front_doors"] = nearest(points, sites)
    if turn >= 5:
        result["surfaces"] = surfaces(tag, flagged(points, rays, result), files, load)
    actor = arm == "vm" and tag in {"lanes", "circuit", "cross", "passage", "passage-b", "passage-c"}
    if actor and load(tag + "/plan.json")["scope"] not in {"guest", "server"}:
        raise ValueError("Missing actor environment")
    result["method"] = "separate simulated actor" if actor else "keyboard"
    return result


def read_files(folder):
    return land["read"](folder / "result.json")["review"]["evidence_digest"]


def inspect(root, turn):
    data = {}
    for arm in ("vm", "three"):
        folder = root / "e05" / f"{turn:02d}" / arm
        files = read_files(folder)
        sites = houses["load"](root, "e05", turn, arm)["sites"]
        data[arm] = {
            tag: survey(folder, turn, tag, sites)
            for tag in (
                "walk",
                "walk-b",
                "circuit",
                "lanes",
                "network",
                "banks",
                "gold",
                "cross",
                "passage",
                "passage-b",
                "passage-c",
            )
            if tag + "/positions.csv" in files
        }
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--turn", type=int, choices=range(1, 11), default=1)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    data = inspect(HERE / "results", args.turn)
    if args.json:
        print(json.dumps(data, allow_nan=False, indent=2))
        return
    for arm, runs in data.items():
        for tag, r in runs.items():
            w = r["walk"]
            floor = r["floor"]
            print(
                arm,
                tag,
                r["method"],
                f"{w['length_m']:.2f} m, net {w['net_displacement_m']:.2f} m, largest gap {w['largest_sample_gap_m']:.2f} m",
            )
            print(
                f"  Support {floor['within_30cm']}/{floor['observed']}, eye-height hits {len(r['hits'])}/{r['segments']}"
            )
            print("  Nearest sample to each door (m)", *[round(x["metres"], 2) for x in r["front_doors"]])


if __name__ == "__main__":
    main()
