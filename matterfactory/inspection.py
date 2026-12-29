"""Independent source drawings and material counts. No editor or inference process."""

from collections import Counter
import json
import math
from pathlib import Path
import tempfile

from .design import TRANSLATIONS, check, digest, encode, need
from .frames import follower
from .render import save_drawing, view, voxels
from .sweep import examine, stock

DENSITY = 76
VIEWS = {"operate": "operated.png", "section": "section.png", "above": "above.png", "rear": "back.png"}
PHASE = math.tau * 0.1875
TRAVEL = 0.85
STEER = 0.68


def rotate(cells, pivot, axis, theta):
    """Inverse nearest-cell rasterization around a real 3D joint. Keep voids and cuts."""
    if abs(theta) < 1e-8:
        return cells
    i, j = (axis + 1) % 3, (axis + 2) % 3
    x0, y0 = pivot[i] - 0.5, pivot[j] - 0.5
    c, s = math.cos(theta), math.sin(theta)
    out = {}
    for v, color in cells.items():
        x, y = v[i] - x0, v[j] - y0
        u, w = c * x - s * y + x0, s * x + c * y + y0
        a, b = math.floor(u), math.floor(w)
        point = list(v)
        for ii in (a, a + 1):
            for jj in (b, b + 1):
                dx, dy = ii - u, jj - w
                if -0.5 <= dx * c + dy * s < 0.5 and -0.5 <= dy * c - dx * s < 0.5:
                    point[i], point[j] = ii, jj
                    out[tuple(point)] = color
    return out


def operated(part, cells, density=DENSITY, *, by_id=None, phase=PHASE):
    while True:
        cells = drive(part, cells, density, phase=phase)
        if "parent" not in part:
            return cells
        part = by_id[part["parent"]]


def drive(part, cells, density, *, phase=PHASE):
    source, axis, k = part["drive"]
    ax = "xyz".index(axis)
    pivot = [v * density for v in part["pivot"]]
    if source in TRANSLATIONS:
        fraction = 1 if source == "slide" else follower(part, phase)
        delta = round(k * density * fraction)
        moved = {}
        for xyz, val in cells.items():
            pos = list(xyz)
            pos[ax] += delta
            moved[tuple(pos)] = val
        return moved
    if source == "roll":
        result = rotate(cells, pivot, ax, -TRAVEL / k)
        if part["pivot"][0] > 0:
            result = rotate(result, pivot, 1, math.radians(STEER * 24))
        return result
    if source in ("pulse", "fixed"):
        return cells
    angle = {
        "wave": math.sin(phase) * math.radians(k),
        "rock": follower(part, phase) * math.radians(k),
        "sweep": follower(part, phase) * math.radians(k),
        "swing": math.radians(k),
        "spin": phase * k,
        "crank": -TRAVEL * k / 0.84,
        "steer": math.radians(STEER * k),
    }[source]
    return rotate(cells, pivot, ax, angle)


def core(grid, x, y, z):
    return (
        (x - 1, y, z) in grid
        and (x + 1, y, z) in grid
        and (x, y - 1, z) in grid
        and (x, y + 1, z) in grid
        and (x, y, z - 1) in grid
        and (x, y, z + 1) in grid
    )


def ray_targets(d):
    """Choose distinct lines through each part *after* applying its cuts.

    All the brush centres of a bored wheel can lie in the same empty hub.
    Prefer columns with an inner layer. Sample the deepest column and
    three other quadrants further from the centre of its projection.
    """
    result = {}

    def visit(part, grid, previous):
        counts = Counter((x, y) for x, y, z in grid)
        inside = Counter((x, y) for x, y, z in grid if core(grid, x, y, z))
        mid_x = (min(counts)[0] + max(counts)[0]) / 2
        low, high = min(y for x, y in counts), max(y for x, y in counts)
        best = {}
        for (x, y), n in counts.items():
            quadrant = x >= mid_x, 2 * y >= low + high
            depth = inside[x, y]
            distance = (x - mid_x) ** 2 + (y - (low + high) / 2) ** 2
            score = (depth, n, x, y) if quadrant == (True, True) else (min(depth, 2), distance, x, y)
            if quadrant not in best or best[quadrant] < score:
                best[quadrant] = score
        result[part["id"]] = [
            [round((i + 0.5) / DENSITY, 7) for i in (x, y)]
            for _, _, x, y in sorted(best.values(), reverse=True)
        ]

    voxels(d, density=DENSITY, visit=visit)
    return result


def core_targets(d):
    """Choose thick, same-material interiors independently of the maker's brush centres.

    Two complete layers of equal neighbours allow for the difference between the
    diagnostic and native lattices. Probe each material in every part where
    there is sufficient depth, even if it already occurs in another part.
    """
    candidates = []

    def visit(part, grid, previous):
        remaining = {pos: val[3] for pos, val in grid.items()}
        found = {}
        for depth in range(1, 5):
            inner = {}
            for (x, y, z), m in remaining.items():
                if (
                    remaining.get((x + 1, y, z)) == m == remaining.get((x - 1, y, z))
                    and remaining.get((x, y + 1, z)) == m == remaining.get((x, y - 1, z))
                    and remaining.get((x, y, z + 1)) == m == remaining.get((x, y, z - 1))
                ):
                    inner[x, y, z] = m
                    if depth >= 2 and (m not in found or found[m][0] < depth):
                        found[m] = (depth, [round((i + 0.5) / DENSITY, 7) for i in (x, y, z)])
            remaining = inner
            if not remaining:
                break
        candidates.extend(
            dict(part=part["id"], material=m, depth=depth, point=point)
            for m, (depth, point) in found.items()
        )

    voxels(d, density=DENSITY, visit=visit)
    return sorted(candidates, key=lambda x: (x["part"], x["material"]))


def slice_cloud(cloud, axis, fraction=0.5):
    lo = min(p[axis] for p in cloud)
    hi = max(p[axis] for p in cloud)
    plane = round(lo + (hi - lo) * fraction)
    result = {}
    for xyz, value in cloud.items():
        if xyz[axis] > plane:
            continue
        color = value[:3]
        if xyz[axis] == plane:
            # Fine diagonal section lines apply only where a cell was actually cut.
            front = list(xyz)
            front[axis] += 1
            if tuple(front) in cloud and sum(xyz) % 5 == 0:
                color = tuple(min(255, round(0.58 * c + 102)) for c in color)
        result[xyz] = color
    return result, plane


def inspect(d, dest, *, indexed=False):
    """Use a separate, optional directory. Never alter source or native test evidence."""
    check(d)
    need(not dest.exists(), "An inspection of this edition already exists")
    turned = {}
    phase = math.pi / 4 if d["mode"] == "index" else PHASE
    by_id = {p["id"]: p for p in d["parts"]}
    dial_angles = {}
    if "sorter" in d:
        from .sorter import rules

        dial_angles = {m["part"]: m["turns"] * math.pi / 2 for m in rules(d)["targets"]}
    if "sight" in d:
        from .optics import rules

        axes = rules(d)
        goal = axes["targets"][-1]
        for name, f in ((axes["pan"], goal["yaw"]), (axes["tube"], goal["pitch"])):
            p = by_id[name]
            by_id[name] = dict(p, drive=[*p["drive"][:2], p["drive"][2] * f / 2])
    parts = []
    warnings = []

    def visit(part, grid, previous):
        totals = Counter()
        inner = Counter()
        for (x, y, z), value in grid.items():
            totals[value[3]] += 1
            if core(grid, x, y, z):
                inner[value[3]] += 1
        new = operated(by_id[part["id"]], grid, by_id=by_id, phase=dial_angles.get(part["id"], phase))
        contact = sum(pt in previous for pt in grid)
        clash = sum(pt in turned for pt in new)
        parts.append(
            {
                "id": part["id"],
                "sampled": len(grid),
                "materials": dict(totals),
                "interior": dict(inner),
                "shared_rest": contact,
                "shared_operated": clash,
                "operated": len(new),
            }
        )
        if part["drive"][0] != "fixed" and clash > len(new) * 0.3:
            warnings.append(f"Inspect {part['id']} for a large joint overlap in the operated drawing.")
        if not inner:
            warnings.append(f"{part['id']} has no fully surrounded sample at drawing resolution.")
        turned.update(new)

    cloud = voxels(d, density=DENSITY, visit=visit)
    totals = Counter(c[3] for c in cloud.values())
    interior = Counter(c[3] for (x, y, z), c in cloud.items() if core(cloud, x, y, z))
    changed = sum(value != turned.get(pt) for pt, value in cloud.items()) + sum(
        pt not in cloud for pt in turned
    )
    if not changed:
        warnings.append("The sampled poses are identical. Check the physical motion.")
    if len(totals) == 1:
        warnings.append("One material in the entire object. Review the choice of finishes.")
    with tempfile.TemporaryDirectory(dir=dest.parent, prefix=".inspection-") as tmp:
        folder = Path(tmp) / "drawings"
        folder.mkdir(mode=0o700)
        size = (900, 630)
        elev = 32 if d["mode"] == "latch" else 19
        save_drawing(
            view({v: c[:3] for v, c in turned.items()}, 20, elev, size), folder / VIEWS["operate"], indexed
        )
        turned.clear()
        save_drawing(
            view({v: c[:3] for v, c in cloud.items()}, 205, 21, size), folder / VIEWS["rear"], indexed
        )
        section, z = slice_cloud(cloud, 2)
        save_drawing(view(section, 19, 15, size), folder / VIEWS["section"], indexed)
        del section
        above, y = slice_cloud(cloud, 1, 0.55)
        save_drawing(view(above, 13, 64, size), folder / VIEWS["above"], indexed)
        receipt = dict(
            schema="matterfactory.inspection/1",
            design_sha256=digest(encode(d)),
            density=DENSITY,
            changed=changed,
            total=len(cloud),
            materials=dict(totals),
            interior=dict(interior),
            parts=parts,
            planes_m=dict(y=(y + 1) / DENSITY, z=(z + 1) / DENSITY),
            warnings=warnings,
            sample=dict(
                turn_phase=phase,
                travel_m=TRAVEL,
                steer=STEER,
                amount=1,
                pulse=0,
                **({"dial_phases": dial_angles} if dial_angles else {}),
            ),
            method="Rest grid at 76 samples/m. Materials inside six occupied neighbours. Rest poses sliced through 50% depth and 55% height. Hatching marks the cut. Reference pose is a kinematic drawing. Native tests are separate.",
            files={leaf: digest((folder / leaf).read_bytes()) for leaf in VIEWS.values()},
        )
        (folder / "report.json").write_text(json.dumps(receipt, indent=2) + "\n")
        del cloud, above
        examine(d, folder / "movement.json")
        stock(d, folder / "stock.json")
        folder.rename(dest)
    return receipt
