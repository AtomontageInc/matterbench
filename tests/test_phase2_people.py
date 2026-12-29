"""Motion, sightlines and simultaneous observations in E05."""

import math
import runpy

import pytest

api = runpy.run_path("phase2/audit_people.py")


def sample(serial, x=0, z=-6, hit="body", active=True, arm="vm", eye=0):
    center = [x, 1, z]
    ray = dict(target=center, first=hit)
    if hit in ["body", "other"]:
        ray["hit"] = [eye + (x - eye) * 0.93, 1, z * 0.93]
    person = dict(
        name="Walker",
        active=active,
        position=center,
        voxels=int(arm == "vm"),
        meshes=int(arm == "three"),
        triangles=20 * int(arm == "three"),
        rays=[ray],
    )
    return dict(
        shot=f"sample-{serial}",
        seconds=serial,
        camera=dict(eye=[eye, 1, 0], right=[1, 0, 0], up=[0, 1, 0], forward=[0, 0, -1], scale=[1, 1]),
        actors=[person],
    )


def report(*samples, arm="vm"):
    return api["summarize"](dict(arm=arm, samples=samples), arm)


@pytest.mark.parametrize("arm", ["vm", "three"])
def test_distinguish_camera_pan_occlusion_and_walking(arm):
    poses = [
        sample(i, k, arm=arm, hit=h)
        for i, (k, h) in enumerate([(0, "body"), (1, "other"), (3, "body"), (5, "miss")])
    ]
    r = report(*poses, arm=arm)["people"]["Walker"]
    assert r["unobstructed"] == 2 and r["active"] == r["projected"] == 4
    assert r["active_span_m"] == 5 and r["unobstructed_span_m"] == r["fixed_eye_span_m"] == 3
    r = report(sample(0, arm=arm), sample(1, eye=2, arm=arm), arm=arm)["people"]["Walker"]
    assert r["unobstructed"] == 2 and r["active_span_m"] == 0 and r["fixed_eye_span_m"] is None


def test_partial_evidence_keeps_inactive_behind_camera_and_offscreen_cases():
    r = report(sample(0, z=5), sample(1, active=False), sample(2, x=11), sample(3, hit="unavailable"))[
        "people"
    ]["Walker"]
    assert r["observations"] == 4 and r["active"] == 3 and r["unobstructed"] == 0
    assert r["projected"] == 1 and r["fixed_eye_span_m"] is None


def test_compare_pairs_at_shared_times_only():
    rows = [sample(i, i) for i in range(4)]
    for i, x in enumerate([2, 4, 4, 5]):
        other = sample(i, x, hit="other" if i == 1 else "body", active=i != 3)["actors"][0]
        rows[i]["actors"].append(dict(other, name="Seller"))
    pair = report(*rows)["pairs"][0]
    assert pair["active"] == 3 and pair["unobstructed"] == 2
    assert pair["separation_change_m"] == 1 and pair["clear_separation_change_m"] == 0
    rows[0]["actors"].pop()
    assert report(*rows)["pairs"][0]["clear_separation_change_m"] is None


def test_dont_mix_native_and_mesh_evidence():
    assert report(sample(0, arm="three"))["people"]["Walker"]["active"] == 0
    assert report(sample(0), arm="three")["people"]["Walker"]["active"] == 0


def test_repeated_observations_and_unrelated_hits_are_rejected():
    with pytest.raises(ValueError):
        report(sample(0), sample(0))
    with pytest.raises(ValueError):
        report(sample(3), sample(2))
    row = sample(0)
    row["actors"].append(row["actors"][0])
    with pytest.raises(ValueError):
        report(row)
    for position in ([1, 1, -5], [0, 1, 5], [0, 1, -9], [math.nan, 0, -4]):
        row = sample(1)
        row["actors"][0]["rays"][0]["hit"] = position
        with pytest.raises(ValueError):
            report(row)


def test_invalid_projection_and_nonphysical_counts():
    row = sample(0)
    row["camera"]["right"] = [0, 1, 0]
    with pytest.raises(ValueError):
        report(row)
    row = sample(0)
    row["actors"][0]["voxels"] = -2
    with pytest.raises(ValueError):
        report(row)
    row = sample(0, hit="unknown")
    with pytest.raises(ValueError):
        report(row)


def test_e05_repeated_rays_keep_the_original_queries():
    root = api["HERE"] / "results"
    results = api["recheck"](root, 5)
    assert len(results) == 13 and all(len(series) == 6 for series in results.values())
    heads = {k: v for k, v in results.items() if "-head-" in k}
    assert len(heads) == 7
    assert sum(set(v) == {None, "Vale Remy Head"} for v in heads.values()) == 5
    assert sum(set(v) == {None} for v in heads.values()) == 2
    assert results["cross-foot-672"] == ["Vale Apple Bridge"] * 6
    assert results["cross-foot-678"] == ["Vale Orchard Lane"] * 6
    assert results["lanes-foot-1470"] == ["Vale Lanes"] * 6


def test_recast_omissions_and_probe_changes_are_rejected():
    recalculate = api["repeat_rays"]

    def modify(originals, plan, recasts):
        with pytest.raises(ValueError):
            recalculate(originals, plan, recasts[:-1])
        q = plan["queries"]
        with pytest.raises(ValueError):
            recalculate(originals, dict(plan, queries=q[1:]), recasts)
        x = q[0][1]
        q[0][1] += 1
        with pytest.raises(ValueError, match="moved"):
            recalculate(originals, plan, recasts)
        q[0][1] = x
        recasts[0][0]["x"] = "10"
        with pytest.raises(ValueError, match="segment"):
            recalculate(originals, plan, recasts)

    folder = api["HERE"] / "results" / "e05" / "05" / "vm"
    load = api["load_evidence"](folder, "e05", 5)
    originals = {}
    for route in ["lanes", "cross", "passage"]:
        parts = sorted((folder / route).glob("route-rays-*.csv"), key=lambda p: int(p.stem.split("-")[-1]))
        originals[route] = (
            load(route + "/positions.csv"),
            [row for path in parts for row in load(route + "/" + path.name)],
        )
    modify(originals, load("revisit/plan.json"), [load(f"revisit/repeat-{i}.csv") for i in range(1, 7)])


def test_e05_bridge_visitor_and_editor_are_separate():
    audit = api["inspect"](api["HERE"] / "results", 5, "vm")
    guest, editor = audit["residents"], audit["residents-server"]
    assert guest["observations"] == 19 and editor["observations"] == 22
    assert len(guest["people"]) == 5
    assert guest["people"]["Pip"]["active_span_m"] == pytest.approx(22.54, abs=0.006)
    assert all(r["unobstructed_span_m"] is None for r in guest["people"].values())
    assert editor["people"]["Alba"]["unobstructed"] == 1
    assert editor["people"]["Alba"]["unobstructed_span_m"] is None
    pair = next(p for p in editor["pairs"] if p["names"] == ["Otto", "Pip"])
    assert pair["unobstructed"] == 6 and pair["clear_separation_change_m"] == pytest.approx(
        7.226, abs=0.001
    )


def test_mixed_component_counts_and_unrelated_poses_are_rejected():
    row = sample(1)
    actor = row["actors"][0]
    part = dict(part="coat", position=actor["position"], forward=[1, 0, 0], active=1, volume=1, meshes=0)
    actor["parts"] = [part]
    assert report(row)["people"]["Walker"]["active_span_m"] is None
    for changes in ({"volume": 0}, {"position": [90, 1, 1]}, {"active": 0}, {"forward": [0, 0, 0]}):
        actor["parts"] = [dict(part, **changes)]
        with pytest.raises(ValueError):
            report(row)


def test_e05_four_people_in_aldersee():
    series = api["inspect"](api["HERE"] / "results", 5, "three")["residents"]
    assert series["observations"] == 25
    assert set(series["people"]) == {"Otto", "Lina", "Mira", "Emil"}
    assert all(person["active"] == 25 for person in series["people"].values())
    assert series["people"]["Mira"]["fixed_eye_span_m"] == pytest.approx(9.737, abs=0.001)
    pair = next(p for p in series["pairs"] if p["names"] == ["Mira", "Otto"])
    assert pair["unobstructed"] == 13
    assert pair["clear_separation_change_m"] == pytest.approx(8.324, abs=0.001)


def test_e05_fixed_controls_in_both_execution_contexts():
    controls = api["static_controls"](api["HERE"] / "results", 5)
    assert controls["server-a"] == controls["server-b"] == {"roof": 15, "deck": 5, "air": 0}
    assert controls["guest-a"] == controls["guest-b"] == {"roof": 0, "deck": 0, "air": 0}
    fetch = api["load_evidence"](api["HERE"] / "results" / "e05" / "05" / "vm", "e05", 5)
    guest, server = [fetch(f"ray-controls/fields-{side}.csv") for side in ["guest", "server"]]
    assert len(guest) == len(server) == 89
    assert {row["part"] for row in guest} == {row["part"] for row in server}
    assert all(r["object"] == r["voxelData"] == "present" for r in guest + server)
    assert all(r["data"] == "nil" and r["hasAnyVoxels"] == "error" for r in guest)
    assert all(r["data"] == "present" and r["hasAnyVoxels"] == "true" for r in server)
