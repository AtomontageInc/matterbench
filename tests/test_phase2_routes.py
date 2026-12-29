"""Independent arithmetic checks on measured observations and simple edge cases."""

import csv
import json
import math
from pathlib import Path
import runpy

import pytest

api = runpy.run_path("phase2/routes.py")
C01 = Path("phase2/calibration")


def beam(angles, interval=0.5):
    return [
        {"seconds": n * interval, "dx": math.sin(math.radians(a)), "dz": math.cos(math.radians(a))}
        for n, a in enumerate(angles)
    ]


def test_reversal_and_heading_wrap():
    a = api["spin"](beam([170, -175, -160]))
    b = api["spin"](beam([170, -175, 170]))
    assert a["net_degrees_per_second"] == pytest.approx(30)
    assert a["at_least_one_second"] and b["travel_degrees"] == pytest.approx(30)
    assert b["net_degrees_per_second"] == pytest.approx(0)
    assert not api["spin"](beam([0, 5]))["at_least_one_second"]
    for bad in [beam([0, 180]), beam([0, 15], 0), beam([5, float("nan")]), beam([0])]:
        with pytest.raises(ValueError):
            api["spin"](bad)


def test_support_includes_misses_and_spaced_uses_observed_positions():
    samples = [dict(x=i / 2, foot_y=5, z=0, hit_y=v) for i, v in enumerate([5, 4.7, "", 5.31])]
    stats = api["support"](samples)
    assert stats["within_30cm"] == 2
    assert stats["outside_30cm"] == stats["no_hit"] == 1
    assert stats["inspect_indices"] == [2, 3]
    samples = [dict(x=x, y=0, z=0) for x in [0, 0.001, 0.1, 1, 1.9, 1.95, 2.1, 3]]
    assert api["spaced"](samples, 4) == [0, 3, 5, 7]
    assert api["spaced"](samples, 48) == list(range(8))
    with pytest.raises(ValueError):
        api["spaced"]([samples[1], samples[1]])


@pytest.mark.parametrize("arm", ["vm", "three"])
def test_offline_calibration_with_independent_formulas(arm):
    folder = C01 / arm
    pair = json.loads((C01 / "pair.json").read_text())[arm]
    with (folder / "support.csv").open(newline="") as f:
        probes = [dict(row, foot_y=row["y"]) for row in csv.DictReader(f)]
    with (folder / "route.csv").open(newline="") as f:
        route = list(csv.DictReader(f))
    evidence = json.loads((folder / "evidence.json").read_text())
    if arm == "vm":
        headings = [dict(seconds=t, dx=x, dz=z) for t, x, _, z in evidence["directions"]]
    else:
        headings = [
            dict(
                seconds=p["s"], dx=math.sin(float(p["beam_yaw_rad"])), dz=math.cos(float(p["beam_yaw_rad"]))
            )
            for p in route
        ]
    summary = api["support"](probes)
    assert summary["within_30cm"] == summary["distinct_locations"] == pair["support"]["within_30cm"] == 48
    assert api["walk"](route)["net_rise_m"] > 20
    measurement = api["spin"](headings)
    assert measurement["at_least_one_second"]
    assert measurement["net_degrees_per_second"] == pytest.approx(pair["avg_beam_deg_s"], abs=0.002)


def test_gallery_motion_uses_measured_world_center_and_detects_reversal():
    def point(a):
        return dict(x=8 + 4 * math.sin(math.radians(a)), y=13, z=-2 + 4 * math.cos(math.radians(a)))

    loop = [point(a) for a in range(90, 451, 15)]
    arc = api["circulation"](loop, (8, -2))
    assert arc["closure_m"] < 1e-7
    assert arc["net_degrees"] == pytest.approx(360)
    assert arc["min_radius_m"] == pytest.approx(4)
    back = api["circulation"](loop[:13] + loop[11::-1], (8, -2))
    assert back["travel_degrees"] == pytest.approx(360)
    assert back["net_degrees"] == pytest.approx(0)
    for bad in ([point(0)], [point(0), point(180)], [point(45), dict(x=8, y=12, z=-2)]):
        with pytest.raises(ValueError):
            api["circulation"](bad, (8, -2))


def test_support_samples_belong_to_the_recorded_route():
    samples = [dict(x=i, y=i / 4, z=0, frame=i + 10) for i in range(7)]
    hits = [dict(p, foot_y=p["y"], hit_y=p["y"]) for p in (samples[0], samples[3], samples[6])]
    assert api["supported_path"](samples, hits, 3)["within_30cm"] == 3
    for bad in (dict(z=10), dict(frame=20), dict(foot_y=5), dict(x=1)):
        with pytest.raises(ValueError):
            api["supported_path"](samples, [hits[0], dict(hits[1], **bad), hits[-1]], 3)
    with pytest.raises(ValueError):
        api["supported_path"](samples, hits, 4)
    with pytest.raises(ValueError):
        api["supported_path"](list(reversed(samples)), hits, 3)
