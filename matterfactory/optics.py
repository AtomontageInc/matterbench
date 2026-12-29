"""Exact brush intervals along the barrel and each of the three sight lines."""

import math
from .design import need
from .markers import _covers

YAW = (0, 1, 2, 1, 0, -1, -2, -1)
TILT = (0, 1, 2, 1)


def axes(pan, tilt):
    """Right, up, forward basis after a negative Y turn and local X elevation."""
    a, e = math.radians(pan * 24), math.radians(tilt * 18)
    ca, sa, ce, se = math.cos(a), math.sin(a), math.cos(e), math.sin(e)
    return (ca, 0, sa), (-sa * se, ce, ca * se), (sa * ce, se, -ca * ce)


def _dot(a, b):
    return sum(i * j for i, j in zip(a, b, strict=True))


def _add(a, b, t=1):
    return [i + t * j for i, j in zip(a, b, strict=True)]


def _slab(pos, speed, bottom, top):
    if abs(speed) < 1e-12:
        return (-math.inf, math.inf) if bottom <= pos <= top else (1, 0)
    a, b = (bottom - pos) / speed, (top - pos) / speed
    return (a, b) if speed > 0 else (b, a)


def _round(p, v, radius):
    a, b, c = _dot(v, v), _dot(p, v), _dot(p, p) - radius**2
    if a < 1e-22:
        return (-math.inf, math.inf) if c <= 0 else (1, 0)
    det = b * b - a * c
    if det <= 0:
        return (1, 0)
    half = math.sqrt(det)
    return ((-b - half) / a, (-b + half) / a)


def interval(b, origin, direction):
    """Convex interval in ray coordinates, possibly empty. 'rod' is flat, 'bar' rounded."""
    p = _add(origin, b[3:6], -1)
    if b[0] == "box":
        ends = [_slab(x, t, -w / 2, w / 2) for x, t, w in zip(p, direction, b[6:], strict=True)]
        return max(a for a, _ in ends), min(z for _, z in ends)
    if b[0] == "ball":
        return _round(p, direction, b[-1])
    delta = _add(b[6:9], b[3:6], -1)
    length = math.hypot(*delta)
    axis = [x / length for x in delta]
    h, k = _dot(p, axis), _dot(direction, axis)
    a, z = _slab(h, k, 0, length)
    i, j = _round(_add(p, axis, -h), _add(direction, axis, -k), b[-1])
    lower, upper = max(a, i), min(z, j)
    if b[0] == "rod":
        return lower, upper
    spans = [
        (x, y)
        for x, y in (
            (lower, upper),
            _round(p, direction, b[-1]),
            _round(_add(p, delta, -1), direction, b[-1]),
        )
        if x < y
    ]
    return (min(x for x, _ in spans), max(y for _, y in spans)) if spans else (1, 0)


def first(ops, origin, direction, start, stop):
    """Frontmost surviving add and distance. Later cuts expose earlier stock behind the cut."""
    pending = [(start, stop)]
    hit = (math.inf, 0)
    for n in range(len(ops), 0, -1):
        b = ops[n - 1]
        a, z = interval(b, origin, direction)
        if z <= start or a >= stop or z - a <= 1e-10:
            continue
        left = []
        for lo, hi in pending:
            if lo >= hit[0]:
                continue
            if a >= hi or z <= lo:
                left.append((lo, hi))
                continue
            if b[1] != "cut":
                hit = min(hit, (max(lo, a), n))
            if a > lo:
                left.append((lo, a))
            if z < hi:
                left.append((z, hi))
        pending = left
        if not pending:
            break
    return hit


def aperture(d, pan, tube, goal):
    """Cast nine parallel rays. Invert only the transforms active when the barrel stops."""
    offset = goal["offset"]
    x, y = goal["yaw"], goal["pitch"]
    pivot = pan["pivot"]
    distance = math.hypot(*offset)
    bases = [axes(x, y), axes(0, y), axes(0, 0)]
    for i in range(-1, 8):
        u, v = (0, 0) if i < 0 else (0.014 * math.cos(i * math.pi / 4), 0.014 * math.sin(i * math.pi / 4))
        for p in d["parts"]:
            r, up, f = bases[2 if p is tube else 1 if p is pan else 0]
            start = _add(_add(pivot, r, u), up, v)
            t, n = first(p["brushes"], start, f, -0.5, distance)
            if p["id"] == goal["part"]:
                need(n == goal["brush"], "Another feature obscures a target")
            else:
                need(t > distance, "Sight line obstructed by " + p["id"])


def rules(d):
    s = d["sight"]
    need(
        d["mode"] == "index" and type(s) is dict and set(s) == {"pan", "tube", "stars"},
        "Sight requires an index gimbal and three stars",
    )
    parts = {p["id"]: p for p in d["parts"]}
    need(all(type(s[a]) is str and s[a] in parts for a in ("pan", "tube")), "Unknown sight axis")
    pan, tube = parts[s["pan"]], parts[s["tube"]]
    need(
        pan["drive"] == ["swing", "y", -48] and not pan.get("parent") and "window" not in pan,
        "Use an independent -48 degree Y pan",
    )
    need(
        tube["drive"] == ["swing", "x", 36]
        and tube.get("parent") == pan["id"]
        and "window" not in tube
        and tube["pivot"] == pan["pivot"],
        "Pitch the barrel 36 degrees around the pan pivot",
    )
    reward = []
    for p in parts.values():
        if p is not pan and p is not tube and p["drive"][0] != "fixed":
            need(
                p["drive"][0] in ("swing", "slide") and ("parent" not in p or p["parent"] in reward),
                "Keep prize motion independent of the two axes",
            )
            reward.append(p["id"])
    need(reward, "Add a mechanical reward")
    for h in (-0.12, -0.24):
        for i in range(8):
            origin = _add(pan["pivot"], (0, 0, h))
            t, _ = first(
                tube["brushes"], origin, [math.cos(i * math.pi / 4), math.sin(i * math.pi / 4), 0], 0, 0.22
            )
            need(0.019 <= t <= 0.18, "Build a hollow optical barrel around the -Z axis")
    need(type(s["stars"]) is list and len(s["stars"]) == 3, "Assign three fixed spherical targets")
    targets = []
    for star in s["stars"]:
        need(
            type(star) is list and len(star) == 2 and type(star[0]) is str and star[0] in parts,
            "Invalid star part",
        )
        p, n = parts[star[0]], star[1]
        need(
            p["drive"][0] == "fixed" and type(n) is int and 1 <= n <= len(p["brushes"]),
            "Invalid fixed target",
        )
        b = p["brushes"][n - 1]
        need(b[0] == "ball" and b[1] != "cut" and 0.05 <= b[-1] <= 0.12, "Each target needs a solid sphere")
        need(not any(_covers(a, b[3:6]) for a in p["brushes"][n:]), "Covered star centre")
        offset = _add(b[3:6], pan["pivot"], -1)
        radius = math.hypot(*offset)
        need(0.8 <= radius <= 2.4, "Target distance must be 0.8–2.4 metres")
        direct = [v / radius for v in offset]
        err, yaw, pitch = min(
            (math.dist(axes(a, e)[2], direct), a, e) for a in range(-2, 3) for e in range(3) if a or e
        )
        need(
            err < 0.0001 and not any(g["yaw"] == yaw and g["pitch"] == pitch for g in targets),
            "Choose distinct attainable sightings away from home",
        )
        goal = dict(
            part=p["id"], brush=n, yaw=yaw, pitch=pitch, offset=offset, direction=direct, colour=b[2]
        )
        aperture(d, pan, tube, goal)
        targets.append(goal)
    need(
        len({g["pitch"] for g in targets}) > 1 and any(g["yaw"] for g in targets),
        "Choose goals that use both axes",
    )
    return dict(pan=s["pan"], tube=s["tube"], pivot=pan["pivot"], targets=targets)
