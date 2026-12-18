"""Trace stationary, missed and moving first surfaces on the E05 routes."""

from pathlib import Path
import runpy

import pytest

api = runpy.run_path("phase2/audit_roads.py")
root = Path("phase2/results")


def test_later_casts_are_separate_from_originals():
    results = api["inspect"](root, 5)["three"]["network"]["surfaces"]
    assert results["initial"]["head-126"] == {"hit": True, "object": None}
    assert "immediate" not in results
    (sequence,) = results["repeats"].values()
    assert [r["seconds"] for r in sequence] == [0, 3.9, 12.6]
    assert sequence[0]["first"]["head-126"]["parents"][-1] == "Otto • Baker"
    assert sequence[2]["first"]["head-126"] is None
    assert "meadow grass" in sequence[2]["first"]["foot-157"]["parents"][-1]


def test_simultaneous_and_separate_measurements():
    rows = api["inspect"](root, 6)
    vm = rows["vm"]["lanes"]["surfaces"]
    assert len(vm["initial"]) == 18
    assert vm["initial"]["head-684"]["object"] == "Vale Alba Head"
    three = rows["three"]["cross"]["surfaces"]
    assert three["immediate"]["foot-10"] is None
    assert three["immediate"]["foot-177"]["parents"][-1] == "Pip • sheepdog"


@pytest.mark.parametrize("fault", ["segment", "origin", "lost", "face", "count", "position"])
def test_name_without_matching_intersection_is_insufficient(fault):
    fetch = api["houses"]["evidence"](root / "e05/06/three", "e05", 6)
    table = fetch("cross/owners.json")["rows"]
    known = {r["group"]: r for r in fetch("cross/route-rays.csv") if r["group"] in ("foot-10", "foot-177")}
    hit = next(r for r in table if r["key"] == "foot-177")
    if fault == "segment":
        hit["direction"][0] = 0.004
    if fault == "origin":
        hit["origin"][2] += 0.01
    if fault == "lost":
        table.pop()
    if fault == "count":
        hit["count"] += 1
    if fault == "face":
        hit["intersections"][0]["face"] += 1
    if fault == "position":
        hit["intersections"][0]["point"][1] += 0.8
    with pytest.raises(ValueError):
        api["named_hits"](table, known, same_time=True)
