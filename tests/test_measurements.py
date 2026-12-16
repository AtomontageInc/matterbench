"""The evidence tables retain dropped turns, raw grades and unanswered requests."""

import csv
from collections import Counter
from pathlib import Path

import pytest

from matterbench.core import digest, write
from matterbench.measurements import call_rows, check_rows, write_table


def sample():
    return dict(
        id="case-01",
        experiment="exp-01",
        kind="model",
        configuration=dict(
            variant="case",
            task="signal",
            task_version="1",
            track="controlled",
            environment="threejs",
            model="qwen-local",
            workflow="edits",
            sample_seed=19,
        ),
        steps=[],
    )


def test_dropped_turn_and_live_failure_are_different():
    r = sample()
    req = dict(id="walk", probe="walk", criterion="Walk")
    follow = dict(id="style", probe="review", criterion="Visual style")
    task = dict(turns=[dict(requirements=[req]), dict(requirements=[follow])])
    execution = dict(build=True, runtime=True, render=True, connection=True)
    grade = dict(checks=[dict(**req, status="fail")], execution=execution, status="functional_failure")
    r["steps"].append(dict(turn=1, grade=grade))
    first, repeat, added = check_rows(r, task)
    assert first["observation"] == "fail" and not first["last_scheduled_turn"]
    assert repeat["introduced"] == 1 and added["introduced"] == 2
    assert repeat["last_scheduled_turn"] and not repeat["recorded"]
    assert not repeat["recorded_status"] and repeat["observation"] == "unobserved"
    execution["render"] = False
    first = next(check_rows(r, task))
    assert first["recorded_status"] == "fail" and first["observation"] == "unobserved"
    r["steps"][0]["turn"] = 2
    with pytest.raises(ValueError, match="steps out of order"):
        list(check_rows(r, task))


def test_changed_requirement_is_detected():
    r = sample()
    req = dict(id="walk", probe="walk", criterion="Walk")
    task = dict(turns=[dict(requirements=[req])])
    r["steps"].append(dict(turn=1, grade=dict(checks=[dict(req, criterion="Different", status="pass")])))
    with pytest.raises(ValueError, match="changed requirement"):
        list(check_rows(r, task))
    r["steps"][0]["grade"]["checks"] = []
    with pytest.raises(ValueError, match="schedule"):
        list(check_rows(r, task))


def test_inference_log_preserves_repair_and_empty_reply(tmp_path):
    r = sample()
    r["attempt_log"] = []
    prompt = "Beacon with lights •\n"
    for i in (1, 2):
        a = dict(
            turn=1,
            attempt=i,
            path="steps/01/attempt-" + str(i),
            status="build_error" if i == 1 else "timeout",
            calls=True,
        )
        r["attempt_log"].append(a)
        events = [
            dict(
                event="request",
                prompt=prompt,
                args="-c 8192 -n 1400",
                seed=19 + i,
                time="2026-01-02T03:04:05Z",
            )
        ]
        if i == 1:
            events.append(dict(event="response", input_tokens=17, output_tokens=0, seconds=0.1))
        write(tmp_path / r["id"] / a["path"] / "calls.json", events)
    rows = list(call_rows(tmp_path, r))
    assert [row["seed"] for row in rows] == [19, 19]
    assert [row["call_seed"] for row in rows] == [20, 21]
    assert [row["response_recorded"] for row in rows] == [True, False]
    assert [row["output_tokens"] for row in rows] == [0, None]
    assert rows[0]["context_tokens"] == 8192 and rows[0]["output_limit"] == 1400
    assert rows[0]["prompt_sha256"] == digest(prompt.encode())
    write_table(tmp_path / "calls.csv", rows)
    with (tmp_path / "calls.csv").open(newline="") as f:
        assert [x["output_tokens"] for x in csv.DictReader(f)] == ["0", ""]


def test_released_tables_reconcile_to_trials():
    def read_rows(name):
        with Path(f"examples/{name}.csv").open(newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))

    if not Path("examples/trials.csv").exists():
        pytest.skip("Source-only test checkout without the recorded examples")
    runs, calls, checks = map(read_rows, ("trials", "calls", "checks"))
    by_id = {r["run"]: r for r in runs}
    assert len(by_id) == len(runs)
    assert {k["run"] for k in checks if k["last_scheduled_turn"] == "True"} == set(by_id)
    assert len({(r["run"], r["turn"], r["attempt"]) for r in calls}) == len(calls)
    assert len({(r["run"], r["turn"], r["check"]) for r in checks}) == len(checks)
    requests = Counter(r["run"] for r in calls)
    for r in runs:
        assert requests[r["run"]] == int(r["calls"])
    for row in calls + checks:
        for key in ("experiment", "task", "version", "environment", "model", "seed", "variant", "kind"):
            assert row[key] == by_id[row["run"]][key]
    for r in calls:
        assert r["kind"] == "model" and r["output_limit"] == by_id[r["run"]]["output_limit"]
        if r["response_recorded"] == "False":
            assert not r["input_tokens"] and not r["output_tokens"]
    for row in checks:
        assert row["observation"] in ("pass", "fail", "unobserved")
        if row["recorded"] == "False" or row["recorded_status"] == "review":
            assert row["observation"] == "unobserved"
