"""Recheck measured movement, beam headings and floor support.

This module reads observations offline. It cannot decide whether a route used
real controls, a wall was crossed, or an amber light is actually visible.
Inspect the control traces, code and frames alongside the measurements.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path


def finite(value):
    v = float(value)
    if not math.isfinite(v):
        raise ValueError("Non-finite measurement")
    return v


def location(row):
    return tuple(finite(row[k]) for k in ("x", "y", "z"))


def walk(points):
    """Report movement of the recorded controller in metres, including its largest step."""
    xyz = [location(p) for p in points]
    if len(xyz) < 2:
        raise ValueError("At least two controller samples are required")
    steps = [math.dist(a, b) for a, b in zip(xyz, xyz[1:])]
    return {
        "samples": len(xyz),
        "length_m": math.fsum(steps),
        "largest_sample_gap_m": max(steps),
        "net_rise_m": xyz[-1][1] - xyz[0][1],
        "net_displacement_m": math.dist(xyz[0], xyz[-1]),
    }


def spaced(points, count=48):
    """Choose real controller samples near equal 3D arc lengths, preserving both endpoints.

    Do not interpolate new poses into the walk. Report distinct positions
    separately because repeated coordinates add no coverage.
    """
    if count < 2 or len(points) < 2:
        raise ValueError("Need at least two samples")
    xyz = [location(p) for p in points]
    trace = [0.0]
    for a, b in zip(xyz, xyz[1:]):
        trace.append(trace[-1] + math.dist(a, b))
    if trace[-1] <= 0:
        raise ValueError("No motion to sample")
    n = min(count, len(points))
    chosen = [0]
    for i in range(1, n - 1):
        wanted = trace[-1] * i / (n - 1)
        low = chosen[-1] + 1
        high = len(points) - (n - i)
        chosen.append(min(range(low, high + 1), key=lambda j: abs(trace[j] - wanted)))
    return chosen + [len(points) - 1]


def support(probes):
    """Compare each observed surface height with foot height at that world-space point."""
    if not probes:
        raise ValueError("Empty support sample")
    distances = []
    for p in probes:
        foot = finite(p["foot_y"])
        finite(p["x"])
        finite(p["z"])
        distances.append(abs(finite(p["hit_y"]) - foot) if p["hit_y"] not in (None, "") else None)
    return {
        "observed": len(probes),
        "distinct_locations": len({(finite(p["x"]), finite(p["foot_y"]), finite(p["z"])) for p in probes}),
        "within_30cm": sum(d is not None and d <= 0.30 + 1e-10 for d in distances),
        "no_hit": sum(d is None for d in distances),
        "outside_30cm": sum(d is not None and d > 0.30 + 1e-10 for d in distances),
        "inspect_indices": [i for i, d in enumerate(distances) if d is None or d > 0.30 + 1e-10],
    }


def spin(samples):
    """Use a horizontal projection of the actual light or beam direction.

    Angles use the shortest signed arc. An individual interval cannot resolve
    turns of half a revolution or more. Check sampling cadence against source.
    Report both net rotation and total travel so an oscillation is visible.
    """
    if len(samples) < 2:
        raise ValueError("Need more than one live beam observation")
    times = []
    angles = []
    for item in samples:
        x, z = finite(item["dx"]), finite(item["dz"])
        if math.hypot(x, z) < 1e-8:
            raise ValueError("No horizontal beam component")
        t = finite(item["seconds"])
        if times and t <= times[-1]:
            raise ValueError("Beam clock must advance")
        times.append(t)
        angles.append(math.degrees(math.atan2(x, z)))
    diffs = [math.remainder(b - a, 360) for a, b in zip(angles, angles[1:])]
    if any(abs(d) >= 180 - 1e-7 for d in diffs):
        raise ValueError("Ambiguous half rotation, inspect more samples")
    span = times[-1] - times[0]
    signed = math.fsum(diffs)
    travel = math.fsum(map(abs, diffs))
    return {
        "samples": len(times),
        "duration_s": span,
        "max_interval_s": max(b - a for a, b in zip(times, times[1:])),
        "net_degrees": signed,
        "travel_degrees": travel,
        "net_degrees_per_second": abs(signed) / span,
        "travel_degrees_per_second": travel / span,
        "at_least_one_second": span >= 1 - 1e-8,
    }


def circulation(points, center=(0, 0)):
    """Measure horizontal motion around a stated vertical axis in world metres.

    The shortest signed angle is used for each segment. Check sampling gaps,
    level changes and the actual gallery views before claiming a complete circuit.
    """
    if len(points) < 2:
        raise ValueError("Need at least two positions")
    cx, cz = map(finite, center)
    xyz = [location(row) for row in points]
    radii = [math.hypot(x - cx, z - cz) for x, _, z in xyz]
    if min(radii) <= 1e-8:
        raise ValueError("Position on axis")
    angles = [math.degrees(math.atan2(x - cx, z - cz)) for x, _, z in xyz]
    delta = [math.remainder(b - a, 360) for a, b in zip(angles, angles[1:])]
    if any(abs(d) >= 180 - 1e-7 for d in delta):
        raise ValueError("Ambiguous crossing of axis")
    return {
        "samples": len(points),
        "center_x_m": cx,
        "center_z_m": cz,
        "min_radius_m": min(radii),
        "max_radius_m": max(radii),
        "max_interval_degrees": max(map(abs, delta)),
        "net_degrees": math.fsum(delta),
        "travel_degrees": math.fsum(map(abs, delta)),
        "closure_m": math.dist(xyz[0], xyz[-1]),
        "rise_m": xyz[-1][1] - xyz[0][1],
    }


def supported_path(points, probes, requested=48):
    """Match sampled frames and coordinates with the original evenly spaced route."""
    if len(probes) != requested:
        raise ValueError("Wrong number of samples")
    indices = spaced(points, requested)
    if len(indices) != requested:
        raise ValueError("Route shorter than requested sample")
    if any(int(b["frame"]) <= int(a["frame"]) for a, b in zip(points, points[1:])):
        raise ValueError("Frame order must advance")
    for idx, row in zip(indices, probes):
        sample = points[idx]
        actual = tuple(finite(row[k]) for k in ("x", "foot_y", "z"))
        if int(row["frame"]) != int(sample["frame"]) or math.dist(location(sample), actual) > 1e-5:
            raise ValueError(f"Probe differs from observed sample at index {idx}")
    return support(probes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    methods = {"support": support, "spin": spin, "walk": walk, "circle": circulation}
    parser.add_argument("method", choices=methods)
    parser.add_argument("files", type=Path, nargs="+")
    parser.add_argument("--center", nargs=2, type=float, metavar=("X", "Z"), help="Gallery axis in metres")
    args = parser.parse_args()
    if args.center is not None and args.method != "circle":
        parser.error("--center applies only to circle")
    for path in args.files:
        with path.open(newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
            options = {"center": args.center} if args.center else {}
            entry = methods[args.method](rows, **options)
        print(path.name, json.dumps(entry, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
