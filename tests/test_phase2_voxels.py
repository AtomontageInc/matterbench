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


def test_resident_timing_and_medium_are_separate(tmp_path, capsys):
    parts = tmp_path / "native/parts.csv"
    parts.parent.mkdir()
    parts.write_text("part,volume,nonempty,editable,meshes\nUma Coat,1,1,1,0\nUma Head,1,1,1,0\n")
    people = tmp_path / "residents/people.csv"
    people.parent.mkdir()
    # A missing sample would still move the character. Count only active poses.
    # A later mesh contradicts an earlier native volume for the same part.
    people.write_text(
        "name,clock,x,y,z,part,voxel,meshes,active\n"
        "Uma,1,0,1,0,Coat,1,0,1\nUma,1,0,2,0,Head,1,0,1\n"
        "Uma,2,3,1,4,Coat,1,0,1\nUma,2,3,2,4,Head,0,1,1\n"
        "Uma,3,99,1,0,Coat,1,0,0\n"
    )
    manifest = {"native/parts.csv": "p", "residents/people.csv": "r"}
    doc = {"review": {"evidence_digest": manifest}}
    api["moving_residents"](tmp_path, doc, manifest, "vm")
    output = capsys.readouterr().out
    assert "5.000 m" in output and "1/2 parts matched" in output
    people.write_text(
        "name,clock,x,y,z,triangles,visible_rays\n"
        "Uma,0,0,1,0,100,2\nUma,1,0,1,0,100,2\nUma,2,12,1,0,100,0\n"
    )
    api["moving_residents"](tmp_path, doc, manifest, "three")
    output = capsys.readouterr().out
    assert "0.000 m" in output and "2 visible ray samples" in output


def test_native_moving_residents(capsys):
    api["inspect"](ROOT / "e03/05/vm", "e03", 5, "vm")
    output = capsys.readouterr().out
    assert output.count("8/8 parts matched") == 4
    assert "13.269 m" in output and "18.184 m" in output


def test_walk_and_later_visibility_are_distinct(capsys):
    api["inspect"](ROOT / "e03/05/three", "e03", 5, "three")
    output = capsys.readouterr().out
    assert "194/194 clear eye segments during the walk" in output
    assert "191/194 clear eye segments after the walk" in output


def test_day_night_observations_in_each_layout(capsys):
    for arm in ("vm", "three"):
        api["inspect"](ROOT / ("e03/06/" + arm), "e03", 6, arm)
    text = capsys.readouterr().out
    assert text.count("63 active lamps, sun elevation -23°") == 2
    assert text.count("0 active lamps, sun elevation 39°") == 4
    assert text.count("sun intensity 0.49, sky light 0.35") == 2
    assert text.count("sun intensity 2.03, sky light 1.72") == 4


def test_both_guests_contribute(capsys):
    for arm in ("three", "vm"):
        api["inspect"](ROOT / ("e03/07/" + arm), "e03", 7, arm)
    out = capsys.readouterr().out
    for count, occurrences in ((0, 4), (1, 4), (2, 2)):
        assert out.count(f"counts {count} / {count}    agree True    distinct roles True") == occurrences
    assert out.count("2 relay clients, visible counts") == 5
    assert out.count("moon z -1.63 / -1.63 m") == 1

    events = api["read"](ROOT / "e03/07/vm/hunt/guest.json")["steps"]
    takes = [e for e in events if e["name"].startswith("take-")]
    assert [e["request"]["player"] for e in takes] == [1, 2]
    assert all(t["request"]["actions"][0]["op"] == "tap" for t in takes)
    for player, goal in [(1, "Sun"), (2, "Moon")]:
        web = api["read"](ROOT / f"e03/07/three/hunt/player-{player}/events.json")
        assert [e["label"] for e in web if e.get("control") == "#collect"] == ["Collect " + goal]


def test_walk_from_original_town_to_three_new_interiors(capsys):
    for arm in ("three", "vm"):
        api["inspect"](ROOT / ("e03/08/" + arm), "e03", 8, arm)
    out = capsys.readouterr().out
    assert "quay    306/310 supported within 30 cm" in out
    assert "135/135 foot-level samples supported within 30 cm" in out
    assert out.count("upper hits 5/5") == 6
    assert "81.67 m horizontally, maximum step 0.27 m" in out
    assert "69.85 m horizontally, maximum step 0.72 m" in out


@pytest.mark.parametrize("arm", ["vm", "three"])
def test_witness_tracks_both_guests_after_separation(arm):
    readings = api["read"](ROOT / f"e03/09/{arm}/hunt/pair.json")["readings"]
    report = api["moving_peers"](readings, arm)
    assert all(r["distance_m"] > 1 for r in report)
    assert all(r["paired_samples"] == r["active_samples"] == 2 for r in report)
    assert all(r["received_error_m"] < 0.001 and r["rendered_error_m"] < 0.001 for r in report)
    first = next(r for r in readings if r["stage"] == "peer-1")
    first["two"]["x_peer"] += 1
    first["two"]["visible"] = 0
    changed = api["moving_peers"](readings, arm)
    assert changed[0]["active_samples"] == 1 and changed[0]["rendered_error_m"] > 0.99
    assert changed[0]["received_error_m"] < 0.001
    assert changed[1] == report[1]
    with pytest.raises(ValueError, match="Incomplete walk"):
        api["moving_peers"]([r for r in readings if r["stage"] != "peer-4"], arm)


@pytest.mark.parametrize("n", [7, 8, 9, 10])
def test_replay_preserves_order_of_each_phone(n):
    player = runpy.run_path("phase2/play_hunt.py")
    folder = ROOT / f"e03/{n:02d}/three/hunt"
    records = api["read"](folder / "pair.json")["readings"]
    tracks = [api["read"](folder / f"player-{i}/events.json") for i in [1, 2]]
    plan = player["schedule"](tracks, records)
    assert list(plan) == [r["stage"] for r in records]
    assert [i for events in plan.values() for i, e in events if "touch" in e] == [0, 1]
    if n >= 9:
        assert [
            i
            for stage, events in plan.items()
            if stage.startswith("peer-")
            for i, e in events
            if "stick" in e
        ] == [0, 0, 1, 1]
    with pytest.raises(ValueError, match="Mismatched checkpoints"):
        player["schedule"]([tracks[0], tracks[1][:-1]], records)


def test_final_town_decorations_and_retention(capsys):
    for arm in ("vm", "three"):
        api["inspect"](ROOT / ("e03/10/" + arm), "e03", 10, arm)
    text = capsys.readouterr().out
    assert "daybreak    5/5 hits, 5 editable" in text
    assert "festival-pole    6/6 hits, 6 editable" in text
    assert "marigold    5/5 hits" in text and "bluebell    5/5 hits" in text
    assert text.count("91 active lamps, sun elevation -19°") == 2
    assert text.count("collect-2       counts 2 / 2") == 2
    vm, web = stats["compare"](ROOT, ["e03"])["creations"]
    assert (vm["retained"], vm["previous"]) == (78, 78)
    assert (web["retained"], web["previous"]) == (87, 87)
    for result in (vm, web):
        assert result["pending"] == 1
        assert result["world_verified"] == result["world_applicable"] == 13
    assert not vm["complete"] and web["complete"]


def test_festival_rejects_repeated_and_reversed_probes():
    rows = api["rows"](ROOT / "e03/10/vm/native/extra-0.csv")
    samples = [r for r in rows if r["group"] == "daybreak"]
    samples[0]["dy"] = "17"
    with pytest.raises(ValueError, match="direction"):
        api["festival"](rows, "vm")
    samples[0].update(samples[1])
    with pytest.raises(ValueError, match="origins"):
        api["festival"](rows, "vm")
