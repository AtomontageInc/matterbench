"""Reproduce the E04 roads and check offset and order errors."""

from pathlib import Path
import runpy

import pytest

api = runpy.run_path("phase2/audit_town.py")
root = Path("phase2/results/e04/01")


def test_both_straight_paths_and_circuits(capsys):
    api["main"]()
    raw = capsys.readouterr().out
    for part in ("55/55 intermediate", "178/178 floor", "62/62 floor", "426/439 floor", "13/13 shorter"):
        assert part in raw


def test_a_lower_ray_at_a_neighbour_cannot_replace_the_first_hit():
    read = api["checks"]["evidence"](root / "three", "e04")
    points = read("circuit/positions.csv")
    indices = read("circuit/floor-support.json")["inspect_indices"]
    rows = read("wheel/below.csv")
    rows[0]["x"] = str(float(rows[0]["x"]) + 0.01)
    with pytest.raises(ValueError, match="Coordinate mismatch"):
        api["lower"](points, indices, rows)


def test_a_dropped_ray_breaks_the_guest_approach():
    read = api["checks"]["evidence"](root / "vm", "e04")
    rows = read("walk/between.csv")
    with pytest.raises(ValueError):
        api["intermediate"](read("walk/positions.csv"), rows[:-1], read("walk/between-support.csv"))


def test_actor_must_visit_each_leg_in_order():
    read = api["checks"]["evidence"](root / "vm", "e04")
    plan = read("network/plan.json")["steps"]
    plan[0], plan[1] = plan[1], plan[0]
    with pytest.raises(ValueError, match="itinerary"):
        api["loop"](read("network/positions.csv"), plan)


def test_a_turnaround_a_teleport_and_an_off_deck_detour_are_not_crossings():
    def track(positions):
        return [dict(frame=i, x=x, z=z, y=0) for i, (x, z) in enumerate(positions)]

    through = track([(0, 2), (0, 1.5), (0, 1), (0, 0.5), (0, 0)])
    cross = api["spans"]
    assert cross(through, 0, 0, 2, 0.4) == [(0, 4)]
    assert not cross(through[:-1], 0, 0, 2, 0.4)
    assert not cross(through[::2], 0, 0, 2, 0.4)
    assert not cross(
        track([(0, 2), (0, 1.5), (0.41, 1.32), (0.41, 0.9), (0, 0.75), (0, 0.5), (0, 0)]), 0, 0, 2, 0.4
    )


def test_bank_to_bank_traces():
    second = root.parent / "02"
    expected = {
        "vm": [(0, 13.4, 20.7, 1.3, 1), (-10.3, 12.7, 21.6, 1.1, 1)],
        "three": [(0, 6.99, 19.01, 1.71, 2), (-16.7, 6.99, 19.01, 1.39, 1)],
    }
    for arm, spans in expected.items():
        read = api["checks"]["evidence"](second / arm, "e04", 2)
        points = read("cross/positions.csv")
        for *bounds, total in spans:
            assert len(api["spans"](points, *bounds)) == total
        _, support, hits = api["report"](second / arm, "cross", 2)
        assert not hits and support["observed"] == support["within_30cm"] == len(points)


def test_tunnels_require_a_continuous_below_ground_route():
    entrances = {"mill": (0, 0), "tower": (18, 0)}
    points = []
    for i in range(73):
        x = i / 4
        points.append({"frame": i, "x": x, "y": max(-3.8, -x, x - 18), "z": 0})
    passages = api["passages"]
    assert [(a, b) for a, b, *_ in passages(points, entrances, 0)] == [("mill", "tower")]
    assert not passages([dict(p, y=0) for p in points], entrances, 0)
    assert not passages(points[:24] + points[-24:], entrances, 0)
    assert not passages([dict(p, z=10) for p in points], entrances, 0)
    assert not passages(points[:36], entrances, 0)
    assert not passages([dict(p, y=-3.8) for p in points], entrances, 0)
    with pytest.raises(ValueError):
        passages(points[::-1], entrances, 0)


def test_stair_recheck_does_not_excuse_missing_road_support():
    compare = api["cellar_steps"]
    example = {"frame": 4, "x": 0, "z": -17.39, "foot_y": 78.17, "hit_y": 77.77}
    assert compare([example]) == pytest.approx([0])
    with pytest.raises(ValueError, match="Outside the stair"):
        compare([dict(example, x=6)])


def test_town_subterranean_trips_and_all_observed_exceptions():
    third = root.parent / "03"
    for arm, rooms, expected, route in [
        (
            "vm",
            {"clock": (0, -15), "loom": (-11, -8), "herb": (11, -8)},
            ["clock", "loom", "herb", "clock"],
            "passage",
        ),
        (
            "three",
            {"mill": (-10, 4.35), "clock": (-1.6, -14), "inn": (10.7, 3.3)},
            ["mill", "clock", "inn", "clock"],
            "gallery",
        ),
    ]:
        load = api["checks"]["evidence"](third / arm, "e04", 3)
        hosted = arm == "vm"
        positions = load(route + "/positions.csv")
        found = api["passages"](positions, rooms, 80 if hosted else 0)
        assert [p[:2] for p in found] == list(zip(expected[:-1], expected[1:], strict=True))
        assert min(p[4] for p in found) > (25 if hosted else 43)
        _, support, hits = api["report"](third / arm, route, 3)
        assert support["observed"] == len(positions) == (461 if hosted else 1097)
        if hosted:
            assert support["within_30cm"] == 441 and not hits
            gaps = api["cellar_steps"](load("passage/floor-support.csv"))
            assert len(gaps) == 20 and max(gaps) < 0.192
        else:
            assert support["within_30cm"] == len(positions)
            far, near = load("mill/far.csv"), load("mill/near.csv")
            assert len(hits) == len(far) == len(near) == 2
            initial = [r for r in load("gallery/route-rays.csv") if r["group"] in hits]
            for hit, first, second in zip(initial, far, near, strict=True):
                for key in ["group", "x", "y", "z", "dx", "dy", "dz"]:
                    assert hit[key] == first[key] == second[key]
                assert int(first["intersections"]) > 0 and int(second["intersections"]) == 0
            assert not api["passages"](load("passage/positions.csv"), rooms, 0)
        _, crosses, blocked = api["report"](third / arm, "cross", 3)
        assert not blocked and crosses["within_30cm"] == crosses["observed"]
