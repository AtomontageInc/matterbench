"""Inspect measured landmark hits in registration 03. This program never runs game code.

It checks recorded ray arithmetic, source identities and the sampled locations.
A real inspection also needs a source review and a look at the running creation.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
import math
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
audit = runpy.run_path(str(HERE / "audit_results.py"))
check, read, rows = (audit[k] for k in ("check", "read", "rows"))


def point(row: dict, prefix: str = "") -> tuple:
    values = tuple(float(row[prefix + k]) for k in "xyz")
    check(all(math.isfinite(x) for x in values), "Nonfinite position")
    return values


def measured(row: dict, arm: str):
    """For a return, check agreement with the *segment*, including its direction."""
    origin = point(row)
    delta = point(row, "d")
    limit = math.hypot(*delta)
    check(limit > 0, "Empty ray")
    if arm == "vm":
        check(row["kind"].isdecimal(), "Missing hit type")
        valid = row["kind"] in {"1", "2", "3"}
    else:
        check(row["intersections"].isdecimal(), "Invalid intersection count")
        valid = int(row["intersections"]) > 0
    if not valid:
        check(not any(row[k] for k in ("hit_x", "hit_y", "hit_z", "distance")), "Spurious hit")
        return None
    if arm == "vm":
        check(row["flag_editable"] in {"0", "1"}, "Missing edit flag")
    else:
        check(bool(row["geometry"] and row["mesh"]), "Missing surface")
    hit = point(row, "hit_")
    distance = float(row["distance"])
    check(0 <= distance <= limit + 0.01, "Outside ray length")
    projected = [a + b * distance / limit for a, b in zip(origin, delta)]
    # Allow for quantization of positions by the voxel engine. This tolerance
    # concerns the ray coordinates alone, never the object's eligibility.
    error = math.dist(projected, hit)
    return hit[1], error


def town_sample(folder, points, source):
    """Check that the 25 roof rays target five submitted homes at documented offsets."""
    entry = read(folder / "homes.json")
    check(source[entry["file"]]["sha256"] == entry["sha256"], "Site plan source")
    sites = entry["placements"]
    check(len(sites) == 5 and len({(s["x"], s["z"]) for s in sites}) == 5, "Sites")
    for i, site in enumerate(sites, 1):
        targets = [p for p in points if p["group"] == f"home{i}"]
        offsets = set()
        for p in targets:
            x, _, z = point(p)
            dx, dy, dz = point(p, "d")
            check(dx == dz == 0 and dy < 0, "Expected a downward sample")
            offsets.add((round(x - site["x"], 4), round(z - site["z"], 4)))
        check(
            len(targets) == 5 and offsets == {(0, 0), (0.66, 0), (-0.66, 0), (0, 0.66), (0, -0.66)},
            f"Lot {i} samples",
        )


def inspect(folder: Path, slot: str, turn: int, arm: str):
    manifest = audit["manifest"](folder, False)
    doc = read(folder / "result.json")
    check(doc["protocol"] == audit["VOXEL"], "Expected registration 03")
    check((doc["slot"], doc["turn"], doc["kind"]) == (slot, turn, arm), "Wrong submission")
    outcome = doc["review"]["requirements"]["medium"]
    source = read(folder / "source.json")
    print(f"{slot.upper()} {turn:02d} {arm}    Recorded decision    {outcome['outcome']}")
    listings = [f for f in outcome["evidence"] if f.endswith("/landmarks.csv")]
    if not listings:
        print("  No standard landmark table. Read the evaluator's notes.")
    seen = set()
    for name in listings:
        check(name in manifest and doc["review"]["evidence_digest"][name] == manifest[name], name)
        if manifest[name] in seen:
            continue
        seen.add(manifest[name])
        table = folder / name
        points = rows(table)
        check(bool(points), "Empty table")
        index = table.with_name("construction.json")
        if index.exists():
            for path, meta in read(index)["changed_files"].items():
                if path in source:
                    check(source[path]["sha256"] == meta["sha256"], "Changed source")
                else:
                    print(f"  Not in the released source archive    {path}")
        if slot == "e03":
            town_sample(folder, points, source)
        by_group = defaultdict(list)
        for row in points:
            by_group[row["group"]].append(row)
        print("  Group                Hits    World Y range (m)       Editable object hits")
        for group, items in by_group.items():
            observations = [measured(p, arm) for p in items]
            heights = [r[0] for r in observations if r is not None]
            span = f"{min(heights):.2f} to {max(heights):.2f}" if heights else "—"
            count = str(len(heights)) + "/" + str(len(items))
            editable = "—"
            if arm == "vm":
                editable = sum(p["kind"] == "3" and p["flag_editable"] == "1" for p in items)
            print(f"  {group:20} {count:7} {span:23} {editable}")
            errors = [r[1] for r in observations if r is not None]
            if errors and max(errors) > 0.01:
                print(f"    Inspect coordinate discrepancy up to {max(errors):.4f} m")
    print("  " + outcome["observation"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    choices = [s for s in audit["TASK_SLOTS"] if s not in ("e01", "e02")]
    parser.add_argument("slot", choices=choices)
    parser.add_argument("--turn", type=int, default=1)
    parser.add_argument("--arm", choices=("vm", "three", "both"), default="both")
    parser.add_argument("--results", type=Path, default=HERE / "results")
    args = parser.parse_args()
    base = args.results / args.slot / f"{args.turn:02d}"
    for arm in ("vm", "three") if args.arm == "both" else [args.arm]:
        if not (base / arm / "result.json").is_file():
            parser.error("No published result for this submission")
        inspect(base / arm, args.slot, args.turn, arm)
    print("A hit may belong to the ground or another object. Check height, source and view.")


if __name__ == "__main__":
    main()
