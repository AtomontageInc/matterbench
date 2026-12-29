"""Locate real grips, pedal treads and footrests in the vehicle at rest."""

from math import ceil, dist, floor, sqrt

from .design import bounds, need


def covers(b, point):
    kind, _, _, *v = b
    xyz = [a - c for a, c in zip(point, v[:3], strict=True)]
    if kind == "box":
        return all(abs(a) * 2 <= side for a, side in zip(xyz, v[3:6], strict=True))
    if kind in ("bar", "rod"):
        direction = [a - c for a, c in zip(v[3:6], v[:3], strict=True)]
        t = sum(a * b for a, b in zip(xyz, direction, strict=True)) / sum(x * x for x in direction)
        if kind == "rod" and not 0 <= t <= 1:
            return False
        t = max(0, min(1, t))
        xyz = [a - t * b for a, b in zip(xyz, direction, strict=True)]
    return sum(x * x for x in xyz) <= v[-1] ** 2


def substrate(part, point):
    for b in reversed(part["brushes"]):
        if covers(b, point):
            return b[1] if b[1] != "cut" else None
    return None


def middle(b):
    if b[0] in ("bar", "rod"):
        return [round((a + c) * 0.5, 6) for a, c in zip(b[3:6], b[6:9], strict=True)]
    return list(b[3:6])


def driver_feet(d):
    """Keep the driver's boots on real fixed floor pads as the vehicle moves."""
    refs = d["footrests"]
    need(type(refs) is list and len(refs) == 3, "Expected footrests [part, left, right]")
    name, left, right = refs
    part = next((p for p in d["parts"] if p["id"] == name), None)
    need(part and part["drive"][0] == "fixed", "Footrests require a fixed part")
    body = {"id": part["id"], "pivot": part["pivot"]}
    feet = body.copy()
    for key, sign, i in (("l", -1, left), ("r", 1, right)):
        need(type(i) is int and 1 <= i <= len(part["brushes"]), "Invalid footrest reference")
        brush = part["brushes"][i - 1]
        need(brush[0] == "box" and brush[1] != "cut", "Use a solid box for each footrest")
        x, y, z, width, height, depth = brush[3:]
        need(
            width >= 0.225 and depth >= 0.105 and 0.095 <= z * sign <= 0.24, "Check footrest size and side"
        )
        top = y + height / 2
        dx, dy = x - 0.024 - d["seat"][0], top + 0.092 - d["seat"][1]
        need(0.1 <= dx <= 0.65 and dy < -0.1 and sqrt(dx**2 + dy**2) < 0.78, "Footrest out of reach")
        for u in (-0.09, 0, 0.11):
            for v in (-0.045, 0, 0.045):
                need(
                    substrate(part, [x + u, top - 0.002, z + v]) == brush[1]
                    and not substrate(part, [x + u, top + 0.002, z + v]),
                    "Footrest must have an exposed supporting surface",
                )
        feet[key] = dict(at=[x, y, z], support=[width / 2, height / 2, 0], body=body)
    return feet


def anchors(d):
    """Match both hands to one steering body. Never treat a side brush as a foot crank."""

    def pair(points):
        return {"l": points[0], "r": points[1]}

    def carrier(p, targets):
        return dict(id=p["id"], pivot=p["pivot"], **pair(targets))

    if "cart" in d:
        from .handbar import grips

        return dict(hip=d["seat"], parking=parking(d), cart=True, **grips(d))
    fit = dict(hip=hips(d), parking=parking(d))
    best = float("inf")
    for p in d["parts"]:
        drive, axis, ratio = p["drive"]
        if drive == "steer":
            hands = []
            score = 0
            for sign in (-1, 1):
                goal = [0.3, 1.08, sign * 0.21]
                targets = [goal] + [
                    middle(b) for b in p["brushes"] if b[1] in ("leather", "rubber", "wood", "plastic")
                ]
                possible = []
                for pt in targets:
                    delta = dist(pt, goal)
                    if delta > 0.118:
                        continue
                    material = substrate(p, pt)
                    if material:
                        possible.append((delta + (0 if material in ("rubber", "leather") else 0.03), pt))
                if possible:
                    delta, pt = min(possible)
                    hands.append(pt)
                    score += delta
            if len(hands) == 2 and score < best:
                fit["hands"] = carrier(p, hands)
                best = score
        if (
            "footrests" in d
            or drive != "crank"
            or axis != "z"
            or ratio != 1
            or dist(p["pivot"], [-0.095, 0.318, 0]) > 0.12
        ):
            continue
        # A separate counter-rotating pedal stays level while its spindle orbits.
        platforms = [p] + [
            child
            for child in d["parts"]
            if child.get("parent") == p["id"] and child["drive"] == ["crank", "z", -1]
        ]
        feet = []
        for sign in (-1, 1):
            goal = [p["pivot"][0] + sign * 0.117, p["pivot"][1] + sign * 0.106, sign * 0.16]
            choices = []
            for body, b in ((part, brush) for part in platforms for brush in part["brushes"]):
                if b[1] not in ("rubber", "plastic", "wood", "steel"):
                    continue
                pt = middle(b)
                delta = dist(pt, goal)
                # The centre of a level tread can be a through-bore. Check the
                # actual load-bearing face just below the top instead.
                contact = pt
                if body is not p and b[0] == "box":
                    contact = [pt[0], pt[1] + b[7] * 0.49, pt[2]]
                if delta > 0.071 or pt[2] * sign < 0.116 or not substrate(body, contact):
                    continue
                if b[0] == "box":
                    support = [b[6] / 2, b[7] / 2, 0]
                elif b[0] in ("bar", "rod") and b[3:5] == b[6:8]:
                    support = [0, 0, b[-1]]
                else:
                    continue
                choices.append((delta + (0 if b[1] == "rubber" else 0.05), pt, support, body, b))
            if choices:
                _, pt, support, body, brush = min(choices, key=lambda c: c[:3])
                pad = dict(at=stance(body, brush, pt, sign), support=support)
                if body is not p:
                    pad["body"] = dict(id=body["id"], pivot=body["pivot"])
                feet.append(pad)
        if len(feet) == 2:
            fit["feet"] = carrier(p, feet)
    if "footrests" in d:
        fit["feet"] = driver_feet(d)
    return fit


def hips(d):
    """Fit the rounded pelvis to the surface underneath it, avoiding backrests."""
    x, y, z = d["seat"]
    rises = []
    for part in d["parts"]:
        if part["drive"][0] != "fixed":
            continue
        limits = [(b, bounds(b)) for b in part["brushes"]]
        for u in (-0.03, 0, 0.03):
            for v in (0, -0.05, 0.05):
                candidates = [
                    b
                    for b, limit in limits
                    if limit[0][0] <= x + u <= limit[0][1]
                    and limit[2][0] <= z + v <= limit[2][1]
                    and limit[1][1] >= y - 0.16
                    and limit[1][0] <= y + 0.04
                ]
                if not candidates:
                    continue
                for step in range(40, -161, -1):
                    if substrate({"brushes": candidates}, [x + u, y + 0.001 * step, z + v]):
                        rises.append(0.001 * step + sqrt(0.073**2 - u * u))
                        break
    return [x, round(y + max([0, *rises]) + 0.003, 6), z] if rises else list(d["seat"])


def parking(d):
    """Conservative 5 cm strips for the walking demonstration in the parked frame.

    Include the arms and feet of the operator. Ignore cuts so the walking avatar
    cannot slip into a wheel or through an open sidecar.
    """
    boxes = [bounds(b) for p in d["parts"] for b in p["brushes"] if b[1] != "cut"]
    if "cart" in d:
        # Keep a walker clear of the wings even when the covers are mid-stroke.
        from .frames import linked_sweep

        index = {p["id"]: p for p in d["parts"]}
        for p in d["parts"]:
            if p["drive"][0] in ("slide", "swing"):
                points = list(linked_sweep(p, index))
                boxes.append([(min(v) - 0.01, max(v) + 0.01) for v in zip(*points, strict=True)])
    result = []
    margin = 0.324
    for i in range(-48, 48):
        # A sliding side door can be the only stock reaching a cart's
        # handbar strip. Extending an off-axis interval to zero made a
        # released operator overlap the door after round-off on a turn.
        lo, hi = (float("inf"), -float("inf")) if "cart" in d else (0.0, 0.0)
        for (x1, x2), (y1, y2), (z1, z2) in boxes:
            if y1 > 1.82 or y2 < 0:
                continue
            u = max(0.0, x1 - (i + 1) * 0.05, i * 0.05 - x2)
            if u >= margin:
                continue
            v = sqrt(margin * margin - u * u)
            lo = min(lo, z1 - v)
            hi = max(hi, z2 + v)
        if hi < lo:
            lo = hi = 0.0
        result.extend((floor(lo * 1000), ceil(hi * 1000)))
    # Step off on the open side, clear of the wheels and any passenger pod.
    left = min(result[94], result[96]) / 1000
    right = max(result[95], result[97]) / 1000
    exit_z = max(0.82, right + 0.055)
    if exit_z > 1.03 and -left + 0.055 < exit_z:
        exit_z = min(-0.82, left - 0.055)
    return dict(extent=result, exit_z=round(exit_z, 3))


def stance(body, brush, pt, sign):
    """Stand on the outboard portion of the tread, away from the crank arm."""
    edge = max(sign * v for v in bounds(brush)[2])
    outside = min(abs(pt[2]) + 0.035, edge - 0.006)
    candidate = list(pt)
    if outside <= abs(pt[2]):
        return candidate
    candidate[2] = round(sign * outside, 6)
    contact = candidate.copy()
    if brush[0] == "box":
        contact[1] += brush[7] * 0.49
    else:
        contact[1] += brush[-1] * 0.92
    return candidate if substrate(body, contact) else list(pt)
