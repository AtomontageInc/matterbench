from pathlib import Path
import runpy

import pytest

from matterbench.core import digest, write
from matterbench.reference import RECORDING, include_recording


def test_recording_cues_require_distinct_sound_patterns():
    script = runpy.run_path("scripts/record_farm.py")
    notes = [[t, t + 0.015] for t, n in enumerate((6, 8, 12, 2)) for _ in range(n)]
    text, cues = script["subtitles"](notes)
    assert text.startswith("WEBVTT\n\n00:00:00.015 --> 00:00:01.415\n[Cow lowing]")
    assert [c["start"] for c in cues] == [0.015, 1.015, 2.015, 3.015]
    with pytest.raises(ValueError, match="Missing"):
        script["subtitles"](notes[:-2])


def test_capture_evidence_requires_a_continuous_walk_and_two_real_meals():
    script = runpy.run_path("scripts/record_farm.py")
    sample = {"feed": 0, "distance": 2, "nod": 0, "eye": [0, 1.4, 1], "meals": "0 meals"}
    frames = [sample] * 1640
    frames[240] = {**sample, "eye": [0, 1.4, -5]}
    frames[-1] = {**sample, "meals": "2 meals"}
    for i in [960, 1350]:
        frames[i] = {**sample, "feed": 1}
        frames[i + 60] = {**sample, "feed": 0.55, "distance": 0.01, "nod": 0.45}
    script["validate"](frames)
    with pytest.raises(ValueError, match="missing"):
        script["validate"](frames[:-1])
    frames[1410] = {**frames[1410], "nod": 0}
    with pytest.raises(ValueError, match="head dip"):
        script["validate"](frames)
    frames[120] = {**sample, "feed": 0.2}
    with pytest.raises(ValueError, match="before refill"):
        script["validate"](frames)


def test_presentation_requires_verified_recording_and_captions(tmp_path):
    log = {
        "inputs": {},
        "task_sha256": digest({}),
        "driver_sha256": digest(Path("scripts/record_farm.py").read_bytes()),
        "files": {name: digest(name.encode()) for name in RECORDING},
        "seconds": 82,
        "fps": 20,
        "frames": 1640,
        "width": 1024,
        "height": 640,
        "changes": [
            {"t": 48, "action": "click refill", "state": "Eating hay"},
            {"t": 67.5, "action": "e", "state": "Eating hay", "meals": "2 meals"},
        ],
        "sounds": [{"sound": "Trough refill chime"}] * 2,
    }
    write(tmp_path / "walkthrough.json", log)
    for name in RECORDING:
        write(tmp_path / name, name)
    destination = tmp_path / "site"
    destination.mkdir()
    assert include_recording(tmp_path, destination, {}, {})["seconds"] == 82
    assert {s.name for s in destination.iterdir()} == {*RECORDING, "walkthrough.json"}
    write(tmp_path / "walkthrough.vtt", "unexpected")
    with pytest.raises(ValueError, match="captions changed"):
        include_recording(tmp_path, destination, {}, {})
    with pytest.raises(ValueError, match="driver"):
        include_recording(tmp_path, destination, {"asset.js": "new"}, {})
