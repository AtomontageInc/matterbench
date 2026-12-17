"""Start a matched registered request using the frozen documentation amendment."""

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import condition
import library

sys.path.insert(0, str(condition.BASE))
import actions
import create
import run


def receipt(base, slot, kind, n, lock_hash, docs):
    indexed = condition.assigned(slot, kind)
    activity = base / "telemetry" / "activity.jsonl"
    reads = []
    if activity.is_file():
        for line in activity.read_text().splitlines():
            row = json.loads(line)
            if row["turn"] != n or row["tool"] != "skill":
                continue
            topic = row["args"].get("topic")
            valid = isinstance(topic, str) and topic in docs and indexed
            reads.append(
                {
                    "topic": topic if valid else None,
                    "received": bool(valid and not row["failed"]),
                    "elapsed_s": row["elapsed_s"],
                    "duration_s": row["duration"],
                }
            )
    if not indexed and reads:
        raise ValueError("Unexpected documentation calls in control")
    return {
        "condition_id": condition.SLOTS[slot],
        "amendment_sha256": lock_hash,
        "library_sha256": condition.MANIFEST if indexed else None,
        "skill_available": indexed,
        "skill_reads": reads,
        "settled_vm_capture": kind == "vm",
    }


def main(slot, n):
    if not __debug__:
        raise RuntimeError("The registered runner requires assertions")
    lock_hash = condition.verify()
    indexed = condition.assigned(slot, "vm")
    docs = library.open_library(run.ROOT / library.PACKAGE_NAME, condition.MANIFEST) if indexed else {}
    for kind in ("vm", "three"):
        base = run.ROOT / f"{slot}-{kind}"
        if base.is_symlink() or base.resolve() != base:
            raise ValueError("Unexpected workspace path")
        if (base / "telemetry" / f"turn-{n:02d}").exists():
            raise FileExistsError("A registered attempt already exists")
        if n > 1:
            previous = json.loads((base / "telemetry" / f"turn-{n - 1:02d}" / "amendment.json").read_text())
            if (
                previous["amendment_sha256"] != lock_hash
                or previous["condition_id"] != condition.SLOTS[slot]
            ):
                raise ValueError("Changed inputs in continuing session")
    # Keep the original paired runner, budget, CLI options and brief hashes.
    create.DIR = condition.HERE
    create.VM += "\n\n" + condition.SETTLE
    if indexed:
        create.VM += "\n\n" + condition.LOOKUP
    classify = actions.classification

    def classify_with_docs(item):
        if item.get("type") == "mcp_tool_call" and item.get("tool") == "skill":
            return "docs", "skill"
        return classify(item)

    actions.classification = classify_with_docs
    print("Documentation condition", condition.SLOTS[slot], lock_hash, flush=True)
    try:
        run.pair(slot, n)
    finally:
        for kind in ("vm", "three"):
            base = run.ROOT / f"{slot}-{kind}"
            dest = base / "telemetry" / f"turn-{n:02d}"
            if dest.is_dir() and not (dest / "amendment.json").exists():
                info = receipt(base, slot, kind, n, lock_hash, docs)
                with (dest / "amendment.json").open("xb") as out:
                    out.write(library.serialize(info))


if __name__ == "__main__":
    os.umask(0o077)
    main(sys.argv[1], int(sys.argv[2]))
