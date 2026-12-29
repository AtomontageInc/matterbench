"""Compile validated brush and motion data into readable, closed Lua bundles."""

from pathlib import Path
import shutil
import subprocess
import json
import zipfile

from .design import HERE, TEXTURED, check, summary, encode, digest, need
from .render import proof
from .stage import stage
from .frames import framing
from .sfx import sounds, palette
from . import alignment, sorter, cart, sight
from .asset_uids import archived_installer, workshop_install

SCRIPTS = ("MF Recipe", "MF Build", "MF Use", "MF Motion", "MF Rig", "MF Sound", "MF Player")


def literal(x, indent=0):
    """No executable fragments, including metadata strings, ever come from a maker."""
    if type(x) is str:
        # This compiler exposes only programmatic ASCII identifiers in the runtime table.
        need(x.isascii() and x.isprintable(), "Invalid runtime literal")
        return json.dumps(x)
    if type(x) in (float, int, bool):
        return json.dumps(x, allow_nan=False)
    if type(x) is list and all(not isinstance(v, (dict, list)) for v in x):
        return "{" + ", ".join(literal(v) for v in x) + "}"
    if type(x) is dict:
        entries = (k + " = " + literal(v, indent + 1) for k, v in x.items())
    else:
        entries = (literal(v, indent + 1) for v in x)
    block = "\n" + "    " * (indent + 1)
    return "{" + block + ("," + block).join(entries) + "\n" + "    " * indent + "}"


def key_suffix(d, frame):
    """Non-design part of the compilation key, including the computed camera."""
    # The host label identifies the baked controller layout. Changing only the
    # one-shot operator must leave existing scene labels and archive keys intact.
    runtime = digest(archived_installer("@@KEY@@"))
    runtime += "".join(digest(p.read_bytes()) for p in sorted((HERE / "lua").glob("MF *.lua")))
    runtime += alignment.revision(d) + sorter.revision(d) + cart.revision(d) + sight.revision(d)
    audio = digest((HERE / "sfx.py").read_bytes())
    return runtime + audio + encode(stage()) + encode(frame)


def key(d):
    return "MF" + digest(encode(d) + key_suffix(d, framing(d)))[:12]


def controller_spec(d, *, legacy_order=False):
    spec = {k: d[k] for k in ("schema", "mode", "cue", "rate", "seat", "parts")}
    if "placement_scale" in d:
        spec["placementScale"] = d["placement_scale"]
    # Preserve the sequence of parts and brushes. JSON object field order
    # carries no geometry, so imports and workshop draws must agree on it.
    if not legacy_order:
        spec["parts"] = [dict(sorted(p.items())) for p in d["parts"]]
    if "cart" in d:
        spec["cart"] = d["cart"]
    if "alignment" in d:
        spec["alignment"] = alignment.rules(d)
    if "sorter" in d:
        spec["sorter"] = sorter.rules(d)
    if "sight" in d:
        spec["sight"] = sight.rules(d)
    return spec


# Version 1 of MF Build writes all parts on one grid. The separate detail
# study builder can also choose independent densities before each volume.
RESOLUTION_GUIDE = """-- Suggested resolution at recipe size: 128 voxels per metre for all parts.
-- This guide describes the MF Build grid. Scaling the finished prefab
-- changes the installed size and inversely changes its voxel density.
function self:resolution()
    local base=128
    local info={defaultVpm=base,parts={},installedVpm=base/(asset.placementScale or 1)}
    for i,p in ipairs(asset.parts) do
        info.parts[i]={id=p.id,suggestedVpm=base,vpm=base}
    end
    return info
end
"""


def recipe_script(spec, label, frame, *, guide=True):
    spec = dict(spec, key=label, frame=frame)
    contents = "-- Rest-space coordinates are metres. +Y up, +X forward, +Z right.\nlocal self={}\n"
    contents += "local asset=" + literal(spec) + "\nlocal test=" + literal(stage()) + "\n"
    if guide:
        contents += RESOLUTION_GUIDE
    contents += """
function self:manifest() return asset end
function self:stage() return test end
function self:construct(baker,demo)
    for _,p in ipairs(asset.parts) do baker:startPart(p) end
    if demo then
        for _,p in ipairs(test) do baker:startPart(p) end
    end
end
return self
"""
    return contents


def source(d, *, legacy_order=False):
    check(d)
    spec = controller_spec(d, legacy_order=legacy_order)
    label = key(d)
    out = {"MF Recipe.lua": recipe_script(spec, label, framing(d))}
    out["Install.lua"] = workshop_install(label)
    for s in SCRIPTS[1:]:
        name = s + ".lua"
        raw = (HERE / "lua" / name).read_text()
        if "alignment" in d:
            raw = alignment.extend(name, raw)
        if "sorter" in d:
            raw = sorter.extend(name, raw)
        if "sight" in d:
            raw = sight.extend(name, raw)
        if "cart" in d:
            raw = cart.extend(name, raw)
        out[name] = (
            raw.replace("@@RIDE@@", str(d["mode"] == "ride").lower())
            .replace(
                "@@USE@@", {"latch": "Open", "spring": "Hold", "index": "Next"}.get(d["mode"], "Switch")
            )
            .replace("@@CUE@@", d["cue"].title())
            .replace("@@KEY@@", label)
        )
    return out


def script_folder(folder, d):
    return folder / "Montage" / "MatterFactory" / key(d)


def compile_bundle(d, folder, draw=True, *, indexed=False):
    """A fresh source package. Baked artifacts and runtime checks are subsequent evidence."""
    check(d)
    folder = Path(folder)
    folder.mkdir(mode=0o700, parents=True, exist_ok=False)
    path = script_folder(folder, d)
    path.mkdir(parents=True)
    (folder / "design.json").write_text(json.dumps(d, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    scripts = source(d)
    parser = shutil.which("luac")
    for name, src in scripts.items():
        dest = (folder if name == "Install.lua" else path) / name
        dest.write_text(src)
        if parser:
            subprocess.run([parser, "-p", str(dest)], check=True, timeout=8, capture_output=True)
    info = summary(d)
    minerals = {b[1] for p in d["parts"] for b in p["brushes"]} & TEXTURED
    if minerals:
        info["caveat"] = (
            "Studio supplies the surface texture for "
            + ", ".join(sorted(minerals))
            + ". The drawings use representative solid colours."
        )
    sounds(d, path, int(info["design_sha256"][:6], 16))
    info.update(key=key(d), syntax="checked" if parser else "unavailable", audio=palette(d))
    guide = (HERE / "briefs/Use.md").read_text().replace("@@KEY@@", info["key"])
    if "placement_scale" in d:
        guide = (
            "## Building placement\n\n"
            f"This recipe bakes at 1:{d['placement_scale']:g}. After baking, set the prefab root's "
            "uniform scale to the value of `recipe:manifest().placementScale` once. Child pivots and "
            "travel are already in the root frame. Supply interaction coordinates in that frame. "
            "The workbench's inspection stage shows the reduced building.\n\n" + guide
        )
    if "cart" in d:
        guide = "".join(
            line
            for line in guide.splitlines(keepends=True)
            if not line.startswith(("- For a ride,", "- E or left click"))
        )
        guide = guide.replace(
            "J or the sound button plays the cue.",
            "J or Display opens and closes the display on a parked cart.",
        ).replace(
            "## Try it",
            "## Try it\n\nApproach the rear handle. Press E or Push to grip or release it. Walk to steer the cart. Move backward to reverse. Hold Space or Brake to stop. Close the display to unlock the wheels. The `use` command takes the bar and `cue` operates the parked display. `mounted` means the operator is holding the grips. The `seat` coordinate gives the standing hip position.",
        )
    if "alignment" in d:
        guide += "\n## Score the challenge\n\n"
        guide += "The rig compares all marker centres with their targets once the mechanism is stationary. "
        guide += "Read `s.verdict` for a match (1), a miss (−1), or a pending result (0). "
        guide += "The server tracks `s.attempts` and `s.wins` on each copy. A match also plays its cue. Reset clears the score.\n"
    if "sorter" in d:
        guide = guide.replace(
            "J or the sound button plays the cue.",
            "J or Dial selects a wheel. Solving the puzzle plays its cue.",
        )
        guide = guide.replace(
            "## Try it",
            "## Try it\n\n"
            + "Select a wheel with Dial or J. Use Turn or E to advance that wheel. Once the three arrows point up, watch the release and press Reset to try again.\n\nA use press turns the selected wheel, a cue press selects another wheel. Both are ignored during a turn. The server reports the selected wheel in s.selected, the upright count in s.aligned and the release in s.won and s.grant.",
        )
    elif "sight" in d:
        guide = guide.replace(
            "J or the sound button plays the cue.",
            "J or Tilt raises or lowers the barrel. Each new star plays the cue.",
        )
        guide = guide.replace(
            "## Try it",
            "## Try it\n\n"
            "E or Pan advances by 24 degrees and reverses at the ends. J or Tilt steps by 18 degrees between level and 36 degrees. Wait for each move to finish. Use View or O to look down the telescope, then cycle back outside. Log all three stars in any order to trigger the mechanism. Reset starts a fresh survey.\n\n"
            "Use the commands use and cue for the two axes. The server reports signed s.az and s.el fractions of the maximum angles, the bit mask in s.stars, the total in s.found and the solved stroke in s.grant.",
        )
    elif d["mode"] == "index":
        guide = guide.replace(
            "## Try it",
            "## Try it\n\nEach tap of Next or E advances the selector one station. It locks into place after a quarter turn. Release before advancing again. Four steps return to the first position. Reset also takes you directly home.",
        )
    (folder / "Use.md").write_text(guide)
    if draw:
        info["drawing_cells"] = proof(d, folder, indexed=True) if indexed else proof(d, folder)
        if indexed:
            info["drawing_encoding"] = "bounded-palette-v1"
    info["files"] = hashes(folder)
    (folder / "manifest.json").write_text(json.dumps(info, indent=2) + "\n")
    return info


def hashes(folder):
    return {
        p.relative_to(folder).as_posix(): digest(p.read_bytes())
        for p in sorted(folder.rglob("*"))
        if p.is_file()
    }


def verify_source(folder, d):
    """Use known templates, never a modified executable alongside a valid recipe."""
    path = script_folder(folder, d)
    for name, body in source(d).items():
        target = (folder if name == "Install.lua" else path) / name
        need(
            not target.is_symlink() and target.is_file() and target.stat().st_size <= 600_000,
            "Changed Lua source. Recompile.",
        )
        contents = target.read_bytes()
        if name == "Install.lua" and contents == archived_installer(key(d)).encode():
            # A historical source archive can still be checked. Studio always
            # generates a fresh UID-bound installer from trusted code.
            continue
        if contents != body.encode() and name == "MF Recipe.lua":
            # Accept exact earlier templates in canonical or design.json order.
            # Rebuild trusted bytes. Never strip or execute untrusted script text.
            variants = (
                recipe_script(controller_spec(d, legacy_order=legacy), key(d), framing(d), guide=guide)
                for legacy, guide in ((False, False), (True, True), (True, False))
            )
            need(
                any(contents == variant.encode() for variant in variants), "Changed Lua source. Recompile."
            )
            continue
        need(contents == body.encode(), "Changed Lua source. Recompile.")
    return path


def pack(folder, d, dest):
    """Include just the known source, artwork and samples. Never include a creator log."""
    path = verify_source(folder, d)
    names = {f"MF {slot}.ogg" for slot in ("cue", "click", "mechanism")} | {s + ".lua" for s in SCRIPTS}
    files = [path / name for name in sorted(names)]
    files += [
        folder / name
        for name in ("Install.lua", "design.json", "manifest.json", "proof.png", "reverse.png", "Use.md")
    ]
    manifest = json.loads((folder / "manifest.json").read_text())
    need(manifest["design_sha256"] == digest(encode(d)), "Unexpected design digest")
    with zipfile.ZipFile(dest, "x") as z:
        for file in files:
            need(file.resolve() == file.absolute() and file.is_file(), "Unexpected link in source archive")
            data = file.read_bytes()
            name = file.relative_to(folder).as_posix()
            if name != "manifest.json":
                need(digest(data) == manifest["files"][name], "Edited package member")
            z.writestr(zipfile.ZipInfo(name), data, compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(dest) as z:
        need(z.testzip() is None, "Corrupt source archive")
