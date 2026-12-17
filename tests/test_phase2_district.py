"""Independent checks for the two E04 extensions and their connections."""

from copy import deepcopy
import runpy

import pytest

api = runpy.run_path("phase2/audit_district.py")
folder = api["HERE"] / "results/e04/08"


def evidence(arm):
    return api["village"]["evidence"](folder / arm, "e04", 8)


def test_open_shop_front_does_not_disappear_from_counts():
    load = evidence("vm")
    data = api["buildings"](load("buildings/buildings.json"), load("buildings/structures.csv"), [], True)
    assert data["kite"]["probes"] == dict(roof=(5, 5), side=(4, 4), front=(1, 2))
    hits = api["counters"](load)
    assert hits == {
        "kite-panel": 2,
        "kite-opening": 0,
        "kite-upper": 2,
        "press-panel": 2,
        "press-opening": 1,
        "press-upper": 2,
    }
    assert api["sails"](load) == pytest.approx([38.249, 45.617], abs=0.001)


def test_sails_must_stay_on_axle():
    load = evidence("vm")

    def moved(key):
        row = load(key)
        if key == "buildings/sail-2.csv":
            row[0]["x"] = "55"
        return row

    with pytest.raises(ValueError, match="sail axle"):
        api["sails"](moved)


def test_shifting_plan_and_ray_together_still_rejected():
    load = evidence("vm")
    plan = load("buildings/buildings.json")
    hits = load("buildings/structures.csv")
    plan["queries"][0][1] += 1
    hits[0]["x"] = str(float(hits[0]["x"]) + 1)
    with pytest.raises(ValueError, match="Coordinate mismatch"):
        api["buildings"](plan, hits, [], True)


@pytest.mark.parametrize(
    "key,value,error",
    [
        ("flag_editable", "0", "editable volume"),
        ("kind", "5", "editable volume"),
        ("hit_x", "-33.5", "planned segment"),
        ("distance", "1.3", "planned segment"),
        ("group", "kite-roof", "probe label"),
        ("hit_y", "nan", "Non-finite"),
        ("hit_y", "", "Incomplete miss"),
    ],
)
def test_unrelated_hits_are_rejected(key, value, error):
    load = evidence("vm")
    hits = load("buildings/structures.csv")
    hits[0][key] = value
    with pytest.raises(ValueError, match=error):
        api["buildings"](load("buildings/buildings.json"), hits, [], True)


def test_floor_level_matters():
    site = {"x": 1, "z": 2, "w": 8, "d": 4, "a": 0, "base": 80}
    below = dict(x=1, y=75, z=2)
    assert api["approach"]([below, dict(x=6, y=80, z=2)], site) == 1
    assert api["approach"]([below, dict(x=5, y=80, z=2)], site) == 0


def test_repeated_tap_outside_the_phone_is_rejected():
    steps = deepcopy(evidence("three")("map/touch.json")["steps"])
    next(s for s in steps if s["step"] == "portrait-copper")["args"]["actions"][0]["x"] = 390
    with pytest.raises(ValueError, match="emulated screen"):
        api["maps"](steps)


def test_old_and_new_maps_in_both_orientations():
    positions = api["maps"](evidence("three")("map/touch.json")["steps"])
    assert set(positions) == {"portrait", "landscape"}
    for r in positions.values():
        assert r["copper"] == [False, True, False, False, False]
        assert r["overview"] == [True, True, True, False, False]
        assert r["change_m"] > 5 and r["return_error_m"] < 0.001 and r["reset_error_m"] < 0.05


@pytest.mark.parametrize(
    "arm,names",
    [
        ("vm", {"kite", "mill", "press"}),
        ("three", {"pottery", "weavers", "tea", "observatory"}),
    ],
)
def test_connections_from_original_village(arm, names):
    load = evidence(arm)
    route, floor, heads, groups, _ = api["inspect"](load, arm == "vm")
    assert set(groups) == names
    assert route["largest_sample_gap_m"] < 0.45
    assert all(v["gap"] == 0 for v in groups.values())
    assert floor["observed"] == route["samples"]
    assert floor["no_hit"] == 0
    if arm == "vm":
        assert (floor["within_30cm"], floor["observed"]) == (244, 246)
        assert not heads
        repeated = api["repeat_fair"](load)
        assert {k: v[:2] for k, v in repeated.items()} == {"foot-236": (27, 34), "foot-240": (26, 34)}
        assert all("Vale Pip Coat V4x1" in v[2] for v in repeated.values())
    else:
        assert (floor["within_30cm"], floor["observed"]) == (486, 491)
        assert len(heads) == 10


def test_guest_zero_flag_and_missing_handle_have_distinct_meanings():
    load = evidence("vm")
    sides = api["availability"](load)
    assert sides["guest"]["origin"] == 29
    assert sides["guest"]["nonempty"] == 0
    assert sides["server"]["nonempty"] == 32
    for stage in ("before", "after"):
        assert sides["guest"][stage] == {"no data handle": 32}
        assert sides["server"][stage] == {"true": 32}

    def explicit_false(key):
        rows = load(key)
        if key == "journey/after-guest.csv":
            rows[0].update(data="present", hasAnyVoxels="false")
        return rows

    assert api["availability"](explicit_false)["guest"]["after"] == {"no data handle": 31, "false": 1}


def test_closed_doors_do_not_explain_the_sign():
    load = evidence("three")
    repeat = api["repeat_row"](load)
    assert len(repeat) == 15 and all(v["same_face"] for v in repeat.values())
    assert max(r["difference_m"] for r in repeat.values()) == pytest.approx(0.00054611, abs=1e-8)
    heads = {k: v for k, v in repeat.items() if k.startswith("head-")}
    assert [k for k, v in heads.items() if v["at_crossing"]] == ["head-169"]
    assert sum(v["doors_at_end"] and len(v["open"]) == 1 for v in heads.values()) == 9
    assert sum(v.get("near_support", False) and v["later_support"] for v in repeat.values()) == 5
    assert sum(v.get("later_actor") == "Bramble" for v in repeat.values()) == 3
    tries = api["attempts"](load)
    assert len(tries["sidewalk"]["heads"]) == 1
    assert tries["sidewalk-b"]["stopped"] and tries["sidewalk-b"]["gap"] > 16
    assert not tries["sidewalk-c"]["heads"] and tries["sidewalk-c"]["gap"] < 0.12
    assert tries["sidewalk-c"]["rechecks"]["foot-207"]["near_support"]


@pytest.mark.parametrize(
    "part,error",
    [
        ("camera", "Coordinate mismatch"),
        ("keys", "keyboard replay"),
        ("frame", "wrong frame"),
        ("off", "Off-segment"),
    ],
)
def test_unmatched_replay_is_rejected(part, error):
    load = evidence("three")

    def changed(key):
        rows = load(key)
        if key == "street/route.csv":
            if part == "camera":
                rows[100]["z"] = "0.0"
            if part == "keys":
                rows[100]["held"] = "unrelated"
        if key == "street/intersections.json":
            hit = next(r for r in rows if r["when"] == "near" and r["group"] == "head-169")
            if part == "frame":
                hit["frame"] -= 1
            if part == "off":
                hit["hits"][0]["x"] += 0.5
        return rows

    with pytest.raises(ValueError, match=error):
        api["repeat_row"](changed)
