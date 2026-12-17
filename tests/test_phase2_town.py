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
