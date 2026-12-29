"""Compare native material counts in a disposable copy with independent recipe grids."""

from collections import Counter
import math
from .design import bounds, digest, encode, need
from .sweep import observation


def targets(d):
    """Cover every solid operation with a margin on both sides of each part."""
    items = []
    for p in d["parts"]:
        boxes = [bounds(b) for b in p["brushes"] if b[1] != "cut"]
        lo = [min(b[i][0] for b in boxes) for i in range(3)]
        hi = [max(b[i][1] for b in boxes) for i in range(3)]
        items.append(
            dict(
                part=p["id"],
                size=[round(b - a + 0.12, 6) for a, b in zip(lo, hi, strict=True)],
                centre=[round((a + b) * 0.5, 6) for a, b in zip(lo, hi, strict=True)],
                materials=sorted({b[1] for b in p["brushes"]} - {"cut"}),
            )
        )
    return items


def expected(d, directory):
    stock = observation(directory, "stock", digest(encode(d)))
    if stock and stock.get("density") == 128 and set(stock["parts"]) == {p["id"] for p in d["parts"]}:
        return 128, {
            k: {m: counts["cells"] for m, counts in q["composition"].items() if counts["cells"]}
            for k, q in stock["parts"].items()
        }
    # A basic installation can still compare with its independent drawing grid.
    from .render import voxels

    parts = {}

    def collect(part, grid, _):
        parts[part["id"]] = dict(Counter(cell[3] for cell in grid.values()))

    voxels(d, density=76, visit=collect)
    return 76, parts


def compare(d, directory, rows, cores=()):
    """Add the material already removed for local depth probes back to the full tally."""
    density, plans = expected(d, directory)
    sections = targets(d)
    need(len(sections) == len(rows), "Missing native material measurements")
    summaries = {}
    missing = []
    matched = 0
    unexpected = []
    for t, r in zip(sections, rows, strict=True):
        k = t["part"]
        need(r.get("id") == k and r.get("status") == "success", "Incomplete native inventory for " + k)
        measurements = Counter()
        for reading in [r, *(core for core in cores if core["part"] == k)]:
            data = reading.get("stats")
            need(
                type(data) is dict
                and set(data) <= set(t["materials"])
                and all(type(v) in (float, int) and math.isfinite(v) and v >= 0 for v in data.values()),
                "Invalid native material measurements for " + k,
            )
            measurements.update(data)
        wanted = plans[k]
        amount = sum(measurements.values())
        need(wanted and amount > 0, "Empty native material inventory for " + k)
        for material in sorted(wanted):
            if measurements[material] > 0:
                matched += 1
            else:
                missing.append([k, material])
        unexpected.extend([k, m] for m in sorted(measurements) if measurements[m] > 0 and m not in wanted)
        summaries[k] = dict(
            grid_cells=wanted,
            studio_cubic_metres=dict(measurements),
            grid_cubic_metres=sum(wanted.values()) / density**3,
            actual_cubic_metres=amount,
        )
    summary = dict(
        parts=len(summaries),
        matched=matched,
        tested=matched + len(missing),
        missing=missing,
        extra=unexpected,
        density=density,
    )
    return dict(
        schema="matterfactory.composition/1",
        design_sha256=digest(encode(d)),
        summary=summary,
        parts=summaries,
        method="CountMaterial on each isolated duplicate. Locations are checked separately with depth samples. Grid boundaries and colours may differ.",
    )


COUNT_ALL = """
assert(h.name=="Factory Copy")
local spec=assert(h:FindScript("MF Recipe")):manifest()
assert(not MFCount)
MFCount={rows={},committed=0}
local function sample(i)
    if not items[i] then MFCount.done=true return end
    local test=items[i]
    local o=assert(h:GetChild(spec.key.." "..(test.part:gsub("_"," "))))
    local p,w=test.centre,test.size
    local at=h:LocalToWorld(Vec3(p[1],p[2],p[3]))
    local row={id=test.part}
    MFCount.rows[i]=row
    Vox:Remove(Box(at,Vec3(w[1],w[2],w[3]))):Force(o)
        :CountMaterial(test.materials)
        :OnError(function(reason) row.reason=tostring(reason) end)
        :OnFinished(function(stats,_,status)
            row.status=status
            row.stats=stats or {}
            MFCount.committed=i
            sample(i+1)
        end):Run()
end
sample(1)
"""


def remeasure(d, directory, recorded):
    """Rebuild the public figures from the saved copy traces, omitting server coordinates."""
    import json

    def trace(file):
        path = directory / "native" / (file + ".json")
        need(
            path.resolve() == path and path.is_file() and path.stat().st_size <= 500_000,
            "Missing or unexpected material trace",
        )
        return json.loads(path.read_bytes())

    raw = trace("removed")
    cores = trace("interiors")
    need(
        raw["targets"] == targets(d) and raw["trace"]["done"] is True,
        "Wrong body inventory or incomplete measurement",
    )
    samples = cores["observed"]
    need(len(samples) == len(cores["targets"]) == cores["matched"], "Missing depth probe")
    for row, t in zip(samples, cores["targets"], strict=True):
        need(
            (row["part"], row["material"]) == (t["part"], t["material"])
            and row["status"] == "success"
            and row["amount"] > 0
            and row["stats"][t["material"]] > 0,
            "Wrong material at a depth probe",
        )
    result = compare(d, directory / "inspection", raw["trace"]["rows"], samples)
    need(
        result == trace("composition") and result["summary"] == recorded and not recorded["missing"],
        "Native material counts changed",
    )
    return result


def inventory(report):
    """Each row carries an occupied cell count and native volume in cubic metres."""
    return [
        [part, m, b["grid_cells"].get(m, 0), b["studio_cubic_metres"].get(m, 0)]
        for part, b in report["parts"].items()
        for m in sorted(set(b["grid_cells"]) | set(b["studio_cubic_metres"]))
        if b["grid_cells"].get(m) or b["studio_cubic_metres"].get(m)
    ]
