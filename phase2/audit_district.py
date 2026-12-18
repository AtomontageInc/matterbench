"""Recheck the connection between each town and its additional buildings.

Distances are horizontal metres from the documented footprint. Windows can
account for missed wall probes. An occupied point alone cannot identify a
building. Compare these readings with the construction source and guest views.
"""

from pathlib import Path
import math
import runpy

HERE = Path(__file__).resolve().parent
town = runpy.run_path(str(HERE / "audit_town.py"))
village = town["checks"]
number = town["number"]


def local_position(row, site):
    dx = number(row["x"]) - number(site["x"])
    dz = number(row["z"]) - number(site["z"])
    c = math.cos(number(site["a"]))
    s = math.sin(number(site["a"]))
    return dx * c - dz * s, dx * s + dz * c


def approach(points, site):
    """Minimum distance to the whole footprint at a similar floor level."""
    half_w = number(site["w"]) / 2
    half_d = number(site["d"]) / 2
    if half_w <= 0 or half_d <= 0:
        raise ValueError("Invalid building dimensions")
    gap = math.inf
    for p in points:
        if abs(number(p["y"]) - number(site["base"])) > 1.5:
            continue
        u, v = local_position(p, site)
        gap = min(gap, math.hypot(max(0, abs(u) - half_w), max(0, abs(v) - half_d)))
    return gap


def footprint_queries(site):
    """Reconstruct the eleven probes from the measured plan, including the complete front."""
    width, depth, y = map(number, (site["w"], site["d"], site["base"]))
    c, s = math.cos(number(site["a"])), math.sin(number(site["a"]))

    def world(u, v):
        return number(site["x"]) + u * c + v * s, number(site["z"]) - u * s + v * c

    name = site["name"]
    for du, dv in [(0, 0), (0.21, 0), (-0.21, 0), (0, 0.21), (0, -0.21)]:
        x, z = world(du * width, dv * depth)
        yield [name + "-roof", x, y + 21, z, 0, -18.95, 0]
    for side in (-1, 1):
        for height in (0.91, 2.38):
            x, z = world(side * (width / 2 + 0.94), 0)
            tx, tz = world(side * (width / 2 - 0.8), 0)
            yield [name + "-side", x, y + height, z, tx - x, 0, tz - z]
        x, z = world(side * width * 0.29, depth / 2 + 0.83)
        tx, tz = world(side * width * 0.29, depth / 2 - 0.68)
        yield [name + "-front", x, y + 1.24, z, tx - x, 0, tz - z]


def sails(load):
    axes = []
    anchor = None
    for i in range(3):
        (part,) = load(f"buildings/sail-{i}.csv")
        if (
            part["part"] != "Vale Sails V4x1"
            or part["meshes"] != "0"
            or any(part[key] != "1" for key in ["active", "volume", "nonempty", "editable"])
        ):
            raise ValueError("Missing or unexpected windmill geometry")
        pos = town["routes"]["location"](part)
        if anchor is None:
            anchor = pos
        town["same"](pos, anchor, "sail axle")
        axis = tuple(number(part["right_" + k]) for k in ("x", "y", "z"))
        if abs(math.hypot(*axis) - 1) > 0.0001 or abs(axis[0]) > 0.0001:
            raise ValueError("Unexpected sail axis")
        axes.append(axis)
    return [
        math.degrees(math.acos(max(-1, min(1, math.fsum(x * y for x, y in zip(a, b, strict=True))))))
        for a, b in zip(axes, axes[1:])
    ]


def availability(load, guest="journey"):
    """The original nonempty column maps a missing data handle and a false flag to zero."""

    def named(rows):
        result = {r["part"]: r for r in rows}
        if len(result) != len(rows) or not result:
            raise ValueError("Missing or repeated volume")
        return result

    actors = named(load("walk/assigned.csv"))
    server = named(load("native/parts.csv"))
    if set(actors) != set(server):
        raise ValueError("Different object selections")
    summary = {}
    for side, lookup in [("guest", actors), ("server", server)]:
        summary[side] = dict(
            nonempty=sum(int(r["nonempty"]) for r in lookup.values()),
            origin=sum(math.hypot(*town["routes"]["location"](r)) < 1e-5 for r in lookup.values()),
        )
        for when in ["before", "after"]:
            by_name = named(load(f"{guest}/{when}-{side}.csv"))
            if set(by_name) != set(lookup):
                raise ValueError("Mismatched follow-up sample")
            flags = {}
            for r in by_name.values():
                if r["object"] != "present" or r["voxelData"] != "present":
                    raise ValueError("Missing named object or component")
                if r["data"] == "nil":
                    flag = "no data handle"
                elif r["data"] != "present":
                    flag = "unknown"
                else:
                    flag = r["hasAnyVoxels"]
                flags[flag] = flags.get(flag, 0) + 1
            summary[side][when] = flags
    return summary


def counters(load):
    """Repeat the two open storefront probes at three heights in each business."""
    first = load("buildings/structures.csv")
    follow = load("counters/counter.csv")
    if len(follow) != 12:
        raise ValueError("Incomplete panel measurements")
    panels = {}
    for i, building in enumerate(("kite", "press")):
        front = [r for r in first if r["group"] == building + "-front"]
        for j, (part, h) in enumerate((("panel", 0.76), ("opening", 1.81), ("upper", 3.07))):
            start = i * 6 + j * 2
            key = f"{building}-{part}"
            hits = 0
            for original, row in zip(front, follow[start : start + 2], strict=True):
                if row["group"] != key:
                    raise ValueError("Unexpected counter probe")
                position = ("x", "z", "dx", "dy", "dz")
                town["same"]([row[k] for k in position], [original[k] for k in position], key)
                town["same"]([row["y"]], [80 + h], key)
                if row["hit_y"]:
                    if (
                        row["kind"] != "3"
                        or row["flag_editable"] != "1"
                        or math.hypot(
                            number(row["x"]) - number(row["hit_x"]), number(row["y"]) - number(row["hit_y"])
                        )
                        > 0.004
                        or not 0 <= (number(row["hit_z"]) - number(row["z"])) / number(row["dz"]) <= 1
                    ):
                        raise ValueError("Unexpected hit in counter probe")
                    hits += 1
            panels[key] = hits
    return panels


def maps(steps):
    """Match the visible camera movements to the two screen layouts and their tap sequences."""
    changes = {}
    for layout in ("portrait", "landscape"):
        keys = ["town", "copper", "back", "resume", "reset"]
        sequence = [
            s for s in steps if s["step"].startswith(layout + "-") and s["step"].split("-", 1)[1] in keys
        ]
        if [s["step"] for s in sequence] != [layout + "-" + k for k in keys]:
            raise ValueError("Incomplete map sequence")
        poses = []
        for step in sequence:
            reading = step["reading"]
            loc = town["routes"]["location"](reading)
            (tap,) = step["args"]["actions"]
            w, h = number(reading["width"]), number(reading["height"])
            if (
                (layout == "portrait") != (w < h)
                or tap["op"] != "tap"
                or not (0 <= number(tap["x"]) < w and 0 <= number(tap["y"]) < h)
            ):
                raise ValueError("Expected tap inside emulated screen")
            poses.append(loc)
        change = math.dist(poses[0], poses[1])
        changes[layout] = dict(
            change_m=change,
            return_error_m=math.dist(poses[0], poses[2]),
            reset_error_m=math.dist(poses[3], poses[4]),
            copper=[s["reading"]["copper"] for s in sequence],
            overview=[s["reading"]["overview"] for s in sequence],
        )
    return changes


def buildings(plans, records, points, hosted):
    """Reconcile every ray with the plan. Keep misses in each denominator."""
    groups = {}
    expected_queries = [query for site in plans["sites"] for query in footprint_queries(site)]
    if not expected_queries:
        raise ValueError("No sites")
    for query, row, expected_query in zip(plans["queries"], records, expected_queries, strict=True):
        label, *ray = query
        if row["group"] != label or expected_query[0] != label:
            raise ValueError("Mismatched probe label")
        town["same"](ray, expected_query[1:], label)
        actual = [number(row[k]) for k in ("x", "y", "z", "dx", "dy", "dz")]
        town["same"](actual, ray, label)
        groups.setdefault(label, []).append(row)
        if not row["hit_y"]:
            if any(row[key] for key in ["hit_x", "hit_z", "distance"]):
                raise ValueError("Incomplete miss")
            continue
        hit = tuple(number(row["hit_" + k]) for k in ("x", "y", "z"))
        start = actual[:3]
        delta = tuple(actual[3:])
        weight = math.fsum((h - s) * u for h, s, u in zip(hit, start, delta, strict=True)) / math.fsum(
            u * u for u in delta
        )
        closest = tuple(s + max(0, min(1, weight)) * u for s, u in zip(start, delta, strict=True))
        if math.dist(closest, hit) > 0.004 or abs(number(row["distance"]) - math.dist(start, hit)) > 0.004:
            raise ValueError("Hit outside planned segment")
    result = {}
    for site in plans["sites"]:
        key = site["name"]
        if key in result:
            raise ValueError("Duplicate building")
        counts = {}
        for suffix, expected in [("roof", 5), ("side", 4), ("front", 2)]:
            label = key + "-" + suffix
            rows = groups.get(label, [])
            if len(rows) != expected:
                raise ValueError("Missing or repeated building probes")
            heights = []
            for row in rows:
                if not row["hit_y"]:
                    continue
                if hosted:
                    if row["kind"] != "3" or row["flag_editable"] != "1":
                        raise ValueError("No editable volume at reported hit")
                elif not row["mesh"]:
                    raise ValueError("No mesh at reported hit")
                height = number(row["hit_y"]) - number(site["base"])
                if height < (2.04 if suffix == "roof" else 0.45):
                    raise ValueError("Unexpected low surface")
                heights.append(height)
            counts[suffix] = (len(heights), expected)
        result[key] = dict(gap=approach(points, site), probes=counts)
    return result


def connection(load, hosted, tag):
    points = load(tag + "/positions.csv")
    if hosted:
        summary = town["routes"]["walk"](points)
        if town["loop"](points, load(tag + "/plan.json")["steps"]) > 0.09:
            raise ValueError("Route stopped before a guest waypoint")
    else:
        summary = village["check_positions"](points, load(tag + "/route.csv"), 1.66, False)
        ends = {}
        last = None
        for p in points:
            key = p["leg"]
            if key != last and key in ends:
                raise ValueError("Repeated leg")
            ends[key] = p
            last = key
        route = load(tag + "/plan.json")["steps"]
        if list(ends) != [key for key, _, _ in route]:
            raise ValueError("Unexpected itinerary")
        for key, x, z in route:
            if math.hypot(number(ends[key]["x"]) - number(x), number(ends[key]["z"]) - number(z)) > 0.31:
                raise ValueError("Route stopped before a keyboard waypoint")
    spawn = (0, 19.65 if hosted else 18.1)
    if math.hypot(number(points[0]["x"]) - spawn[0], number(points[0]["z"]) - spawn[1]) > 0.1:
        raise ValueError("Route must start in the original town")
    rays = village["batch"](load, tag + "/route-rays")
    floors, obstacles = village["support"](
        points, load(tag + "/floor-support.csv"), rays, 1.67 if hosted else 1.66
    )
    return points, summary, floors, obstacles


def exceptions(load, tag="district"):
    path = load(tag + "/floor-support.csv")
    wanted = {
        "foot-" + row["frame"]
        for row in path
        if not row["hit_y"] or abs(number(row["foot_y"]) - number(row["hit_y"])) > 0.3
    }
    original = village["batch"](load, tag + "/route-rays")
    wanted.update(row["group"] for row in original if row["group"].startswith("head-") and row["hit_y"])
    return original, wanted


def repeat_fair(load, tag="district", replay="district-check"):
    original, wanted = exceptions(load, tag)
    if not wanted:
        return {}
    repeated = town["repeat_guest"](
        original, load(replay + "/plan.json"), load(replay + "/replay.csv"), tag
    )
    if wanted != set(repeated):
        raise ValueError("Missing or unexpected fair rechecks")
    return repeated


def repeat_row(load, tag="district", replay="street"):
    """Match the original walk and its replay before drawing inferences from later hits."""
    original, wanted = exceptions(load, tag)
    if not wanted:
        return {}
    queries = load(replay + "/plan.json")["queries"]
    given = {r[0] for r in queries}
    if given != wanted or len(given) != len(queries):
        raise ValueError("Missing or repeated street probe")
    before = {r["group"]: r for r in original}
    for key, *query in queries:
        row = before[key]
        town["same"](query, [row[k] for k in ("x", "y", "z", "dx", "dy", "dz")], key)
    positions = load(tag + "/positions.csv")
    path = load(tag + "/route.csv")
    frames = {int(p["frame"]) for p in positions}
    if frames != {int(r["frame"]) for r in path[: len(positions)]}:
        raise ValueError("Unexpected frame set")
    replayed = load(replay + "/route.csv")
    if len(replayed) < len(positions):
        raise ValueError("Short replay")
    for a, b in zip(path[: len(positions)], replayed[: len(positions)], strict=True):
        if a["frame"] != b["frame"] or a["held"] != b["held"]:
            raise ValueError("Mismatched keyboard replay")
        cols = ("seconds", "x", "y", "z", "look_x", "look_y", "look_z")
        town["same"]([a[k] for k in cols], [b[k] for k in cols], a["frame"])
    groups = {key: {} for key in wanted}
    for row in load(replay + "/intersections.json"):
        key = row["group"]
        when = row["when"]
        if key not in groups or when not in ("arrival", "near", "end") or when in groups[key]:
            raise ValueError("Duplicate or unknown measurement")
        f = int(key.split("-")[1])
        now = int(row["frame"])
        expected = f + int(key.startswith("head-"))
        if (
            (when == "near" and now != expected)
            or (when == "arrival" and now >= expected)
            or (when == "end" and now <= expected)
        ):
            raise ValueError("Intersections at the wrong frame")
        if now not in frames:
            raise ValueError("Missing camera in replay")
        p = before[key]
        start = [number(p[k]) for k in ("x", "y", "z")]
        direction = [number(p[k]) for k in ("dx", "dy", "dz")]

        def distance(hit):
            coord = town["routes"]["location"](hit)
            fraction = math.fsum(
                (h - s) * u for h, s, u in zip(coord, start, direction, strict=True)
            ) / math.fsum(u * u for u in direction)
            projection = [s + max(0, min(1, fraction)) * u for s, u in zip(start, direction, strict=True)]
            if math.dist(projection, coord) > 0.0001:
                raise ValueError("Off-segment intersection")
            return fraction

        depths = list(map(distance, row["hits"]))
        if depths != sorted(depths):
            raise ValueError("Hits out of order")
        groups[key][when] = row
    result = {}
    for key, g in sorted(groups.items()):
        if set(g) != {"arrival", "near", "end"}:
            raise ValueError("Incomplete repeat")
        near = g["near"]["hits"]
        end = g["end"]["hits"]
        first = before[key]
        difference = (
            math.dist(town["routes"]["location"](end[0]), [number(first["hit_" + k]) for k in "xyz"])
            if end
            else None
        )
        repeated = bool(end) and number(end[0]["face"]) == number(first["face"])
        if key.startswith("head-"):
            result[key] = dict(
                at_crossing=len(near),
                doors_at_end=bool(end) and all(v["door"] for v in end),
                open=g["near"]["open"],
                same_face=repeated,
                difference_m=difference,
            )
        else:
            floor = number(first["y"]) - 0.65
            result[key] = dict(
                near_support=any(abs(number(v["y"]) - floor) <= 0.3 for v in near),
                later_support=any(abs(number(v["y"]) - floor) <= 0.3 for v in end),
                later_actor=end[0]["walker"] if end else "",
                same_face=repeated,
                difference_m=difference,
            )
    return result


def attempts(load, tags=("sidewalk", "sidewalk-b", "sidewalk-c")):
    """Include the shorter route that stopped before reaching Copper Row."""
    result = {}
    for tag in tags:
        positions = load(tag + "/positions.csv")
        keys = load(tag + "/route.csv")
        observation = village["check_positions"](positions, keys, 1.66, False)
        rays = village["batch"](load, tag + "/route-rays")
        floors, heads = village["support"](positions, load(tag + "/floor-support.csv"), rays, 1.66)
        target = load(tag + "/plan.json")["steps"][-1]
        at = positions[-1]
        gap = math.hypot(number(at["x"]) - target[1], number(at["z"]) - target[2])
        stopped = at["leg"] == "stopped"
        if not stopped:
            connection(load, False, tag)
        replay = repeat_row(load, tag, tag + "-check")
        result[tag] = dict(
            length=observation["length_m"],
            gap=gap,
            stopped=stopped,
            heads=heads,
            supported=floors["within_30cm"],
            total=floors["observed"],
            rechecks=replay,
        )
    return result


def inspect(load, hosted, tag="district", construction=None):
    if construction is None:
        construction = "buildings" if hosted else "district"
    points, summary, floors, obstacles = connection(load, hosted, tag)
    probes = buildings(
        load(construction + "/buildings.json"), load(construction + "/structures.csv"), points, hosted
    )
    extra = sails(load) if hosted else maps(load("map/touch.json")["steps"])
    return summary, floors, obstacles, probes, extra


def report(turn, arm, tag="district", construction=None):
    load = village["evidence"](HERE / "results" / "e04" / f"{turn:02d}" / arm, "e04", turn)
    hosted = arm == "vm"
    summary, floors, obstacles, probes, extra = inspect(load, hosted, tag, construction)
    print(
        f"E04 request {turn}, {arm}. {summary['length_m']:.2f} m, largest step {summary['largest_sample_gap_m']:.3f} m."
    )
    print(
        f"  {floors['within_30cm']}/{floors['observed']} floor hits within 30 cm, {len(obstacles)} head hits."
    )
    if turn in (8, 9, 10):
        repeats = repeat_fair(load) if hosted else repeat_row(load)
        if not hosted:
            approaches = attempts(load) if turn == 8 else attempts(load, ("sidewalk-c",))
            for name, details in approaches.items():
                print(f"  Approach {name}   {details}")
        for key, row in repeats.items():
            print(f"  Repeat {key}   {row}")
    for name, r in probes.items():
        marks = ", ".join(f"{k} {hits}/{total}" for k, (hits, total) in r["probes"].items())
        print(f"  {name}   {r['gap']:.3f} m from footprint, {marks}.")
    if hosted:
        if turn in (8, 9, 10):
            print("  Component availability by observer", availability(load))
            print("  Additional storefront hits out of two per height", counters(load))
        print(
            "  Angular separation of successive windmill sail readings in degrees",
            *[round(v, 2) for v in extra],
        )
    else:
        for layout, r in extra.items():
            print(
                f"  {layout} map moved {r['change_m']:.2f} m, return error {r['return_error_m']:.3f} m. Copper Row states {r['copper']}."
            )


if __name__ == "__main__":
    report(8, "vm")
    report(8, "three")
    report(9, "vm")
    report(9, "three")
    report(10, "vm")
    report(10, "three")
