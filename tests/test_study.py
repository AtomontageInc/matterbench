from collections import Counter
import csv
import io
import pytest
from matterbench.core import catalog, read
from matterbench.study import (
    allocation,
    analyze,
    describe,
    follow_through,
    incoming,
    longitudinal,
    outputs,
    paired,
    plan_data,
    session,
    source_inspection,
    state,
    verified_runs,
)


def test_allocation_matches_pinned_design():
    assert sum(x["trials"] for x in plan_data()) == 145
    assert len(set(allocation())) == 145
    assert Counter(row[2] for row in allocation()) == {"assembly": 105, "edits": 30, "direct": 10}
    with pytest.raises(ValueError, match="Missing field block"):
        verified_runs({}, [], catalog())


def test_unobserved_is_separate_from_fail():
    good = dict.fromkeys(("runtime", "render", "connection", "build"), True)
    g = {"execution": good, "checks": [{"id": "walk", "status": "fail"}]}
    assert state(g, "walk") == "fail"
    good["runtime"] = None
    assert state(g, "walk") == "unobserved"
    assert state(None, "walk") == "unobserved"


def test_source_inspection_applies_only_to_the_file_and_frame_read():
    row = {
        "id": "exp-e8f1aafa93a5-001-t0001",
        "seed": 771,
        "sha256": "ccfee6471ff4844944db86deb44d86b88713e36b63aad3167713c7d14c489cc7",
        "syntax": True,
        "runtime": True,
        "render": True,
    }
    assert source_inspection(row)["id"] == row["id"]
    lua = dict(
        row,
        id="exp-e8f1aafa93a5-001-t0005",
        sha256="93e8bed62887a64c1bc8c227cbacd2a866e6e91c63835ea173cde09ce0d8067e",
        runtime=None,
        render=None,
    )
    assert source_inspection(row, lua)["lua"]["id"] == lua["id"]
    assert "lua" not in source_inspection(row, {**lua, "seed": 772})
    assert "lua" not in source_inspection(row, {**lua, "sha256": row["sha256"]})
    for k in row:
        assert source_inspection({**row, k: None}) is None


def test_pair_table_has_every_joint_outcome():
    def row(seed, flag):
        return {"id": str(seed), "model": "m", "seed": seed, "all_automatic": flag}

    a = [row(i, i < 2) for i in range(5)]
    b = [row(i, i % 2 == 0) for i in range(5)]
    results = paired(a, b)
    assert results["difference_pp"] == 20
    assert results["both"] == results["neither"] == results["edits_only"] == 1
    assert results["assembly_only"] == 2
    with pytest.raises(ValueError):
        paired(a, b[::-1])


def recorded_failure(j, allocation):
    model, task, workflow, target, seed = allocation
    return {
        "id": f"test-{j}",
        "configuration": {
            "model": model,
            "workflow": workflow,
            "task": task,
            "environment": target,
            "sample_seed": seed,
        },
        "status": "interrupted",
        "steps": [],
        "metrics": {"wall_seconds": 1.5, "input_tokens": None, "output_tokens": None, "model_calls": 0},
    }


def test_full_denominators_survive_missing_data():
    tasks = catalog()
    rs = [recorded_failure(j, a) for j, a in enumerate(allocation())]
    results = analyze(rs, tasks, [])
    one = results["signal"]["qwen-local"]["edits"]
    assert one["wilson95"] == [0, 0.2775]
    assert one["median_output"] is None
    assert one["criteria"]["walk"] == {"pass": 0, "fail": 0, "unobserved": 10}
    hist = results["evolving"]["qwen3-4b"]
    assert hist["incoming"]["manual"] == 25
    assert hist["incoming"]["inconclusive"] == 35
    assert not sum(hist["preservation"].values())
    assert results["source"]["virtualmatter"]["runtime"]["unobserved"] == 5
    sheets = outputs(results)
    assert len(list(csv.DictReader(io.StringIO(sheets["checks.csv"])))) == 60 * 3 + 15 * 15 + 15 * 8
    assert len(sheets["incoming.csv"].splitlines()) == 181
    assert len(sheets["timing.csv"].splitlines()) == 106
    assert hist["timing"]["unknown"] == 35
    assert len(sheets["signal-pairs.csv"].splitlines()) == 31
    assert len(sheets["sessions.csv"].splitlines()) == 146


def test_preservation_includes_missing_followup():
    task = read("tasks/evolving.json")
    g = {
        "execution": dict.fromkeys(("runtime", "render", "connection", "build"), True),
        "checks": [{"id": "walk", "status": "pass"}, {"id": "houses", "status": "review"}],
    }
    run = {"id": "test", "steps": [{"turn": 1, "grade": g, "source_sha256": "a"}]}
    assert longitudinal([run], task, {})["preservation"] == {"pass": 0, "fail": 0, "unobserved": 1}
    run["steps"].append({"turn": 2, "grade": g, "source_sha256": "b"})
    with pytest.raises(ValueError, match="stale"):
        incoming(run, task, {})


def test_separate_signal_criteria_and_unique_source_counts():
    task = read("tasks/signal.json")
    r = recorded_failure(1, next(allocation()))
    g = {
        "execution": dict.fromkeys(("runtime", "render", "connection", "build"), True),
        "checks": [
            {"id": name, "status": "pass" if name != "spin" else "fail"}
            for name in ("walk", "spin", "switch")
        ],
    }
    r["steps"] = [{"turn": 1, "grade": g, "source_sha256": "same"}]
    row = session(r, task)
    assert row["passed"] == 2 and row["all_automatic"] is False
    d = describe([row, dict(row, id="other")])
    assert d["n"] == 2 and d["distinct_sources"] == 1 and d["complete_auto"] == 0


def test_article_keeps_parser_and_runtime_distinct_on_incomplete_data():
    from matterbench.field_article import render

    tasks = catalog()
    rs = [recorded_failure(j, a) for j, a in enumerate(allocation())]
    study = analyze(rs, tasks, [])
    data = {"field": study, "setup": {"sponsor": "<Test sponsor>"}, "tasks": tasks}
    html = render(data)
    assert "145 sessions" in html and "0 / 0 / 5" in html
    assert "0.0–27.8%" in html
    assert "Only JavaScript entered a browser" in html
    assert "<script" not in html and "<Test sponsor>" not in html
    assert "repository.zip" not in html
    assert html.count("<table>") == 13
    assert "Batches rejected" in html
    assert "First observed passes" in html
    assert "unknown" in html.lower()


def test_repeated_rejections_count_as_one_affected_project():
    reason = "Too many dynamic lights"
    trials = [
        {"id": "a", "steps": [], "attempt_log": [{"edit_error": reason}, {"edit_error": reason}]},
        {"id": "b", "steps": [], "attempt_log": [{}, {"edit_error": "Missing source index"}]},
        {"id": "c", "steps": [], "attempt_log": [{}]},
    ]
    result = longitudinal(trials, catalog()["evolving"], {})
    assert result["editor"] == {
        "projects_affected": 2,
        "rejected": 3,
        "reasons": {reason: 2, "Missing source index": 1},
    }


def test_field_reports_label_original_and_rechecked_measurements():
    from matterbench.railway import annotate

    results = analyze([recorded_failure(j, a) for j, a in enumerate(allocation())], catalog(), [])
    target = next(s for s in results["sessions"] if s["task"] == "railway")
    target.update(passed=1, sha256="a" * 64)
    target["checks"]["descend"] = "pass"
    review = {
        "cases": [
            {
                "run": target["id"],
                "source_sha256": target["sha256"],
                "changed": True,
                "recorded": "pass",
                "rechecked": "fail",
                "moves": 0,
                "surface": False,
            }
        ]
    }
    annotated = annotate(results, review)
    sheets = outputs(annotated)
    assert "review" not in results and target["checks"]["descend"] == "pass"
    assert list(annotated["review"]["corrections"]) == [target["id"]]
    checks = list(csv.DictReader(io.StringIO(sheets["checks.csv"])))
    (test,) = (r for r in checks if r["correction"])
    assert test["outcome"] == "pass" and test["reviewed_outcome"] == "fail"
    assert test["criterion"] == "descend" and test["run"] == target["id"]
    sessions = list(csv.DictReader(io.StringIO(sheets["sessions.csv"])))
    (row,) = (r for r in sessions if r["correction"])
    assert row["passed"] == "1" and row["reviewed_passed"] == "0"
    review["cases"][0]["source_sha256"] = "b" * 64
    with pytest.raises(ValueError, match="Different field measurement"):
        annotate(results, review)


@pytest.mark.parametrize(
    "observations,timing,first",
    [
        (["pass", "fail", "unobserved"], "passed", 2),
        (["fail", "pass", "fail"], "later", 3),
        (["fail", "unobserved", "pass"], "later", 4),
        (["fail", "fail", "fail"], "failed", None),
        (["fail", "unobserved", "fail"], "incomplete", None),
        (["unobserved", "pass", "pass"], "unknown", 3),
        (["fail"], "incomplete", None),
    ],
)
def test_first_observed_pass_and_missing_tests(observations, timing, first):
    task = {
        "turns": [
            {"requirements": []},
            {"requirements": [{"id": "animate", "probe": "animate"}, {"id": "manual", "probe": "review"}]},
            {"requirements": []},
            {"requirements": []},
        ]
    }

    def step(n, status):
        execution = dict.fromkeys(("runtime", "render", "connection", "build"), status != "unobserved")
        return {
            "turn": n,
            "grade": {
                "execution": execution,
                "checks": [{"id": "animate", "status": "fail" if status == "unobserved" else status}],
            },
        }

    trial = {"steps": [step(n, s) for n, s in enumerate(["unobserved", *observations], 1)]}
    (result,) = follow_through(trial, task)
    assert result["at_request"] == observations[0]
    assert result["criterion"] == "animate" and result["timing"] == timing
    assert result["first_observed_pass"] == first
    assert result["final"] == (observations[-1] if len(observations) == 3 else "unobserved")
    assert result["missing"] == observations.count("unobserved") + 3 - len(observations)
