"""Cross-check every published hinge and its moving part against the native server."""

import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from matterbench import hinge  # noqa: E402

FOLDERS = {
    "reference-60": "controls-08/known60",
    "unchanged-60": "controls-08/unchanged60",
    "reference-35": "controls-08/known35",
    "locked-35": "controls-08/frozen35",
    "coarse-60": "diagnostic-14/hinge60",
    "coarse-35": "diagnostic-14/hinge35",
    "reload-35": "restore-01",
    "reload-locked": "restore-02",
    "astra-63-playback": "creator-01/supplement-01/main",
    "astra-63": "creator-01/original/main",
}


def inspect(folder):
    data = (folder / "inspection.json").read_bytes()
    record = json.loads(data)
    bodies = {}
    for key, part in record["parts"].items():
        bodies[key] = {
            k: part[k]
            for k in ("active", "anchored", "editable", "voxels", "saved", "blocks", "meshCount", "vpm")
        }
        bodies[key]["hits"] = [
            probe["id"] for probe in record["probes"] if probe["hit"] and probe["object"] == part["id"]
        ]
    return {
        "inspection_sha256": hashlib.sha256(data).hexdigest(),
        "branch": record["runtime"]["branch"],
        "revision": record["runtime"]["hash"],
        "parts": bodies,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lab", required=True, type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    file = hinge.DEFAULT / "study.json"
    doc = json.loads(file.read_bytes())
    original = doc.get("native")
    doc["native"] = {k: inspect(args.lab / "runs" / ref) for k, ref in FOLDERS.items()}
    hinge.validate_study(file.parent, doc, media=True)
    if args.write:
        file.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n")
    else:
        hinge.require(doc["native"] == original, "Changed native inspections")
    print("Both editable voxel bodies verified in all ten inspections, including the original creation.")


if __name__ == "__main__":
    main()
