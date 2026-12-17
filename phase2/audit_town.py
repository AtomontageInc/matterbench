"""Recheck the approach and road circuits in the first Brindle Vale and Alderbeck submissions.

Read only the recorded paths. These observations cannot establish the appearance of a
house or whether the inputs were appropriate. See the accompanying frames and scripts.
"""

from pathlib import Path
import math
import runpy

HERE = Path(__file__).resolve().parent
checks = runpy.run_path(str(HERE / "audit_village.py"))
routes = checks["ROUTES"]
same = checks["same_coordinates"]
number = routes["finite"]


def intermediate(points, raw, observations):
    """Match every intermediate ground query to its two surrounding guest poses."""
    samples = iter(zip(raw, observations, strict=True))
    for a, b in zip(points, points[1:]):
        p, q = map(routes["location"], (a, b))
        count = math.ceil(math.hypot(p[0] - q[0], p[2] - q[2]) / 0.3)
        for i in range(1, count):
            key = f"span-{a['frame']}-{i}"
            row, measurement = next(samples, (None, None))
            if (
                row is None
                or row["group"] != key
                or measurement["sample"] != key
                or row["hit_y"] != measurement["hit_y"]
            ):
                raise ValueError(f"Bad intermediate observation {key}")
            x, y, z = [s + (t - s) * i / count for s, t in zip(p, q)]
            same([measurement[k] for k in ("x", "foot_y", "z")], [x, y, z], key)
            same([row[k] for k in ("x", "y", "z", "dx", "dy", "dz")], [x, y + 0.65, z, 0, -1.4, 0], key)
    if next(samples, None) is not None:
        raise ValueError("Unmatched intermediate sample")
    return routes["support"](observations)


def lower(points, indices, rows):
    """Recheck the separate shorter probes beneath each high first hit."""
    supported = 0
    for i, r in zip(indices, rows, strict=True):
        p = points[i]
        key = "low-" + p["frame"]
        if r["group"] != key:
            raise ValueError("Wrong follow-up frame")
        y = number(p["y"])
        same(
            [r[k] for k in ("x", "y", "z", "dx", "dy", "dz")], [p["x"], y + 0.24, p["z"], 0, -0.54, 0], key
        )
        if r["hit_y"] and abs(number(r["hit_y"]) - y) <= 0.30:
            supported += 1
    return supported


def loop(points, steps):
    """Check that the recorded controller visited every waypoint in order."""
    if not points or points[0]["leg"] != "spawn" or int(points[0]["frame"]) != 0:
        raise ValueError("No initial position")
    previous = -1
    leg = None
    ends = {}
    for point in points:
        frame = int(point["frame"])
        if frame <= previous or abs(number(point["seconds"]) - frame / 60) > 1e-5:
            raise ValueError("Actor timeline")
        if point["leg"] in ends and point["leg"] != leg:
            raise ValueError("Repeated leg")
        leg = point["leg"]
        ends[leg] = point
        previous = frame
    if list(ends) != ["spawn"] + [name for name, _, _ in steps]:
        raise ValueError("Unexpected itinerary")
    return max(math.hypot(number(ends[k]["x"]) - x, number(ends[k]["z"]) - z) for k, x, z in steps)


def spans(points, center, north, south, half_width):
    """Count complete bank-to-bank passes within one deck corridor, in either direction."""
    if north >= south or half_width <= 0:
        raise ValueError("Invalid bridge corridor")
    found = []
    start = None
    previous = None
    for p in points:
        x, _, z = routes["location"](p)
        if previous is not None and math.hypot(x - previous[0], z - previous[1]) > 0.5:
            start = None
        previous = x, z
        if abs(x - center) > half_width:
            start = None
            continue
        bank = -1 if z <= north else 1 if z >= south else 0
        if bank:
            if start and start[0] != bank:
                found.append((start[1], int(p["frame"])))
            start = bank, int(p["frame"])
    return found


def report(folder, tag, turn=1):
    hosted = folder.name == "vm"
    eye = 1.67 if hosted else 1.66
    load = checks["evidence"](folder, "e04", turn)
    points = load(tag + "/positions.csv")
    if hosted and tag in ("network", "cross"):
        result = routes["walk"](points)
        error = loop(points, load(tag + "/plan.json")["steps"])
        print(f"  Separate actor, maximum endpoint error {error:.3f} m.")
    else:
        stream = load(tag + ("/touch.json" if hosted else "/route.csv"))
        result = checks["check_positions"](points, stream, eye, hosted)
    probes = load(tag + "/floor-support.csv")
    rays = checks["batch"](load, tag + "/route-rays")
    support, obstacles = checks["support"](points, probes, rays, eye)
    print(
        f"  {tag}  {result['length_m']:.2f} m walked, {result['net_displacement_m']:.2f} m net. "
        f"{support['within_30cm']}/{support['observed']} floor hits within 30 cm, "
        f"{len(obstacles)} head hits."
    )
    if hosted and tag == "walk":
        middle = intermediate(points, load("walk/between.csv"), load("walk/between-support.csv"))
        print(f"  {middle['within_30cm']}/{middle['observed']} intermediate locations within 30 cm.")
    if not hosted and tag == "circuit":
        indices = support["inspect_indices"]
        count = lower(points, indices, load("wheel/below.csv"))
        print(f"  {count}/{len(indices)} shorter probes found support. First hits retained above.")
    if turn == 2 and tag == "cross":
        specs = (
            [(0, 13.4, 20.7, 1.3), (-10.3, 12.7, 21.6, 1.1)]
            if hosted
            else [(0, 6.99, 19.01, 1.71), (-16.7, 6.99, 19.01, 1.39)]
        )
        for spec in specs:
            print(f"  Crossings at x = {spec[0]} m, first and last frames {spans(points, *spec)}.")
    return result, support, obstacles


def main():
    root = HERE / "results/e04/01"
    print("Brindle Vale. Live guest approach and separate controller circuit.")
    for tag in ("walk", "network"):
        report(root / "vm", tag)
    print("Alderbeck. Keyboard routes with controlled animation time, including early stops.")
    for tag in ("walk", "network", "approach", "loop", "circuit"):
        report(root / "three", tag)
    second = HERE / "results/e04/02"
    if (second / "vm/result.json").is_file() and (second / "three/result.json").is_file():
        print("Request two. Guest approach followed by separate controller crossings in Brindle Vale.")
        for tag in ("walk", "cross"):
            report(second / "vm", tag, 2)
        print("Alderbeck. Keyboard crossings.")
        report(second / "three", "cross", 2)


if __name__ == "__main__":
    main()
