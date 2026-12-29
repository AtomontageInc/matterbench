"""Reproduce original E05 requests, including the two recording interruptions."""

from copy import deepcopy
import json
from pathlib import Path
import runpy

import pytest

root = Path("phase2/results")
pair = root / "e05/01"
audit = runpy.run_path("phase2/audit_results.py")
roads = runpy.run_path("phase2/audit_roads.py")
contact = runpy.run_path("phase2/audit_contacts.py")
compare = runpy.run_path("phase2/compare.py")


@pytest.mark.parametrize("arm,floor,actions", [("vm", 1582.704, 210), ("three", 1587.727, 102)])
def test_interrupted_recordings(arm, floor, actions):
    folder = pair / arm
    doc = json.loads((folder / "result.json").read_bytes())
    audit["verify_activity"](folder, doc)
    row = compare["request"](folder)
    assert row["creator_s_lower_bound"] and row["creator_s"] == floor and row["actions"] == actions
    assert row["partial_usage"] and row["exit"] is None and not row["deadline"]
    assert doc["interruption"]["final_tool"]["failed"] == (arm == "vm")
    assert doc["session"]["usage"] is None
    changed = deepcopy(doc)
    del changed["interruption"]
    with pytest.raises(ValueError, match="interruption"):
        audit["verify_interruption"](folder, changed)
    changed = deepcopy(doc)
    changed["session"]["exit"] = 0
    with pytest.raises(ValueError, match="final status"):
        audit["verify_interruption"](folder, changed)
    changed = deepcopy(doc)
    changed["session"]["ended"] += 10
    with pytest.raises(ValueError, match="tool time"):
        audit["verify_interruption"](folder, changed)


def test_separate_actor_and_browser_paths():
    runs = roads["inspect"](root, 1)
    for arm, tag, samples, legs, furthest in [
        ("vm", "lanes", 293, 292, 1.63),
        ("three", "network", 236, 174, 1.52),
    ]:
        row = runs[arm][tag]
        assert row["floor"]["within_30cm"] == row["walk"]["samples"] == samples
        assert row["segments"] == legs and not row["hits"]
        assert len(row["front_doors"]) == 5 and max(r["metres"] for r in row["front_doors"]) < furthest
    assert max(r["metres"] for r in runs["vm"]["circuit"]["front_doors"]) > 5
    assert runs["vm"]["walk"]["walk"]["net_displacement_m"] == pytest.approx(16.05, abs=0.01)
    assert runs["three"]["walk"]["walk"]["net_displacement_m"] == pytest.approx(20.37, abs=0.01)
    assert runs["vm"]["lanes"]["method"] == "separate simulated actor"
    assert runs["three"]["network"]["method"] == "keyboard"


def test_reassigned_ground_probes_do_not_prove_a_walk():
    load = roads["houses"]["evidence"](pair / "vm", "e05", 1)
    points = load("walk/positions.csv")
    rays = load("walk/route-rays.csv")
    rays[0]["x"] = str(float(rays[0]["x"]) + 1.2)
    with pytest.raises(ValueError, match="Recorded segment"):
        roads["verify_path"](points, rays, 1.65, "vm")


def test_host_overlay_and_replay_stay_separate():
    for arm in ("vm", "three"):
        for tag in ("phone", "accelerated"):
            report = contact["inspect"](pair / arm, 1, tag)
            for layout, stats in report.items():
                frames = stats["observations"][layout + "-walk-turn"]
                if (arm, tag, layout) == ("vm", "phone", "portrait"):
                    assert frames["host"]["two_contact_moves"] == 12
                    assert frames["player"]["max_contacts"] == 0 and stats["net_change_m"] == 0
                else:
                    assert frames["player"]["two_contact_moves"] > 0
                    assert stats["net_change_m"] > 5
                    assert frames["player"]["max_scroll_px"] == 0
                assert stats["turn_degrees"] > 24
                assert stats["reset_error_m"] == 0 and stats["overview_elevation_delta_m"] > 20


def test_recovery_visible_on_site():
    html, _ = runpy.run_path("website/preview.py")["build"]()
    page = html["phase2/results/e05/index.html"].decode()
    for part in (
        "ran out of disk space",
        "≥ 26m 22s",
        "≥ 26m 27s",
        'data-view="accelerated"',
        'data-view="guest"',
    ):
        assert part in page
    assert page.count("Recorder interrupted · disk full") >= 2
    assert 'id="guide-use"' in html["phase2/benchmarks/iterated-scene/index.html"].decode()


def test_second_pair_has_one_notice_tip_and_direct_view_links():
    html, _ = runpy.run_path("website/preview.py")["build"]()
    page = html["phase2/results/e05/index.html"].decode()
    stage = page.split('id="stage-2"', 1)[1].split("</article>", 1)[0]
    # The live editor advances. Exercise this pair both as latest and as archived.
    row = json.loads((root / "e05/02/vm/result.json").read_bytes())
    original = runpy.run_path("website/pages.py")["figure"](row, 2, ["arrival", "overview"])
    assert original.count("close the offer with its ×") == 1
    assert "tap its × to close it" not in original
    assert "The live editor serves the latest version." in stage
    assert "close the offer with its ×" not in stage
    for view in ("bridges", "inside", "approach", "reset", "accelerated"):
        assert f'data-view="{view}"' in stage
    assert 'href="/phase2/benchmarks/iterated-scene/#guide-e05-2"' in stage


def test_tunnel_release_includes_landing_and_interruption():
    html, _ = runpy.run_path("website/preview.py")["build"]()
    page = html["phase2/results/e05/index.html"].decode()
    stage = page.split('id="stage-3"', 1)[1].split("</article>", 1)[0]
    for view in ("tunnels", "stairs", "landing", "turn", "reset"):
        assert f'data-view="{view}"' in stage
    for name in (
        "phone/touch.json",
        "phone-resume/touch.json",
        "phone-resume/targets.json",
        "passage/positions.csv",
        "passage/overhead.csv",
    ):
        assert f'href="/phase2/results/e05/03/vm/{name}"' in stage
    assert 'href="/phase2/benchmarks/iterated-scene/#guide-e05-3"' in stage
    assert 'data-path-landscape="phone-resume/landscape-walk-turn.jpg"' in stage


@pytest.mark.parametrize(
    "arm,floor,actions,calls,pending",
    [("vm", 498.523, 41, 25, 3), ("three", 499.272, 40, 24, 0)],
)
def test_hunt_recording_uses_last_event_without_inventing_completions(arm, floor, actions, calls, pending):
    folder = root / "e05/07" / arm
    doc = json.loads((folder / "result.json").read_bytes())
    audit["verify_activity"](folder, doc)
    row = compare["request"](folder)
    receipt = doc["interruption"]
    assert row["creator_s_lower_bound"] and row["creator_s"] == floor
    assert row["exit"] is None and not row["deadline"] and row["partial_usage"]
    assert row["actions"] == actions
    assert receipt["last_recorded_event_s"] == floor
    assert receipt["tool_completions_in_stream"] == receipt["tool_records_on_bridge"] == calls
    assert len(receipt["pending_tool_starts"]) == pending
    assert receipt["final_tool"]["failed"] == (arm == "three")
    assert receipt["final_event"]["type"] == ("item.started" if arm == "vm" else "item.completed")
    last = receipt["final_tool"]
    changed = deepcopy(doc)
    changed["session"]["ended"] = last["started"] + last["duration_s"]
    with pytest.raises(ValueError, match="Last stream time"):
        audit["verify_interruption"](folder, changed)
    changed = deepcopy(doc)
    changed["session"]["actions"] += 1
    with pytest.raises(ValueError, match="Completed project calls"):
        audit["verify_interruption"](folder, changed)
    changed = deepcopy(doc)
    changed["session"]["timeout"] = True
    with pytest.raises(ValueError, match="final status"):
        audit["verify_interruption"](folder, changed)


def test_hunt_recording_notice_links_both_sources():
    html, _ = runpy.run_path("website/preview.py")["build"]()
    page = html["phase2/results/e05/index.html"].decode().split('id="stage-7"', 1)[1]
    episode = page.split("</article>", 1)[0]
    assert "Local storage filled again" in episode
    assert "≥ 8m 18s" in episode and "≥ 8m 19s" in episode
    for arm in ("three", "vm"):
        assert f"07/{arm}/recovery.json" in episode
    for link in (
        "07/vm/hunt/collect-1-1.jpg",
        "07/vm/hunt/guest.json",
        "07/vm/accelerated/illumination/portrait.json",
        "07/vm/accelerated-b/illumination/portrait.json",
        "07/three/pass-portrait-b/actions.json",
        "07/three/pass-landscape-b/actions.json",
    ):
        assert link in episode
