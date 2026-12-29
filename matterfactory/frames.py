"""A single, reproducible camera for both rest and operated poses."""

from itertools import product
from math import ceil, cos, pi, radians, sin, tan

from .design import TRANSLATIONS, bounds
from .fit import anchors


def stroke(part, amount):
    """Motion within a fractional travel window, expressed in the parent's rest frame."""
    if "window" not in part:
        return amount
    a, b = part["window"]
    t = max(0.0, min(1.0, (amount - a) / (b - a)))
    return t * t * (3 - 2 * t)


def follower(part, phase):
    """Signed follower travel relative to an already phased rest pose."""
    offset = radians(part.get("phase", 0))
    if part["drive"][0] in ("rock", "reciprocate"):
        return sin(phase + offset) - sin(offset)
    return (cos(offset) - cos(phase + offset)) * 0.5


def limits(part):
    action, _, k = part["drive"]
    offset = radians(part.get("phase", 0))
    if action in ("rock", "reciprocate"):
        return (-1 - sin(offset)) * k, (1 - sin(offset)) * k
    if action in ("sweep", "stroke"):
        return (cos(offset) - 1) * 0.5 * k, (cos(offset) + 1) * 0.5 * k
    return 0, k


def sweep(part):
    """Cover box corners at sampled joint angles. All coordinates in the root frame."""
    action, axis, k = part["drive"]
    ax = "xyz".index(axis)
    i, j = (ax + 1) % 3, (ax + 2) % 3
    lo, hi = 0, 0
    if action == "spin":
        hi = 360
    if action == "wave":
        lo, hi = -abs(k), abs(k)
    if action in ("swing", "pulse", "sweep", "rock"):
        lo, hi = limits(part)
    steps = max(1, ceil(abs(hi - lo) / 10))
    for op in part["brushes"]:
        if op[1] == "cut":
            continue
        for xyz in product(*bounds(op)):
            yield xyz
            pt = list(xyz)
            if action in TRANSLATIONS:
                for shift in limits(part):
                    pt[ax] = xyz[ax] + shift
                    yield tuple(pt)
            if lo == hi:
                continue
            px, py = part["pivot"][i], part["pivot"][j]
            x, y = pt[i] - px, pt[j] - py
            for index in range(steps + 1):
                a = radians(lo + (hi - lo) * index / steps)
                pt[i] = px + x * cos(a) - y * sin(a)
                pt[j] = py + x * sin(a) + y * cos(a)
                yield tuple(pt)


def linked_sweep(part, by_id):
    """Track a child's corners with its carriers at the same time and crank phase."""
    if "parent" not in part:
        yield from sweep(part)
        return
    chain = [part]
    while "parent" in chain[-1]:
        chain.append(by_id[chain[-1]["parent"]])
    corners = [xyz for op in part["brushes"] if op[1] != "cut" for xyz in product(*bounds(op))]
    for step in range(65):
        u = step / 64
        phase = 2 * pi * u
        points = [list(v) for v in corners]
        for joint in chain:
            action, axis, k = joint["drive"]
            ax = "xyz".index(axis)
            if action in TRANSLATIONS:
                delta = k * (stroke(joint, u) if action == "slide" else follower(joint, phase))
                for v in points:
                    v[ax] += delta
                continue
            gain = {
                "swing": stroke(joint, u),
                "pulse": sin(pi * u),
                "wave": sin(phase),
                "rock": follower(joint, phase),
                "sweep": follower(joint, phase),
                "steer": sin(phase),
            }.get(action)
            angle = radians(gain * k) if gain is not None else phase * (k if action == "spin" else -1)
            c, s = cos(angle), sin(angle)
            i, j = (ax + 1) % 3, (ax + 2) % 3
            x, y = joint["pivot"][i], joint["pivot"][j]
            for v in points:
                a, b = v[i] - x, v[j] - y
                v[i], v[j] = x + a * c - b * s, y + a * s + b * c
        yield from points


def framing(d):
    """Solve perspective distance with margins, including depth and a swinging lid."""
    by_id = {p["id"]: p for p in d["parts"]}
    points = [v for part in d["parts"] for v in linked_sweep(part, by_id)]
    if "sight" in d:
        # The two detented axes can move independently, in both directions.
        # Cover the full angular envelope of their boxes at 6 degree steps.
        from .optics import axes

        for axis in ("pan", "tube"):
            p = by_id[d["sight"][axis]]
            spans = [bounds(b) for b in p["brushes"] if b[1] != "cut"]
            pivot = p["pivot"]
            limits = [
                (min(q[0] for q in v) - x, max(q[1] for q in v) - x)
                for v, x in zip(zip(*spans), pivot, strict=True)
            ]
            for a in range(-8, 9):
                for e in range(7 if axis == "tube" else 1):
                    r, u, f = axes(a / 4, e / 3)
                    for x, y, z in product(*limits):
                        points.append(tuple(pivot[i] + r[i] * x + u[i] * y - f[i] * z for i in range(3)))
    centre = [(max(v) + min(v)) * 0.5 for v in zip(*points)]
    tilt = 0.56 if d["mode"] == "latch" else 0.325
    yaw = -2.03
    c, s = cos(yaw), sin(yaw)
    a, b = cos(tilt), sin(tilt)
    width, height = 0, 0
    # Cover the three test displays. Horizontal distance uses a reciprocal aspect.
    widths = []
    for point in points:
        x, y, z = [p - o for p, o in zip(point, centre, strict=True)]
        lateral = abs(z * c - x * s)
        vertical = abs(y * a + (x * c + z * s) * b)
        depth = y * b - (x * c + z * s) * a
        height = max(height, depth + vertical / (tan(19 * pi / 180) * 0.796))
        widths.append((depth, lateral / (tan(19 * pi / 180) * 0.813)))
    result = []
    for aspect in (0.36, 0.462, 0.65, 1, 1.33, 1.778, 2.4):
        width = max(dep + x / aspect for dep, x in widths)
        result.append([aspect, round(max(0.64, width, height), 4)])
    frame = {
        "focus": [round(p, 4) for p in centre],
        "distances": result,
        "elevation": tilt,
    }
    if d["mode"] == "ride":
        frame["fit"] = anchors(d)
    return frame
