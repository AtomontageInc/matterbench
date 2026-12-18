"""Independent arithmetic and conservative accounting for post-run observations."""

import math
import runpy

import pytest

api = runpy.run_path("phase2/audit_contacts.py")


def observed():
    return dict(
        starts=[[1, 0], [2, 4]],
        before=[0, 0],
        after=[0, 0],
        max_shift=5,
        max_points=2,
        moves=3,
        two_moves=2,
        ends=2,
        cancels=0,
        untrusted=1,
        scroll_events=2,
    )


def test_scroll_back_and_observer_failure():
    measure = api["events"]
    record = observed()
    assert measure(record)["max_scroll_px"] == 5
    assert measure(record)["two_contact_moves"] == 2
    assert measure({"unavailable": "Error"}) is None
    assert measure(None) is None
    record.update(starts=[], moves=0, max_points=0, two_moves=0, ends=0, untrusted=0)
    assert measure(record)["max_contacts"] == 0


@pytest.mark.parametrize(
    "change",
    (
        dict(two_moves=4),
        dict(max_points=1),
        dict(starts=[[1, 2], [2, 1]]),
        dict(max_shift=-1),
        dict(untrusted=True),
    ),
)
def test_inconsistent_events(change):
    with pytest.raises(ValueError):
        api["events"](observed() | change)


@pytest.mark.parametrize("arm,scale", [("vm", 1), ("three", math.pi / 180)])
def test_two_finger_and_blocked_gesture(arm, scale):
    def row(name, op, x=0, y=0, yaw=179):
        return dict(
            step="portrait-" + name,
            args=dict(actions=[{"op": op}] if op else []),
            reading=dict(x=x, y=y, z=0, yaw=yaw * scale),
        )

    steps = [
        row("load0", None),
        row("walk-turn", "swipe", 3, 4, -179),
        row("release", None, 3, 4, -179),
        row("overview", "tap", 3, 12),
        row("reset", "tap", 3, 12),
    ]
    book = dict(
        arm=arm,
        steps=steps,
        portrait=dict(
            net_change_m=5,
            post_release_m=0,
            turn_degrees=2,
            reset_error_m=round(math.sqrt(153), 4),
            overview_elevation_delta_m=12,
        ),
    )
    records = [
        dict(step="portrait-walk-turn", windows={"player": observed()}),
        dict(
            step="portrait-reset",
            windows={
                "host": observed() | dict(starts=[[1, 0]], moves=0, two_moves=0, max_points=1, ends=1)
            },
        ),
    ]
    result = api["summary"](book, records, "portrait")
    assert result["reset_error_m"] > 12
    assert result["observations"]["portrait-reset"]["player"] is None
    assert result["observations"]["portrait-reset"]["host"]["starts"] == [1]
    with pytest.raises(ValueError, match="Unmatched"):
        api["summary"](book, records + records, "portrait")
    book["portrait"]["turn_degrees"] = 358
    with pytest.raises(ValueError, match="turn_degrees"):
        api["summary"](book, records, "portrait")


@pytest.mark.parametrize("layout,xy", [("portrait", [89, 595]), ("landscape", [102, 225])])
def test_successful_swipe_then_visible_obstruction(layout, xy):
    folder = api["HERE"] / "results/e05/02/vm"
    load = api["evidence"](folder, "e05", 2)
    item = api["inspect"](folder, 2)[layout]
    assert item["net_change_m"] > 5 and item["turn_degrees"] > 24
    assert item["reset_error_m"] == 0 and item["post_release_m"] == 0
    assert item["reset_notice"]["stick_xy"] == xy
    assert item["reset_notice"]["inside_after_reset"] is True
    mark = load("phone/covered.json")["annotations"][layout]
    book = load("phone/touch.json")
    with pytest.raises(ValueError, match="frame"):
        api["reset_overlay"](book, layout, dict(mark, sha256="0" * 64))
    with pytest.raises(ValueError, match="outside"):
        api["reset_overlay"](book, layout, dict(mark, interior_px=[0, 0, 500, 700]))
    edge = api["reset_overlay"](book, layout, dict(mark, interior_px=[0, 0, xy[0], xy[1]]))
    assert edge["inside_after_reset"] is False


@pytest.mark.parametrize("arm,target", [("vm", "player frame"), ("three", "walking pad")])
def test_supplement_does_not_confuse_a_hit_test_with_an_input(arm, target):
    sample = api["reset_targets"]
    book = {
        "arm": arm,
        "portrait": {"width": 300, "height": 450},
        "steps": [
            {"step": "portrait-walk-turn", "args": {"actions": [{"op": "swipe", "x": 100, "y": 400}]}}
        ],
    }
    item = dict(
        step="portrait-reset",
        centre=[100, 400],
        controls=target,
        origin=[0, 0],
        points=[[100, 400, False], [76, 400, False], [124, 400, True], [100, 376, True], [100, 424, True]],
    )
    reading = sample(book, "portrait", [item])
    assert reading["reachable"] == 3 and reading["centre_reachable"] is False
    assert sample(book, "portrait", []) is None
    assert sample(book, "portrait", [dict(item, unavailable="No frame")]) is None
    with pytest.raises(ValueError, match="Unmatched"):
        sample(book, "portrait", [dict(item, centre=[111, 420])])
    with pytest.raises(ValueError, match="Repeated"):
        sample(book, "portrait", [item, item])
    item["points"][1][-1] = 1
    with pytest.raises(ValueError, match="hit test"):
        sample(book, "portrait", [item])


def test_first_interruption_and_resumed_landscape_are_distinct():
    folder = api["HERE"] / "results/e05/03/vm"
    data = api["inspect"](folder, 3)
    assert data["portrait"]["net_change_m"] == 0
    portrait = data["portrait"]["observations"]["portrait-walk-turn"]
    assert portrait["host"]["two_contact_moves"] == 12 and portrait["player"]["starts"] == []
    assert not data["portrait"]["after_reset"]["centre_reachable"]
    assert data["landscape"]["unavailable"] == "Missing layout"
    assert data["landscape"]["observations"] == {}
    retry = data["landscape-resume"]
    assert retry["net_change_m"] == pytest.approx(5.5642, abs=0.0002)
    assert retry["observations"]["landscape-walk-turn"]["player"]["two_contact_moves"] == 7
    assert retry["after_reset"]["reachable"] == 0
    assert "landscape-resume" not in api["inspect"](folder.parent / "three", 3)


def example_notice():
    (x, y) = (82, 602)
    offsets = [(0, 0), (-24, 0), (24, 0), (0, -24), (0, 24)]
    swipe = dict(op="swipe", x=x, y=y, to_x=x, to_y=y - 54, steps=6, ms=670, hold_ms=1880)
    steps = [dict(step="portrait-walk-turn", args=dict(actions=[{**swipe, "x2": 197}]))]
    targets = []
    for i, label in enumerate(["reset", "attempt-1", "attempt-2", "close-offer", "attempt-3"]):
        name = "portrait-" + label
        action = dict(op="tap", x=318, y=560) if i in (0, 3) else swipe.copy()
        steps.append(
            dict(
                step=name,
                elapsed=4 * i,
                reading=dict(x=1, y=4, z=2 if i == 4 else 6),
                args=dict(wait_ms=2470, actions=[action]),
            )
        )
        targets.append(
            dict(
                step=name,
                centre=[x, y],
                size=[390, 714],
                origin=[0, 130],
                elapsed_s=i * 4 + 0.01,
                controls="player frame",
                visible=i < 3,
                points=[[x + dx, y + dy, i >= 3] for dx, dy in offsets],
            )
        )
    book = dict(
        arm="vm",
        steps=steps,
        portrait=dict(width=390, height=714),
        additional=dict(portrait=dict(complete=True)),
    )
    return book, "portrait", targets, {}


def test_missing_touch_events_are_not_silent_players():
    book, layout, targets, events = example_notice()
    report = api["notice_trial"](book, layout, targets, events)
    assert report["same_start"] and report["notice_closed"]
    assert [r["distance_m"] for r in report["attempts"]] == [0, 0, 4]
    assert all(r["player"] is None for r in report["attempts"])
    assert [p["reachable"] for p in report["targets"]] == [0, 0, 0, 5, 5]
    targets[-1]["visible"] = True
    assert not api["notice_trial"](book, layout, targets, events)["notice_closed"]
    book["additional"]["portrait"] = dict(complete=False, error="Not shown")
    assert api["notice_trial"](book, layout, targets, events) == dict(incomplete="Not shown")


@pytest.mark.parametrize("change", ["duration", "origin", "resize", "hit", "order", "wait", "close"])
def test_notice_comparison_rejects_mismatches(change):
    book, layout, targets, events = example_notice()
    if change == "duration":
        book["steps"][-1]["args"]["actions"][0]["hold_ms"] += 30
    elif change == "origin":
        targets[1]["origin"][1] += 12
    elif change == "resize":
        targets[-1]["size"][0] += 1
    elif change == "hit":
        targets[-1]["points"][1][1] += 1
    elif change == "order":
        targets.reverse()
    elif change == "wait":
        targets[1]["elapsed_s"] += 4
    elif change == "close":
        book["steps"].pop(-2)
    with pytest.raises(ValueError):
        api["notice_trial"](book, layout, targets, events)


def test_first_dark_walk_has_one_missing_listener_and_a_separate_repeat():
    folder = api["HERE"] / "results/e05/06/vm"
    data = api["inspect"](folder, 6)
    portrait = data["portrait"]["observations"]["portrait-light-walk"]
    assert portrait["host"]["moves"] == 5 and portrait["player"] is None
    assert "landscape-light-walk" not in data["landscape"]["observations"]
    extra = data["landscape-repeat"]["observations"]["landscape-light-walk"]
    assert extra["host"]["moves"] == 5 and extra["player"]["moves"] == 0
    assert extra["player"]["starts"] == []
    replay = api["inspect"](folder, 6, "accelerated")
    for layout in ("portrait", "landscape"):
        trial = replay[layout]["observations"][layout + "-light-walk"]
        assert trial["host"]["starts"] == [] and trial["player"]["moves"] > 0


@pytest.mark.parametrize("layout,metres", [("portrait", 4.972), ("landscape", 6.054)])
def test_close_notice_reaches_game_on_a_separate_daytime_visit(layout, metres):
    folder = api["HERE"] / "results/e05/06/vm"
    data = api["inspect"](folder, 6, "notice")
    assert "Close target unavailable" in data[layout]["notice"]["incomplete"]
    comparison = data[layout + "-follow-up"]["notice"]
    assert comparison["same_start"] and comparison["notice_closed"]
    assert [r["reachable"] for r in comparison["targets"]] == [0, 0, 0, 5, 5]
    attempts = comparison["attempts"]
    assert [r["host"]["moves"] for r in attempts] == [5, 5, 0]
    assert [r["player"]["moves"] for r in attempts] == [0, 0, 5]
    assert [r["distance_m"] for r in attempts] == pytest.approx([0, 0, metres], abs=0.0005)
