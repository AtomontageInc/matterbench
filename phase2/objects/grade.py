"""Independent measurements in the shared Three.js player. No candidate code execution."""

from itertools import product
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent


def color(part):
    return tuple(bytes.fromhex(part["color"][1:]))


def size(p, k):
    return p["hi"][k] - p["lo"][k]


def near(a, b, t=0.025):
    return abs(a - b) <= t


def top(p):
    return p["hi"][1]


def dark(p):
    return max(color(p)) < 128


def yellow(p):
    r, g, b = color(p)
    return r > 180 and g > 120 and b < 100 and g > r * 0.53


def white(p):
    return min(color(p)) >= 190


def brown(p):
    r, g, b = color(p)
    return r > g > b and r - b > 40


def round_part(p):
    return p["shape"] in ("CylinderGeometry", "TorusGeometry")


def sides(parts, x, sign):
    return sign * parts["center"][0] > x


def object_checks(parts, rays):
    feet = [
        p
        for p in parts
        if dark(p)
        and round_part(p)
        and near(size(p, 0), 0.6, 0.04)
        and near(p["lo"][1], 0, 0.015)
        and top(p) < 0.23
    ]
    pole = [p for p in parts if round_part(p) and yellow(p) and near(size(p, 0), 0.24)]
    bolts = [
        p
        for p in parts
        if max(color(p)) - min(color(p)) <= 45
        and min(color(p)) >= 115
        and 0.012 <= size(p, 0) <= 0.09
        and any(near(p["lo"][1], top(f), 0.025) for f in feet)
        and 0.125 < (p["center"][0] ** 2 + p["center"][2] ** 2) ** 0.5 < 0.295
    ]
    quadrants = {(p["center"][0] > 0, p["center"][2] > 0) for p in bolts}
    caps = [p for p in parts if round_part(p) and dark(p) and size(p, 0) > 0.26 and top(p) > 0.91]
    return {
        "dark round foot": bool(feet),
        "yellow shaft": bool(
            pole and min(p["lo"][1] for p in pole) < 0.25 and max(top(p) for p in pole) > 0.76
        ),
        "white middle band": sum(
            round_part(p)
            and white(p)
            and 0.32 < p["center"][1] < 0.69
            and 0.223 < size(p, 0) < 0.31
            and size(p, 1) < 0.25
            for p in parts
        )
        == 1,
        "wider dark cap": bool(caps),
        "four silver bolts": len(bolts) == 4
        and (
            len(quadrants) == 4
            or len({(round(p["center"][0], 3), round(p["center"][2], 3)) for p in bolts}) == 4
        ),
        "one metre height": near(max(top(p) for p in parts), 1, 0.04)
        and bool(rays[0])
        and near(rays[0][0]["y"], 1, 0.04),
    }


def bench_checks(parts, turn):
    boards = [
        p for p in parts if brown(p) and near(top(p), 0.5, 0.04) and size(p, 0) > 1.4 and size(p, 2) < 0.30
    ]
    boards.sort(key=lambda p: p["center"][2])
    legs = [
        p for p in parts if dark(p) and near(p["lo"][1], 0, 0.035) and top(p) > 0.36 and size(p, 0) < 0.22
    ]
    tests = {
        "three wooden slats": len(boards) == 3,
        "seat dimensions": bool(
            boards
            and all(near(size(p, 0), 1.8, 0.05) for p in boards)
            and near(boards[0]["lo"][2], -0.25, 0.035)
            and near(boards[-1]["hi"][2], 0.25, 0.035)
        ),
        "open gaps": len(boards) == 3
        and all(a["hi"][2] + 0.002 < b["lo"][2] for a, b in zip(boards, boards[1:])),
        "four corner legs": all(
            any(s * p["center"][0] > 0.55 and t * p["center"][2] > 0.08 for p in legs)
            for s, t in product((-1, 1), repeat=2)
        ),
    }
    if turn >= 2:
        tests["wooden backrest"] = any(
            brown(p) and size(p, 0) > 1.35 and p["center"][2] < -0.135 and near(top(p), 1, 0.045)
            for p in parts
        )
        tests["two supports"] = all(
            any(
                sides(p, 0.52, s) and p["center"][2] < -0.1 and p["lo"][1] < 0.55 and top(p) > 0.78
                for p in parts
            )
            for s in (-1, 1)
        )
    if turn >= 3:
        tests["two armrests"] = all(
            any(
                dark(p)
                and sides(p, 0.56, s)
                and size(p, 2) > 0.28
                and near(p["center"][1], 0.70, 0.065)
                and size(p, 1) < 0.145
                for p in parts
            )
            for s in (-1, 1)
        )
    return tests


def changes(parts):
    posts = [p for p in parts if p["shape"] == "BoxGeometry" and size(p, 1) > 0.75 and size(p, 0) < 0.3]
    bars = [p for p in parts if size(p, 0) > 1.7]
    lights = [p for p in parts if p["shape"] == "SphereGeometry"]

    def decision(met, same):
        return "applied" if met else ("unchanged" if same else "failed")

    def at(x):
        return len(posts) == 2 and all(
            any(
                near(p["center"][0], s * x, 0.01)
                and near(p["center"][1], 0.5, 0.01)
                and near(p["center"][2], 0, 0.01)
                and all(near(size(p, k), n, 0.01) for k, n in enumerate((0.14, 1, 0.14)))
                and p["color"].lower() == "#38404a"
                for p in posts
            )
            for s in (-1, 1)
        )

    def bar(x):
        return (
            len(bars) == 1
            and all(near(size(bars[0], k), n, 0.01) for k, n in enumerate((x, 0.18, 0.12)))
            and all(near(c, d, 0.01) for c, d in zip(bars[0]["center"], [0, 0.83, 0.13]))
        )

    return {
        "move both posts": decision(at(1.5), at(1)),
        "extend timber": decision(bar(3.2), bar(2.2)),
        "red finish": decision(
            len(bars) == 1 and color(bars[0])[0] > 160 and max(color(bars[0])[1:]) < 105,
            len(bars) == 1 and bars[0]["color"].lower() == "#ffcb32",
        ),
        "amber sphere": decision(
            len(lights) == 1
            and near(size(lights[0], 0), 0.2, 0.01)
            and all(near(c, d, 0.015) for c, d in zip(lights[0]["center"], [0, 1.02, 0.13]))
            and color(lights[0])[0] > 190
            and 90 <= color(lights[0])[1] <= 212
            and color(lights[0])[2] < 94,
            not lights,
        ),
    }


def silhouette(path):
    from PIL import Image

    with Image.open(path) as im:
        rgb = im.convert("RGB")
        image = rgb.load()
        pts = [
            (x, y, r, g, b)
            for y in range(rgb.height)
            for x in range(rgb.width)
            for r, g, b in (image[x, y],)
            if r >= 120 and r > 1.3 * g and r > b + 65 and g >= 23
        ]
    if len(pts) < 200:
        return None
    values = list(zip(*pts))
    x0, x1 = min(values[0]), max(values[0])
    y0, y1 = min(values[1]), max(values[1])
    width, height = x1 - x0 + 1, y1 - y0 + 1
    mask = {(int((x - x0) * 96 / width), int((y - y0) * 96 / height)) for x, y, *_ in pts}
    return dict(
        width=width,
        height=height,
        aspect=width / height,
        fill=len(pts) / (width * height),
        color=[median(z) for z in values[2:]],
        mask=mask,
    )


def photo_checks(parts, render):
    ref, actual = silhouette(HERE / "reference.jpg"), silhouette(render)
    overlap = 0
    if actual:
        overlap = len(ref["mask"] & actual["mask"]) / len(ref["mask"] | actual["mask"])
    for item in (actual, ref):
        if item:
            item.pop("mask")
    tests = {
        "one metre height": near(max(top(p) for p in parts), 1, 0.04),
        "orange surface": bool(
            actual and max(abs(a - b) for a, b in zip(actual["color"], ref["color"])) <= 65
        ),
        "thin square base": any(
            p["shape"] == "BoxGeometry"
            and size(p, 1) <= 0.095
            and size(p, 0) > 0.4
            and near(size(p, 2), size(p, 0), 0.05)
            and near(p["lo"][1], 0, 0.02)
            for p in parts
        ),
        "raised rim or opening": any(
            round_part(p) and top(p) > 0.93 and size(p, 1) < 0.12 and size(p, 0) < 0.32 for p in parts
        ),
        "outline proportions": bool(actual and abs(actual["aspect"] / ref["aspect"] - 1) <= 0.20),
        "silhouette overlap": overlap >= 0.78,
    }
    return tests, dict(reference=ref, render=actual, intersection_over_union=round(overlap, 5))
