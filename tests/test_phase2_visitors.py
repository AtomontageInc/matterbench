"""Independent clients and movement at four stops on each demonstration route."""

import runpy
import pytest

api = runpy.run_path("phase2/audit_visitors.py")
checks = api["hunt"]["checks"]
cases = [("e03", 9), ("e03", 10), ("e04", 9), ("e04", 10)]


def source(slot="e03", turn=9, arm="three"):
    return checks["evidence"](api["HERE"] / "results" / slot / f"{turn:02d}" / arm, slot, turn)


@pytest.mark.parametrize("slot,turn", cases)
@pytest.mark.parametrize("arm", ("vm", "three"))
def test_both_actors_move_for_stationary_observers(slot, turn, arm):
    hosted = arm == "vm"
    tag = "visitors-b" if (slot, turn, arm) == ("e03", 10, "vm") else "hunt"
    load = source(slot, turn, arm)
    samples, moves = api["movement"](load, hosted, tag)
    assert min(moves) >= 1
    positions = api["compare"](samples, hosted)
    spans = api["spans"](positions)
    for row in spans:
        assert row["actor"] > 1
        assert row["drawn"] == pytest.approx(row["actor"], abs=0.1)
        assert row["received"] == pytest.approx(row["actor"], abs=0.1)
    assert max(r["received_error"] for r in positions) < 0.1
    assert max(r["drawn_error"] for r in positions) < 0.1
    if hosted and slot == "e04":
        bodies = api["walker_bodies"](load, tag, samples)
        for pair in bodies:
            for body in pair.values():
                assert body["editable"] == 10
                assert body["meshes"] == 0


@pytest.mark.parametrize("arm", ("vm", "three"))
def test_witness_must_stay_at_the_same_position(arm):
    rows, _ = api["movement"](source(arm=arm), arm == "vm", "hunt")
    rows[2]["two"]["z"] += 0.7
    with pytest.raises(ValueError, match="Observer also moved"):
        api["compare"](rows, arm == "vm")


def test_pose_packets_alone_do_not_demonstrate_movement():
    rows, _ = api["movement"](source(), False, "hunt")
    rows[3]["one"]["active"] = 0
    with pytest.raises(ValueError, match="visible parts"):
        api["compare"](rows, False)
    rows, _ = api["movement"](source(), False, "hunt")
    rows[1]["two"]["screen_y"] = 1.2
    with pytest.raises(ValueError, match="outside camera"):
        api["compare"](rows, False)


def test_drawn_and_received_positions_are_separate_measurements():
    rows, _ = api["movement"](source(), False, "hunt")
    rows[2]["two"]["z_peer"] = rows[1]["two"]["z_peer"]
    result = api["spans"](api["compare"](rows, False))[0]
    assert result["received"] > 1
    assert result["drawn"] < 0.1


def test_observers_drag_in_the_wrong_interval():
    load = source()
    events = load("hunt/player-2/events.json")
    first = next(i for i, row in enumerate(events) if row.get("tag") == "peer-1")
    drag = dict(next(row for row in events if "stick" in row))
    drag["after"] = next(row["frame"] for row in events if row.get("tag") == "start")
    events.insert(first, drag)
    with pytest.raises(ValueError, match="moving player"):
        api["movement"](lambda name: events if "player-2" in name else load(name), False, "hunt")


def test_incomplete_connection_rejected():
    rows, _ = api["movement"](source(), False, "hunt")
    rows[1]["relay"]["clients"] = 1
    with pytest.raises(ValueError, match="connections"):
        api["compare"](rows, False)


def test_gesture_cannot_be_substituted_by_same_location_tap():
    load = source(arm="vm")
    log = load("hunt/guest.json")
    drag = next(a for s in log["steps"] for a in s["request"]["actions"] if a["op"] == "swipe")
    drag.update(to_x=drag["x"], to_y=drag["y"])
    with pytest.raises(ValueError, match="Missing drag"):
        api["movement"](lambda name: log if name.endswith("/guest.json") else load(name), True, "hunt")


def test_moving_crest_repeats_identify_each_editable_volume():
    load = source("e04", 9, "vm")
    results = api["crest_hits"](load)
    assert results["Sun"] == [9] * 10
    assert (min(results["Moon"]), max(results["Moon"])) == (2, 4)
    changed = load("crest-check/replay.csv")
    changed[0]["object"] = "Vale Moon Crest V4x1"
    with pytest.raises(ValueError, match="Unexpected token surface"):
        api["crest_hits"](lambda k: changed if k.endswith("replay.csv") else load(k))


def test_an_input_during_a_paired_capture_is_rejected():
    load = source(arm="vm")
    log = load("hunt/guest.json")
    target = next(s for s in log["steps"] if s["name"] == "peer-2-2")
    target["request"]["actions"].append({"op": "tap", "x": 72, "y": 160})
    with pytest.raises(ValueError, match="between paired captures"):
        api["movement"](lambda name: log if name.endswith("/guest.json") else load(name), True, "hunt")


def test_a_wave_from_each_phone_reaches_the_other_character():
    load = source("e04", 9, "three")
    waves = api["wave"](load)
    assert [r["player"] for r in waves] == [1, 2]
    for r in waves:
        assert r["control"] and r["sent"] and all(r["on_screen"])
        assert r["waving"][:2] == [False, True]
        assert abs(r["shoulder"][1] - r["shoulder"][0]) > 1
        assert abs(r["elbow"][1] - r["elbow"][0]) > 0.6
    events = load("wave/player-2/events.json")
    tap = next(e for e in events if e.get("control") == "#wave")
    tap["touch"] = [0, 0]
    with pytest.raises(ValueError, match="outside control"):
        api["wave"](lambda k: events if k == "wave/player-2/events.json" else load(k))


@pytest.mark.parametrize("turn", [9, 10])
def test_two_passengers_share_a_train_in_alderbeck(turn):
    trips = api["shared_train"](source("e04", turn, "three"))
    for i, trip in enumerate(trips, 1):
        for reading in trip:
            assert reading["trip"] == [i, i]
            assert reading["x"][0] == pytest.approx(reading["x"][1])
        assert trip[1]["moving"] == [True, True]
        assert trip[-1]["moving"] == [False, False]
    assert [t[-1]["x"] for t in trips] == [[-16.7, -16.7], [0, 0]]


@pytest.mark.parametrize("turn,tag", [(9, "trains"), (10, "trains-b")])
def test_brindle_vale_shares_positions_while_the_train_runs_locally(turn, tag):
    positions = api["separate_trains"](source("e04", turn, "vm"), tag)
    assert positions["board-2"][0] == [0, 0]
    assert positions["settled"][:3] == [[15, 0], [15, 0], [0, 15]]
    assert positions["caught-up"][0] == [15, 15]
    assert positions["leave-2"][-1] == [0, 0]


def test_first_round_retained_separately_from_fresh_play_again_check():
    hunt = api["hunt"]
    steps, after = hunt["report"](9, "vm", "hunt")
    assert [s["scores"] for s in steps] == [[1, 1], [2, 2]]
    assert after is None
    load = source("e04", 9, "vm")
    assert [r["stage"] for r in load("replay/pair.json")["readings"]] == ["start"]
    with pytest.raises(ValueError):
        hunt["progress"](load("replay/pair.json")["readings"], hosted=True)


def test_first_extra_ride_ends_before_boarding():
    vm = source("e04", 10, "vm")
    assert [r["stage"] for r in vm("trains/pair.json")["readings"]] == ["start"]
    steps = vm("trains/guest.json")["steps"]
    assert len(steps) == 7
    assert sum(bool(s.get("image_sha256")) for s in steps) == 4
    with pytest.raises(ValueError, match="Incomplete train observations"):
        api["separate_trains"](vm)
