"""The offline pilot checks never invoke a creator."""

from collections import Counter
import json
from pathlib import Path
import runpy

import pytest

ROOT = Path(__file__).resolve().parents[1]
PHASE = ROOT / "phase2"
PILOT = PHASE / "objects"
REPORT = runpy.run_path(str(PILOT / "report.py"))
API = runpy.run_path(str(PHASE / "families.py"))


def rows():
    return json.loads((PHASE / "family-trials.json").read_text())


def test_each_request_matches_its_observations_and_prompt():
    files = REPORT["build"]()
    assert len(files) == 85
    assert {p.name for p in files}.isdisjoint(
        {"activity.jsonl", "error.log", "allocation.json", "source.json"}
    )
    for row in rows():
        API["check_trial"](row)
        summary = json.loads((ROOT / row["record"][1:]).read_text())
        assert len(summary["history"]) == row["turn"]
        assert row["turn"] + len(summary["unrun"]) == row["planned"]
        assert row["valid"] == bool(row["render"])
        assert row["token_limit_source"] == "model metadata"
    assert sum(r["turn"] for r in rows()) == 9
    assert sum(r["planned"] for r in rows()) == 12
    assert Counter(r["valid"] for r in rows()) == {True: 5, False: 3}


def test_only_pairs_of_rendered_trials_can_receive_votes():
    eligible = API["possible_ballots"](rows())
    assert {x["family"] for x in eligible} == {"object", "changes"}
    assert sorted(x["order"] for x in eligible) == [["changes-1", "changes-2"], ["object-1", "object-2"]]
    failed = next(x for x in rows() if x["trial_id"] == "photo-1")
    assert (failed["earned"], failed["possible"], failed["render"]) == (0, 6, None)
    assert failed["complete"]


def test_stopped_edits_do_not_become_successes():
    data = [x for x in rows() if x["family"] == "iteration"]
    assert [(r["turn"], r["complete"], r["retained"], r["previous"]) for r in data] == [
        (2, False, 0, 1),
        (1, False, 0, 0),
    ]
    with pytest.raises(ValueError):
        API["check_trial"](dict(data[0], earned=1))
    with pytest.raises(ValueError):
        REPORT["runner"].resolve((PILOT / "results/iteration-1/2/source.txt").read_text())


def test_unmoved_and_modified_gates():
    pilot = REPORT["grade"]
    ref = PILOT / "results/changes-1/1"
    parts = REPORT["read"](ref / "geometry.json")["parts"]
    assert set(pilot.changes(parts).values()) == {"applied"}
    other = REPORT["read"](PILOT / "results/changes-2/1/geometry.json")["parts"]
    assert pilot.changes(other)["amber sphere"] == "failed"
    traces = REPORT["read"](ref / "controls.json")
    traces["landscape"]["during"]["fingers"] = 1
    with pytest.raises(ValueError, match="landscape"):
        REPORT["check_motion"](traces)


def test_published_pilot_is_read_only():
    pages = dict(runpy.run_path(str(ROOT / "website/pages.py"))["render"]())
    for row in rows():
        page = pages[row["url"][1:] + "index.html"].decode()
        assert page.count('data-request="') == row["turn"]
        assert "Raw response" in page and "Full request" in page
        if not row["valid"]:
            assert "could not parse" in page
    assert set(key.rsplit("/", 1)[1] for key in pages if key.startswith("phase2/objects/")).isdisjoint(
        {"player.js", "runner.py", "activity.jsonl", "error.log", "allocation.json"}
    )
