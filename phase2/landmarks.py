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


def additional_samples(folder, doc, manifest, arm):
    """Report the supplementary spatial evidence, including negative observations."""
    results = {}
    evidence = doc["review"]["evidence_digest"]
    columns = {"group", "x", "y", "z", "dx", "dy", "dz", "hit_x", "hit_y", "hit_z"}
    for name in sorted(evidence):
        if not name.endswith(".csv") or name.endswith("/landmarks.csv"):
            continue
        check(manifest.get(name) == evidence[name], name)
        file = folder / name
        if not file.is_file():
            print(f"  Table absent from this copy    {name}")
            continue
        records = rows(file)
        if not records or not columns.issubset(records[0]):
            continue
        readings = [measured(rec, arm) for rec in records]
        found = [hit for hit in readings if hit is not None]
        if not results:
            print("  Additional rays. A clear path should have zero hits.")
        editable = ""
        if arm == "vm":
            count = sum(r["kind"] == "3" and r["flag_editable"] == "1" for r in records)
            editable = f"    {count} editable"
        print(f"  {name:42} {len(found)}/{len(records)}{editable}")
        results[name] = records
    return results


def bellwater_walks(folder, doc, manifest, tables):
    """Join the E03 guest traces to their actual server rays in capture order."""
    reviewed = doc["review"]["evidence_digest"]
    for file in ("road", "covered", "arch", "underground"):
        base = f"routes/{file}"
        positions = base + ".csv"
        summary = base + ".json"
        if summary not in reviewed or positions not in reviewed:
            continue
        check(manifest[summary] == reviewed[summary], summary)
        path = rows(folder / positions)
        totals = read(folder / summary)
        chunks = [f"{base}-{i}.csv" for i in range((len(path) + 99) // 100)]
        if any(c not in tables for c in chunks):
            print(f"  {file} needs the complete ray tables")
            continue
        probes = [p for c in chunks for p in tables[c]]
        check(len(probes) == len(path) == totals["samples"] > 0, file)
        count = deep = deep_hits = 0
        misses = defaultdict(int)
        last = -1
        for pose, probe in zip(path, probes, strict=True):
            x, ground, z = point(pose)
            check(int(pose["step"]) > last, "Non-increasing controller step")
            last = int(pose["step"])
            check(probe["group"] == pose["segment"], "Different walk section")
            check(math.dist(point(probe), (x, ground + 0.75, z)) < 0.00002, "Wrong origin")
            check(point(probe, "d") == (0.0, -1.5, 0.0), "Expected support probe")
            ok = bool(probe["hit_y"]) and abs(float(probe["hit_y"]) - ground) <= 0.3
            if not ok:
                misses[pose["segment"]] += 1
            count += ok
            if ground < 0:
                deep += 1
                deep_hits += ok
        check(count == totals["supported"], "Support total")
        print(f"  {file}    {count}/{len(path)} supported within 30 cm")
        if deep:
            print(f"    Below world y = 0 m    {deep_hits}/{deep}")
        if misses:
            print(f"    Misses by section    {dict(misses)}")


def bellwater_rail(folder, doc, manifest, arm):
    """Report each ride attempt. Relate the rendered vehicle to its passenger."""
    for name, digest in sorted(doc["review"]["evidence_digest"].items()):
        if not (name.endswith("/travel.csv") or ("/rail/" in name and name.endswith(".csv"))):
            continue
        check(manifest.get(name) == digest, "Missing railway record")
        file = folder / name
        if not file.exists():
            print(f"  Railway table absent from this copy    {name}")
            continue
        data = rows(file)
        if arm == "vm":
            ride = [r for r in data if float(r["aboard"]) and not float(r["transition"])]
            axis, body = "x", "car_x"
            rendered = all(float(r["voxel"]) == 1 and float(r["mesh_count"]) == 0 for r in ride)
        else:
            ride = [r for r in data if r["mode"] == "running"]
            axis, body = "camera_z", "coach_z"
            rendered = all(r["coach_visible"] == "True" and float(r["coach_triangles"]) > 0 for r in ride)
        if len(ride) < 2:
            print(f"  {name}    Insufficient onboard samples")
            continue
        passenger = [float(r[axis]) for r in ride]
        carriage = [float(r[body]) for r in ride]
        check(all(map(math.isfinite, passenger + carriage)), "Nonfinite position on the train")
        offset = [a - b for a, b in zip(passenger, carriage, strict=True)]

        def displacement(series):
            return max(abs(v - series[0]) for v in series)

        print(
            f"  {name}    {len(ride)} onboard samples    "
            f"passenger {displacement(passenger):.3f} m    "
            f"train {displacement(carriage):.3f} m    "
            f"change in separation {max(offset) - min(offset):.4f} m    "
            f"medium recorded throughout {rendered}"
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
    tables = additional_samples(folder, doc, manifest, arm)
    if slot == "e03" and arm == "vm":
        bellwater_walks(folder, doc, manifest, tables)
    if slot == "e03" and turn >= 4:
        bellwater_rail(folder, doc, manifest, arm)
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
