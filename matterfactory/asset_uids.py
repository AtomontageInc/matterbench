"""Generate standalone Lua helpers that bind Virtual Matter assets solely by UID."""

import json
import re
from xml.etree import ElementTree

from .design import HERE, need

# The starter kit and the Cortex Command project both link to this Touch Kit asset.
TOUCH = "50203d36718f394d60095e9cc1a6c256"
RESOLVER = (HERE / "lua/ResolveAssets.lua").read_text()
VOXELS = RESOLVER + (HERE / "lua/ResolveVoxels.lua").read_text()
PREFAB = (
    RESOLVER
    + """function M.prefab(uid)
    assert(uid, "Missing prefab UID")
    return resolveAssets({[uid]="Prefab"})[uid]
end
"""
)


def uid(value):
    need(
        isinstance(value, str) and re.fullmatch("[0-9a-f]{32}", value) and int(value, 16),
        "Missing or invalid Virtual Matter asset UID",
    )
    return value


def sidecar(data):
    """Only direct children identify the owner. Nested IDs identify its dependencies."""
    try:
        root = ElementTree.fromstring(data)
    except ElementTree.ParseError as exc:
        raise ValueError("Invalid asset metadata") from exc
    need(root.tag == "atomontage" and len(root.findall("id")) == 1, "Expected one asset UID")
    kind = root.findtext("type")
    need(len(root.findall("type")) == 1 and bool(kind), "Missing or ambiguous asset type")
    return uid(root.findtext("id")), kind


def inventory(files):
    """Index the reviewed sidecars. A member is only the location of that UID's bytes."""
    records = {}
    for member in sorted(files):
        if not member.endswith(".zma"):
            continue
        data = member.removesuffix(".zma")
        need(data in files, "Missing asset payload for " + member)
        key, kind = sidecar(files[member])
        need(key not in records, "Duplicate asset UID " + key)
        records[key] = {"type": kind, "member": data}
    for member in files:
        if member.startswith("Project/") and not member.endswith(".zma"):
            need(member + ".zma" in files, "Missing asset UID metadata for " + member)
    return records


ROLE_RESOLVER = RESOLVER + (HERE / "lua/ResolveRoles.lua").read_text()
WORKSHOP_ROLES = {
    "recipe": "MF Recipe.lua",
    "build": "MF Build.lua",
    "use": "MF Use.lua",
    "motion": "MF Motion.lua",
    "rig": "MF Rig.lua",
    "sound": "MF Sound.lua",
    "player": "MF Player.lua",
    "cue": "MF cue.ogg",
    "click": "MF click.ogg",
    "mechanism": "MF mechanism.ogg",
}
AUDIO_ROLES = {"cue", "click", "mechanism", "bed", "stop", "handle"}


def role_table(roles):
    fields = []
    for role, key in sorted(roles.items()):
        need(re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]*", role), "Invalid asset role")
        fields.append(f"    {role}={json.dumps(uid(key))},")
    return "{\n" + "\n".join(fields) + "\n}"


def workshop_install(label, roles=None):
    """Until the engine or a publisher assigns IDs, require a caller-supplied receipt."""
    need(re.fullmatch(r"MF[0-9a-f]{12}", label), "Bad workshop label")
    ids = 'assert(MatterFactoryAssetUIDs, "Supply the imported asset UIDs")'
    if roles is not None:
        need(roles.keys() == WORKSHOP_ROLES.keys() | {"touch"}, "Incomplete Workshop UID bindings")
        ids = role_table(roles)
    return (
        (HERE / "lua/Install.lua")
        .read_text()
        .replace("@@KEY@@", label)
        .replace("@@RESOLVER@@", ROLE_RESOLVER)
        .replace("@@UIDS@@", ids)
    )


def study_install(source, roles):
    """Preserve each approved study's demo, terrain checks and bake settings."""
    need(
        roles.keys() == {"recipe", "viewer", "touch", "click", "bed", "handle", "stop"},
        "Incomplete study UID bindings",
    )
    start = source.index("local folder=")
    end = source.index("for _,id in ipairs({label,", start)
    setup = """local ids=@@UIDS@@
local types={recipe="LuaFile", click="AudioFile", bed="AudioFile", handle="AudioFile", stop="AudioFile"}
if demo then types.touch,types.viewer="LuaFile","LuaFile" end
local files=resolveRoles(ids, types)
local function attach(obj,src)
    local component=assert(obj:AddScript(src,true))
    return assert(component.instance,"Script unavailable for UID "..src.id)
end
local name="ML "..key
local script=files.recipe
local sounds={cueClick=files.click, cueBed=files.bed, cueHandle=files.handle, cueStop=files.stop}
local padFile,viewer=files.touch,files.viewer
"""
    return source[:start] + ROLE_RESOLVER + setup.replace("@@UIDS@@", role_table(roles)) + source[end:]


def archived_installer(label):
    """Reconstruct the initial signed-off Git parent. Never execute this operator."""
    return (HERE / "lua/legacy/Install-v1.txt").read_text().replace("@@KEY@@", label)


def bind_source(files, meta, receipt):
    """Issue a revised operator for an approved source kit. Keep all source bytes."""
    records = receipt["assetUids"]
    roles = receipt["bindings"]
    need(
        set(records) == set(roles.values()) - {TOUCH} and roles.get("touch") == TOUCH,
        "Unexpected UID inventory",
    )
    for role, value in roles.items():
        if role == "touch":
            continue
        row = records[uid(value)]
        expected = "AudioFile" if role in AUDIO_ROLES else "LuaFile"
        need(row["type"] == expected and row["member"] in files, "Unbound asset UID " + value)
    need(
        {x["member"] for x in records.values()}
        == {k for k in files if k.startswith(("Montage/", "Studies/"))},
        "Incomplete source UID receipt",
    )
    need(records[roles["recipe"]]["member"] == meta["entry"], "Mismatched recipe UID")
    op = meta["install"]
    if meta["kind"] == "workshop":
        source = workshop_install(meta["assetFolder"].rsplit("/", 1)[-1], roles)
    else:
        need(meta["kind"] == "study", "Unknown operator kind")
        source = study_install(files[op].decode(), roles)
    files[op] = source.encode()
    meta.update(assetUids=records, bindings=roles)
    notes = files["README.md"].decode()
    notes = re.sub(
        r"Import the MatterFactory folder under Montage .*?Check that the asset folder is MatterFactory/MF[a-f0-9]{12}\.",
        "Import the contents of Montage with the supplied .zma sidecars.",
        notes,
    ).replace(
        "Import Studies at the project asset root, retaining its exact name, Lua and Ogg files.",
        "Import Studies at the project asset root with the supplied .zma sidecars.",
    )
    guidance = f"""## Asset UIDs

The website download and `matterlibrary get {meta["id"]}` (1.4 or newer) include the .zma sidecars for Studio. For a raw API ZIP or Git checkout, use `matterlibrary stage {meta["id"]} --out kit-{meta["id"]}` to prepare a fresh import. Keep each sidecar paired with its file when moving or renaming it. Use the IDs under `assetUids` in recipe.json for identity. The starter Touch Controls script uses UID {TOUCH}.

If you imported an older copy without sidecars, Studio may have given it different UIDs. Keep your existing project intact. Bind those IDs explicitly in a local copy of the operator or import the revised kit into an empty test project. Check for conflicting revisions before reusing a shared UID.
"""
    head, rest = notes.split("\n\n", 1)
    files["README.md"] = (head + "\n\n" + guidance + "\n" + rest).encode()
