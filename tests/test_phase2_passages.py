"""Exercise underground journeys, competing explanations and unavailable observations."""

import math
import runpy

import pytest

api = runpy.run_path("phase2/audit_passages.py")
SITES = [dict(name=label, x=i * 8, z=0, w=4, d=6, a=0, base=0) for i, label in enumerate("ABC")]


def trace(level=-3):
    return [
        dict(frame=i, x=i / 2, y=max(level, -0.75 * min(i % 16, 16 - i % 16) / 2), z=0) for i in range(33)
    ]


def test_two_walks_with_an_intermediate_room():
    path = trace()
    checks = api["journeys"](path, SITES, 1.63)
    assert checks["rooms_in_order"] == ["A", "B", "C"]
    assert not checks["split_before_frames"]
    first, second = checks["journeys"]
    assert first["origin"] == "A" and first["destination"] == "B"
    assert second["origin"] == "B" and second["destination"] == "C"
    assert first["end"] < second["start"]
    assert first["max_depth_m"] == second["max_depth_m"] == 3
    assert first["longest_below_m"] == second["longest_below_m"] == 3


def test_shallow_cuts_and_surface_routes_are_visible_separately():
    for path in [trace(-1.5), trace(0)]:
        result = api["journeys"](path, SITES, 1.63)
        assert len(result["journeys"]) == 2
        assert all(r["total_below_m"] == 0 for r in result["journeys"])
        assert list(api["overhead"](path, 0, 1.63)) == []


def test_skipped_positions_do_not_join_entrances():
    path = trace()
    result = api["journeys"](path[:5] + path[9:], SITES, 1.63)
    assert result["split_before_frames"] == [9]
    assert len(result["journeys"]) == 1
    assert result["journeys"][0]["origin"] == "B"


def test_interior_and_entry_differ_for_rotated_houses():
    sites = [dict(SITES[0], a=math.pi / 2)]
    assert api["room"]((2.3, 0.32, 0), sites) == "A"
    assert api["room"]((0, 0.32, 2.3), sites) is None
    assert api["room"]((2.3, -1, 0), sites) is None
    assert api["room"]((2.8, 0.1, 0), sites) is None


def test_overhead_samples_are_opposing_segments_and_do_not_assume_contact():
    samples = list(api["overhead"](trace(), 0, 1.63))
    assert len(samples) == 28
    for up, down in zip(samples[::2], samples[1::2], strict=True):
        assert up[0].removeprefix("up-") == down[0].removeprefix("down-")
        assert up[2] + up[5] == pytest.approx(down[2])
        assert up[5] == -down[5]
    with pytest.raises(ValueError):
        api["covers"](trace(), 0, 1.63, [], "vm")


def test_no_measurement_inference_with_inconsistent_inputs():
    path = trace()
    with pytest.raises(ValueError, match="Unordered"):
        api["journeys"](path[::-1], SITES, 1.63)
    with pytest.raises(ValueError, match="ground"):
        api["journeys"](path, [SITES[0], dict(SITES[1], base=1)], 1.63)
    with pytest.raises(ValueError, match="Ambiguous"):
        api["journeys"](path, [SITES[0], dict(SITES[0], name="D")], 1.63)
    path[4]["z"] = float("nan")
    with pytest.raises(ValueError):
        api["journeys"](path, SITES, 1.63)


@pytest.mark.parametrize(
    "arm,method,rooms,distances,hits,missed",
    [
        (
            "vm",
            "separate simulated actor",
            ["Baker", "Clockmaker", "Weaver"],
            [65.405, 65.10],
            [22, 22],
            [74, 105, 351],
        ),
        (
            "three",
            "keyboard",
            ["Millbrook Bakery", "Clockmaker’s House", "The Angler’s Rest"],
            [57.30, 58.27],
            [23, 23],
            [],
        ),
    ],
)
def test_archived_first_tunnel_walk(arm, method, rooms, distances, hits, missed):
    report = api["inspect"](api["HERE"] / "results", 3, arm)
    assert report["method"] == method
    assert report["rooms_in_order"] == rooms
    assert not report["split_before_frames"] and not report["eye_hits"]
    assert report["floor"]["inspect_indices"] == missed
    trips = report["journeys"]
    assert [t["longest_below_m"] for t in trips] == pytest.approx(distances, abs=0.006)
    assert [t["sampled_overhead"] for t in trips] == [24, 24]
    assert [t["at_least_one_return"] for t in trips] == hits


def test_first_landing_view_and_recovery():
    distances = api["inspect"](api["HERE"] / "results", 3, "vm")["landing"]
    assert distances == pytest.approx(
        {"camera-0-0": 0.0983, "bottom-1": 0.2242, "bottom-2": 2.7886}, abs=0.0002
    )
