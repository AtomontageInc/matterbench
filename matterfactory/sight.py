"""An independently observed, two-axis astronomical sighting game."""

import math
from .optics import rules, axes, YAW
from .design import HERE, need, number, digest, decode, encode

FEATURES = HERE / "lua" / "features"


def revision(d):
    if "sight" not in d:
        return ""
    return "".join(
        digest((FEATURES / name).read_bytes())
        for name in ("Sighting.lua", "SightPose.lua", "SightHint.lua", "SightCamera.lua")
    )


def extend(name, raw):
    if name in ("MF Use.lua", "MF Motion.lua"):
        head, sep, end = raw.rpartition("return self")
        need(sep and not end.strip(), "Unrecognised controller ending")
        extra = "Sighting.lua" if name == "MF Use.lua" else "SightPose.lua"
        return head + (FEATURES / extra).read_text() + "\nreturn self\n"
    if name == "MF Player.lua":
        marker = "    if self.caption~=text then"
        frame = "    local frame=self.spec.frame"
        views = "self.view=self.view==2 and 0 or 2"
        need(
            all(raw.count(k) == 1 for k in (marker, frame, views)),
            "Missing gimbal camera or status display",
        )
        return (
            raw.replace("@@CUE@@", "Tilt")
            .replace("@@USE@@", "Pan")
            .replace(marker, (FEATURES / "SightHint.lua").read_text() + "\n" + marker)
            .replace(frame, (FEATURES / "SightCamera.lua").read_text() + "\n" + frame)
            .replace(views, "self.view=(self.view+1)%3")
        )
    return raw


def exercise(targets):
    """Scan horizontal rows and deliberately sight the first target more than once."""
    seen = set()
    repeated = 0
    stops = []
    for pitch in range(3):
        scans = 2 if not repeated and any(g["pitch"] == pitch for g in targets) else 1
        moves = ([("cue", 0)] if pitch else []) + [("use", p) for p in YAW[1:] + YAW[:1]] * scans
        for key, yaw in moves:
            aim = next((k for k, g in enumerate(targets, 1) if g["yaw"] == yaw and g["pitch"] == pitch), 0)
            if aim:
                repeated += aim in seen
                seen.add(aim)
            stops.append((key, yaw, pitch, aim, len(seen)))
            if len(seen) == 3:
                return stops, repeated
    raise AssertionError("Unreachable sighting")


def validate(d, active):
    """Reconstruct what the barrel pointed at from the independent copy's actual rotations."""
    targets = rules(d)["targets"]
    sequence, repeated = exercise(targets)
    proof, trace = active["sight"], active["timeline"]
    need(
        type(proof.get("moves")) is list and len(proof["moves"]) == len(sequence),
        "Incomplete gimbal sequence",
    )
    peak = 0
    for (key, yaw, pitch, aim, count), row in zip(sequence, proof["moves"], strict=True):
        need(
            type(row) is dict
            and row.get("key") == key
            and type(row.get("direction")) is list
            and len(row["direction"]) == 3,
            "Missing optical direction",
        )
        direct = [number(x, -1.001, 1.001, "barrel") for x in row["direction"]]
        peak = max(peak, math.dist(direct, axes(yaw, pitch)[2]))
        need(peak < 0.0001, "Barrel missed its bearing")
        observed = next(
            (k for k, g in enumerate(targets, 1) if math.dist(direct, g["direction"]) < 0.0003), 0
        )
        need(
            type(row.get("aim")) is int
            and row["aim"] == aim == observed
            and type(row.get("found")) is int
            and row["found"] == count,
            "Direction disagrees with score",
        )
    seconds = len(sequence) * (1 + 1e-8) / d["rate"] + 0.01 + 1 / 0.54 + 0.08 + 0.04
    need(
        trace["frames"] == 80
        and abs(trace["elapsed"] - seconds) < 0.001
        and trace["stops"] == [1, 2, 3, 0]
        and abs(trace["step"] * 80 * d["rate"] - 1) < 1e-6
        and trace["total"] == len(sequence) * 80 + 147
        and 0 <= trace["maxDistance"] < 0.0001
        and 0 <= trace["maxAxis"] < 0.0001
        and proof["sounds"] == 3
        and proof["repeats"] == repeated > 0
        and proof["releaseFrames"] == 144
        and proof["moved"] == sum(p["drive"][0] != "fixed" for p in d["parts"]),
        "Incomplete sighting or satellite exercise",
    )
    return dict(
        schema="matterfactory.sight/1",
        design_sha256=digest(encode(d)),
        max_direction_error=peak,
        observed=proof,
    )


def native_rounds(d, root, result):
    path = root / "native" / "copy-movement.json"
    need(
        path == path.resolve() and path.is_file() and path.stat().st_size <= 500_000,
        "Missing native optical record",
    )
    record = decode(path.read_bytes(), limit=500_000)
    need(
        type(record) is dict
        and type(result) is dict
        and type(result.get("sight")) is dict
        and record.get("sight") == result["sight"]
        and record.get("timeline") == result.get("timeline"),
        "Barrel readings differ from receipt",
    )
    need(
        record.get("independent")
        and record.get("close")
        and not record.get("far")
        and record.get("cue")
        and record.get("mode") == "index",
        "Missing optical range and isolation evidence",
    )
    from .sightlines import readings

    proof = validate(d, record)
    proof["rays"] = readings(d, root, result)
    return proof


def route(d, first_pan=False):
    """Shortest playable tour for the guest probe, separate from the exhaustive row audit."""
    from collections import deque
    from .optics import TILT

    tags = {(m["yaw"], m["pitch"]): i for i, m in enumerate(rules(d)["targets"], 1)}
    queue = deque([(0, 0, 0, [])])
    tried = set()
    while queue:
        a, e, mask, plan = queue.popleft()
        if mask == 7:
            return plan
        if (a, e, mask) in tried:
            continue
        tried.add((a, e, mask))
        for cmd, u, v in (("use", (a + 1) % 8, e), ("cue", a, (e + 1) % 4)):
            if first_pan and not plan and cmd != "use":
                continue
            x, y = YAW[u], TILT[v]
            mark = tags.get((x, y), 0)
            bits = mask | ((1 << (mark - 1)) if mark else 0)
            queue.append((u, v, bits, [*plan, (cmd, x, y, mark, bits.bit_count())]))
    raise AssertionError("Unreachable sighting")
