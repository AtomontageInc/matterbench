import runpy

import pytest

from matterbench.cli import historical_parser as parser
from matterbench.core import archive_catalog, catalog, digest, read, suite
from matterbench.offline import pinned
from matterbench.plan import plan


def test_farm_design_is_neutral_isolated_and_balanced():
    task = catalog()["farm"]
    assert suite("farm")["tasks"] == {"farm": "1.2.0"}
    assert "farm" not in suite("starter")["tasks"]
    assert task["assets"] == "scratch" and task["domain"] == "general"
    assert len(task["turns"]) == 1
    text = task["turns"][0]["prompt"].lower()
    for word in ("three.js", "virtual matter", "voxel", "sdf", "lua", "master", "javascript", "account"):
        assert word not in text
    assert len(task["turns"][0]["requirements"]) == 11
    script = runpy.run_path("scripts/farm_pilot.py")
    p = script["design"]()
    planned = read("docs/farm-plan.json")
    assert planned["order"] == script["summary"](p)["order"]
    assert planned["task_sha256"] == digest(archive_catalog()["farm"])
    assert digest(task) != planned["task_sha256"]
    assert p["routes"]["farm"] == []
    assert len(p["jobs"]) == 10
    for seed in range(811, 816):
        pair = [c for c in p["jobs"] if c["sample_seed"] == seed]
        assert {c["environment"] for c in pair} == {"threejs", "virtualmatter"}
        for c in pair:
            assert pinned(c["model"], c["model_config"])
            assert c["task_sha256"] == digest(task)
            assert c["variant"] == "farm-source-touch-v2"
            assert c["model_config"]["max_output"] == 4096
            assert c["workflow"] == "direct" and c["seconds"] == 2100
            assert not c["vm_test"] and c.get("vm_source_only", False) == (
                c["environment"] == "virtualmatter"
            )
            assert c["model_config"] == pair[0]["model_config"]


def test_static_kit_cannot_stand_in_for_farm(checkout):
    with pytest.raises(ValueError, match="independent animal"):
        plan(parser().parse_args(["run", "--task", "farm"]))


def test_offline_source_plan_is_fixed_and_requires_all_seeds():
    from matterbench.farm_results import plan_data, calculate

    p = plan_data()
    assert p["trials"] == 10
    assert {tuple(k) for k in p["order"]} == {
        (target, seed) for seed in range(811, 816) for target in ("virtualmatter", "threejs")
    }
    with pytest.raises(ValueError, match="Missing or repeated"):
        calculate({}, [], catalog())


def test_unobserved_source_checks_are_explicit():
    from matterbench.farm_results import observation, coverage

    example = {
        "configuration": {"environment": "virtualmatter", "sample_seed": 812},
        "metrics": {"model_calls": 1, "input_tokens": 120, "output_tokens": None, "wall_seconds": 13.22},
        "id": "example",
        "status": "blocked",
        "steps": [],
    }
    missing = observation(example)
    assert missing["runtime"] is None and missing["syntax"] is None
    execution = {"syntax": True}
    example["steps"] = [{"source_sha256": None, "grade": {"execution": execution}}]
    accepted = observation(example)
    stats = coverage([missing, accepted])["virtualmatter"]
    assert stats["syntax"] == {"pass": 1, "fail": 0, "unobserved": 1}
    assert stats["runtime"] == {"pass": 0, "fail": 0, "unobserved": 2}
    execution["runtime"] = True
    with pytest.raises(ValueError, match="hosted observation"):
        observation(example)
