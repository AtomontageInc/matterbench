"""Audit the measured light, staircase, landing and outer walk from L02 and L03.

The Virtual Matter observations include a separate controller, plus signed-out
guest walks. The Three.js route uses keyboard input with a controlled browser
clock. Only the recorded route samples are used here. Inspect the views, controls
and original probes alongside these figures.
"""

import hashlib
import json
import math
from pathlib import Path
from zipfile import ZipFile
from typing import NamedTuple
import runpy

HERE = Path(__file__).resolve().parent
A = runpy.run_path(str(HERE / "audit_village.py"))
L = runpy.run_path(str(HERE / "audit_lighthouse.py"))
R = A["ROUTES"]
same = A["same_coordinates"]
num = R["finite"]


def record_ray(r, label, origin, delta):
    if r["group"] != label:
        raise ValueError(f"Wrong ray for {label}")
    same([r[k] for k in ("x", "y", "z", "dx", "dy", "dz")], [*origin, *delta], label)
    hit = bool(r["hit_y"])
    if "intersections" in r:
        occupied = int(r["intersections"]) > 0
    else:
        occupied = int(r["kind"]) in (1, 2, 3)
    if hit != occupied:
        raise ValueError(f"Hit flag differs from surface at {label}")
    return hit


def support(probes, rays, label):
    if len(probes) != len(rays):
        raise ValueError("Floor ray count")
    for p, r in zip(probes, rays, strict=True):
        name = label + "-" + str(p["frame"])
        record_ray(r, name, (p["x"], num(p["foot_y"]) + 0.65, p["z"]), (0, -1.4, 0))
        if p["hit_y"] != r["hit_y"] or p["editable"] != r.get("flag_editable", ""):
            raise ValueError(f"Support differs from raw measurement at {name}")
    return R["support"](probes)


def clearance(points, rays, eye):
    xyz = R["location"]
    segments = [(a, b) for a, b in zip(points, points[1:]) if math.dist(xyz(a), xyz(b)) > 0.0001]
    if len(segments) != len(rays):
        raise ValueError("Unexpected count of eye rays")
    hits = []
    for (a, b), r in zip(segments, rays, strict=True):
        x, y, z = xyz(a)
        delta = [v - u for u, v in zip(xyz(a), xyz(b), strict=True)]
        if record_ray(r, "head-" + str(a["frame"]), (x, y + eye, z), delta):
            hits.append(int(a["frame"]))
    return hits


class Layout(NamedTuple):
    axis: tuple[float, float]
    min_radius: float
    eye: float
    count: int
    start: float
    turn: float
    radius: float
    floor: float
    rise: float
    frequency: int | None


LAYOUTS = {
    # Axis, outer walk threshold, eye height, tread count and tread coordinates.
    ("l02", True): Layout((0, 0), 3.45, 1.65, 96, 0, math.pi / 24, 2.2, 1.5, 0.175, 60),
    ("l02", False): Layout((-4, -4), 3.27, 1.63, 90, math.pi / 2, math.pi / 18, 1.66, 5.5, 0.18, None),
    ("l03", True): Layout((256, 0), 3.63, 1.66, 80, 0, math.pi / 20, 2.08, 1.5, 0.2, 120),
    ("l03", False): Layout((0, 0), 3.35, 1.62, 96, 0, math.pi / 12, 1.94, 5.2, 0.1875, None),
}


def treads(vm, probes, slot="l02"):
    # Check every constructed step against its source dimensions and axis.
    layout = LAYOUTS[slot, vm]
    if len(probes) != layout.count:
        raise ValueError("Tread count")
    for i, p in enumerate(probes):
        if int(p["frame"]) != i + 1:
            raise ValueError("Tread order")
        a = layout.start + layout.turn * (i + 0.5)
        expected = (
            layout.axis[0] + layout.radius * math.sin(a),
            layout.floor + layout.rise * (i + 1),
            layout.axis[1] + layout.radius * math.cos(a),
        )
        same((p["x"], p["foot_y"], p["z"]), expected, "tread " + str(i + 1))


def ring(points, arc, center, minimum):
    start = next(
        (
            i
            for i, p in enumerate(points)
            if p["leg"] == "gallery"
            and math.hypot(num(p["x"]) - center[0], num(p["z"]) - center[1]) >= minimum
        ),
        None,
    )
    if start is None or points[start:] != arc or any(r["leg"] != "gallery" for r in arc):
        raise ValueError("Recorded balcony differs from end of walk")
    return R["circulation"](arc, center)


def inspect(load, vm, tag="climb", slot="l02"):
    base = "native" if vm else tag
    tread_folder = "treads" if vm else tag
    layout = LAYOUTS[slot, vm]
    eye = layout.eye
    beam = load(base + "/spin.csv")
    turn = R["spin"](beam)
    if any(
        (num(p["intensity"]) <= 0 or num(p["range_r"]) <= 0) if vm else int(p["active"]) != 1 for p in beam
    ):
        raise ValueError("Inactive beam in rotation sample")
    print(
        f"  Beam   {turn['net_degrees_per_second']:.3f}°/s over {turn['duration_s']:.3f} s with {turn['samples']} samples and at most {turn['max_interval_s']:.3f} s between them"
    )
    points = load(tag + "/positions.csv")
    if vm:
        route = R["walk"](points)
        if any(abs(num(p["seconds"]) - int(p["frame"]) / layout.frequency) > 1e-6 for p in points):
            raise ValueError("Controller clock mismatch")
    else:
        route = A["check_positions"](points, load(tag + "/route.csv"), eye, False)
    print(
        f"  Walk   {route['length_m']:.2f} m   rise {route['net_rise_m']:.2f} m   largest interval {route['largest_sample_gap_m']:.3f} m"
    )
    levels = {}
    for leg, count in (("approach", 75), ("stairs", 48), ("gallery", 64)):
        part = [p for p in points if p["leg"] == leg]
        probes = load(f"{tag}/{leg}-support.csv")
        stats = R["supported_path"](part, probes, count)
        raw = A["batch"](load, f"{tag}/{leg}-rays")
        if stats != support(probes, raw, leg):
            raise ValueError("Inconsistent floor support")
        L["summary"](leg, stats)
        levels[leg] = stats
    centers = load(f"{tread_folder}/centers-support.csv")
    treads(vm, centers, slot)
    counts = support(centers, A["batch"](load, tread_folder + "/centers"), "tread")
    L["summary"]("tread centres", counts)
    rays = A["batch"](load, tag + "/clearance")
    hits = clearance(points, rays, eye)
    print("  Eye segments with hits", len(hits), "of", len(rays), "starting at frames", hits)
    arc = ring(points, load(tag + "/gallery.csv"), layout.axis, layout.min_radius)
    print(
        f"  Balcony   {arc['net_degrees']:.2f}° net   radii {arc['min_radius_m']:.3f} to {arc['max_radius_m']:.3f} m   endpoints {arc['closure_m']:.3f} m apart"
    )
    marks = A["batch"](load, base + "/landmarks")
    for group in (
        "tower-roof",
        "tower-side",
        "entry",
        "balcony",
        "cottage-roof",
        "cottage-wall",
        "landing",
    ):
        obs = [r for r in marks if r["group"] == group]
        ys = [num(r["hit_y"]) for r in obs if r["hit_y"]]
        extent = f"{min(ys):.2f} to {max(ys):.2f} m" if ys else "no hit"
        print(f"  {group:<15} {len(ys)}/{len(obs)}   {extent}")
    return dict(rotation=turn, walk=route, levels=levels, treads=counts, hits=hits, balcony=arc)


def layers(rays, rows):
    """Match the second read to each measured ray, including every miss and deeper hit."""
    buckets = {key: [] for key in rays}
    for r in rows:
        key = r["group"]
        if key not in rays:
            raise ValueError(f"Unknown layered ray {key}")
        origin, delta = rays[key]
        same([r[k] for k in ("x", "y", "z", "dx", "dy", "dz")], [*origin, *delta], key)
        beam = buckets[key]
        if len(beam) >= 8 or int(r["order"]) != len(beam) or (beam and beam[-1]["layer"] == "empty"):
            raise ValueError(f"Unexpected hit order at {key}")
        if r["layer"] == "empty":
            if beam or any(r[k] for k in ("distance", "hit_x", "hit_y", "hit_z", "geometry", "material")):
                raise ValueError(f"False miss at {key}")
        else:
            if r["layer"] not in ("solid", "glow", "beam", "textured plane"):
                raise ValueError(f"Unknown surface at {key}")
            if (r["layer"] in ("glow", "beam")) != (r["material"] == "ShaderMaterial"):
                raise ValueError(f"Unexpected material at {key}")
            length = math.hypot(*delta)
            dist = num(r["distance"])
            if not 0 <= dist <= length or (beam and dist < num(beam[-1]["distance"])):
                raise ValueError(f"Depth at {key}")
            point = [a + step * dist / length for a, step in zip(origin, delta, strict=True)]
            same([r[k] for k in ("hit_x", "hit_y", "hit_z")], point, key)
        beam.append(r)
    if not all(buckets.values()):
        raise ValueError("Missing layered ray")
    return buckets


def floor_layers(points, name, rows):
    rays = {}
    for p in points:
        key = name + "-" + str(p["frame"])
        if key in rays:
            raise ValueError("Repeated sample")
        rays[key] = ((num(p["x"]), num(p.get("foot_y", p.get("y"))) + 0.65, num(p["z"])), (0, -1.4, 0))
    return unsupported(layers(rays, rows))


def unsupported(hits):
    return [
        k
        for k, entries in hits.items()
        if not any(r["layer"] == "solid" and abs(num(r["distance"]) - 0.65) <= 0.30 for r in entries)
    ]


def verify_layers(load, path, tag, slot="l02"):
    """Read both walks at the final balcony pose. The light can move between inspections."""
    positions = load(f"{path}/positions.csv")
    centers = load(f"{path}/centers-support.csv")
    feet = floor_layers(positions, "foot", load(f"{tag}/foot.csv"))
    missing = floor_layers(centers, "tread", load(f"{tag}/tread.csv"))
    head = load(f"{path}/clearance.csv")
    clearance(positions, head, LAYOUTS[slot, False].eye)
    rays = {p["group"]: (R["location"](p), tuple(num(p[k]) for k in ("dx", "dy", "dz"))) for p in head}
    buckets = layers(rays, load(f"{tag}/head.csv"))
    by_kind = {}
    for key, entries in buckets.items():
        for k in {v["layer"] for v in entries} - {"empty"}:
            by_kind.setdefault(k, []).append(key)
    if path == "circuit" or slot == "l03":
        for ray in head:
            hit = buckets[ray["group"]][0]
            if any(hit[k] != ray[k] for k in ("hit_x", "hit_y", "hit_z", "geometry", "face")):
                raise ValueError("First and layered readings disagree at final pose")
    # Resolve each missed approach sample along the Z axis, using 5 mm offsets.
    seams = {}
    for p in load(f"{path}/approach-support.csv"):
        if p["hit_y"] and abs(num(p["hit_y"]) - num(p["foot_y"])) < 0.30:
            continue
        i = int(p["frame"])
        sample = next(r for r in positions if int(r["frame"]) == i)
        x, y, z = R["location"](sample)
        offsets = {
            f"step-{i}-offset-{mm}": ((x, y + 0.65, z - mm / 1000), (0, -1.4, 0))
            for mm in range(-80, 81, 5)
        }
        nearby = [v for v in load(f"{tag}/step.csv") if v["group"].startswith(f"step-{i}-")]
        seams[i] = [int(g.split("offset-")[-1]) for g in unsupported(layers(offsets, nearby))]
    print(
        f"  Second read of {path}  {len(positions) - len(feet)}/{len(positions)} supported feet, {len(centers) - len(missing)}/{len(centers)} tread centres"
    )
    print(
        "  Eye segments by kind",
        {k: len(v) for k, v in by_kind.items()},
        "approach misses by frame and offset in mm",
        seams,
    )
    return dict(foot=feet, tread=missing, eyes=by_kind, approach=seams)


def first_walk(load):
    pts = load("climb/positions.csv")
    route = A["check_positions"](pts, load("climb/route.csv"), 1.63, False)
    jumps = []
    for a, b in zip(pts, pts[1:]):
        if (a["leg"], b["leg"]) == ("gallery", "stairs"):
            jumps.append((int(a["frame"]), int(b["frame"]), math.dist(R["location"](a), R["location"](b))))
    if not jumps or max(v[2] for v in jumps) != route["largest_sample_gap_m"]:
        raise ValueError("First walk transition differs from the original recording")
    for start, end, dist in jumps:
        print(
            f"  First walk returned to stairs from balcony between frames {start} and {end}, a jump of {dist:.3f} m"
        )
    return jumps


def read_l02(root=HERE / "results/l02/01"):
    print("Virtual Matter")
    inspect(A["evidence"](root / "vm", "l02"), True)
    print("Three.js")
    load = A["evidence"](root / "three", "l02")
    first_walk(load)
    inspect(load, False, "circuit")
    verify_layers(load, "climb", "layers")
    verify_layers(load, "circuit", "circuit-layers")


def controller(folder, info):
    """Check that the isolated actor uses unchanged source slices when the full files are present."""
    if info["source"] != "Skerry Walk.lua" or info["step_seconds"] != 1 / 120:
        raise ValueError("Unexpected walk script")

    def sha(data):
        return hashlib.sha256(data).hexdigest()

    files = json.loads((folder / "source.json").read_bytes())
    original = files[info["source"]]
    if original["sha256"] != info["sha256"]:
        raise ValueError("Controller metadata mismatch")
    archive, probe = folder / "source.zip", folder / "climb/probes/walker.lua"
    if not archive.exists() or not probe.exists():
        print(
            "  Script digest agrees with the index. Full source and probe are needed for the byte comparison."
        )
        return False
    record = json.loads((folder / "result.json").read_bytes())
    if (
        sha(archive.read_bytes()) != record["source_sha256"]
        or sha(probe.read_bytes()) != record["review"]["evidence_digest"]["climb/probes/walker.lua"]
    ):
        raise ValueError("Source archive or controller probe differs")
    with ZipFile(archive) as z:
        if z.getinfo(info["source"]).file_size != original["bytes"] or original["bytes"] > 1024 * 1024:
            raise ValueError("Unexpected controller length")
        raw = z.read(info["source"])
    if sha(raw) != original["sha256"]:
        raise ValueError("Source bytes differ")
    lines = raw.splitlines(keepends=True)
    sections = []
    for part in info["slices"]:
        i, n = part["first_line"] - 1, part["line_count"]
        if i < 0 or n < 1 or i + n > len(lines):
            raise ValueError("Source interval")
        section = b"".join(lines[i : i + n])
        if sha(section) != part["sha256"]:
            raise ValueError("Source section differs")
        sections.append(section)
    expected = [
        raw[raw.index(start) : raw.index(stop)]
        for start, stop in (
            (b"local self={}", b"local function toggle()"),
            (b"local function valid(", b"local function pose("),
        )
    ]
    if sections != expected or not all(expected) or not probe.read_bytes().startswith(b"".join(expected)):
        raise ValueError("Walk probe does not match the two source sections")
    print("  The two movement sections match the submitted source byte for byte")
    return True


def pier_sections(load):
    """Compare two scans around every unsupported approach sample in Eider Light."""
    misses = [r for r in load("climb/approach-support.csv") if not r["hit_y"]]
    if not misses:
        raise ValueError("Missing original pier observations")
    first = load("seams/offsets.csv")
    full = A["batch"](load, "section/offsets")
    if len(first) != len(misses) * 33 or len(full) != len(misses) * 3 * 81:
        raise ValueError("Incomplete pier scan")
    first, full = iter(first), iter(full)
    spans = {}
    for pt in misses:
        i = int(pt["frame"])
        x, y, z = (num(pt[k]) for k in ("x", "foot_y", "z"))

        def check(ray, label, side, offset):
            origin = (x + side / 1000, y + 0.65, z - offset / 1000)
            hit = record_ray(ray, label, origin, (0, -1.4, 0))
            if hit:
                if int(ray["kind"]) != 3 or int(ray["flag_editable"]) != 1:
                    raise ValueError("Unexpected surface in pier scan")
                if abs(num(ray["hit_y"]) - y) > 0.30:
                    raise ValueError("Pier surface outside foot tolerance")
                if (
                    max(abs(num(ray[k]) - v) for k, v in (("hit_x", origin[0]), ("hit_z", origin[2])))
                    > 0.002
                ):
                    raise ValueError("Misplaced pier hit")
            return hit

        centre = {j: check(next(first), f"board-{i}-offset-{j}", 0, j) for j in range(-80, 81, 5)}
        for side in (-300, 0, 300):
            flags = {}
            for j in range(-200, 201, 5):
                flags[j] = check(next(full), f"plank-{i}-x-{side}-offset-{j}", side, j)
                if side == 0 and j in centre and flags[j] != centre[j]:
                    raise ValueError("Pier scans disagree")
            if flags[0] or not (flags[-200] and flags[200]):
                raise ValueError("Unbounded or missing deck opening")
            before = max(j for j, hit in flags.items() if hit and j < 0)
            after = min(j for j, hit in flags.items() if hit and j > 0)
            spans[i, side] = (before, after)
        print(
            f"  Approach frame {i}   nearest supported offsets in mm at x − 30 cm, x and x + 30 cm",
            [spans[i, s] for s in (-300, 0, 300)],
        )
    return spans


def stair_views(load):
    """Check clearance at the guest's own eye positions, independent of the simulated walk."""
    poses = {}
    for key in ("guest", "action"):
        for step in load(f"{key}/touch.json")["steps"]:
            r = step.get("reading")
            if r and "-flight-" in step["step"] and 1 < num(r["stair"]) < 26:
                poses[step["step"]] = {k: r[k] for k in ("x", "y", "z", "yaw", "pitch", "stair")}
    if len(poses) != 6 or load("sight/samples.json")["input"] != poses:
        raise ValueError("Guest pose mismatch")
    rays = load("sight/views.csv")
    if len(rays) != 13 * len(poses):
        raise ValueError("Incomplete guest clearance scan")
    rows = iter(rays)
    forward = {}
    residuals = []
    for name, p in poses.items():
        eye = tuple(num(p[k]) for k in "xyz")
        pitch = math.radians(num(p["pitch"]))
        for offset in (-30, -15, 0, 15, 30):
            yaw = math.radians(num(p["yaw"]) + offset)
            direction = (
                -6 * math.sin(yaw) * math.cos(pitch),
                -6 * math.sin(pitch),
                -6 * math.cos(yaw) * math.cos(pitch),
            )
            row = next(rows)
            hit = record_ray(row, f"{name}-heading-{offset}", eye, direction)
            if hit:
                point = tuple(num(row["hit_" + k]) for k in "xyz")
                distance = math.dist(eye, point)
                engine_range = num(row["distance"])
                end = [p0 + v * engine_range / 6 for p0, v in zip(eye, direction)]
                residuals.append(math.dist(end, point))
                # This secondary diagnostic has a post hoc 1 cm tolerance. Report the discrepancy.
                if not 0 < engine_range <= 6 or residuals[-1] > 0.01:
                    raise ValueError("Unexpected distance from guest eye")
                if offset == 0:
                    forward[name] = round(distance, 3)
        for i in range(8):
            angle = i * math.pi / 4
            if record_ray(
                next(rows), f"{name}-clear-{i}", eye, (0.35 * math.cos(angle), 0, 0.35 * math.sin(angle))
            ):
                raise ValueError("Surface near the recorded eye")
    print(
        "  Guest views   48 short horizontal rays clear. First surface along each heading in metres",
        forward,
    )
    print(
        f"  Largest difference between reported and reconstructed hit points  {max(residuals) * 1000:.2f} mm"
    )
    return forward


def read_l03(root=HERE / "results/l03/01"):
    print("Virtual Matter")
    load = A["evidence"](root / "vm", "l03")
    controller(root / "vm", load("climb/controller.json"))
    inspect(load, True, slot="l03")
    pier_sections(load)
    stair_views(load)
    print("Three.js")
    load = A["evidence"](root / "three", "l03")
    inspect(load, False, slot="l03")
    verify_layers(load, "climb", "climb-layers", "l03")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slot", nargs="?", choices=("l02", "l03"), default="l02")
    parser.add_argument("--results", type=Path, default=HERE / "results")
    args = parser.parse_args()
    action = read_l02 if args.slot == "l02" else read_l03
    action(args.results / args.slot / "01")
