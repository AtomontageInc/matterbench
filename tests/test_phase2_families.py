"""Independent dimensional checks and synthetic votes. No credentials or external calls."""

import json
from pathlib import Path
import runpy
import subprocess
import sys

import pytest

api = runpy.run_path("phase2/families.py")
data = api["data"]()


def test_one_trial_per_creation():
    trials = [r for r in data["trials"] if r["family"] == "scene"]
    per_turn = data["scene_requests"]
    assert len(per_turn) >= 28 and len(trials) >= 8
    for row in trials:
        turns = [r for r in per_turn if r["trial_id"] == row["trial_id"]]
        assert [x["turn"] for x in turns] == list(range(1, row["turn"] + 1))
        assert turns[-1]["source_bytes"] == row["source_bytes"]
        assert row["model_id"] == "gpt-6.3-astra" and row["harness_id"] == "codex"
        assert row["max_context_tokens"] is row["max_output_tokens"] is row["object_count"] is None
        assert row["skill_reads"] == sum(t["skill_reads"] for t in turns)
        assert row["scaffold_mode"] == (
            "scaffold" if row["environment"] == "Virtual Matter" else "coldstart"
        )
    assert all(x["comparison"] not in ("e01", "e02", "c01") for x in trials)


def test_matrix_has_no_observations():
    plan = list(api["matrix"](["example-a", "example-b"]))
    assert len(plan) == 2 * 5 * 4 * 3 * 2
    assert {v["max_context_tokens"] for v in plan} == {32768, 65536, 131072}
    assert {v["harness_id"] for v in plan} == {
        "claude-code",
        "deepseek-harness",
        "pi",
        "raw-python-baseline",
    }
    assert all(v["status"] == "planned" and v["source_bytes"] is None and "earned" not in v for v in plan)
    assert len(list(api["matrix"](["example"], ["scene"], [262144]))) == 8
    with pytest.raises(ValueError):
        list(api["matrix"](["example"], ["object"], [0]))


def vote(choices):
    a = data["ballots"][0]
    return {
        "id": "a" * 32,
        "judge": "offline-test",
        "version": "mb-preference-1",
        "comparison": a["comparison"],
        "brief_sha256": a["brief_sha256"],
        "orders": [a["order"], a["order"][::-1]],
        "choices": choices,
        "family": a["family"],
    }


@pytest.mark.parametrize(
    "choices,scores",
    [
        (["A", "B"], [1512, 1488]),
        (["tie", "tie"], [1500, 1500]),
        (["A", "A"], []),
        (["uncertain", "B"], []),
    ],
)
def test_vote_order(choices, scores):
    rows, excluded = api["rankings"](data["trials"], [vote(choices)])
    assert [r["rating"] for r in rows] == scores
    assert excluded == ({} if scores else {"scene": 1})


def test_duplicate_and_mismatched_review():
    v = vote(["A", "B"])
    for cases in (
        [v, v],
        [dict(v, family="photo")],
        [dict(v, orders=v["orders"][:1])],
        [dict(v, judge="bad@code")],
        [dict(v, brief_sha256="0" * 64)],
    ):
        with pytest.raises(ValueError):
            api["rankings"](data["trials"], cases)


def test_registration_and_bridge_controls():
    subprocess.run([sys.executable, "-IB", "phase2/indexed/check.py"], check=True)
    file = Path("phase2/results/e03/01/vm/result.json")
    r = json.loads(file.read_text())
    with pytest.raises(ValueError):
        api["amendment"]({**r, "amendment": {"condition_id": "indexed-v1"}})
    with pytest.raises(ValueError):
        api["amendment"]({**r, "slot": "v02"})
    with pytest.raises(ValueError):
        api["observation"]({**r, "dimensions": dict(api["dimensions"](r), source_bytes=1)})


def test_separate_pages_and_local_ballot():
    rendered, _ = runpy.run_path("website/preview.py")["build"]()
    root = "phase2/benchmarks/"
    assert json.loads(rendered[root + "data.json"]) == data
    for key in api["FAMILIES"]:
        body = rendered[root + key + "/index.html"].decode()
        assert body.count('aria-current="page"') == 1
        assert body.count('data-dimension="') == 6
        assert body.count("data-chart") == 8
        assert body.count('data-trial="') == sum(t["family"] == key for t in data["trials"])
        assert body.index("bench-controls") < body.index('class="bench-table"')
        assert "Preference Elo" in body
    script = rendered[root + "filters.js"].decode()
    for symbol in ("fetch(", "localStorage", "innerHTML", "sendBeacon", "XMLHttpRequest"):
        assert symbol not in script
