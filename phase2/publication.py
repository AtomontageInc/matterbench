"""Recompute time to a published pair from the maintainer's release records.

The deploy command returned successfully at the recorded second. Edge caches
can take longer to update. Waiting includes evaluator and publication work,
which can overlap the next request. Never sum these waits as creator effort.
If a recorder failed, the time after the last observation is an upper bound
on the interval after the creator finished. The precise interval is unknown.
"""

from __future__ import annotations

import csv
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent


def read_publications(root=HERE):
    measurements = {}
    with (root / "publication.csv").open(newline="", encoding="utf-8") as file:
        for record in csv.DictReader(file):
            slot, turn, arm = record["slot"], int(record["turn"]), record["arm"]
            if not (
                re.fullmatch(r"e0[3-5]|[lv]0[1-3]", slot)
                and arm in {"vm", "three"}
                and 1 <= turn <= (10 if slot.startswith("e") else 1)
            ):
                raise ValueError("Invalid publication coordinates")
            rows = measurements.setdefault((slot, turn), {})
            if arm in rows or not re.fullmatch(r"[a-f0-9]{64}", record["release_manifest_sha256"]):
                raise ValueError("Duplicate arm or invalid release checksum")
            f = root / f"results/{slot}/{turn:02d}/{arm}/result.json"
            raw = f.read_bytes()
            if hashlib.sha256(raw).hexdigest() != record["result_sha256"]:
                raise ValueError(f"{slot} {turn} {arm} record changed")
            doc = json.loads(raw)
            if (doc["slot"], doc["turn"], doc["kind"]) != (slot, turn, arm):
                raise ValueError("Wrong result file")
            t = record["published_utc"]
            if not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", t):
                raise ValueError("UTC time required")
            when = datetime.fromisoformat(t.replace("Z", "+00:00")).timestamp()
            session = doc["session"]
            if not session["start"] <= session["ended"] <= when:
                raise ValueError("Publication precedes creation")
            since_observation = round(when - session["ended"], 1)
            rows[arm] = {
                "release": record["release_manifest_sha256"],
                "published_utc": t,
                "elapsed_s": round(when - session["start"], 1),
                "after_creation_s": None if doc.get("interruption") else since_observation,
                "after_last_observation_s": since_observation,
                "linked": bool(doc["play"]),
            }
    for pair in measurements.values():
        if set(pair) != {"vm", "three"} or any(
            pair["vm"][k] != pair["three"][k] for k in ("release", "published_utc")
        ):
            raise ValueError("Expected one shared release for each pair")
    return measurements


def main():
    print("First public comparison, including the review and publishing interval")
    print("Timings in seconds. A link does not prove successful play.")
    for (slot, turn), rows in sorted(read_publications().items()):
        print(f"{slot.upper()} {turn:02d}    {rows['vm']['published_utc']}")
        for arm in ("vm", "three"):
            item = rows[arm]
            marker = (
                "after last observation" if item["after_creation_s"] is None else "after creator stopped"
            )
            print(
                f"  {arm:5}   from request {item['elapsed_s']:7.1f}    {marker} "
                f"{item['after_last_observation_s']:7.1f}    player linked {item['linked']}"
            )


if __name__ == "__main__":
    main()
