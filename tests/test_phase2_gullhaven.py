"""Cross-check each V02 route and distinguish a bell trigger from visible motion."""

from pathlib import Path
import runpy

import pytest

api = runpy.run_path("phase2/audit_gullhaven.py")
data = Path("phase2/results/v02/01")


def test_gullhaven_original_walks_and_detours(capsys):
    api["read_pair"](data)
    report = capsys.readouterr().out
    assert report.count("roof or wall rays above ground") == 10
    assert "328/342   eye obstructions 0" in report
    assert "under higher first hits 14" in report
    assert "131/131   eye obstructions 0" in report
    assert "27/27   eye obstructions 1" in report
    assert report.count("12/12   eye obstructions 0") == 2
    assert "185/185" in report and "70/70" in report
    assert "Editable hits by ray 123 of 132" in report
    assert "Unusable guest boat positions 12/12" in report
    assert report.count("'triggered': True") == 3


def test_transposed_landmark_rejected():
    read = api["A"]["evidence"](data / "vm", "v02")

    def moved(key):
        obj = read(key)
        if key == "native/plan.json":
            obj["sites"][0]["door"][0] += 5
        return obj

    with pytest.raises(ValueError, match="Door centre"):
        api["geometry"](moved, True)


def test_timed_bell_motion_requires_visible_frames():
    bell = api["bell"]
    rows = [
        dict(frame=i, seconds=i * 0.1, angle=0, triggered=int(i > 0), bell_visible=True) for i in range(3)
    ]
    assert bell(rows) == dict(triggered=True, motion=0)
    assert bell([dict(r, angle=i, triggered=0) for i, r in enumerate(rows)]) == dict(
        triggered=False, motion=2
    )
    for change in (dict(seconds=0), dict(angle=float("nan")), dict(bell_visible=False), dict(frame=1)):
        with pytest.raises(ValueError, match="bell observations"):
            bell([*rows[:-1], dict(rows[-1], **change)])
