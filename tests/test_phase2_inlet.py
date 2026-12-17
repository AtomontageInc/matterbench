"""Cross-check the V03 fishing villages using the recorded input and geometry."""

from pathlib import Path
import runpy

import pytest

api = runpy.run_path("phase2/audit_inlet.py")
data = Path("phase2/results/v03/01")


def test_outside_camera_and_side_wall_are_not_room_entries():
    pier = [0, 4]
    site = dict(x=0, z=0, depth=4, width=6, yaw=0, door=[0, 2], key="shop", name="Shop")
    plan = dict(square=[0, 3], pier=pier, sites=[site])

    def entry(positions):
        rows = [dict(x=x, z=z, frame=i) for i, (x, z) in enumerate(positions)]
        return api["doors"](rows, plan)["shop"]

    assert entry([pier, (0, 2.1)])["inside"] == []
    assert entry([pier, (2, 3), (2, 0)])["inside"] == []
    assert entry([pier, (0, 1.9), (0, 0.8)])["inside"] == [(2, 1.2)]


def test_camera_distances_must_match_stream_and_event_order():
    labels = "walk map orbit back reset".split()
    raw = [(0, 1, 6), (0, 1, 2), (0, 5, 0), (3, 5, 0), (0, 1, 2), (0, 1, 6)]
    frames = [dict(frame=i, x=x, y=y, z=z) for i, (x, y, z) in enumerate(raw)]
    summary = {k: dict(frame=i, eye=raw[i]) for i, k in enumerate(labels, 1)}
    summary.update(motion_m=3, return_error_m=0, reset_error_m=0)
    files = {"walk/overview.json": summary, "walk/route.csv": frames}
    assert api["orbit"](files.__getitem__, "walk") == [3, 0, 0]
    frames.append(frames[-1])
    with pytest.raises(ValueError, match="camera frames"):
        api["orbit"](files.__getitem__, "walk")
    frames.pop()
    summary["motion_m"] = 10
    with pytest.raises(ValueError, match="Coordinate mismatch"):
        api["orbit"](files.__getitem__, "walk")
    summary["motion_m"] = 3
    summary["back"]["frame"] = 2
    with pytest.raises(ValueError, match="No matching view"):
        api["orbit"](files.__getitem__, "walk")


def test_pivot_and_water_surface_do_not_prove_a_hull():
    sites = [dict(x=x, z=1) for x in (4, 8, 12)]
    plan = dict(water=2, boats=sites)
    rows = []
    rays = []
    for i, site in enumerate(sites, 1):
        for t in (0, 1):
            rows.append(dict(boat=i, seconds=t, y=2.2, up_x=0, up_y=1, up_z=0, active=1, bodies=1, **site))
        for name, n in (("deck", 5), ("hull", 4)):
            for offset in range(n):
                rays.append(
                    dict(
                        group=f"boat{i}-{name}",
                        x=site["x"] + offset / 10,
                        z=1,
                        hit_y="2" if name == "hull" else "2.3",
                    )
                )
    files = {"server/moorings.csv": rows, "native/landmarks.csv": rays}

    def inspect():
        return api["boats"](files.__getitem__, plan, True)

    result = inspect()
    assert len(result) == 3 and all(item["deck"] == 5 and item["hull"] == 0 for item in result)
    rows[0]["up_y"] = 2
    with pytest.raises(ValueError, match="orientation"):
        inspect()
    rows[0]["up_y"] = 1
    rays[0]["x"] += 5
    with pytest.raises(ValueError, match="outside boat station"):
        inspect()
    rays[0]["x"] -= 5
    rays[0]["x"] = rays[1]["x"]
    with pytest.raises(ValueError, match="Repeated boat sample"):
        inspect()
    rays[0]["x"] = sites[0]["x"]
    rays.pop()
    with pytest.raises(ValueError, match="Incomplete boat samples"):
        inspect()


def test_checked_walks_and_touch_entries(capsys):
    api["read_pair"](data)
    report = capsys.readouterr().out
    assert report.count("11/11 roof or wall rays above ground") == 9
    assert "Watch light   9/11 roof or wall rays above ground" in report
    read = api["A"]["evidence"](data / "three", "v03")
    gaps = api["tower"](read, read("walk/plan.json"))
    assert all(0.002 < gap < 0.004 for gap in gaps)
    assert "53/54" in report and "118 of 133" in report
    assert "26/27   eye segments with hits 2" in report
    assert "12/12   eye segments with hits 0" in report
    assert "158/173 intermediate probes" in report
    assert "91/102 intermediate probes" in report
    assert report.count("sampled support interval") == 13
    assert "142/143   eye segments with hits 3" in report
    assert "lower surfaces near the feet 1/1" in report
    assert "366/366   eye segments with hits 0" in report
    assert report.count("touch walk inside   hall") == 2
    assert report.count("touch walk inside   net, tea") == 2
    assert report.count("hits above water at deck 5/5 and sides 4/4") == 6
    assert report.count("reset error 0.000 m") == 3


def test_pier_scan_keeps_every_miss():
    read = api["A"]["evidence"](data / "vm", "v03")
    assert api["planks"](read) == [20, 20, 20, 10, 11, 10, 10]
    assert api["planks"](read, "orchard") == [11, 11, 10, 10, 19, 11]

    def shortened(key):
        value = read(key)
        return value[1:] if key == "planks/locations.json" else value

    with pytest.raises(ValueError, match="Pier scan"):
        api["planks"](shortened)
