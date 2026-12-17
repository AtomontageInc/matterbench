"""The version check must catch mixed engines even if the score is plausible."""

import copy
from pathlib import Path
import runpy

import pytest

api = runpy.run_path("phase2/releases.py")
pin = api["audit"]["VOXEL"]
old = api["registration"](api["BASE"], pin)


def candidate():
    plan = copy.deepcopy(old)
    plan["id"] = "synthetic-only"
    plan["platform"]["vm"]["commit"] = "a" * 40
    return plan


def test_compare_excludes_historical_polygon_runs():
    rows = api["table"](Path("phase2/results"), old, pin, ("vm", "three"))
    assert not any(key.startswith(("e01/", "e02/")) for key in rows)
    assert rows["e03/06"]["vm"]["counts"]["verified"] == 10
    assert rows["e03/06"]["three"]["counts"]["verified"] == 11
    assert not rows["e03/06"]["vm"]["last_request"]


def test_distinct_engine_with_same_assignment():
    plan = candidate()
    assert api["comparable"](old, plan) == []
    plan["checksums"]["prepare.py"] = "f" * 64
    assert api["comparable"](old, plan) == ["prepare.py"]
    plan["checksums"]["medium.py"] = "f" * 64
    with pytest.raises(ValueError, match="medium.py"):
        api["comparable"](old, plan)


@pytest.mark.parametrize("key", ["tasks", "agent", "minutes", "pairs"])
def test_changed_experiment_is_separate(key):
    plan = candidate()
    plan[key] = None
    with pytest.raises(ValueError, match=key):
        api["comparable"](old, plan)


def test_same_number_different_engine_and_missing_reading():
    path = Path("phase2/results/e03/06/vm/render.json")
    actual = api["read"](path)
    assert api["runtime"](old, "vm", actual) == old["platform"]["vm"]["commit"]
    with pytest.raises(ValueError, match="commit"):
        api["runtime"](candidate(), "vm", actual)
    actual["engine"]["live"] = False
    with pytest.raises(ValueError, match="live"):
        api["runtime"](old, "vm", actual)


def test_mixed_results_rejected():
    with pytest.raises(ValueError, match="Mixed condition"):
        api["table"](Path("phase2/results"), candidate(), "a" * 64, ("vm",))
    with pytest.raises(ValueError, match="Wrong protocol digest"):
        api["registration"](api["BASE"], "a" * 64)
