"""Opposed native rays from within intentional cutouts of the saved second copy."""

import json
import math
import shutil

from .compiler import literal
from .design import HERE, check, digest, encode, need

# Limits fixed before testing. Compare each face independently at 128 voxels
# per metre. A shifted pair of faces can still have exactly the requested span.
TOLERANCE = 2 / 128
ORIGIN = (4, 20, -3)
RAYS = """
local spec=assert(h:FindScript("MF Recipe")):manifest()
local result={}
local function xyz(p) return {p.x,p.y,p.z} end
local axes={x=Vec3(1,0,0),y=Vec3(0,1,0),z=Vec3(0,0,1)}
for i,t in ipairs(targets) do
    local obj=assert(h:GetChild(spec.key.." "..(t.part:gsub("_"," "))))
    local p=t.point
    local a=h:LocalToWorld(Vec3(p[1],p[2],p[3]))
    local faces={}
    for _,side in ipairs({-1,1}) do
        local v=axes[t.axis]*((t.radius+.065)*side)
        local hit=Cast:Ray(a,v):Force(obj):WithMaterial():Run()
        faces[#faces+1]={side=side,hit=hit and hit.obj==obj or false,
          position=hit and xyz(hit.pos),material=hit and hit.material}
    end
    result[i]={part=t.part,cut=t.cut,axis=t.axis,from=xyz(a),faces=faces}
end
"""


def plan(d):
    from .audit import _instrument

    data = _instrument(check(d), "walls.js")
    need(data["schema"] == "matterfactory.walls/1" and len(data["lines"]) <= 24, "Unexpected wall plan")
    return data["lines"]


def compare(targets, rows):
    """Match the two hits to the intended part, side, wall material and position."""
    need(len(targets) == len(rows), "Missing wall measurement")
    matched = 0
    peak = 0
    misses = []
    for target, r in zip(targets, rows, strict=True):
        need(all(target[k] == r[k] for k in ("part", "cut", "axis")), "Different cut was measured")
        center = [a + b for a, b in zip(target["point"], ORIGIN, strict=True)]
        need(math.dist(center, r["from"]) < 0.0001, "Wrong origin for an interior measurement")
        axis = "xyz".index(target["axis"])
        need(len(r["faces"]) == 2, "Expected a wall on each side")
        for side, wall, material in zip((-1, 1), r["faces"], target["walls"], strict=True):
            need(wall["side"] == side, "Missing opposed ray")
            goal = center.copy()
            goal[axis] += side * target["radius"]
            err = None
            if wall["hit"] is True:
                err = math.dist(wall["position"], goal)
                need(math.isfinite(err), "Invalid wall coordinate")
                peak = max(err, peak)
            if err is not None and err < TOLERANCE and wall.get("material") == material:
                matched += 1
            else:
                misses.append(
                    dict(
                        part=r["part"],
                        cut=r["cut"],
                        axis=r["axis"],
                        side=side,
                        material=material,
                        actual=wall.get("material"),
                        error_m=err,
                    )
                )
    return dict(
        tested=2 * len(targets),
        matched=matched,
        trace_sha256=digest(encode([targets, rows])),
        parts=len({t["part"] for t in targets}),
        tolerance_m=TOLERANCE,
        max_error_m=peak,
        misses=misses,
    )


def proof(engine, d, src, targets):
    raw = (
        engine.lua("walls.inspect", "result", src + "local targets=" + literal(targets) + "\n" + RAYS)
        if targets
        else []
    )
    return dict(
        schema="matterfactory.innerWalls/1",
        design_sha256=digest(encode(d)),
        methods={name: digest((HERE / "web" / name).read_bytes()) for name in ("layers.js", "walls.js")},
        targets=targets,
        observed=raw,
        summary=compare(targets, raw),
    )


def inspect(engine, d, src):
    if not shutil.which("node"):
        return None
    record = proof(engine, d, src, plan(d))
    with (engine.out / "walls.json").open("x") as f:
        json.dump(record, f, indent=2, allow_nan=False)
    summary = record["summary"]
    need(not summary["misses"], "Check interior walls " + str(summary["misses"][0:1])[:180])
    return summary


def readings(d, directory, recorded, *, verify_targets=False):
    """Recount the hits. Distribute local widths and materials, omitting server coordinates."""
    path = directory / "native" / "walls.json"
    need(
        path.resolve() == path and path.is_file() and path.stat().st_size <= 100000, "Missing wall receipt"
    )
    raw = json.loads(path.read_bytes())
    need(
        raw["schema"] == "matterfactory.innerWalls/1" and raw["design_sha256"] == digest(encode(d)),
        "Wrong wall receipt",
    )
    targets = raw["targets"]
    need(len(targets) <= 24, "Excessive wall measurements")
    if verify_targets:
        need(plan(d) == targets, "The chosen wall sections changed")
    result = compare(targets, raw["observed"])
    need(result == raw["summary"] == recorded and not result["misses"], "Interior measurements changed")
    output = []
    parts = {p["id"]: p["brushes"] for p in d["parts"]}
    for t, r in zip(targets, raw["observed"], strict=True):
        cuts = parts[t["part"]]
        need(
            type(t["cut"]) is int and 1 <= t["cut"] <= len(cuts) and cuts[t["cut"] - 1][1] == "cut",
            "Invalid cut number",
        )
        need(
            t["axis"] in {"x", "y", "z"}
            and 0.02 <= t["radius"] < 4
            and all(type(v) in (float, int) and math.isfinite(v) for v in t["point"]),
            "Unexpected wall plan",
        )
        left, right = r["faces"]
        k = "xyz".index(t["axis"])
        width = right["position"][k] - left["position"][k]
        output.append(
            dict(
                part=t["part"],
                cut=t["cut"],
                axis=t["axis"],
                point=t["point"],
                materials=t["walls"],
                width_m=2 * t["radius"],
                actual_m=width,
            )
        )
    return dict(
        schema="matterfactory.sections.native/1",
        design_sha256=raw["design_sha256"],
        summary=result,
        sections=output,
    )
