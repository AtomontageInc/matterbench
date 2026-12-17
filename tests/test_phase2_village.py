"""Independent checks for the observed walks through the V01 village pair."""

import math
from pathlib import Path
import runpy
import shutil

import pytest

api = runpy.run_path("phase2/audit_village.py")
data = Path("phase2/results/v01/01")


def room():
    # A rotated doorway at (4, 5), facing east. The room extends westward.
    return dict(x=1, z=5, depth=6, width=5, yaw=math.pi / 2, key="market", door=[4, 5])


def track(*pairs):
    return [dict(frame=i, x=x, z=z) for i, (x, z) in enumerate(pairs)]


def test_front_entry_is_distinct_from_approach_and_side_entry():
    enter = api["entrance"]
    site = room()
    assert enter(track((7, 5), (4.13, 5)), site)["inside"] == []
    assert enter(track((7, 5), (3.8, 5)), site)["inside"] == []
    assert enter(track((3, 1), (3, 5)), site)["inside"] == []
    assert enter(track((6, 7), (2, 7), (2, 5)), site)["inside"] == []
    assert enter(track((6, 5), (2, 5)), site)["inside"] == [(1, 2.0)]
    assert enter(track((6, 5), (2, 5), (1, 8), (2, 5)), site)["inside"] == [(1, 2.0)]
    assert enter(track((6, 5), (2, 5), (6, 5), (1, 5)), site)["inside"] == [(1, 2.0), (3, 3.0)]
    with pytest.raises(ValueError, match="Door centre"):
        enter(track((6, 5), (2, 5)), dict(site, door=[1, 8]))


def test_raw_floor_and_clearance_cannot_be_substituted():
    points = [dict(frame=1, x=2, y=1, z=3), dict(frame=2, x=3, y=1, z=3)]
    p = [dict(frame=i, x=i + 1, foot_y=1, z=3, hit_y=level) for i, level in enumerate(["1.0", ""], 1)]
    raw = [
        dict(group="foot-" + str(i), x=i + 1, y=1.65, z=3, dx=0, dy=-1.4, dz=0, hit_y=item["hit_y"])
        for i, item in enumerate(p, 1)
    ]
    raw.append(dict(group="head-1", x=2, y=2.62, z=3, dx=1, dy=0, dz=0, hit_y="2.62"))
    support = api["support"]
    counts, hits = support(points, p, raw, 1.62)
    assert (counts["observed"], counts["within_30cm"], counts["no_hit"]) == (2, 1, 1)
    assert hits == ["head-1"]
    with pytest.raises(ValueError, match="differs from raw ray"):
        support(points, [p[0], dict(p[1], hit_y="1.0")], raw, 1.62)
    with pytest.raises(ValueError, match="clearance rays"):
        support(points, p, raw[:-1], 1.62)
    with pytest.raises(ValueError, match="Coordinate mismatch"):
        support(points, p, [*raw[:2], dict(raw[2], dx=0.2)], 1.62)


def test_camera_must_agree_with_the_walk():
    check = api["check_positions"]
    points = [dict(frame=i, x=i, y=1, z=0, seconds=i + 1) for i in range(2)]
    stream = [dict(p, y=2.62) for p in points]
    assert check(points, stream, 1.62, False)["length_m"] == 1
    assert check(points, dict(steps=[dict(reading=r) for r in stream]), 1.62, True)["length_m"] == 1
    with pytest.raises(ValueError, match="Coordinate mismatch"):
        check([points[0], dict(points[1], z=2)], stream, 1.62, False)
    with pytest.raises(ValueError, match="time order"):
        check(points[::-1], stream, 1.62, False)
    with pytest.raises(ValueError, match="No recorded camera"):
        check(points, dict(steps=[dict(reading=stream[0]), {}]), 1.62, True)


def test_recorded_walks(capsys, tmp_path):
    api["read_v01"](data)
    report = capsys.readouterr().out
    assert report.count("Floor within 30 cm") == 2
    assert report.count("roof or wall rays above ground") == 10
    for arm, tag in (("vm", "native"), ("three", "walk")):
        folder = tmp_path / arm
        (folder / tag).mkdir(parents=True)
        shutil.copyfile(data / arm / "result.json", folder / "result.json")
        (folder / tag / "plan.json").write_text("{}")
        with pytest.raises(ValueError, match="Evidence mismatch"):
            api["evidence"](folder, "v01")(tag + "/plan.json")


def test_distinct_berths_and_motion_are_separate():
    plan = dict(water=-3, boats=[dict(x=i, z=1) for i in range(3)])
    rows = [
        dict(boat=i + 1, x=i, z=1, seconds=t, y=-3 + t * 0.04 * i, active=1, bodies=1)
        for t in (0, 1)
        for i in range(3)
    ]
    result = api["moorings"](rows, plan)
    assert result[0]["high"] == result[0]["low"] == 0
    assert result[1]["high"] == pytest.approx(0.04)
    assert result[2]["active"] == 2
    with pytest.raises(ValueError, match="Coordinate mismatch"):
        api["moorings"]([dict(rows[0], x=1), *rows[1:]], plan)
    with pytest.raises(ValueError, match="time order"):
        api["moorings"](rows[::-1], plan)
    with pytest.raises(ValueError, match="three different"):
        api["moorings"](rows, dict(plan, boats=plan["boats"][:1] * 3))


def test_a_deeper_hit_must_come_from_the_same_point_under_the_first_hit():
    check = api["layers_below"]
    point = dict(frame=6, x=7, y=1, z=2)
    probes = [dict(hit_y=1.6)]
    top, ground = dict(point, hit_y=1.6), dict(point, hit_y=1.04)
    assert check([point], probes, [0], [top]) == []
    assert check([point], probes, [0], [top, ground]) == ["6"]
    assert check([point], probes, [0], [top, dict(ground, hit_y=0.1)]) == []
    with pytest.raises(ValueError, match="frames"):
        check([point], probes, [0], [dict(top, frame=3)])
    with pytest.raises(ValueError, match="Coordinate mismatch"):
        check([point], probes, [0], [top, dict(ground, z=3)])
    with pytest.raises(ValueError, match="heights"):
        check([point], probes, [0], [ground, top])


def test_plank_offsets_and_extra_probes_are_bound_to_the_actual_walk():
    load = api["evidence"](data / "vm", "v01")
    pts = load("guest/positions.csv")
    samples = api["batch"](load, "guest-check/between")
    misses = api["between_samples"](pts, samples)
    assert len(samples) == 248 and len(misses) == 2
    with pytest.raises(ValueError, match="Missing intermediate"):
        api["between_samples"](pts, samples[1:])
    check = api["deck_interval"]
    for miss, width in zip(misses, [20, 19]):
        rows = load(f"deck/{miss['group']}.csv")
        assert check(miss, rows) == width
        with pytest.raises(ValueError, match="Wrong order"):
            check(miss, rows[::-1])
        with pytest.raises(ValueError, match="Coordinate mismatch"):
            check(dict(miss, z=float(miss["z"]) + 0.25), rows)
        assert check(miss, [dict(r, hit_y="") for r in rows]) is None
        rows[46]["hit_y"] = "-2"
        assert check(miss, rows) == 0
