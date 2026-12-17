"""Check both views used in town comparisons against the recorded camera and image receipts."""

import hashlib
import json
import math
import re
import runpy
from pathlib import Path

HERE = Path(__file__).resolve().parent
evidence = runpy.run_path(str(HERE / "audit_village.py"))["evidence"]
VIEWS = ("arrival.jpg", "overview.jpg")


def views(render, expected, hosted):
    """Distinguish a missing wait receipt from a measured wait below two seconds."""
    result = {}
    for image in render["images"]:
        name = image["file"]
        if name not in VIEWS:
            continue
        if (
            name in result
            or not re.fullmatch("[0-9a-f]{64}", image["sha256"])
            or image["sha256"] != expected[name]
        ):
            raise ValueError(f"Duplicate or mismatched {name}")
        pose, wait = None, None
        if hosted:
            pose = image["pose"]
            for key in ("at", "rot"):
                if len(pose[key]) != 3 or not all(
                    type(v) in (float, int) and math.isfinite(v) for v in pose[key]
                ):
                    raise ValueError(f"Invalid {key} for {name}")
            if "wait_ms" in image or "warmup_sha256" in image:
                wait = image.get("wait_ms")
                if (
                    type(wait) is not int
                    or wait < 0
                    or not re.fullmatch("[a-f0-9]{64}", image.get("warmup_sha256", ""))
                ):
                    raise ValueError("Incomplete wait receipt")
        result[name] = (pose, wait)
    if set(result) != set(VIEWS):
        raise ValueError("Missing comparison view")
    return result


def report(slot, arm):
    base = HERE / "results" / slot
    hosted = arm == "vm"
    records = []
    for n in range(1, 11):
        folder = base / f"{n:02d}" / arm
        if not folder.exists():
            if any((base / f"{j:02d}" / arm).is_dir() for j in range(n + 1, 11)):
                raise ValueError(f"Missing request {n}")
            break
        manifest = {}
        for line in (folder / "sha256.txt").read_text(encoding="utf-8").splitlines():
            sha, key = line.split("  ", 1)
            if key in manifest:
                raise ValueError("Duplicate manifest entry")
            manifest[key] = sha
        raw = (folder / "result.json").read_bytes()
        if hashlib.sha256(raw).hexdigest() != manifest["result.json"]:
            raise ValueError("Changed result")
        expected = json.loads(raw)["review"]["evidence_digest"]
        if any(expected[k] != manifest[k] for k in (*VIEWS, "render.json")):
            raise ValueError("Manifest and review disagree")
        data = evidence(folder, slot, n)("render.json")
        records.append(views(data, expected, hosted))
    return records


def summary(records):
    changed = [
        (n, name) for n, r in enumerate(records, 1) for name in VIEWS if records[0][name][0] != r[name][0]
    ]
    waits = [w for r in records for _, w in r.values()]
    known = [w for w in waits if w is not None]
    return {
        "pose_changes": changed,
        "unknown": len(waits) - len(known),
        "below_2000": sum(w < 2000 for w in known),
        "shortest_ms": min(known, default=None),
    }


def guest_frames(expected, load):
    """Match saved frames to guest requests. Exclude input events that requested no image."""
    observed = set()
    waits = []
    regular = set(VIEWS)
    for name in sorted(expected):
        if not name.endswith(("/guest.json", "/touch.json")):
            continue
        if not re.fullmatch(r"[a-z0-9-]+/(?:guest|touch)\.json", name):
            raise ValueError("Unexpected guest log path")
        folder = name.rsplit("/", 1)[0]
        for event in load(name)["steps"]:
            if name.endswith("/guest.json"):
                checksum = event.get("image_sha256")
                if not checksum:
                    continue
                path = folder + "/" + event["name"] + ".jpg"
                delay = event["request"]["wait_ms"]
                if event["result"].get("post_input_wait_ms") != min(delay, 15000):
                    raise ValueError(f"Inconsistent guest delay for {path}")
            else:
                checksum = event.get("sha256")
                if not checksum or not event.get("frame"):
                    continue
                path = folder + "/" + event["frame"]
                delay = event["args"]["wait_ms"]
            if path in observed or expected.get(path) != checksum:
                raise ValueError(f"Unmatched or repeated frame {path}")
            if type(delay) is not int or delay < 0:
                raise ValueError("Invalid delay")
            observed.add(path)
            waits.append(delay)
    unlinked = {k for k in expected if k.endswith(".jpg")} - observed - regular
    return dict(
        matched=len(observed),
        shortest_request_ms=min(waits, default=None),
        below_2000=sum(v < 2000 for v in waits),
        unlinked=sorted(unlinked),
    )


def guest_series(root, slot):
    """Report creator captures separately from the independently timed visitor replay."""
    for turn, record in enumerate(sorted((root / slot).glob("[0-9][0-9]/vm/result.json")), 1):
        if record.parent.parent.name != f"{turn:02d}":
            raise ValueError("Missing or repeated town request")
        expected = json.loads(record.read_bytes())["review"]["evidence_digest"]
        load = evidence(record.parent, slot, turn)
        guest = guest_frames(expected, load)
        progress = {}
        withheld = 0
        if "progress/timing.json" in expected:
            for i, image in enumerate(load("progress/timing.json")["views"]):
                name = image["file"]
                if i != image["index"]:
                    raise ValueError("Out-of-order creator frames")
                if name is None and image["withheld"]:
                    withheld += 1
                elif (
                    not name
                    or name not in guest["unlinked"]
                    or name in progress
                    or expected.get(name) != image["sha256"]
                    or image["withheld"]
                ):
                    raise ValueError("Creator image is missing, duplicated or changed")
                else:
                    progress[name] = i
        guest["unlinked"] = sorted(set(guest["unlinked"]) - progress.keys())
        yield dict(turn=turn, creator_frames=len(progress), withheld=withheld, **guest)


if __name__ == "__main__":
    for town in ("e03", "e04", "e05"):
        vm, web = report(town, "vm"), report(town, "three")
        if not (vm or web):
            continue
        if len(vm) != len(web):
            raise ValueError(f"{town}: unpaired records")
        print(
            town.upper(),
            len(vm),
            "requests. Matched",
            4 * len(vm),
            "recorded image hashes across both engines.",
        )
        print("  Virtual Matter camera settings and wait receipts", summary(vm))
    print("Three.js uses the start and Overview controls. Its receipts do not record camera coordinates.")
    print(
        "This checks the recorded settings and fingerprints. It cannot measure visual preference or verify pixels in a live build."
    )
    for turn in (9, 10):
        folder = HERE / "results" / "e04" / f"{turn:02d}" / "vm"
        if folder.is_dir():
            hashes = json.loads((folder / "result.json").read_bytes())["review"]["evidence_digest"]
            print(f"E04 request {turn}, guest frames", guest_frames(hashes, evidence(folder, "e04", turn)))
    for row in guest_series(HERE / "results", "e05"):
        print("E05", row)
