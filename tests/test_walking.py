"""Sanity checks for the retrospective village movement analysis."""

import gzip
import json
import runpy

import pytest

from matterbench.assembly import assemble
from matterbench.core import encode, read
from matterbench.walking import validate_report

analysis = runpy.run_path("scripts/inspect_village.py")
walk = analysis["walk"]


def result(commands):
    world = assemble(None, encode(commands))[1]
    return walk(world, [c[1:4] for c in commands if c[0] == "cabin"])


def test_step_height_holes_and_solid_endpoints():
    assert result([["floor", 0, 0.305, 0, 1, 1, "moss"]])["first_moves"] == 0
    assert result([["floor", 0, 0.3, 0, 1, 1, "moss"]])["first_moves"] == 4
    assert result([["floor", 0, 0, 0, 0.4, 0.4, "moss"]])["first_moves"] == 0
    blocked = result([["floor", 0, 0, 0, 2, 2, "moss"], ["wall", 0, 0, -0.5, 2, 2, 0.2, "ivory"]])
    assert blocked["first_moves"] == 3 and blocked["endpoints"]["w"] == [0, 0, 0]


def test_coincident_cabins_and_stranded_player():
    cabin = ["cabin", -4, 3, 0, "red"]
    scene = result([["spawn", 0, 0, 3], ["bank", 0, 3, 3, 10, 10, "sand"], cabin, cabin])
    assert scene["underfoot_heights_m"] == [3]
    assert scene["positions_including_spawn"] == 1 and scene["first_moves"] == 0
    assert len(scene["targets"]) == 1 and scene["targets"][0]["keys"] is None


def test_archived_village_bounds_and_paths():
    with gzip.open("docs/probe-worlds/cases.json.gz") as stream:
        examples = json.load(stream)
    logs = read("docs/village-walking.json")
    positive, translated, *trials = logs["cases"]
    for row in (positive, translated):
        compare = walk(examples[row["control"]], [a["center"] for a in row["targets"]])
        assert all(compare[k] == row[k] for k in compare)
        assert len(row["targets"]) == 2 and all(r["keys"] for r in row["targets"])
    assert positive["fixed_route"] == "pass" and translated["fixed_route"] == "fail"
    assert positive["positions_including_spawn"] == translated["positions_including_spawn"] == 998
    assert len(trials) == 15 and sum(t.get("first_moves") == 0 for t in trials) == 10
    assert sum(t.get("browser_confirmed_routes", 0) for t in logs["cases"]) == 69
    assert sum(t.get("first_moves") is None for t in trials) == 1
    assert all(t.get("other_wall_commands", 0) == 0 for t in trials)


def test_release_guard():
    logs = read("docs/village-walking.json")
    with pytest.raises(ValueError, match="original archive"):
        validate_report(logs, {}, {})


@pytest.mark.archived_renderer
def test_release_requires_matching_viewer_assets():
    logs = read("docs/village-walking.json")
    index = {logs["archive"].removesuffix(".zip"): logs["archive_sha256"]}
    with pytest.raises(ValueError, match="Unexpected walking case"):
        validate_report(logs, {}, index)
