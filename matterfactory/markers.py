"""A stop is judged on actual marker centres, projected normal to the spin axes."""

import math
from .design import need, number


def _covers(b, point):
    """Whether a later operation has cut out or covered a marker's centre."""
    origin = b[3:6]
    if b[0] == "box":
        return all(abs(p - c) * 2 <= w for p, c, w in zip(point, origin, b[6:], strict=True))
    if b[0] == "ball":
        return math.dist(origin, point) <= b[-1]
    axis = [e - c for e, c in zip(b[6:9], origin, strict=True)]
    rel = [p - c for p, c in zip(point, origin, strict=True)]
    fraction = sum(a * r for a, r in zip(axis, rel, strict=True)) / sum(a * a for a in axis)
    if b[0] == "rod" and not 0 <= fraction <= 1:
        return False
    along = [s * min(1, max(0, fraction)) for s in axis]
    return math.dist(along, rel) <= b[-1]


def _target(p, brush, orient):
    source, axis, speed = p["drive"]
    need(
        source == "spin" and not p.get("parent") and 0 < abs(speed) <= 12 and int(speed) == speed,
        "Use an independent spinning marker with an integer drive up to twelve",
    )
    need(type(brush) is int and 1 <= brush <= len(p["brushes"]), "Missing marker brush")
    b = p["brushes"][brush - 1]
    need(b[1] != "cut", "A cut cannot serve as a marker")
    need(
        type(orient) is str and orient in ("x", "y", "z", "-x", "-y", "-z") and orient[-1] != axis,
        "Choose an aim direction perpendicular to the marker axis",
    )
    mid = b[3:6]
    if b[0] in ("bar", "rod"):
        mid = [(a + c) / 2 for a, c in zip(mid, b[6:9], strict=True)]
    need(
        not any(_covers(next_brush, mid) for next_brush in p["brushes"][brush:]),
        "A later brush covers the marker centre",
    )
    rel = [a - c for a, c in zip(mid, p["pivot"], strict=True)]
    k = "xyz".index(axis)
    i, j = (k + 1) % 3, (k + 2) % 3
    direction = [(1 if len(orient) == 1 else -1) if coord == orient[-1] else 0 for coord in "xyz"]
    need(math.hypot(rel[i], rel[j]) >= 0.025, "A marker must sit away from its axle")
    phase = math.atan2(rel[j], rel[i]) - math.atan2(direction[j], direction[i])
    return dict(part=p["id"], brush=brush, offset=rel, aim=direction, axis=axis, phase=phase, ratio=speed)


def rules(d):
    spec = d["alignment"]
    need(
        d["mode"] in ("index", "toggle") and type(spec) is dict and set(spec) == {"marks", "tolerance"},
        "Use an alignment challenge on a selector or toggle",
    )
    number(spec["tolerance"], 1, 45, "alignment tolerance")
    rows = spec["marks"]
    need(type(rows) is list and 1 <= len(rows) <= 8, "Expected one to eight alignment markers")
    parts = {p["id"]: p for p in d["parts"]}
    targets = []
    used = set()
    for row in rows:
        need(
            type(row) is list and len(row) == 3 and type(row[0]) is str and row[0] in parts,
            "Unknown marker part or format",
        )
        item = _target(parts[row[0]], row[1], row[2])
        pair = (row[0], row[1])
        need(pair not in used, "Duplicate marker")
        used.add(pair)
        targets.append(item)
    return dict(limit=math.radians(spec["tolerance"]), targets=targets)


def aligns(rule, spin):
    return all(
        abs(math.remainder(t["ratio"] * spin + t["phase"], math.tau)) <= rule["limit"]
        for t in rule["targets"]
    )


def arcs(rule):
    """Split one shaft revolution at every entrance and exit of a marker."""
    ends = {0.0, math.tau}
    for t in rule["targets"]:
        for sign in (-1, 1):
            speed = t["ratio"]
            phase = (sign * rule["limit"] - t["phase"]) / speed
            ends.update((phase + n * math.tau / speed) % math.tau for n in range(abs(int(speed))))
    edges = sorted(ends)
    intervals = []
    for lo, hi in zip(edges, edges[1:]):
        if hi - lo < 1e-10:
            continue
        outcome = aligns(rule, (lo + hi) / 2)
        if intervals and intervals[-1][2] == outcome:
            intervals[-1][1] = hi
        else:
            intervals.append([lo, hi, outcome])
    return intervals


def dial_rules(d):
    need(d["mode"] == "index" and "alignment" not in d, "Use three independent index dials")
    marks = d["sorter"]
    need(type(marks) is list and len(marks) == 3, "Missing three individual dial markers")
    choices = {}
    release = set()
    for p in d["parts"]:
        drive, axis, ratio = p["drive"]
        if "dial" in p:
            k = p["dial"]
            need(
                type(k) is int
                and 0 <= k <= 3
                and k not in choices
                and "parent" not in p
                and "window" not in p,
                "Invalid or repeated independent dial",
            )
            need(
                (k == 0 and drive == "slide" and axis == "x")
                or (k > 0 and drive == "spin" and axis == "z" and ratio == 1),
                "A dial needs a quarter turn or pointer slide",
            )
            choices[k] = p
        else:
            need(
                drive in ("fixed", "swing", "slide") and ("parent" not in p or p["parent"] in release),
                "Use independent dials and a separate release mechanism",
            )
            if drive != "fixed":
                release.add(p["id"])
    need(len(choices) == 4 and release, "Use three dials, a pointer and a moving prize")
    need(choices[0]["drive"][2] > 0, "Select the dials from left to right")
    targets = []
    for i, mark in enumerate(marks, 1):
        p = choices[i]
        t = _target(p, mark, "y")
        angle = (-t["phase"]) % math.tau
        turns = round(angle / (math.pi / 2))
        need(
            1 <= turns <= 3 and abs(turns * math.pi / 2 - angle) < 0.001,
            "Use a marker away from the top on a quarter turn",
        )
        x = choices[0]["pivot"][0] + choices[0]["drive"][2] * (i - 1) / 2
        need(abs(p["pivot"][0] - x) < 0.001, "Pointer does not reach the dial centre")
        targets.append(dict(t, turns=turns))
    return dict(targets=targets, pointer=choices[0]["id"], limit=math.acos(0.99999))


def feasible(d):
    """Report reachable detents or the middle of a playable arc for each outcome."""
    rule = rules(d)
    need(not aligns(rule, 0), "The challenge must start outside the target")
    if d["mode"] == "index":
        detents = [aligns(rule, n * math.pi / 2) for n in range(1, 5)]
        need(any(detents), "No winning detent")
        return detents
    intervals = arcs(rule)

    def wide(win):
        values = [(b - a, (a + b) / 2) for a, b, outcome in intervals if win == outcome]
        need(values, "No playable alignment interval")
        width, midpoint = max(values)
        need(width / (math.tau * d["rate"]) >= 0.1, "Leave at least 0.1 seconds to stop in each state")
        return midpoint

    return wide(False), wide(True)
