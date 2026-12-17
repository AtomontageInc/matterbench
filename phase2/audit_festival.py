"""Recheck physical changes in E04's final revision. No visual preference is inferred."""

from collections import Counter
import math
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
evidence = runpy.run_path(str(HERE / "audit_village.py"))["evidence"]


def vector(values):
    xyz = tuple(float(v) for v in values)
    if len(xyz) != 3 or not all(math.isfinite(v) for v in xyz):
        raise ValueError("Invalid spatial observation")
    return xyz


def span(points):
    return max(math.dist(a, b) for a in points for b in points)


def discrepancy(start, direction, row):
    """Report coordinate disagreement in metres without silently dropping occluders."""
    xyz = vector(start)
    ray = vector(direction)
    hit = vector(row["hit_" + axis] for axis in "xyz")
    d = float(row["distance"])
    length = math.hypot(*ray)
    if length == 0 or not 0 <= d <= length + 0.002:
        raise ValueError("Hit outside segment")
    return math.dist(hit, [a + v * d / length for a, v in zip(xyz, ray)])


def crossing(load):
    plan = load("festival/plan.json")["rays"]
    rays = {(route, name): p for route, name, *p in plan}
    if len(rays) != len(plan) or Counter(r for r, _ in rays) != {"dial": 12, "bridge": 10, "path": 18}:
        raise ValueError("Expected 40 distinct rays")
    rows = load("festival/replay.csv")
    samples = {(str(i), r, n) for i in range(4) for r, n in rays}
    counts = Counter()
    errors = []
    for row in rows:
        key = row["route"], row["group"]
        obs = (row["sample"], *key)
        if obs not in samples:
            raise ValueError("Repeated or unknown observation")
        samples.remove(obs)
        counts[key[0], row["object"]] += 1
        if row["kind"] != "3" or row["editable"] != "1":
            raise ValueError("Expected a hit on an editable voxel object")
        p = rays[key]
        errors.append(discrepancy(p[:3], p[3:], row))
    if samples:
        raise ValueError("Missing casts")
    return counts, max(errors)


def layers(load):
    """Use the verified layer suffixes for the three names missed on the first attempt."""
    first = load("festival/layers-0.csv") + load("festival/revisions.csv")
    groups = [first] + [load(f"festival/layers-{step}.csv") for step in (1, 2, 3)]
    frames = []
    for rows in groups:
        objects = {r["part"]: r for r in rows}
        if len(objects) != len(rows):
            raise ValueError("Duplicate part")
        for r in rows:
            if [r[k] for k in ("active", "volume", "nonempty", "editable", "meshes")] != [
                "1",
                "1",
                "1",
                "1",
                "0",
            ]:
                raise ValueError("Layer occupancy not established")
        frames.append(objects)
    hands = ["Hours", "Minutes"]
    ducks = ["Buttercup", "Paddle", "Peep", "Puddle"]
    movers = {f"Vale {k} V4x1" for k in hands + ducks}
    if len(first) != 14 or not movers.issubset(frames[0]) or any(set(row) != movers for row in frames[1:]):
        raise ValueError("Incomplete motion series")
    positions = {}
    turns = {}
    for name in ducks + hands:
        obs = [row[f"Vale {name} V4x1"] for row in frames]
        positions[name] = span([vector([r["x"], 0, r["z"]]) for r in obs])
        if name in hands:
            a, b = [vector(r["right_" + axis] for axis in "xyz") for r in (obs[0], obs[-1])]
            if any(abs(math.hypot(*v) - 1) > 0.0001 for v in (a, b)):
                raise ValueError("Expected a unit direction")
            turns[name] = math.degrees(2 * math.asin(min(1, math.dist(a, b) / 2)))
    return len(first), positions, turns


def flight(load):
    rows = load("festival/air.json")
    if [v["label"] for v in rows] != ["day", "later", "overview", "night", "night-later", "return"]:
        raise ValueError("Incomplete day and night cycle")
    if any(b["frame"] <= a["frame"] for a, b in zip(rows, rows[1:])):
        raise ValueError("Observation order")
    for record in rows:
        birds = record["birds"]
        if len(birds) != 5 or any(len(b["wings"]) != 2 for b in birds):
            raise ValueError("Missing swallow or wing")
        if any(b["meshes"] < 1 or b["triangles"] <= 0 for b in birds + record["flags"]):
            raise ValueError("Missing scene geometry")
    birds = [r["birds"] for r in rows]
    travel = [span([vector(frame[i]["xyz"]) for frame in birds]) for i in range(5)]
    angles = [[float(frame[i]["wings"][side]) for frame in birds] for i in range(5) for side in range(2)]
    if not all(math.isfinite(a) for wing in angles for a in wing):
        raise ValueError("Invalid wing angle")
    changes = [max(wing) - min(wing) for wing in angles]
    effects = {}
    for name in ("Leaves on the breeze", "Fireflies", "Hearth smoke"):
        frames = [r["effects"][name] for r in rows]
        masks = [frame["visible"] for frame in frames]
        positions = [f["positions"] for f in frames if f["visible"]]
        if len(positions) < 2 or not positions[0] or len({len(v) for v in positions}) != 1:
            raise ValueError("Incomplete instance data")
        effects[name] = dict(
            count=len(positions[0]),
            visible=masks,
            changed=sum(span([vector(v) for v in points]) > 0.001 for points in zip(*positions)),
        )
    return travel, changes, effects


def banners(load):
    rows = load("festival/banners.csv")
    if len(rows) != 10 or {r["group"] for r in rows} != {
        f"banner-{side}-{i}" for side in ("sun", "moon") for i in range(5)
    }:
        raise ValueError("Expected five samples at each banner")
    errors = []
    for r in rows:
        if r["hit_x"]:
            errors.append(discrepancy([r[k] for k in "xyz"], [r["d" + k] for k in "xyz"], r))
    return len(errors), max(errors, default=None)


if __name__ == "__main__":
    root = HERE / "results/e04/10"
    vm = evidence(root / "vm", "e04", 10)
    web = evidence(root / "three", "e04", 10)
    print("Brindle Vale, layers, horizontal spans in metres and clock hand changes in degrees", layers(vm))
    print("Hits by feature and maximum disagreement in metres", crossing(vm))
    print("Alderbeck, swallow spans in metres, wing ranges in radians and scene effects", flight(web))
    print("Banner hits and maximum disagreement in metres", banners(web))
    print(
        "Scene measurements describe the sampled states. The visual comparison requires independent reviewers."
    )
