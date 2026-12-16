"""Audit only recorded behavior. Never change historical grades in place."""

import runpy
from copy import deepcopy

import pytest

from matterbench.browser import descent_trace
from matterbench.core import digest, write
from matterbench.railway import (
    annotated_rows,
    case,
    csv_rows,
    experiment_id,
    released_corrections,
    review,
)


def records(folder):
    key = experiment_id()
    rid = key + "-t0005"
    attempt = "steps/01/attempt-1"
    path = folder / rid / attempt
    pos = [0, -3, -1]
    floor = ["box", 0, -3.1, -1, 1, 0.2, 1, "#ff0022", 0, 0, 0, "floor"]
    write(path / "world.json", {"spawn": pos, "parts": [floor]})
    source = digest((path / "world.json").read_bytes())
    write(
        path / "observation.json",
        {"trace": [{"action": "spawn", "pos": pos}, {"action": "w" * 12, "pos": pos}]},
    )
    grade = {"checks": [{"id": "descend", "status": "pass"}, {"id": "board", "status": "fail"}]}
    original = {
        "id": rid,
        "experiment": key,
        "status": "functional_failure",
        "grade": grade,
        "configuration": {"sample_seed": 735, "model": "qwen-local", "task": "railway"},
        "steps": [{"artifact": attempt, "source_sha256": source, "grade": grade}],
    }
    snapshot = {
        "run": rid,
        "turn": 1,
        "status": original["status"],
        "source_sha256": source,
        "descent": descent_trace([pos] * 13, [floor]),
        "changes": {
            "checks": {
                "reported": {"descend": "pass", "board": "fail"},
                "observed": {"descend": "fail", "board": "fail"},
            }
        },
    }
    audit = {
        "experiment": key,
        "inventory_sha256": "a" * 64,
        "differences": 1,
        "snapshots": [snapshot],
        "skipped": [],
    }
    return original, snapshot, audit


def test_recheck_binds_recorded_endpoints_and_session(tmp_path):
    original, snapshot, audit = records(tmp_path)
    row = case(tmp_path, original, snapshot)
    assert row["recorded"] == "pass" and row["rechecked"] == "fail" and row["changed"]
    assert row["moves"] == row["drop_m"] == 0 and all(row["support"])
    flat = list(csv_rows({"cases": [row]}))
    assert len(flat) == 13 and flat[0]["height"] == flat[-1]["height"] == -3
    with pytest.raises(ValueError, match="Incomplete"):
        review(tmp_path, [original], audit, "a" * 64)
    for field in ("run", "source_sha256", "status", "turn"):
        with pytest.raises(ValueError, match="changed"):
            case(tmp_path, original, {**snapshot, field: "changed"})
    tampered = deepcopy(snapshot)
    tampered["descent"]["positions"][-1] = [0, -3, -1.5]
    with pytest.raises(ValueError, match="changed"):
        case(tmp_path, original, tampered)
    with pytest.raises(ValueError, match="Unexpected railway grade"):
        case(tmp_path, original, {**snapshot, "changes": {}})


def test_archive_tables_append_corrections_only_to_the_observed_check(tmp_path):
    original, snapshot, audit = records(tmp_path)
    saved = deepcopy(original)
    path = tmp_path / "audit.json"
    write(path, [audit])
    adjustments = released_corrections(path)
    assert adjustments == {original["id"]: snapshot["source_sha256"]}
    passed = {"recorded_status": "pass", "observation": "pass", "source_sha256": snapshot["source_sha256"]}
    edits, checks = annotated_rows(
        original,
        [{"passed": 1, "source_sha256": snapshot["source_sha256"]}],
        [{"check": "descend", **passed}, {"check": "board", "observation": "fail"}],
        adjustments,
    )
    assert checks[0]["correction"] and not checks[1]["correction"]
    assert checks[0]["reviewed_observation"] == checks[1]["reviewed_observation"] == "fail"
    assert checks[0]["recorded_status"] == checks[0]["observation"] == "pass"
    assert edits[0]["passed"] == 1 and edits[0]["reviewed_passed"] == 0
    assert saved == original
    with pytest.raises(ValueError, match="Unmatched"):
        annotated_rows(original, edits, checks, {original["id"]: "changed"})
    snapshot["changes"]["checks"]["observed"]["board"] = "pass"
    write(path, [audit])
    with pytest.raises(ValueError, match="additional change"):
        released_corrections(path)


def test_release_comparison_checks_paths_and_skips_not_host(tmp_path):
    compare = runpy.run_path("scripts/recheck_examples.py")["comparison"]
    _, _, audit = records(tmp_path)
    expected = compare([deepcopy(audit)])
    assert compare([{**audit, "host": {"commit": "different"}}]) == expected
    assert compare([{**audit, "skipped": ["one"]}]) != expected
    audit["snapshots"][0]["descent"]["positions"][1] = [1, -3, -1]
    assert compare([audit]) != expected
    with pytest.raises(ValueError, match="inventory"):
        compare([{**audit, "differences": 0}])
    with pytest.raises(ValueError, match="inventory"):
        compare([audit, audit])


def test_release_compares_both_versions_of_each_edit():
    tool = runpy.run_path("scripts/recheck_examples.py")
    compare = tool["transition_decisions"]
    rows = [
        {
            "run": "session",
            "turn": 2,
            "before_sha256": "a" * 64,
            "after_sha256": "b" * 64,
            "requirements": [
                {
                    "id": "floor",
                    "before": {"status": "fail", "evidence": "implementation detail"},
                    "after": {"status": "unobserved"},
                    "change": "inconclusive",
                }
            ],
        }
    ]
    expected = compare(rows)
    req = rows[0]["requirements"][0]
    req["before"]["evidence"] = "different hardware"
    assert compare(rows) == expected
    req["before"]["status"] = "pass"
    assert tool["mismatches"](expected, compare(rows)) == [("session", 2)]
    with pytest.raises(ValueError, match="Duplicated"):
        compare(rows * 2)
    rows[0]["requirements"].append(req)
    with pytest.raises(ValueError, match="Duplicated"):
        compare(rows)
