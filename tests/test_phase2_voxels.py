"""Verify the first native pair and distinguish measured hits from eligibility."""

from pathlib import Path
import runpy

import pytest

api = runpy.run_path("phase2/landmarks.py")
stats = runpy.run_path("phase2/compare.py")
ROOT = Path("phase2/results")
E03 = ROOT / "e03/01"


def test_first_native_pair(capsys):
    for arm in ("vm", "three"):
        api["inspect"](E03 / arm, "e03", 1, arm)
    text = capsys.readouterr().out
    assert text.count("Recorded decision    verified") == 2
    assert "coordinate discrepancy" not in text
    assert text.count("home1 ") == 2
    inventory = api["rows"](E03 / "vm/native/parts.csv")
    assert len(inventory) == 35
    assert sum(r["nonempty"] == "1" and r["editable"] == "1" for r in inventory) == 25
    assert all(r["meshes"] == "0" for r in inventory)
    samples = api["rows"](E03 / "vm/native/landmarks.csv")
    homes = [row for row in samples if row["group"].startswith("home")]
    assert len(homes) == 25
    assert all(r["kind"] == "3" and float(r["hit_y"]) > 4.9 for r in homes)
    assert sum(r["kind"] == "0" for r in samples if r["group"].startswith("wall")) == 8
    walls = api["rows"](E03 / "vm/native/beside-windows.csv")
    assert len(walls) == 20
    assert all(r["kind"] == "3" and r["flag_editable"] == "1" for r in walls)


def test_lot_coordinates_and_invalid_distances():
    vm = E03 / "vm"
    source = api["read"](vm / "source.json")
    samples = api["rows"](vm / "native/landmarks.csv")
    first = samples[0]
    with pytest.raises(ValueError, match="Outside ray length"):
        api["measured"](dict(first, distance="100"), "vm")
    with pytest.raises(ValueError, match="Nonfinite"):
        api["measured"](dict(first, z="nan"), "vm")
    with pytest.raises(ValueError, match="Spurious hit"):
        api["measured"](dict(first, kind="0"), "vm")
    # Keep every hit but move the same ray away from the building.
    samples[0] = dict(first, z="88")
    with pytest.raises(ValueError, match="Lot 1 samples"):
        api["town_sample"](vm, samples, source)


def test_sequence_unit_and_partial_unknowns(tmp_path):
    result = stats["compare"](ROOT, ["e03"], partial=True)
    records = result["requests"]
    assert len(records) % 2 == 0
    assert len(result["creations"]) == (2 if len(records) == 20 else 0)
    vm, three = records[:2]
    assert [r["verified"] for r in (vm, three)] == [3, 4]
    assert vm["touch"] == "partial" and three["touch"] == "verified"
    assert vm["world_verified"] == three["world_verified"] == 2
    assert vm["medium"] == three["medium"] == "verified"
    assert stats["exact_sum"]([12, None, 48]) is None
    with pytest.raises(ValueError, match="Wrong construction condition"):
        stats["request"](ROOT / "e01/01/vm")
    path = tmp_path / "activity.csv"
    path.write_text(
        "category,begin_s,end_s,status,cli_exit\n"
        "implement,1,6,completed,0\ninspect,4,8,completed,0\nbuild,9,13,failed,1\n"
    )
    actions = stats["activity"](tmp_path, 10)
    assert actions["tool_wall_s"] == 8
    assert actions["changes_after_inspection"] == actions["failure_actions"] == 1
