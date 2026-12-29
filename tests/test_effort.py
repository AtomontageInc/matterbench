"""The effort pairs reuse two high-effort results without changing the Models sample."""

import csv
import json

import pytest

from matterbench import model_trials as models


def report():
    return json.loads((models.DEFAULT / "effort.json").read_bytes())


def anchors():
    doc = json.loads((models.DEFAULT / "models.json").read_bytes())
    return {r["id"]: r for r in doc["trials"]}


def table(name):
    with (models.DEFAULT / f"medium-{name}.csv").open() as stream:
        return list(csv.DictReader(stream, strict=True))


def test_effort_assignments():
    high = anchors()
    before = json.dumps(high, sort_keys=True)
    doc = report()
    added = models.validate_effort(models.DEFAULT, doc, high, media=True)
    assert set(added) == {"medium-lighthouse", "medium-village"}
    assert json.dumps(high, sort_keys=True) == before
    for task in ("lighthouse", "village"):
        first, second = doc["pairs"][task]
        assert [first, second] == ["medium-" + task, "astra-" + task]
        a, b = added[first], high[second]
        assert [a["effort"], b["effort"]] == ["medium", "high"]
        assert a["model"] == b["model"] == "gpt-6.3-astra"
        assert a["build"] == b["build"] == "80.0.21965"
        assert a["brief_sha256"] == b["brief_sha256"] == models.BRIEFS[task]
        assert a["events_sha256"] != b["events_sha256"]
        assert set(a["checks"]) == set(b["checks"])
        assert a["inputs_sha256"] != b["inputs_sha256"]
        assert a["sdk_sha256"] == b["sdk_sha256"]
        assert a["interruption"]["last_project_s"] <= a["elapsed_s"] < 1800
        assert a["completed"] is a["timeout"] is False
        assert a["output_tokens"] is None
        assert "interruption" not in b


@pytest.mark.parametrize(
    "field,invalid",
    [
        ("effort", "high"),
        ("id", "astra-lighthouse"),
        ("branch", "release/iteration079"),
        ("brief_sha256", "0" * 64),
        ("binary_sha256", "1" * 64),
        ("guard_sha256", "2" * 64),
        ("revision", "3" * 40),
        ("region", "NA"),
        ("guide_calls", 1),
        ("budget_s", 2100),
        ("harness", "Codex CLI 0.180.0"),
        ("server_tools_sha256", "4" * 64),
        ("completed", True),
        ("timeout", True),
        ("output_tokens", 100),
        ("interruption", None),
    ],
)
def test_unequal_settings(field, invalid):
    doc = report()
    doc["trials"][0][field] = invalid
    with pytest.raises(ValueError):
        models.validate_effort(models.DEFAULT, doc, anchors())


def test_repeated_or_mismatched_trials():
    high = anchors()
    doc = report()
    doc["trials"][0]["events_sha256"] = high["astra-lighthouse"]["events_sha256"]
    with pytest.raises(ValueError):
        models.validate_effort(models.DEFAULT, doc, high)


@pytest.mark.parametrize(
    "field,invalid",
    [
        ("launcher_exit", 0),
        ("end_basis", "turn.completed"),
        ("last_project_s", 1799),
        ("stderr_sha256", ""),
    ],
)
def test_unexplained_early_stop(field, invalid):
    doc = report()
    doc["trials"][1]["interruption"][field] = invalid
    with pytest.raises(ValueError, match="interrupted"):
        models.validate_effort(models.DEFAULT, doc, anchors())


def test_changed_effort_design():
    high = anchors()
    doc = report()
    doc["pairs"]["lighthouse"][1] = "astra-village"
    with pytest.raises(ValueError):
        models.validate_effort(models.DEFAULT, doc, high)
    doc = report()
    doc["trials"].append(doc["trials"][0])
    with pytest.raises(ValueError):
        models.validate_effort(models.DEFAULT, doc, high)
    doc = report()
    doc["inputs"]["lighthouse"]["identical"] += 1
    with pytest.raises(ValueError):
        models.validate_effort(models.DEFAULT, doc, high)


def test_north_light_voxels_and_beam():
    data = {"stairs": table("lighthouse-stairs"), "spin": table("lighthouse-spin")}
    measured = models.tower_samples(data, "medium-lighthouse")
    assert measured["treads"] == 80 and measured["max_error_m"] < 0.02
    assert measured["spin"]["aligned_lens"] and measured["spin"]["deg_s"] == pytest.approx(32.0)
    sample = data["spin"][4]
    original = sample["lens_x"]
    sample["lens_x"] = "0"
    with pytest.raises(ValueError, match="different directions"):
        models.tower_samples(data, "medium-lighthouse")
    sample["lens_x"] = original
    data["stairs"][79]["kind"] = "1"
    with pytest.raises(ValueError, match="Missing tread"):
        models.tower_samples(data, "medium-lighthouse")


def test_north_light_requires_a_walk_and_keeps_missed_rays():
    steps = [s for s in table("lighthouse-visits") if s["session"] == "desktop"]
    checks = dict.fromkeys(("enter", "stairs", "balcony", "wrap"), "verified")
    assert models.north_light_route(steps, checks)["climb_levels_m"] == 16
    shortcut = [s for s in steps if not 45 <= float(s["feet_y"]) < 57]
    with pytest.raises(ValueError, match="ascent"):
        models.north_light_route(shortcut, checks)
    paths = table("lighthouse-paths")
    planks = table("lighthouse-planks")
    assert models.check_planks(paths, planks, "medium-lighthouse") == 5
    with pytest.raises(ValueError, match="pier scan"):
        models.check_planks(paths[1:], planks, "medium-lighthouse")


def test_village_interiors_require_one_walk():
    steps = [s for s in table("village-visits") if s["session"] == "desktop"]
    checks = dict(paths="verified", interiors="verified")
    route = models.skerry_harbour_route(steps, checks)
    assert route["interiors"] == 2 and max(route["nearest_doors_m"]) < 1.2
    for step in steps:
        if float(step["z"]) < -118.5 and float(step["x"]) > 0:
            step["input"] = "r"
    with pytest.raises(ValueError, match="Missing"):
        models.skerry_harbour_route(steps, checks)


def test_first_editor_capture_does_not_replace_guest_receipts():
    doc = report()
    village = next(r for r in doc["trials"] if r["task"] == "village")
    guests = village["earlier_guest_frames"]
    assert len(guests) == 3 and guests[0]["elapsed_s"] < village["frames"]["first.jpg"]["elapsed_s"]
    guests.pop(0)
    with pytest.raises(ValueError, match="guest receipts"):
        models.validate_effort(models.DEFAULT, doc, anchors())
