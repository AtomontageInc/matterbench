"""Measure the real target faces and two bore sections after moving the native telescope."""

import json
import math
import time

from .design import HERE, decode, digest, encode, need, number
from .optics import axes, rules, YAW, first, _add
from .walls import ORIGIN, TOLERANCE

PROBE = HERE / "checks/sight_lines.lua"
BIND = 'local r=assert(h:FindScript("MF Rig"))\nassert(r:bind())\n'
RESET = 'assert(r:interact("reset",true))\nr:drive(.01,0,0,0,10)\n'
AIM = """
local function stop(command)
    assert(r:interact(command,true,.15,.65))
    if command=="use" then assert(r:interact("use",false)) end
    for i=1,61 do
        if not r:drive(1/30,0,0,0,10).running then return end
    end
    error("Sight failed to settle")
end
for i=1,yawSteps do stop("use") end
for i=1,pitchSteps do stop("cue") end
assert(r.use.s.hit==goal and r.use.s.grant==0)
"""


def plan(d):
    """Object-space endpoints predicted independently of the measured rotations."""
    s = rules(d)
    m = {p["id"]: p for p in d["parts"]}
    pivot = s["pivot"]
    tube = m[s["tube"]]["brushes"]
    lines = []
    for g in s["targets"]:
        u, v, f = axes(g["yaw"], g["pitch"])
        reach = math.hypot(*g["offset"])
        n = g["brush"]
        stars = m[g["part"]]["brushes"]
        for i in range(-1, 8):
            angle = i * math.pi / 4
            r = 0 if i < 0 else 0.012
            center = _add(_add(pivot, u, r * math.cos(angle)), v, r * math.sin(angle))
            a = _add(center, f, -0.49)
            t, j = first(stars, center, f, -0.49, reach)
            need(n == j, "Star obscured in survey plan")
            lines.append(
                dict(
                    origin=a,
                    delta=[(reach + 0.49) * w for w in f],
                    position=_add(center, f, t),
                    part=g["part"],
                    material=stars[n - 1][1],
                    examined=len(m),
                )
            )
        for depth in (0.12, 0.24):
            for i in range(8):
                angle = i * math.pi / 4
                x, y = math.cos(angle), math.sin(angle)
                t, j = first(tube, _add(pivot, [0, 0, -depth]), [x, y, 0], 0, 0.22)
                need(j > 0 and math.isfinite(t), "Open barrel wall")
                out = _add([x * w for w in u], v, y)
                a = _add(pivot, f, depth)
                lines.append(
                    dict(
                        origin=a,
                        delta=[w * 0.22 for w in out],
                        position=_add(a, out, t),
                        part=s["tube"],
                        material=tube[j - 1][1],
                        examined=1,
                    )
                )
    return lines


def compare(d, measured):
    expected = plan(d)
    need(type(measured) is list and len(measured) == len(expected), "Missing optical measurements")
    peak = 0
    for row, want in zip(measured, expected, strict=True):
        need(
            type(row) is dict and all(row.get(k) == want[k] for k in ("part", "examined", "material")),
            "Incorrect sight obstruction or bore material",
        )
        for key in ("origin", "delta", "position"):
            val = row.get(key)
            need(type(val) is list and len(val) == 3, "Missing optical coordinates")
            ref = want[key] if key == "delta" else _add(want[key], ORIGIN)
            err = math.dist(ref, [number(t, -100, 100, "optical coordinate") for t in val])
            if key == "position":
                need(err < TOLERANCE, "Optical face outside tolerance")
                peak = max(peak, err)
            else:
                need(err < 0.0002, "Misdirected Studio ray")
    return dict(
        schema="matterfactory.bore/1",
        design_sha256=digest(encode(d)),
        rays_sha256=digest(encode(measured)),
        target_hits=27,
        wall_hits=48,
        max_error_m=peak,
    )


def inspect(engine, d, src):
    bind = src + BIND
    rows = []
    for i, g in enumerate(rules(d)["targets"], 1):
        params = f"local goal={i}\nlocal yawSteps={YAW.index(g['yaw'])}\nlocal pitchSteps={g['pitch']}\n"
        engine.lua("sight.move", "true", bind + RESET + params + AIM)
        # Allow the server to update its collision transforms before casting.
        time.sleep(0.16)
        rows.extend(engine.lua("sight.inspect", "rows", bind + params + PROBE.read_text()))
    engine.lua("sight.home", "true", bind + RESET)
    time.sleep(0.16)
    with (engine.out / "sight-lines.json").open("x") as f:
        json.dump(rows, f, indent=2, allow_nan=False)
    return compare(d, rows)


def readings(d, root, result):
    path = root / "native" / "sight-lines.json"
    need(
        path.resolve() == path and path.is_file() and path.stat().st_size <= 200_000,
        "Missing recorded sight lines",
    )
    measured = decode(path.read_bytes(), limit=200_000)
    summary = compare(d, measured)
    need(result.get("optical") == summary, "Sight lines differ from their receipt")
    return dict(summary=summary, observed=measured)
