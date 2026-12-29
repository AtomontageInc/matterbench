from copy import deepcopy

import pytest

from matterbench.browser import descent_trace
from matterbench.cli import historical_parser as parser
from matterbench.plan import plan


def route():
    positions = [[-6, -i / 4, 5 - i / 2] for i in range(13)]
    floors = [["box", x, y - 0.1, z, 1, 0.2, 0.5, "#558abc", 0, 0, 0, "floor"] for x, y, z in positions]
    return positions, floors


def test_staircase_requires_a_real_supported_descent():
    positions, floors = route()
    d = descent_trace(positions, floors)
    assert d["rule"] == "supported-v2" and d["moves"] == 12 and d["drop_m"] == 3
    assert d["passed"] and d["endpoint_only"]
    assert not descent_trace(positions, floors[1:])["passed"]
    assert not descent_trace(positions, floors[:6] + floors[7:])["passed"]
    assert not descent_trace(positions, floors[:-1])["passed"]
    with pytest.raises(ValueError, match="twelve"):
        descent_trace(positions[1:], floors)


def test_stationary_underground_start_is_never_a_descent():
    _, floors = route()
    for pos in ([-6, -3, -1], [1, -6, 5], [12, -3, -1], [0, -6, -5]):
        d = descent_trace([pos] * 13, floors)
        assert not d["surface"] and d["moves"] == 0 and d["drop_m"] == 0
        assert d["endpoint_only"] and not d["passed"]


def test_drop_and_step_boundaries():
    positions, floors = route()
    rest = positions[:9] + [positions[8]] * 4
    assert descent_trace(rest, floors)["passed"]
    short = positions[:8] + [positions[7]] * 5
    assert not descent_trace(short, floors)["passed"]
    skipped = deepcopy(positions)
    skipped[2] = skipped[1]
    d = descent_trace(skipped, floors)
    assert not d["passed"] and not d["step_sizes_valid"] and all(d["support"])


def test_new_mobile_plans_record_descent_rule():
    spec = plan(parser().parse_args(["run", "--task", "railway"]))
    assert spec["jobs"][0]["descent_rule"] == "supported-v2"
    assert spec["tasks"]["railway"]["version"] == "1.2.0"
    assert "descent_rule" not in plan(parser().parse_args(["run", "--task", "signal"]))["jobs"][0]
