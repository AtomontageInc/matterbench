"""Recheck the V03 fishing villages using measured walks, boat positions and geometry.

No submitted program is executed here. The trial record supplies digests for all
measurements used below. The visible details still require inspection.
"""

import math
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
G = runpy.run_path(str(HERE / "audit_gullhaven.py"))
A = G["A"]
num = A["number"]
same = A["same_coordinates"]


def route(load, plan, tag, hosted):
    """Distinguish a point just outside a front door from crossing into the room."""
    key = tag + "-check" if hosted else tag
    points = load(f"{tag}/positions.csv")
    stream = load(f"{tag}/touch.json" if hosted else f"{tag}/route.csv")
    eye = plan["eye_height"]
    walk = A["check_positions"](points, stream, eye, hosted)
    probes = load(f"{key}/floor-support.csv")
    rays = A["batch"](load, f"{key}/route-rays")
    floor, hits = A["support"](points, probes, rays, eye)
    print(
        f"  {tag}   {walk['length_m']:.2f} m   first surfaces within 30 cm {floor['within_30cm']}/{floor['observed']}   eye segments with hits {len(hits)}"
    )
    spans = None
    if hosted:
        more = A["batch"](load, key + "/between")
        misses = A["between_samples"](points, more)
        levels = {int(r["frame"]): num(r["y"]) for r in points}
        within = sum(
            bool(r["hit_y"]) and abs(num(r["hit_y"]) - levels[int(r["group"].split("-")[1])]) <= 0.30
            for r in more
        )
        spans = dict(samples=len(more), misses=len(misses), supported=within)
        print(
            f"  Straight segments   {within}/{len(more)} intermediate probes within 30 cm of the starting floor height. {len(misses)} misses."
        )
    sites = doors(points, plan)
    return dict(walk=walk, floor=floor, heads=hits, spans=spans, sites=sites)


def doors(points, plan):
    square = plan["square"]

    def nearest(pt):
        return min(math.hypot(num(p["x"]) - pt[0], num(p["z"]) - pt[1]) for p in points)

    print(
        f"  Closest point to pier start {nearest(plan['pier']):.2f} m and to square centre {nearest(square):.2f} m"
    )
    visits = {}
    for site in plan["sites"]:
        r = A["entrance"](points, site)
        approach = r["approach_m"]
        depth = max((y for _, y in r["inside"]), default=0.0)
        outside = f"{approach:.2f} m" if approach is not None else "unobserved"
        print(
            f"  {site['name']}   nearest outside {outside}   inward crossings {len(r['crossings'])}   greatest depth {depth:.2f} m"
        )
        visits[site["key"]] = r
    return visits


def boats(load, plan, hosted):
    """A surface hit alone cannot tell a hull from the water beneath it."""
    path = "server" if hosted else "walk"
    rows = load(f"{path}/moorings.csv")
    summaries = A["moorings"](rows, plan)
    water = num(plan["water"])
    probes = A["batch"](load, ("native" if hosted else "walk") + "/landmarks")
    for item in summaries:
        i = item["boat"]
        site = plan["boats"][i - 1]
        for r in rows:
            if num(r["boat"]) != i:
                continue
            up = math.hypot(*(num(r["up_" + k]) for k in "xyz"))
            if abs(up - 1) > 0.001:
                raise ValueError("Invalid boat orientation")
        deck = [r for r in probes if r["group"] == f"boat{i}-deck"]
        hull = [r for r in probes if r["group"] == f"boat{i}-hull"]
        if len(deck) != 5 or len(hull) != 4:
            raise ValueError("Incomplete boat samples")
        for group in (deck, hull):
            if len({(num(r["x"]), num(r["z"])) for r in group}) != len(group):
                raise ValueError("Repeated boat sample")
        for r in deck + hull:
            if math.hypot(num(r["x"]) - num(site["x"]), num(r["z"]) - num(site["z"])) > 2:
                raise ValueError("Probe outside boat station")
        high = sum(bool(r["hit_y"]) and num(r["hit_y"]) > water + 0.05 for r in deck)
        sides = sum(bool(r["hit_y"]) and num(r["hit_y"]) > water + 0.05 for r in hull)
        item.update(deck=high, hull=sides)
        print(
            f"  Boat {i}   active {item['active']}/{item['samples']}   pivot height above water {item['low']:.3f} to {item['high']:.3f} m   hits above water at deck {high}/5 and sides {sides}/4"
        )
    return summaries


def orbit(load, tag):
    """Compare the map, orbit, return and reset to the recorded camera stream."""
    result = load(f"{tag}/overview.json")
    stream = load(f"{tag}/route.csv")
    rows = {int(r["frame"]): r for r in stream}
    if not stream or list(rows) != sorted(int(r["frame"]) for r in stream):
        raise ValueError("Missing or out-of-order camera frames")
    names = ("walk", "map", "orbit", "back", "reset")
    previous = -1
    for name in names:
        state = result[name]
        key = state["frame"]
        if key <= previous or key not in rows:
            raise ValueError("No matching view frame")
        same(state["eye"], [rows[key][k] for k in "xyz"], name)
        previous = key
    origin = [num(rows[min(rows)][k]) for k in "xyz"]
    values = [
        math.dist(result[left]["eye"], result[right]["eye"])
        for left, right in (("orbit", "map"), ("back", "walk"))
    ]
    values.append(math.dist(result["reset"]["eye"], origin))
    same(values, [result[k] for k in ("motion_m", "return_error_m", "reset_error_m")], "orbit")
    print(
        f"  {tag}   orbit {values[0]:.2f} m   return error {values[1]:.3f} m   reset error {values[2]:.3f} m"
    )
    return values


def tower(load, plan):
    """Check the two short jamb probes against the outer radius of the lower tower.

    In the submitted houses.js, the lowest 32-sided cylinder is centred at
    y=0.999 above the foot, height 2.002, lower radius 1.85 and upper radius
    1.72. Even its enclosing circular cross-section misses the two endpoints.
    """
    site = next(site for site in plan["sites"] if site["key"] == "light")
    rows = [r for r in load("walk/landmarks.csv") if r["group"] == "light-jamb"]
    if len(rows) != 2:
        raise ValueError("Expected both tower jamb samples")
    gaps = []
    for r in rows:
        x = num(r["x"]) - site["x"]
        z = num(r["z"]) - site["z"]
        h = num(r["y"]) - site["base_y"]
        end = z + num(r["dz"])
        if r["hit_y"] or int(r["intersections"]) != 0 or num(r["dx"]) or num(r["dy"]) or not 0 < end < z:
            raise ValueError("Unexpected tower jamb trace")
        if not -0.002 <= h <= 2:
            raise ValueError("Jamb height outside tower base")
        radius = 1.85 - 0.13 * (h + 0.002) / 2.002
        gaps.append(math.hypot(x, end) - radius)
    print(
        "  Tower jamb endpoints beyond the circular section in mm", *[round(gap * 1000, 2) for gap in gaps]
    )
    return gaps


def planks(load, tag="guest"):
    """Report support on each side of a miss, keeping the original ray."""
    original = []
    directory = "planks" if tag == "guest" else tag + "-planks"
    scans = [("native/landmarks", "pier")] if tag == "guest" else []
    scans.extend([(f"{tag}-check/between", "span-"), (f"{tag}-check/route-rays", "foot-")])
    for path, group in scans:
        for i, row in enumerate(A["batch"](load, path)):
            if row["group"].startswith(group) and not row["hit_y"] and num(row["z"]) > 0:
                original.append((dict(source=path, index=i), row))
    if [key for key, _ in original] != load(f"{directory}/locations.json"):
        raise ValueError("Pier scan does not match the recorded misses")
    gaps = []
    for i, (_, miss) in enumerate(original, 1):
        gap = A["deck_interval"](miss, load(f"{directory}/station-{i}.csv"))
        print(f"  Pier near z = {num(miss['z']):.3f} m   sampled support interval in cm {gap}")
        gaps.append(gap)
    return gaps


def touch_entries(load, plan, hosted):
    """Use the two touch walks to check independently recorded door crossings."""
    observed = {}
    for layout in ("portrait", "landscape"):
        key = f"touch-{layout}"
        track = load(f"action/{layout}-positions.csv" if hosted else f"{key}/positions.csv")
        stream = load("action/touch.json" if hosted else f"{key}/route.csv")
        A["check_positions"](track, stream, plan["eye_height"], hosted)
        sites = [site["key"] for site in plan["sites"] if A["entrance"](track, site)["inside"]]
        print(f"  {layout} touch walk inside   {', '.join(sites) or 'none'}")
        observed[layout] = sites
    return observed


def read_pair(root=HERE / "results/v03/01"):
    for arm in ("vm", "three"):
        hosted = arm == "vm"
        print("Virtual Matter" if hosted else "Three.js")
        load = A["evidence"](root / arm, "v03")
        plan = G["geometry"](load, hosted)
        boats(load, plan, hosted)
        touch_entries(load, plan, hosted)
        if hosted:
            route(load, plan, "guest", True)
            route(load, plan, "orchard", True)
            planks(load)
            planks(load, "orchard")
            continue
        tower(load, plan)
        for tag in ("walk", "lane"):
            stats = route(load, plan, tag, False)
            inspect = stats["floor"]["inspect_indices"]
            if inspect:
                covered = A["layers_below"](
                    load(f"{tag}/positions.csv"),
                    load(f"{tag}/floor-support.csv"),
                    inspect,
                    load(f"layers/{tag}.csv"),
                )
                print(f"  {tag}   lower surfaces near the feet {len(covered)}/{len(inspect)}")
        for tag in ("lane", "touch-portrait", "touch-landscape"):
            orbit(load, tag)


if __name__ == "__main__":
    read_pair()
