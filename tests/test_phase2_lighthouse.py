"""Cross-check the L01 measurements against both the observations and the independent review."""

import csv
from pathlib import Path
import runpy
import shutil

import pytest

api = runpy.run_path("phase2/audit_lighthouse.py")
routes = api["ROUTES"]
data = Path("phase2/results/l01/01")


def test_walk_and_support(capsys):
    api["read_l01"]()
    out = capsys.readouterr().out
    assert "26.000°/s" in out and "25.783°/s" in out
    assert "45/48" in out and "108/108" in out and "192/200" in out
    assert "23/48" in out and "48/48" in out
    assert "359.85°" in out and "358.95°" in out


def test_recheck_voxel_seams():
    rows = api["evidence"](data / "vm")
    stair = rows("climb/stairs-support.csv")
    probes = rows("treads/gaps.csv")
    assert api["gaps"](stair, probes) == [(768, -4, 3), (1302, -6, 1), (1482, -1, 6)]
    other = [dict(p, x=20) if p["group"] == "g768-along-0" else p for p in probes]
    with pytest.raises(ValueError, match="different location"):
        api["gaps"](stair, other)
    with pytest.raises(ValueError, match="reproduce"):
        api["gaps"](stair, probes[1:])


@pytest.mark.parametrize("arm", ["vm", "three"])
def test_verify_gallery_coordinates_and_evidence_bytes(arm, tmp_path):
    root = data / arm
    rows = api["evidence"](root)
    walk = rows("climb/positions.csv")
    track = rows("climb/gallery.csv")
    assert api["gallery"](walk, track)["closure_m"] < 0.25
    with pytest.raises(ValueError, match="end of the walk"):
        api["gallery"](walk, track[:-1])
    copy = tmp_path / arm
    (copy / "climb").mkdir(parents=True)
    shutil.copyfile(root / "result.json", copy / "result.json")
    with (copy / "climb/gallery.csv").open("w", newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=track[0])
        writer.writeheader()
        writer.writerows(track[:-1])
    with pytest.raises(ValueError, match="Evidence mismatch"):
        api["evidence"](copy)("climb/gallery.csv")
