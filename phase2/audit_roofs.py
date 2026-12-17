"""Identify the changed first hits without replacing them or inferring preference."""

from collections import Counter
import math
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
helpers = runpy.run_path(str(HERE / "audit_festival.py"))
evidence = helpers["evidence"]
vector = helpers["vector"]
discrepancy = helpers["discrepancy"]


def measured(values):
    return [v for v in values if v["group"].startswith(("home", "side", "front"))]


def setup(row):
    return [*vector(row[k] for k in "xyz"), *vector(row["d" + k] for k in "xyz")]


def hit(row):
    return vector(row["hit_" + k] for k in "xyz")


def compare(first, last, hosted):
    if first("homes.json")["placements"] != last("homes.json")["placements"]:
        raise ValueError("Placement data changed")
    a = measured(first(("native" if hosted else "walk") + "/landmarks.csv"))
    b = measured(last(("native" if hosted else "cross") + "/landmarks.csv"))
    want = {
        kind + str(n): count
        for n in range(1, 6)
        for kind, count in [("home", 5), ("side", 4), ("front", 2)]
    }
    if Counter(r["group"] for r in a) != want:
        raise ValueError("Incomplete initial house checks")
    changed = {}
    for i, (r, s) in enumerate(zip(a, b, strict=True)):
        if r["group"] != s["group"] or math.dist(setup(r), setup(s)) > 0.00001:
            raise ValueError("Different query")
        distance = math.dist(hit(r), hit(s))
        if distance >= 0.03:
            changed[i] = distance
    return a, b, changed


def named(load, folder):
    queries = load(folder + "/plan.json")["rays"]
    plan = {(leg, name): values for leg, name, *values in queries}
    if len(plan) != len(queries):
        raise ValueError("Repeated probe label")
    readings = {}
    residuals = []
    for row in load(folder + "/replay.csv"):
        key = row["route"], row["group"]
        coords = plan[key]
        if row["kind"] != "3" or row["editable"] != "1":
            raise ValueError("Expected editable voxel data")
        residuals.append(discrepancy(coords[:3], coords[3:], row))
        if row["sample"] in readings.setdefault(key, {}):
            raise ValueError("Repeated cast")
        readings[key][row["sample"]] = row
    for key in plan:
        samples = readings.get(key, {})
        if (
            set(samples) != {"0", "1"}
            or samples["0"]["object"] != samples["1"]["object"]
            or math.dist(hit(samples["0"]), hit(samples["1"])) > 0.003
        ):
            raise ValueError("Missing or inconsistent repeated cast")
    return plan, {key: pair["0"] for key, pair in readings.items()}, max(residuals)


def tile_layers(first, last):
    a, b, changed = compare(first, last, True)
    plan, rows, first_residual = named(last, "roofs")
    inside, back, second_residual = named(last, "interior-check")
    homes = first("homes.json")["placements"]
    direct = 0
    details = {}
    for i, r in enumerate(b):
        label = r["group"] + "-" + str(i)
        key = "original", label
        if math.dist(setup(r), plan[key]) > 0.00001 or math.dist(hit(r), hit(rows[key])) > 0.003:
            raise ValueError("Repeat differs from first ray")
        target = rows[key]["object"]
        if not label.startswith("home"):
            expected = homes[int(r["group"][-1]) - 1]["name"]
            direct += target.startswith(f"Vale {expected} ")
        if i in changed:
            old = hit(a[i])
            lower = "lower", label
            upward = "upward", label
            x, _, z = setup(r)[:3]
            if (
                math.dist([x, old[1] + 0.016, z, 0, -0.8, 0], plan[lower]) > 0.00001
                or math.dist([x, old[1] - 1.6, z, 0, 2.2, 0], inside[upward]) > 0.00001
            ):
                raise ValueError("Changed interior probe location")
            name = back[upward]["object"]
            house = homes[int(r["group"][4:]) - 1]["name"]
            if (
                not name.startswith("Vale " + house + " ")
                or target != rows[lower]["object"]
                or target != "Vale Ridge Tiles V4x2"
                or float(rows[lower]["distance"]) != 0
                or float(back[upward]["distance"]) != 0
            ):
                raise ValueError("Unexpected layers at changed roof")
            details[label] = (target, name)
    reverse = "outward", "side4-47"
    path = plan["original", reverse[1]]
    check = [a + d for a, d in zip(path[:3], path[3:])] + [-d for d in path[3:]]
    if math.dist(check, inside[reverse]) > 0.00001:
        raise ValueError("Wall check is not the reverse of the original segment")
    return (
        changed,
        details,
        direct,
        rows["original", reverse[1]]["object"],
        back[reverse]["object"],
        max(first_residual, second_residual),
    )


def smoke(first, last):
    a, b, changed = compare(first, last, False)
    extra = last("festival/roofs.json")
    if len(extra["rays"]) != len(b) or [row["label"] for row in extra["samples"]] != [
        "day",
        "later",
        "return",
    ]:
        raise ValueError("Incomplete stack of roof intersections")
    top = Counter()
    shapes = set()
    layers = {}
    shifted = {}
    smoke_counts = Counter()
    for i, (query, r, s) in enumerate(zip(extra["rays"], a, b, strict=True)):
        if query[0] != r["group"] or math.dist(query[1:], setup(r)) > 0.00001:
            raise ValueError("Replayed from another position")
        for sample in extra["samples"]:
            if len(sample["hits"]) != len(b):
                raise ValueError("Not all ray paths recorded")
            hits = sample["hits"][i]
            if not hits or not all(
                0 <= cur["distance"] <= nxt["distance"] for cur, nxt in zip(hits, hits[1:])
            ):
                raise ValueError("Missing or unordered intersections")
            for item in hits:
                if (
                    math.dist(vector(item["xyz"]), setup(r)[:3])
                    > math.dist([0, 0, 0], setup(r)[3:]) + 0.00001
                ):
                    raise ValueError("Intersection beyond segment")
                row = dict(zip(("hit_x", "hit_y", "hit_z"), vector(item["xyz"])))
                row["distance"] = item["distance"]
                if discrepancy(query[1:4], query[4:], row) > 0.00001:
                    raise ValueError("Intersection off the original ray")
            nearest = hits[0]
            if nearest["name"] == "Hearth smoke":
                smoke_counts[sample["label"]] += 1
            if sample["label"] == "day":
                separation = math.dist(vector(nearest["xyz"]), hit(s))
                if separation > 0.001:
                    shifted[i] = separation
                if (
                    nearest["geometry"] != s["geometry"]
                    or nearest["mesh"] != s["mesh"]
                    or nearest["face"] != int(s["face"])
                    or str(nearest["instance"] if nearest["instance"] is not None else "") != s["instance"]
                ):
                    raise ValueError(f"Different first hit at {i}")
                top[nearest["name"]] += 1
                if i in changed:
                    shapes.add((nearest["name"], nearest["geometry"], nearest["instance"]))
            surfaces = [h for h in hits if h["name"] != "Hearth smoke"]
            if not surfaces:
                raise ValueError("No second surface")
            surface = surfaces[0]
            delta = math.dist(vector(surface["xyz"]), hit(r))
            layers[sample["label"], i] = delta
    return dict(
        changed=changed,
        first_objects=dict(top),
        shapes=sorted(shapes),
        replay_gaps_over_1mm=shifted,
        first_smoke_hits=dict(smoke_counts),
        underlying_checks=len(layers),
        largest_underlying_gap_m=max(layers.values()),
    )


if __name__ == "__main__":
    root = HERE / "results/e04"
    for arm, audit in [("vm", tile_layers), ("three", smoke)]:
        print(arm, "first hit changes in metres across 55 rays and further observations")
        print(audit(evidence(root / "01" / arm, "e04", 1), evidence(root / "10" / arm, "e04", 10)))
    print(
        "The 3 cm comparison is a diagnostic. Check original intersections, the named layers and the placements together."
    )
