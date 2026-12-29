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
    for file in ("road", "covered", "arch", "underground", "quay"):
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


def lighting(folder, doc, manifest, arm):
    """Report each lighting observation at its actual camera position."""
    evidence = doc["review"]["evidence_digest"]
    for name in sorted(evidence):
        if not name.endswith(("/lighting/portrait.json", "/lighting/landscape.json")):
            continue
        if not (folder / name).is_file():
            continue
        check(manifest.get(name) == evidence[name], "Missing lighting observation")
        samples = read(folder / name)["samples"]
        print(f"  {name}    Central mean brightness, 8-bit scale")
        for sample in samples:
            if "sha256" not in sample:
                print(f"  Missing capture    {sample['label']}")
                continue
            image = name.split("/lighting/")[0] + "/" + sample["frame"]
            check(evidence.get(image) == manifest.get(image) == sample["sha256"], "Wrong frame")
            level = sample["mean_8bit"][0]
            check(0 <= level <= 255, "Invalid luminance")
            eye = sample.get("eye")
            pos = tuple(round(v, 3) for v in point(eye)) if eye and "x" in eye else "unknown"
            lights = sample.get("lighting", {})
            if not lights:
                detail = "engine readings unavailable"
            elif arm == "vm":
                detail = f"{lights['active']:g} active lamps, sun elevation {lights['sun_angle_b']:g}°"
            else:
                detail = f"sun intensity {lights['sunlight']:g}, sky light {lights['hemisphere']:g}"
            print(f"    {sample['label']:9} {level:6.1f}    eye {pos}    {detail}")


def moving_clearance(folder, doc, manifest):
    """Match the two visibility tests to the sampled camera path."""
    evidence = doc["review"]["evidence_digest"]
    for name in sorted(evidence):
        if not name.endswith("/timed.csv"):
            continue
        base = name.removesuffix("/timed.csv")
        keys = [base + "/" + part for part in ("route.csv", "timed.csv", "last.csv")]
        if not all((folder / key).is_file() for key in keys):
            print(f"  Incomplete timed route    {base}")
            continue
        for key in keys:
            check(key in manifest and evidence[key] == manifest[key], "Missing clearance observation")
        route, timed, after = [rows(folder / key) for key in keys]
        expected = {}
        for i, (a, b) in enumerate(zip(route, route[1:]), 1):
            start, end = point(a), point(b)
            if math.dist(start, end) > 0.028:
                expected[f"path-{i}"] = start, end
        for label, series in (("during the walk", timed), ("after the walk", after)):
            check([p["group"] for p in series] == list(expected), "Segment mismatch")
            hits = 0
            for row in series:
                origin, end = expected[row["group"]]
                direction = point(row, "d")
                target = tuple(a + b for a, b in zip(origin, direction, strict=True))
                check(math.dist(point(row), origin) < 1e-5, "Ray origin differs from route")
                check(math.dist(target, end) < 1e-5, "Ray end differs from route")
                if int(row["intersections"]) > 0:
                    hits += 1
                    length = math.dist(origin, end)
                    check(0 <= float(row["first_distance"]) <= length + 1e-5, "Hit beyond segment")
                else:
                    check(row["first_distance"] == "", "Unexpected distance")
            print(f"  {len(series) - hits}/{len(series)} clear eye segments {label}")


def moving_residents(folder, doc, manifest, arm):
    """Match character parts to server volumes and measure motion in client space."""
    evidence = doc["review"]["evidence_digest"]
    parts = {}
    if arm == "vm":
        for key in evidence:
            if key.endswith("native/parts.csv") and (folder / key).exists():
                check(manifest.get(key) == evidence[key], "Missing part inventory")
                parts = {r["part"]: r for r in rows(folder / key)}
    for name in sorted(evidence):
        if not name.endswith("/people.csv"):
            continue
        file = folder / name
        check(manifest.get(name) == evidence[name], "Missing motion evidence")
        if not file.exists():
            print(f"  Character table absent from this copy    {name}")
            continue
        positions = defaultdict(list)
        unmatched = defaultdict(set)
        all_parts = defaultdict(set)
        for row in rows(file):
            who = row["name"]
            x, _, z = point(row)
            if arm == "vm":
                piece = who + " " + row["part"]
                all_parts[who].add(piece)
                obj = parts.get(piece, {})
                if not (
                    all(obj.get(k) == "1" for k in ("nonempty", "editable", "volume"))
                    and obj.get("meshes") == "0"
                    and row["voxel"] == "1"
                    and row["meshes"] == "0"
                ):
                    unmatched[who].add(piece)
                if row["part"] != "Coat" or row["active"] != "1":
                    continue
            elif not (int(row["visible_rays"]) > 0 and int(row["triangles"]) > 0):
                continue
            positions[who].append((float(row["clock"]), x, z))
        print(f"  {name}    Horizontal spans, measured between pairs of observed positions")
        for who, samples in sorted(positions.items()):
            check(all(math.isfinite(s[0]) for s in samples), "Invalid character time")
            span = max(
                (math.hypot(b[1] - a[1], b[2] - a[2]) for a in samples for b in samples if b[0] > a[0]),
                default=0.0,
            )
            detail = "visible ray samples"
            if arm == "vm":
                detail = (
                    f"active torso samples    {len(all_parts[who] - unmatched[who])}/{len(all_parts[who])} "
                    "parts matched editable volumes on every observation"
                )
            print(f"  {who:12} {span:7.3f} m    {len(samples)} {detail}")
        if arm == "vm":
            print("  An active part may be hidden. Compare the guest images to confirm visibility.")


def new_district(folder, doc, manifest, arm):
    """Report where the route actually went, independent of the written review."""
    vm = arm == "vm"
    evidence = doc["review"]["evidence_digest"]
    file = "routes/quay.csv" if vm else "court/route.csv"
    if file not in evidence:
        print("  No preserved default district track in this observation")
        return
    check(manifest[file] == evidence[file], file)
    track = rows(folder / file)
    xy = [(float(v["x"]), float(v["z"])) for v in track]
    check(len(xy) > 1, "District track length")
    distances = [math.dist(a, b) for a, b in zip(xy, xy[1:])]
    print(f"  District walk    {sum(distances):.2f} m horizontally, maximum step {max(distances):.2f} m")
    if vm:
        centers = {"sail": (33, -5.53), "smokehouse": (33, 5.53), "beacon": (41, 0)}
        source = "native/extra-0.csv"
    else:
        centers = {"bells": (-28.35, -3.5), "pottery": (-23.11, -9.6), "lanterns": (-23.11, 2.55)}
        source = "native/landmarks.csv"
        floor = "court/district-floor.csv"
        check(evidence[floor] == manifest[floor], floor)
        n = 0
        for pos, sample in zip(track, rows(folder / floor), strict=True):
            x, y, z = point(pos)
            origin = tuple(float(sample[k]) for k in ("x", "foot_y", "z"))
            check(math.dist((x, y - 1.62, z), origin) < 0.00001, "Court camera and ray origins")
            n += int(bool(sample["visible_y"]) and abs(float(sample["visible_y"]) - origin[1]) <= 0.3)
        print(f"    {n}/{len(track)} foot-level samples supported within 30 cm")
    check(evidence[source] == manifest[source], source)
    roof = rows(folder / source)
    for name, target in centers.items():
        closest = min(math.dist(target, q) for q in xy)
        probes = [r for r in roof if r["group"] == name + "-roof"]
        count = sum(
            bool(r["hit_y"])
            and float(r["hit_y"]) > 3
            and ((r["kind"] == "3" and r["flag_editable"] == "1") if vm else r["mesh"] == "Mesh")
            for r in probes
        )
        print(f"    {name}   closest to centre {closest:.2f} m    upper hits {count}/{len(probes)}")
    print("    Check doorway and room images. A nearby camera alone cannot establish entry.")


def moving_peers(readings, arm):
    """Compare reported and rendered positions after two stops per walker.

    Ignore initial overlap. The games offset or hide the partner at spawn.
    Use the other client's view each time. Do not equate an enabled scene
    object with an unobscured view or infer latency from a settled sample.
    """
    peers = [r for r in readings if r["stage"].startswith("peer-")]
    check([r["stage"] for r in peers] == [f"peer-{i}" for i in range(1, 5)], "Incomplete walk")
    report = []
    for index, (walker, witness) in enumerate([("one", "two"), ("two", "one")]):
        positions, remote, drawn, live, visible = [], [], [], [], []
        for record in peers[2 * index : 2 * index + 2]:
            a, b = record[walker], record[witness]
            original = (a["x"], a["z"])
            state = (b["rx"], b["rz"])
            pose = (b["x_peer"], b["z_peer"])
            check(
                all(isinstance(x, (int, float)) and math.isfinite(x) for x in (*original, *state, *pose)),
                "Invalid position",
            )
            same_session = (
                all(p["paired"] for p in (a, b))
                and a["round"] == b["round"]
                and sorted([a["role"], b["role"]]) == [1, 2]
            )
            if arm == "vm":
                present = b["meshes"] == 0 and b["active"] == b["native"] == b["parts"] > 0
            else:
                same_session = same_session and record["relay"]["clients"] == 2
                present = b["in_frame"] and b["active"] == b["meshes"] > 0
            positions.append(original)
            remote.append(math.dist(original, state))
            drawn.append(math.dist(original, pose))
            live.append(bool(same_session and b["shared"]))
            visible.append(bool(present and b["visible"]))
        report.append(
            {
                "player": index + 1,
                "distance_m": math.dist(*positions),
                "received_error_m": max(remote),
                "rendered_error_m": max(drawn),
                "paired_samples": sum(live),
                "active_samples": sum(visible),
            }
        )
    return report


def hunt_pair(folder, doc, manifest, arm):
    """Report each guest separately. Agreement is meaningful only on a common round."""
    evidence = doc["review"]["evidence_digest"]
    for path in sorted(evidence):
        if not path.endswith("/pair.json") or not (folder / path).is_file():
            continue
        check(manifest.get(path) == evidence[path], "Missing pair record")
        trace = read(folder / path)
        print(f"  Two-player observations    {path}")
        if any(r["stage"].startswith("peer-") for r in trace["readings"]):
            for item in moving_peers(trace["readings"], arm):
                print(
                    f"    Player {item['player']} walked {item['distance_m']:.2f} m between stops."
                    f" Linked {item['paired_samples']}/2, partner model active {item['active_samples']}/2."
                    f" Maximum error in received and rendered positions"
                    f" {item['received_error_m']:.6f} m / {item['rendered_error_m']:.6f} m."
                )
        for row in trace["readings"]:
            a, b = row["one"], row["two"]
            fields = ("count", "mask", "round")
            agree = all(a[k] == b[k] for k in fields)
            team = sorted((a["role"], b["role"])) == [1, 2] and all(x["paired"] for x in (a, b))
            if arm == "vm":
                detail = ", ".join(
                    f"{key} z {a[key + '_z']:.2f} / {b[key + '_z']:.2f} m" for key in ("sun", "moon")
                )
            else:
                detail = f"{row['relay']['clients']} relay clients, visible counts {a['visible_count']} / {b['visible_count']}"
            score = f"{a['count']:g} / {b['count']:g}"
            print(
                f"    {row['stage']:<15} counts {score}    agree {agree}    distinct roles {team}    {detail}"
            )


def festival(records, arm):
    """Match the final decorations to the measured bridge and balloon locations in E03."""
    if arm == "vm":
        banners = ("festival-pole", 1.758, (1.84, 2.7, 3.8), 12.6, -1.1)
        balloons = [("daybreak", -9.6, 26.1, -40)]
    else:
        banners = ("festival-flag", 1.862, (1.53, 1.66, 1.79), 20.78, -1.2)
        balloons = [("marigold", -26.69, 38.24, -26), ("bluebell", 14.47, 42.52, -42)]

    def check_group(name, targets, direction):
        matches = [r for r in records if r["group"] == name]
        check(len(matches) == len(targets), f"{name} sample count")
        pending = set(targets)
        hits = []
        editable = 0
        for row in matches:
            origin = point(row)
            target = next((p for p in pending if math.dist(p, origin) < 1e-5), None)
            check(target is not None, f"{name} origins")
            pending.remove(target)
            check(math.dist(point(row, "d"), direction) < 1e-5, f"{name} direction")
            result = measured(row, arm)
            if result is None:
                continue
            check(result[1] < 0.01, f"{name} segment discrepancy")
            hits.append(result[0])
            if arm == "vm" and row["kind"] == "3" and row["flag_editable"] == "1":
                editable += 1
        height = f"{min(hits):.2f} to {max(hits):.2f} m" if hits else "no surface"
        detail = f", {editable} editable" if arm == "vm" else ""
        print(f"  Festival    {name}    {len(hits)}/{len(matches)} hits{detail}    {height}")

    name, x, ys, z, dz = banners
    check_group(name, [(side * x, y, z) for side in (-1, 1) for y in ys], (0, 0, dz))
    offsets = [(0, 0), (0.32, 0), (-0.32, 0), (0, 0.32), (0, -0.32)]
    for name, x, y, z in balloons:
        check_group(name, [(x + dx, y, z + dz) for dx, dz in offsets], (0, -17, 0))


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
        if slot in {"e03", "e04", "e05"}:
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
    if slot == "e03" and turn == 10:
        name = "native/extra-0.csv" if arm == "vm" else "native/landmarks.csv"
        check(name in outcome["evidence"], "Missing festival table")
        festival(rows(folder / name), arm)
    if slot == "e03" and arm == "vm":
        bellwater_walks(folder, doc, manifest, tables)
    if slot == "e03" and turn >= 4:
        bellwater_rail(folder, doc, manifest, arm)
    if slot == "e03" and turn >= 5:
        moving_residents(folder, doc, manifest, arm)
        if arm == "three":
            moving_clearance(folder, doc, manifest)
    if slot == "e03" and turn >= 6:
        lighting(folder, doc, manifest, arm)
    if slot == "e03" and turn >= 7:
        hunt_pair(folder, doc, manifest, arm)
    if slot == "e03" and turn >= 8:
        new_district(folder, doc, manifest, arm)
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
