"""Independently verify how the town comparison frames were recorded."""

from copy import deepcopy
import json
import runpy

import pytest

api = runpy.run_path("phase2/audit_views.py")
NAMES = api["VIEWS"]
DIGESTS = {name: str(i) * 64 for i, name in enumerate(NAMES, 1)}


def sample():
    return {
        "images": [
            {
                "file": name,
                "sha256": DIGESTS[name],
                "pose": {"at": [1, 2, 3], "rot": [0, 1, 0]},
                "warmup_sha256": "a" * 64,
                "wait_ms": 2042,
            }
            for name in NAMES
        ]
    }


def test_missing_short_and_full_waits_remain_distinct_from_camera_movement():
    frames = sample()
    altered = deepcopy(frames)
    first, second = altered["images"]
    first["pose"]["rot"][1] = 2
    first["wait_ms"] = 1999
    del second["wait_ms"], second["warmup_sha256"]
    rows = [api["views"](r, DIGESTS, True) for r in [frames, altered]]
    assert api["summary"](rows) == {
        "pose_changes": [(2, "arrival.jpg")],
        "unknown": 1,
        "below_2000": 1,
        "shortest_ms": 1999,
    }


@pytest.mark.parametrize(
    "problem", ["duplicate", "missing", "wrong", "incomplete", "bad pose", "nonfinite"]
)
def test_corrupt_regular_view_is_detected(problem):
    render = sample()
    images = render["images"]
    if problem == "duplicate":
        images.append(images[0])
    elif problem == "missing":
        images.pop()
    elif problem == "wrong":
        images[0]["sha256"] = images[1]["sha256"]
    elif problem == "incomplete":
        del images[0]["warmup_sha256"]
    elif problem == "bad pose":
        images[0]["pose"]["rot"] = [1, 2]
    else:
        images[0]["pose"]["at"][0] = float("nan")
    with pytest.raises(ValueError):
        api["views"](render, DIGESTS, True)


def test_published_town_settings_and_missing_legacy_timings():
    for slot in ("e03", "e04"):
        vm = api["report"](slot, "vm")
        three = api["report"](slot, "three")
        assert len(vm) == len(three) == 10
        assert all(pair == (None, None) for row in three for pair in row.values())
        counts = api["summary"](vm)
        assert not counts["pose_changes"]
        assert counts["unknown"] == (20 if slot == "e03" else 0)
        assert counts["below_2000"] == 0


def test_link_one_frame_per_image_and_keep_short_waits():
    expected = {
        "play/touch.json": "c" * 64,
        "play/guest.json": "b" * 64,
        "play/a.jpg": "2" * 64,
        "play/b.jpg": "3" * 64,
    }
    events = {
        "play/touch.json": {
            "steps": [{"frame": "a.jpg", "sha256": "2" * 64, "args": {"wait_ms": 1995}}, {"frame": None}]
        },
        "play/guest.json": {
            "steps": [
                {
                    "name": "b",
                    "image_sha256": "3" * 64,
                    "request": {"wait_ms": 2400},
                    "result": {"post_input_wait_ms": 2400},
                }
            ]
        },
    }
    linked = api["guest_frames"](expected, events.__getitem__)
    assert linked == {"matched": 2, "shortest_request_ms": 1995, "below_2000": 1, "unlinked": []}
    events["play/guest.json"]["steps"][0]["result"]["post_input_wait_ms"] = 2000
    with pytest.raises(ValueError, match="Inconsistent"):
        api["guest_frames"](expected, events.__getitem__)
    events["play/guest.json"]["steps"] = []
    assert api["guest_frames"](expected, events.__getitem__)["unlinked"] == ["play/b.jpg"]
    expected["play/a.jpg"] = "4" * 64
    with pytest.raises(ValueError, match="Unmatched"):
        api["guest_frames"](expected, events.__getitem__)


@pytest.mark.parametrize("turn", [9, 10])
def test_linked_final_visits(turn):
    folder = api["HERE"] / "results" / "e04" / f"{turn:02d}" / "vm"
    files = json.loads((folder / "result.json").read_bytes())["review"]["evidence_digest"]
    receipt = api["guest_frames"](files, api["evidence"](folder, "e04", turn))
    assert receipt["matched"] == sum(n.endswith(".jpg") for n in files) - 2
    assert receipt["shortest_request_ms"] >= 2000 and receipt["unlinked"] == []


def test_indexed_town_keeps_making_and_guest_frames_separate():
    rows = list(api["guest_series"](api["HERE"] / "results", "e05"))
    assert [r["matched"] for r in rows[:2]] == [27, 44]
    assert [r["creator_frames"] for r in rows[:2]] == [9, 0]
    assert [r["withheld"] for r in rows[:2]] == [1, 0]
    for row in rows:
        assert row["shortest_request_ms"] >= 2000 and row["below_2000"] == 0
        assert row["unlinked"] == []
