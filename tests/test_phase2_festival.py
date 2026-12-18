"""Check recorded geometry and motion independently of preference."""

from copy import deepcopy
import runpy

import pytest

api = runpy.run_path("phase2/audit_festival.py")


def load(arm):
    return api["evidence"](api["HERE"] / "results" / "e04" / "10" / arm, "e04", 10)


def replace(source, key, data):
    def altered(name):
        return data if name == key else source(name)

    return altered


def test_cannot_discard_a_passing_dog_or_reuse_a_cast():
    vm = load("vm")
    counts, err = api["crossing"](vm)
    assert sum(counts.values()) == 160 and err < 0.0011
    assert counts["path", "Vale Pilgrim Walk V4x2"] == 71
    assert counts["path", "Vale Pip Coat V4x1"] == 1
    assert counts["dial", "Vale Enamel V4x1"] == 47
    assert counts["dial", "Vale Minutes V4x1"] == 1
    key = "festival/replay.csv"
    rays = vm(key)
    with pytest.raises(ValueError, match="Missing casts"):
        api["crossing"](replace(vm, key, rays[:-1]))
    with pytest.raises(ValueError, match="Repeated"):
        api["crossing"](replace(vm, key, rays[:-1] + [rays[0]]))


def test_measure_both_hand_directions_and_four_ducks():
    vm = load("vm")
    count, spans, angles = api["layers"](vm)
    assert count == 14
    assert set(angles) == {"Hours", "Minutes"}
    assert angles["Hours"] == pytest.approx(2.55, abs=0.01)
    assert angles["Minutes"] == pytest.approx(30.55, abs=0.01)
    assert len(spans) == 6
    assert sum(distance > 4 for distance in spans.values()) == 4
    key = "festival/layers-3.csv"
    still = deepcopy(vm("festival/layers-0.csv")[:6])
    assert api["layers"](replace(vm, key, still))[2] == {"Hours": 0, "Minutes": 0}
    still[0]["nonempty"] = "0"
    with pytest.raises(ValueError, match="occupancy"):
        api["layers"](replace(vm, key, still))


def test_ray_must_remain_inside_segment():
    hit = dict(hit_x="1", hit_y="2", hit_z="4", distance="1")
    assert api["discrepancy"]([1, 2, 3], [0, 0, 2], hit) == 0
    assert api["discrepancy"]([1, 2, 3], [0, 2, 0], hit) > 1
    for invalid in ("nan", "-1", "3"):
        with pytest.raises(ValueError, match="segment"):
            api["discrepancy"]([1, 2, 3], [0, 0, 2], dict(hit, distance=invalid))


roofs = runpy.run_path("phase2/audit_roofs.py")


def initial(arm):
    return api["evidence"](api["HERE"] / "results/e04/01" / arm, "e04", 1)


def test_swallow_geometry_and_effects_follow_the_light():
    three = load("three")
    travel, wings, effects = api["flight"](three)
    assert len(travel) == 5 and min(travel) > 39
    assert len(wings) == 10 and min(wings) > 0.23
    day = [True, True, True, False, False, True]
    for name, count, mask in [
        ("Leaves on the breeze", 81, day),
        ("Fireflies", 90, [not lit for lit in day]),
        ("Hearth smoke", 40, [True] * 6),
    ]:
        assert effects[name] == dict(count=count, visible=mask, changed=count)
    key = "festival/air.json"
    records = deepcopy(three(key))
    with pytest.raises(ValueError, match="cycle"):
        api["flight"](replace(three, key, records[:-1]))
    records[1]["birds"][0]["wings"].pop()
    with pytest.raises(ValueError, match="wing"):
        api["flight"](replace(three, key, records))


def test_both_banners_need_five_distinct_measurements():
    three = load("three")
    hits, error = api["banners"](three)
    assert hits == 10 and error < 1e-10
    key = "festival/banners.csv"
    rays = three(key)
    with pytest.raises(ValueError, match="five"):
        api["banners"](replace(three, key, rays[:-1] + [rays[0]]))


def test_roof_tiles_and_reversed_weaver_ray():
    vm = load("vm")
    first = initial("vm")
    shifts, names, direct, tree, house, residual = roofs["tile_layers"](first, vm)
    assert set(shifts) == {8, 15, 16, 17, 22}
    assert min(shifts.values()) > 0.03 and max(shifts.values()) < 0.078
    assert len(names) == 5 and {v[0] for v in names.values()} == {"Vale Ridge Tiles V4x2"}
    assert (direct, tree, house) == (29, "Vale Orchard V4x4", "Vale Weaver V4x4")
    assert 0.0065 < residual < 0.0066
    key = "interior-check/replay.csv"
    rows = deepcopy(vm(key))
    with pytest.raises(ValueError, match="inconsistent"):
        roofs["tile_layers"](first, replace(vm, key, rows[:-1]))
    for row in rows:
        if row["group"] == "home2-8":
            row["object"] = "Vale Weaver V4x4"
    with pytest.raises(ValueError, match="Unexpected layers"):
        roofs["tile_layers"](first, replace(vm, key, rows))


def test_smoke_changes_the_first_hit_and_leaves_the_house_below():
    first = initial("three")
    last = load("three")
    report = roofs["smoke"](first, last)
    assert set(report["changed"]) == {10, 11, 13}
    assert min(report["changed"].values()) > 4
    assert report["first_smoke_hits"] == {"day": 3, "later": 3, "return": 4}
    assert report["underlying_checks"] == 165 and report["largest_underlying_gap_m"] == 0
    assert all(0.0029 < d < 0.0075 for d in report["replay_gaps_over_1mm"].values())
    assert len(report["replay_gaps_over_1mm"]) == 3
    key = "festival/roofs.json"
    raw = deepcopy(last(key))
    hits = raw["samples"][0]["hits"][10]
    assert hits[0]["name"] == "Hearth smoke"
    hits[:] = [hit for hit in hits if hit["name"] == "Hearth smoke"]
    with pytest.raises(ValueError, match="second surface"):
        roofs["smoke"](first, replace(last, key, raw))
    hits[0]["xyz"][0] += 0.01
    with pytest.raises(ValueError, match="off the original"):
        roofs["smoke"](first, replace(last, key, raw))
