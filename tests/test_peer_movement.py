from copy import deepcopy
import runpy

import pytest

from matterbench.browser import peer_move
from matterbench.peers import verify_motion, review, csv_rows
from matterbench.cli import historical_parser as parser
from matterbench.plan import plan


def blocked_left():
    start = [0, 0, 3]
    target = [0.5, 0, 3]
    return {
        "rule": "reciprocal-v2",
        "origins": [start, start],
        "spawn": start,
        "endpoints": [start, [1.5, 0, 3]],
        "replicas": [start, [1.5, 0, 3]],
        "endpoint_only": True,
        "synchronized": True,
        "passed": True,
        "attempts": [
            {"keys": k, "from": start, "to": target, "seen_before": start, "seen_after": target}
            for k in ("ad", "d")
        ],
    }


def test_both_clients_can_move_even_if_they_finish_together():
    report = blocked_left()
    assert verify_motion(report)
    assert all(map(peer_move, report["attempts"]))
    assert report["attempts"][0]["to"] == report["attempts"][1]["to"]


@pytest.mark.parametrize(
    "key,value",
    [("seen_before", None), ("seen_after", [0, 0, 3]), ("seen_after", None), ("seen_before", [0.5, 0, 3])],
)
def test_one_missing_or_stale_replica_cannot_pass(key, value):
    report = blocked_left()
    report["attempts"][0][key] = value
    assert not peer_move(report["attempts"][0])
    with pytest.raises(ValueError, match="verdict"):
        verify_motion(report)
    report["passed"] = False
    assert verify_motion(report)  # Original endpoint-only pass had one stationary avatar.


def test_one_stationary_client_cannot_pass():
    report = blocked_left()
    first = report["attempts"][0]
    first.update(keys="adws", to=report["spawn"], seen_after=report["spawn"])
    assert not peer_move(first)
    with pytest.raises(ValueError, match="verdict"):
        verify_motion(report)
    first["keys"] = "a"
    with pytest.raises(ValueError, match="Missing direction"):
        verify_motion(report)


def test_wrong_movement_or_sequence_raises():
    report = blocked_left()
    report["attempts"][1]["keys"] = "daw"
    with pytest.raises(ValueError, match="disagrees with input"):
        verify_motion(report)
    report["attempts"][1]["keys"] = "s"
    with pytest.raises(ValueError, match="input order"):
        verify_motion(report)
    with pytest.raises(ValueError, match="synchronized"):
        verify_motion({**report, "synchronized": False})


def test_prior_eighth_turn_stays_separate_from_original_pass_count():
    grade = {
        "execution": dict.fromkeys(("runtime", "render", "connection", "build"), True),
        "checks": [{"id": "join", "status": "pass"}],
    }
    row = {
        "id": "example",
        "kind": "model",
        "configuration": {
            "task": "evolving",
            "track": "controlled",
            "model": "small",
            "variant": "field-v1",
            "environment": "threejs",
        },
        "steps": [{"turn": i, "grade": grade, "source_sha256": str(i) * 64} for i in range(1, 11)],
    }
    traces = [dict(run="example", turn=i, peer_motion=blocked_left()) for i in [9, 10]]
    prior = [dict(run="example", turn=9, before_peer_motion=blocked_left())]
    reports = [{"snapshots": traces}]
    cases = review([row], reports, prior)
    assert [r["turn"] for r in cases] == [8, 9, 10]
    assert [r["recorded"] for r in cases] == [None, "pass", "pass"]
    assert all(r["replayed"] == "pass" for r in cases)
    assert len(list(csv_rows(cases))) == 6
    with pytest.raises(ValueError, match="Missing peer"):
        review([row], reports, [dict(run="example", turn=9)])
    with pytest.raises(ValueError, match="Duplicate"):
        review([row], reports + reports, prior)
    changed = deepcopy(reports)
    changed[0]["snapshots"][0]["peer_motion"].update(attempts=[], passed=False, synchronized=False)
    with pytest.raises(ValueError, match="changed multiplayer"):
        review([row], changed, prior)


def test_movement_trace_is_part_of_release_comparison():
    tool = runpy.run_path("scripts/recheck_examples.py")
    report = {
        "experiment": "ex",
        "inventory_sha256": "a",
        "skipped": [],
        "differences": 0,
        "snapshots": [{"run": "example", "turn": 9, "changes": {}, "peer_motion": blocked_left()}],
    }
    changed = deepcopy(report)
    changed["snapshots"][0]["peer_motion"]["attempts"][0]["keys"] = "d"
    assert tool["comparison"]([report]) != tool["comparison"]([changed])


def test_plan_identifies_motion_rule_only_for_relevant_tasks(checkout):
    for task in ("treasure", "evolving", "lighthouse"):
        first = plan(parser().parse_args(["run", "--task", task]))["jobs"][0]
        if task == "lighthouse":
            assert "join_rule" not in first
        else:
            assert first["join_rule"] == "reciprocal-v2"
