"""Measure whether a recorded E05 walk went from bank to bank on separate decks.

The banks, height bands and widths are evaluator observations of the submitted
builds. Check these against construction, river samples and the views. A trace
alone cannot tell whether there is a river, or how the player was controlled.
"""

import argparse
import json
import math
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
roads = runpy.run_path(str(HERE / "audit_roads.py"))
routes = roads["routes"]
finite = routes["finite"]


def geometry(deck):
    x, z = map(finite, deck["bank_a"])
    end_x, end_z = map(finite, deck["bank_b"])
    length = math.hypot(end_x - x, end_z - z)
    radius = finite(deck["half_width_m"])
    low, high = map(finite, deck["foot_y_range_m"])
    if length <= 0 or radius <= 0 or high <= low or not math.isfinite(length):
        raise ValueError("Invalid deck measurements")
    return x, z, (end_x - x) / length, (end_z - z) / length, length, radius, low, high


def passes(points, deck, floor_exceptions=(), head_hits=()):
    """Use only consecutive measured samples, allowing either direction of travel."""
    x0, z0, ux, uz, length, radius, low, high = geometry(deck)
    start = previous = None
    samples = []
    results = []
    for i, p in enumerate(points):
        frame = int(p["frame"])
        t = finite(p["seconds"])
        loc = routes["location"](p)
        if previous is not None:
            if frame <= previous[0] or t <= previous[1]:
                raise ValueError("Unordered controller samples")
            if math.dist(loc, previous[2]) > 0.5 + 1e-8:
                start = None
        previous = frame, t, loc
        x, y, z = loc
        along = (x - x0) * ux + (z - z0) * uz
        across = abs((z - z0) * ux - (x - x0) * uz)
        samples.append((frame, t, loc, across))
        if across > radius or not low <= y <= high:
            start = None
            continue
        bank = -1 if along <= 1e-7 else 1 if along >= length - 1e-7 else 0
        if not bank:
            continue
        if start is not None and start[0] != bank:
            first = start[1]
            segment = samples[first : i + 1]
            results.append(
                {
                    "from_bank": "A" if bank == 1 else "B",
                    "start_frame": segment[0][0],
                    "end_frame": frame,
                    "elapsed_s": t - segment[0][1],
                    "samples": len(segment),
                    "max_lateral_m": max(s[3] for s in segment),
                    "max_gap_m": max(math.dist(a[2], b[2]) for a, b in zip(segment, segment[1:])),
                    "floor_exceptions": [samples[k][0] for k in floor_exceptions if first <= k <= i],
                    "head_hits": [s[0] for s in segment[:-1] if f"head-{s[0]}" in head_hits],
                }
            )
        start = bank, i
    return results


def assess(points, decks, support, obstructions):
    """Report each corridor once even if the same bridge is crossed twice."""
    output = {}
    centers = []
    for deck in decks:
        name = deck["name"]
        x, z, ux, uz, length, width, _, _ = geometry(deck)
        center = x + ux * length / 2, z + uz * length / 2
        if not name or name in output or any(math.dist(center, xy) <= r + width for xy, r in centers):
            raise ValueError("Expected distinct bridge names and separated midpoints")
        centers.append((center, width))
        output[name] = passes(points, deck, support["inspect_indices"], obstructions)
    return output


def probes(specification):
    """Derive the expected first-hit locations from the marked bank coordinates."""
    for i, deck in enumerate(specification["decks"], 1):
        x, z, ux, uz, length, radius, _, high = geometry(deck)
        offset = finite(deck["beside_m"])
        if offset <= radius:
            raise ValueError("Side observation falls inside the walking corridor")
        for group, lateral in (("deck", 0), ("bank-left", -offset), ("bank-right", offset)):
            for step in range(4, 9) if lateral else range(13):
                along = length * step / 12
                yield (
                    f"{group}-{i}",
                    (x + ux * along - uz * lateral, high + 0.42, z + uz * along + ux * lateral),
                )
    for position in specification["channel"]:
        x, y, z = map(finite, position)
        yield "watercourse", (x, y, z)


def surfaces(get, tag, arm, spec):
    prefix = tag + "/surface"
    rows = get(prefix + ".csv")
    if arm == "three":
        roads["houses"]["intersections"](
            rows, get(prefix + "-intersections.json"), get(prefix + "-geometry.json")["mesh_objects"]
        )
    result = {}
    for (name, start), row in zip(probes(spec), rows, strict=True):
        hit = roads["verify_ray"](row, name, start, (0, -5, 0), arm)
        if arm == "vm" and bool(row["object"]) != (hit is not None):
            raise ValueError("Voxel identity differs from hit status")
        group = result.setdefault(name, {"heights_m": [], "objects": []})
        group["heights_m"].append(hit[0] if hit else None)
        group["objects"].append(row["object"] if arm == "vm" else row["ordinal"])
    return result


def inspect(root, turn, arm, tag="cross"):
    folder = root / "e05" / f"{turn:02d}" / arm
    get = roads["houses"]["evidence"](folder, "e05", turn)
    houses = roads["houses"]["load"](root, "e05", turn, arm)
    walk = roads["survey"](folder, turn, tag, houses["sites"])
    points = get(tag + "/positions.csv")
    spec = get(tag + "/decks.json")
    decks = spec["decks"]
    checks = assess(points, decks, walk["floor"], walk["hits"])
    return dict(
        method=walk["method"],
        surfaces=surfaces(get, tag, arm, spec),
        route=walk["walk"],
        crossings=checks,
        distinct_with_travel=sum(bool(v) for v in checks.values()),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--turn", type=int, default=2, choices=range(2, 11))
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    result = {arm: inspect(HERE / "results", args.turn, arm) for arm in ("vm", "three")}
    if args.json:
        print(json.dumps(result, indent=2, allow_nan=False))
        return
    for arm, r in result.items():
        print(f"{arm} · {r['method']} · {r['distinct_with_travel']} distinct decks crossed")
        for name, spans in r["crossings"].items():
            print(f"  {name} · {len(spans)} bank-to-bank passes")
            for span in spans:
                print(
                    f"    frames {span['start_frame']}–{span['end_frame']}, "
                    f"{span['samples']} samples, largest step {span['max_gap_m']:.3f} m, "
                    f"{len(span['floor_exceptions'])} floor exceptions, {len(span['head_hits'])} eye hits"
                )


if __name__ == "__main__":
    main()
