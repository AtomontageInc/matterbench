"""Native world, iteration and deployment regressions. No account or model calls."""

from copy import deepcopy
from hashlib import sha256
import io
import json
import re
import runpy
import subprocess
import sys
from unittest.mock import Mock
from zipfile import ZipFile

import pytest

from matterbench import virtual_matter as vm


def test_cached_comparison_requires_the_same_page_and_a_fresh_response():
    check = runpy.run_path("scripts/check_comparisons.py")["confirm_navigation"]
    page = Mock(url="https://bench.virtualmatter.ai/controls/")
    canonical = page.locator.return_value.get_attribute
    canonical.return_value = page.url
    check(page, "/controls/", Mock(status=200))
    page.request.get.assert_not_called()
    reply = page.request.get.return_value
    reply.status = 200
    reply.body.return_value = b"<html>controls</html>"
    check(page, "/controls/", Mock(status=304))
    page.request.get.assert_called_once_with("/controls/", max_redirects=0)
    reply.dispose.assert_called_once()
    canonical.return_value = "https://bench.virtualmatter.ai/method/"
    with pytest.raises(AssertionError):
        check(page, "/controls/", Mock(status=304))
    canonical.return_value = page.url
    for status, body in ((200, b""), (302, b"redirect"), (404, b"missing")):
        reply.status, reply.body.return_value = status, body
        with pytest.raises(AssertionError):
            check(page, "/controls/", Mock(status=304))
    for response in (None, Mock(status=204), Mock(status=404)):
        with pytest.raises(AssertionError):
            check(page, "/controls/", response)
    with pytest.raises(AssertionError):
        check(page, "/method/", Mock(status=200))


def get(name):
    return (vm.DEFAULT / name).read_bytes()


@pytest.fixture
def study():
    return json.loads(get("worlds.json"))


@pytest.fixture
def sdk():
    return json.loads(get("iterations.json"))


def test_native_verification_and_original_archive(study, sdk):
    index = vm.validate(study, sdk, get, media=True)
    assert list(index) == list(vm.SLOTS)
    assert [vm.counts(r) for r in index.values()] == [
        (10, 11),
        (10, 11),
        (11, 11),
        (9, 10),
        (9, 10),
        (9, 10),
    ]
    assert [vm.inspect(r, get)["occupied_rows"] for r in index.values()] == [24, 29, 14, 28, 28, 53]
    assert [k for k, r in index.items() if r["timeout"]] == ["v03"]
    for script in ("scripts/record_virtual_matter.py", "matterbench/virtual_matter.py"):
        subprocess.run([sys.executable, "-IB", script], check=True)


@pytest.mark.parametrize(
    "factor,value",
    [
        ("platform", "WebKit"),
        ("branch", "release/iteration080"),
        ("revision", vm.REVISIONS[80]),
        ("effort", "low"),
        ("model", "other"),
        ("cli", "other"),
        ("budget_s", 900),
        ("task", "village"),
        ("brief_sha256", vm.BRIEFS["village"]),
        ("condition", "original"),
        ("bridge_sha256", vm.BRIDGES[0]),
        ("protocol_sha256", "0" * 64),
    ],
)
def test_one_variable_comparison(study, factor, value):
    left, right = study["runs"][1:3]
    vm.pair("instructions", left, right)
    with pytest.raises(ValueError):
        vm.pair("instructions", left, {**right, factor: value})


def test_platforms_are_engine_iterations(study, sdk):
    a, b = sdk["iterations"]
    assert [len(v["functions"]) for v in (a, b)] == [17, 49]
    assert set(a["functions"]) < set(b["functions"])
    assert {"Shape:Extrude", "Shape:SmoothUnion", "Shape:Torus", "Noise:Grid"} <= set(b["functions"]) - set(
        a["functions"]
    )
    for field, value in (
        ("revision", a["revision"]),
        ("branch", "Chromium"),
        ("functions", a["functions"]),
        ("api_sha256", "a" * 64),
    ):
        changed = deepcopy(sdk)
        changed["iterations"][1][field] = value
        with pytest.raises(ValueError):
            vm.validate(study, changed, get)
    with pytest.raises(ValueError):
        vm.pair("platform", study["runs"][0], study["runs"][-1])


def test_native_physical_checks_fail_closed_even_with_a_new_digest(study, sdk):
    row = study["runs"][0]
    for key, column, replacement, reason in (
        ("parts", "meshes", "1", "Mesh"),
        ("parts", "editable", "0", "editable"),
        ("inventory", "editable", "0", "Inventory"),
        ("landmarks", "flag_editable", "0", "editable"),
        ("landmarks", "hit_y", "-30", "position"),
    ):
        changed = deepcopy(study)
        name = row["id"] + "-" + key + ".csv"
        raw = get(name).decode().splitlines()
        col = raw[0].split(",").index(column)
        i = next(i for i, s in enumerate(raw[1:], 1) if s.split(",")[col] not in {"", replacement})
        fields = raw[i].split(",")
        fields[col] = replacement
        raw[i] = ",".join(fields)
        data = ("\n".join(raw) + "\n").encode()
        changed["runs"][0]["measurements"][name] = vm.digest(data)
        with pytest.raises(ValueError, match=reason):
            vm.validate(changed, sdk, lambda file: data if file == name else get(file))


@pytest.mark.parametrize(
    "kind", ["timeout", "missing", "media", "review", "settling", "link", "source", "inventory"]
)
def test_missing_or_unreviewed_evidence(study, sdk, kind):
    row = study["runs"][0]
    if kind == "missing":
        study["runs"].pop()
    if kind == "timeout":
        study["runs"][-1]["timeout"] = False
    if kind == "media":
        row["frames"]["overview.jpg"]["sha256"] = "0" * 64
    if kind == "review":
        row["checks"]["medium"] = "unverified"
    if kind == "settling":
        row["frames"]["arrival.jpg"]["wait_ms"] = 1999
    if kind == "link":
        row["play"] = "https://example.com/p/other"
    if kind == "source":
        row["recipe_sha256"] = []
    if kind == "inventory":
        row["inventory"]["nonempty"] += 1
    with pytest.raises(ValueError):
        vm.validate(study, sdk, get, media=True)


def test_native_release_only(tmp_path):
    preview = runpy.run_path("website/preview.py")
    pages = preview["build_current"]()
    folder = tmp_path / "dist"
    preview["export"](folder, pages)
    check = runpy.run_path("scripts/verify_site_release.py")
    info = check["release"](pages, folder)
    assert info["platform"] == "Virtual Matter" and info["iterations"] == [79, 80]
    header_version = sha256(pages["site-header.css"]).hexdigest()[:12]
    assert b"<title>MatterLibrary</title>" in pages["library-mark.svg"]
    for path, content in pages.items():
        if path.endswith(".html"):
            header = content.partition(b"</header>")[0]
            assert header.count(b'href="https://library.virtualmatter.ai/"') == 1, path
            assert b'src="/library-mark.svg"' in header, path
            assert f'href="/site-header.css?v={header_version}"'.encode() in header, path
    study = json.loads(pages["data/models.json"])
    trials = study["trials"]
    followup = json.loads(pages["data/fable.json"])
    fable = followup["trials"]
    assert info["fable_trials"] == len(fable) == 3 and info["fable"] == "/data/fable.json"
    assert followup["previous_events_sha256"] == study["unavailable"][0]["events_sha256"]
    effort = json.loads(pages["data/effort.json"])["trials"]
    assert info["effort_trials"] == len(effort) == 2 and info["effort"] == "/data/effort.json"
    wide = json.loads(pages["data/context.json"])["trials"]
    assert info["context_trials"] == len(wide) == 3 and info["context"] == "/data/context.json"
    built = [r for r in trials + fable + effort + wide if r["status"] == "built"]
    assert info["model_trials"] == len(trials) == 11 and info["models"] == "/data/models.json"
    farm = json.loads(pages["data/farm.json"])["trials"]
    assert info["farm_trials"] == len(farm) == 3 and info["farm"] == "/data/farm.json"
    assert info["cutaway_answers"] == 30 and info["prop_designs"] == 222
    assert info["worlds"] == 6 + len(built) + len(farm) and info["comparisons"] == {
        "model": 5,
        "instructions": 2,
        "harness": 5,
        "platform": 2,
        "effort": 2,
    }
    assert info["platforms"] == "/data/iterations.json"
    assert not any(
        name.startswith(("play/", "media/scenes/", "media/limits/", "media/browsers/")) for name in pages
    )
    traces = [
        t
        for row in trials + fable
        for t in (row.get("trace"), row.get("edit_trace"))
        if t and "motion.mp4" in t.get("media", {})
    ]
    assert sum(k.endswith(".mp4") for k in pages) == 7 + len(traces)
    nemo = json.loads(pages["data/nemo.json"])["trials"]
    assert info["nemo_trials"] == len(nemo) == 3 and info["nemo"] == "/data/nemo.json"
    assert all(r["status"] == "no_build" for r in nemo)
    assert {r["paired_with"] for r in wide} == {r["id"] for r in nemo}
    for row in wide:
        task = row["task"]
        suffix = "" if task == "lighthouse" else task + "/"
        path = "harness/context/" + suffix
        html = pages[path + "index.html"]
        assert f'href="/{path}"'.encode() in pages[f"model/{suffix}index.html"]
        assert html.count(b'class="response-grid"') == 2
        assert html.count(b'class="context-frame"') == (0 if task == "knocker" else 2)
        assert b'href="/data/context.json">JSON' in html
        grids = [part.partition(b"</div>")[0] for part in html.split(b'<div class="response-grid"')[1:]]
        assert [grid.count(b"<i ") for grid in grids] == [160, 160]
        assert grids[1].count(b'class="step-limit"') == row["activity"]["cutoffs"]
        assert grids[1].count(b'class="step-unused"') == 160 - row["activity"]["responses"]
        assert grids[1].count(b'class="step-finish"') == int(row["completed"])
        for key in (row["id"], row["paired_with"]):
            assert f"/data/{key}-actions.csv".encode() in html
            assert (f"/media/vm/{key}/end.jpg".encode() in html) == (task != "knocker")
    end_frames = sum("editor_at_end" in r for r in trials + fable + effort + nemo + wide)
    guests = sum(len(frames) for frames in study["guest_frames"].values())
    reviewed = sum(len(r["frames"]) + int("host_incident" in r) + int("reset_view" in r) for r in built)
    island = next(r for r in fable if r["id"] == "fable-lighthouse")
    reset = "media/vm/fable-lighthouse/reset.jpg"
    assert sha256(pages[reset]).hexdigest() == island["reset_view"]["sha256"]
    assert reset.encode() in pages["model/index.html"]
    assert b"/data/fable-village-hulls.csv" in pages["model/village/index.html"]
    assert guests == 8
    replay = json.loads(pages["data/cinder-replay.json"])
    assert replay["hosted"] is replay["scored"] is False
    replay_frames = {f"media/vm/cinder-replay/{k}": v["sha256"] for k, v in replay["frames"].items()}
    assert len(replay_frames) == 4
    assert {
        k: sha256(v).hexdigest() for k, v in pages.items() if k.startswith("media/vm/cinder-replay/")
    } == replay_frames
    hosted = [k for k in pages if k.startswith("media/vm/") and k not in replay_frames]
    assert len(hosted) == 18 + guests + reviewed + end_frames
    if next(r for r in trials if r["id"] == replay["id"])["guest_pending"]:
        for key in ("index.html", "model/index.html"):
            assert b"Local replay" in pages[key] and b"No host score" in pages[key]
            assert b"/media/vm/cinder-replay/player.jpg" in pages[key]
            assert b"/media/vm/sonnet-lighthouse/player.jpg" not in pages[key]
        assert b"Local replay" not in pages["model/village/index.html"]
    else:
        for key in ("index.html", "model/index.html"):
            assert b"No host score" not in pages[key]
            assert b"/media/vm/cinder-replay/player.jpg" not in pages[key]
            assert b"/media/vm/sonnet-lighthouse/player.jpg" in pages[key]
            assert b"/media/vm/sonnet-lighthouse/portrait.jpg" in pages[key]
            assert b"1/22 taps" in pages[key] and b"27/29 presses" in pages[key]
            for name in ("support", "cameras", "visits"):
                assert f"/data/sonnet-lighthouse-{name}.csv".encode() in pages[key]
        assert b"hosted player" in pages["method/index.html"]
        assert b"replay</a> remains unscored" in pages["method/index.html"]
    for route in ("model/", "model/village/", "model/knocker/"):
        html = pages[route + "index.html"]
        assert html.count(b'data-author="') == 5
        assert html.count(b'data-author="fable"') == 1
        assert b'href="/data/fable.json"' in html
        assert b"No result. The usage limit blocked generation" not in html
        assert all(
            w in html
            for w in (
                b"GPT-6.3 Astra",
                b"Claude Code",
                b"Claude Opus 5.6",
                b"Claude Sonnet 5.6",
                b"Claude Fable 5.2",
                b"NemoChonk-Nano",
            )
        )
        assert html.count(b"Virtual Matter 80") >= 5 and b"Virtual Matter 79" not in html
        text = re.sub(rb"<[^>]*>", b"", html)
        assert b"160/160" in text and b"Files written" in text and b"repeated requests" in text
        assert b"single-note" not in html
    for route, task, old in (("platform/", "lighthouse", "l02"), ("platform/village/", "village", "v03")):
        html = pages[route + "index.html"]
        assert html.count(b'data-author="astra"') == 2
        assert f'data-case="{old}"'.encode() in html and f'data-case="astra-{task}"'.encode() in html
        assert b"Iteration 79" in html and b"Iteration 80" in html and b"GPT-6.3 Astra" in html
        assert b"17 of 49 voxel tools" in html and b"49 of 49 voxel tools" in html
        assert b"Codex CLI 0.178.0" in html and b"/platform/tools/" in html
    assert b"32 new tools" in pages["platform/tools/index.html"]
    for r in trials + fable + nemo:
        if r["status"] == "no_build":
            assert not r.get("play") and not r.get("trace")
            expected = [] if r["task"] == "knocker" else [f"media/vm/{r['id']}/end.jpg"]
            assert [k for k in pages if k.startswith("media/") and r["id"] in k] == expected
    for name, payload in pages.items():
        if name.endswith((".html", ".json", ".js", ".txt", ".css", ".xml")):
            text = payload.lower().replace(b"-webkit-", b"")
            if name in ("model/catalogue/index.html", "data/props.json", "data/cutaway.json"):
                text = text.replace(b"chromium", b"")  # The metal, a prop material.
            assert not any(
                k in text for k in (b"three.js", b"threejs", b"chromium", b"firefox", b"webkit", b"/play/")
            ), name
    assert b"Virtual Matter 79 vs 80" in pages["platform/index.html"]
    for task, path in (("lighthouse", "effort/"), ("village", "effort/village/")):
        page = pages[path + "index.html"]
        assert b"Medium effort" in page and b"High effort" in page
        assert page.count(b">Interrupted<") == 1 and b"26 minutes" in page and b"30 min limit" in page
        assert b'href="/data/effort.json">JSON' in page
        assert page.count(b'data-author="astra"') == 2
        for author in ("medium", "astra"):
            assert f'data-case="{author}-{task}"'.encode() in page
        assert b"80.0.21965" in page and b"Virtual Matter 79" not in page
    assert b"one effort level" in pages["effort/knocker/index.html"]
    assert b'href="/data/study.json">JSON' in pages["effort/knocker/index.html"]
    assert all(
        w in pages["instructions/index.html"]
        for w in (b"/media/vm/l02/overview.jpg", b"/media/vm/l03/overview.jpg", b"11/11", b"10/11")
    )
    assert all(w in pages["index.html"] for w in (b"GPT-6.3 Astra", b"Claude Code", b"NemoChonk-Nano"))
    assert b"Unverified" in pages["knocker/index.html"]
    with ZipFile(io.BytesIO(pages["matterbench-data.zip"])) as archive:
        assert archive.read("models.json") == pages["data/models.json"]
        assert archive.read("fable.json") == pages["data/fable.json"]
        for key, evidence in followup["starters"].items():
            path = f"{key}-starter.csv"
            assert archive.read(path) == pages["data/" + path]
            assert sha256(archive.read(path)).hexdigest() == evidence["parts_sha256"]
        assert archive.read("nemo.json") == pages["data/nemo.json"]
        assert archive.read("context.json") == pages["data/context.json"]
        assert archive.read("effort.json") == pages["data/effort.json"]
        assert archive.read("cinder-replay.json") == pages["data/cinder-replay.json"]
        for name, digest in replay["measurements"].items():
            assert sha256(archive.read(name)).hexdigest() == digest
        assert {"verify.py", "model_trials.py", "virtual_matter.py"} <= set(archive.namelist())
        assert not any(
            k in archive.namelist()
            for k in ("pairing.py", "browsers.json", "scenes.json", "captures.json", "limits.json")
        )
    check["download"](pages)
    (folder / "unknown.txt").write_text("extra")
    with pytest.raises(ValueError, match="Unexpected"):
        check["release"](pages, folder)


def test_measured_tools_take_precedence_over_the_sdk_index(sdk):
    a, b = sdk["iterations"]
    vm.validate_iterations(sdk)
    assert set(a["functions"]) - set(a["declared"]) == {"Vox:SharpNormals"}
    assert len(set(b["functions"]) - set(a["functions"])) == 32
    assert a["observations"][0] == a["observations"][1]
    assert b["observations"][0] == b["observations"][1]
    for branch in sdk["iterations"]:
        assert branch["observations"][0]["inspect"]["mesh_count"] == 0
        assert branch["observations"][0]["inspect"]["editable"]
        assert len(branch["observations"][0]["depth"]) == 69
    assert len(a["observations"][0]["ring"]) == 2 and len(b["observations"][0]["ring"]) == 1


@pytest.mark.parametrize(
    "kind", ["mesh", "hole", "rim", "density", "missing", "clip", "control", "mismatch", "inventory"]
)
def test_check_ring_measurements_before_publication(sdk, kind):
    branch = sdk["iterations"][0]
    trial = branch["observations"][1]
    if kind == "mesh":
        trial["inspect"]["mesh_count"] = 1
    if kind == "hole":
        trial["inspect"]["samples"][0]["hit"] = [0, 20, 0]
    if kind == "rim":
        trial["inspect"]["samples"][2]["hit"] = False
    if kind == "density":
        trial["inspect"]["density"] = 32
    if kind == "missing":
        trial["depth"].pop()
    if kind == "clip":
        trial["depth"][0] = trial["depth"][15]
    if kind == "control":
        trial["ring"] = ["Add torus"]
    if kind == "mismatch":
        branch["observations"].pop()
    if kind == "inventory":
        trial["tools"]["Vox:SharpNormals"] = "absent"
    with pytest.raises(ValueError):
        vm.validate_iterations(sdk)
