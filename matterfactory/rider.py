"""Independent reach and pose tests of the trusted, compiled demonstration rider."""

import json
import math
from pathlib import Path
import shutil
import subprocess

from . import compiler
from .design import HERE, check, digest, encode, need
from .fit import anchors
from .stage import stage


def _program(d, test):
    """Assemble only the installed templates with validated numeric poses."""
    check(d)
    need(d["mode"] == "ride", "Rider checks require a rideable design")
    demo = compiler.source(d)
    parts = [{k: v for k, v in p.items() if k != "brushes"} for p in d["parts"]]
    fit = anchors(d)
    spec = dict(parts=parts, mode=d["mode"], seat=d["seat"], frame=dict(fit=fit))
    names = [p["id"] for p in stage() if p["id"] != "yard"]
    program = (HERE / "checks/controls.lua").read_text().split("local function Asset()", 1)[0]
    for name in ("Player", "Motion", "Use"):
        raw = demo["MF " + name + ".lua"]
        program += "\nlocal function " + name.lower() + "()\n" + raw + "\nend\n"
    program += "local spec=" + compiler.literal(spec) + "\nlocal limbs=" + compiler.literal(names) + "\n"
    return program + (HERE / "checks" / test).read_text(), names, fit


def simulate(d):
    """Run only the installed templates. Never execute a script from the incoming design."""
    program, names, fit = _program(d, "rider.lua")
    lua = shutil.which("lua")
    if not lua:
        return {"unavailable": "Lua interpreter missing"}, []
    response = subprocess.run(
        [lua, "-E", "-"], input=program, capture_output=True, text=True, env={}, timeout=9
    )
    need(response.returncode == 0, "Rider pose check failed. " + response.stderr.split("\n")[0][:160])
    lines = response.stdout.splitlines()
    count, hand, sole, lateral, joint = map(float, lines[0].split())
    samples = []
    for row in lines[1:]:
        if row == "sample":
            samples.append({})
        else:
            name, *data = row.split()
            pose = list(map(float, data))
            need(len(pose) == 12 and all(math.isfinite(x) for x in pose), "Invalid limb data")
            samples[-1][name] = pose
    required = set(names) | {p["id"] for p in d["parts"]}
    need(
        count == 433 and len(samples) == 2 and all(set(s) == required for s in samples),
        "Missing rider poses",
    )
    complete = bool(fit.get("hands") and (fit.get("feet") or fit.get("cart")))
    report = dict(
        schema="matterfactory.rider/1",
        design_sha256=digest(encode(d)),
        key=compiler.key(d),
        method_sha256=digest(program),
        anchors=fit,
        frames=int(count),
        hand_height_mm=70,
        passed=complete and max(hand, sole, lateral, joint) < 0.003,
        hand_error_m=hand if "hands" in fit else None,
        sole_error_m=sole if "feet" in fit else None,
        lateral_error_m=lateral if "feet" in fit else None,
        joint_error_m=joint,
        method="Simulated Lua rig, 48 pedal phases at nine steering settings plus a completed mount. Glove centres target 70 mm above the grips. Boot soles target the pedal tops. Separate checks are needed for collisions, native movement and player input.",
    )
    if fit.get("cart"):
        report["method"] = (
            "Standing operator on foot. Simulated Lua gait, 48 walking phases at nine steering settings plus a completed grasp. Glove centres target 70 mm above the bar. No pedal checks apply."
        )
    elif "footrests" in d:
        report["method"] = (
            "Simulated Lua rig through 48 travel positions at nine steering settings plus a completed mount. "
            "Glove centres target 70 mm above the grips. Both boots rest on fixed pads. "
            "Collisions, native movement and player input need separate checks."
        )
    return report, samples


def clearance(d):
    """Test the actual animated limbs against the moving geometry, including the leap."""
    program, names, fit = _program(d, "clearance.lua")
    lua, node = shutil.which("lua"), shutil.which("node")
    if not lua or not node:
        return {"unavailable": "Lua and Node required"}
    result = subprocess.run(
        [lua, "-E", "-"], input=program, capture_output=True, env={}, text=True, timeout=12, check=True
    )
    frames = []
    blocked = []
    for line in result.stdout.splitlines():
        tag, *values = line.split()
        if tag == "@blocked":
            blocked.append(values[0])
        elif tag == "@sample":
            frames.append(([values[0], *map(float, values[1:])], {}))
        else:
            data = list(map(float, values))
            need(frames and len(data) == 12 and all(map(math.isfinite, data)), "Invalid rider matrix")
            frames[-1][1][tag] = data
    expected = set(names) | {p["id"] for p in d["parts"]}
    need(
        len(frames) == 669 - 33 * len(blocked) and all(t.keys() == expected for _, t in frames),
        "Missing rider matrices",
    )
    actor = dict(parts=[p for p in stage() if p["id"] != "yard"])
    hands = fit.get("hands", {}).get("id")
    path = HERE / "web/clearance.js"
    response = subprocess.run(
        [node, "--max-old-space-size=210", str(path)],
        input=encode(dict(d=d, actor=actor, frames=frames, hands=hands)),
        capture_output=True,
        env={},
        text=True,
        timeout=60,
        check=True,
    )
    report = json.loads(response.stdout)
    need(report["frames"] == len(frames) and report["density"] == 128, "Incomplete clearance test")
    suspect = sorted(k for k, v in report["pairs"].items() if v["peak"] >= 2)
    report.update(
        schema="matterfactory.clearance/1",
        design_sha256=digest(encode(d)),
        key=compiler.key(d),
        method_sha256=digest(
            program.encode()
            + encode(actor).encode()
            + b"".join((path.parent / k).read_bytes() for k in ("clearance.js", "pages.js", "volume.js"))
        ),
        blocked=blocked,
        inspect=suspect,
        passed=not suspect
        and not {"start", "remount"}.intersection(blocked)
        and report["bothHands"] == report["rideFrames"] == 432,
        method="Vehicle cell centres mapped into the voxel rider at 128 per metre. Flag samples inside one complete 26-neighbour layer. Grip contact within 73 mm of the glove centre is separate. Exclude blocked approaches. Tests are finite and use the demonstration operator on a flat track.",
    )
    return report


def transformed(cells, pivot, pose, resolution):
    """Resample the oriented voxel cubes at their target centres."""
    x, y, z, xx, xy, xz, yx, yy, yz, zx, zy, zz = pose
    px, py, pz = [v * resolution - 0.5 for v in pivot]
    x, y, z = x * resolution - 0.5, y * resolution - 0.5, z * resolution - 0.5
    for (i, j, k), value in cells.items():
        a, b, c = i - px, j - py, k - pz
        u = x + a * xx + b * yx + c * zx
        v = y + a * xy + b * yy + c * zy
        w = z + a * xz + b * yz + c * zz
        r, s, t = math.floor(u), math.floor(v), math.floor(w)
        for row in (r, r + 1):
            dx = row - u
            for m in (s, s + 1):
                dy = m - v
                for n in (t, t + 1):
                    dz = n - w
                    if (
                        -0.5 <= dx * xx + dy * xy + dz * xz < 0.5
                        and -0.5 <= dx * yx + dy * yy + dz * yz < 0.5
                        and -0.5 <= dx * zx + dy * zy + dz * zz < 0.5
                    ):
                        yield (row, m, n), value[:3]


def mounted(d, sample, *, density=64):
    from .render import raster

    check(d)
    image = {}

    def add(part, cells, prior):
        image.update(transformed(cells, part["pivot"], sample[part["id"]], density))

    raster(d["parts"], density, visit=add)
    prop = set(image)
    contact = {}

    def actor(part, cells, prior):
        piece = dict(transformed(cells, part["pivot"], sample[part["id"]], density))
        contact[part["id"]] = sum(p in prop for p in piece)
        image.update(piece)

    raster([p for p in stage() if p["id"] != "yard"], density, visit=actor)
    return image, contact


def record(d, dest: Path, *, indexed=False):
    from .render import save_drawing, view

    report, poses = simulate(d)
    if poses:
        try:
            result = clearance(d)
        except (ValueError, subprocess.SubprocessError, OSError) as exc:
            result = {"unavailable": type(exc).__name__}
        with (dest / "clearance.json").open("x") as f:
            json.dump(result, f, indent=2)
        if "passed" in result:
            report["clearance"] = dict(
                grip_poses=result["bothHands"],
                frames=result["frames"],
                passed=result["passed"],
                blocked=result["blocked"],
                inspect=len(result["inspect"]),
                pairs=len(result["pairs"]),
                sha256=digest((dest / "clearance.json").read_bytes()),
            )
        report["drawings"] = {}
        for path, pose, angle in zip(("mounted.png", "turn.png"), poses, (19, -43), strict=True):
            image, contact = mounted(d, pose)
            target = dest / path
            save_drawing(view(image, angle, 14, (900, 630)), target, indexed)
            report["drawings"][path] = dict(
                sha256=digest(target.read_bytes()), density=64, shared_cells=contact
            )
            del image
    with (dest / "rider.json").open("x") as f:
        json.dump(report, f, indent=2)
    return report


def track_inputs(*, cart=False):
    """Trace rejects, walking with a turn, boarding, powered turns, cue, brake and remount."""
    inputs = []

    def segment(n, forward=0, turn=0, *, heading=0, brake=False, button="", dt=0.025):
        inputs.extend([dt, forward, turn, heading, brake, button if i == 0 else ""] for i in range(n))

    segment(8, -1, 0.5, heading=-0.81)
    segment(1, button="use")
    segment(1, button="reset")
    segment(23, 1, 0.2, button="use")
    segment(32, 1, -0.72, dt=0.031)
    segment(8, 0.7, 0.5, button="use")
    segment(23, 1, 0.35, button="cue")
    segment(26, 1, -0.6, dt=1 / 30)
    segment(38, brake=True, dt=0.04)
    if cart:
        segment(27, -1, 0.88)
        segment(16, brake=True)
        segment(17, button="cue")
        segment(61, 1, -1, button="cue")
        segment(12, 1, 1)
        segment(68, button="cue")
    segment(2, button="use")
    segment(23, button="use")
    segment(1, button="reset")
    return inputs


def track_reference(d, inputs):
    """Use only the trusted controller templates and locally constructed control steps."""
    lua = shutil.which("lua")
    need(lua and 0 < len(inputs) <= 3000, "Missing Lua or invalid drive step count")
    program, names, fit = _program(d, "preview.lua")
    intro = "spec.rate=" + compiler.literal(d["rate"]) + "\nlocal inputs=" + compiler.literal(inputs)
    script = program.replace("-- @RUN@", intro)
    result = subprocess.run(
        [lua, "-E", "-"], input=script, capture_output=True, env={}, text=True, timeout=25, check=True
    )
    records = []
    fields = 17 if "cart" in d else 14
    expected = {p["id"] for p in d["parts"]} | {"@" + name for name in names} | {"sample"}
    for row in result.stdout.splitlines():
        key, *data = row.split()
        if key == "sample":
            records.append({})
        need(records and key in expected and key not in records[-1], "Unexpected drive observation")
        values = list(map(float, data))
        need(
            len(values) == (fields if key == "sample" else 12) and all(map(math.isfinite, values)),
            "Bad drive numbers",
        )
        records[-1][key] = values
    need(len(records) == len(inputs) and all(set(t) == expected for t in records), "Incomplete drive trace")
    return records, fit


def compare_track(d):
    """Compare every simulated control position and orientation against the local Lua version."""
    node = shutil.which("node")
    need(node, "Node runtime needed for the ride preview comparison")
    inputs = track_inputs(cart="cart" in d)
    records, fit = track_reference(d, inputs)
    samples = [r["sample"] for r in records]
    need(
        [round(s[1]) for s in samples[8:11]] == [0, 0, 1]
        and any(s[7] > 0 for s in samples)
        and samples[-26][1] == 0
        and samples[-2][1] == 1
        and samples[-1][1] == 0,
        "Drive trace did not exercise boarding and remounting",
    )
    if "cart" in d:
        parked = [s for s in samples if s[14] > 0]
        need(
            any(s[7] < 0 for s in samples)
            and len(parked) > 120
            and max(s[14] for s in parked) == 1
            and samples[-2][14] == 0
            and all(s[7] == 0 and s[9] == parked[0][9] for s in parked)
            and samples[-2][16] == 2
            and samples[-1][16] == 0,
            "Missing reverse, parked display or wheel lock evidence",
        )
    check_path = HERE / "web/ride_check.js"
    printed = subprocess.run(
        [node, "--max-old-space-size=96", str(check_path)],
        input=encode(dict(design=dict(d, fit=fit), inputs=inputs, trace=records)),
        capture_output=True,
        text=True,
        env={},
        timeout=20,
        check=True,
    )
    result = json.loads(printed.stdout)
    need(
        result["frames"] == len(inputs)
        and result["poses"] == len(inputs) * (len(records[0]) - 1)
        and result["peak"] < 0.000001,
        "Ride preview differs from Lua " + str(result["worst"]) + " by " + str(result["peak"]),
    )
    return result
