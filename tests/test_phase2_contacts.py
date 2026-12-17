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
