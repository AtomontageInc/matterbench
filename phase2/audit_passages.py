"""Identify continuous underground walks between the surveyed E05 houses.

Use recorded feet and observed geometry. A gap splits a trace. Distances below
a reference plane are descriptive. Inspect the entrances, the controls and the
images for alternative routes, sloped terrain and interior transitions.
"""

import argparse
import json
import math
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
roads = runpy.run_path(str(HERE / "audit_roads.py"))
routes = roads["routes"]
location = routes["location"]
finite = routes["finite"]


def room(point, sites):
    """Match a surface-level sample strictly inside a rotated house footprint."""
    x, y, z = point
    found = []
    for site in sites:
        dx = x - site["x"]
        dz = z - site["z"]
        c, s = math.cos(site["a"]), math.sin(site["a"])
        u, v = dx * c - dz * s, dx * s + dz * c
        if (
            abs(y - site["base"]) <= 0.48
            and abs(u) < site["w"] * 0.5 - 0.35
            and abs(v) < site["d"] * 0.5 - 0.35
        ):
            found.append(site["name"])
    if len(found) > 1:
        raise ValueError("Ambiguous room")
    return found[0] if found else None


def elevation(sites):
    if not sites or len({site["name"] for site in sites}) != len(sites):
        raise ValueError("Missing or repeated house")
    levels = {finite(site["base"]) for site in sites}
    if len(levels) != 1:
        raise ValueError("Use the local ground height on uneven plots")
    return levels.pop()


def journeys(points, sites, eye):
    """A second walk begins only after the player resurfaces inside a house."""
    ground = elevation(sites)
    if finite(eye) <= 0 or len(points) < 2:
        raise ValueError("No measured walk")
    entered = []
    broken = []
    trips = []
    previous = start = None
    run = longest = under = depth = 0.0
    for p in points:
        frame = int(p["frame"])
        current = location(p)
        if previous is not None:
            if frame <= previous[0]:
                raise ValueError("Unordered frame")
            last = previous[1]
            if math.dist(current, last) > 0.65:
                broken.append(frame)
                start = None
                longest = run = under = depth = 0.0
            elif start is not None:
                step = math.hypot(current[0] - last[0], current[2] - last[2])
                if max(current[1], last[1]) + eye < ground:
                    under += step
                    run += step
                    longest = max(longest, run)
                else:
                    run = 0.0
                depth = max(depth, ground - current[1])
        previous = frame, current
        name = room(current, sites)
        if name is None:
            continue
        if not entered or entered[-1] != name:
            entered.append(name)
        if start is not None and name != start[0]:
            trips.append(
                dict(
                    origin=start[0],
                    destination=name,
                    start=start[1],
                    end=frame,
                    max_depth_m=depth,
                    longest_below_m=longest,
                    total_below_m=under,
                )
            )
        start = name, frame
        longest = run = under = depth = 0.0
    return dict(rooms_in_order=entered, split_before_frames=broken, journeys=trips)


def overhead(points, ground, eye):
    """Sample at most 48 below-grade positions, with two opposing vertical rays each."""
    lower = [p for p in points if location(p)[1] + eye < ground - 0.05]
    if len(lower) > 48:
        lower = [lower[round(i * (len(lower) - 1) / 47)] for i in range(48)]
    for p in lower:
        x, y, z = location(p)
        frame = int(p["frame"])
        start = y + eye
        end = ground + 0.47
        yield [f"up-{frame}", x, start, z, 0, end - start, 0]
        yield [f"down-{frame}", x, end, z, 0, start - end, 0]


def covers(points, ground, eye, rows, arm):
    """Distinct forward and reverse readings retain one-sided geometry and missed rays."""
    result = {}
    for expected, row in zip(overhead(points, ground, eye), rows, strict=True):
        group = expected[0]
        hit = roads["verify_ray"](row, group, expected[1:4], expected[4:], arm)
        direction, number = group.split("-")
        info = result.setdefault(int(number), {})
        info[direction] = hit[0] if hit is not None else None
    return result


def landing(fetch):
    """Measure proximity at the obstructed first view without inferring the cause."""
    steps = fetch("gold/touch.json")["steps"]
    samples = []
    for label in ("bottom-1", "bottom-2"):
        (p,) = [p for p in fetch("gold/positions.csv") if p["leg"] == label]
        (event,) = [s for s in steps if s["step"] == "desktop-" + label]
        view = event["reading"]
        x, y, z = location(p)
        pose = (x, y + 1.65, z)
        if (
            math.dist(pose, tuple(finite(view[k]) for k in "xyz")) > 1e-5
            or abs(finite(view["yaw"])) > 1e-4
            or abs(finite(view["pitch"]) + 31) > 1e-4
        ):
            raise ValueError("Unexpected view at the bottom of the stairs")
        samples.append((label, pose))
    _, (x, y, z) = samples[0]
    plan = fetch("landing/plan.json")
    if plan["step"] != "bottom-1" or math.dist(plan["xyz"], (x, y, z)) > 1e-5 or plan["aisle"] != -25.1:
        raise ValueError("Landing is unrelated to the first guest pose")
    expected = []
    for i, dx in enumerate((0, -0.3, 0.3)):
        for j, dy in enumerate((0, -0.225, 0.225)):
            for name, start, step in [("aisle", -25.1, -2.36), ("camera", z, -2), ("back", z, 1.9)]:
                expected.append((f"{name}-{i}-{j}", (x + dx, y + dy, start), (0, 0, step)))
    angle = math.radians(31)
    for label, pose in samples:
        expected.append((label, pose, (0, -3 * math.sin(angle), -3 * math.cos(angle))))
    report = {}
    for (name, origin, delta), row in zip(expected, fetch("landing/clearance.csv"), strict=True):
        hit = roads["verify_ray"](row, name, origin, delta, "vm")
        if name in ("camera-0-0", "bottom-1", "bottom-2"):
            report[name] = (
                math.dist(origin, tuple(finite(row["hit_" + k]) for k in "xyz"))
                if hit is not None
                else None
            )
    return report


def inspect(root, turn, arm, tag="passage"):
    folder = root / "e05" / f"{turn:02d}" / arm
    fetch = roads["houses"]["evidence"](folder, "e05", turn)
    sites = roads["houses"]["load"](root, "e05", turn, arm)["sites"]
    trace = roads["survey"](folder, turn, tag, sites)
    points = fetch(f"{tag}/positions.csv")
    eye = 1.65 if arm == "vm" else 1.63
    ground = elevation(sites)
    report = journeys(points, sites, eye)
    probes = list(overhead(points, ground, eye))
    rows = fetch(f"{tag}/overhead.csv") if probes else []
    measurements = covers(points, ground, eye, rows, arm)
    for trip in report["journeys"]:
        selected = [x for frame, x in measurements.items() if trip["start"] <= frame <= trip["end"]]
        trip["sampled_overhead"] = len(selected)
        trip["at_least_one_return"] = sum(any(y is not None for y in x.values()) for x in selected)
    return dict(
        **report,
        method=trace["method"],
        walk=trace["walk"],
        floor=trace["floor"],
        eye_hits=trace["hits"],
        overhead=measurements,
        landing=landing(fetch) if arm == "vm" and turn == 3 and tag == "passage" else None,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--turn", type=int, choices=range(3, 11), default=3)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    data = {a: inspect(HERE / "results", args.turn, a) for a in ("vm", "three")}
    if args.json:
        print(json.dumps(data, indent=2, allow_nan=False))
        return
    for a, r in data.items():
        print(a, r["method"], "·", " → ".join(r["rooms_in_order"]))
        print(
            f"  Gaps over 0.65 m {len(r['split_before_frames'])}, eye hits {len(r['eye_hits'])}, "
            f"floor exceptions {len(r['floor']['inspect_indices'])}"
        )
        if r["landing"]:
            print("  Supplementary guest distances in metres at the landing", r["landing"])
        for trip in r["journeys"]:
            print(
                f"  {trip['origin']} to {trip['destination']} · frames {trip['start']}–{trip['end']} · "
                f"{trip['longest_below_m']:.2f} m continuously below ground · "
                f"overhead hits {trip['at_least_one_return']}/{trip['sampled_overhead']}"
            )


if __name__ == "__main__":
    main()
