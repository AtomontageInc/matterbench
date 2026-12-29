"""Synthetic ballots exercise the mapping without voting on an actual town."""

from copy import deepcopy
import runpy

import pytest

api = runpy.run_path("phase2/preferences.py")


def examples():
    # Deliberately different assignments for each pair.
    frames = {
        arm: [{k: f"sample-{arm}-{turn}-{k}" for k in api["VIEWS"]} for turn in (9, 10)]
        for arm in api["ARMS"]
    }
    observations = []
    for arm, order in [("three", [9, 10]), ("vm", [10, 9])]:
        observations.append(
            {"arm": arm, "order": order, "photos": [frames[arm][i - 9] for i in order], "choice": "A"}
        )
    return frames, dict(
        slot="e03",
        version=api["VERSION"],
        registration=api["PHASE"],
        id="0" * 32,
        declaration="involved",
        observations=observations,
    )


def test_separate_shuffles_and_ties():
    frames, ballot = examples()
    assert api["decode"](ballot, frames) == {"vm": "later", "three": "earlier"}
    for answer in ("tie", "uncertain"):
        ballot["observations"][0]["choice"] = answer
        assert api["decode"](ballot, frames)["three"] == answer


def test_reject_relabelled_or_duplicate_images():
    frames, ballot = examples()
    for key, value in [("arm", "vm"), ("order", [10, 9]), ("photos", []), ("choice", "9")]:
        bad = deepcopy(ballot)
        bad["observations"][0][key] = value
        with pytest.raises(ValueError):
            api["decode"](bad, frames)
    with pytest.raises(ValueError):
        api["decode"]({**ballot, "extra": "unexpected"}, frames)
