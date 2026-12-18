"""Identify the moving surface under the wire over Aldersee's No. 7 car.

The two platforms are 20 m apart along Z. An empty train can be called
from Pine Point. Match the first four surfaces in each stationary scene
ray to triangles on the original vehicle and on its surroundings. Then
follow those same vertices when the car has reached the second stop.
"""

import argparse
import json
import math
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
boarding = runpy.run_path(str(HERE / "audit_boarding.py"))
finite = boarding["finite"]


def vector(xyz):
    if len(xyz) != 3 or any(type(x) not in (int, float) for x in xyz):
        raise ValueError("Expected three coordinates")
    return tuple(map(finite, xyz))


def vertical_hit(triangle, x, z):
    """Height of a triangle at (x, z) by barycentric interpolation."""
    (a, y1, b), (c, y2, d), (e, y3, f) = map(vector, triangle)
    det = (d - f) * (a - e) + (e - c) * (b - f)
    if abs(det) < 1e-12:
        raise ValueError("No unique vertical intersection")
    u = ((d - f) * (x - e) + (e - c) * (z - f)) / det
    v = ((f - b) * (x - e) + (a - e) * (z - f)) / det
    w = 1 - u - v
    if min(u, v, w) < -1e-5:
        raise ValueError("Reported surface lies outside the triangle")
    return u * y1 + v * y2 + w * y3


def identity(h):
    index = h["ordinal"], h["face"]
    if any(type(n) is not int or n < 0 for n in index):
        raise ValueError("Invalid mesh or face index")
    return index


def triangles(snapshot):
    out = {}
    for h in snapshot["faces"]:
        key = identity(h)
        if key in out or key[0] >= snapshot["mesh_count"] or type(h["on_car"]) is not bool:
            raise ValueError("Repeated or invalid face")
        tri = list(map(vector, h["triangle"]))
        if len(tri) != 3:
            raise ValueError("Expected three vertices")
        out[key] = (h["on_car"], tri)
    return out


def layers(survey, station, lines, before, after):
    """Recover the intersections independently of the observer's reported heights."""
    a, b = map(triangles, (before, after))
    if a.keys() != b.keys() or not a:
        raise ValueError("Different triangle inventories")
    dz = finite(after["car_z"]) - finite(before["car_z"])
    residuals = []
    for key, (aboard, tri) in a.items():
        aboard2, next_tri = b[key]
        if aboard != aboard2:
            raise ValueError("Changed car membership")
        for (x, y, z), other in zip(tri, next_tri, strict=True):
            residuals.append(math.dist((x, y, z + (dz if aboard else 0)), other))
    first = []
    under = []
    used = set()
    expected = boarding["transects"](lines)
    for probe, ray, record, hits in zip(expected, survey["rays"], station, survey["surfaces"], strict=True):
        if ray != probe:
            raise ValueError("Station ray positions changed")
        if not ray[0].startswith("car-"):
            continue
        name, x, y, z, dx, dy, dz_ray = ray
        if dx or dz_ray or dy >= 0:
            raise ValueError("Expected a downward probe")
        h = boarding["verify_ray"](record, name, [x, y, z], [dx, dy, dz_ray], "three")
        if not h or len(hits) != min(int(record["intersections"]), survey["limit_per_ray"]):
            raise ValueError("Missing surface")
        previous = 0
        onboard = []
        for i, item in enumerate(hits):
            key = identity(item)
            used.add(key)
            on_car, triangle = a[key]
            height = vertical_hit(triangle, x, z)
            distance = y - height
            if (
                not previous - 1e-6 <= distance <= -dy + 1e-6
                or abs(distance - finite(item["distance"])) > 1e-5
                or math.dist((x, height, z), vector(item["point"])) > 1e-5
            ):
                raise ValueError("Intersection disagrees with the triangle")
            if i == 0:
                if key != (int(record["ordinal"]), int(record["face"])) or abs(height - h[0]) > 1e-5:
                    raise ValueError("First surface disagrees with the survey")
                first.append((on_car, height))
            if on_car:
                onboard.append(height)
            previous = distance
        if onboard:
            under.append(max(onboard))
    if not first or used != a.keys():
        raise ValueError("Missing or unused triangles")
    return dict(
        rays=len(first),
        fixed_first=sum(not car for car, _ in first),
        first_heights_m=[min(y for _, y in first), max(y for _, y in first)],
        car_hits=len(under),
        car_heights_m=under,
        car_change_z_m=dz,
        car_faces=sum(v[0] for v in a.values()),
        fixed_faces=sum(not v[0] for v in a.values()),
        max_vertex_residual_m=max(residuals),
    )


def movement(book, device, before, after):
    """Check that the empty car changed stations after a tap. Do not count this as a ride."""
    steps = [s for s in book["steps"] if s["step"].startswith(device + "-")]
    report = boarding["summarize"](steps)
    names = [s["step"] for s in steps]
    start, end = names.index(before["step"]), names.index(after["step"])
    if report["rides"] or report["unavailable"] or end <= start + 1:
        raise ValueError("Missing or occupied service")
    trip = steps[start : end + 1]
    obs = [s["reading"] for s in trip]
    first, last = obs[0], obs[-1]
    actions = [c["op"] for s in trip[1:] for c in s["args"]["actions"] if c["op"] != "wait"]
    if (
        actions != ["tap"]
        or first["offer"] != "Call train"
        or last["offer"] != "Board train"
        or first["running"]
        or last["running"]
        or not any(r["running"] for r in obs)
        or any(
            abs(finite(r["car_z"]) - finite(f["car_z"])) > 1e-5 for r, f in [(first, before), (last, after)]
        )
    ):
        raise ValueError("Unmatched train call")
    player = [boarding["position"](r, "actor_") for r in obs]
    return dict(
        observed=len(player),
        max_player_shift_m=max(math.dist(p, player[0]) for p in player),
        stops=[first["stop_index"], last["stop_index"]],
    )


def audit(get, folder, device):
    before, after = (get(f"{folder}/{device}-{name}-faces.json") for name in ["platform", "arrived"])
    if before["step"] != device + "-platform" or after["step"] != device + "-arrived":
        raise ValueError("Wrong orientation or station")
    book = get(folder + "/touch.json")
    if folder == "summon-measure":
        initial = get("mapping/desktop-order.json")
        if initial["total"] != initial["visible"] or any(
            row["index"] != row["ordinal"] for row in initial["rows"]
        ):
            raise ValueError("The initial scene indices are ambiguous")
        for sample in before, after:
            order = get(f"{folder}/{sample['step']}-order.json")
            if sample["mesh_count"] != initial["total"] or order["total"] != initial["total"]:
                raise ValueError("The scene inventory changed")
            if not all(face["visible"] is True for face in sample["faces"]):
                raise ValueError("An inspected face belongs to a hidden object")
    return {
        **movement(book, device, before, after),
        **layers(
            get("station/initial-intersections.json"),
            get("station/initial.csv"),
            get("station/lines.json")["lines"],
            before,
            after,
        ),
    }


def inspect(root, turn):
    path = root / "e05" / f"{turn:02d}" / "three"
    get = boarding["load_evidence"](path, "e05", turn)
    files = json.loads((path / "result.json").read_text())["review"]["evidence_digest"]
    data = {}
    for name in sorted(files):
        if not name.startswith("summon") or not name.endswith("/touch.json"):
            continue
        folder = name.split("/")[0]
        book = get(name)
        if (book["slot"], book["arm"], book["turn"]) != ("e05", "three", turn):
            raise ValueError("Wrong station recording")
        for device in ["portrait", "landscape"]:
            if device not in book.get("additional", {}):
                continue
            key = f"{folder}/{device}"
            if f"{key}-arrived-faces.json" in files:
                data[key] = audit(get, folder, device)
            elif book["additional"][device].get("complete"):
                values = {row["step"]: row.get("reading") for row in book["steps"]}
                endpoints = [
                    dict(step=device + "-" + action, car_z=values[device + "-" + action]["car_z"])
                    for action in ("platform", "arrived")
                ]
                data[key] = dict(**movement(book, device, *endpoints), faces_unavailable=True)
            else:
                data[key] = dict(unavailable=True)
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--turn", type=int, choices=range(4, 11), default=4)
    args = parser.parse_args()
    print(json.dumps(inspect(HERE / "results", args.turn), indent=2, allow_nan=False))
