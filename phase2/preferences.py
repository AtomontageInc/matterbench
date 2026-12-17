"""Verify the mapping of an external visual preference to archived frames.

The JSON is an unsigned statement. A human maintainer still needs to confirm
independence and avoid double counting. No registered records are updated.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
VERSION = "matterbench-visual-1"
ARMS = ("vm", "three")
VIEWS = ("arrival", "overview")
TOWNS = ("e03", "e04", "e05")
PHASE = "653d110e4a30af263a8453c12560e26de016d72e01977545984a438ce8fc5d3a"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def material(slot):
    """Use published fingerprints for the regular camera views on both requests."""
    require(slot in TOWNS, "Unknown town pair")
    result = {}
    for arm in ARMS:
        versions = []
        for n in (9, 10):
            base = HERE / f"results/{slot}/{n:02d}/{arm}"
            doc = json.loads((base / "result.json").read_text(encoding="utf-8"))
            checks = {}
            for line in (base / "sha256.txt").read_text(encoding="utf-8").splitlines():
                sha, path = line.split("  ", 1)
                require(path not in checks, "Duplicate manifest entry")
                checks[path] = sha
            require(
                hashlib.sha256((base / "result.json").read_bytes()).hexdigest() == checks["result.json"],
                "Record mismatch",
            )
            require(
                (doc["slot"], doc["turn"], doc["kind"], doc["protocol"]) == (slot, n, arm, PHASE),
                "Wrong record",
            )
            hashes = {}
            for view in VIEWS:
                photo = view + ".jpg"
                d = doc["review"]["evidence_digest"].get(photo)
                require(d and re.fullmatch("[0-9a-f]{64}", d) and checks[photo] == d, "No matching photo")
                hashes[view] = d
            versions.append(hashes)
        result[arm] = versions
    return result


def decode(ballot, frames):
    require(
        type(ballot) is dict
        and set(ballot) == {"version", "registration", "slot", "id", "declaration", "observations"},
        "Unexpected fields",
    )
    require(
        ballot["version"] == VERSION and ballot["registration"] == PHASE and ballot["slot"] in TOWNS,
        "Wrong study",
    )
    require(type(ballot["id"]) is str and re.fullmatch("[0-9a-f]{32}", ballot["id"]), "Review ID")
    require(ballot["declaration"] in ("independent", "prior", "involved"), "Declaration")
    observations = ballot["observations"]
    require(type(observations) is list and len(observations) == 2, "Two comparisons required")
    results = {}
    for row in observations:
        require(
            type(row) is dict and set(row) == {"arm", "order", "photos", "choice"}, "Unexpected observation"
        )
        arm = row["arm"]
        require(arm in ARMS and arm not in results, "Missing or repeated arm")
        order = row["order"]
        require(order in ([9, 10], [10, 9]) and all(type(i) is int for i in order), "Order")
        require(row["photos"] == [frames[arm][i - 9] for i in order], "Wrong photos")
        choice = row["choice"]
        require(choice in ("A", "B", "tie", "uncertain"), "Unknown choice")
        outcome = choice
        if choice in ("A", "B"):
            outcome = "later" if order[int(choice == "B")] == 10 else "earlier"
        results[arm] = outcome
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", type=Path, nargs="+")
    args = parser.parse_args()
    seen = set()
    for path in args.files:
        require(path.is_file() and path.stat().st_size <= 32768, "Supply a local review JSON file")
        obj = json.loads(path.read_text(encoding="utf-8"))
        require(type(obj) is dict and obj.get("slot") in TOWNS, "Incorrect review")
        outcome = decode(obj, material(obj["slot"]))
        require(obj["id"] not in seen, "Duplicate response ID")
        seen.add(obj["id"])
        print(obj["slot"], obj["declaration"], obj["id"], " ".join(f"{k}={outcome[k]}" for k in ARMS))
    print("Image mapping only. Verify reviewer independence and uniqueness separately.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, TypeError, KeyError) as err:
        print(f"Could not verify the review ({err}).", file=sys.stderr)
        raise SystemExit(1) from None
