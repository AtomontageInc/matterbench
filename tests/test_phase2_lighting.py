"""Light controls, travel and renderer diagnostics from the archived client readings."""

from copy import deepcopy
import runpy

import pytest

api = runpy.run_path("phase2/audit_lighting.py")


def data(arm, layout, slot="e04"):
    folder = api["HERE"] / "results" / slot / "06" / arm
    tag = "action" if slot == "e03" else ("ride" if arm == "vm" else "phone")
    load = api["checks"]["evidence"](folder, slot, 6)
    return (
        load(tag + "/touch.json")["steps"],
        load(f"{tag}/lighting/{layout}.json")["samples"],
        load,
    )


@pytest.mark.parametrize("arm,metric", [("vm", "sum_intensity"), ("three", "sunlight")])
@pytest.mark.parametrize("slot", ["e03", "e04"])
def test_fixed_views_and_source_intensities(slot, arm, metric):
    tag = "action" if slot == "e03" else ("ride" if arm == "vm" else "phone")
    result = api["report"](slot, 6, arm, tag, metric)
    for record in result.values():
        assert record["switched"]
        assert record["moved_m"] < 0.001
        assert record["turned"] < 0.001
        if slot == "e04":
            assert record["switched_during_walk"]
            assert record["night_m"] > 8
            assert record["reset_error_m"] < 0.01


def test_a_darker_frame_alone_does_not_establish_a_switch():
    steps, frames, _ = data("three", "portrait")
    assert frames[1]["mean_8bit"][0] < frames[0]["mean_8bit"][0]
    for f in frames:
        f["lighting"]["sunlight"] = 1.0
    assert not api["cycle"](steps, frames, "portrait", "sunlight")["switched"]


def test_light_mode_input_frame_and_time_must_match():
    steps, frames, _ = data("vm", "portrait")
    sequence = [r for r in steps if r["step"].startswith("portrait-light-")]
    for field, value in [
        ("sha256", "0" * 64),
        ("reading", sequence[1]["reading"] | {"x": 1}),
        ("elapsed", sequence[0]["elapsed"]),
        ("args", {"actions": []}),
        ("args", {"actions": [{"op": "tap", "x": 12, "y": 45}]}),
    ]:
        invalid = deepcopy(sequence)
        invalid[1][field] = value
        with pytest.raises(ValueError):
            api["cycle"](invalid, frames, "portrait", "sum_intensity")
    frames[1]["lighting"]["night"] = 0
    with pytest.raises(ValueError, match="mode"):
        api["cycle"](sequence, frames, "portrait", "sum_intensity")


def test_a_daylight_walk_and_a_missing_gesture_cannot_substitute():
    steps, frames, load = data("three", "landscape")
    walk = load("phone/lighting/landscape-walk.json")
    cycle = api["cycle"](steps, frames, "landscape", "sunlight")
    walk[1]["lighting"]["sunlight"] = frames[0]["lighting"]["sunlight"]
    result = api["night_walk"](steps, walk, "landscape", "sunlight", cycle)
    assert not result["switched_during_walk"]
    shortened = [r for r in steps if r["step"] != "landscape-dark-step"]
    with pytest.raises(ValueError):
        api["night_walk"](shortened, walk, "landscape", "sunlight", cycle)


def test_failed_river_program_is_distinct_from_absent_measurements():
    _, _, load = data("three", "portrait")
    programs = load("water/gl.json")
    assert set(api["river"](programs).values()) == {(False, True)}
    programs["map"][0]["linked"] = None
    with pytest.raises(ValueError, match="program"):
        api["river"](programs)
    del programs["map"]
    with pytest.raises(ValueError, match="view"):
        api["river"](programs)
