"""Audit the measured light, staircase, landing and outer walk from L02.

The Virtual Matter observations include a separate controller, plus signed-out
guest walks. The Three.js route uses keyboard input with a controlled browser
clock. Only the recorded route samples are used here. Inspect the views, controls
and original probes alongside these figures.
"""

import math
from pathlib import Path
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


def treads(vm, probes):
    # Check every constructed step against its source dimensions and axis.
    n = 96 if vm else 90
    if len(probes) != n:
        raise ValueError("Tread count")
    for i, p in enumerate(probes):
        if int(p["frame"]) != i + 1:
            raise ValueError("Tread order")
        if vm:
            a = math.radians(7.5 * (i + 0.5))
            expected = (2.2 * math.sin(a), 1.5 + 0.175 * (i + 1), 2.2 * math.cos(a))
        else:
            a = math.pi / 2 + (i + 0.5) * math.pi / 18
            expected = (-4 + 1.66 * math.sin(a), 5.5 + 0.18 * (i + 1), -4 + 1.66 * math.cos(a))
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


def inspect(load, vm, tag="climb"):
    base = "native" if vm else tag
    tread_folder = "treads" if vm else tag
    eye = 1.65 if vm else 1.63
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
        if any(abs(num(p["seconds"]) - int(p["frame"]) / 60) > 1e-6 for p in points):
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
    treads(vm, centers)
    counts = support(centers, A["batch"](load, tread_folder + "/centers"), "tread")
    L["summary"]("tread centres", counts)
    rays = A["batch"](load, tag + "/clearance")
    hits = clearance(points, rays, eye)
    print("  Eye segments with hits", len(hits), "of", len(rays), "starting at frames", hits)
    arc = ring(points, load(tag + "/gallery.csv"), (0, 0) if vm else (-4, -4), 3.45 if vm else 3.27)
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


def verify_layers(load, path, tag):
    """Read both walks at the final balcony pose. The light can move between inspections."""
    positions = load(f"{path}/positions.csv")
    centers = load(f"{path}/centers-support.csv")
    feet = floor_layers(positions, "foot", load(f"{tag}/foot.csv"))
    missing = floor_layers(centers, "tread", load(f"{tag}/tread.csv"))
    head = load(f"{path}/clearance.csv")
    clearance(positions, head, 1.63)
    rays = {p["group"]: (R["location"](p), tuple(num(p[k]) for k in ("dx", "dy", "dz"))) for p in head}
    buckets = layers(rays, load(f"{tag}/head.csv"))
    by_kind = {}
    for key, entries in buckets.items():
        for k in {v["layer"] for v in entries} - {"empty"}:
            by_kind.setdefault(k, []).append(key)
    if path == "circuit":
        for ray in head:
            hit = buckets[ray["group"]][0]
            if any(hit[k] != ray[k] for k in ("hit_x", "hit_y", "hit_z", "geometry", "face")):
                raise ValueError("First and layered readings disagree at final pose")
    # Along the pier centreline, in 5 mm increments either side of the missed ray.
    sample = next(r for r in positions if int(r["frame"]) == 29)
    x, y, z = R["location"](sample)
    offsets = {
        f"step-29-offset-{mm}": ((x, y + 0.65, z - mm / 1000), (0, -1.4, 0)) for mm in range(-80, 81, 5)
    }
    nearby = [v for v in load(f"{tag}/step.csv") if v["group"].startswith("step-29-")]
    seams = [int(g.split("offset-")[-1]) for g in unsupported(layers(offsets, nearby))]
    print(
        f"  Second read of {path}  {len(positions) - len(feet)}/{len(positions)} supported feet, {len(centers) - len(missing)}/{len(centers)} tread centres"
    )
    print("  Eye segments by kind", {k: len(v) for k, v in by_kind.items()}, "pier misses in mm", seams)
    return dict(foot=feet, tread=missing, eyes=by_kind, pier=seams)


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


if __name__ == "__main__":
    read_l02()
