"""Replay the three excluded geometry controls. Requires Python 3.12 and no network."""

from __future__ import annotations

from collections import Counter
import math
from zipfile import ZipFile

from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parent
verification = runpy.run_path(str(ROOT / "verify.py"))
manifest, read, require, rows, sha = (
    verification[k] for k in ("manifest", "read", "require", "rows", "sha")
)

DATA = ROOT / "construction"
CONTROLS = {
    "e01": ("Larkwater", 64, 63, 2),
    "e02": ("Bellwater", 90, 65, 3),
    "cal": ("Eider Light", 40, 11, 27),
}


def controls():
    manifest(DATA, "SHA256SUMS")
    entries = read(DATA / "index.json")
    require([entry["slot"] for entry in entries] == list(CONTROLS), "Example roster")
    for entry in entries:
        slug = entry["slot"]
        name, y, meshes, filled = CONTROLS[slug]
        require(entry["name"] == name, "Wrong observation")
        folder = DATA / slug
        inv = read(folder / "inventory.json")
        require(meshes == inv["mesh"] == entry["active_mesh"], "Active server meshes")
        require(filled == inv["nonempty"] == entry["occupied_volumes"], "Volume count")
        bounds = rows(folder / "inventory.csv")
        require(len(bounds) == filled and inv["unreadable"] == 0, "Bounds")
        original = ROOT / ("calibration/vm" if slug == "cal" else "results/" + slug + "/04/vm")
        file = entry["file"]
        sources = read(original / "source.json")
        require(sources[file]["sha256"] == entry["file_sha256"], "Source identity")
        if (original / "source.zip").is_file():
            with ZipFile(original / "source.zip") as archive:
                require(sha(archive.read(file)) == entry["file_sha256"], "Source archive")
        if slug == "cal":
            hits, probes = lighthouse(folder, y)
        else:
            hits, probes = town(folder, y, bounds, original)
        require((hits, probes) == (entry["primary_hits"], entry["primary_probes"]), "Totals")
        print(f"{name:12} {hits:2}/{probes} targeted voxel hits, {meshes:2} active mesh components")


def town(folder, y, bounds, original):
    sites = read(folder / "homes.json")
    require(sites == read(original / "homes.json"), "Earlier site measurements")
    homes = sites.get("houses", sites.get("placements"))
    require(len(homes) == 5, "Town size")
    for b in bounds:
        require(float(b["y"]) + float(b["size_y"]) / 2 < y, "Volume at town level")
    points = rows(folder / "landmarks.csv")
    require(len(points) == 32, "Town probe count")
    for i, site in enumerate(homes, 1):
        group = [p for p in points if p["group"] == f"home{i}"]
        offsets = set()
        for row in group:
            require(float(row["y"]) == y + 18 and float(row["dy"]) == -22, "Ray height")
            require(float(row["dx"]) == float(row["dz"]) == 0, "Vertical ray")
            offsets.add(tuple(round(float(row[k]) - site[k], 4) for k in ("x", "z")))
        require(offsets == {(0, 0), (0.66, 0), (-0.66, 0), (0, 0.66), (0, -0.66)}, "Lot probes")
    street = [p for p in points if p["group"] == "street"]
    require(len(street) == 7 and all(p["kind"] == "0" for p in street), "Street samples")
    primary = [p for p in points if p["group"] != "street"]
    return sum(p["kind"] != "0" for p in primary), len(primary)


def lighthouse(folder, y):
    points = rows(folder / "anchored.csv")
    require(Counter(p["group"] for p in points) == {"tower": 5, "pier": 9, "cottage": 3}, "Targets")
    for p in points:
        origin = [float(p[k]) for k in "xyz"]
        hit = [float(p["hit_" + k]) for k in "xyz"]
        delta = [float(p["d" + k]) for k in "xyz"]
        distance = float(p["distance"])
        require(0 < distance < math.hypot(*delta), "Hit inside query")
        require(abs(math.dist(origin, hit) - distance) < 0.002, "Distance")
        require(hit[1] > y and p["flag_editable"] == "1", "Editable and above ground")
    return sum(p["kind"] == "3" for p in points), len(points)


if __name__ == "__main__":
    controls()
    print("Recorded checks only. Inspect the sources and rerun the queries for a fresh judgment.")
