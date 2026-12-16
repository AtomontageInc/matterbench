from copy import deepcopy
import csv
import io
import runpy

import pytest

from matterbench import floor_replay as floor
from matterbench.axes import floor_support
from matterbench.core import digest, encode, read, write


def world(height=0, center=0):
    return {
        "spawn": [0, 0, 5],
        "parts": [["box", center, height - 0.1, 5, 1, 0.2, 1, "#fa9211", 0, 0, 0, "floor"]],
    }


def test_adds_one_square_only_when_support_is_absent():
    for scene in [world(), world(0.04), world(0, 0.5)]:
        assert floor.amended(scene) is scene
    for scene in [world(0.1), world(-4), world(0, 0.501), world(3, 10)]:
        before = deepcopy(scene)
        updated = floor.amended(scene)
        assert before == scene and updated["spawn"] == before["spawn"]
        assert updated["parts"][:-1] == scene["parts"]
        assert updated["parts"][-1] == ["box", 0, -0.1, 5, 3, 0.2, 3, "#1a9988", 0, 0, 0, "floor"]
        assert floor_support(updated)["support"] == "pass"
        assert floor.amended(updated) is updated
    invalid = world()
    invalid["parts"][0][-1] = "invalid"
    with pytest.raises(ValueError):
        floor.amended(invalid)


def test_diagnostic_keeps_missing_trials_in_six_distinct_groups():
    assert len(floor.blocks()) == 4 and sum(b["trials"] for b in floor.blocks()) == 60
    yes = dict.fromkeys(floor.CHECKS, "pass")
    no = {**yes, "walk": "fail"}
    missing = dict.fromkeys(floor.CHECKS, "unobserved")
    pairs = [(yes, yes), (no, no), (yes, no), (no, yes), (missing, missing), (no, missing)]
    cases = []
    for model in floor.study.MODELS:
        for kit in floor.KITS:
            for i, (before, after) in enumerate(pairs + [(no, no)] * 4):
                cases.append(
                    dict(
                        run=f"{model}-{kit}-{i}",
                        model=model,
                        workflow=kit,
                        seed=711 + i,
                        placement="unobserved" if before == missing else "no_floor",
                        sha256="test" if before != missing else None,
                        amended_sha256=None,
                        recorded=before,
                        replayed=after,
                    )
                )
    groups = floor.summarize(cases)
    assert len(groups) == 6
    assert len(list(csv.DictReader(io.StringIO(floor.measurements(cases))))) == 60
    for g in groups:
        assert g["n"] == 10
        assert g["changes"] == {"both": 1, "neither": 5, "lost": 1, "new": 1, "unobserved": 2}
        assert g["distinct_sources"] == g["distinct_new"] == 1
        assert g["recorded"]["all"] == {"pass": 2, "fail": 7, "unobserved": 1}
        assert g["replayed"]["all"] == {"pass": 2, "fail": 6, "unobserved": 2}
    for bad in [cases[:-1], cases[:-1] + [cases[0]]]:
        with pytest.raises(ValueError, match="60"):
            floor.summarize(bad)
    with pytest.raises(ValueError, match="three known"):
        floor.outcome({"walk": "pass"})


def test_intervention_binds_source_before_emitting_labelled_replay(tmp_path):
    scene = world(1)
    key = "example"
    supported = dict.fromkeys(floor.CHECKS, "pass")
    row = dict(
        id=key,
        seed=716,
        model="qwen3-4b",
        workflow="assembly",
        task="signal",
        target="threejs",
        sha256=digest(scene),
        checks={**supported, "walk": "fail"},
    )
    path = tmp_path / "data" / key / "world.json"
    write(path, encode(scene))
    info, original, replay = floor.describe(row, tmp_path / "data")
    assert original == scene and info["placement"] == "different_height" and info["nearest_top_y"] == 1
    assert digest(replay) == info["amended_sha256"]
    assert row["sha256"] == digest(path.read_bytes())
    info.update(replayed=supported, frames={}, unchanged_views=[])
    floor.publish_worlds(tmp_path, {"cases": [info]}, {key: replay}, tmp_path)
    dest = tmp_path / "field/floors" / key
    assert digest((dest / "world.json").read_bytes()) == info["amended_sha256"]
    assert "data-floor-notice" in (dest / "play.html").read_text()
    assert read(path) == scene and digest(path.read_bytes()) == row["sha256"]
    write(path, encode(world()))
    with pytest.raises(ValueError, match="Wrong original source"):
        floor.describe(row, tmp_path / "data")
    row["checks"] = dict.fromkeys(floor.CHECKS, "unobserved")
    info, original, after = floor.describe(row, tmp_path / "data")
    assert original is after is None and info["placement"] == "unobserved"


def test_replay_comparison_checks_movement_independent_of_capture():
    compare = runpy.run_path("scripts/inspect_floor.py")["conclusions"]
    row = dict(
        run="t",
        seed=711,
        model="m",
        workflow="assembly",
        sha256="a",
        amended_sha256="b",
        placement="no_floor",
        recorded={},
        replayed={},
        frames={"ground": "frame"},
        baseline={"spawn": [0, 0, 5], "forward": [0, 0, 5]},
        diagnostic={"spawn": [0, 0, 5], "forward": [0, 0, 4]},
    )
    log = {"archives": {}, "groups": [], "cases": [row]}
    expected = compare(deepcopy(log))
    row["frames"]["ground"] = "another"
    assert compare(log) == expected
    row["diagnostic"]["forward"] = [0, 0, 4.5]
    assert compare(log) != expected


def test_identical_captures_reuse_verified_original_bytes(tmp_path):
    original = tmp_path / "data" / "build-one"
    saved = tmp_path / "replay"
    before = b"\x89PNG\r\n\x1a\noriginal"
    changed = b"\x89PNG\r\n\x1a\noverview"
    for camera in ("ground", "overview"):
        write(original / (camera + ".png"), before)
    write(saved / "frames" / (digest(changed) + ".png"), changed)
    entry = {
        "run": original.name,
        "unchanged_views": ["ground"],
        "frames": {"ground": digest(before), "overview": digest(changed)},
    }
    assert dict(floor.image_bytes(entry, original.parent, saved)) == {"ground": before, "overview": changed}
    write(original / "ground.png", changed)
    with pytest.raises(ValueError, match="Changed starting"):
        dict(floor.image_bytes(entry, original.parent, saved))
    entry["frames"] = {"detail": digest(changed)}
    with pytest.raises(ValueError, match="Unexpected starting"):
        dict(floor.image_bytes(entry, original.parent, saved))
