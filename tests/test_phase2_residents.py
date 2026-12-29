"""Distinguish walking residents from a camera pan, rigid followers and occlusion."""

import runpy

import pytest

api = runpy.run_path("phase2/audit_residents.py")


def samples():
    return [
        dict(
            shot=str(frame),
            clock=str(frame),
            name=name,
            part="Jacket",
            active="1",
            meshes="0",
            voxel="1",
            x=str(x),
            z="0",
            camera_x=str(frame * 4),
        )
        for frame in range(3)
        for name, x in [("A", frame), ("B", 2 - frame), ("C", frame + 5), ("D", 10)]
    ]


def test_independent_paths_and_rigid_pair():
    records, shifts = api["observe"](samples(), True)
    assert records["D"]["positions"] == 0
    assert records["A"]["observed_span"] == records["C"]["observed_span"] == 2
    assert shifts["A", "B"] == (3, 2)
    assert shifts["A", "C"] == (3, 0)
    assert api["observe"]([], False) == ({}, {})
    rotating = [
        dict(row, x=str(x), z=str(z))
        for row, (x, z) in zip(
            [r for r in samples() if r["name"] in ("A", "C")],
            [(0, 0), (1, 0), (1, 0), (1, 1), (2, 0), (1, 0)],
            strict=True,
        )
    ]
    assert api["observe"](rotating, True)[1]["A", "C"] == (3, 0)


@pytest.mark.parametrize("change", [{"active": "0"}, {"voxel": "0"}, {"meshes": "1"}])
def test_voxel_identity(change):
    rows = [dict(p, **change) for p in samples()]
    records, shifts = api["observe"](rows, True)
    assert records["A"]["positions"] == 2 and records["A"]["observed"] == 0
    assert shifts["A", "B"] == (0, 0)


def test_partial_visibility():
    rows = [
        dict(p, meshes="3", triangles="60", in_frustum="3", visible_rays="1" if p["clock"] != "2" else "0")
        for p in samples()
    ]
    records, shifts = api["observe"](rows, False)
    assert records["B"]["positions"] == 2 and records["B"]["observed_span"] == 1
    assert shifts["A", "B"] == (2, 2)
    for change in ({"in_frustum": "0"}, {"visible_rays": ".5"}, {"visible_rays": "4"}):
        with pytest.raises(ValueError):
            api["observe"]([dict(rows[0], **change)], False)


def test_repeated_out_of_order_or_mismatched_times():
    for rows in (
        samples()[::-1],
        samples() * 2,
        [samples()[0], dict(samples()[1], clock="2")],
        [dict(samples()[0], x="nan")],
    ):
        with pytest.raises(ValueError):
            api["observe"](rows, True)


def test_ground_below_dog_and_clear_when_it_moves():
    check = runpy.run_path("phase2/audit_town.py")["recheck_square"]
    query = ["foot-5", 0.1, 0.65, 3.8, 0, -1.4, 0]
    plan = {"queries": [query]}
    ray = dict(zip("group x y z dx dy dz".split(), query, strict=True))
    ray.update(face="17", hit_y="0.5")
    clear = dict(shot="arrival", order="0", group="foot-5", resident="", hit_y=".04", face="6")
    dog = dict(clear, shot="end", resident="Bramble", hit_y=".50004", face="17")
    under = dict(clear, shot="end", order="1")
    rows = [clear, dog, under, dict(clear, shot="later")]
    assert check([ray], plan, rows) == {"foot-5": "Bramble"}
    for change in ({"hit_y": ".51"}, {"face": "22"}, {"resident": ""}, {"order": "1"}):
        with pytest.raises(ValueError):
            check([ray], plan, [clear, dict(dog, **change), *rows[2:]])
    for changed in (rows[:-1], [clear, dog, rows[3]], [clear, dog, dict(under, hit_y="-.5"), rows[3]]):
        with pytest.raises(ValueError):
            check([ray], plan, changed)
    with pytest.raises(ValueError):
        check([dict(ray, x=1)], plan, rows)


@pytest.mark.parametrize(
    ("arm", "names", "count", "elapsed"),
    [("vm", {"Nell", "Bram", "Ida"}, 14, 95.26796), ("three", {"Lina", "Bea", "Otto", "Pip"}, 21, 46.75)],
)
def test_received_builds(arm, names, count, elapsed):
    root = api["HERE"] / "results/e04/05"
    load = api["checks"]["evidence"](root / arm, "e04", 5)
    rows = load("residents/people.csv")
    tracks, shifts = api["observe"](rows, arm == "vm")
    assert set(tracks) == names
    for metrics in tracks.values():
        assert metrics["samples"] == count and metrics["observed"] >= 8
        assert metrics["elapsed"] == pytest.approx(elapsed)
        assert metrics["observed_span"] > 14
    assert all(n >= 8 and variation > 6 for n, variation in shifts.values())
    if arm == "vm":
        assert len(rows) == 420
        assert all(p["active"] == p["voxel"] == "1" and p["meshes"] == "0" for p in rows)
        volumes = load("residents/residents.csv")
        assert len({p["part"] for p in volumes}) == 37
        assert all(p["editable"] == p["nonempty"] == "1" for p in volumes)
    else:
        check = runpy.run_path("phase2/audit_town.py")["recheck_square"]
        high = check(load("cross/route-rays.csv"), load("square/plan.json"), load("square/recheck.csv"))
        assert set(high) == {"foot-94", "foot-95", "foot-115", "foot-116"}
        assert set(high.values()) == {"Bramble"}


@pytest.mark.parametrize("tag,expected", [("cross", 5), ("passage", 3)])
def test_repeat_live_probes(tag, expected):
    town = runpy.run_path("phase2/audit_town.py")
    load = town["checks"]["evidence"](town["HERE"] / "results/e04/05/vm", "e04", 5)
    rays = town["checks"]["batch"](load, tag + "/route-rays")
    plan = load("clearance/plan.json")
    rows = load("clearance/replay.csv")
    evidence = town["repeat_guest"](rays, plan, rows, tag)
    assert len(evidence) == expected
    assert all(0 < passed <= total == 34 for passed, total, _ in evidence.values())
    if tag == "cross":
        assert "Vale Honeystone V4x1" in evidence["foot-473"][2]
    else:
        assert any("Vale Ida Face V4x1" in names for _, _, names in evidence.values())
    with pytest.raises(ValueError):
        town["repeat_guest"](rays, plan, rows[::-1], tag)


def test_sixth_walk_has_one_discrepancy_above_a_tenth_of_a_millimetre():
    checks = runpy.run_path("phase2/audit_town.py")
    load = api["checks"]["evidence"](api["HERE"] / "results/e04/06/three", "e04", 6)
    args = load("cross/route-rays.csv"), load("square/plan.json"), load("square/recheck.csv")
    observations = checks["square_observations"](*args)
    assert len(observations) == 5
    assert {name for name, _ in observations.values()} == {"Bramble"}
    high = {key: delta for key, (_, delta) in observations.items() if delta > 0.0001}
    assert set(high) == {"foot-116"}
    assert high["foot-116"] == pytest.approx(0.002116, abs=1e-6)
    with pytest.raises(ValueError, match="height"):
        checks["recheck_square"](*args)
