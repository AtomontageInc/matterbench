"""Recheck E05 resident positions, camera projections and unobstructed samples.

A ray reaching a resident cannot demonstrate that a viewer could recognise
the character in an image. Check the pictures and the scripts separately.
All spans below are horizontal distances between observations, not the
length of a complete walk.
"""

import argparse
from itertools import combinations
import json
import math
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
load_evidence = runpy.run_path(str(HERE / "audit_village.py"))["evidence"]
span = runpy.run_path(str(HERE / "audit_residents.py"))["span"]


def number(x):
    if type(x) not in (int, float) or not math.isfinite(x):
        raise ValueError("Invalid observation")
    return x


def vector(p):
    if len(p) != 3:
        raise ValueError("Expected three spatial coordinates")
    return tuple(map(number, p))


def dot(a, b):
    return math.fsum(u * v for u, v in zip(a, b, strict=True))


def difference(a, b):
    return tuple(u - v for u, v in zip(a, b, strict=True))


def basis(camera):
    origin = vector(camera["eye"])
    axes = tuple(vector(camera[k]) for k in ("right", "up", "forward"))
    if any(abs(dot(v, v) - 1) > 0.0005 for v in axes) or any(
        abs(dot(v, w)) > 0.0005 for v, w in combinations(axes, 2)
    ):
        raise ValueError("Expected orthogonal unit camera axes")
    scales = tuple(map(number, camera["scale"]))
    if len(scales) != 2 or min(scales) <= 0:
        raise ValueError("Invalid camera scales")
    return origin, axes, scales


def projected(camera, ray):
    """Check a forward ray against both the view rectangle and the recorded first hit."""
    eye, axes, scales = camera
    axis = difference(vector(ray["target"]), eye)
    length = math.hypot(*axis)
    if length < 1e-5:
        raise ValueError("Target at the camera")
    side, vertical, depth = [dot(axis, v) for v in axes]
    x, y = side * scales[0], vertical * scales[1]
    inside = depth > 0 and max(abs(x), abs(y)) <= depth
    tag = ray["first"]
    if tag not in ("body", "other", "miss", "unavailable"):
        raise ValueError("Unknown hit classification")
    if tag in ("body", "other"):
        delta = difference(vector(ray["hit"]), eye)
        along = dot(delta, axis) / length
        perpendicular = math.dist(delta, [v * along / length for v in axis])
        if perpendicular > 0.015 or along < 0 or along > length + 1.01:
            raise ValueError("The reported hit is outside the sightline")
    elif ray.get("hit") is not None:
        raise ValueError("Unexpected point for a missing intersection")
    return inside, inside and tag == "body"


def identity(name):
    if not isinstance(name, str) or not name.strip():
        raise ValueError("Missing subject or observation label")
    return name


def check_parts(person):
    """Match the point being tracked to the first component and recompute active totals."""
    parts = person["parts"]
    if not parts or vector(parts[0]["position"]) != vector(person["position"]):
        raise ValueError("Body origin differs from the measured part")
    names = set()
    voxels = meshes = 0
    for part in parts:
        name = identity(part["part"])
        if name in names:
            raise ValueError("Duplicate body part")
        names.add(name)
        vector(part["position"])
        axis = vector(part["forward"])
        if abs(dot(axis, axis) - 1) > 0.0005:
            raise ValueError("Invalid body orientation")
        active, volume, count = part["active"], part["volume"], part["meshes"]
        if any(type(x) is not int or x < 0 for x in [active, volume, count]) or max(active, volume) > 1:
            raise ValueError("Invalid component state")
        if active:
            voxels += volume
            meshes += count
    if (voxels, meshes, voxels + meshes > 0) != (person["voxels"], person["meshes"], person["active"]):
        raise ValueError("Component totals differ")


def summarize(series, arm):
    if arm not in ("vm", "three") or series["arm"] != arm:
        raise ValueError("Unknown or mismatched environment")
    tracks = {}
    moments = {}
    last = -1
    for frame in series["samples"]:
        key = identity(frame["shot"])
        t = number(frame["seconds"])
        if t < 0 or t <= last or key in moments:
            raise ValueError("Repeated or unordered observations")
        camera = basis(frame["camera"])
        moments[key] = t
        last = t
        for person in frame["actors"]:
            name = identity(person["name"])
            track = tracks.setdefault(name, {})
            if key in track or type(person["active"]) is not bool:
                raise ValueError("Repeated subject or invalid state")
            x, _, z = vector(person["position"])
            voxels, meshes, triangles = [person[k] for k in ["voxels", "meshes", "triangles"]]
            if any(type(n) is not int or n < 0 for n in (voxels, meshes, triangles)):
                raise ValueError("Invalid component count")
            if "parts" in person:
                check_parts(person)
            physical = (
                (voxels > 0 and meshes == 0 and triangles == 0)
                if arm == "vm"
                else (meshes > 0 and triangles > 0)
            )
            rays = [projected(camera, r) for r in person["rays"]]
            track[key] = dict(
                site=(x, z),
                active=person["active"] and physical,
                in_frame=any(r[0] for r in rays),
                clear=any(r[1] for r in rays),
                camera=camera[0],
            )
    if not tracks:
        raise ValueError("No people observed")
    people = {}
    for name, track in tracks.items():
        valid = {k: r for k, r in track.items() if r["active"]}
        seen = {k: r for k, r in valid.items() if r["clear"]}
        stationary = [
            math.dist(a["site"], b["site"])
            for a, b in combinations(seen.values(), 2)
            if math.dist(a["camera"], b["camera"]) < 0.01
        ]
        people[name] = dict(
            observations=len(track),
            active=len(valid),
            projected=sum(r["in_frame"] for r in valid.values()),
            unobstructed=len(seen),
            active_span_m=span([r["site"] for r in valid.values()]) if len(valid) > 1 else None,
            unobstructed_span_m=span([r["site"] for r in seen.values()]) if len(seen) > 1 else None,
            fixed_eye_span_m=max(stationary, default=None),
            shots=list(seen),
        )
    pairs = []
    for a, b in combinations(sorted(tracks), 2):
        together = [
            (tracks[a][k], tracks[b][k])
            for k in moments
            if k in tracks[a] and k in tracks[b] and tracks[a][k]["active"] and tracks[b][k]["active"]
        ]
        distances = [math.dist(u["site"], v["site"]) for u, v in together]
        clear = [math.dist(u["site"], v["site"]) for u, v in together if u["clear"] and v["clear"]]
        pairs.append(
            dict(
                names=[a, b],
                active=len(distances),
                unobstructed=len(clear),
                separation_change_m=max(distances) - min(distances) if len(distances) > 1 else None,
                clear_separation_change_m=max(clear) - min(clear) if len(clear) > 1 else None,
            )
        )
    return dict(observations=len(moments), seconds=last - min(moments.values()), people=people, pairs=pairs)


def inspect(root, turn, arm):
    path = root / "e05" / f"{turn:02d}" / arm
    fetch = load_evidence(path, "e05", turn)
    hashes = json.loads((path / "result.json").read_text())["review"]["evidence_digest"]
    result = {}
    for name in sorted(hashes):
        if not name.startswith("residents") or not name.endswith("/samples.json"):
            continue
        data = fetch(name)
        if data["turn"] != turn:
            raise ValueError("Unexpected request")
        tag = name.split("/")[0]
        if tag in result:
            raise ValueError("Duplicate motion series")
        if tag == "residents-server":
            if arm != "vm" or data["reference"] != "residents/samples.json":
                raise ValueError("Unexpected editor reference")
            guest = fetch(data["reference"])["samples"][0]
            if data["shot"] != guest["shot"] or any(
                sample["camera"] != guest["camera"] or sample.get("picture") is not None
                for sample in data["samples"]
            ):
                raise ValueError("Editor series differs from the first guest viewpoint")
        for frame in data["samples"]:
            image = frame.get("picture")
            if image is not None and (not image.endswith(".jpg") or f"{tag}/{image}" not in hashes):
                raise ValueError("Missing picture in the evidence inventory")
        result[tag] = summarize(data, arm)
    return result


def repeat_rays(originals, plan, recasts):
    """Report the first surfaces on repeated probes, preserving the original readings separately."""
    roads = runpy.run_path(str(HERE / "audit_roads.py"))
    expected = {}
    for route, (points, rays) in originals.items():
        check = roads["verify_path"](points, rays, 1.65, "vm")
        selected = set(check["hits"])
        for i in check["floor"]["inspect_indices"]:
            selected.add("foot-" + str(points[i]["frame"]))
        for row in rays:
            if row["group"] in selected:
                key = route + "-" + row["group"]
                expected[key] = tuple(float(row[c]) for c in ("x", "y", "z", "dx", "dy", "dz"))
    queries = plan["queries"]
    times = list(map(number, plan["seconds"]))
    if not times or times[0] < 0 or times != sorted(set(times)):
        raise ValueError("Missing or repeated replay time")
    if len(queries) != len(expected) or {q[0] for q in queries} != set(expected):
        raise ValueError("The recheck omitted a flagged position or added an unrelated one")
    for name, *coords in queries:
        if tuple(map(number, coords)) != expected[name]:
            raise ValueError("The recheck moved a probe")
    observed = {k: [] for k in expected}
    for _, rows in zip(times, recasts, strict=True):
        for row, (name, *_) in zip(rows, queries, strict=True):
            target = expected[name]
            hit = roads["verify_ray"](row, name, target[:3], target[3:], "vm")
            if bool(row["object"]) != (hit is not None):
                raise ValueError("Object label disagrees with intersection")
            observed[name].append(row["object"] or None)
    return observed


def recheck(root, turn):
    folder = root / "e05" / f"{turn:02d}" / "vm"
    hashes = json.loads((folder / "result.json").read_text())["review"]["evidence_digest"]
    if "revisit/plan.json" not in hashes:
        return {}
    fetch = load_evidence(folder, "e05", turn)
    plan = fetch("revisit/plan.json")
    originals = {}
    for route in ["lanes", "cross", "passage"]:
        prefix = route + "/route-rays"
        parts = [k for k in hashes if k.startswith(prefix + "-") and k.endswith(".csv")]
        source = [prefix + ".csv"] if not parts else [f"{prefix}-{i}.csv" for i in range(len(parts))]
        originals[route] = (
            fetch(route + "/positions.csv"),
            [row for part in source for row in fetch(part)],
        )
    repeats = [k for k in hashes if k.startswith("revisit/repeat-") and k.endswith(".csv")]
    return repeat_rays(originals, plan, [fetch(f"revisit/repeat-{i + 1}.csv") for i in range(len(repeats))])


def static_controls(root, turn):
    """Compare the same program in the player and on the server, including empty space."""
    folder = root / "e05" / f"{turn:02d}" / "vm"
    files = json.loads((folder / "result.json").read_text())["review"]["evidence_digest"]
    if "ray-controls/plan.json" not in files:
        return {}
    verify = runpy.run_path(str(HERE / "audit_roads.py"))["verify_ray"]
    fetch = load_evidence(folder, "e05", turn)
    labels = ["guest-a", "server-a", "server-b", "guest-b"]
    if len({files[f"ray-controls/probes/{tag}.lua"] for tag in labels}) != 1:
        raise ValueError("Guest and server programs differ")
    original = fetch("native/landmarks.csv")
    points = []
    for k in range(1, 6):
        group = [r for r in original if r["group"] == f"home{k}"]
        if len(group) < 3:
            raise ValueError("Missing roof probes")
        for j, r in enumerate(group[:3]):
            points.append([f"roof-{k}-{j}", *[float(r[c]) for c in ("x", "y", "z", "dx", "dy", "dz")]])
    points.extend(
        [f"deck-{i}", 0, 3.8, z, 0, -2.36, 0] for i, z in enumerate([15.3, 16.3, 17.3, 18.3, 19.3])
    )
    points.extend([f"air-{i}", x, 71, 16, 0, 2, 0] for i, x in enumerate([-3, 0, 3]))
    if points != fetch("ray-controls/plan.json")["lines"]:
        raise ValueError("Changed static controls")
    counts = {}
    for tag in labels:
        rows = fetch(f"ray-controls/{tag}.csv")
        hits = dict(roof=0, deck=0, air=0)
        for row, (name, *coords) in zip(rows, points, strict=True):
            hit = verify(row, name, coords[:3], coords[3:], "vm")
            if hit is not None:
                hits[name.split("-")[0]] += 1
        counts[tag] = hits
    return counts


def metres(value):
    return "unavailable" if value is None else f"{value:.2f} m"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--turn", type=int, choices=range(5, 11), default=5)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    readings = {a: inspect(HERE / "results", args.turn, a) for a in ["vm", "three"]}
    repeated = recheck(HERE / "results", args.turn)
    controls = static_controls(HERE / "results", args.turn)
    if args.json:
        print(json.dumps(dict(**readings, revisits=repeated, controls=controls), indent=2, allow_nan=False))
        return
    for arm, groups in readings.items():
        if not groups:
            print(arm, "No motion records")
        for tag, r in groups.items():
            print(arm, tag, r["observations"], "observations over", round(r["seconds"], 2), "seconds")
            for name, p in r["people"].items():
                print(
                    name,
                    p["active"],
                    "active samples,",
                    p["unobstructed"],
                    "clear sightlines,",
                    "active span",
                    metres(p["active_span_m"]),
                    "clear span",
                    metres(p["unobstructed_span_m"]),
                )
            for pair in r["pairs"]:
                print(
                    " and ".join(pair["names"]),
                    pair["active"],
                    "shared samples, separation change",
                    metres(pair["separation_change_m"]),
                    "on clear sightlines",
                    metres(pair["clear_separation_change_m"]),
                )
    for tag, hits in controls.items():
        print(
            tag,
            "intersections",
            hits["roof"],
            "of 15 on roofs,",
            hits["deck"],
            "of 5 on the bridge,",
            hits["air"],
            "of 3 in open air",
        )
    if repeated:
        print("First surfaces on later casts of the same rays. The original objects are unknown.")
        for key, surfaces in repeated.items():
            print(key, ", ".join(item or "clear" for item in surfaces))
    print("Inspect images and the construction of each body before interpreting movement.")


if __name__ == "__main__":
    main()
