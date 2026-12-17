"""Recheck both V02 routes, including the first blocked walk and the detour.

The probes are independent of creator previews. Read the inspection notes and
the images before reaching a conclusion about construction or accessibility.
"""

from collections import Counter
import math
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
A = runpy.run_path(str(HERE / "audit_village.py"))


def geometry(load, hosted):
    key = "native" if hosted else "walk"
    plan = load(f"{key}/plan.json")
    rows = A["batch"](load, f"{key}/landmarks")
    if len(plan["sites"]) != 5 or len({s["key"] for s in plan["sites"]}) != 5:
        raise ValueError("Expected five distinct footprints")
    for site in plan["sites"]:
        x, z = site["door"]
        for p in (x, z, site["x"], site["z"], site["yaw"]):
            if not math.isfinite(p):
                raise ValueError("Invalid coordinates")
        if math.hypot(*A["local_position"](dict(x=x, z=z), site)) > 1e-5:
            raise ValueError(f"Door centre disagrees with footprint of {site['key']}")
        target = site["key"]
        rays = [r for r in rows if r["group"].startswith(target + "-")]
        counts = Counter(r["group"].split("-")[-1] for r in rays)
        if counts != {"roof": 5, "side": 4, "jamb": 2, "door": 3, "sill": 3}:
            raise ValueError("Unexpected building samples")
        for r in rays:
            across, outward = A["local_position"](r, site)
            if r["group"].endswith("-roof"):
                if not (
                    abs(across) < 1.17 and abs(outward + site["depth"] / 2) < 1.17 and float(r["dy"]) < 0
                ):
                    raise ValueError("Roof origin outside sample area")
            elif r["group"].endswith("-door"):
                if abs(across) > 0.37 or abs(outward - 0.74) > 0.001:
                    raise ValueError("Door origin outside sample area")
    A["surfaces"](rows, plan)
    if hosted:
        parts = load("native/parts.csv")
        filled = sum(
            r["nonempty"] == r["editable"] == r["active"] == "1" and r["meshes"] == "0" for r in parts
        )
        print(f"  Occupied, editable and active named volumes without meshes   {filled}/{len(parts)}")
        print("  Editable hits by ray", sum(r["flag_editable"] == "1" for r in rows), "of", len(rows))
    return plan


def route(load, plan, tag, hosted=False):
    key = tag + "-check" if hosted else tag
    points = load(f"{tag}/positions.csv")
    stream = load(f"{tag}/touch.json" if hosted else f"{tag}/route.csv")
    height = plan["eye_height"]
    walk = A["check_positions"](points, stream, height, hosted)
    probes = load(f"{key}/floor-support.csv")
    floor, hits = A["support"](points, probes, A["batch"](load, f"{key}/route-rays"), height)
    print(
        f"  {tag}   {walk['length_m']:.2f} m   first ground hits within 30 cm {floor['within_30cm']}/{floor['observed']}   eye obstructions {len(hits)}"
    )
    if tag == "walk":
        covered = A["layers_below"](points, probes, floor["inspect_indices"], load("layers/layers.csv"))
        print("  Positions with supporting geometry under higher first hits", len(covered))
    if hosted:
        more = A["batch"](load, key + "/between")
        misses = A["between_samples"](points, more)
        print(f"  Intermediate samples with hits {len(more) - len(misses)}/{len(more)}")
    A["describe"](points, plan)
    return walk, floor, hits


def bell(entries):
    if len(entries) < 3 or not all(
        e["bell_visible"] and all(math.isfinite(e[k]) for k in ("angle", "frame", "seconds", "triggered"))
        for e in entries
    ):
        raise ValueError("Invalid bell observations")
    start, *after = entries
    origin = start["triggered"]
    if any(b["frame"] <= a["frame"] or b["seconds"] <= a["seconds"] for a, b in zip(entries, after)):
        raise ValueError("Invalid bell observations")
    return dict(
        triggered=all(a["triggered"] > origin for a in after),
        motion=max(abs(a["angle"] - start["angle"]) for a in after),
    )


def read_pair(root=HERE / "results/v02/01"):
    for arm in ("three", "vm"):
        vm = arm == "vm"
        load = A["evidence"](root / arm, "v02")
        print("Virtual Matter" if vm else "Three.js")
        plan = geometry(load, vm)
        for tag in ("guest", "point", "bend") if vm else ("walk", "east"):
            route(load, plan, tag, vm)
        for boat in A["moorings"](load("server/moorings.csv" if vm else "walk/moorings.csv"), plan):
            print(
                f"  Boat {boat['boat']}   {boat['active']}/{boat['samples']} active   {boat['seconds']:.2f} s   pivot relative to water {boat['low']:+.3f} to {boat['high']:+.3f} m"
            )
        if not vm:
            for tag in ("walk", "touch-portrait", "touch-landscape"):
                print("  Bell", tag, bell(load(f"{tag}/bell.json")))
        else:
            attempted = load("fleet/moorings.csv")
            empty = sum(float(x["x"]) == float(x["z"]) == float(x["y"]) == 0 for x in attempted)
            print(
                f"  Unusable guest boat positions {empty}/{len(attempted)}. Local rocking remains unverified."
            )


if __name__ == "__main__":
    read_pair()
