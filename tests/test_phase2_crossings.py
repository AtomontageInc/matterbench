"""Distinguish a measured crossing from a detour, a gap or a walk underwater."""

import runpy

import pytest

api = runpy.run_path("phase2/audit_crossings.py")
DECK = dict(name="Test", bank_a=[0, 0], bank_b=[2, 2], half_width_m=0.45, foot_y_range_m=[1.8, 2.2])


def route(sequence):
    return [dict(x=x, y=2, z=x, seconds=i / 10, frame=10 + i * 2) for i, x in enumerate(sequence)]


def test_separate_direction_and_inspection_flags():
    path = route([i / 4 for i in [*range(-1, 10), *range(8, -2, -1)]])
    outbound, back = api["passes"](path, DECK, [1, 4, 19], ["head-12", "head-28"])
    assert outbound["from_bank"] == "A" and back["from_bank"] == "B"
    assert outbound["samples"] == back["samples"] == 9
    assert outbound["floor_exceptions"] == [12, 18]
    assert back["floor_exceptions"] == [48]
    assert outbound["head_hits"] == [12]
    assert back["head_hits"] == []
    assert outbound["max_gap_m"] == pytest.approx(2**0.5 / 4)


def test_one_bank_or_position_jump_cannot_establish_a_crossing():
    assert not api["passes"](route([-0.01, 2.01]), DECK)
    assert not api["passes"](route([i / 4 for i in range(1, 9)]), DECK)
    assert not api["passes"](route([0, 0.25, 0.5, 0.75, 1, 1.25, 1.5, 1.75]), DECK)


def test_long_detour_or_lower_route_is_not_a_bridge_walk():
    for key in ["y", "x"]:
        points = route([i / 10 for i in range(21)])
        for i, p in enumerate(points):
            p[key] -= min(i, 20 - i) * 0.08
        assert api["routes"]["walk"](points)["largest_sample_gap_m"] < 0.5
        assert not api["passes"](points, DECK)


def test_repeated_passes_do_not_supply_a_second_bridge():
    points = route([i / 4 for i in [*range(9), *range(7, -1, -1)]])
    floor = {"inspect_indices": []}
    with pytest.raises(ValueError, match="separated"):
        api["assess"](points, [DECK, dict(DECK, name="Other", bank_b=[0, 0], bank_a=[2, 2])], floor, [])
    result = api["assess"](
        points, [DECK, dict(DECK, name="Other", bank_a=[5, 5], bank_b=[7, 7])], floor, []
    )
    assert len(result["Test"]) == 2 and not result["Other"]


def test_rejects_bad_observations_and_unordered_time():
    points = route([0, 0.25, 0.5])
    with pytest.raises(ValueError):
        api["passes"](points, dict(DECK, half_width_m=float("nan")))
    with pytest.raises(ValueError):
        api["passes"](points, dict(DECK, bank_b=[0, 0]))
    points[2]["seconds"] = 0
    with pytest.raises(ValueError, match="Unordered"):
        api["passes"](points, DECK)


def test_surface_plan_distinguishes_endpoints_and_lateral_offsets():
    spec = {"decks": [dict(DECK, beside_m=2)], "channel": [[6, 1, 7]]}
    readings = list(api["probes"](spec))
    assert len(readings) == 24
    assert readings[0] == ("deck-1", (0, 2.62, 0))
    assert readings[12][1] == pytest.approx((2, 2.62, 2))
    assert readings[-1] == ("watercourse", (6, 1, 7))
    with pytest.raises(ValueError, match="inside"):
        list(api["probes"](dict(spec, decks=[dict(DECK, beside_m=0.31)])))


@pytest.mark.parametrize(
    "arm,method,frame_pairs",
    [
        ("vm", "separate simulated actor", [(150, 252), (546, 666)]),
        ("three", "keyboard", [(134, 176), (269, 311)]),
    ],
)
def test_second_pair_crossings_and_river_sample(arm, method, frame_pairs):
    result = api["inspect"](api["HERE"] / "results", 2, arm)
    assert result["method"] == method
    assert result["distinct_with_travel"] == 2
    trips = [trip for visits in result["crossings"].values() for trip in visits]
    assert [(r["start_frame"], r["end_frame"]) for r in trips] == frame_pairs
    assert not any(r["floor_exceptions"] or r["head_hits"] for r in trips)
    channel = result["surfaces"]["watercourse"]
    assert len(channel["heights_m"]) == 30
    if arm == "vm":
        assert channel["objects"].count("Vale River Reach") == 28
        assert channel["objects"].count("Vale Geese") == 2
    else:
        assert channel["heights_m"] == pytest.approx([-0.54] * 30, abs=1e-5)
        assert len(set(channel["objects"])) == 1
