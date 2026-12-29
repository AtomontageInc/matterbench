"""A stop is judged on actual marker centres, projected normal to the spin axes."""

import math
from .design import HERE, need, number, digest
from .markers import aligns as aligns, arcs as arcs, feasible, rules as rules


def exercises(d):
    """Plan a real input sequence, including coast-down and a second attempt."""
    targets = feasible(d)
    if d["mode"] == "index":
        return [dict(dt=0.032, steps=math.ceil(1 / (0.032 * d["rate"])) + 1, win=hit) for hit in targets]
    miss, win = targets
    pos = 0
    tests = []
    for wanted, angle in [(False, miss), (True, win), (False, miss)]:
        revolutions = ((angle - pos) / math.tau) % 1
        # Starting and stopping use the same slope. With fixed dt, the
        # acceleration deficit exactly cancels the spin during coast-down.
        elapsed = (revolutions + max(0, math.ceil(d["rate"] - revolutions))) / d["rate"]
        steps = math.ceil(elapsed * 30)
        tests.append(dict(dt=elapsed / steps, steps=steps, win=wanted))
        pos = angle
    return tests


FEATURES = HERE / "lua" / "features"


def revision(d):
    if "alignment" not in d:
        return ""
    return "".join(digest((FEATURES / name).read_bytes()) for name in ("Alignment.lua", "Readout.lua"))


def extend(name, raw):
    if name == "MF Use.lua":
        head, sep, end = raw.rpartition("return self")
        need(sep and not end.strip(), "Unrecognised controller ending")
        return head + (FEATURES / "Alignment.lua").read_text() + "\nreturn self\n"
    if name == "MF Player.lua":
        marker = "    if self.caption~=text then"
        need(raw.count(marker) == 1, "Missing score display location")
        return raw.replace(marker, (FEATURES / "Readout.lua").read_text() + "\n" + marker)
    return raw


def native_rounds(d, root, expected):
    """Reconstruct the physical marker errors and score for every commanded stop."""
    from .design import decode, encode

    path = root / "native" / "copy-movement.json"
    need(
        path.resolve() == path and path.is_file() and path.stat().st_size <= 500_000,
        "Missing native motion record",
    )
    record = decode(path.read_bytes(), limit=500_000)
    need(
        type(record) is dict and type(expected) is dict and record.get("alignment") == expected,
        "Native challenge differs from its receipt",
    )
    plan = exercises(d)
    task = rules(d)
    rows = expected.get("rounds")
    need(type(rows) is list and len(rows) == len(plan), "Missing puzzle stops")
    wins = 0
    steps = 2
    spin = 0.0
    peak = 0.0
    for index, (row, test) in enumerate(zip(rows, plan, strict=True), start=1):
        steps += 20 + test["steps"]
        if d["mode"] == "index":
            spin = math.pi * index / 2
        else:
            spin += math.tau * d["rate"] * test["dt"] * test["steps"]
            steps += math.ceil(1 / test["dt"]) + 2
        need(
            type(row) is dict and type(row.get("spin")) in (float, int) and abs(spin - row["spin"]) < 1e-6,
            "Unexpected puzzle shaft position",
        )
        angles = row.get("angles")
        need(type(angles) is list and len(angles) == len(task["targets"]), "Missing marker angle")
        for marker, observed in zip(task["targets"], angles, strict=True):
            angle = math.degrees(abs(math.remainder(marker["phase"] + spin * marker["ratio"], math.tau)))
            number(observed, 0, 180, "measured angle")
            error = abs(observed - angle)
            need(error < 0.002, "Marker angle disagrees with shaft motion")
            peak = max(peak, error)
        hit = max(angles) <= d["alignment"]["tolerance"]
        wins += int(hit)
        need(
            hit == test["win"] and row.get("verdict") == (1 if hit else -1) and row.get("wins") == wins,
            "Unexpected outcome after puzzle stop",
        )
    need(expected.get("wins") == wins and expected.get("steps") == steps, "Incorrect puzzle totals")
    return dict(
        schema="matterfactory.puzzle/1",
        design_sha256=digest(encode(d)),
        exercise=plan,
        max_angle_error_degrees=peak,
        observed=expected,
    )
