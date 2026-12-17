"""Regressions for collecting different objects in the same round of E04."""

import json
import runpy

import pytest

api = runpy.run_path("phase2/audit_hunt.py")
town = runpy.run_path("phase2/audit_town.py")
player = runpy.run_path("phase2/play_hunt.py")
folder = api["HERE"] / "results/e04/07"
attempts = {"vm": "hunt-b", "three": "hunt-c"}


def evidence(arm):
    return api["checks"]["evidence"](folder / arm, "e04", 7)


@pytest.mark.parametrize("arm", attempts)
def test_complete_round_and_two_role_specific_actions(arm):
    steps, reset = api["report"](7, arm, attempts[arm])
    assert [s["token"] for s in steps] == ["sun", "moon"]
    assert [s["scores"] for s in steps] == [[1, 1], [2, 2]]
    assert all(9 < s["distance"] < 12 and 1 < s["range"] < 2.2 for s in steps)
    assert all(min(s["shift"]) > 7.9 for s in steps)
    assert reset is True


@pytest.mark.parametrize(
    "stage,side,field,value,reason",
    [
        ("start", "one", "role", 2, "repeated role"),
        ("start", "one", "objective", False, "objective"),
        ("reach-1", "one", "button", False, "action"),
        ("reach-1", "two", "paired", False, "Lost"),
        ("collect-1", "one", "mask", 2, "agree on the finds"),
        ("collect-1", "two", "count", 0, "agree on the finds"),
        ("reach-2", "two", "role", 1, "Changed role"),
        ("collect-2", "two", "visible_count", 1, "displayed tally"),
        ("collect-2", "one", "round", 5, "changed the round"),
    ],
)
def test_disagreement_is_retained(stage, side, field, value, reason):
    track = evidence("three")("hunt-c/pair.json")["readings"]
    next(r for r in track if r["stage"] == stage)[side][field] = value
    with pytest.raises(ValueError, match=reason):
        api["progress"](track, hosted=False)


def test_one_player_or_one_pickup_or_a_reordered_route_is_insufficient():
    track = evidence("three")("hunt-c/pair.json")["readings"]
    with pytest.raises(ValueError, match="Missing pickup"):
        api["progress"](track[:3], hosted=False)
    with pytest.raises(ValueError, match="unordered"):
        api["progress"]([track[1], track[0], *track[2:]], hosted=False)
    track[1]["relay"]["clients"] = 1
    with pytest.raises(ValueError, match="second relay"):
        api["progress"](track, hosted=False)


def test_vm_second_crest_requires_a_different_guest():
    load = evidence("vm")
    log = load("hunt-b/guest.json")["steps"]
    pose = next(r["two"] for r in load("hunt-b/pair.json")["readings"] if r["stage"] == "reach-2")
    action = next(s["request"] for s in log if s["name"] == "take-2")
    action["player"] = 1
    with pytest.raises(ValueError, match="guest tap"):
        api["tap_vm"](log, 2, pose)
    action["player"] = 2
    action["actions"][0]["y"] = 1
    with pytest.raises(ValueError, match="missed"):
        api["tap_vm"](log, 2, pose)


def test_replay_orders_the_votes_after_the_two_pickups():
    load = evidence("three")
    tracks = [load(f"hunt-c/player-{i}/events.json") for i in [1, 2]]
    states = load("hunt-c/pair.json")["readings"]
    plan = player["schedule"](tracks, states, "e04")
    assert [i for events in plan.values() for i, e in events if "touch" in e] == [0, 1, 0, 1]
    next(r for r in states if r["stage"] == "vote-1")["one"]["count"] = 0
    assert api["reset"](states, hosted=False) is False
    tap = next(e for e in tracks[0] if e.get("control") == "#collect")
    tap["touch"][0] = 0
    with pytest.raises(ValueError, match="Outside"):
        api["tap_web"](tracks[0], 1, 1)
    tap["control"] = "#again"
    with pytest.raises(ValueError, match="Wrong collector"):
        player["schedule"](tracks, states, "e04")


def test_replay_keeps_two_changed_faces_and_the_old_strict_comparison():
    load = evidence("three")
    args = (load("cross/route-rays.csv"), load("square/plan.json"), load("square/recheck.csv"))
    with pytest.raises(ValueError, match="face index"):
        town["square_observations"](*args)
    measured = town["moving_surface_recheck"](*args)
    assert len(measured) == 4
    assert {k for k, (_, _, same) in measured.items() if not same} == {"foot-95", "foot-116"}
    assert max(r[1] for r in measured.values()) == pytest.approx(0.0123581, abs=1e-6)
    assert {r[0] for r in measured.values()} == {"Bramble"}
    args[2][:] = [r for r in args[2] if r["shot"] != "later"]
    with pytest.raises(ValueError, match="Missing"):
        town["moving_surface_recheck"](*args)


def test_surface_program_linked_again_on_request_seven():
    lighting = runpy.run_path("phase2/audit_lighting.py")
    load = evidence("three")
    observed = lighting["river"](load("water/gl.json"))
    assert len(observed) == 4 and set(observed.values()) == {(True, True)}
    assert load("water/diagnostic.json")["lines"] == []


@pytest.mark.parametrize("arm", attempts)
def test_missing_image_rejected_even_with_correct_counters(arm):
    manifest = json.loads((folder / arm / "result.json").read_bytes())["review"]["evidence_digest"]
    tag = attempts[arm]
    assert api["frame_links"](evidence(arm), arm == "vm", tag, manifest) == 16
    del manifest[tag + ("/collect-1-2.jpg" if arm == "vm" else "/player-2/collect-1.jpg")]
    with pytest.raises(ValueError, match="substituted"):
        api["frame_links"](evidence(arm), arm == "vm", tag, manifest)


def test_same_script_with_two_different_project_downloads():
    load = evidence("vm")
    review = load("fetch-review.json")
    assert not review["incomplete"]["confirmed_fetch"]
    assert review["completed"]["confirmed_fetch"]
    manifest = json.loads((folder / "vm/source.json").read_bytes())
    assert (
        review["submitted"] == review["first"] == review["second"] == manifest[review["script"]]["sha256"]
    )
    assert review["completed"]["hash"] == load("host-summary.json")["hash"]
    assert review["incomplete"]["hash"] != review["completed"]["hash"]
    assert (
        review["unchanged"] + len(review["changed"]) + len(review["added"]) == review["completed"]["count"]
    )


def test_outlier_above_road_cannot_be_explained_by_the_staircase():
    load = evidence("vm")
    rows = load("passage/floor-support.csv")
    with pytest.raises(ValueError, match="frame 554"):
        town["cellar_steps"](rows)
    offsets, outside = town["cellar_observations"](rows)
    assert len(offsets) == 20 and max(offsets) < 0.192
    assert outside == ["554"]
    rays = api["checks"]["batch"](load, "passage/route-rays")
    repeats = town["repeat_guest"](
        rays, load("clearance/plan.json"), load("clearance/replay.csv"), "passage"
    )
    assert set(repeats) == {"foot-554"}
    good, count, _ = repeats["foot-554"]
    assert count == 34 and 0 < good <= count
