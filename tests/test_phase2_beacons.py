"""Cross-check raw measurements and reject displaced or omitted probes."""

from pathlib import Path
import runpy

import pytest

api = runpy.run_path("phase2/audit_beacons.py")


@pytest.mark.parametrize(
    "arm,eye,clear,hits", [("vm", 1.6, 45, []), ("three", 1.62, 23, [34, 213, 222, 248])]
)
def test_raw_rays_preserve_the_first_lighthouse_observation(arm, eye, clear, hits):
    load = api["A"]["evidence"](Path("phase2/results/l01/01") / arm, "l01")
    probes = load("climb/stairs-support.csv")
    rays = load("climb/stairs-rays.csv")
    assert api["support"](probes, rays, "stairs")["within_30cm"] == clear
    steps = load("climb/positions.csv")
    around = api["A"]["batch"](load, "climb/clearance")
    assert api["clearance"](steps, around, eye) == hits
    with pytest.raises(ValueError, match="Coordinate mismatch"):
        api["clearance"](steps, around, eye + 0.20)
    with pytest.raises(ValueError, match="count"):
        api["clearance"](steps, around[1:], eye)
    with pytest.raises(ValueError, match="Support differs"):
        api["support"]([dict(probes[0], hit_y="903.5"), *probes[1:]], rays, "stairs")
    with pytest.raises(ValueError, match="Wrong ray"):
        api["support"](probes, rays[::-1], "stairs")


def test_balcony_axis_must_agree_with_the_submitted_walk():
    before = dict(leg="approach", x=0, y=0, z=0)
    inside = dict(leg="gallery", x=-3, y=10, z=-4)
    outside = [
        dict(leg="gallery", x=-4 + u, y=10, z=-4 + v) for u, v in [(0, 3), (3, 0), (0, -3), (-3, 0), (0, 3)]
    ]
    all_points = [before, inside, *outside]
    assert api["ring"](all_points, outside, (-4, -4), 2.6)["net_degrees"] == pytest.approx(360)
    with pytest.raises(ValueError, match="end of walk"):
        api["ring"](all_points, outside, (0, 0), 2.6)
    with pytest.raises(ValueError, match="end of walk"):
        api["ring"](all_points, outside[:-1], (-4, -4), 2.6)


def test_l02_stair_support_and_discontinuous_first_walk():
    root = Path("phase2/results/l02/01")
    load = api["A"]["evidence"](root / "three", "l02")
    jumps = api["first_walk"](load)
    assert len(jumps) == 1 and jumps[0][:2] == (253, 254)
    assert jumps[0][2] == pytest.approx(3.2677572)
    result = api["inspect"](load, False, "circuit")
    assert result["levels"]["stairs"]["within_30cm"] == 47
    assert result["treads"]["within_30cm"] == 88
    assert result["balcony"]["net_degrees"] == pytest.approx(361.35077)
    followup = api["verify_layers"](load, "circuit", "circuit-layers")
    assert followup["approach"] == {29: [-5, 0, 5]}
    assert followup["tread"] == [] and followup["foot"] == ["foot-29"]
    assert {k: len(v) for k, v in followup["eyes"].items()} == {"glow": 9, "beam": 2}
    assert api["verify_layers"](load, "climb", "layers")["foot"] == ["foot-29"]
    other = api["inspect"](api["A"]["evidence"](root / "vm", "l02"), True)
    assert other["hits"] == []
    assert other["levels"]["stairs"]["within_30cm"] == 48
    assert other["treads"]["within_30cm"] == 96
    assert other["rotation"]["net_degrees_per_second"] == pytest.approx(31)


def test_l02_layers_keep_misses_and_separate_the_light_from_a_step():
    load = api["A"]["evidence"](Path("phase2/results/l02/01/three"), "l02")
    rows = [r for r in load("circuit-layers/tread.csv") if r["group"] == "tread-74"]
    centers = [load("circuit/centers-support.csv")[73]]
    assert rows[0]["layer"] == "glow"
    assert api["floor_layers"](centers, "tread", rows[:1]) == ["tread-74"]
    assert api["floor_layers"](centers, "tread", rows) == []
    for bad in (rows[1:], [], [dict(rows[0], distance="0")], [dict(rows[0], layer="solid")]):
        with pytest.raises(ValueError):
            api["floor_layers"](centers, "tread", bad)


def test_l03_controller_requires_complete_movement_sections(tmp_path):
    import hashlib
    import json
    from zipfile import ZipFile

    def digest(raw):
        return hashlib.sha256(raw).hexdigest()

    def save(name, value):
        (tmp_path / name).write_text(json.dumps(value))

    init = b"local self={}\n"
    step = b"local function valid(x,z) return true end\nlocal function step() end\n"
    raw = init + b"local function toggle() end\n" + step + b"local function pose() end\n"
    name = "Skerry Walk.lua"
    path = "climb/probes/walker.lua"
    (tmp_path / path).parent.mkdir(parents=True)
    save("source.json", {name: {"sha256": digest(raw), "bytes": len(raw)}})
    info = {
        "step_seconds": 1 / 120,
        "source": name,
        "sha256": digest(raw),
        "slices": [
            {"first_line": 1, "line_count": 1, "sha256": digest(init)},
            {"first_line": 3, "line_count": 2, "sha256": digest(step)},
        ],
    }
    assert api["controller"](tmp_path, info) is False
    archive = tmp_path / "source.zip"
    with ZipFile(archive, "w") as bundle:
        bundle.writestr(name, raw)
    probe = init + step + b"step()\n"
    record = {
        "source_sha256": digest(archive.read_bytes()),
        "review": {"evidence_digest": {path: digest(probe)}},
    }
    save("result.json", record)
    (tmp_path / path).write_bytes(probe)
    assert api["controller"](tmp_path, info) is True
    (tmp_path / path).write_bytes(init)
    with pytest.raises(ValueError, match="archive or controller"):
        api["controller"](tmp_path, info)
    # Even matching a new hash must not let a probe omit the movement function.
    half = step.splitlines(keepends=True)[0]
    info["slices"][1].update(line_count=1, sha256=digest(half))
    (tmp_path / path).write_bytes(init + half)
    record["review"]["evidence_digest"][path] = digest(init + half)
    save("result.json", record)
    with pytest.raises(ValueError, match="two source sections"):
        api["controller"](tmp_path, info)


def test_l03_paths_use_their_own_axis_and_tread_layout():
    root = Path("phase2/results/l03/01")
    vm = api["A"]["evidence"](root / "vm", "l03")
    web = api["A"]["evidence"](root / "three", "l03")
    for loader, is_vm, count, rate, hits in ((vm, True, 80, 27, 0), (web, False, 96, 29.793805, 10)):
        result = api["inspect"](loader, is_vm, slot="l03")
        assert result["levels"]["approach"]["within_30cm"] == 73
        assert result["treads"]["within_30cm"] == count
        assert result["levels"]["stairs"]["within_30cm"] == 48
        assert result["levels"]["gallery"]["within_30cm"] == 64
        assert result["rotation"]["net_degrees_per_second"] == pytest.approx(rate)
        assert len(result["hits"]) == hits
        assert 359 < result["balcony"]["net_degrees"] < 361
    layers = api["verify_layers"](web, "climb", "climb-layers", "l03")
    assert layers["foot"] == ["foot-18", "foot-35"]
    assert layers["approach"] == {18: [-10, -5, 0], 35: [-10, -5, 0]}
    assert {k: len(v) for k, v in layers["eyes"].items()} == {"glow": 8, "beam": 2}
    assert layers["tread"] == []
    centres = vm("treads/centers-support.csv")
    with pytest.raises(ValueError, match="Tread count"):
        api["treads"](True, centres, slot="l02")
    shifted = [dict(p, x=str(float(p["x"]) - 256)) for p in centres]
    with pytest.raises(ValueError):
        api["treads"](True, shifted, slot="l03")


def test_l03_pier_uses_both_scans_and_three_cross_sections():
    load = api["A"]["evidence"](Path("phase2/results/l03/01/vm"), "l03")
    assert api["pier_sections"](load) == {
        (i, side): spans for i, spans in [(384, (-60, 100)), (420, (-40, 45))] for side in (-300, 0, 300)
    }

    def displaced(file):
        rows = load(file)
        if file == "section/offsets-0.csv":
            rows[0]["x"] = "256"
        return rows

    with pytest.raises(ValueError):
        api["pier_sections"](displaced)


def test_l03_guest_eyes_match_the_interactive_walk():
    load = api["A"]["evidence"](Path("phase2/results/l03/01/vm"), "l03")
    ranges = api["stair_views"](load)
    assert len(ranges) == 6
    assert min(ranges.values()) == ranges["desktop-flight-3"] == 0.515

    def changed(file):
        data = load(file)
        if file == "sight/views.csv":
            data[0]["hit_z"] = "0"
        return data

    with pytest.raises(ValueError, match="distance from guest"):
        api["stair_views"](changed)
