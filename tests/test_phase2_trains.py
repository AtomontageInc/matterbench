"""An animated train, a moving camera and a moving passenger are separate observations."""

import runpy

import pytest

api = runpy.run_path("phase2/audit_trains.py")


def trip():
    return [
        dict(
            seconds=i,
            x=x,
            z=26.62,
            train_x=x,
            train_z=26.5,
            camera_x=x,
            camera_z=26.62,
            outside="False",
            boarded="True",
            running=str(i == 1),
            visible="True",
            mesh_count=2,
            triangles=240,
        )
        for i, x in enumerate((0, -5, -12))
    ]


def test_running_train_with_passenger():
    obs = api["journey"](trip(), False)
    assert obs["common_m"] == 12 and obs["running"] == 1
    assert obs["largest_gap_m"] == pytest.approx(0.12)
    reverse = [dict(p, x=-p["x"], train_x=-p["train_x"], camera_x=-p["camera_x"]) for p in trip()]
    assert api["journey"](reverse, False)["common_m"] == 12


@pytest.mark.parametrize(
    "changes",
    [
        {"train_x": 0},
        {"x": 0},
        {"train_z": 46},
        {"visible": "False"},
        {"triangles": 0},
        {"running": "False"},
        {"boarded": "False"},
        {"camera_x": 0},
    ],
)
def test_unconfirmed_motion(changes):
    assert api["journey"]([dict(r, **changes) for r in trip()], False)["common_m"] == 0


def test_missing_or_unordered_samples():
    assert api["journey"]([], False)["common_m"] == 0
    with pytest.raises(ValueError):
        api["journey"](trip()[::-1], False)
    with pytest.raises(ValueError):
        api["journey"]([dict(r, x="nan") for r in trip()], False)


@pytest.mark.parametrize("layout", ["desktop", "portrait", "landscape"])
@pytest.mark.parametrize("turn", [4, 5, 6, 7, 8, 9, 10])
def test_departure_and_joint_motion_in_both_received_builds(layout, turn):
    root = api["HERE"] / "results/e04" / f"{turn:02d}"
    load = api["checks"]["evidence"]
    for arm, distance, gap in (("vm", 15, 0.19), ("three", 16.7, 0.12)):
        open_record = load(root / arm, "e04", turn)
        if arm == "vm":
            actions, obs = api["guest"](open_record, layout)
            assert actions == ["board", "start-train", "get-off"]
        else:
            actions, obs = api["browser"](
                open_record, layout, "ride" if layout == "desktop" else "controls"
            )
            if layout == "desktop":
                assert actions == ["e", "v", "e", "v", "f", "r"]
            else:
                assert actions.count("#action") == 3 and actions.count("#changeView") == 2
                assert "#leave" in actions
        assert obs["running"] >= 1
        assert obs["common_m"] == pytest.approx(distance)
        assert obs["largest_gap_m"] == pytest.approx(gap, abs=0.001)
        rays = open_record("native/station.csv" if arm == "vm" else "ride-desktop/station.csv")
        assert len(rays) == 54 and all(r["hit_y"] for r in rays)
        if arm == "vm":
            assert all(r["flag_editable"] == "1" for r in rays)


@pytest.mark.parametrize("layout", ["portrait", "landscape"])
@pytest.mark.parametrize("turn", [4, 5, 6, 7, 8, 9, 10])
def test_empty_train_reaches_waiting_passenger(layout, turn):
    root = api["HERE"] / "results/e04" / f"{turn:02d}"
    load = api["checks"]["evidence"]
    rows = load(root / "vm", "e04", turn)("halt/travel.csv")
    call = [r for r in rows if r["step"].startswith(layout + "-")]
    waiting, moving, arrived = call[-3:]
    assert float(moving["ride"]) == 6 and float(arrived["service"]) == 1
    assert float(waiting["train_x"]) < float(moving["train_x"]) < float(arrived["train_x"])
    assert float(arrived["train_x"]) == pytest.approx(15)
    for k in ("actor_x", "actor_z"):
        assert len({r[k] for r in (waiting, moving, arrived)}) == 1
    read = load(root / "three", "e04", turn)
    rows = read(f"controls-{layout}/travel.csv")
    events = read(f"controls-{layout}/events.json")
    tap = next(e for e in events if e.get("label") == "Call train" and e.get("touch"))
    trip = [row for row in rows if int(row["frame"]) >= tap["after"]]
    assert int(trip[0]["frame"]) == tap["after"] and trip[0]["action"] == "Call train"
    assert any(r["running"] == "True" for r in trip)
    assert all(r["boarded"] == "False" for r in trip)
    assert float(trip[0]["train_x"]) == 0
    assert float(trip[-1]["train_x"]) == pytest.approx(-16.7)
    assert trip[-1]["action"] == "Board train"
    for k in ("x", "z"):
        values = [float(r[k]) for r in trip]
        assert max(values) - min(values) < 0.01
