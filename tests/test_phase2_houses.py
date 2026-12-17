"""Cross-request checks on original town sites, with losses and unavailable observations separate."""

from copy import deepcopy
from pathlib import Path
import runpy

import pytest

api = runpy.run_path("phase2/audit_houses.py")


@pytest.mark.parametrize(
    "slot,arm,hit,miss,changed",
    [
        ("e03", "vm", 27, 8, 15),
        ("e03", "three", 35, 0, 9),
        ("e04", "vm", 55, 0, 5),
        ("e04", "three", 55, 0, 3),
    ],
)
def test_original_buildings_over_ten_requests(slot, arm, hit, miss, changed):
    records = list(api["series"](Path("phase2/results"), slot, arm))
    assert len(records) == 10
    for row in records:
        assert row["unchanged_sites"] == 5
        assert row["both_hit"] == hit and row["both_missed"] == miss
        assert row["lost"] == row["gained"] == row["new_rays"] == row["missing_rays"] == 0
        assert len(row["different_points"]) == (changed if row["turn"] == 10 else 0)


def test_lost_and_new_hits_are_distinct_from_an_edited_ray():
    base = api["load"](Path("phase2/results"), "e03", 1, "vm")
    second = deepcopy(base)
    keys = second["points"]
    hit = next(k for k in keys if keys[k] is not None)
    miss = next(k for k in keys if keys[k] is None)
    keys[hit], keys[miss] = None, (0, 1, 2)
    other = next(k for k in keys if k not in (hit, miss))
    keys[("home1", 100, 1, 0, 0, -1, 0)] = keys.pop(other)
    second["sites"][0]["x"] += 1
    diff = api["compare"](base, second)
    assert diff["lost"] == diff["gained"] == diff["new_rays"] == diff["missing_rays"] == 1
    assert diff["unchanged_sites"] == 4 and not diff["different_points"]


def test_order_independent_and_no_pairing_across_builds():
    a = api["load"](Path("phase2/results"), "e04", 1, "three")
    b = deepcopy(a)
    b["points"] = dict(reversed(list(b["points"].items())))
    b["sites"].reverse()
    result = api["compare"](a, b)
    assert result["unchanged_sites"] == 5 and result["max_m"] == 0
    assert api["compare"](a, None) == {"available": False}
    with pytest.raises(ValueError, match="Different creation"):
        api["compare"](a, dict(b, arm="vm"))
    with pytest.raises(ValueError, match="Different creation"):
        api["compare"](a, dict(b, slot="e03"))


def test_layered_intersections_on_the_same_ray():
    key = ["home1", 0, 10, 0, 0, -12, 0]
    row = dict(zip("group x y z dx dy dz".split(), map(str, key), strict=True))
    row.update(
        intersections="3", hit_x="0", hit_y="9", hit_z="0", distance="1", face="0", ordinal="3", instance=""
    )
    stack = [
        dict(ordinal=m, face=f, instance=None, distance=d, point=[0, 10 - d, 0])
        for m, f, d in [(3, 0, 1), (3, 1, 1), (1, 2, 4)]
    ]
    layers = dict(limit_per_ray=4, rays=[key], surfaces=[stack])
    assert len(api["intersections"]([row], layers, 4)[tuple(key)]) == 3
    for change in (
        dict(distance=0.9),
        dict(ordinal=4),
        dict(point=[0, 1, 2]),
        dict(point=[0, float("nan"), 0]),
    ):
        altered = deepcopy(layers)
        altered["surfaces"][0][2].update(change)
        with pytest.raises(ValueError):
            api["intersections"]([row], altered, 4)
    for change in (dict(ordinal="2"), dict(face="1"), dict(intersections="4"), dict(dy="12")):
        with pytest.raises(ValueError):
            api["intersections"]([row | change], layers, 4)


def test_longer_rays_recover_shared_surfaces_without_erasing_three_differences():
    row = list(api["series"](Path("phase2/results"), "e05", "three"))[1]
    result = row["saved_player_replay"]
    assert row["both_hit"] == 55 and len(row["different_points"]) == 3
    assert len(result["fronts"]) == 10
    changed = [r for r in result["fronts"] if abs(r["original_first_m"] - r["current_first_m"]) >= 0.03]
    assert [r["group"] for r in changed] == ["front2", "front2", "front3"]
    assert all(r["common_hits_m"][0] == pytest.approx(0.587, abs=0.00001) for r in changed)
    assert result["road"][0]["frame"] == 157
    returns = result["road"][0]["heights_above_feet_m"]
    assert returns[0] == pytest.approx(0.407425, abs=1e-5)
    assert returns[2] == pytest.approx(0, abs=1e-5)


def test_wrong_program_and_reordered_deeper_hits():
    get = api["evidence"](Path("phase2/results/e05/02/three"), "e05", 2)
    replay = get("facades/turn-1.json")
    rays = get("facades/rays.json")
    with pytest.raises(ValueError, match="Different player"):
        api["deeper_rows"](replay, rays, {}, replay["probe"])
    replay["rows"][0]["intersections"].reverse()
    with pytest.raises(ValueError, match="order"):
        api["deeper_rows"](replay, rays, replay["files"], replay["probe"])
