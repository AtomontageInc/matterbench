"""Recheck the first scored lighthouse pair without launching either world.

All heights are world coordinates in metres. Check the original render, light colour,
collision rules, timing and controls before interpreting any of these measurements.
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


def evidence(folder):
    """Make sure each file behind a printed measurement belongs to this review."""
    result = json.loads((folder / "result.json").read_text(encoding="utf-8"))
    if (result["slot"], result["kind"], result["turn"]) != ("l01", folder.name, 1):
        raise ValueError("Unexpected checkpoint")
    files = result["review"]["evidence_digest"]

    def rows(name):
        p = folder / name
        raw = p.read_bytes()
        if hashlib.sha256(raw).hexdigest() != files[name]:
            raise ValueError(f"Evidence mismatch for {name}")
        return list(csv.DictReader(raw.decode("utf-8").splitlines()))

    return rows


def summary(label, data):
    print(
        f"  {label}   {data['within_30cm']}/{data['observed']} within 30 cm"
        f"    {data['distinct_locations']} distinct    {data['no_hit']} misses"
        f"    {data['outside_30cm']} greater differences"
    )


def gallery(walk, part):
    """Check that the reported arc is the final uninterrupted outdoor section."""
    begin = next(
        i
        for i, p in enumerate(walk)
        if p["leg"] == "gallery" and math.hypot(float(p["x"]), float(p["z"])) >= 3.45
    )
    if walk[begin:] != part:
        raise ValueError("Gallery path differs from the end of the walk")
    return ROUTES["circulation"](part)


def gaps(probes, offsets):
    """Find the nearest recorded hit along the curved path on each side of a miss."""
    observations = []
    for p in probes:
        if p["hit_y"]:
            continue
        key = f"g{p['frame']}-along-"
        group = [r for r in offsets if r["group"].startswith(key)]
        shifts = [
            int(r["group"].removeprefix(key))
            for r in group
            if r["hit_y"] and abs(float(p["foot_y"]) - float(r["hit_y"])) <= 0.30
        ]
        zero = [r for r in group if r["group"] == key + "0"]
        if len(zero) != 1 or zero[0]["hit_y"]:
            raise ValueError("The repeated ray does not reproduce the original miss")
        if math.hypot(float(p["x"]) - float(zero[0]["x"]), float(p["z"]) - float(zero[0]["z"])) > 1e-5:
            raise ValueError("The repeated ray is at a different location")
        observations.append(
            (
                int(p["frame"]),
                max((v for v in shifts if v < 0), default=None),
                min((v for v in shifts if v > 0), default=None),
            )
        )
    return observations


def read_l01(root=HERE / "results/l01/01"):
    for arm in ("vm", "three"):
        rows = evidence(root / arm)
        vm = arm == "vm"
        kind = "Virtual Matter" if vm else "Three.js"
        mode = (
            "separate actor using the submitted controller"
            if vm
            else "keyboard input with a controlled browser clock"
        )
        print(f"{kind}   {mode}")
        base = "native" if vm else "climb"
        spin = ROUTES["spin"](rows(f"{base}/spin.csv"))
        print(
            f"  Beam   {spin['net_degrees_per_second']:.3f}°/s net over {spin['duration_s']:.3f} s"
            f"    {spin['samples']} readings    {spin['max_interval_s']:.3f} s longest interval"
        )
        points = rows("climb/positions.csv")
        distance = ROUTES["walk"](points)
        print(
            f"  Walk   {distance['length_m']:.2f} m    {distance['net_rise_m']:.2f} m rise"
            f"    {distance['largest_sample_gap_m']:.3f} m largest step between observations"
        )
        for leg, count in (("approach", 75), ("stairs", 48), ("gallery", 64)):
            section = [p for p in points if p["leg"] == leg]
            probes = rows(f"climb/{leg}-support.csv")
            summary(leg, ROUTES["supported_path"](section, probes, count))
            if leg != "stairs":
                continue
            if vm:
                summary(
                    "every recorded stair location",
                    ROUTES["supported_path"](section, rows("treads/all-support.csv"), len(section)),
                )
                summary("designed tread centres", ROUTES["support"](rows("treads/centers-support.csv")))
                for frame, left, right in gaps(probes, rows("treads/gaps.csv")):
                    print(f"    Frame {frame}   nearest sampled support offsets {left} cm and {right} cm")
                print("    Those offsets bracket the misses. They are not exact gap widths.")
            else:
                summary(
                    "probes during the ascent",
                    ROUTES["supported_path"](section, rows("climb/flight-support.csv"), count),
                )
                print(
                    "    Two middle flights were hidden from the final camera. Compare the same frames during the climb."
                )
        ring = gallery(points, rows("climb/gallery.csv"))
        print(
            f"  Balcony   {ring['net_degrees']:.2f}° net    radii {ring['min_radius_m']:.2f}–{ring['max_radius_m']:.2f} m"
            f"    endpoints {ring['closure_m']:.3f} m apart"
        )
        landmarks = rows(f"{base}/landmarks.csv")
        for label in (
            "tower-roof",
            "tower-side",
            "entry",
            "balcony",
            "cottage-roof",
            "cottage-wall",
            "landing",
        ):
            targets = [p for p in landmarks if p["group"] == label]
            hits = [float(p["hit_y"]) for p in targets if p["hit_y"]]
            print(f"  {label:<15} {len(hits)}/{len(targets)}    {min(hits):.2f} to {max(hits):.2f} m")
    print("Inspect the views and source. An opening at the centre of each entrance was intentional.")


if __name__ == "__main__":
    read_l01()
