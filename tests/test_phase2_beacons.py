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
    assert followup["pier"] == [-5, 0, 5]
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
