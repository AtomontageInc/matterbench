"""Public evidence must stand on its own. Never open a live project in this test file."""

from copy import deepcopy
import csv
import json
import math
from pathlib import Path
import subprocess
import sys

import pytest

from matterbench import model_trials as models

D = models.DEFAULT


def document():
    return json.loads((D / "models.json").read_bytes())


def original(k):
    return next(r for r in json.loads((D / "worlds.json").read_bytes())["runs"] if r["id"] == k)


def pick(doc, key):
    return next(r for r in doc["trials"] if r["id"] == key)


def table(name):
    with (D / (name + ".csv")).open() as f:
        return list(csv.DictReader(f, strict=True))


def test_model_cohort_and_shared_worlds():
    data = document()
    rows = models.validate(D, data, media=True)
    assert len(rows) == len({r["events_sha256"] for r in rows.values()}) == 11
    for task, (k, repeat) in models.PLATFORM_PAIRS.items():
        models.platform_pair(original(k), rows[repeat])
        attempts = [v for v in rows.values() if v["task"] == task]
        assert {r["model"] for r in attempts} == {v[0] for v in models.MODELS.values()}
        assert {r["branch"] for r in attempts} == {"release/iteration080"}
        assert {r["sdk_sha256"] for r in attempts} == {models.SDK}
        assert len({r["prompt_sha256"] for r in attempts}) == 4
        assert {r["brief_sha256"] for r in attempts} == {models.BRIEFS[task]}
    assert rows["claude-knocker"]["inputs_sha256"] == rows["qwen-knocker"]["inputs_sha256"] == models.SHARED
    assert {r["task"] for r in rows.values()} == {"knocker", "village", "lighthouse"}
    for check in ("matterbench/model_trials.py", "scripts/record_model_trials.py"):
        subprocess.run([sys.executable, "-IB", check], check=True)


@pytest.mark.parametrize(
    "factor,bad",
    [
        ("model", "other"),
        ("branch", "release/iteration079"),
        ("revision", "other"),
        ("cli", "codex-cli 0.180.0"),
        ("effort", "xhigh"),
        ("task", "lighthouse"),
        ("brief_sha256", models.BRIEFS["knocker"]),
        ("bridge_sha256", "b" * 64),
        ("condition", "indexed-v1"),
        ("guide_calls", 1),
        ("budget_s", 2200),
        ("guard_events", -1),
    ],
)
def test_platforms_keep_astra_and_frozen_condition(factor, bad):
    row = pick(document(), "astra-village")
    with pytest.raises(ValueError):
        models.validate(
            D,
            {
                **document(),
                "trials": [({**v, factor: bad} if v == row else v) for v in document()["trials"]],
            },
        )


@pytest.mark.parametrize(
    "issue",
    (
        "duplicate",
        "missing",
        "shared_session",
        "mixed",
        "renamed",
        "misassigned",
        "missing_origin",
        "server",
        "missing_hand",
        "qwen",
    ),
)
def test_unscheduled_trials_and_missing_or_unacknowledged_failures(issue):
    doc = document()
    if issue == "duplicate":
        doc["trials"].append(doc["trials"][0])
    if issue == "missing":
        doc["trials"].pop()
    if issue == "shared_session":
        doc["trials"][0]["events_sha256"] = doc["trials"][1]["events_sha256"]
    if issue == "mixed":
        doc["scope"] = "controlled"
    if issue == "renamed":
        doc["platform"] = "desktop"
    if issue == "misassigned":
        doc["platform_pairs"]["lighthouse"][0] = "l03"
    if issue == "missing_origin":
        del doc["guest_frames"]["v03"]["player.jpg"]
    if issue == "server":
        pick(doc, "claude-lighthouse")["server_tools_sha256"] = "a" * 64
    if issue == "missing_hand":
        pick(doc, "qwen-knocker")["inputs_sha256"] = "a" * 64
    if issue == "qwen":
        pick(doc, "qwen-village")["weights_sha256"] = "a" * 64
    with pytest.raises(ValueError):
        models.validate(D, doc)


def test_no_score_or_penalty_for_a_provider_quota_stop():
    data = document()
    models.check_unavailable(data)
    assert not any(t["model"] == models.FABLE for t in data["trials"])
    for field, value in (
        ("output_tokens", 1),
        ("score", 0),
        ("tool_calls", 1),
        ("status", "no_build"),
        ("not_started", []),
    ):
        edited = deepcopy(data)
        edited["unavailable"][0][field] = value
        with pytest.raises(ValueError):
            models.check_unavailable(edited)


def test_contact_input_does_not_certify_the_motion():
    trials = document()
    opus = pick(trials, "claude-knocker")
    tests = opus["control_tests"]
    models.check_controls(tests, True)
    assert opus["status"] == "unverified"
    assert opus["measurements_started"] == 0
    assert tests["portrait"]["fingers"] == 2
    assert not tests["desktop"]["audit_pass"]
    assert tests["desktop"]["actions"]["mouse"]["held"]
    assert tests["desktop"]["actions"]["mouse"]["released"]
    assert tests["desktop"]["actions"]["mouse"]["held_deg"] < 5
    with pytest.raises(ValueError):
        models.check_controls({**tests, "desktop": {**tests["desktop"], "audit_pass": True}}, True)
    with pytest.raises(ValueError):
        models.check_controls({"portrait": tests["portrait"]}, True)
    with pytest.raises(ValueError):
        models.check_controls(tests, False)
    models.check_controls(pick(trials, "qwen-knocker")["control_tests"], False)


def test_incomplete_video_preserves_independent_motion_check():
    data = document()
    sonnet = pick(data, "sonnet-knocker")
    assert sonnet["status"] == "incomplete"
    assert sonnet["trace"]["measurement"]["status"] == "pass"
    assert sonnet["edit"] == "skipped"
    assert sonnet["measurements_started"] == 1
    with pytest.raises(ValueError):
        models.verify_hinge(D, {**sonnet, "status": "pass"}, False)
    with pytest.raises(ValueError):
        models.verify_hinge(D, {**sonnet, "edit": "pass"}, False)
    with pytest.raises(ValueError):
        models.verify_hinge(D, {**sonnet, "recovery": {**sonnet["recovery"], "bakes": 2}}, False)
    data["lift_views"]["sonnet-knocker"]["frames"]["released"]["wait_ms"] = 1999
    with pytest.raises(ValueError, match="guest lift"):
        models.validate(D, data)


def test_matching_poses_and_frame_access(tmp_path):
    row = pick(document(), "claude-lighthouse")
    for field in ("overview.jpg", "player.jpg", "arrival.jpg", "walk.jpg"):
        bad = deepcopy(row)
        bad["frames"][field]["wait_ms"] = 1999
        with pytest.raises(ValueError, match="Unsettled"):
            models.verify_world(D, bad, original("l02"), False)
    with pytest.raises(ValueError, match="Unexpected evidence"):
        models.checked(tmp_path, Path("..") / "other", "0" * 64)
    row["measurements"]["../secret.csv"] = "0" * 64
    with pytest.raises(ValueError, match="measurement name"):
        models.verify_world(D, row, original("l02"), False)


def test_cannot_score_missing_build_or_unmeasured_edit():
    row = pick(document(), "claude-village")
    for field in ("play", "frames", "checks"):
        bad = deepcopy(row)
        bad.update(
            status="no_build",
            play=None,
            frames={},
            note="No output",
            checks=dict.fromkeys(row["checks"], "unverified"),
        )
        bad[field] = row[field]
        with pytest.raises(ValueError, match="missing build"):
            models.verify_world(D, bad, original("v03"), False)
    case = pick(document(), "qwen-knocker")
    with pytest.raises(ValueError, match="gate"):
        models.verify_hinge(D, dict(case, status="unverified", edit="pass"), False)


def test_host_limit_cannot_award_any_guest_credit_or_replace_player_images():
    original_row = pick(document(), "sonnet-lighthouse")
    models.check_host_incident(original_row)
    row = deepcopy(original_row)
    row.update(play=None, guest_pending=True)
    for k in (
        "visits",
        "guest_build",
        "guest_revision",
        "path_sessions",
        "patch_comparison",
        "host_recheck",
    ):
        row.pop(k, None)
    row["frames"] = {name: row["frames"][name] for name in ("overview.jpg", "arrival.jpg", "first.jpg")}
    row["measurements"] = {
        f: row["measurements"][f]
        for f in ("sonnet-lighthouse-" + k + ".csv" for k in ("parts", "inventory", "landmarks", "stairs"))
    }
    keys = ("spin", "enter", "stairs", "balcony", "touch")
    row["checks"].update(dict.fromkeys(keys, "unverified"))
    models.check_host_incident(row)
    for key in keys:
        with pytest.raises(ValueError, match="Unobserved guest"):
            models.check_host_incident(dict(row, checks={**row["checks"], key: "verified"}))
    with pytest.raises(ValueError, match="Unobserved guest"):
        models.check_host_incident(
            dict(row, frames={**row["frames"], "player.jpg": row["frames"]["overview.jpg"]})
        )
    with pytest.raises(ValueError, match="Missing host"):
        models.check_host_incident(dict(row, host_incident={}))
    with pytest.raises(ValueError, match="Unrelated host"):
        models.check_host_incident(dict(row, id="claude-lighthouse"))


def test_host_camera_recheck_rejects_mismatched_player_or_build():
    row = pick(document(), "sonnet-lighthouse")
    data = {k: table(row["id"] + "-" + k) for k in ("visits", "cameras")}
    models.check_recovered_camera(row, data)
    with pytest.raises(ValueError, match="inventory change"):
        models.check_recovered_camera(
            {**row, "host_recheck": {**row["host_recheck"], "recovered_objects": 71}}, data
        )
    with pytest.raises(ValueError, match="Missing displayed"):
        models.check_recovered_camera(row, {**data, "cameras": data["cameras"][:-1]})
    for key, value in (
        ("client", row["guest_build"]),
        ("active_camera", "0"),
        ("play_camera", "0"),
        ("active_object", "0"),
        ("starter_active", "0"),
        ("editing", "1"),
        ("input_enabled", "0"),
        ("displayed_y", "0"),
        ("direction_x", "0.95"),
        ("frame", "-1"),
        ("session", "wrong"),
    ):
        changed = deepcopy(data)
        index = next(i for i, sample in enumerate(changed["cameras"]) if sample["session"] == "display3")
        changed["cameras"][index][key] = value
        with pytest.raises(ValueError, match="Cinder camera"):
            models.check_recovered_camera(row, changed)


def test_hosted_cinder_button_counts_require_both_input_durations():
    rows = table("sonnet-lighthouse-visits")
    trials = {r["session"]: [] for r in rows if r["device"] != "desktop"}
    for row in rows:
        if row["session"] in trials:
            trials[row["session"]].append(row)
    assert models.cinder_contacts(trials) == {
        "phone": {"requested_ms": 0, "attempts": 22, "changed": 1},
        "supp": {"requested_ms": 200, "attempts": 29, "changed": 27},
    }
    measurement = next(v for v in trials["supp-landscape"] if v["input"] == "tap")
    measurement["hold_ms"] = "0"
    with pytest.raises(ValueError, match="Cinder contact"):
        models.cinder_contacts(trials)


def test_cinder_recovery_keeps_unsuccessful_paths_and_incomplete_lap():
    row = pick(document(), "sonnet-lighthouse")
    paths, offset, visits = [table(f"sonnet-lighthouse-{k}") for k in ("paths", "support", "visits")]
    first = [s for s in visits if s["session"] == "display2"]
    final = [s for s in visits if s["session"] == "display3"]
    with pytest.raises(ValueError, match="Missing Cinder ascent"):
        models.cinder_route(first, row["checks"])
    assert models.cinder_route(final, row["checks"])["climb_levels_m"] == 12
    assert models.balcony_sectors(row["id"], final) == 12
    assert models.cinder_travel(final) == 320.2
    assert models.cinder_support(paths, offset) == row["visits"]["support"]["offsets"]
    with pytest.raises(ValueError, match="support sample"):
        models.cinder_support(paths, offset[:-1])
    with pytest.raises(ValueError, match="Misplaced support"):
        models.cinder_support(paths, [*offset[:-1], {**offset[-1], "x": "0"}])
    with pytest.raises(ValueError, match="support sample"):
        models.cinder_support([r for r in paths if r["group"] != "point-display3-008"], offset)


def test_check_rejects_bad_rays_even_if_the_hash_was_updated():
    hit = next(r for r in table("claude-lighthouse-landmarks") if r["kind"] == "1")
    assert models.verify_ray(hit)
    for field, value in (
        ("hit_y", 300),
        ("flag_editable", "0"),
        ("kind", "0"),
        ("distance", "nan"),
        ("dx", "inf"),
    ):
        with pytest.raises(ValueError):
            models.verify_ray(dict(hit, **{field: value}))


def test_held_shot_does_not_count_as_rotation():
    samples = table("claude-lighthouse-spin")
    assert models.beam(samples)["deg_s"] == pytest.approx(24, abs=0.02)
    for r in samples:
        for field in "xyz":
            r[field] = samples[0][field]
    with pytest.raises(ValueError, match="beam"):
        models.beam(samples)


def test_tread_samples_and_native_volume_integrity():
    hit = table("claude-lighthouse-stairs")
    spin = table("claude-lighthouse-spin")
    assert models.tower_samples({"stairs": hit, "spin": spin})["treads"] == 80
    hit[17] = hit[16]
    with pytest.raises(ValueError, match="tread"):
        models.tower_samples({"stairs": hit, "spin": spin})
    row = pick(document(), "claude-village")
    data = {name.removeprefix("claude-village-")[:-4]: table(name[:-4]) for name in row["measurements"]}
    assert models.inspect_geometry(row, data) == row["geometry"]
    data["parts"][0]["meshes"] = "1"
    with pytest.raises(ValueError, match="Native"):
        models.inspect_geometry(row, data)


def test_two_finger_contact_alone_cannot_pass():
    start = dict(
        frame="1",
        view="walk",
        camera_x="4",
        camera_y="2",
        camera_z="31",
        axis_x="0",
        axis_y="0",
        axis_z="-1",
        input="observe",
        fingers="0",
    )
    swipe = dict(start, frame="2", input="swipe", fingers="2", camera_x="6")
    result = models.phone_inputs([start, swipe], "village")
    assert result["walk_m"] == 2 and result["turn_deg"] == 0 and not result["overview"]
    swipe.update(axis_x="1", axis_z="0")
    assert models.phone_inputs([start, swipe], "village")["turn_deg"] == 90


def test_skerry_stair_excludes_level_walkways_but_rejects_a_detour():
    def point(x, y, z):
        return dict(x=x, feet_y=y, z=z, frame="1", view="walk", input="w")

    checks = dict(enter="verified", stairs="verified", balcony="verified")
    steps = [point(0, -1.39, 30), point(0.851, 2, -2.095)]
    for level in range(17):
        y = 2.4 + level
        angle = math.radians(35 + (y - 2) * 720 / 16.8)
        steps.append(point(1.98 * math.sin(angle), y, -4 + 1.98 * math.cos(angle)))
    steps.extend([point(1.840, 18.8, -3.515), point(3.84, 18.8, -4), point(4.07, 18.8, -4)])
    assert models.skerry_route(steps, checks)["climb_levels_m"] == 17
    with pytest.raises(ValueError, match="Missing entrance or landing"):
        models.skerry_route(steps[:-3] + steps[-2:], checks)
    with pytest.raises(ValueError, match="Missing guided ascent"):
        models.skerry_route(steps[:8] + steps[9:], checks)
    steps[8]["x"] *= -1
    with pytest.raises(ValueError, match="Off the spiral"):
        models.skerry_route(steps, checks)


def test_skerry_landing_keeps_the_unsupported_stop_and_rechecks_its_location():
    points = table("astra-lighthouse-paths")
    scan = table("astra-lighthouse-landing")
    assert models.check_landing(points, scan) == {"supported": 37, "samples": 81, "nearest_m": 0.05}
    with pytest.raises(ValueError, match="Different landing sample"):
        models.check_landing(points, list(reversed(scan)))
    with pytest.raises(ValueError, match="Missing landing scan"):
        models.check_landing([p for p in points if p["kind"] != "0"], scan)


def test_kittiwake_pier_miss_is_between_stops():
    paths = table("astra-village-paths")
    scan = table("astra-village-planks")
    assert models.check_planks(paths, scan, "astra-village") == 1
    with pytest.raises(ValueError, match="Different Kittiwake"):
        models.check_planks([dict(p, group="point-desktop-007") for p in paths], scan, "astra-village")
    with pytest.raises(ValueError, match="Missing pier scan"):
        models.check_planks(paths, scan, "sonnet-village")


def test_skerry_stair_and_lens_use_their_own_coordinates():
    key = "astra-lighthouse"
    data = {field: table(key + "-" + field) for field in ("spin", "stairs")}
    reading = models.tower_samples(data, key)
    assert reading["treads"] == 84 and reading["spin"]["deg_s"] == pytest.approx(26, abs=0.02)
    with pytest.raises(ValueError, match="beam"):
        models.beam(data["spin"], 26.1)
    data["stairs"][42] = data["stairs"][0]
    with pytest.raises(ValueError, match="support"):
        models.tower_samples(data, key)


@pytest.mark.parametrize(
    "name", ["astra-village", "claude-village", "astra-lighthouse", "claude-lighthouse"]
)
def test_roof_and_wall_samples_cannot_come_from_the_shore(name):
    source = name + ("-landmarks-0" if name.endswith("-village") else "-landmarks")
    roof = next(r for r in table(source) if r["group"].endswith("-roof") and r["kind"] != "0")
    models.check_landmark(name, roof)
    with pytest.raises(ValueError, match="footprint"):
        models.check_landmark(name, dict(roof, hit_x="80"))
    with pytest.raises(ValueError, match="height"):
        models.check_landmark(name, dict(roof, hit_y="-2.5"))
    with pytest.raises(ValueError, match="wall above ground"):
        models.check_landmark(
            name, dict(roof, group=roof["group"].replace("-roof", "-wall"), hit_y="-2.5", dy="0")
        )


def test_moving_objects_do_not_relax_building_position_check():
    key = "astra-village"
    parts = [p for p in table(key + "-parts") if p["active"] == p["nonempty"] == "1"]
    inv = table(key + "-inventory")
    models.match_volumes(key, parts, inv)
    changed = deepcopy(parts)
    next(p for p in changed if p["part"] == "KW Auction")["bounds_x"] = "-8.02"
    with pytest.raises(ValueError, match="Static bounds"):
        models.match_volumes(key, changed, inv)
    next(p for p in parts if p["part"] == "KW Petrel")["size_x"] = "30"
    with pytest.raises(ValueError, match="Boat bounds"):
        models.match_volumes(key, parts, inv)


def test_starter_evidence_cannot_be_substituted_for_a_build():
    row = pick(document(), "qwen-lighthouse")
    assert row["timeout"] and row["status"] == "no_build" and row["new_volumes"] == 0
    assert not row["frames"] and not row["play"]
    assert row["geometry"]["rays"] == 45 and row["geometry"]["static"] == row["geometry"]["objects"] == 0
    for key, value in (("wait_ms", 1999), ("pose", [0, 0, 0])):
        altered = deepcopy(row)
        altered["editor_at_end"][key] = value
        with pytest.raises(ValueError, match="editor evidence"):
            models.verify_world(D, altered, original("l02"), media=True)
    altered = deepcopy(row)
    altered["editor_at_end"]["sha256"] = models.GUESTS["l02"]["walk.jpg"]["sha256"]
    with pytest.raises(ValueError, match="Changed evidence"):
        models.verify_world(D, altered, original("l02"), media=True)


def test_rotated_starter_avatar_does_not_count_as_new_construction():
    initial = models.starter_parts(D)
    data = {n: table("qwen-village-" + n) for n in ("parts", "bounds")}
    avatar = next(p for p in data["parts"] if p["part"] == "Agent Avatar")
    assert models.part_signature(avatar) not in initial
    models.check_starter(data, initial)
    for field in ("size_x", "right_z", "aabb_x"):
        changed = deepcopy(data)
        p = next(p for p in changed["bounds"] if p["part"] == "Agent Avatar")
        p[field] = "3.5"
        with pytest.raises(ValueError):
            models.check_starter(changed, initial)


def test_two_finger_evidence_has_two_moving_contacts_on_the_game():
    swipe = dict(
        frame="55",
        device="portrait",
        emulated_width="390",
        emulated_height="844",
        width="390",
        height="732",
        input="swipe",
        input_x="90",
        input_y="640",
        input_to_x="90",
        input_to_y="580",
        input_x2="213",
        input_y2="260",
        input_to_x2="270",
        input_to_y2="260",
        fingers="2",
    )
    models.check_gesture(swipe)
    for key, value in (
        ("input_to_x2", "213"),
        ("input_y", "840"),
        ("input_x2", ""),
        ("fingers", "1"),
        ("emulated_height", "732"),
        ("input", "w"),
    ):
        with pytest.raises(ValueError):
            models.check_gesture(dict(swipe, **{key: value}))


def test_path_interpolation_is_independent_of_camera_and_never_crosses_resets():
    start = dict(event="001-load", session="walk", view="walk", x=1, feet_y=0, z=1, frame=1)
    route = [
        start,
        dict(start, event="002-key-w", z=-1, feet_y=2),
        dict(start, event="003-key-r"),
        dict(start, event="004-key-o", view="overview"),
        dict(start, event="005-key-o", x=2),
    ]
    samples = models.walk_samples(route)
    assert list(samples) == [
        "point-walk-001",
        "chord-walk-002-1",
        "chord-walk-002-2",
        "chord-walk-002-3",
        "point-walk-002",
        "point-walk-003",
        "point-walk-005",
    ]
    assert samples["chord-walk-002-2"] == [1, 1, 0]


def test_arrival_and_balcony_views_alone_cannot_verify_stairs():
    row = dict(input="observe", frame="1", view="walk", x="4.6", feet_y="1.5", z="38.6", door="0")
    shortcut = [
        row,
        dict(row, x="-6", feet_y="8", z="-8", door="1"),
        dict(row, x="-6", feet_y="24", z="-8"),
        dict(row, x="-11", feet_y="24", z="-9"),
    ]
    with pytest.raises(ValueError, match="continuous ascent"):
        models.island_route(shortcut, dict(enter="verified", stairs="verified", balcony="verified"))


@pytest.mark.parametrize("key", list(models.GALLERIES))
def test_balcony_rays_must_cover_the_full_deck(key):
    # Split surveys include the entire deck in the first table.
    suffix = "-landmarks-0" if key in {"medium-lighthouse", "fable-lighthouse"} else "-landmarks"
    probes = [p for p in table(key + suffix) if p["group"] == "balcony"]
    models.check_gallery(key, probes)
    with pytest.raises(ValueError, match="sector"):
        models.check_gallery(key, probes[:-1] + [probes[0]])
    for field in ("hit_y", "hit_x", "dy"):
        wrong = dict(probes[0], **{field: "99"})
        with pytest.raises(ValueError, match="deck"):
            models.check_gallery(key, [wrong] + probes[1:])


def test_lantern_cove_extra_rays_do_not_replace_the_two_unsupported_stops():
    path = table("claude-village-paths")
    rays = table("claude-village-plinth")
    assert models.check_plinth(path, rays) == [0.948, 0.948]
    with pytest.raises(ValueError, match="Different stop"):
        models.check_plinth([dict(p, distance="0.6") for p in path], rays)
    with pytest.raises(ValueError, match="Different lighthouse"):
        models.check_plinth(path, rays[:8] * 2)


def test_phone_pictures_match_the_first_two_contact_events():
    row = pick(document(), "claude-village")
    for mode in ("landscape", "portrait"):
        changed = deepcopy(row)
        changed["frames"][mode + ".jpg"]["sha256"] = row["frames"]["walk.jpg"]["sha256"]
        with pytest.raises(ValueError, match="two-finger"):
            models.verify_world(D, changed, original("v03"), media=False)


def test_saltwind_preserves_pier_misses_and_the_desktop_only_control():
    path = table("sonnet-village-paths")
    gaps = table("sonnet-village-planks")
    assert models.check_planks(path, gaps) == 8
    with pytest.raises(ValueError, match="plank probe"):
        models.check_planks(path, list(reversed(gaps)))
    row = pick(document(), "sonnet-village")
    changed = dict(row, checks={**row["checks"], "touch": "verified"})
    with pytest.raises(ValueError):
        models.verify_world(D, changed, original("v03"), media=False)


def test_server_update_requires_both_observations_and_the_same_physical_surfaces():
    row = pick(document(), "sonnet-village")
    assert row["build"] == "80.0.21948" and row["guest_build"] == "80.0.21965"
    sheets = {key.removeprefix("sonnet-village-")[:-4]: table(key[:-4]) for key in row["measurements"]}
    models.check_guest_build(row, sheets)
    with pytest.raises(ValueError, match="playback landmark"):
        changed = deepcopy(sheets)
        changed["recheck-landmarks-0"][0]["kind"] = "0"
        models.check_guest_build(row, changed)
    with pytest.raises(ValueError, match="patch recheck"):
        del sheets["recheck-landmarks-1"]
        models.check_guest_build(row, sheets)


def test_studio_replay_is_a_separate_observation():
    original_row = pick(document(), "sonnet-lighthouse")
    saved = deepcopy(original_row)
    replay = models.verify_replay(D, original_row, media=True)
    assert original_row == saved
    assert not replay["hosted"] and not replay["scored"]
    assert replay["distance_delta_m"] == 0.00012
    assert replay["geometry"]["treads"] == 60 and replay["geometry"]["spin"]["deg_s"] > 35
    route = replay["visits"]["route"]
    assert route["door_opened"] and route["climb_levels_m"] == 12
    assert route["balcony_sectors_of_12"] == 12
    assert replay["visits"]["support"] == dict(stops=117, supported=117, chords=59, chord_hits=57)
    for field in ("events_sha256", "source_sha256", "revision"):
        with pytest.raises(ValueError, match="Wrong replay"):
            models.verify_replay(D, {**original_row, field: "0" * 64})
    with pytest.raises(ValueError, match="Wrong replay"):
        models.verify_replay(D, pick(document(), "claude-lighthouse"))


def test_reproduction_preserves_misses_and_submillimetre_lens_difference():
    original = table("sonnet-lighthouse-landmarks")
    replay = table("cinder-landmarks")
    assert models.replay_positions(original, replay) == 0.00012
    assert sum(a == b for a, b in zip(original, replay, strict=True)) == 106
    for group, key, value in [
        ("lens", "distance", "1.5"),
        ("lens", "hit_y", "17.53"),
        ("tower-wall", "kind", "0"),
    ]:
        changed = deepcopy(replay)
        next(r for r in changed if r["group"] == group)[key] = value
        with pytest.raises(ValueError):
            models.replay_positions(original, changed)
    paths, offset = table("cinder-paths"), table("cinder-planks")
    models.replay_pier(paths, offset)
    offset[3] = dict(offset[4])
    with pytest.raises(ValueError):
        models.replay_pier(paths, offset)


def test_separate_replay_keeps_both_touch_observations():
    doc = json.loads((D / "cinder-replay.json").read_bytes())
    rows = table("cinder-visits")
    for mode in ("portrait", "landscape"):
        for session, hold in ((mode, 0), ("contact-" + mode, 200)):
            phone = [r for r in rows if r["session"] == session]
            assert phone and {int(r["hold_ms"]) for r in phone if r["input"] == "tap"} == {hold}
            values = models.phone_inputs(phone, "lighthouse", True, "sonnet-lighthouse")
            assert values == doc["visits"]["phones"][session]
            assert values["walk_m"] > 0.15 and values["turn_deg"] > 1
            if hold == 0:
                assert not values["action"]
            else:
                assert all(
                    values[k] for k in ("return_to_walk", "overview", "reset", "run", "help", "door")
                )


def followup():
    return json.loads((D / "fable.json").read_bytes())


def original_sessions():
    return {r["id"]: r for r in document()["trials"]}


def test_fable_uses_new_sessions_after_the_unscored_refusal():
    initial = document()
    (refusal,) = initial["unavailable"]
    before = original_sessions()
    release = followup()
    after = models.validate_fable(D, release, before, media=True)
    assert release["previous_events_sha256"] == refusal["events_sha256"]
    assert set(after) == {"fable-lighthouse", "fable-village", "fable-knocker"}
    assert len({r["events_sha256"] for r in [*before.values(), *after.values(), refusal]}) == 15
    for new in after.values():
        reference = before["sonnet-" + new["task"]]
        assert new["model"] == "claude-fable-5-2"
        assert new["completed"] and new["output_tokens"] > 0
        for field in ("brief_sha256", "budget_s", "effort", "harness"):
            assert new[field] == reference[field]
        if new["task"] != "knocker":
            assert new["region"] == reference["region"]
            assert new["build"] == new["guest_build"] == "80.0.21965"
            assert new["sdk_files"] == 573
            assert new["new_volumes"] > 0
            assert new["checks"]["touch"] == "partial"


@pytest.mark.parametrize(
    "change", ["quota", "duplicate", "same_guest", "brief", "starter", "date", "volume"]
)
def test_fable_pairing_cannot_reuse_or_replace_an_attempt(change):
    before = original_sessions()
    release = followup()
    light = pick(release, "fable-lighthouse")
    if change == "quota":
        release["previous_events_sha256"] = light["events_sha256"]
    if change == "duplicate":
        light["events_sha256"] = before["sonnet-lighthouse"]["events_sha256"]
    if change == "same_guest":
        light["play"] = before["sonnet-lighthouse"]["play"]
    if change == "brief":
        light["brief_sha256"] = models.BRIEFS["village"]
    if change == "starter":
        release["starters"][light["id"]]["inventory"]["nonempty"] += 1
    if change == "date":
        light["started_utc_s"] -= 86400
    if change == "volume":
        light["new_volumes"] += 1
    with pytest.raises(ValueError):
        models.validate_fable(D, release, before)


def test_fable_lens_and_stairs_use_the_island_coordinates():
    data = {k: table("fable-lighthouse-" + k) for k in ("stairs", "spin")}
    result = models.tower_samples(data, "fable-lighthouse")
    assert result["treads"] == 80 and result["max_error_m"] < 0.013
    assert result["spin"]["aligned_lens"] and 29.8 < result["spin"]["deg_s"] < 30.2
    for name, key in [("stairs", "z"), ("spin", "lens_x")]:
        broken = deepcopy(data)
        broken[name][-1][key] = "5.5"
        with pytest.raises(ValueError):
            models.tower_samples(broken, "fable-lighthouse")


def test_gullhaven_distinguishes_empty_water_and_voxel_boats():
    key = "fable-village"
    record = pick(followup(), key)
    overhead = [r for name in record["measurements"] if "-landmarks" in name for r in table(name[:-4])]
    hulls = table(key + "-hulls")
    water = [r for r in overhead if r["group"] == "gannet-boat" and r["kind"] == "1"]
    assert len(water) == 6 and len(hulls) == 35
    assert models.gullhaven_hulls(overhead, hulls) == record["geometry"]["hulls"]
    for row in [water[0], next(r for r in hulls if r["group"] == "gannet-hull")]:
        old = row["kind"]
        row["kind"] = "1" if old == "3" else "3"
        with pytest.raises(ValueError):
            models.gullhaven_hulls(overhead, hulls)
        row["kind"] = old


def test_fable_hinge_cannot_promote_playback_or_erase_the_failed_setup():
    r = pick(followup(), "fable-knocker")
    assert r["measurements_started"] == 0 and r["edit"] == "skipped"
    assert all(t["complete"] and not t["audit_pass"] for t in r["control_tests"].values())
    assert r["trace"]["kind"] == "playback" and r["withheld_video"]
    for key, value in [
        ("edit", "done"),
        ("status", "pass"),
        ("setup_stop", dict(r["setup_stop"], bakes=1)),
    ]:
        with pytest.raises(ValueError):
            models.verify_hinge(D, dict(r, **{key: value}), False)


def test_fable_uses_an_uninterrupted_ascent_and_keeps_the_bad_reset():
    key = "fable-lighthouse"
    r = pick(followup(), key)
    stops = table(key + "-visits")
    paths = table(key + "-paths")
    boards = table(key + "-planks")
    data = {"visits": stops, "paths": paths, "planks": boards, "jump": table(key + "-jump")}
    result = models.inspect_visits(r, data)
    assert result["route"]["climb_levels_m"] == 13
    assert result["route"]["balcony_net_degrees"] >= 360
    assert result["support"]["stops"] == result["support"]["supported"] == 148
    assert result["support"]["pier_gaps"] == 2
    with pytest.raises(ValueError, match="below-deck"):
        models.inspect_visits(
            dict(r, reset_view=dict(r["reset_view"], sha256=r["frames"]["walk.jpg"]["sha256"])), data
        )
    with pytest.raises(ValueError, match="arrival|plank"):
        models.check_planks(paths, boards[7:], key)
    half = next(s for s in stops if s["session"] == "route" and 7 < float(s["feet_y"]) < 9)
    half["input"] = "r"
    with pytest.raises(ValueError, match="walk|climb|balcony"):
        models.fable_walk([s for s in stops if s["session"] == "route"], r["checks"], key)


@pytest.mark.parametrize("key", ["fable-lighthouse", "fable-village"])
def test_fable_camera_and_phone_events_must_match_the_active_game(key):
    rows = table(key + "-visits")
    sessions = {}
    for step in rows:
        sessions.setdefault(step["session"], []).append(step)
    result = models.fable_controls(sessions, key)
    assert result == pick(followup(), key)["visits"]["controls"]
    tap = next(s for s in rows if s["device"] == "landscape" and s["input"] == "tap" and s["frame"])
    for column, value in [
        ("active_camera", "0"),
        ("play_camera", "0"),
        ("edit_mode", "1"),
        ("axis_offset", "0.1"),
        ("camera_offset", "1"),
        ("input_x", "120"),
    ]:
        original_value = tap[column]
        tap[column] = value
        with pytest.raises(ValueError):
            models.fable_controls(sessions, key)
        tap[column] = original_value
    if key == "fable-lighthouse":
        assert result["buttons"]["phone-portrait"]["off_target"] == 6
        assert result["buttons"]["aimed-portrait"]["on_target"] == 6
        assert result["buttons"]["phone-portrait"]["observed"] == {}


def test_gullhaven_intersections_remain_in_the_record():
    paths, probes, repeats = (
        table("fable-village-" + source) for source in ("paths", "clearance", "planks")
    )
    result = models.gullhaven_clearance(paths, probes, repeats)
    assert result["total"] == 308 and result["clear"] == 300
    assert result["hits"] == {"starter_block": 2, "anchor_plinth": 2, "shrub": 4}
    assert result["east_crossing"] == 5
    with pytest.raises(ValueError):
        models.gullhaven_clearance(paths, probes, repeats[7:])
    block = next(r for r in probes if r["kind"] == "3")
    block.update(kind="0", hit_x="", hit_y="", hit_z="", distance="", flag_editable="")
    with pytest.raises(ValueError):
        models.gullhaven_clearance(paths, probes, repeats)


def test_lighthouse_touch_jump_requires_the_right_guest_and_landing():
    key = "fable-lighthouse"
    visits = table(key + "-visits")
    sessions = {k: [s for s in visits if s["session"] == k] for k in {s["session"] for s in visits}}
    records = table(key + "-jump")
    rises = models.fable_jump_readings(sessions, records)
    assert len(rises) == 2 and all(len(v) == 2 and min(v) > 0.3 for v in rises.values())
    for col, val in [("active", "0"), ("from_down_ms", "550"), ("sample_frame", "0"), ("camera_y", "3")]:
        broken = deepcopy(records)
        broken[0][col] = val
        with pytest.raises(ValueError):
            models.fable_jump_readings(sessions, broken)
    with pytest.raises(ValueError):
        models.fable_jump_readings(sessions, records[:2])
