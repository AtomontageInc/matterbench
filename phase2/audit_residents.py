"""Recompute the observed motion of each E04 resident from a saved build.

In Virtual Matter a sample describes the live guest's moving jacket volume.
The player frames are needed to check visibility. An active part may be behind
a wall or out of view. In Three.js the additional sightline check uses the
first opaque hit on the projected body. Distances are horizontal spans, which
are lower bounds on travel. They do not measure a complete circuit.
"""

from collections import defaultdict
from itertools import combinations
import math
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
checks = runpy.run_path(str(HERE / "audit_village.py"))
number = checks["number"]


def span(points):
    return max((math.dist(a, b) for a, b in combinations(points, 2)), default=0.0)


def observe(rows, hosted):
    """Use guest object positions and world matrices, independent of camera motion."""
    tracks = defaultdict(dict)
    samples = {}
    for p in rows:
        if hosted and p["part"] != "Jacket":
            continue
        name, shot, clock = p["name"], p["shot"], number(p["clock"])
        if not name or not shot or samples.setdefault(shot, clock) != clock:
            raise ValueError("Missing subject or inconsistent clock for one observation")
        history = tracks[name]
        if shot in history or (history and clock <= next(reversed(history.values()))[0]):
            raise ValueError("Duplicate or unordered resident reading")
        if hosted:
            included = p["active"] == p["voxel"] == "1" and number(p["meshes"]) == 0
        else:
            count = number(p["visible_rays"])
            if not 0 <= count <= number(p["in_frustum"]) <= 3 or not count.is_integer():
                raise ValueError("Invalid ray counts")
            included = count > 0 and number(p["meshes"]) > 0 and number(p["triangles"]) > 0
        history[shot] = clock, (number(p["x"]), number(p["z"])), included
    result = {}
    for name, history in tracks.items():
        seen = [point for _, point, included in history.values() if included]
        result[name] = dict(
            samples=len(history),
            elapsed=max(t for t, _, _ in history.values()) - min(t for t, _, _ in history.values()),
            positions=span([point for _, point, _ in history.values()]),
            observed=len(seen),
            observed_span=span(seen),
        )
    # Points on one rigid body keep their separation when it turns on level ground.
    # Compare horizontal distances only at simultaneous observations.
    offsets = {}
    for a, b in combinations(sorted(tracks), 2):
        points = []
        for shot in tracks[a].keys() & tracks[b].keys():
            _, (x1, z1), active1 = tracks[a][shot]
            _, (x2, z2), active2 = tracks[b][shot]
            if active1 and active2:
                points.append((x1 - x2, z1 - z2))
        distances = [math.hypot(x, z) for x, z in points]
        offsets[a, b] = len(points), max(distances, default=0) - min(distances, default=0)
    return result, offsets


def report(turn):
    root = HERE / "results/e04" / f"{turn:02d}"
    print(f"Request {turn}")
    for arm in ("vm", "three"):
        load = checks["evidence"](root / arm, "e04", turn)
        tracks, offsets = observe(load("residents/people.csv"), arm == "vm")
        test = "active jackets" if arm == "vm" else "clear sightlines"
        print(f"{arm}    {test}")
        for name, r in tracks.items():
            print(
                f"  {name}    {r['observed']}/{r['samples']} samples, "
                f"{r['observed_span']:.2f} m span. All positions span {r['positions']:.2f} m "
                f"over {r['elapsed']:.1f} game seconds."
            )
        for (a, b), (count, distance) in offsets.items():
            if count > 1:
                print(f"  {a} and {b}    {count} shared samples, separation varied by {distance:.2f} m.")


def main():
    for turn in (5, 6, 7, 8, 9, 10):
        report(turn)


if __name__ == "__main__":
    main()
