"""Import regressions for virtual assets, independent of Studio and the network."""

import json
import shutil
import subprocess

import pytest

from matterfactory import asset_uids as ids
from matterfactory import matterlibrary as cli

ONE, TWO, THREE = (letter * 32 for letter in "abc")


def run_lua(source):
    if not shutil.which("lua"):
        pytest.skip("Lua interpreter unavailable")
    run = subprocess.run(["lua", "-"], input=source, capture_output=True, text=True, timeout=10)
    assert run.returncode == 0, run.stderr


def test_voxels_and_prefabs_follow_renames_and_never_accept_old_location():
    run_lua(
        """
local real,other,prop = string.rep("a",32),string.rep("b",32),string.rep("c",32)
local Kit={parts={{files={real,other}},{files={"@hub"}}}}
local M={source=prop}
local good={id=real,typeStr="VoxelFile",path="Moved/Renamed.am"}
local decoy={id=other,typeStr="VoxelFile",path="Original/Model.am"}
local prefab={id=prop,typeStr="Prefab",name="Renamed",path="Moved/Fort.aePrefab"}
local old={id=other,typeStr="Prefab",path="Original/Fort.aePrefab"}
local listing={decoy,good,prefab}
AE={
 GetAssets=function()return listing end,
 AssetPathInMontage=function()error("path lookup was used")end
}
"""
        + ids.VOXELS
        + ids.PREFAB
        + """
local matches=Kit:resolve()
assert(matches[real]==good and matches[other]==decoy)
assert(M.prefab(M.source)==prefab)
assert(not pcall(M.prefab,old.path))
assert(not pcall(Kit.resolve,Kit,nil,{[real]=decoy,[other]=good}))
assert(not pcall(Kit.resolve,Kit,nil,{[good.path]=good,[other]=decoy}))
assert(not pcall(Kit.resolve,Kit,nil,{[real]={id=real,typeStr="Prefab"},[other]=decoy}))
assert(not pcall(M.prefab,string.rep("0",32)))
listing={decoy,old}
local ok,why=pcall(Kit.resolve,Kit)
assert(not ok and why:find(real,1,true))
assert(not pcall(M.prefab,prop))
listing={decoy,good,prefab}
good.deleted=true
assert(not pcall(Kit.resolve,Kit))
good.deleted=false
local shadow={id=prop,typeStr="Prefab",name="AAA"}
AE.GetAssetSources=function()return {"new","old"}end
AE.GetAssetsFiltered=function(self,src,wildcard,kind)
    assert(wildcard=="*" and kind=="")
    return src=="new" and {prefab} or {shadow,good,decoy}
end
assert(M.prefab(prop)==prefab and Kit:resolve()[real]==good)
prefab.deleted=true
assert(M.prefab(prop)==shadow)
"""
    )


def test_studio_operator_requires_the_correct_attachments_before_placement():
    keys = {role: f"{i:032x}" for i, role in enumerate(ids.WORKSHOP_ROLES, 1)}
    keys["touch"] = ids.TOUCH
    source = ids.workshop_install("MF123456789abc", keys)
    assert "AssetPathInMontage" not in source and "FindScript" not in source and ".name==" not in source
    table = ids.role_table(keys)
    run_lua(
        "local ids="
        + table
        + """
local records={}
for role,uid in pairs(ids) do
    local audio=role=="cue" or role=="click" or role=="mechanism"
    records[#records+1]={id=uid,role=role,name="Moved",typeStr=audio and "AudioFile" or "LuaFile"}
end
local hits,bakes,created={},0,0
function AssetLink(asset) return asset end
local function attach(self,asset)
    hits[asset.role]=asset.id
    return {instance={bake=function()bakes=bakes+1 end,status=function()return "ok" end,
        component={setSerializeVarAsset=function(_,role,a) hits[role]=a.id end}}}
end
AE={GetAssets=function()return records end}
Scene={GetObjectByName=function()return nil end,CreateObject=function()
    created=created+1
    return {AddScript=attach}
end}
Server={SaveSceneAsFileExists=function()return false end}
Vec3=function(...)return {...}end
Quat={identity={}}
local function install()
"""
        + source
        + """
end
local asset=table.remove(records)
records[#records+1]={id=string.rep("b",32),name=asset.name,typeStr=asset.typeStr}
assert(not pcall(install) and created==0)
records[#records+1]=asset
assert(install()=="ok" and bakes==1)
for role,uid in pairs(ids) do assert(hits[role]==uid) end
"""
    )


def package(token, member="Project/sample.lua", value=b"same", settings=""):
    xml = (
        "<atomontage><file>sample.lua</file><name>Test</name><id>"
        + token
        + "</id><type>LuaFile</type>"
        + settings
        + "</atomontage>"
    ).encode()
    return {member: value, member + ".zma": xml}


class Kits:
    def __init__(self, *packages):
        self.packages = packages

    def resolve(self, ref):
        return dict(id=int(ref), sha256="0" * 64)

    def files(self, row):
        files = self.packages[row["id"] - 1]
        meta = {
            "kind": "native",
            "assetUids": ids.inventory(files),
            "entry": "Recipe.lua",
            "install": "Use.lua",
        }
        return {
            **files,
            "recipe.json": json.dumps(meta).encode(),
            "Use.lua": b"-- helper",
            "Recipe.lua": b"-- entry",
            "README.md": b"guide",
        }


def test_planning_collapses_only_equal_uids_and_respects_existing_renamed_assets(tmp_path):
    api = Kits(package(ONE), package(ONE, "Project/renamed.lua"), package(TWO))
    result, files = cli.plan_import(api, ["1", "2", "3"])
    assert result["references"] == 3 and result["unique"] == 2 and result["shared"] == 1
    assert {k for k in files if k.endswith("/sample.lua")} == {
        f"Project/{x}/sample.lua" for x in (ONE, TWO)
    }
    existing = tmp_path / "project"
    cli.materialize(package(ONE, "moved/Renamed.lua") | package(THREE, "sample.lua"), existing)
    old = existing / "moved/Renamed.lua.zma"
    old.write_bytes(old.read_bytes().replace(b"Test", b"Renamed").replace(b"sample.lua", b"Renamed.lua"))
    before = {p: p.read_bytes() for p in existing.rglob("*") if p.is_file()}
    reuse, staged = cli.plan_import(api, ["1", "2", "3"], existing)
    assert reuse["reused"] == 1 and reuse["new"] == 1
    assert reuse["assets"][ONE]["action"] == "reuse" and not any(ONE in k for k in staged)
    assert {p: p.read_bytes() for p in existing.rglob("*") if p.is_file()} == before
    (existing / "moved/Renamed.lua").write_bytes(b"edited")
    conflict, staged = cli.plan_import(api, ["1", "3"], existing)
    assert conflict["conflicts"] == [ONE] and not staged


@pytest.mark.parametrize(
    "other", [package(ONE, value=b"edited"), package(ONE, settings=f"<Settings><id>{TWO}</id></Settings>")]
)
def test_uid_conflicts_stop_staging_including_metadata_only_changes(other):
    result, files = cli.plan_import(Kits(package(ONE), other), ["1", "2"])
    assert result["conflicts"] == [ONE] and files == {}


def test_studio_sidecars_are_declared_stable_and_round_trip():
    source = {"Studies/Script.lua": b"return {}", "Studies/Audio.ogg": b"OggS"}
    meta = {
        "kind": "study",
        "assetUids": {
            ONE: {"member": "Studies/Script.lua", "type": "LuaFile"},
            TWO: {"member": "Studies/Audio.ogg", "type": "AudioFile"},
        },
    }
    source["recipe.json"] = json.dumps(meta).encode()
    with_sidecars = cli.studio_files(source)
    assert len(source) == 3 and len(with_sidecars) == 5
    assert ids.inventory(with_sidecars) == meta["assetUids"]
    assert cli.studio_files(source) == with_sidecars
    del meta["assetUids"][ONE]
    source["recipe.json"] = json.dumps(meta).encode()
    with pytest.raises(ValueError, match="Incomplete"):
        cli.studio_files(source)


@pytest.mark.parametrize("value", ["", "0" * 32, "some/file.lua", "g" * 32, "A" * 32])
def test_invalid_or_missing_uids_are_not_guessed(value):
    with pytest.raises(ValueError, match="UID"):
        ids.inventory(package(value))
    with pytest.raises(ValueError, match="UID"):
        cli.asset_uid(value)
    with pytest.raises(ValueError, match="UID"):
        ids.inventory({"Project/a.lua": b"dummy"})
    with pytest.raises(ValueError, match="UID"):
        ids.inventory(package(ONE) | package(ONE, "Project/other.lua"))


def test_only_top_level_ids_can_own_payloads():
    nested = f"<Vars><id>{ONE}</id></Vars>"
    with pytest.raises(ValueError, match="UID"):
        ids.sidecar(("<atomontage>" + nested + "<type>LuaFile</type></atomontage>").encode())
    raw = package(TWO, settings=nested)["Project/sample.lua.zma"]
    assert cli.metadata(raw)[1:] == ids.sidecar(raw) == (TWO, "LuaFile")
    files = Kits(package(ONE)).files({"id": 1})
    files.update(package(TWO))
    with pytest.raises(ValueError, match="disagrees"):
        cli.studio_files(files)


def test_only_reviewed_object_dependencies_are_selected_and_demos_stay_out(tmp_path):
    from matterfactory.source_revisions import write_inventory

    class Studies:
        project = None
        allow_comments = False

        def __init__(self):
            self.items = {}
            self.files_by_id = {}
            for number in (1, 2):
                roles = {role: f"{number * 10 + k:032x}" for k, role in enumerate(sorted(cli.STUDY_ROLES))}
                roles.update(viewer=ONE, touch=TWO)
                meta = {
                    "kind": "study",
                    "entry": "Studies/recipe.lua",
                    "install": "Place.lua",
                    "settings": {"towers": 4},
                    "allowed": {"towers": {"choices": [2, 4]}},
                    "bounds": {"min": [-2, 0, -2], "max": [2, 4, 2]},
                    "defaultVpm": 32,
                    "assetUids": {},
                    "bindings": roles,
                }
                files = {"Place.lua": b"-- demo", "README.md": b"demo"}
                for role, token in roles.items():
                    if role == "touch":
                        continue
                    audio = role in ids.AUDIO_ROLES
                    loc = "Studies/" + role + (".ogg" if audio else ".lua")
                    files[loc] = str(number).encode()
                    meta["assetUids"][token] = dict(type="AudioFile" if audio else "LuaFile", member=loc)
                files["recipe.json"] = json.dumps(meta).encode()
                item = dict(kind="study", id=number, sha256=str(number) * 64)
                write_inventory(tmp_path, item, files, with_object=True)
                self.items[number] = item
                self.files_by_id[number] = files

        def files(self, item):
            return self.files_by_id[item["id"]]

        def resolve(self, number):
            return self.items[number]

        def relative_url(self, file):
            return tmp_path / file

    api = Studies()
    full, none = cli.plan_import(api, [1, 2])
    assert full["conflicts"] == [ONE] and full["requiresEngine"] == [TWO] and not none
    args = {"recipes": [1, 2], "object_only": True}
    obj = cli.invoke(api, "plan_import", args, tmp_path / "cache")
    assert obj["conflictsCount"] == obj["requiresEngineCount"] == 0
    assert obj["objects"]["2"]["allowed"]["towers"]["choices"] == [2, 4]
    assert obj["new"] == 10
    plan, output = cli.plan_import(api, [1, 2], object_only=True)
    assert len(output) == 21 and not any(k.startswith("Helpers/") for k in output)
    assert ONE not in plan["assets"] and TWO not in plan["assets"]
    assert plan["objects"] == obj["objects"]
    root = cli.materialize(output, tmp_path / "ready")
    again, files = cli.plan_import(api, [1, 2], root / "Project", object_only=True)
    assert again["reused"] == 10 and again["new"] == 0 and set(files) == {"import-plan.json"}
    # A name, matching roles or a study tag alone can never authorize a reduced dependency set.
    del api.items[1]["inventory"]
    with pytest.raises(ValueError, match="No reviewed object"):
        cli.plan_import(api, [1], object_only=True)
    with pytest.raises(ValueError, match="object_only"):
        cli.invoke(api, "plan_import", {"recipes": [1], "object_only": "true"}, tmp_path / "cache")
