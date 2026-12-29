"""Verify the estimator independently of provider receipts or project files."""

import runpy

import pytest

replay = runpy.run_path("scripts/check_project_loop.py")
Exchange = replay["Exchange"]
windows = replay["windows"]


def test_public_diagnosis_keeps_the_three_conditions_separate():
    trials, baseline = replay["diagnostics"]()
    assert len(trials) == 9
    assert trials["qwen-knocker"]["stop"] == "missing_schema"
    assert sum(t["tool_calls"] for key, t in trials.items() if key.startswith("qwen-")) == 41
    narrow = [trials[row["id"]] for row in baseline]
    assert len(narrow) == 3 and sum(t["replies"] for t in narrow) == 480
    assert sum(t["successful_writes"] for t in narrow) == 0
    assert sum(t["repeated_actions"] for t in narrow) == 308
    assert sum(t["previous_result_removed"] for t in narrow) == 303
    assert trials["wide-knocker"]["empty_cutoffs"] == 15
    assert trials["wide-village"]["successful_writes"] == 3


def test_replay_preserves_complete_exchanges_and_uses_the_current_ratio():
    # Fixed bytes consume half the window. The first two results fit exactly.
    calls = [
        Exchange("read1", "read_file", 6, 2),
        Exchange("find", "search", 4, 2),
        Exchange("read1", "read_file", 5, 2),
        Exchange("find", "search", 1, 2),
        Exchange("read1", "read_file", 2, 1),
    ]
    history, counts = windows(calls, fixed=10, limit=10)
    assert history == [0, 1, 2, 2, 0]
    assert counts == dict(median_pairs=1, repeats=3, retained=2, repeated_reads=2, retained_reads=1)
    history, _ = windows([Exchange("a", "search", 11, 2), calls[1]], fixed=10, limit=10)
    assert history == [0, 0]


def test_replay_cannot_claim_a_history_for_an_oversized_fixed_prompt():
    with pytest.raises(ValueError, match="prompt"):
        windows([Exchange("a", "search", 11, 2)], fixed=21, limit=10)
