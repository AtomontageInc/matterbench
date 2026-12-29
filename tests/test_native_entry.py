"""No inference, no editor creation. Native run entry points and publication boundaries."""

import json
from pathlib import Path
import runpy
import pytest
from matterbench import cli
from matterbench.plan import plan
from matterbench.adapters import native_state, check_native_change, require_voxel_source
from matterbench.budget import Halt
from matterbench.virtual_matter import REVISIONS


@pytest.mark.parametrize("mode", ["run", "compare"])
def test_new_plans_only_use_pinned_virtual_matter(mode):
    p = cli.parser()
    args = [mode, "--task", "signal", "--dry-run"]
    for env in ["threejs", "virtualmatter,threejs", "Firefox", "webgl"]:
        with pytest.raises(SystemExit):
            p.parse_args([*args, "--environment", env])
    with pytest.raises(SystemExit):
        p.parse_args([*args, "--iteration", "78"])
    assert p.parse_args(args).iteration == 80
    for v in (79, 80):
        spec = plan(p.parse_args([*args, "--iteration", str(v)]))
        assert len(spec["jobs"]) == 1
        job = spec["jobs"][0]
        assert job["environment"] == "virtualmatter" and job["engine_revision"] == REVISIONS[v]
        assert job["iteration"] == v and job["track"] == "practical"
        guide = spec["instructions"]["virtualmatter"]
        assert f"release/iteration{v:03}" in guide and "editable native voxels" in guide
        assert "--iteration " + str(v) in spec["command"]
        assert not job["vm_test"]
    assert cli.describe()["environments"] == ["virtualmatter"]


def test_native_cli(tmp_path, capsys):
    p = cli.parser()
    cli.dispatch(p.parse_args(["iterations"]))
    data = json.loads(capsys.readouterr().out)
    assert "Vox:SharpNormals" in data["shared"] and "Shape:Torus" in data["added"]
    cli.dispatch(p.parse_args(["comparisons", "--media"]))
    out = tmp_path / "native"
    cli.dispatch(p.parse_args(["site", "--out", str(out)]))
    assert json.loads((out / "release.json").read_text())["platform"] == "Virtual Matter"
    assert not (out / "play").exists()
    assert (out / "platform/index.html").is_file()
    with pytest.raises(FileExistsError):
        cli.dispatch(p.parse_args(["site", "--out", str(out)]))


def test_worker_catalog_is_independent_of_publication(checkout, monkeypatch, capsys):
    from matterbench import virtual_matter

    assert not (checkout / "node_modules").exists()

    def missing_evidence(*args, **kwargs):
        raise FileNotFoundError("unavailable study")

    monkeypatch.setattr(virtual_matter, "verify", missing_evidence)
    cli.dispatch(cli.parser().parse_args(["validate", "--catalog-only"]))
    assert "No publication evidence checked" in capsys.readouterr().out
    with pytest.raises(FileNotFoundError, match="unavailable study"):
        cli.dispatch(cli.parser().parse_args(["validate"]))


def test_worker_checks_only_lua_without_executing(monkeypatch):
    check = runpy.run_path("scripts/check_worker.py")["check"]
    calls = []

    def parse(source, language, clock, *, parser_only):
        assert language == "lua" and parser_only
        calls.append(source)
        valid = source != "local x ="
        return dict(syntax=valid, compiler="Lua 5.4.4", errors=[] if valid else ["bad syntax"])

    monkeypatch.setitem(check.__globals__, "command", lambda args: "image")
    monkeypatch.setitem(check.__globals__, "isolated_parse", parse)
    result = check()
    files = sorted(Path("scripts/iteration_tools").glob("*.lua"))
    assert all(f.read_text() in calls for f in files) and len(files) == 4
    assert Path("matterbench/guides/native_state.lua").read_text() in calls
    assert sum(not row["syntax"] for row in result["checks"]) == 1
    monkeypatch.setitem(check.__globals__, "isolated_parse", lambda *a, **k: dict(syntax=True, errors=[]))
    with pytest.raises(ValueError, match="broken syntax"):
        check()


def test_mesh_construction_blocked_before_delivery():
    require_voxel_source((Path("matterbench/guides/control.lua")).read_text())
    require_voxel_source("-- Mesh\nlocal p = Polyhedron()\nVox:Add(p):Run()")
    require_voxel_source('local note = "Never add a Mesh component"')
    for bad in (
        'o:AddComponent("Mesh")',
        "o:AddComponent('Mesh')",
        "s:AddVertex(x)",
        "s:AddIndex(0)",
        "o.mesh=m",
        "x:LoadModel(f)",
        "o:AddComponent([=[Mesh]=])",
        "a=PrimitiveTopology.Triangles",
    ):
        with pytest.raises(Halt, match="mesh construction"):
            require_voxel_source(bad)


def test_build_and_starter_helpers_are_scoped():
    def reply(**change):
        row = {
            "version": "79.0.21824",
            "branch": "release/iteration079",
            "revision": REVISIONS[79],
            "meshes": {"a": 1},
            "locked": [],
            "volumes": 0,
        }
        return "MB_NATIVE:" + json.dumps({**row, **change}) + ":MB_END"

    before = native_state(reply(), 79)
    after = native_state(json.dumps(reply(volumes=12)), 79)
    check_native_change(before, after)
    for wrong in ("", "{}", reply(revision="wrong"), reply(branch="Chromium"), reply(meshes={"a": -1})):
        with pytest.raises(Halt):
            native_state(wrong, 79)
    with pytest.raises(Halt):
        native_state(reply(), 80)
    for bad in (reply(meshes={"a": 2}), reply(meshes={"b": 1}), reply(locked={"b": 1})):
        with pytest.raises(Halt):
            check_native_change(before, native_state(bad, 79))
