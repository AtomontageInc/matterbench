"""Exercise trusted controller modules with small Lua test doubles. No engine or audio playback."""

import json
from pathlib import Path
import re
import shutil
import subprocess

from .compiler import literal, source, controller_spec
from .design import HERE, Invalid, check, digest, encode, need

# These reviewed legacy versions have a different spawn point, fewer joint options or
# the first sound mix. Only an exact match to a shipped controller can enter this test.
HISTORICAL = {
    "Use": {
        "8b7ced5f7f5e5e7a6b7290fc3a2ad2ce782ce4eac6a687390c3c544c1d433e27",
        # First four-position controller, used only on three non-index editions.
        "68e62b11f59d0e3b599bd4fab619cd4c39b909b339904aa3eea4dffee9e709e3",
        "27631e83378e212522355ca4446318492bee5c359cc58fa3c2b99fbc8049c04e",
        "e5f9c2dbffac4ab54ddd5d27036313169c85aec396a9a961718a194ec8ef06e9",
    },
    "Motion": {
        "de6a12a235034300b0bc5466e90b511bfb5c29c3744b318b2b237250c2e3d48b",
        "9aa8cb29993b7082b42238834ae2d50fa0949baf8c836c63d1b6b4ada16193e1",
        "b84ce08151e1878b9c0cf857ba331285ed5d5646a1a4ad56f88c4dc87ee252e2",
        "75c146e3e0bceee301fb9f99729ae72a4d9665a92b46f5f0b65725efcec27125",
        "71298c686300108f2db00aaf6037d132ac198d25d0595d7ae7f7d04d78eb09f0",
    },
    "Sound": {
        "d76b441db93ca8b191b3d6198b946f459a0d97199d67bcba561220dfcaffee3a",
        "505d02af62ebcbdc158f4f18eee1f07df3ce4a9c5d2f0708ab295c3530e6d556",
    },
}
DRIVER = HERE / "checks/controls.lua"


def exercise(d, folder: Path, label: str):
    """The recipe module and any imported scripts are never executed."""
    check(d)
    need(re.fullmatch("MF[a-f0-9]{12}", label), "Bad controller label")
    root = folder / "Montage/MatterFactory" / label
    compiled = source(d)
    modules = []
    pins = {}
    for script in ("Use", "Motion", "Rig", "Sound"):
        name = f"MF {script}.lua"
        file = root / name
        need(file.resolve() == file and file.stat().st_size <= 48000, "Invalid controller path")
        code = file.read_bytes()
        sha = digest(code)
        need(
            code == compiled[name].encode()
            or (
                "cart" not in d
                and "sorter" not in d
                and "sight" not in d
                and "alignment" not in d
                and sha in HISTORICAL.get(script, ())
            ),
            "Unrecognised controller version",
        )
        modules.append(f"local function {script.lower()}()\n" + code.decode() + "\nend\n")
        pins[name] = sha
    # Compare data declarations only. Reconstruct the controller inputs from bounded
    # primitives and identifiers. UI text and maker-authored code never enter Lua.
    expected = controller_spec(d)
    expected["key"] = label
    recipe = root / "MF Recipe.lua"
    need(recipe.resolve() == recipe and recipe.stat().st_size < 600000, "Invalid recipe path")
    data = recipe.read_text()
    prefix = "local asset=" + literal(expected).rsplit("\n}", 1)[0] + ","
    start = data.find("local asset=")
    if not data.startswith(prefix, start):
        # Before canonical field ordering the part tables followed design.json.
        prior = dict(controller_spec(d, legacy_order=True), key=label)
        prefix = "local asset=" + literal(prior).rsplit("\n}", 1)[0] + ","
    need(start >= 0 and data.startswith(prefix, start), "Unexpected Lua part data")
    spec = dict(expected, parts=[{k: v for k, v in p.items() if k != "brushes"} for p in d["parts"]])
    if d["mode"] == "ride" and pins["MF Use.lua"] == digest(compiled["MF Use.lua"]):
        from .fit import anchors, parking

        spec["frame"] = dict(fit=anchors(d) if "cart" in d else dict(parking=parking(d)))
    modules.append("local spec=" + literal(spec))
    driver = DRIVER.read_text()
    if "cart" in d:
        driver = driver[: driver.index("local frames,peaks=")]
        driver += (HERE / "checks/cart.lua").read_text()
        driver += "\nlocal a=probeCart(primary,other,true)\n"
        driver += "print(a.timeline.total,a.cart.moved,primary.sound.starts,a.cart.served,a.cart.blocked,a.cart.sounds)\n"
    if "sorter" in d:
        driver = driver[: driver.index("local frames,peaks=")]
        driver += (HERE / "checks/sorter.lua").read_text()
        driver += "\nlocal a=probeSorter(primary,other,true)\n"
        driver += "print(a.timeline.total,a.sorter.moved,primary.sound.starts,#a.sorter.moves,a.sorter.releaseFrames,a.sorter.sounds)\n"
    if "sight" in d:
        driver = driver[: driver.index("local frames,peaks=")]
        driver += (HERE / "checks/sight.lua").read_text()
        driver += "\nlocal a=probeSight(primary,other,true)\n"
        driver += "print(a.timeline.total,a.sight.moved,primary.sound.starts,#a.sight.moves,a.sight.releaseFrames,a.sight.sounds,a.sight.repeats)\n"
    if "alignment" in d:
        from .alignment import exercises

        modules.append("local attempts=" + literal(exercises(d)))
        driver += "\n" + (HERE / "checks/outcomes.lua").read_text()
        driver += "\nlocal outcomes=challengeProof(primary,other,attempts,true)\n"
        driver += "print(outcomes.steps,outcomes.wins,#outcomes.rounds)\n"
    report = {
        "schema": "matterfactory.controls/1",
        "design_sha256": digest(encode(d)),
        "key": label,
        "method_sha256": digest(driver),
        "modules": pins,
        "mode": d["mode"],
    }
    lua = shutil.which("lua")
    if not lua:
        return dict(report, unavailable="Lua interpreter missing")
    program = driver.replace("-- @MODULES@", "\n".join(modules))
    results = subprocess.run(
        [lua, "-E", "-"], input=program, text=True, capture_output=True, env={}, timeout=7, check=False
    )
    if results.returncode:
        # Keep short, reproducible diagnostics without printing local paths.
        explanation = results.stderr.splitlines()[0].split(": ")[-1] if results.stderr else "Lua failure"
        return dict(report, passed=False, reason=explanation[:130])
    frames, moved, sounds, *scores = map(int, results.stdout.split())
    if "cart" in d:
        need(frames == 334 and scores == [1, 80, 2], "Incomplete cart manoeuvres")
        report["cart"] = dict(opened=scores[0], locked=scores[1], signals=scores[2])
    elif "sight" in d:
        from .sight import exercise as survey

        sequence, repeats = survey(expected["sight"]["targets"])
        need(
            frames == len(sequence) * 80 + 147
            and scores == [len(sequence), 144, 3, repeats]
            and repeats > 0,
            "Incomplete sighting exercise",
        )
        report["sight"] = dict(stops=scores[0], release_frames=144, signals=3, repeats=repeats)
    elif "sorter" in d:
        need(
            len(scores) == 3
            and scores[0] == 4 + sum(t["turns"] for t in expected["sorter"]["targets"])
            and scores[1:] == [144, 1],
            "Missing independent dial outcomes",
        )
        report["sorter"] = dict(turns=scores[0], release_frames=scores[1], signals=scores[2])
    elif "alignment" in d:
        need(len(scores) == 3 and scores[0] > 0 and 0 < scores[1] < scores[2], "Missing alignment outcomes")
        report["alignment"] = dict(steps=scores[0], wins=scores[1], attempts=scores[2])
    else:
        need(not scores, "Unexpected control result")
    need(
        frames > 100 and moved == sum(p["drive"][0] != "fixed" for p in d["parts"]) and sounds >= 2,
        "Incomplete Lua observation",
    )
    return dict(report, passed=True, frames=frames, moved=moved, sound_requests=sounds)


def record(d, folder, label):
    dest = folder / "inspection/controls.json"
    try:
        result = exercise(d, folder / "source", label)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        result = {"unavailable": str(exc) if isinstance(exc, Invalid) else type(exc).__name__}
    with dest.open("x") as f:
        json.dump(result, f, indent=2)
    return result
