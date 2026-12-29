"""An extra window is a separate, paired condition with no imported play or credit."""

import json

import pytest

from matterbench import model_trials as m


def records():
    doc = json.loads(m.checked(m.DEFAULT, "context.json", m.CONTEXT_RECORD))
    old = {r["id"]: r for r in json.loads((m.DEFAULT / "nemo.json").read_bytes())["trials"]}
    original = {r["id"]: r for r in json.loads((m.DEFAULT / "models.json").read_bytes())["trials"]}
    return doc, old, original


def test_context_trials_match_their_briefs_and_cutoffs():
    doc, narrow, original = records()
    wide = m.validate_context(m.DEFAULT, doc, narrow, original, media=True)
    stats = [row["activity"] for row in wide.values()]
    assert sum(r["tools"] for r in stats) == 330
    assert sum(r["repeated"] for r in stats) == 13
    assert sum(r["responses"] for r in stats) == 350
    assert sum(r["cutoffs"] for r in stats) == 19
    assert not any(r["removed"] for r in stats)
    assert sum(r["search_replay"]["matched"] for r in wide.values()) == 12
    for task, (first, second) in m.CONTEXT_PAIRS.items():
        small = m.context_stats((m.DEFAULT / f"{first}-actions.csv").read_bytes(), task, 24576)
        large = wide[second]["activity"]
        assert large["median_history"] > small["median_history"]
        assert large["repeated"] / large["tools"] < small["repeated"] / small["tools"]
        assert bool(large["writes"]) == (task == "village")
        assert wide[second]["play"] is None and not wide[second]["frames"]
        if task != "knocker":
            assert wide[second]["status"] == "incomplete"
            assert wide[second]["new_volumes"] == 0 and wide[second]["origin"]["static"] == 96
    assert wide["wide-village"]["proposal"] == {"rays": 103, "hits": 0}
    assert wide["wide-village"]["starter_pads"] == 2
    assert wide["wide-knocker"]["edit"] is None


@pytest.mark.parametrize(
    "index,field,bad",
    [
        (0, "budget_s", 2100),
        (0, "model", "Mistral-5-Nano"),
        (0, "paired_with", "nemo-village"),
        (0, "timeout", False),
        (0, "source_sha256", "0" * 64),
        (0, "play", True),
        (0, "checks", {}),
        (0, "unanswered", 0),
        (0, "status", "built"),
        (1, "completed", False),
        (1, "new_volumes", 2),
        (1, "starter_pads", 0),
        (1, "proposal", {"rays": 103, "hits": 1}),
        (1, "changed_files", 4),
        (1, "score", 1),
        (1, "stop", "time_limit"),
        (1, "source_files", {}),
        (1, "identical_inputs", 2318),
        (2, "edit", "passed"),
        (2, "empty_cutoffs", 0),
        (2, "trace", {}),
        (2, "editor_at_end", {}),
    ],
)
def test_unverified_credit_and_mismatched_trials_are_rejected(index, field, bad):
    doc, narrow, original = records()
    doc["trials"][index][field] = bad
    with pytest.raises(ValueError):
        m.validate_context(m.DEFAULT, doc, narrow, original)


@pytest.mark.parametrize(
    "field,bad",
    [("input_targets", [18288, 524288]), ("output_limit", 8192), ("seed", 20), ("text_only", False)],
)
def test_mutated_condition(field, bad):
    doc, narrow, original = records()
    doc[field] = bad
    with pytest.raises(ValueError):
        m.validate_context(m.DEFAULT, doc, narrow, original)


def test_dropped_attempt_duplicate_receipt_and_synthetic_frames():
    for fault in ("attempt", "receipt", "frame", "aggregate", "wait"):
        doc, narrow, original = records()
        row = doc["trials"][0]
        if fault == "attempt":
            doc["trials"].pop()
        elif fault == "receipt":
            row["events_sha256"] = narrow["nemo-lighthouse"]["events_sha256"]
        elif fault == "frame":
            row["editor_at_end"] = narrow["nemo-lighthouse"]["editor_at_end"]
        elif fault == "aggregate":
            row["activity"]["repeated"] = 0
        else:
            row["editor_at_end"]["wait_ms"] = 1999
        with pytest.raises(ValueError):
            m.validate_context(m.DEFAULT, doc, narrow, original)


@pytest.mark.parametrize("part", ["terrain", "origin", "proposal", "avatar", "pad", "starter", "surface"])
def test_check_ground_samples_and_exclude_starter_pads(part):
    row = records()[0]["trials"][1]
    obs = m.context_tables(row, lambda name: (m.DEFAULT / name).read_bytes())
    if part in ("terrain", "origin", "proposal"):
        obs[part][0] = obs[part][1]
    elif part == "surface":
        obs["origin"][0]["kind"] = "3"
    else:
        needle = {"avatar": "Agent Avatar", "pad": "Spawn Pad 1", "starter": "Starter Concrete Block"}[part]
        hit = next(r for r in obs["parts"] if r["part"] == needle)
        hit["bounds_z"] = str(float(hit["bounds_z"]) + 1.5)
    with pytest.raises(ValueError):
        m.context_geometry(row, obs, m.starter_parts(m.DEFAULT))
