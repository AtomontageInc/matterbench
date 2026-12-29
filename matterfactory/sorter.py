"""Three independent route dials. Only one detent combination releases the carriage."""

import math
from .markers import dial_rules as rules
from .design import HERE, need, number, digest, decode, encode

FEATURES = HERE / "lua" / "features"


def revision(d):
    if "sorter" not in d:
        return ""
    return "".join(
        digest((FEATURES / name).read_bytes()) for name in ("Sorting.lua", "SortPose.lua", "SortPlayer.lua")
    )


def extend(name, raw):
    if name in ("MF Use.lua", "MF Motion.lua"):
        head, sep, end = raw.rpartition("return self")
        need(sep and not end.strip(), "Unrecognised controller ending")
        extra = "Sorting.lua" if name == "MF Use.lua" else "SortPose.lua"
        return head + (FEATURES / extra).read_text() + "\nreturn self\n"
    if name == "MF Player.lua":
        marker = "    if self.caption~=text then"
        need(raw.count(marker) == 1, "Missing status display")
        return (
            raw.replace("@@CUE@@", "Dial")
            .replace("@@USE@@", "Turn")
            .replace(marker, (FEATURES / "SortPlayer.lua").read_text() + "\n" + marker)
        )
    return raw


def validate(d, active):
    """Check all stopped configurations against the recipe's geometric target directions."""
    targets = rules(d)["targets"]
    sequence = [1] * 4 + [i for i, t in enumerate(targets, 1) for _ in range(t["turns"])]
    proof = active["sorter"]
    trace = active["timeline"]
    need(
        type(proof.get("moves")) is list and len(proof["moves"]) == len(sequence),
        "Incomplete wheel sequence",
    )
    clicks = [0] * 3
    peak = 0
    for j, (dial, row) in enumerate(zip(sequence, proof["moves"], strict=True), 1):
        need(
            type(row) is dict
            and row.get("dial") == dial
            and type(row.get("centres")) is list
            and len(row["centres"]) == 3,
            "Missing independent dial readings",
        )
        clicks[dial - 1] += 1
        aligned = 0
        for t, turns, xy in zip(targets, clicks, row["centres"], strict=True):
            need(type(xy) is list and len(xy) == 2, "Missing rotated arrow centre")
            x, y = [number(n, -9, 9, "arrow centre") for n in xy]
            u, v, _ = t["offset"]
            target = ((u, v), (-v, u), (-u, -v), (v, -u))[turns % 4]
            peak = max(peak, math.dist(target, (x, y)))
            need(peak < 0.0001, "Unexpected wheel motion")
            aligned += int(y > 0.99999 * math.hypot(x, y))
        need(
            row.get("aligned") == aligned and (aligned == 3) == (j == len(sequence)),
            "Latch disagrees with visible arrow centres",
        )
    moving = {p["id"] for p in d["parts"] if p["drive"][0] != "fixed"}
    seconds = len(sequence) * (1 + 1e-8) / d["rate"] + 0.01 + 20 * 0.024 + 1 / 0.54 + 0.08 + 0.04
    need(
        trace["frames"] == 80
        and abs(trace["step"] * 80 * d["rate"] - 1) < 0.00001
        and abs(trace["elapsed"] - seconds) < 0.0001
        and set(trace["first"]) == set(trace["firstSeconds"]) == moving
        and proof["sounds"] == 1
        and proof["releaseFrames"] == 144
        and proof["moved"] == len(moving)
        and trace["stops"] == [1, 2, 3, 0]
        and trace["total"] == len(sequence) * 80 + 167
        and 0 <= trace["maxDistance"] < 0.0001
        and 0 <= trace["maxAxis"] < 0.0001,
        "Incomplete independent dial and carriage exercise",
    )

    return dict(
        schema="matterfactory.sorter/1",
        design_sha256=digest(encode(d)),
        sequence=sequence,
        max_marker_error_m=peak,
        observed=proof,
    )


def native_rounds(d, root, result):
    """Reconstruct every dial position on the independent copy from its stop readings."""
    path = root / "native" / "copy-movement.json"
    need(
        path.resolve() == path and path.is_file() and path.stat().st_size <= 500_000,
        "Missing native motion record",
    )
    record = decode(path.read_bytes(), limit=500_000)
    need(
        type(record) is dict
        and type(result) is dict
        and type(result.get("sorter")) is dict
        and record.get("sorter") == result["sorter"]
        and record.get("timeline") == result.get("timeline"),
        "Native dial readings differ from their receipt",
    )
    need(
        record.get("independent")
        and record.get("close")
        and not record.get("far")
        and record.get("cue")
        and record.get("mode") == "index",
        "Missing dial range or isolation evidence",
    )
    return validate(d, record)
