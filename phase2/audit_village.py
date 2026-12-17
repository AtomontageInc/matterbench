"""Recheck the Fishing Village walks and geometry from the recorded observations.

The door plane and width of each building are located from its construction
source. A plane crossing is a geometric observation. Check the original inputs,
the approach, the opening, intervening walls and the interior view separately.
This script does not award passes.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
ROUTES = runpy.run_path(str(HERE / "routes.py"))
number = ROUTES["finite"]


def evidence(folder, slot, turn=1):
    data = json.loads((folder / "result.json").read_text(encoding="utf-8"))
    if (data["slot"], data["kind"], data["turn"]) != (slot, folder.name, turn):
        raise ValueError("Unexpected checkpoint")
    files = data["review"]["evidence_digest"]

    def load(name):
        expected = files[name]
        raw = (folder / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError(f"Evidence mismatch for {name}")
        if name.endswith(".json"):
            return json.loads(raw)
        return list(csv.DictReader(raw.decode("utf-8").splitlines()))

    return load


def local_position(row, site):
    """Metres across the entry and outward from its front plane."""
    theta = number(site["yaw"])
    dx = number(row["x"]) - number(site["x"])
    dz = number(row["z"]) - number(site["z"])
    across = dx * math.cos(theta) - dz * math.sin(theta)
    outward = dx * math.sin(theta) + dz * math.cos(theta) - number(site["depth"]) / 2
    return across, outward


def entrance(points, site, half_opening=0.8):
    """Find measured room positions after moving inward across the front plane.

    The centreline band avoids counting side walls, windows and corners.
    Interpolating a lateral offset between two positions at the front plane
    never supplies a new observation inside the room.
    """
    depth = number(site["depth"])
    width = number(site["width"])
    if depth <= 0 or width <= 0 or not points:
        raise ValueError("Missing or invalid footprint or route")
    coords = [local_position(p, site) for p in points]
    if math.hypot(*local_position(dict(zip(("x", "z"), site["door"])), site)) > 1e-5:
        raise ValueError(f"Door centre disagrees with footprint of {site['key']}")
    approach = (
        min(math.hypot(u, v) for u, v in coords if v >= 0) if any(v >= 0 for u, v in coords) else None
    )
    crossings = []
    inside = []
    inward = False
    for i, ((u, v), (x, z)) in enumerate(zip(coords, coords[1:]), 1):
        if v >= 0 > z:
            lateral = u + (x - u) * v / (v - z)
            inward = abs(lateral) <= half_opening
            if inward:
                crossings.append((int(points[i - 1]["frame"]), int(points[i]["frame"]), lateral))
        if z >= 0 or z <= -depth or abs(x) > width / 2:
            inward = False
        if inward and z < -0.8:
            inside.append((int(points[i]["frame"]), -z))
    return dict(approach_m=approach, crossings=crossings, inside=inside)


def same_coordinates(actual, expected, label):
    if (
        len(actual) != len(expected)
        or math.dist(tuple(map(number, actual)), tuple(map(number, expected))) > 2e-5
    ):
        raise ValueError(f"Coordinate mismatch at {label}")


def check_positions(points, stream, eye_height, hosted):
    """Use recorded camera positions for both the live guest and controlled replay."""
    eyes = {}
    if hosted:
        for index, step in enumerate(stream["steps"]):
            if "reading" in step:
                eyes[index] = step["reading"]
    else:
        eyes = {int(r["frame"]): r for r in stream}
        if len(eyes) != len(stream):
            raise ValueError("Repeated frame in camera stream")
    previous, seconds = -1, -1
    for p in points:
        i = int(p["frame"])
        if i <= previous or number(p["seconds"]) <= seconds:
            raise ValueError("Route must be in time order")
        if i not in eyes:
            raise ValueError(f"No recorded camera for frame {i}")
        row = eyes[i]
        same_coordinates(
            [row[k] for k in ("x", "y", "z")], [p["x"], number(p["y"]) + eye_height, p["z"]], str(i)
        )
        previous, seconds = i, number(p["seconds"])
    return ROUTES["walk"](points)


def support(points, probes, rays, eye_height):
    """Check all measured endpoints. Exclude any additional probes between them."""
    if len(points) != len(probes) or len(rays) < len(points):
        raise ValueError("Floor count differs from recorded route")
    for p, q, r in zip(points, probes, rays):
        frame = str(p["frame"])
        if frame != str(q["frame"]) or r["group"] != "foot-" + frame:
            raise ValueError("Floor sample is for a different frame")
        same_coordinates([q["x"], q["foot_y"], q["z"]], ROUTES["location"](p), frame)
        same_coordinates(
            [r[k] for k in ("x", "y", "z", "dx", "dy", "dz")],
            [p["x"], number(p["y"]) + 0.65, p["z"], 0, -1.4, 0],
            frame,
        )
        if q["hit_y"] != r["hit_y"]:
            raise ValueError("Recorded floor differs from raw ray")
    heads = rays[len(points) :]
    segments = [
        (a, b)
        for a, b in zip(points, points[1:])
        if math.dist(ROUTES["location"](a), ROUTES["location"](b)) > 0.0001
    ]
    if len(segments) != len(heads):
        raise ValueError("Unexpected number of clearance rays")
    for (a, b), r in zip(segments, heads):
        key = "head-" + str(a["frame"])
        if r["group"] != key:
            raise ValueError("Unexpected start of a clearance ray")
        same_coordinates(
            [r[k] for k in ("x", "y", "z", "dx", "dy", "dz")],
            [
                a["x"],
                number(a["y"]) + eye_height,
                a["z"],
                *(number(b[k]) - number(a[k]) for k in ("x", "y", "z")),
            ],
            key,
        )
    return ROUTES["support"](probes), [r["group"] for r in heads if r["hit_y"] != ""]


def surfaces(rows, plan):
    """Summarize above-ground hits. These counts do not identify editable geometry by themselves."""
    g = number(plan["ground"])
    for site in plan["sites"]:
        groups = [site["key"] + "-" + k for k in ("roof", "side", "jamb")]
        selected = [r for r in rows if r["group"] in groups]
        hits = sum(r["hit_y"] != "" and number(r["hit_y"]) > g + 0.45 for r in selected)
        print(f"  {site['name']}   {hits}/{len(selected)} roof or wall rays above ground")
    for name in ("pier", "boat1", "boat2", "boat3", "square"):
        selected = [r for r in rows if r["group"].split("-")[0] == name]
        levels = [number(r["hit_y"]) for r in selected if r["hit_y"] != ""]
        range_text = f"{min(levels):.2f} to {max(levels):.2f} m" if levels else "no hit"
        print(f"  {name}   {len(levels)}/{len(selected)} hits   world Y {range_text}")


def batch(load, name):
    """Read only recorded ray batches, in the order sent to the engine."""
    try:
        return load(name + ".csv")
    except KeyError:
        pass
    out = []
    for i in range(128):
        try:
            out.extend(load(f"{name}-{i}.csv"))
        except KeyError:
            if not out:
                raise
            break
    return out


def describe(points, plan):
    print("  Distances to the centre of each front door use only the recorded exterior points.")
    for site in plan["sites"]:
        part = entrance(points, site)
        closest = part["approach_m"]
        approach = "unobserved" if closest is None else f"{closest:.2f} m"
        deepest = max((d for _, d in part["inside"]), default=0.0)
        print(
            f"  {site['name']}   approach {approach}   inward crossings {len(part['crossings'])}   depth inside {deepest:.2f} m"
        )


def moorings(rows, plan):
    """Report observed pivot height at the three traced positions, relative to the waterline."""
    water = number(plan["water"])
    boats = plan["boats"]
    if len(boats) != 3 or len({(p["x"], p["z"]) for p in boats}) != 3:
        raise ValueError("Expected three different boat positions")
    values = []
    for i, site in enumerate(boats, 1):
        trace = [p for p in rows if number(p["boat"]) == i]
        if len(trace) < 2:
            raise ValueError("At least two boat measurements are needed")
        stamps = [number(p["seconds"]) for p in trace]
        if any(a >= b for a, b in zip(stamps, stamps[1:])):
            raise ValueError("Boat observations must be in time order")
        for p in trace:
            same_coordinates((site["x"], site["z"]), (p["x"], p["z"]), "boat " + str(i))
        heights = [number(p["y"]) - water for p in trace]
        visible = sum(number(p["bodies"]) > 0 and number(p["active"]) == 1 for p in trace)
        values.append(
            dict(
                boat=i,
                low=min(heights),
                high=max(heights),
                samples=len(trace),
                active=visible,
                seconds=stamps[-1] - stamps[0],
            )
        )
    if sum(v["samples"] for v in values) != len(rows):
        raise ValueError("Unexpected boat number")
    return values


def deck_interval(miss, rows):
    """Measure the nearest pair of supported offsets around a recorded miss."""
    group = miss["group"]
    if miss["hit_y"] != "" or len(rows) != 95:
        raise ValueError(f"Expected a missed ray and full sample set for {group}")
    supported = []
    for i, row in enumerate(rows):
        if i < 93:
            offset = i - 46
            label = f"{group}-step-{offset}"
            x, z = number(miss["x"]), number(miss["z"]) + offset / 100
        else:
            side = -1 if i == 93 else 1
            label = f"{group}-side-{side}"
            x, z = number(miss["x"]) + 0.2 * side, number(miss["z"])
        if row["group"] != label:
            raise ValueError(f"Wrong order in plank scan for {group}")
        same_coordinates(
            [row[k] for k in ("x", "y", "z", "dx", "dy", "dz")],
            [x, miss["y"], z, 0, -1.4, 0],
            label,
        )
        if i < 93 and row["hit_y"] != "" and abs(number(row["hit_y"]) - (number(miss["y"]) - 0.65)) <= 0.3:
            supported.append(i - 46)
    if 0 in supported:
        return 0
    before = max((i for i in supported if i < 0), default=None)
    after = min((i for i in supported if i > 0), default=None)
    return after - before if before is not None and after is not None else None


def between_samples(points, rows):
    """Check separately sampled positions along each straight leg of the guest walk."""
    it = iter(rows)
    for a, b in zip(points, points[1:]):
        dx, dz = (number(b[k]) - number(a[k]) for k in ("x", "z"))
        if min(abs(dx), abs(dz)) > 0.025:
            continue
        n = math.ceil(math.hypot(dx, dz) / 0.6)
        for i in range(1, n):
            key = f"span-{a['frame']}-{i}"
            row = next(it, None)
            if row is None or row["group"] != key:
                raise ValueError(f"Missing intermediate probe {key}")
            same_coordinates(
                [row[k] for k in ("x", "y", "z", "dx", "dy", "dz")],
                [
                    number(a["x"]) + dx * i / n,
                    number(a["y"]) + 0.65,
                    number(a["z"]) + dz * i / n,
                    0,
                    -1.4,
                    0,
                ],
                key,
            )
    if next(it, None) is not None:
        raise ValueError("Unexpected intermediate probes")
    return [row for row in rows if row["hit_y"] == ""]


def layers_below(points, probes, indices, rows):
    """Revisit high first hits without replacing the original observations."""
    expected = {str(points[i]["frame"]): i for i in indices}
    if set(expected) != {str(r["frame"]) for r in rows}:
        raise ValueError("Layer frames differ from the original misses")
    covered = []
    for frame, i in expected.items():
        levels = []
        p = points[i]
        for r in rows:
            if str(r["frame"]) == frame:
                same_coordinates(ROUTES["location"](r), ROUTES["location"](p), frame)
                levels.append(number(r["hit_y"]))
        if abs(levels[0] - number(probes[i]["hit_y"])) > 1e-4 or levels != sorted(levels, reverse=True):
            raise ValueError("Layer heights disagree with first hit or ray order")
        if any(abs(y - number(p["y"])) <= 0.30 for y in levels[1:]):
            covered.append(frame)
    return covered


def followups(load, hosted, points, floor, height):
    if hosted:
        rays = batch(load, "guest-check/route-rays")[: len(points)]
        additional = batch(load, "guest-check/between")
        misses = between_samples(points, additional)
        print(f"  Intermediate rays   {len(additional) - len(misses)}/{len(additional)} hits")
        for miss in [r for r in rays if r["hit_y"] == ""] + misses:
            key = miss["group"]
            gap = deck_interval(miss, load(f"deck/{key}.csv"))
            distance = "no bracket" if gap is None else f"{gap} cm"
            print(f"  Pier   {key}   spacing of nearest supported samples across miss   {distance}")
    else:
        original = load("walk/floor-support.csv")
        indices = floor["inspect_indices"]
        covered = layers_below(points, original, indices, load("layers/layers.csv"))
        print(f"  Deeper hit within 30 cm at {len(covered)}/{len(indices)} positions under review")
        for tag, path in [("central", points), ("east", load("east/positions.csv"))]:
            if tag == "east":
                check_positions(path, load("east/route.csv"), height, False)
            res, blocked = support(
                path, load(f"{tag}/floor-support.csv"), batch(load, f"{tag}/route-rays"), height
            )
            print(
                f"  {tag}   {res['within_30cm']}/{len(path)} first hits within 30 cm   {len(blocked)} eye intersections"
            )


def read_v01(root=HERE / "results/v01/01"):
    for arm in ("vm", "three"):
        hosted = arm == "vm"
        load = evidence(root / arm, "v01")
        base = "native" if hosted else "walk"
        trace = "guest" if hosted else "walk"
        checks = "guest-check" if hosted else "walk"
        print("Virtual Matter live guest" if hosted else "Three.js keyboard replay")
        plan = load(f"{base}/plan.json")
        height = number(plan["eye_height"])
        points = load(f"{trace}/positions.csv")
        stream = load(f"{trace}/touch.json" if hosted else f"{trace}/route.csv")
        walk = check_positions(points, stream, height, hosted)
        print(
            f"  {walk['samples']} camera observations    {walk['length_m']:.2f} m along the recorded points"
        )
        floor, obstacles = support(
            points, load(f"{checks}/floor-support.csv"), batch(load, f"{checks}/route-rays"), height
        )
        print(f"  Floor within 30 cm at {floor['within_30cm']}/{floor['observed']} observations")
        print(
            f"  No hit at {floor['no_hit']} observations    larger differences at {floor['outside_30cm']}"
        )
        print(f"  Intersections at eye height on {len(obstacles)} segments", *obstacles)
        for boat in moorings(load("fleet/moorings.csv" if hosted else "walk/moorings.csv"), plan):
            print(
                f"  Boat {boat['boat']}   {boat['active']}/{boat['samples']} active   {boat['seconds']:.2f} s   pivot relative to water {boat['low']:+.3f} to {boat['high']:+.3f} m"
            )
        followups(load, hosted, points, floor, height)
        describe(points, plan)
        surfaces(batch(load, f"{base}/landmarks"), plan)


if __name__ == "__main__":
    read_v01()
