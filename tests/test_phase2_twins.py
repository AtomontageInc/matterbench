"""An assignment, a physical approach, two distinct inputs and agreement on the finds."""

from copy import deepcopy
import json
from pathlib import Path
import runpy

import pytest

api = runpy.run_path("phase2/audit_twins.py")
root = Path("phase2/results")
turn = 7


def evidence(arm):
    return api["hunt"]["checks"]["evidence"](root / "e05/07" / arm, "e05", turn)


def local_hashes():
    folder = root / "e05/07/three"
    hashes = json.loads((folder / "result.json").read_bytes())["review"]["evidence_digest"]
    return api["supplemental_frames"](folder, hashes)


def modified(arm, filename, edit):
    load = evidence(arm)

    def read(name):
        data = deepcopy(load(name))
        if filename == name:
            edit(data)
        return data

    return read


@pytest.mark.parametrize("arm", ["vm", "three"])
def test_two_inputs_and_two_moving_finds(arm):
    result = api["inspect"](root, turn, arm)
    pickups = result["pickups"]
    assert sorted(x["token"] for x in pickups) == ["moon", "sun"]
    assert [x["scores"] for x in pickups] == [[1, 1], [2, 2]]
    assert result["references"] >= 10
    assert all(8 < s["distance"] < 15 and min(s["shift"]) > 9 for s in pickups)
    assert all(s["score_hidden_at_action"] == (arm == "vm") for s in pickups)
    assert result["replay"] is True


def test_bank_and_stand_have_separate_evidence():
    found = api["bells"](evidence("vm"))
    assert found["bells"]["Sun-Stand"] == {"Vale Bankside": 9}
    for name in ("Sun", "Moon"):
        assert found["bells"][name + "-Bell"] == {"Vale " + name + " Bell": 9}
        assert found["stands"][name + "-Stand"] == {"Vale " + name + " Stand": 9}
    changed = modified("vm", "stands/fixture.csv", lambda rows: rows[0].update(dx=8))
    with pytest.raises(ValueError, match="segment"):
        api["bells"](changed)


@pytest.mark.parametrize(
    "stage,side,key,value",
    [
        ("start", "one", "objective", False),
        ("reach-1", "one", "named_action", False),
        ("collect-1", "two", "visible_count", -1),
        ("collect-2", "one", "complete", False),
        ("collect-2", "two", "sun_x", 7.0),
    ],
)
@pytest.mark.parametrize("arm", ["vm", "three"])
def test_lookalike_result_is_insufficient(stage, side, key, value, arm):
    tag = api["ATTEMPTS"][turn][arm]

    def edit(book):
        frames = {r["stage"]: r for r in book["readings"]}
        name = "linked" if stage == "start" and "linked" in frames else stage
        if name + "-settled" in frames:
            name += "-settled"
        frames[name][side][key] = value

    load = modified(arm, tag + "/pair.json", edit)
    with pytest.raises(ValueError):
        api["measure"](load, arm == "vm", tag)


def test_tap_must_name_and_hit_the_visible_button():
    tag = api["ATTEMPTS"][turn]["three"]

    def edit(events):
        tap = next(e for e in events if e.get("control") == "#gather")
        tap["touch"] = [0, 0]

    load = modified("three", tag + "/player-2/events.json", edit)
    with pytest.raises(ValueError, match="Outside"):
        api["measure"](load, False, tag)


def test_replay_rejects_an_exchange_of_pickup_and_replay_buttons():
    player = runpy.run_path("phase2/play_hunt.py")
    load = evidence("three")
    tag = player["HUNTS"]["e05", turn]
    tracks = [load(f"{tag}/player-{i}/events.json") for i in [1, 2]]
    states = load(tag + "/pair.json")["readings"]
    plan = player["schedule"](tracks, states, "e05")
    assert [(i, e["control"]) for actions in plan.values() for i, e in actions if "touch" in e] == [
        (0, "#gather"),
        (1, "#gather"),
        (0, "#handoff"),
    ]
    tap = next(e for e in tracks[0] if e.get("control") == "#handoff")
    tap["control"] = "#gather"
    with pytest.raises(ValueError, match="Wrong replay"):
        player["schedule"](tracks, states, "e05")


def test_both_mesh_surveys_keep_the_gaps_in_the_crescent():
    tag = api["ATTEMPTS"][turn]["three"]
    both = api["charms"](evidence("three"), tag)
    for name in ("finds", "returns"):
        assert both[name]["sun"] == {"charm": 9, "miss": 0, "other": 0}
        assert both[name]["moon"] == {"charm": 5, "miss": 4, "other": 0}

    def edit(book):
        book["rows"][0]["intersections"][0]["face"] += 1

    lookup = modified("three", tag + "/player-1/returns-names/owners.json", edit)
    with pytest.raises(ValueError, match="first surface"):
        api["charms"](lookup, tag)


@pytest.mark.parametrize("layout", ["portrait", "landscape"])
def test_one_phone_does_not_count_as_two_clients(layout):
    local = api["inspect"](root, turn, "three")["one_phone"][layout]
    assert local == {"scores": [0, 0, 1, 1, 1, 1, 2, 0], "taps": 5, "references": 8}


@pytest.mark.parametrize(
    ("file", "index", "changes", "message"),
    [
        ("actions", 3, {"clients": 2}, "second player"),
        ("events", 1, {"sha256": "0" * 64}, "image"),
        ("events", 10, {"unobscured": False}, "covered"),
        ("events", 11, {"label": "Skip"}, "local action"),
        ("events", 14, {"touch": [-1, -1]}, "missed button"),
        ("events", 22, {"control": "#handoff"}, "local action"),
    ],
)
def test_one_phone_requires_taps_in_order(file, index, changes, message):
    folder = "pass-portrait-b/"
    suffix = "actions.json" if file == "actions" else "player-1/events.json"

    def edit(data):
        rows = data["readings"] if file == "actions" else data
        rows[index].update(changes)

    altered = modified("three", folder + suffix, edit)
    with pytest.raises(ValueError, match=message):
        api["handoff"](altered, local_hashes(), "portrait")


def test_one_phone_reset_preserves_score():

    def edit(data):
        data["readings"][4]["data"].update(visible_count=0)

    altered = modified("three", "pass-landscape-b/actions.json", edit)
    with pytest.raises(ValueError, match="Role or score"):
        api["handoff"](altered, local_hashes(), "landscape")


def test_interrupted_hunt_proves_only_a_first_screen():
    load = evidence("vm")
    manifest = json.loads((root / "e05/07/vm/result.json").read_bytes())
    hashes = manifest["review"]["evidence_digest"]
    incomplete = load("hunt/pair.json")["readings"]
    assert [r["stage"] for r in incomplete] == ["start", "reach-1"]
    steps = load("hunt/guest.json")["steps"]
    assert [e["name"] for e in steps[-2:]] == ["take-1", "collect-1-1"]
    assert steps[-1]["image_sha256"] == hashes["hunt/collect-1-1.jpg"]
    assert "hunt/collect-1-2.jpg" not in hashes
    assert api["ATTEMPTS"][7]["vm"] != "hunt"
    assert "hunt/pair.json" not in manifest["review"]["requirements"]["hunt"]["evidence"]


def test_interrupted_lighting_keeps_its_own_six_frames():
    light = runpy.run_path("phase2/audit_daylight.py")
    report = light["inspect"](root, 7, "vm")
    first = report["accelerated/portrait"]
    assert first["incomplete"] and first["observations"] == 6
    assert "walked_m" not in first
    assert report["accelerated-b/portrait"]["mode_responded"]


def test_accelerated_gestures_keep_the_first_attempt():
    audit = runpy.run_path("phase2/audit_contacts.py")
    report = audit["inspect"](root / "e05/07/vm", 7, "accelerated")
    assert report["portrait"]["net_change_m"] > 0
    assert "unavailable" in report["landscape"]
    assert report["accelerated-b/portrait"]["net_change_m"] > 0
    assert "unavailable" in report["accelerated-b/landscape"]
    assert report["accelerated-c/landscape"]["net_change_m"] > 0
    original = audit["inspect"](root / "e05/07/vm", 7, "phone")
    for tag, layout in [("accelerated-b", "portrait"), ("accelerated-c", "landscape")]:
        assert original[layout]["after_reset"]["reachable"] == 0
        assert report[f"{tag}/{layout}"]["after_reset"]["reachable"] == 5


def test_supplement_contains_only_missing_frames(tmp_path):
    import shutil

    here = root / "e05/07/three"
    folder = tmp_path / "results/e05/07/three"
    files = json.loads((here / "result.json").read_bytes())["review"]["evidence_digest"]
    assert api["inspect"](root, 7, "three")["supplemental_images"] == 21
    added = set(local_hashes()) - set(files)
    assert len(added) == 21
    for name in sorted(added):
        log = Path(name).parent / "events.json"
        (folder / log).parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(here / log, folder / log)
    supplement = tmp_path / "supplements/e05-07"
    shutil.copytree(root.parent / "supplements/e05-07", supplement)
    assert api["supplemental_frames"](folder, files) == local_hashes()
    (supplement / "hunt/player-1/crown.jpg").write_bytes(b"other image")
    with pytest.raises(ValueError, match="supplemental image"):
        api["supplemental_frames"](folder, files)
    (folder / "hunt/player-1/events.json").write_text("[]")
    with pytest.raises(ValueError, match="original player log"):
        api["supplemental_frames"](folder, files)
