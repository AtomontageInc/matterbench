"""Test that occupancy, starting, movement and rendering stay separate."""

from copy import deepcopy
import math
import runpy

import pytest

rides = runpy.run_path("phase2/audit_boarding.py")
measure = rides["summarize"]


def observation(t, x=0, z=0, aboard=True, running=True, op=None):
    reading = dict(
        x=x,
        y=3,
        z=z,
        yaw=0,
        actor_x=x,
        actor_y=3,
        actor_z=z,
        car_x=x,
        car_y=1,
        car_z=z,
        aboard=aboard,
        running=running,
    )
    return dict(
        elapsed=t,
        step=f"portrait-sample-{t}",
        args=dict(actions=[] if not op else [{"op": op}]),
        reading=reading,
    )


def test_boarding_jump_and_reset_excluded():
    data = measure(
        [
            observation(0, 200, aboard=False),
            observation(1, 2, running=False, op="tap"),
            observation(2, 5, 4, op="tap"),
            observation(3, 8, 8),
            observation(4, 200, aboard=False),
        ]
    )
    (ride,) = data["rides"]
    assert ride["samples"] == 3 and ride["running_samples"] == 2
    assert ride["simultaneous_displacement"]["common_m"] == 10
    assert ride["passenger_chords_m"] == ride["car_chords_m"] == 10
    assert len(data["inputs"]) == 2 and not data["unavailable"]


def test_camera_pan_and_motion_of_train_alone_are_not_a_ride():
    moved = observation(1, 40)
    moved["reading"]["actor_x"] = 0
    (ride,) = measure([observation(0), moved])["rides"]
    assert ride["simultaneous_displacement"]["common_m"] == 0
    assert ride["greatest_camera_offset_m"] == 40
    moved["reading"].update(actor_x=40, car_x=0)
    assert measure([observation(0), moved])["rides"][0]["simultaneous_displacement"]["common_m"] == 0


def test_separate_intervals_are_never_combined():
    steps = [
        observation(1, 0),
        observation(2, 3),
        observation(3, aboard=False),
        observation(4, 12),
        observation(5, 16),
    ]
    r = measure(steps)
    assert [v["simultaneous_displacement"]["common_m"] for v in r["rides"]] == [3, 4]
    del steps[2]["reading"]
    missing = measure(steps)
    assert missing["rides"] == r["rides"]
    assert missing["unavailable"] == [steps[2]["step"]]


def test_an_out_and_back_trip_reports_displacement_and_sum_of_chords():
    r = measure([observation(1), observation(2, 5), observation(3)])["rides"][0]
    assert r["passenger_chords_m"] == 10
    assert r["simultaneous_displacement"]["common_m"] == 5


def test_stopped_and_single_observations_are_insufficient():
    for rows in ([observation(0)], [observation(1, running=False), observation(2, 20, running=False)]):
        assert measure(rows)["rides"][0]["simultaneous_displacement"] is None
    assert not measure([observation(0, aboard=False)])["rides"]


@pytest.mark.parametrize(
    "field,value", [("aboard", "false"), ("running", 7), ("car_z", math.nan), ("actor_x", True)]
)
def test_wrong_state_is_not_a_measurement(field, value):
    sample = observation(1)
    sample["reading"][field] = value
    with pytest.raises(ValueError):
        measure([sample])


def test_duplicate_time_or_duplicate_name():
    original = observation(1)
    for k in ("elapsed", "step"):
        second = deepcopy(original)
        second.update({k: observation(2)[k]})
        with pytest.raises(ValueError):
            measure([original, second])


@pytest.mark.parametrize("x,z", [(-12, 0), (0, 12)])
def test_opposite_and_perpendicular_motion_cannot_look_like_a_shared_ride(x, z):
    end = observation(1, 12)
    end["reading"].update(actor_x=x, actor_z=z)
    (ride,) = measure([observation(0), end])["rides"]
    observed = ride["simultaneous_displacement"]
    assert observed["passenger_m"] == observed["car_m"] == 12
    assert observed["common_m"] == 0 and observed["passenger_along_car_m"] <= 0
    assert ride["car_distance_range_m"][1] > 12


@pytest.mark.parametrize("arm", ["vm", "three"])
def test_station_transect_keeps_misses_and_checks_the_ray(arm):
    line = dict(name="coach", begin=[0, 5, 0], end=[6, 5, 0], delta=[0, -5, 0], count=4)
    seq = rides["transects"]([line])
    assert [r[1] for r in seq] == [0, 2, 4, 6]
    records = []
    for group, x, y, z, dx, dy, dz in seq:
        h = dict(
            group=group,
            x=x,
            y=y,
            z=z,
            dx=dx,
            dy=dy,
            dz=dz,
            hit_x=str(x),
            hit_y="4",
            hit_z="0",
            distance="1",
        )
        h.update(
            kind="3",
            object="Coach",
            flag_editable="1",
            intersections="1",
            ordinal=4,
            mesh="body",
            geometry="box",
        )
        records.append(h)
    records[-1].update(hit_x="", hit_y="", hit_z="", distance="", kind="0", intersections="0")
    result = rides["surfaces"]([line], records, arm)["coach"]
    assert result["queries"] == 4 and result["hits"] == 3
    assert result["objects"] == ({"Coach": 3} if arm == "vm" else {"4": 3})
    assert result.get("editable_hits") == (3 if arm == "vm" else None)
    with pytest.raises(ValueError):
        rides["surfaces"]([line], records[:-1], arm)
    records[0]["x"] = 2.5
    with pytest.raises(ValueError):
        rides["surfaces"]([line], records, arm)


def test_empty_and_duplicate_station_scans_are_rejected():
    line = dict(name="track", begin=[0, 5, 0], end=[6, 5, 0], delta=[0, -5, 0], count=4)
    for attempt in (
        [],
        [line, line],
        [dict(line, count=1)],
        [dict(line, end=line["begin"])],
        [dict(line, delta=[0] * 3)],
    ):
        with pytest.raises(ValueError):
            rides["transects"](attempt)


def test_wheel_and_rod_are_distinct_from_body_travel():
    samples = [observation(0), observation(1, 10)]
    for i, step in enumerate(samples):
        v = step["reading"]
        v.update(
            wheel_x=v["car_x"] - 5.67,
            wheel_right_x=1 - i,
            wheel_right_y=i,
            linkage_x=v["car_x"] + 0.292 * (1 - i),
            linkage_y=1 + 0.292 * i,
            linkage_z=0,
        )
    wheel = measure(samples)["wheel"]
    assert wheel["distinct_directions"] == 2
    assert wheel["max_axle_error_m"] < 1e-8 and wheel["max_rod_error_m"] < 1e-8
    v["linkage_x"] += 0.15
    assert measure(samples)["wheel"]["max_rod_error_m"] == pytest.approx(0.15)
    v["wheel_right_y"] = 0
    with pytest.raises(ValueError):
        measure(samples)


def test_transitions_show_commands_and_dont_assume_them_between_observations():
    rows = [
        observation(0, aboard=False, running=False),
        observation(1, running=False, op="tap"),
        observation(2, 3, op="tap"),
        observation(3, 5),
        observation(4, 8, running=False),
        observation(5, 8, aboard=False, running=False, op="press"),
    ]
    changes = measure(rows)["changes"]
    assert [(c["changes"], c["commands"]) for c in changes] == [
        (["board"], ["tap"]),
        (["start"], ["tap"]),
        (["stop"], []),
        (["leave"], ["press"]),
    ]
    rows[1]["status"] = "missing"
    assert measure(rows)["changes"] == changes[2:]
    rows[1].pop("status")
    rows[2]["args"]["actions"] = []
    assert measure(rows)["changes"][1]["commands"] == []


coach = runpy.run_path("phase2/audit_coach.py")


def test_triangle_height_and_ray_outside_vehicle():
    triangle = [[0, 1, 0], [1, 1, 0], [0, 2, 1]]
    assert coach["vertical_hit"](triangle, 0.2, 0.3) == pytest.approx(1.3)
    assert coach["vertical_hit"](triangle, 0.2, 0.8) == pytest.approx(1.8)
    with pytest.raises(ValueError):
        coach["vertical_hit"](triangle, 0.2, 0.82)
    with pytest.raises(ValueError):
        coach["vertical_hit"]([[0, 1, 0], [0, 1, 0], [1, 2, 0]], 0.5, 0)


def test_same_downward_ray_meets_static_wire_before_the_moving_roof():
    line = dict(name="car", begin=[0, 5, 0], end=[0.5, 5, 0], count=2, delta=[0, -5, 0])
    rays = rides["transects"]([line])
    records = []
    surfaces = []
    for name, x, y, z, dx, dy, dz in rays:
        records.append(
            dict(
                group=name,
                x=x,
                y=y,
                z=z,
                dx=dx,
                dy=dy,
                dz=dz,
                hit_x=x,
                hit_y=4,
                hit_z=z,
                distance=1,
                ordinal=7,
                face=10,
                mesh="body",
                geometry="box",
                intersections="2",
            )
        )
        surfaces.append(
            [dict(ordinal=k, face=10, point=[x, h, z], distance=y - h) for k, h in [(7, 4), (8, 3)]]
        )
    before = dict(
        mesh_count=12,
        car_z=0,
        faces=[
            dict(ordinal=k, face=10, on_car=k == 8, triangle=[[0, h, 0], [1, h, 0], [0, h, 1]])
            for k, h in [(7, 4), (8, 3)]
        ],
    )
    after = deepcopy(before)
    after["car_z"] = -20
    for v in after["faces"][1]["triangle"]:
        v[2] -= 20
    survey = dict(rays=rays, surfaces=surfaces, limit_per_ray=4)

    def audit():
        return coach["layers"](survey, records, [line], before, after)

    result = audit()
    assert result["car_heights_m"] == [3, 3] and result["fixed_first"] == 2
    assert result["max_vertex_residual_m"] == 0 and result["car_change_z_m"] == -20
    after["faces"][0]["triangle"][1][2] -= 5
    assert audit()["max_vertex_residual_m"] == 5
    surfaces[0][1]["point"][1] = 3.1
    with pytest.raises(ValueError):
        audit()


def test_empty_car_requires_a_call_and_no_passenger():
    steps = [
        observation(i, z=0, aboard=False, running=i == 1, op="tap" if i == 1 else None) for i in range(3)
    ]
    before, after = [dict(step=steps[i]["step"], car_z=-10 * i) for i in (0, 2)]
    for i, s in enumerate(steps):
        s["reading"].update(
            stop_index=int(i == 2), car_z=-10 * i, offer=["Call train", "", "Board train"][i]
        )

    def visit():
        return coach["movement"](dict(steps=steps), "portrait", before, after)

    assert visit()["max_player_shift_m"] == 0
    steps[1]["reading"]["aboard"] = True
    with pytest.raises(ValueError):
        visit()
    steps[1]["reading"]["aboard"] = False
    steps[1]["args"]["actions"] = []
    with pytest.raises(ValueError):
        visit()


@pytest.mark.parametrize("arm,end", [("vm", 30.871), ("three", 20.0)])
def test_archived_ride_reconciles_keyboard_and_phone_commands(arm, end):
    root = rides["HERE"] / "results"
    logs = rides["inspect"](root, 4, arm)
    desktop = logs["ride/desktop"]
    (result,) = desktop["rides"]
    assert result["simultaneous_displacement"]["common_m"] == pytest.approx(end, abs=0.001)
    assert result["car_distance_range_m"] == pytest.approx(
        [0.58, 0.58] if arm == "vm" else [2.317, 2.317], abs=0.001
    )
    if arm == "vm":
        assert desktop["wheel"]["max_rod_error_m"] < 0.001
        assert desktop["wheel"]["distinct_directions"] >= 5
    else:
        assert result["car_chords_m"] == pytest.approx(40, abs=0.001)
        assert result["greatest_camera_offset_m"] > 7
    for device in ["portrait", "landscape"]:
        assert not logs["phone/" + device]["rides"]
        for run in ["accelerated"] if arm == "vm" else ["accelerated", "precise"]:
            trial = logs[run + "/" + device]
            assert trial["rides"][0]["simultaneous_displacement"]["common_m"] >= 8
            for event in ["board", "start", "leave"]:
                assert any(x["commands"] == ["tap"] and x["changes"] == [event] for x in trial["changes"])
    marks = rides["station"](root, 4, arm)
    if arm == "vm":
        assert marks["wheel"]["objects"]["Vale Marigold Pines"] == 10
        assert sum(marks["near-" + k]["hits"] for k in ["lower", "axle", "upper"]) == 65
    else:
        assert marks["platform1"]["hits"] == marks["platform2"]["hits"] == 15
        assert marks["canopy1"]["hits"] == marks["canopy2"]["hits"] == 9
        assert marks["car"]["hits"] == 19


def test_wire_stays_while_the_empty_vehicle_moves():
    rows = coach["inspect"](coach["HERE"] / "results", 4)
    for device in ["portrait", "landscape"]:
        for folder in ["summon", "summon-b"]:
            assert rows[folder + "/" + device] == {"unavailable": True}
        original = rows["summon-c/" + device]
        assert (
            original["faces_unavailable"]
            and original["stops"] == [0, 1]
            and original["max_player_shift_m"] < 0.01
        )
        row = rows["summon-measure/" + device]
        assert row["fixed_first"] == row["rays"] == row["car_hits"] == 19
        assert row["stops"] == [0, 1] and row["car_change_z_m"] == pytest.approx(-20)
        assert row["max_vertex_residual_m"] < 0.001 and row["max_player_shift_m"] < 0.01
        assert row["fixed_faces"] == 2 and row["car_faces"] == 6
