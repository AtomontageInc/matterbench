"""Public numerical replay and one-factor comparison invariants, without the private engine."""

from copy import deepcopy
import json
import subprocess
import sys

import pytest

from matterbench import hinge


def source():
    return json.loads((hinge.DEFAULT / "study.json").read_text())


def motion(key):
    return hinge.decode_csv((hinge.DEFAULT / f"{key}.csv").read_bytes())


def test_public_records_are_self_contained():
    rows = hinge.validate_study(hinge.DEFAULT, source(), media=True)
    assert rows["reference-60"]["measurement"]["peak_deg"] == pytest.approx(60.048661)
    assert rows["reference-35"]["measurement"]["peak_deg"] == pytest.approx(35.049227)
    assert rows["coarse-60"]["measurement"]["peak_deg"] == pytest.approx(60.100338)
    assert rows["reload-locked"]["measurement"]["faults"] == ["cannot_lift"]
    subprocess.run([sys.executable, "-IB", "matterbench/hinge.py", "--media"], check=True)


def test_independent_target_and_real_counterfactual():
    wide = motion("reference-60")
    assert hinge.recheck(wide, 60)["status"] == "pass"
    assert hinge.recheck(wide, 35)["faults"] == ["excess_travel"]
    assert hinge.recheck(motion("reference-35"), 60)["faults"] == ["insufficient_travel"]
    assert hinge.recheck(motion("unchanged-60"), 35)["faults"] == ["excess_travel"]
    assert motion("unchanged-60") != wide
    with pytest.raises(ValueError):
        hinge.recheck(wide, 90)


def test_missing_input_cannot_demonstrate_immobilization():
    locked = motion("locked-35")
    assert hinge.recheck(locked, 35)["faults"] == ["cannot_lift"]
    locked[43]["force"] = 0
    with pytest.raises(ValueError, match="drive"):
        hinge.recheck(locked, 35)
    with pytest.raises(ValueError, match="tick"):
        hinge.recheck(locked[:30] + locked[31:], 35)


def test_qualifying_impact_and_mount_are_required():
    rows = motion("reference-60")
    event = next(r for r in rows if r["pair_contact"])
    event["impulse_ns"] = 0
    assert hinge.recheck(rows, 60)["faults"] == ["no_strike"]
    event["impulse_ns"] = 2
    event["speed_m_s"] = 0.1
    assert hinge.recheck(rows, 60)["faults"] == ["no_strike"]
    event["speed_m_s"] = 2.5
    rows[2]["attachment_mm"] = 6.01
    rows[120]["plate_mm"] = 1.6
    assert hinge.recheck(rows, 60)["faults"] == ["plate_moved", "detached"]


@pytest.mark.parametrize("axis", hinge.AXES)
def test_one_parameter_at_a_time(axis):
    left = {key: key + "-01" for key in hinge.AXES + hinge.FIXED}
    left["platform"] = "Virtual Matter 79"
    right = {**left, axis: "Virtual Matter 80" if axis == "platform" else axis + "-02"}
    assert hinge.pair(axis, left, right) == {k: v for k, v in left.items() if k != axis}
    with pytest.raises(ValueError):
        hinge.pair(axis, left, left)
    for extra in set(left) - {axis}:
        with pytest.raises(ValueError):
            hinge.pair(axis, left, {**right, extra: "different version"})
        with pytest.raises(ValueError):
            hinge.pair(axis, left, {k: v for k, v in right.items() if k != extra})


def test_missing_duplicate_unverified_or_altered_records_fail_closed(tmp_path):
    doc = source()
    bad = deepcopy(doc)
    bad["traces"][0]["measurement"]["status"] = "unverified"
    with pytest.raises(ValueError, match="Different decision"):
        hinge.validate_study(hinge.DEFAULT, bad)
    with pytest.raises(ValueError, match="Repeated"):
        hinge.validate_study(hinge.DEFAULT, dict(doc, traces=doc["traces"] * 2))
    with pytest.raises(ValueError, match="Incomplete"):
        hinge.validate_study(hinge.DEFAULT, dict(doc, traces=[]))
    record = doc["traces"][0]
    name = record["id"] + ".csv"
    (tmp_path / name).write_bytes((hinge.DEFAULT / name).read_bytes() + b"\n")
    with pytest.raises(ValueError, match="Checksum"):
        hinge.check_trace(tmp_path, record)
    with pytest.raises(ValueError, match="Non-local"):
        hinge.read_file(tmp_path, "../study.json", "")


def test_iteration_and_native_bodies_required():
    original = source()
    for part in ("plate", "ring"):
        for key, bad in (("meshCount", 1), ("editable", False), ("voxels", False), ("hits", [])):
            changed = deepcopy(original)
            changed["native"]["astra-63"]["parts"][part][key] = bad
            with pytest.raises(ValueError, match="editable voxels"):
                hinge.validate_study(hinge.DEFAULT, changed)
    setup = original["runs"][0]["setup"]
    with pytest.raises(ValueError, match="iteration"):
        hinge.pair("platform", setup, {**setup, "platform": "Firefox"})
    with pytest.raises(ValueError, match="device"):
        hinge.validate_study(hinge.DEFAULT, dict(original, clients={**original["clients"], "browsers": []}))
