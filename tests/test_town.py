"""Regression coverage for the authored Town Works library. Never creates a real editor."""

from base64 import b64decode
from copy import deepcopy
from dataclasses import replace
import json
import re
import shutil
import sqlite3
from zipfile import ZipFile

import pytest

from matterfactory import cli, compiler, controls, town
from matterfactory.design import LIMIT, SCHEMA, SITE, Invalid, check, decode, digest, encode, summary
from matterfactory.library import Library
from matterfactory.routes import measure
from matterfactory.town_editor import LABELS, template


def test_catalog_is_complete_without_inference(tmp_path):
    path = tmp_path / "local.sqlite3"
    assert town.write_catalog(path) == dict(database=str(path), patterns=32, layouts=399)
    with sqlite3.connect(path.as_uri() + "?mode=ro", uri=True) as db:
        assert db.execute("PRAGMA user_version").fetchone() == (1,)
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
        assert db.execute("SELECT COUNT(DISTINCT family) FROM patterns").fetchone() == (7,)
        assert db.execute("SELECT COUNT(*) FROM layouts WHERE towers IS NOT NULL").fetchone() == (240,)
        assert db.execute("SELECT COUNT(*) FROM layouts WHERE rooms IS NOT NULL").fetchone() == (132,)
        for text, sha in db.execute("SELECT recipe,sha256 FROM layouts"):
            assert digest(text) == sha
            d = check(decode(text))
            assert encode(d) == text
        q = "SELECT recipe FROM layouts WHERE pattern=? AND width=? AND depth=? AND towers=?"
        (raw,) = db.execute(q, ("fort-tribal", 16, 18, 0)).fetchone()
        assert json.loads(raw) == town.make("fort-tribal", width=16, towers=0).recipe
    plans = town.search(catalog=path)
    assert plans == [town.make(key) for key in town.PATTERNS]
    for plan in plans:
        assert town.search(plan.recipe["name"], catalog=path)[0] == plan
    with pytest.raises(FileExistsError):
        town.write_catalog(path)


def test_search_dimensions_preserve_common_jeep_name():
    assert [r.key for r in town.search("Trail 4x4")] == ["jeep"]
    assert not town.search("4x4 fort")
    assert [r.key for r in town.search("4 x 4 jeep")] == ["jeep"]
    assert town.search("7 room cottage")[0].settings["floors"] == 3
    assert not town.search("7 room 1 floor cottage")


def test_database_looks_up_checks_and_adapts_layouts(tmp_path, monkeypatch):
    dest = tmp_path / "source.sqlite3"
    monkeypatch.setattr(
        town, "PATTERNS", {k: town.PATTERNS[k] for k in ("fort-colonial", "garden", "company")}
    )
    town.write_catalog(dest)
    queries = ["3 guards", "2 floor garden", "16x18 colonial fort with no towers", "7 room house"]
    expected = [town.search(q) for q in queries]
    tinted = town.search("blue colonial fort with two towers")
    assert town.search("blue colonial fort with two towers", catalog=dest) == tinted
    with pytest.raises(Invalid):
        town.search("fort", catalog=tmp_path / "missing.sqlite3")
    assert not (tmp_path / "missing.sqlite3").exists()
    monkeypatch.setattr(town, "make", lambda *_a, **_kw: pytest.fail("rebuilt a cached layout"))
    for q, plans in zip(queries, expected, strict=True):
        assert plans and town.search(q, catalog=dest) == plans
    with sqlite3.connect(dest) as db:
        db.execute("UPDATE layouts SET recipe='{}' WHERE pattern='company' AND count=3")
    with pytest.raises(Invalid, match="digest"):
        town.search("3 guards", catalog=dest)


@pytest.mark.parametrize("key", list(LABELS))
def test_offline_color_templates_match_compiler(key):
    plan = town.make(key)
    row = template(plan)
    for hex_code in (None, "0066ee", "ff0000", "efcd8e"):
        original = town.make(key, color=hex_code)
        d = original.recipe
        palette = []
        for base, data in row["swatches"]:
            values = b64decode(data)
            assert len(values) == 256
            palette.append(
                base if hex_code is None else bytes(values[x] for x in bytes.fromhex(hex_code)).hex()
            )

        def paint(s):
            return re.sub("@([0-9]+)@", lambda m: palette[int(m.group(1))], s)

        assert paint(row["recipe"]) == encode(d)
        uid = "MF" + digest(encode(d) + row["suffix"])[:12]
        assert uid == compiler.key(d)
        assert paint(row["lua"]).replace("@@KEY@@", uid) == compiler.source(d)["MF Recipe.lua"]


def test_source_export_keeps_verified_files_only(tmp_path, monkeypatch):
    dest = tmp_path / "kits.zip"
    plans = [town.make("fort-colonial", towers=2, color="blue"), town.make("scooter")]

    def samples(_, folder, seed):
        for sample in ("cue", "click", "mechanism"):
            (folder / f"MF {sample}.ogg").write_bytes(b"fixture")

    monkeypatch.setattr(compiler, "sounds", samples)
    monkeypatch.setattr(controls, "exercise", lambda *_: {"unavailable": "fixture"})
    output = town.sources(dest, plans)
    assert output["sha256"] == digest(dest.read_bytes())
    assert output["controllers"] == 0 and output["designs"] == 2
    with ZipFile(dest) as z:
        rows = json.loads(z.read("designs.json"))
        for plan, row in zip(plans, rows, strict=True):
            root = plan.key + "/"
            manifest = json.loads(z.read(root + "manifest.json"))
            assert row["id"] == plan.key and not row["controls"]
            assert row["sha256"] == digest(encode(plan.recipe)) == manifest["design_sha256"]
            assert json.loads(z.read(root + "design.json")) == plan.recipe
            for name, sha in manifest["files"].items():
                assert digest(z.read(root + name)) == sha
        assert all(not name.endswith((".png", ".log")) for name in z.namelist())
    with pytest.raises(Invalid):
        town.sources(dest, plans)
    assert digest(dest.read_bytes()) == output["sha256"]


def test_incomplete_exports_are_never_given_the_final_filename(tmp_path, monkeypatch):
    def broken(*args, **kwargs):
        raise ValueError("interrupted")

    monkeypatch.setattr(compiler, "compile_bundle", broken)
    monkeypatch.setattr(town, "layouts", broken)
    with pytest.raises(ValueError, match="interrupted"):
        town.sources(tmp_path / "kits.zip", [town.make("scooter")])
    with pytest.raises(ValueError, match="interrupted"):
        town.write_catalog(tmp_path / "catalog.sqlite3")
    assert not list(tmp_path.iterdir())


def test_multiple_materials_and_real_tower_rooms():
    plans = town.search("a red fort with three towers")
    assert len(plans) == 4
    assert len({p.recipe["name"] for p in plans}) == 4
    assert {p.settings["style"] for p in plans} == {"tribal", "colonial", "medieval", "adobe"}
    for p in plans:
        assert p.settings["color"] == "b64036"
        assert p.settings["towers"] == 3
        assert p.scale == 8
        slots = {q["id"]: q for q in p.recipe["parts"]}
        assert all(f"tower_{i}" in p.anchors and f"upper_{i}" in p.anchors for i in range(1, 4))
        assert not any(n.endswith("_4") for n in p.anchors)
        assert len({b[1] for part in slots.values() for b in part["brushes"]}) >= 5
        assert any(b[1] == "cut" for part in slots.values() for b in part["brushes"])
        assert any(part["drive"][0] in ("swing", "slide") for part in slots.values())
        assert len([n for n in slots if n.startswith("tower_")]) == 3


def test_invalid_layouts_and_parameters_fail_closed():
    for key, args in [
        ("fort-medieval", dict(towers=True)),
        ("fort-colonial", dict(width=1)),
        ("fort-tribal", dict(towers=5)),
        ("fort-adobe", dict(depth=19)),
        ("cottage", dict(floors=0)),
        ("cottage", dict(floors=3, rooms=2)),
        ("garden", dict(width=8, rooms=3)),
        ("bakery", dict(depth=6)),
        ("tank", dict(color="not a color")),
        ("armory", dict(color="")),
        ("company", dict(count=6)),
        ("scooter", dict(towers=2)),
        ("wizard", dict(unknown="not a parameter")),
        ("unknown", {}),
    ]:
        with pytest.raises(ValueError):
            town.make(key, **args)
    assert town.make("garden", width=8).settings["rooms"] == 2
    assert town.make("apartments", floors=2, width=10, rooms=5).settings["rooms"] == 5
    assert not town.search("fort with six towers")
    with pytest.raises(Invalid):
        town.search("blue fort with 3 towers and 4 towers")


def test_search_and_cli_are_read_only_by_default(tmp_path, capsys):
    dest = tmp_path / "fort.json"
    home = tmp_path / "unneeded"
    args = [
        "--home",
        str(home),
        "town",
        "--search",
        "blue colonial fort with two towers",
        "--out",
        str(dest),
    ]
    assert cli.main(args) == 0
    assert json.loads(capsys.readouterr().out)["id"] == "fort-colonial"
    expected = town.make("fort-colonial", towers=2, color="3869ac")
    assert json.loads(dest.read_bytes()) == expected.recipe
    assert cli.main(args) == 2
    assert not home.exists()
    assert town.search("green 16×18 medieval fort with no towers")[0].settings["towers"] == 0
    assert town.search("3 guards")[0].settings["count"] == 3
    assert len(town.search("pets")) == 2
    assert cli.main(["--home", str(home), "town", "--search", "fort", "--add"]) == 2
    assert not home.exists()


def test_site_contract_is_bounded_and_versioned():
    d = town.make("fort-medieval").recipe
    original = town.make("target").recipe
    assert d["schema"] == SITE and original["schema"] == SCHEMA
    assert summary(d)["operations"] > LIMIT
    assert "placementScale" not in compiler.controller_spec(original)
    assert compiler.controller_spec(d)["placementScale"] == 8
    for v in (1, 11, True, 0.5, float("nan"), "8"):
        with pytest.raises(Invalid):
            check(dict(d, placement_scale=v))
    with pytest.raises(Invalid):
        check(dict(d, mode="ride"))
    with pytest.raises(Invalid):
        check(dict(d, footrests=["court", 1, 2]))
    plain = dict(d, schema=SCHEMA)
    plain.pop("placement_scale")
    with pytest.raises(Invalid, match="384"):
        check(plain)
    with pytest.raises(Invalid):
        check(dict(original, placement_scale=8))
    crowded = deepcopy(d)
    moving = next(p for p in crowded["parts"] if p["drive"][0] != "fixed")
    moving["brushes"] = [moving["brushes"][0]] * 129
    with pytest.raises(Invalid, match="moving site"):
        check(crowded)


def test_town_batch_does_not_consume_or_enqueue_unrelated_work(tmp_path, monkeypatch):
    folder = tmp_path / "library"
    lib = Library(folder)
    earlier = lib.enqueue(author="codex", brief="Unrelated private work")
    monkeypatch.setattr(town.shutil, "disk_usage", lambda _: shutil._ntuple_diskusage(20, 19, 1))
    with pytest.raises(Invalid, match="Low disk"):
        town.add(lib, [town.make("grove")])
    assert [r["id"] for r in lib.listing()] == [earlier]
    assert lib.get(earlier)["status"] == "queued"


@pytest.mark.skipif(not shutil.which("node"), reason="Node is needed for lattice walking tests")
@pytest.mark.parametrize(
    "key", ["fort-medieval", "fort-colonial", "fort-tribal", "fort-adobe", "apartments", "bakery"]
)
def test_open_and_closed_access(key):
    p = town.make(key)
    r = measure(p)
    assert r["passed"] and r["body_m"] >= 1.76
    assert not r["missing_when_open"] and not r["accessible_when_shut"]
    assert r["width_m"] >= 0.46
    assert r["metres_per_voxel"] == p.scale / 128
    assert r["design_sha256"] == digest(encode(p.recipe))


@pytest.mark.skipif(not shutil.which("node"), reason="Node is needed for lattice walking tests")
def test_moving_a_decorative_part_does_not_prove_a_gate_opens():
    p = town.make("fort-medieval")
    broken = deepcopy(p.recipe)
    gate = next(q for q in broken["parts"] if q["id"] == "portcullis")
    gate["drive"] = ["slide", "y", 0.011]
    r = measure(replace(p, recipe=broken))
    assert not r["passed"] and "courtyard" in r["missing_when_open"]


@pytest.mark.skipif(not shutil.which("lua") or not shutil.which("node"), reason="Lua and Node required")
def test_scooter_rider_and_saddle_clearance():
    from matterfactory.rider import clearance

    r = clearance(town.make("scooter").recipe)
    assert r["frames"] == 669 and r["passed"] and not r["blocked"]
    assert r["bothHands"] == 432 and not r["inspect"]
