"""Recheck the roads, bridges and cellars of Brindle Vale and Alderbeck.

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


def passages(points, entrances, ground):
    """Find continuous floor-to-floor journeys through the lower galleries.

    Use foot coordinates and surveyed room centres, independent of waypoint names
    and in-game labels. A large step breaks the trace. Count at least five metres
    in one stretch with both ends of each step at least three metres below ground.
    """
    trips = []
    previous = room = None
    last_frame = -1
    deep = longest = 0.0
    for row in points:
        frame = int(row["frame"])
        if frame <= last_frame:
            raise ValueError("Non-increasing frames")
        last_frame = frame
        x, y, z = position = routes["location"](row)
        if previous is not None:
            if math.dist(previous, position) > 0.65:
                room = None
                deep = longest = 0.0
            elif max(y, previous[1]) <= ground - 3:
                deep += math.hypot(previous[0] - x, previous[2] - z)
                longest = max(longest, deep)
            else:
                deep = 0.0
        previous = position
        if abs(y - ground) > 0.48:
            continue
        found = [k for k, (u, v) in entrances.items() if math.hypot(x - u, z - v) <= 2.45]
        if len(found) != 1:
            room = None
        else:
            if room and room[0] != found[0] and longest >= 5:
                trips.append((room[0], found[0], room[1], frame, longest))
            room = (found[0], frame)
        deep = longest = 0.0
    return trips


def cellar_steps(probes):
    """Require every unusual hit to fall on the submitted stairs or landings."""
    offsets, outside = cellar_observations(probes)
    if outside:
        raise ValueError(f"Outside the stair and landing region at frame {outside[0]}")
    return offsets


def cellar_observations(probes):
    """Compare the largest eye offsets to the submitted stair slope and hall floors.

    The guest smooths eye height after each step. This second check keeps all
    original distances and compares each floor hit to the unsmoothed target.
    """
    stairs = [(0, -15, 0), (-11, -8, 32), (11, -8, -32)]
    offsets = []
    outside = []
    for p in probes:
        height = number(p["hit_y"])
        if abs(number(p["foot_y"]) - height) <= 0.30:
            continue
        for x, z, angle in stairs:
            c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
            dx, dz = number(p["x"]) - x, number(p["z"]) - z
            u, v = dx * c - dz * s, dx * s + dz * c
            if abs(u) < 0.695 and -7.65 < v <= 0.36:
                target = 80.2 - 4.86 * min(1.0, (0.36 - v) / 5.5)
            elif abs(u) < 0.695 and 0.36 < v <= 0.65:
                target = 80.18
            else:
                continue
            offsets.append(abs(height - target))
            break
        else:
            outside.append(p["frame"])
    return offsets, outside


def repeat_guest(original, plan, recast, tag):
    """Count clear or supported readings during repeated live ray casts."""
    lookup = {p["group"]: p for p in original}
    result = {}
    for route, key, *query in plan["rays"]:
        if route != tag:
            continue
        if key in result or key not in lookup:
            raise ValueError("Duplicate or unknown guest probe")
        row = lookup[key]
        same(query, [row[k] for k in ("x", "y", "z", "dx", "dy", "dz")], key)
        seen = [r for r in recast if r["route"] == route and r["group"] == key]
        if len(seen) < 2:
            raise ValueError("Missing second observation")
        good = 0
        parts = set()
        for i, p in enumerate(seen):
            if int(p["sample"]) != i or (i and number(p["time"]) <= number(seen[i - 1]["time"])):
                raise ValueError("Invalid sample order")
            if key.startswith("head-"):
                ok = p["kind"] == "0" and not p["hit_y"]
            else:
                ok = (
                    p["editable"] == "1"
                    and p["kind"] == "3"
                    and abs(number(p["hit_y"]) - (number(row["y"]) - 0.65)) <= 0.30
                )
            good += int(ok)
            if p["object"]:
                parts.add(p["object"])
        result[key] = good, len(seen), sorted(parts)
    return result


def recheck_square(original, plan, recast):
    """Require the original 0.1 mm match on every high hit."""
    observed = square_observations(original, plan, recast)
    if any(error > 0.0001 for name, error in observed.values()):
        raise ValueError("High hit did not recur at the same height")
    return {key: name for key, (name, error) in observed.items()}


def square_observations(original, plan, recast):
    """Report vertical differences even if a resident has moved slightly on replay.

    A face index alone cannot establish that the same object was present.
    Check the paving under it and the same location earlier and later.
    """
    repeated = moving_surface_recheck(original, plan, recast)
    if any(not match for _, _, match in repeated.values()):
        raise ValueError("High hit did not recur on a resident with the same face index")
    return {key: (name, error) for key, (name, error, _) in repeated.items()}


def moving_surface_recheck(original, plan, recast):
    """Report changed face indices as disagreements, even if the same ground is visible.

    The first probe did not identify a resident. Only the replay identifies
    what is above the paving. This cannot identify the original object.
    """
    queries = {k: xyz for k, *xyz in plan["queries"]}
    if not queries or len(queries) != len(plan["queries"]):
        raise ValueError("Missing or repeated square ray")
    rays = {p["group"]: p for p in original if p["group"] in queries}
    if set(rays) != set(queries):
        raise ValueError("Unknown segment in square replay")
    result = {}
    for key, ray in rays.items():
        xyz = [number(ray[k]) for k in ("x", "y", "z", "dx", "dy", "dz")]
        if queries[key] != xyz or xyz[3:] != [0.0, -1.4, 0.0]:
            raise ValueError("Square replay differs from saved downward probe")
        floor_y = xyz[1] - 0.65
        if number(ray["hit_y"]) <= floor_y + 0.3:
            raise ValueError("Original probe did not hit a high surface")
        hits = [p for p in recast if p["group"] == key]
        for stage in ("arrival", "end", "later"):
            parts = [p for p in hits if p["shot"] == stage]
            if not parts or [int(p["order"]) for p in parts] != list(range(len(parts))):
                raise ValueError("Missing or unordered intersections")
            heights = [number(p["hit_y"]) for p in parts]
            if heights != sorted(heights, reverse=True):
                raise ValueError("Intersections out of depth order")
            if stage == "end":
                first = parts[0]
                if not first["resident"] or heights[0] <= floor_y + 0.3:
                    raise ValueError("High hit did not recur on a resident")
                result[key] = (
                    first["resident"],
                    abs(heights[0] - number(ray["hit_y"])),
                    first["face"] == ray["face"],
                )
            surface = next((p for p in parts if not p["resident"]), None)
            if surface is None or abs(number(surface["hit_y"]) - floor_y) > 0.3:
                raise ValueError("No supporting surface at this position")
            if stage != "end" and parts[0]["resident"]:
                raise ValueError("Resident still obscures this probe")
    return result


def report(folder, tag, turn=1):
    hosted = folder.name == "vm"
    eye = 1.67 if hosted else 1.66
    load = checks["evidence"](folder, "e04", turn)
    points = load(tag + "/positions.csv")
    if hosted and tag in ("network", "cross", "passage"):
        result = routes["walk"](points)
        error = loop(points, load(tag + "/plan.json")["steps"])
        mode = "Separate actor" if turn < 3 else "Guest movement function"
        print(f"  {mode}, maximum endpoint error {error:.3f} m.")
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
        if turn >= 6 and middle["inspect_indices"]:
            original = load("walk/between.csv")
            repeat = repeat_guest(
                original, load("between/plan.json"), load("between/replay.csv"), "between"
            )
            expected = {original[i]["group"] for i in middle["inspect_indices"]}
            if set(repeat) != expected:
                raise ValueError("Missing or unexpected intermediate rechecks")
            for key, (good, n, names) in repeat.items():
                print(f"  {key}    {good}/{n} repeats supported. Observed on replay: {', '.join(names)}.")
    if not hosted and tag == "circuit":
        indices = support["inspect_indices"]
        count = lower(points, indices, load("wheel/below.csv"))
        print(f"  {count}/{len(indices)} shorter probes found support. First hits retained above.")
    outside = []
    if hosted and tag == "passage" and turn >= 7:
        _, outside = cellar_observations(probes)
        print(f"  Wider ground offsets outside stairs or landings at frames {outside}.")
    if (
        hosted
        and turn in (5, 6, 7, 8, 9, 10)
        and (outside or obstacles or (tag == "cross" and support["inspect_indices"]))
    ):
        repeated = repeat_guest(rays, load("clearance/plan.json"), load("clearance/replay.csv"), tag)
        expected = set(obstacles)
        expected.update("foot-" + frame for frame in outside)
        if tag != "passage":
            expected.update("foot-" + probes[i]["frame"] for i in support["inspect_indices"])
        if set(repeated) != expected:
            raise ValueError("Missing or unexpected guest rechecks")
        for key, (good, n, names) in repeated.items():
            detail = ", ".join(names) or "no occupied volumes"
            print(f"  {key}    {good}/{n} clear or supported. Observed on replay: {detail}.")
    if not hosted and tag == "cross" and turn >= 7 and support["inspect_indices"]:
        repeated = moving_surface_recheck(
            load("cross/route-rays.csv"), load("square/plan.json"), load("square/recheck.csv")
        )
        expected = {"foot-" + probes[i]["frame"] for i in support["inspect_indices"]}
        if set(repeated) != expected:
            raise ValueError("Missing or unexpected rechecks in the square")
        for key, (name, error, same) in repeated.items():
            face = "same" if same else "different"
            print(
                f"  {key}    {name} on replay, ground below. "
                f"Height difference {error * 1000:.3f} mm, {face} face index."
            )
    if not hosted and tag == "cross" and turn in (5, 6):
        high = square_observations(
            load("cross/route-rays.csv"), load("square/plan.json"), load("square/recheck.csv")
        )
        expected = {"foot-" + probes[i]["frame"] for i in support["inspect_indices"]}
        if set(high) != expected:
            raise ValueError("Unexplained square readings")
        for key, (name, error) in high.items():
            match = "within 0.1 mm" if error <= 0.0001 else "outside 0.1 mm"
            print(
                f"  {key}    {name} on replay, ground below. Height difference {error * 1000:.3f} mm, {match}."
            )
    if hosted and turn in (3, 4, 5, 6, 7, 8, 9, 10) and tag == "passage":
        offsets = cellar_steps(probes) if turn < 7 else cellar_observations(probes)[0]
        print(
            f"  {len(offsets)} wider eye offsets on stairs or landings. "
            f"Largest difference from the target floor {max(offsets, default=0):.3f} m."
        )
    if tag in ("passage", "gallery"):
        rooms = (
            {"clock": (0, -15), "loom": (-11, -8), "herb": (11, -8)}
            if hosted
            else {"mill": (-10, 4.35), "clock": (-1.6, -14), "inn": (10.7, 3.3)}
        )
        for start, end, a, b, depth in passages(points, rooms, 80 if hosted else 0):
            print(f"  {start} to {end}, frames {a}–{b}. {depth:.2f} m at least 3 m underground.")
    if turn >= 2 and tag == "cross":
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
    third = HERE / "results/e04/03"
    if all((third / arm / "result.json").is_file() for arm in ("vm", "three")):
        print("Request three. Brindle Vale keyboard approach, bridges and cellars.")
        for tag in ("walk", "cross", "passage"):
            report(third / "vm", tag, 3)
        print("Alderbeck. Bridges, stopped approach and gallery detour.")
        for tag in ("cross", "passage", "gallery"):
            report(third / "three", tag, 3)
    for turn in (4, 5, 6, 7, 8, 9, 10):
        folder = HERE / "results/e04" / f"{turn:02d}"
        if all((folder / arm / "result.json").is_file() for arm in ("vm", "three")):
            print(f"Request {turn}. Repeat the road, bridge and cellar walks.")
            for tag in ("walk", "cross", "passage"):
                report(folder / "vm", tag, turn)
            for tag in ("cross", "gallery"):
                report(folder / "three", tag, turn)


if __name__ == "__main__":
    main()
