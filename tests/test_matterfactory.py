"""No Studio, paid creator, service, network or model is required by these tests."""

import copy
import json
from pathlib import Path
import shutil
import subprocess
import threading
import time
import zipfile

import pytest

from matterfactory import compiler, director, factory, maker, room, studio, workflow
from matterfactory.design import HERE, Invalid, check, decode, digest, encode, summary
from matterfactory.editions import FAMILIES, coffer, fan, pump, roadster, timebird
from matterfactory.factory import Factory, Plan, verify_delivery
from matterfactory.frames import framing
from matterfactory.library import Library
from matterfactory.render import voxels
from matterfactory.sfx import pcm


@pytest.fixture
def lib(tmp_path, monkeypatch):
    root = tmp_path / "workshop"
    # Isolate tests from the operator's disk threshold and optional executables.
    monkeypatch.setattr(factory, "MIN_SOURCE", 0)
    monkeypatch.setattr(factory, "MIN_BAKE", 0)

    def unexpected(*args, **kwargs):
        raise AssertionError("Unexpected use of a live provider")

    monkeypatch.setattr(studio, "bake", unexpected)
    monkeypatch.setattr(studio, "preflight", unexpected)
    monkeypatch.setattr(maker, "create", unexpected)

    def samples(d, path, seed):
        for slot in ("cue", "click", "mechanism"):
            (path / f"MF {slot}.ogg").write_bytes(b"sample")

    def drawing(d, path):
        for leaf in ("proof", "reverse"):
            (path / (leaf + ".png")).write_bytes(b"image")
        return 42

    monkeypatch.setattr(compiler, "sounds", samples)
    monkeypatch.setattr(compiler, "proof", drawing)
    monkeypatch.setattr(factory, "inspect", lambda d, path: None)
    monkeypatch.setattr(compiler.shutil, "which", lambda *a, **kw: None)
    return Library(root)


@pytest.mark.parametrize("f", list(FAMILIES))
def test_plans_are_bounded_and_distinct(f):
    fingerprints = []
    for n in (0, 1, 2, 7, 25, 40, 241):
        d = director.workshop(f, n)
        assert check(d) is d
        assert d == director.workshop(f, n)
        fingerprints.append(director.fingerprint(d))
        assert summary(d)["moving"] > 0
    assert len(set(fingerprints)) == len(fingerprints)
    assert voxels(FAMILIES[f](0), density=36)


def test_refuse_malformed_inputs_before_execution(tmp_path):
    with pytest.raises(Invalid, match="Duplicate"):
        decode('{"parts":1,"parts":[]}')
    with pytest.raises(Invalid):
        decode(b"x" * 120_001)
    for k, value in (
        ("schema", "latest"),
        ("name", ""),
        ("cue", "shell"),
        ("seat", [0, 0, 0]),
        ("mode", "run"),
        ("rate", float("nan")),
        ("rate", True),
        ("url", "x"),
    ):
        d = roadster(0)
        d[k] = value
        with pytest.raises(Invalid):
            compiler.compile_bundle(d, tmp_path / "bad")
    assert not (tmp_path / "bad").exists()
    for change in (
        lambda p: p.update(id="../x"),
        lambda p: p.update(drive=["roll", "y", 0.5]),
        lambda p: p.update(drive=["fixed", "z", 0]),
        lambda p: p.update(pivot=[0, 3.8, 0]),
        lambda p: p.update(brushes=[]),
        lambda p: p.update(brushes=[["bar", "paint", "cc1122", 0, 0, 0, 0, 0, 0, 0.2]]),
        lambda p: p.update(brushes=[["ball", "cut", "000000", 0, 0, 0, 1]]),
        lambda p: p.update(brushes=[["box", "paint", "000000", 0, 0, 0, 3, 3, 3]]),
        lambda p: p["brushes"][0].__setitem__(2, "f' & f"),
        lambda p: p.update(id="pilot"),
    ):
        d = roadster(0)
        change(d["parts"][0])
        with pytest.raises(Invalid):
            check(d)
    d = pump(0)
    for part in d["parts"][1:]:
        part["drive"] = ["pulse", "x", 12]
    with pytest.raises(Invalid):
        check(d)


def test_script_and_gallery_metadata_are_data_only(lib):
    d = roadster(0)
    d.update(name="</script><script>window.injection=1</script>", story='"; error("poison") --')
    scripts = compiler.source(d)
    assert all(
        "window.injection" not in v and "poison" not in v and "@@" not in v for v in scripts.values()
    )
    i = lib.enqueue(author="import", design=d)
    job = Factory(lib).run(Plan(author="import", only=i))[0]
    assert job["status"] == "ready"
    assert lib.read(i) == d
    lib.review(i, "keep", "Private note on a pilot")
    page = room.gallery(lib).read_text()
    assert "Private note on a pilot" not in page
    assert "<script>window.injection" not in page and r"\u003c/script" in page
    assert "file:///Users/" not in page and str(lib.home) not in page
    assert "delivery.json" not in page and "creator.json" not in page


def test_reject_empty_solid():
    d = fan(0)
    d["parts"][-1]["brushes"] = [
        ["ball", "paint", "000000", 0, 0, 0, 0.1],
        ["ball", "cut", "000000", 0, 0, 0, 0.2],
    ]
    with pytest.raises(Invalid, match="Empty drawing"):
        voxels(d, density=32)


def test_camera_accounts_for_operated_lid():
    d = coffer(0)
    frame = framing(d)
    assert frame["focus"][1] > 0.5
    assert frame["elevation"] > 0.45
    assert frame["distances"][0][1] > frame["distances"][-1][1]
    d["parts"][-1]["drive"][2] = -4
    assert framing(d)["focus"][1] < frame["focus"][1]


def test_bounded_distinct_sound_envelopes():
    samples = {pcm(c, 5) for c in ["motor", "wheel", "click", *director.SOUNDS]}
    assert len(samples) == 9
    for s in samples:
        assert 8000 <= len(s) <= 62000 and any(s)
    assert pcm("bell", 2) == pcm("bell", 2) != pcm("bell", 3)


def test_operator_archive_roundtrip_and_tamper(lib):
    f = Factory(lib)
    one = f.run(Plan())[0]
    i = one["id"]
    assert one["author"] == "workshop" and one["maker"]["model"] is None
    root = lib.folder(i)
    assert "recipe.zip" in verify_delivery(root)
    with zipfile.ZipFile(root / "recipe.zip") as z:
        assert z.testzip() is None
        assert sum(name.endswith(".lua") for name in z.namelist()) == 8
        assert sum(name.endswith(".ogg") for name in z.namelist()) == 3
        assert {"Use.md", "Install.lua", "design.json", "proof.png", "reverse.png", "manifest.json"} <= set(
            z.namelist()
        )
        assert not any(
            word in name
            for name in z.namelist()
            for word in ("brief", "review", "log", "creator", "workflow", "..")
        )
    d = lib.read(i)
    folder = compiler.verify_source(root / "source", d)
    (folder / "MF Rig.lua").write_text("return true")
    with pytest.raises(Invalid, match="Changed Lua"):
        compiler.verify_source(root / "source", d)
    with pytest.raises(FileExistsError):
        compiler.compile_bundle(d, root / "source")
    (root / "recipe.zip").write_bytes(b"invalid")
    with pytest.raises(Invalid, match="differ"):
        verify_delivery(root)
    (root / "source/design.json").write_text(encode(roadster(1)))
    with pytest.raises(Invalid, match="differs"):
        lib.read(i)


def test_every_edition_carries_mobile_and_build_contract():
    p = workflow.policy()
    msg = maker.directions("Test a lamp", p, "Use a wider base.")
    requirements = (HERE / "briefs/Requirements.md").read_text().strip()
    from matterbench.core import catalog
    import runpy

    shared = catalog()["signal"]["turns"][0]["prompt"].split("\n\n")[-2:]
    native = runpy.run_path(str(HERE.parent / "phase2/registration-voxel/medium.py"))["VM"]
    assert requirements in msg and requirements == "\n\n".join([*shared, native.strip()])
    assert "Use a wider base" in msg and "design.json" in msg
    assert "GuideIndex.md" in msg
    assert "phone in portrait and landscape" in msg and "native Vox API" in msg
    assert "Mesh components" in msg
    assert "votes" not in msg and "gpt-6.3" not in msg
    assert "coffer" not in msg and "website/bench" not in msg


def test_workflow_pins_full_comparisons_and_no_unapproved_fallback():
    p = workflow.policy()
    assert len(p["evidence"]) >= 11 and p["runtime"]["revision"] == studio.REVISION
    assert p["recommendation"]["coverage"] == 3
    assert all(c["total"] >= c["verified"] for c in p["candidates"])
    assert len(p["other_outcomes"]) >= 4
    assert p["guide"] == max(p["guides"], key=lambda k: p["guides"][k][0] / p["guides"][k][1])
    assert workflow.select(p, "workshop")["model"] is None
    assert workflow.select(p, "rebake")["model"] is None
    with pytest.raises(Invalid):
        workflow.select(p, "localhost")
    with pytest.raises(Invalid):
        workflow.select(dict(p, compatible=False), "codex")
    schema = copy.deepcopy(p)
    assert schema["revision"] == workflow.policy()["revision"]


def test_refresh_policy_when_data_changes(tmp_path):
    folder = tmp_path / "profiles"
    folder.mkdir()
    for k in workflow.SOURCES:
        shutil.copyfile(workflow.DATA / (k + ".json"), folder / (k + ".json"))
    original = workflow.policy(folder)
    src = folder / "farm.json"
    d = json.loads(src.read_text())
    candidate = None
    for row in d["trials"]:
        if row["model"] == original["recommendation"]["model"]:
            row["checks"] = {k: "failed" for k in row["checks"]}
        if row["model"] == "claude-opus-5-6":
            candidate = row
    # Compare complete three-brief configurations on one build only.
    trial = next(r for r in d["trials"] if r["model"] == original["recommendation"]["model"])
    assert candidate
    group = folder / "models.json"
    records = json.loads(group.read_text())
    other = copy.deepcopy(next(r for r in records["trials"] if r["id"] == "astra-lighthouse"))
    other.update(
        model=candidate["model"],
        harness=candidate["harness"],
        id="test-new-condition",
        revision=trial["revision"],
    )
    records["trials"].append(other)
    group.write_text(encode(records))
    src.write_text(encode(d))
    new = workflow.policy(folder)
    assert original["revision"] != new["revision"]
    assert original["recommendation"]["model"] != new["recommendation"]["model"]
    assert not new["compatible"]
    src.write_text('{"schema":"new"}')
    with pytest.raises(Invalid, match="schema"):
        workflow.policy(folder)


def test_model_free_then_hosted_revision_has_scoped_inputs(lib, monkeypatch):
    f = Factory(lib)
    one = f.run(Plan())[0]
    original = lib.read(one["id"])
    secret = "My private verdict is for the archive only."
    child = lib.review(one["id"], "revise", secret, author="codex", change="Add panniers")
    # Starting the workshop is never consent for a waiting, hosted brief.
    another = f.run(Plan())[0]
    assert another["author"] == "workshop" and lib.get(child)["status"] == "queued"
    p = workflow.policy()
    calls = []

    def create(prompt, policy, chosen, out, *, authorized, stop, prior):
        calls.append(prompt)
        assert authorized and prior == original
        assert chosen == workflow.select(policy, "codex")
        assert "Add panniers" in prompt and secret not in prompt
        assert "portrait and landscape" in prompt and "native Vox" in prompt
        return roadster(1)

    monkeypatch.setattr(maker, "create", create)
    receipt = f.run(Plan(author="codex", count=1, hosted_sessions=1, policy_id=p["revision"]))[0]
    assert len(calls) == 1 and f.snapshot()["available"] == 0
    assert receipt["id"] == child and receipt["status"] == "ready" and receipt["author"] == "codex"
    assert lib.read(one["id"]) == original
    assert lib.get(one["id"])["reviews"][0]["note"] == secret
    assert receipt["parent"] == one["id"] and receipt["maker"]["model"] == p["recommendation"]["model"]


def test_hosted_run_stops_if_evidence_changes_and_cannot_restart(lib, monkeypatch):
    p = workflow.policy()
    choices = [p, dict(p, revision="x" * 64)]
    monkeypatch.setattr(workflow, "policy", lambda: choices.pop(0))
    log = []

    def dispatch(prompt, *a, **kw):
        log.append(prompt)
        return pump(0)

    monkeypatch.setattr(maker, "create", dispatch)
    f = Factory(lib)
    plan = Plan(author="codex", count=2, hosted_sessions=2, interval=0, policy_id=p["revision"])
    with pytest.raises(Invalid, match="workflow has changed"):
        f.run(plan)
    assert len(log) == 1 and f.snapshot()["available"] == 0 and not f.snapshot()["running"]
    assert len(lib.listing()) == 1 and lib.listing()[0]["status"] == "ready"
    assert Library(lib.home).get(1)["status"] == "ready"


@pytest.mark.parametrize(
    "plan",
    [
        Plan(author="codex"),
        Plan(author="codex", count=None, hosted_sessions=1),
        Plan(author="codex", count=10, hosted_sessions=9),
        Plan(author="codex", count=26, hosted_sessions=26),
        Plan(author="workshop", hosted_sessions=1),
        Plan(author="local"),
        Plan(count=True),
        Plan(author="rebake", only=1),
        Plan(author="import", only=None),
        Plan(interval=-10),
        Plan(count=0),
        Plan(review_limit=0),
    ],
)
def test_bad_production_plans(plan):
    with pytest.raises(Invalid):
        plan.validate()


def test_authentication_and_metadata_guards(tmp_path):
    p = workflow.policy()
    hosted = workflow.select(p, "codex")
    with pytest.raises(Invalid):
        maker.create("commission", p, hosted, tmp_path, authorized=False, stop=threading.Event())
    assert not list(tmp_path.iterdir())
    cmd = maker.command(Path("codex"), hosted)
    assert "--ephemeral" in cmd and "--ignore-user-config" in cmd and "multi_agent" in cmd
    assert not any("localhost" in word or "api_key" in word.lower() for word in cmd)
    assert 'model_provider="openai"' in cmd and "permissions.project.network.enabled=false" in cmd
    with pytest.raises(Invalid):
        maker.command("codex", {**hosted, "model": "unapproved"})
    data = b'{"type":"item.completed","item":{"type":"message","text":"private"}}\n'
    data += b'{"type":"turn.completed","usage":{"input_tokens":84,"unexpected":"secret"}}\n'
    summary = maker.summarize(data)
    assert summary == dict(completed=True, tokens={"input_tokens": 84}, tool_counts={"message": 1})
    assert not maker.summarize(data + b'{"type":"turn.failed"}')["completed"]


def test_maker_failure_is_retained_and_never_implicitly_retried(lib, monkeypatch):
    def invalid(*args, **kwargs):
        raise Invalid("No valid output")

    monkeypatch.setattr(maker, "create", invalid)
    f = Factory(lib)
    p = workflow.policy()
    result = f.run(Plan(author="codex", count=3, hosted_sessions=3, policy_id=p["revision"], interval=0))
    assert len(result) == 1 and result[0]["status"] == "failed"
    assert len(lib.listing()) == 1 and lib.backlog() == 0
    original = lib.folder(1)
    assert (original / "brief.txt").is_file() and (original / "workflow.json").is_file()
    assert "No valid output" in (original / "error.log").read_text()
    assert f.run(Plan())[0]["id"] == 2
    assert lib.get(1)["status"] == "failed"


def wait_until(condition, timeout=8):
    deadline = time.monotonic() + timeout
    while not condition():
        if time.monotonic() > deadline:
            pytest.fail("Factory state failed to settle")
        time.sleep(0.025)


def test_continuous_production_waits_for_review_and_stops_cleanly(lib):
    runner = Factory(lib)
    plan = Plan(count=None, review_limit=1, interval=0)
    try:
        runner.start(plan)
        wait_until(lambda: runner.snapshot()["stage"] == "Waiting for reviews")
        assert lib.backlog() == 1 and len(lib.listing()) == 1
        with pytest.raises(RuntimeError, match="Another"):
            Factory(lib).run(Plan())
        with pytest.raises(Invalid, match="active"):
            runner.start(plan)
        lib.review(1, "keep")
        runner.changed.set()
        wait_until(lambda: runner.snapshot()["completed"] == 2)
        assert lib.get(1)["decision"] == "keep" and lib.to_review() == [2]
    finally:
        runner.stop()
        runner.join()
    assert not runner.snapshot()["running"]
    assert len(lib.listing()) == 2 and lib.read(1) != lib.read(2)
    assert Factory(lib).run(Plan(count=1, review_limit=1)) == []


def test_reservations_cancellation_and_recovery(lib):
    first = lib.enqueue(family="pump")
    lib.cancel(first)
    with pytest.raises(Invalid):
        lib.cancel(first)
    claimed = lib.claim("workshop")
    assert claimed["id"] == 2
    finished = Factory(lib).run(Plan())[0]
    assert finished["id"] == 3
    assert [r["status"] for r in lib.listing()] == ["ready", "interrupted", "cancelled"]
    assert lib.get(3)["status"] == "ready" and lib.backlog() == 1
    for invalid in ("1", 0, -1, True, "../"):
        with pytest.raises(Invalid):
            lib.get(invalid)


def test_revisit_does_not_change_parent_and_owner_notes_do_not_leak(lib):
    f = Factory(lib)
    f.run(Plan())
    raw = (lib.folder(1) / "recipe.zip").read_bytes()
    child = lib.review(1, "revise", "Private side note", tuning=dict(cue="hiss", rate=3, palette="Lagoon"))
    f.run(Plan(only=child))
    assert lib.read(child)["rate"] == 3 and lib.read(child)["cue"] == "hiss"
    assert lib.read(1)["cue"] == "bell" and (lib.folder(1) / "recipe.zip").read_bytes() == raw
    assert b"Private side note" not in (lib.folder(child) / "brief.txt").read_bytes()
    assert lib.get(child)["parent"] == 1
    lib.review(child, "keep")
    lib.review(child, "clear")
    assert not lib.get(child)["decision"] and len(lib.get(child)["reviews"]) == 2
    with pytest.raises(Invalid):
        lib.review(child, "revise", tuning={"cue": "bogus"})
    assert lib.get(child)["decision"] == ""


def test_director_preserves_exploration_and_changes_future_mix():
    history = [
        dict(family=f, review="pass" if f == "roadster" else "keep" if f == "pump" else "")
        for f in FAMILIES
    ]
    assert director.choose_family(history) == "pump"
    for _ in range(72):
        history.append(dict(family=director.choose_family(history), review=""))
    assigned = [r["family"] for r in history]
    assert set(assigned[-36:]) == set(FAMILIES) and assigned.count("pump") > assigned.count("roadster")
    for f in FAMILIES:
        assert len({director.commission(f, n, "codex") for n in range(6)}) == 6


def test_failed_native_check_is_retained_and_downloads_are_gated(lib, monkeypatch):
    f = Factory(lib)
    s = f.run(Plan())[0]
    src = lib.folder(s["id"])
    monkeypatch.setattr(studio, "preflight", lambda: None)

    def bake(d, path, out, progress):
        out.mkdir()
        (out / "links.json").write_text("{}")
        (out / "object.zip").write_bytes(b"partial")
        (out / "play.zip").write_bytes(b"partial")
        progress("Testing desktop")
        return {
            "native": 5,
            "rays": 2,
            "duplicate": True,
            "clients": {"desktop": {"brake": False}},
            "verified": False,
        }

    monkeypatch.setattr(studio, "bake", bake)
    new = lib.enqueue(author="rebake", parent=1)
    job = f.run(Plan(author="rebake", native=True, only=new))[0]
    assert job["status"] == "needs_review" and lib.backlog() == 1
    assert lib.read(new) == lib.read(1)
    assert "prefab" not in room.media(lib, job) and "scene" not in room.media(lib, job)
    assert "recipe" in room.media(lib, job)
    with pytest.raises(Invalid):
        f.play(new)
    assert not (src / "native").exists() and (lib.folder(new) / "native/object.zip").is_file()


def test_disk_guard_precedes_creator_and_studio(lib, monkeypatch):
    monkeypatch.setattr(factory, "MIN_SOURCE", 10**20)
    p = workflow.policy()
    with pytest.raises(Invalid, match="disk"):
        Factory(lib).run(Plan(author="codex", count=1, hosted_sessions=1, policy_id=p["revision"]))
    assert not lib.listing()


@pytest.mark.skipif(not shutil.which("lua"), reason="No Lua interpreter installed")
def test_lua_gameplay_state_machine_without_engine(tmp_path):
    driver = HERE / "lua" / "MF Use.lua"
    program = tmp_path / "exercise.lua"
    program.write_text(r"""
local game=assert(dofile(arg[1]))
local s=game:begin({mode="ride",rate=5.1})
assert(game:near())
s.px=6
assert(not game:button("use",true) and not game:button("cue",true))
assert(game:button("reset",true))
s=game.s
assert(game:button("use",true) and s.mounted and s.mounting==1)
assert(not game:button("use",true))
game:button("use",false)
for i=1,100 do game:step(.016,1,.2,0,10) end
assert(s.travelled>1 and s.speed>1 and s.yaw>0)
assert(not game:button("use",true) and s.mounted)
assert(game:button("cue",true) and s.cues==1)
assert(not game:button("cue",true))
game:button("brake",true)
for i=1,90 do game:step(.016,1,1,0,10) end
assert(s.speed==0 and game:button("use",true) and not s.mounted)
for _,mode in ipairs({"toggle","spring","latch"}) do
    s=game:begin({mode=mode,rate=2})
    assert(game:button("use",true) and not game:button("use",true))
    for i=1,80 do game:step(.016,0,0,0) end
    assert(s.amount==1 and s.spin>0)
    game:button("use",false)
    if mode~="spring" then
        assert(s.running)
        game:button("use",true)
        game:button("use",false)
    end
    for i=1,80 do game:step(.016,0,0,0) end
    assert(not s.running and s.amount==0)
end
""")
    subprocess.run(["lua", str(program), str(driver)], check=True, timeout=6)


def test_web_room_exposes_named_files_only_and_requires_same_origin(lib):
    from http.client import HTTPConnection

    job = Factory(lib).run(Plan())[0]
    with room.Room(lib) as app:
        worker = threading.Thread(target=app.serve_forever, args=(0.01,), daemon=True)
        worker.start()

        def send(path, payload=None, **headers):
            with __import__("contextlib").closing(
                HTTPConnection("127.0.0.1", app.server_port, timeout=4)
            ) as client:
                body = None if payload is None else encode(payload).encode("utf-8")
                client.request("GET" if body is None else "POST", path, body=body, headers=headers)
                r = client.getresponse()
                return r.status, r.read(), dict(r.getheaders())

        try:
            code, html, headers = send("/")
            assert (
                code == 200
                and app.secret.encode() in html
                and "nonce-" in headers["Content-Security-Policy"]
            )
            assert app.secret not in headers["Content-Security-Policy"]
            assert app.secret.encode() not in send("/status")[1]
            assert send("/", Host="foreign.example")[0] == 403
            assert send("/items/1/recipe")[1] == (lib.folder(1) / "recipe.zip").read_bytes()
            assert send("/items/1/recipe", Range="bytes=0-1")[:2] == (206, b"PK")
            assert (
                send("/items/1/recipe", Range="bytes=-7")[1]
                == (lib.folder(1) / "recipe.zip").read_bytes()[-7:]
            )
            assert send("/items/1/recipe", Range="bytes=10-2")[0] == 416
            assert send("/items/1/drawing")[1] == b"image"
            for bad in (
                "/.git/config",
                "/items/1/../../workflow.json",
                "/items/1/error",
                "/items/1/brief",
                "/items/1/scene",
                "/items/1/prefab",
                "/items/1/../creator.json",
                "/items/1/Montage",
            ):
                assert send(bad)[0] == 404
            request = dict(action="review", id=job["id"], decision="keep", note="Local note")
            keys = {"Origin": app.origin, room.WRITE_TOKEN: app.secret, "Content-Type": "application/json"}
            assert send("/action", request)[0] == 403
            assert send("/action", request, **{**keys, "Origin": "http://other.example"})[0] == 403
            assert send("/action", request, **{**keys, room.WRITE_TOKEN: "bad"})[0] == 403
            assert not lib.get(1)["decision"]
            assert send("/action", request, **keys)[0] == 200
            assert lib.get(1)["decision"] == "keep"
            assert b"Local note" not in send("/status")[1]
            assert b"Local note" in send("/item/1")[1]
            assert "Local note" not in (lib.home / "index.html").read_text()
            assert send("/action", dict(action="run-a-command"), **keys)[0] == 400
            assert send("/action", dict(action="start", author="codex", count=2), **keys)[0] == 400
            assert (
                send(
                    "/action",
                    dict(action="start", author="workshop", authorize="use-hosted-subscription"),
                    **keys,
                )[0]
                == 400
            )
            assert (
                send(
                    "/action", dict(action="commission", author="codex", brief="A mechanical moon"), **keys
                )[0]
                == 200
            )
            assert lib.get(2)["status"] == "queued" and not app.factory.snapshot()["running"]
            assert send("/action", dict(action="cancel", id=2), **keys)[0] == 200
            assert lib.get(2)["status"] == "cancelled"
            assert send("/action", dict(action="start", author="workshop", count=1), **keys)[0] == 200
            app.factory.join()
            assert lib.get(3)["status"] == "ready"
        finally:
            app.factory.stop()
            app.factory.join()
            app.shutdown()
            worker.join(3)


def test_refuse_media_symlinks(lib):
    item = Factory(lib).run(Plan())[0]
    proof = lib.folder(1) / "source/proof.png"
    proof.unlink()
    proof.symlink_to(lib.db)
    assert "drawing" not in room.media(lib, item)
    assert "factory.sqlite3" not in room.gallery(lib).read_text()


def test_studio_dependency_boundary_and_independent_wheel_measurement():
    from matterfactory.player import axle_turn
    from matterfactory.stage import stage

    d = roadster(0)
    label = compiler.key(d)
    files = {
        p["id"]: f"Voxels/{label} " + p["id"].replace("_", " ") + ".am" for p in [*d["parts"], *stage()]
    }
    files.update(scene=f"Scenes/{label}.aeScene", prefab=f"{label}/{label}.aePrefab")
    body, demo = studio.dependencies(d, files)
    assert not body.intersection(demo)
    assert any(p.endswith("MF Player.lua") for p in demo)
    assert not any("pilot" in p or "yard" in p or "Terrain" in p or "Player.lua" in p for p in body)
    assert len([p for p in body if p.endswith(".am")]) == len(d["parts"])
    assert len([p for p in body if p.endswith(".ogg")]) == 3
    with pytest.raises(Invalid):
        studio.dependencies(d, dict(files, frame="../../sensitive"))
    with pytest.raises(Invalid):
        studio.dependencies(d, files, label="../files")
    stable = dict(x=[1, 0, 0], up=[0, 1, 0], at=[0, 0, 0])
    assert not axle_turn(stable, dict(stable, x=[0, 0, -1], at=[2, 0, 3]))
    assert axle_turn(stable, dict(stable, x=[0, 1, 0], up=[-1, 0, 0]))


def test_replay_checks_pins_before_opening_studio(tmp_path):
    d = roadster(0)
    label = compiler.key(d)
    receipt = dict(key=label, design_sha256=digest(encode(d)), links_sha256="wrong")
    (tmp_path / "links.json").write_text("{}")
    with pytest.raises(Invalid, match="receipt"):
        studio.replay_files(d, tmp_path, tmp_path, receipt)
    with pytest.raises(Invalid, match="differs"):
        studio.replay_files(roadster(1), tmp_path, tmp_path, receipt)
    with pytest.raises(Invalid, match="label"):
        studio.replay_files(d, tmp_path, tmp_path, dict(receipt, key="../../../"))


def test_bad_filesystem_permissions_and_untrusted_import_view(tmp_path):
    root = tmp_path / "public"
    root.mkdir()
    root.chmod(0o755)
    with pytest.raises(Invalid):
        Library(root)
    link = tmp_path / "linked"
    link.symlink_to(root)
    with pytest.raises(Invalid):
        Library(link)
    with pytest.raises(Invalid):
        decode('{"name":"a","name":"b"}', limit=500000)


def test_edition_after_review_is_distinct(lib):
    f = Factory(lib)
    first = f.run(Plan())[0]
    revised = lib.review(first["id"], "revise", tuning={"palette": "Lagoon", "cue": "horn"})
    item = f.run(Plan(only=revised))[0]
    assert item["info"]["name"].startswith("Lagoon")
    assert "horn" in item["info"]["story"] and "bell" not in item["info"]["story"]


def test_lua_source_reproducibility_and_server_side_bake_contract():
    for d in (coffer(0), timebird(2), pump(0), fan(4), roadster(1)):
        sources = compiler.source(d)
        assert compiler.source(check(decode(encode(d))))["Install.lua"] == sources["Install.lua"]
        assert sources["Install.lua"].count(compiler.key(d)) >= 2
        build = sources["MF Build.lua"]
        assert "Vox:Add" in build and "Vox:Remove" in build
        assert ":Force(" in build and ":OnFinished(" in build and "Server:MakePrefab" in build
        assert all('AddComponent("Mesh")' not in script for script in sources.values())
        assert "self:sample(self.cue" in sources["MF Sound.lua"]
        assert "self.touch:addDragger" in sources["MF Player.lua"]


def test_parallel_creators_share_one_limit_and_leave_later_commissions_queued(lib, monkeypatch):
    barrier = threading.Barrier(2)
    lock = threading.Lock()
    calls = []

    def draft(prompt, profile, choice, dest, *, authorized, stop, prior):
        assert authorized and prior is None
        with lock:
            calls.append(dest)
        barrier.wait(10)
        return coffer(int(dest.name))

    monkeypatch.setattr(maker, "create", draft)
    monkeypatch.setattr(
        factory.shutil, "disk_usage", lambda path: shutil._ntuple_diskusage(2_000_000_000, 0, 2_000_000_000)
    )
    for n in range(3):
        lib.enqueue(author="codex", brief=f"New cabinet {n}")
    f = Factory(lib)
    p = Plan(
        author="codex",
        hosted_sessions=2,
        count=2,
        workers=2,
        interval=0,
        policy_id=workflow.policy()["revision"],
    )
    jobs = f.run(p)
    assert len(set(calls)) == len(calls) == len(jobs) == 2
    assert {j["id"] for j in jobs} == {1, 2}
    assert all(j["status"] == "ready" for j in jobs)
    assert lib.get(3)["status"] == "queued" and f.snapshot()["available"] == 0
    assert (
        f.run(
            Plan(
                author="codex", hosted_sessions=2, count=2, workers=2, review_limit=2, policy_id=p.policy_id
            )
        )
        == []
    )
    assert lib.get(3)["status"] == "queued"


@pytest.mark.parametrize(
    "workers,native,count", [(0, False, 2), (4, False, 4), (2, True, 2), (2, False, 1), (True, False, 2)]
)
def test_bad_parallel_combinations(workers, native, count):
    with pytest.raises(Invalid):
        Plan(
            author="codex",
            workers=workers,
            native=native,
            count=count,
            hosted_sessions=count,
            policy_id="a" * 64,
        ).validate()


def test_cross_section_drawings_are_source_measurements(tmp_path):
    from matterfactory.inspection import inspect, rotate, VIEWS

    d = coffer(0)
    folder = tmp_path / "inspection"
    data = inspect(d, folder)
    assert data["total"] == sum(data["materials"].values())
    assert data["changed"] > 0 and data["interior"]
    assert sum(data["interior"].values()) < data["total"]
    for entry in data["parts"]:
        assert sum(entry["materials"].values()) == entry["sampled"]
    for leaf in VIEWS.values():
        assert data["files"][leaf] == digest((folder / leaf).read_bytes())
    with pytest.raises(Invalid):
        inspect(d, folder)
    assert list(rotate({(2, 0, 0): True}, [0, 0, 0], 2, 3.141592653589793 / 2)) == [(-1, 2, 0)]


@pytest.mark.skipif(not shutil.which("node"), reason="A JS runtime is needed to compare preview grids")
def test_interactive_inspector_and_offline_grid_agree():
    from collections import Counter

    # Compare every sampled point, its colour and material, per part. Including cut voids.
    program = (
        (room.WEB / "volume.js").read_text()
        + """
    const fs=require("fs"),crypto=require("crypto");
    const {components,materials}=Volume.sample(JSON.parse(fs.readFileSync(0,"utf8")));
    const out=components.map(({cells})=>{
        const hash=crypto.createHash("sha256");
        for(const [index,c] of [...cells].sort((a,b)=>a[0]-b[0])){
          const rgb=(c&0xffffff).toString(16).padStart(6,"0");
          hash.update(index+" "+rgb+" "+materials[(c>>>24)-1]+"\\n");
        }
        const faces=Volume.surfaces(cells,materials);
        // Sum the original unit faces represented by the combined rectangles.
        let area=0;
        for(let i=3;i<faces.length;i+=24)area+=(faces[i]&1023)*(faces[i]>>10);
        return [hash.digest("hex"),area];
    });
    console.log(JSON.stringify(out));
    """
    )
    design = coffer(0)
    target = []

    def visit(part, grid, previous):
        entries = []
        area = Counter()
        for (x, y, z), c in grid.items():
            n = x + 512 + (y + 512) * 1024 + (z + 512) * 1048576
            entries.append((n, f"{n} {bytes(c[:3]).hex()} {c[3]}\n"))
            for k in (-1, 1):
                area["faces"] += sum(v not in grid for v in [(x + k, y, z), (x, y + k, z), (x, y, z + k)])
        target.append([digest("".join(s for _, s in sorted(entries))), area["faces"]])

    voxels(design, visit=visit)
    output = subprocess.run(
        ["node", "-e", program],
        input=encode(design),
        text=True,
        capture_output=True,
        check=True,
        timeout=18,
    )
    assert json.loads(output.stdout) == target


def test_server_bake_has_distinct_evidence_and_no_guest(lib, monkeypatch):
    f = Factory(lib)
    s = f.run(Plan())[0]
    calls = []

    def preflight(*, prefab_only):
        calls.append(prefab_only)

    def test_build(d, path, out, progress):
        out.mkdir()
        (out / "links.json").write_text("{}")
        (out / "object.zip").write_bytes(b"native")
        (out / "play.zip").write_bytes(b"scene")
        return {
            "native": len(d["parts"]),
            "mesh": 0,
            "rays": 14,
            "duplicate": True,
            "clients": {},
            "failures": {},
            "verified": False,
            "prefab_only": True,
            "motion": {p["id"]: int(p["drive"][0] != "fixed") for p in d["parts"]},
        }

    monkeypatch.setattr(studio, "MIN_PREFAB", 0)
    monkeypatch.setattr(studio, "preflight", preflight)
    monkeypatch.setattr(studio, "prefab", test_build)
    child = lib.enqueue(author="rebake", parent=s["id"])
    j = f.run(Plan(author="rebake", native=True, prefab_only=True, only=child))[0]
    assert calls == [True] and j["status"] == "built" and not j["result"]["verified"]
    assert lib.to_review() == [child]
    assert "prefab" in room.media(lib, j) and "scene" not in room.media(lib, j)
    assert room.card(lib, j)["test"]["serverOnly"]
    with pytest.raises(Invalid):
        f.play(child)
    with pytest.raises(Invalid):
        Plan(prefab_only=True).validate()
    with pytest.raises(Invalid):
        with studio.guest(type("E", (), {"prefab_only": True})(), Path(".")):
            pytest.fail("A prefab check must never open the guest")


@pytest.mark.skipif(not shutil.which("lua"), reason="No Lua interpreter installed")
def test_native_inclusion_has_one_narrow_refill_and_fails_closed(tmp_path):
    trial = tmp_path / "trace.lua"
    trial.write_text(r"""
function Vec3(x,y,z) return {x,y,z} end
function Box(v,size) return "liner" end
local b=dofile(arg[1])
b.origin=setmetatable({},{__add=function(_,v) return v end})
Vox={}
local responses,history
local function op(kind,shape)
    local x={}
    assert(shape=="liner")
    function x:Material(m) assert(m=="steel") return self end
    function x:Color() return self end
    function x:Force(target) assert(target=="isolated") return self end
    function x:OnError(fn) self.why=fn return self end
    function x:OnFinished(fn) self.finish=fn return self end
    function x:Run()
        history=history..kind
        local response=table.remove(responses,1)
        if response~="success" and response~="noop" then self.why(response) response="error" end
        self.finish({},1,response)
    end
    return x
end
function Vox:Add(s) return op("A",s) end
function Vox:Remove(s) return op("R",s) end
local function exercise(steps,expect,ok,material)
    responses,history=steps,""
    b.state,b.done,b.refills,b.bodies="baking",0,{},{case="isolated"}
    b.queue={{part={id="case"},brush={"box",material or "steel","123456",0,0,0,.1,.1,.1}}}
    b:advance()
    assert(history==expect)
    assert(b.state==(ok and "committed" or "failed"))
    assert(b.done==(ok and 1 or 0))
end
local buried="the op completed without writing a single voxel - it adds content, but nothing landed"
exercise({"success"},"A",true)
exercise({buried,"success","success"},"ARA",true)
assert(#b.refills==1 and b.refills[1].reason==buried and b.refills[1].part=="case")
exercise({buried,"success",buried},"ARA",false)
exercise({buried,"noop"},"AR",false)
exercise({"material invalid"},"A",false)
exercise({"noop"},"R",true,"cut")
exercise({buried},"R",false,"cut")
""")
    subprocess.run(["lua", str(trial), str(HERE / "lua" / "MF Build.lua")], check=True, timeout=5)


def test_native_depth_probes_distinguish_solid_liner_and_hollow(lib):
    from matterfactory.inspection import core_targets

    d = coffer(0)
    d["parts"][0]["brushes"] = [
        ["box", "steel", "000000", 0, 0, 0, 0.5, 0.5, 0.5],
        ["box", "wood", "ff2000", 0, 0, 0, 0.35, 0.35, 0.35],
        ["box", "cut", "000000", 0, 0, 0, 0.18, 0.18, 0.18],
    ]
    first = d["parts"][0]["id"]
    samples = [r for r in core_targets(d) if r["part"] == first]
    assert {s["material"] for s in samples} == {"steel", "wood"}
    for sample in samples:
        radius = max(map(abs, sample["point"]))
        assert radius > 0.09 and sample["depth"] >= 2
        assert (sample["material"] == "steel") == (radius > 0.175)


def test_collection_exports_unique_deliveries_without_private_context(lib, tmp_path, monkeypatch):
    from matterfactory import collection
    from urllib.parse import unquote

    monkeypatch.setattr(collection, "MIN_SOURCE", 0)
    f = Factory(lib)
    f.run(Plan())
    j = lib.enqueue(author="import", design=lib.read(1))
    f.run(Plan(author="import", only=j))
    lib.review(1, "keep", "This is a private note.")
    lib.enqueue(author="codex", brief="Not a distributable brief")
    out = tmp_path / "test.zip"
    all_items = collection.export(lib, out, kept_only=True)
    assert all_items["count"] == 1
    with zipfile.ZipFile(out) as z:
        page = z.read("index.html")
        assert b"This is a private note." not in page and b"Not a distributable brief" not in page
        assert str(lib.home).encode() not in page
        assert all(not name.endswith((".log", ".txt", ".sqlite3")) for name in z.namelist())
        assert not any(name.endswith("/request.json") for name in z.namelist())
        catalog = json.loads(z.read("catalog.json"))
        for r in catalog:
            assert all(unquote(name) in z.namelist() for name in r["media"].values())
        for name, value in json.loads(z.read("checksums.json")).items():
            assert digest(z.read(name)) == value
    with pytest.raises(Invalid):
        collection.export(lib, out)
    (lib.folder(j) / "source/proof.png").write_bytes(b"corrupt")
    with pytest.raises(Invalid, match="differs"):
        collection.export(lib, tmp_path / "other.zip")
    assert not (tmp_path / "other.zip").exists()


def test_compact_collection_only_repackages_installation_content(lib, tmp_path, monkeypatch):
    from io import BytesIO
    from matterfactory import collection

    monkeypatch.setattr(collection, "MIN_SOURCE", 0)
    Factory(lib).run(Plan())
    lib.review(1, "keep", "Private scoring goes here.")
    out = tmp_path / "sources.zip"
    original = lib.folder(1) / "recipe.zip"
    assert collection.export(lib, out, kept_only=True, compact=True, latest_only=True)["count"] == 1
    with zipfile.ZipFile(out) as z, zipfile.ZipFile(original) as before:
        page = z.read("index.html")
        assert b"Private scoring goes here." not in page and str(lib.home).encode() not in page
        assert b"Recipe collection with preview drawings" in page
        (row,) = json.loads(z.read("catalog.json"))
        files = row["media"]
        assert set(files) == {"recipe", "click", "mechanism", "design", "drawing", "sound"}
        assert z.read(files["drawing"]).startswith(b"\xff\xd8")
        assert not any(n.endswith(".png") for n in z.namelist())
        assert all(digest(z.read(n)) == val for n, val in json.loads(z.read("checksums.json")).items())
        with zipfile.ZipFile(BytesIO(z.read(files["recipe"]))) as recipe:
            manifest = json.loads(recipe.read("manifest.json"))
            assert manifest["source_archive_sha256"] == digest(original.read_bytes())
            assert set(before.namelist()) - set(recipe.namelist()) == {"proof.png", "reverse.png"}
            assert set(recipe.namelist()) == set(manifest["files"]) | {"manifest.json"}
            for name, sha in manifest["files"].items():
                assert recipe.read(name) == before.read(name) and digest(recipe.read(name)) == sha
            assert recipe.read("design.json") == z.read(files["design"])
    info = lib.get(1)["info"]
    info["files"]["Install.lua"] = "x" * 64
    with pytest.raises(Invalid, match="Changed source manifest"):
        collection.compact_recipe(original.read_bytes(), info)


def test_import_revision_preserves_prior_and_does_not_vote(lib):
    before = coffer(0)
    first = lib.enqueue(author="import", design=before)
    Factory(lib).run(Plan(author="import", only=first))
    after = copy.deepcopy(before)
    after["parts"][0]["brushes"].append(["ball", "bronze", "df9932", 0.1, 0.11, 0.08, 0.048])
    new = lib.enqueue(author="import", design=after, parent=first)
    item = Factory(lib).run(Plan(author="import", only=new))[0]
    assert item["parent"] == first and lib.read(first) == before and lib.read(new) == after
    assert not lib.get(first)["reviews"] and not item["reviews"]
    with pytest.raises(Invalid):
        lib.enqueue(author="import", design=after, parent=999)


@pytest.mark.skipif(not shutil.which("node"), reason="A JS runtime is needed to sample the joints")
def test_clearance_finds_midstroke_obstruction_islands_and_cut():
    from matterfactory.sweep import sample_motion

    d = coffer(0)
    d["parts"] = [
        dict(
            id="wall",
            pivot=[0, 0, 0],
            drive=["fixed", "z", 0],
            brushes=[
                ["box", "wood", "994400", 0, 0.25, 0, 0.07, 0.5, 0.5],
                ["box", "wood", "994400", 0, 0.75, 0, 0.07, 0.18, 0.16],
            ],
        ),
        dict(
            id="piston",
            pivot=[-0.3, 0.25, 0],
            drive=["slide", "x", 0.6],
            brushes=[["box", "steel", "bbbbbb", -0.3, 0.25, 0, 0.06, 0.085, 0.085]],
        ),
    ]
    result = sample_motion(d)
    assert result["density"] == 128 and result["poses"] == 33 and result["parts"]["wall"]["islands"] == 2
    (hit,) = result["contacts"]
    assert hit["pair"] == "wall/piston" and abs(hit["at"] - 16) <= 1
    assert hit["fraction"] > 0.8 and 0 < hit["poses"] < 12 and len(result["warnings"]) == 2
    d["parts"][0]["brushes"][-1] = ["box", "cut", "000000", 0, 0.25, 0, 0.1, 0.116, 0.116]
    result = sample_motion(d)
    assert not result["contacts"] and not result["warnings"]
    assert result["design_sha256"] == digest(encode(d))


def test_missing_diagnostic_keeps_source_available(tmp_path, monkeypatch):
    from matterfactory import sweep

    monkeypatch.setattr(sweep.shutil, "which", lambda _: None)
    output = tmp_path / "movement.json"
    assert sweep.examine(coffer(0), output) == {"unavailable": "Node runtime missing"}
    assert json.loads(output.read_text())["unavailable"]


def test_latest_view_keeps_branch_history_and_ignores_pending_rebuilds(lib, tmp_path, monkeypatch):
    from matterfactory import collection

    monkeypatch.setattr(collection, "MIN_SOURCE", 0)
    f = Factory(lib)
    base = f.run(Plan())[0]["id"]

    def edition(d, parent):
        child = lib.enqueue(author="import", design=d, parent=parent)
        return f.run(Plan(author="import", only=child))[0]["id"]

    first = edition(coffer(1), base)
    sister = edition(coffer(2), base)
    second = edition(coffer(3), first)
    lib.enqueue(author="rebake", parent=second)
    assert lib.editions() == lib.to_review() == [second, sister]
    assert len(lib.listing()) == 5 and lib.read(first) == coffer(1)
    lib.review(sister, "keep", "Enjoyed the hinge.")
    assert lib.to_review() == [second]
    pair = tmp_path / "current.zip"
    assert collection.export(lib, pair, latest_only=True)["count"] == 2
    with zipfile.ZipFile(pair) as f:
        assert [r["id"] for r in json.loads(f.read("catalog.json"))] == [second, sister]
        assert b"Enjoyed the hinge" not in f.read("index.html")
    assert collection.export(lib, tmp_path / "kept.zip", kept_only=True, latest_only=True)["count"] == 1


def test_mechanism_audio_is_selected_by_motion_and_material():
    from matterfactory.sfx import palette

    assert palette(roadster(0))["mechanism"] == "wheel"
    assert palette(pump(0))["mechanism"] == "air"
    assert palette(coffer(0))["mechanism"] == "timber"
    assert palette(timebird(0))["mechanism"] == "gears"
    for effect in ("air", "ratchet", "piston", "gears", "timber", "knock"):
        data = pcm(effect, 7)
        assert any(data) and data == pcm(effect, 7)
        assert len(data) == (10080 if effect == "knock" else 48000)


@pytest.mark.skipif(not shutil.which("lua"), reason="Host doubles require Lua")
def test_trusted_controller_exercise_and_cyclic_translation(tmp_path):
    from matterfactory.controls import exercise
    from matterfactory.inspection import PHASE, operated
    from matterfactory.frames import sweep
    import math

    d = fan(0)
    for i, kind in enumerate(("reciprocate", "stroke")):
        p = dict(
            id="follower" + str(i),
            pivot=[1, 1, 1],
            drive=[kind, "x", -0.1],
            brushes=[["box", "wood", "ff8800", 1, 1, 1, 0.1, 0.1, 0.1]],
        )
        d["parts"].append(p)
        coords = {x[0] for x in sweep(p)}
        assert min(coords) == pytest.approx(0.85)
        assert max(coords) == pytest.approx(1.05 if kind == "stroke" else 1.15)
        scale = math.sin(PHASE) if kind == "reciprocate" else (1 - math.cos(PHASE)) / 2
        assert list(operated(p, {(0, 0, 0): True}, density=128)) == [(round(-0.1 * scale * 128), 0, 0)]
    with pytest.raises(Invalid, match="toggle"):
        check(dict(d, mode="latch"))
    for d in (d, roadster(2), pump(0), coffer(0)):
        folder = compiler.script_folder(tmp_path, d)
        folder.mkdir(parents=True)
        for k, src in compiler.source(d).items():
            (folder / k).write_text(src)
        report = exercise(d, tmp_path, compiler.key(d))
        assert report["passed"] and report["frames"] > 100 and report["sound_requests"] >= 3
        assert report["moved"] == summary(d)["moving"] and report["modules"]["MF Use.lua"]
        (folder / "MF Rig.lua").write_text('error("should never be evaluated")')
        with pytest.raises(Invalid, match="Unrecognised"):
            exercise(d, tmp_path, compiler.key(d))


@pytest.mark.skipif(not shutil.which("node"), reason="Node is needed for clearance checks")
def test_workshop_plans_clear_mechanical_sweeps():
    from matterfactory.sweep import sample_motion

    for family in FAMILIES:
        d = director.workshop(family, 0)
        assert len({b[1] for p in d["parts"] for b in p["brushes"] if b[1] not in {"cut", "paint"}}) >= 4
        # A workshop colour belongs to the underlying stock. No template
        # should need a solid paint brush to stand in for structure.
        assert all(b[1] != "paint" for p in d["parts"] for b in p["brushes"]), family
        report = sample_motion(d)
        assert not report["warnings"] and not report["contacts"], (family, report)
        assert all(m["islands"] == 1 for m in report["parts"].values()), family


def test_batch_bakes_respect_reviews_and_fail_closed(lib, monkeypatch, capsys):
    from matterfactory.cli import main

    f = Factory(lib)
    f.run(Plan(count=5, interval=0))
    lib.review(1, "keep")
    lib.review(2, "pass")
    lib.review(4, "revise", tuning={"cue": "clack"})
    assert lib.pending_bakes(8) == (1, 5, 3)
    assert lib.pending_bakes(1, kept_only=True) == (1,)
    assert main(["--home", str(lib.home), "bake-library", "--dry-run", "--limit", "2"]) == 0
    preview = json.loads(capsys.readouterr().out)
    assert preview["recipes"] == [1, 5] and preview["model_sessions"] == 0 and not preview["players"]
    assert len(lib.listing()) == 6
    for parents in ((), (True,), (2, 2), (0,), ("3",)):
        with pytest.raises(Invalid):
            Plan.bakes(parents)
    with pytest.raises(Invalid):
        Plan(parents=(1,)).validate()
    with pytest.raises(Invalid):
        lib.pending_bakes(True)
    with pytest.raises(Invalid):
        lib.pending_bakes(8, players=1)
    monkeypatch.setattr(studio, "MIN_PREFAB", 10**22)
    with pytest.raises(Invalid, match="Low space"):
        f.run(Plan.bakes(lib.pending_bakes(3)))
    assert len(lib.listing()) == 6
    checks = []

    def build(d, path, out, progress):
        out.mkdir()
        (out / "links.json").write_text("{}")
        (out / "object.zip").write_bytes(b"native")
        if len(checks) > 1:
            raise ValueError("Simulated interrupted binding")
        return {
            "native": len(d["parts"]),
            "mesh": 0,
            "clients": {},
            "failures": {},
            "verified": False,
            "prefab_only": True,
            "duplicate": True,
            "motion": {p["id"]: int(p["drive"][0] != "fixed") for p in d["parts"]},
        }

    monkeypatch.setattr(studio, "MIN_PREFAB", 0)
    monkeypatch.setattr(studio, "preflight", lambda *, prefab_only: checks.append(prefab_only))
    monkeypatch.setattr(studio, "prefab", build)
    jobs = f.run(Plan.bakes(lib.pending_bakes(3)))
    assert checks == [True, True]
    assert [(j["parent"], j["status"]) for j in jobs] == [(1, "built"), (5, "needs_review")]
    assert len(lib.listing()) == 8 and lib.get(6)["status"] == "queued"
    assert lib.read(7) == lib.read(1) and lib.pending_bakes(10, kept_only=True) == ()
    assert lib.pending_bakes(10, players=True, kept_only=True) == (7,)
    lib.review(7, "pass")
    assert lib.pending_bakes(10, players=True, kept_only=True) == ()
    assert 7 not in lib.pending_bakes(10, players=True)
    lib.review(7, "clear")
    assert 7 in lib.pending_bakes(10, players=True)


def linked_design():
    d = fan(0)
    parts = []

    def part(label, x, y, z, drive, parent=None):
        piece = dict(
            id=label,
            pivot=[x, y, z],
            drive=drive,
            brushes=[["box", "wood", "dfeaa9", x, y, z, 0.06, 0.06, 0.06]],
        )
        if parent:
            piece["parent"] = parent
        parts.append(piece)

    part("base", 0, 0.1, 0, ["fixed", "z", 0])
    part("wheel", 0, 0.65, 0, ["spin", "z", 1])
    part("hub", 0.4, 0.65, 0, ["spin", "z", -1], "wheel")
    part("saddle", 0.4, 0.75, 0, ["stroke", "y", 0.12], "hub")
    part("tail", 0.4, 0.8, 0.1, ["rock", "x", -27], "saddle")
    part("ears", 0.4, 0.8, -0.1, ["sweep", "z", 35], "saddle")
    return check(dict(d, parts=parts))


def test_carried_joint_order_and_camera():
    from matterfactory.frames import linked_sweep
    from matterfactory.inspection import PHASE, operated
    import math

    d = linked_design()
    parts = d["parts"]
    by_id = {p["id"]: p for p in parts}
    halo = list(linked_sweep(parts[3], by_id))
    assert min(x for x, y, z in halo) < -0.42 and max(y for x, y, z in halo) > 1.23
    grid = {(x, y, 0): True for x in range(38, 42) for y in range(73, 77)}
    v = operated(parts[3], grid, density=100, by_id=by_id)
    assert sum(x + 0.5 for x, y, z in v) / len(v) == pytest.approx(40 * math.cos(PHASE), abs=1.5)
    assert sum(y + 0.5 for x, y, z in v) / len(v) == pytest.approx(
        75 + 40 * math.sin(PHASE) + 6 * (1 - math.cos(PHASE)), abs=1.5
    )
    for bad in ("tail", "hub", "base", "missing", {}, False):
        with pytest.raises(Invalid, match="earlier"):
            check(dict(d, parts=parts[:2] + [dict(parts[2], parent=bad)]))
    for drive in ("rock", "sweep"):
        with pytest.raises(Invalid, match="toggle"):
            check(dict(d, mode="latch", parts=[parts[0], dict(parts[1], drive=[drive, "z", 15])]))


@pytest.mark.skipif(not shutil.which("lua") or not shutil.which("node"), reason="Lua and Node needed")
def test_nested_wheel_and_saddle_in_lua_and_drawings(tmp_path):
    from matterfactory.controls import exercise
    from matterfactory.sweep import sample_motion

    d = linked_design()
    folder = compiler.script_folder(tmp_path, d)
    folder.mkdir(parents=True)
    for k, v in compiler.source(d).items():
        (folder / k).write_text(v)
    report = exercise(d, tmp_path, compiler.key(d))
    assert report["passed"] and report["moved"] == 5
    movement = sample_motion(d)
    assert not movement["warnings"] and not movement["contacts"]
    # A saddle staying upright and bobbing on the counter-spun hub must reach
    # this target above its orbit at a quarter turn.
    d["parts"][0]["brushes"].append(["box", "steel", "000111", 0, 1.21, 0, 0.06, 0.06, 0.06])
    hit = sample_motion(d)
    assert any("saddle" in item["pair"] and "base" in item["pair"] for item in hit["contacts"])


@pytest.mark.skipif(not shutil.which("node"), reason="A JS runtime is needed to sample the cores")
def test_material_check_is_per_part_and_requires_the_same_substrate(tmp_path):
    from matterfactory.sweep import stock

    d = fan(0)
    d["parts"] = [
        dict(
            id="fixture",
            pivot=[0, 0, 0],
            drive=["fixed", "z", 0],
            brushes=[
                ["box", "steel", "111111", 0, 0.125, 0, 0.25, 0.25, 0.25],
                ["box", "copper", "220011", 0, 0.125, 0, 0.25, 0.25, 0.25 / 16 + 0.0005],
            ],
        ),
        dict(
            id="plate",
            pivot=[0, 0.265625, 0],
            drive=["spin", "z", 1],
            brushes=[["box", "steel", "112211", 0, 0.2578125, 0, 0.25, 0.016, 0.25]],
        ),
        dict(
            id="flyaway",
            pivot=[0, 0.9, 0],
            drive=["spin", "z", -1],
            brushes=[["box", "steel", "112211", 0, 0.9, 0, 0.125, 0.125, 0.125]],
        ),
    ]
    report = stock(d, tmp_path / "stock.json")
    assert report["density"] == 128 and report["empty"] == []
    assert report["unlinked"] == ["flyaway"] and report["supports"]["plate"] == 0
    assert report["thin"] == ["plate"] and report["overlap"] == 0
    assert report["materials"]["copper"] == {"cells": 2048, "inner": 0}
    assert report["parts"]["fixture"]["inner"] == 2 * 13 * 30 * 30
    assert report["design_sha256"] == digest(encode(d))
    with pytest.raises(FileExistsError):
        stock(d, tmp_path / "stock.json")


def test_reviews_of_custom_rides_and_rebakes_feed_the_director(lib):
    assert director.MODES == {key: fn(0)["mode"] for key, fn in FAMILIES.items()}
    factory = Factory(lib)
    # Begin with a neutral family mix where the next selection would be a bicycle.
    i = lib.enqueue(author="import", design=roadster(0))
    factory.run(Plan(author="import", only=i))

    def choice():
        with lib.transaction() as con:
            return lib.direction(con)

    assert choice() == dict(family="roadster", votes=0)
    lib.review(i, "pass", "Sensitive reviewer note")
    assert choice()["family"] != "roadster" and choice()["votes"] == 1
    j = lib.enqueue(author="import", design=roadster(0), parent=i)
    factory.run(Plan(author="import", only=j))
    lib.review(j, "keep")
    assert choice() == dict(family="roadster", votes=1)
    lib.review(i, "clear")
    assert choice() == dict(family="roadster", votes=0)
    lib.review(i, "pass")
    auto = lib.claim("workshop")
    assert auto["family"] != "roadster" and "Sensitive" not in encode(auto)
    assert room.status(lib, offline=True)["direction"] is None


@pytest.mark.skipif(not shutil.which("lua"), reason="Lua needed for the rider")
def test_full_turn_and_pedal_alignment_comes_from_geometry_not_labels(tmp_path):
    from matterfactory.rider import simulate
    from matterfactory.fit import anchors, substrate

    d = roadster(0)
    # Opposed cleaning brushes also driven by travel are not the pedal crank.
    extra = {
        "id": "broom",
        "drive": ["crank", "y", -4],
        "pivot": [1, 0.18, 0],
        "brushes": [["rod", "rubber", "222222", 1, 0.14, 0, 1, 0.22, 0, 0.1]],
    }
    d["parts"].insert(0, extra)
    arms = anchors(d)
    assert arms["feet"]["id"] == "pedals" and arms["hands"]["id"] == "handlebars"
    for p in d["parts"]:
        if p["id"] == "handlebars":
            assert substrate(p, arms["hands"]["r"]) == "leather"
            p["id"] = "custom_fork"
        elif p["id"] == "pedals":
            p["id"] = "foot_supports"
    r, samples = simulate(d)
    assert r["anchors"]["hands"]["id"] == "custom_fork"
    assert r["anchors"]["feet"]["id"] == "foot_supports"
    assert r["frames"] == 433 and r["passed"]
    assert max(r[k] for k in ("hand_error_m", "sole_error_m", "lateral_error_m", "joint_error_m")) < 0.00001
    assert samples[0]["forearmr"] != samples[1]["forearmr"]
    assert samples[0]["bootl"] != samples[1]["bootl"]
    steering = next(p for p in d["parts"] if p["id"] == "custom_fork")
    steering["brushes"].append(["box", "cut", "000000", 0.3, 1.08, 0.21, 0.32, 0.24, 0.28])
    failed, _ = simulate(d)
    assert not failed["passed"] and failed["hand_error_m"] is None


def test_material_and_archive_report_cannot_certify_a_missing_measurement(lib):
    from matterfactory.audit import current
    from matterfactory.sweep import observation

    d = fan(0)
    d["parts"][0]["brushes"][0][1] = "bedrock"
    i = lib.enqueue(author="import", design=d)
    row = Factory(lib).run(Plan(author="import", only=i))[0]
    assert "bedrock" in row["info"]["caveat"]
    root = lib.folder(i)
    first = current(lib)
    assert first["counts"]["checked_deliveries"] == 1 and i in first["issues"]
    assert "controllers" not in first["counts"]
    original = dict(
        schema="matterfactory.sweep/1", density=76, design_sha256=row["info"]["design_sha256"], parts={}
    )
    (root / "movement.json").write_text(json.dumps(original))
    supplement = root / "movement-128.json"
    supplement.write_text(json.dumps(dict(original, density=128, design_sha256="changed")))
    assert observation(root, "movement", original["design_sha256"]) == original
    supplement.write_text(json.dumps(dict(original, density=128)))
    assert observation(root, "movement", original["design_sha256"])["density"] == 128
    (root / "recipe.zip").write_bytes(b"tamper")
    assert "checked_deliveries" not in current(lib)["counts"]


@pytest.mark.skipif(not shutil.which("node"), reason="Node needed for the page grid comparison")
def test_sparse_pages_match_coloured_maps_and_owners():
    program = r"""
    const {Cells,Owners}=require("./pages.js");
    const {sample}=require("./volume.js");
    const assert=require("node:assert/strict");
    const design=JSON.parse(require("node:fs").readFileSync(0,"utf8"));
    const grid=new Cells();
    const owner=new Owners(["a","b"]);
    const indices=[0,1,15,16,1023,1024,15<<10,16<<10,15<<20,16<<20,1024**3-1];
    for(const n of indices){grid.set(n,0x01aabbcc);owner.set(n,"a");owner.set(n,"b")}
    assert.deepEqual(new Set(grid.keys()),new Set(indices));
    for(const n of indices){assert.equal(grid.get(n),0x01aabbcc);assert.equal(owner.get(n),"b")}
    assert.equal(grid.size,indices.length);
    owner.clear();
    assert.equal(owner.get(1024),undefined);
    assert.ok(grid.delete(1023)&&!grid.delete(1023));
    grid.release();
    const slow=sample(design,128),fast=sample(design,128,Cells);
    for(const [i,{cells}] of slow.components.entries()){
        const result=fast.components[i].cells;
        assert.equal(result.size,cells.size);
        for(const [index,value] of cells)assert.equal(result.get(index),value);
        for(const [index,value] of result)assert.equal(cells.get(index),value);
    }
    """
    subprocess.run(
        ["node", "-e", program], cwd=HERE / "web", input=encode(fan(0)), text=True, check=True, timeout=20
    )


@pytest.mark.skipif(not shutil.which("node"), reason="Node needed for layer inspection")
def test_layer_intervals_are_independent_cuttable_solids():
    program = r"""
    const L=require("./layers.js"), assert=require("node:assert/strict");
    const box=(m,h)=>["box",m,"886644",0,0,0,1,h,1];
    const sample={parts:[{id:"case",brushes:[box("steel",1),box("wood",.8),box("cut",.4)]},
      {id:"insert",brushes:[["ball","rubber","003322",0,0,0,.1]]}]};
    const scene=L.prepare(sample);
    const rows=L.measure(scene,0,0);
    const flatten=rows=>rows.map(r=>[Math.round(1000*(r.b-r.a)),...r.layers.map(l=>l.material)]);
    assert.deepEqual(flatten(rows),[[100,"steel"],[200,"wood"],[100],[200,"rubber"],[100],[200,"wood"],[100,"steel"]]);
    assert.deepEqual(flatten(L.measure(L.prepare(sample,"xyz","case"),0,0)),
      [[100,"steel"],[200,"wood"],[400],[200,"wood"],[100,"steel"]]);
    assert.deepEqual(L.measure(scene,3,3),[]);
    assert.ok(L.find(scene).score>=5);
    function shaft(shape,a,b,r=.25){
      return L.prepare({parts:[{id:"axle",brushes:[[shape,"steel","eeeeee",...a,...b,r]]}]});
    }
    const upright=shaft("rod",[0,.4,0],[0,-.4,0]);
    const round=shaft("bar",[0,.4,0],[0,-.4,0]);
    const flat=shaft("rod",[-.5,0,0],[.5,0,0]);
    const angled=shaft("rod",[-.5,-.5,0],[.5,.5,0]);
    assert.deepEqual(flatten(L.measure(upright,0,0)),[[800,"steel"]]);
    assert.deepEqual(flatten(L.measure(round,0,0)),[[1300,"steel"]]);
    assert.deepEqual(flatten(L.measure(flat,0,.15)),[[400,"steel"]]);
    assert.deepEqual(flatten(L.measure(angled,0,0)),[[707,"steel"]]);
    assert.deepEqual(L.measure(flat,.6,0),[]);
    assert.deepEqual(L.measure(round,.21,.21),[]);
    sample.parts.push({id:"second",brushes:[box("ceramic",.08)]});
    assert.ok(L.measure(L.prepare(sample),0,0).some(r=>r.layers.length===2));
    """
    subprocess.run([shutil.which("node"), "-e", program], cwd=HERE / "web", env={}, timeout=10, check=True)


@pytest.mark.skipif(not shutil.which("node"), reason="Node needed for layer comparison")
@pytest.mark.parametrize("plan", [roadster, fan, coffer])
def test_material_profiles_match_128_grid(plan):
    from matterfactory.audit import check_sections

    d = plan(0)
    report = check_sections(d)
    assert report["lines"] >= len(d["parts"]) * 6
    assert report["tested"] > report["solid"] > 100
    assert report["disagree"] == 0 and not report["examples"]


def test_quarter_turn_requires_a_genuine_selector():
    d = director.workshop("carousel", 0)
    assert d["mode"] == "index" and compiler.palette(d)["mechanism"] == "ratchet"
    with pytest.raises(Invalid, match="steps per second"):
        check(dict(d, rate=0.2))
    broken = copy.deepcopy(d)
    rotor = next(p for p in broken["parts"] if p["drive"][0] == "spin")
    rotor["drive"][2] = 0.25
    with pytest.raises(Invalid, match="ratios"):
        check(broken)
    rotor["drive"][2] = 2
    with pytest.raises(Invalid, match="odd spin"):
        check(broken)
    rotor["drive"][0] = "wave"
    with pytest.raises(Invalid, match="Unsupported index"):
        check(broken)
    assert "Next" in director.tune(d, {"cue": "clack"})["story"]


@pytest.mark.skipif(not shutil.which("lua"), reason="Host doubles require Lua")
@pytest.mark.parametrize("rate", [0.5, 0.9, 1.375, 2])
def test_index_rejects_repeated_presses_and_stops_at_each_detent(rate, tmp_path):
    from matterfactory.controls import exercise

    d = dict(director.workshop("carousel", 1), rate=rate)
    folder = compiler.script_folder(tmp_path, d)
    folder.mkdir(parents=True)
    for k, src in compiler.source(d).items():
        (folder / k).write_text(src)
    record = exercise(d, tmp_path, compiler.key(d))
    assert record["passed"] and record["moved"] == 3 and record["sound_requests"] >= 10


@pytest.mark.skipif(not shutil.which("node"), reason="JavaScript preview requires Node")
def test_index_advance_is_continuous_across_a_full_turn():
    code = r"""
    const {advanceIndex}=require("./volume.js"),assert=require("node:assert/strict");
    for(const rate of [.5,.9,2]){
      const s={progress:0,turns:0,slot:0,active:false,amount:0,spin:0};
      for(let step=1;step<=12;step++){
        s.active=true;
        const start=s.spin;
        advanceIndex(s,.5/rate,rate);
        assert.ok(Math.abs(s.spin-start-Math.PI/4)<1e-10);
        assert.ok(s.active&&s.amount===1);
        advanceIndex(s,.51/rate,rate);
        assert.ok(!s.active&&s.amount===0&&s.slot===step%4);
        const angle=s.spin;
        assert.ok(Math.abs(angle-start-Math.PI/2)<1e-10);
        advanceIndex(s,20,rate);
        assert.equal(s.spin,angle);
      }
    }
    """
    subprocess.run([shutil.which("node"), "-e", code], cwd=HERE / "web", env={}, timeout=8, check=True)


@pytest.mark.skipif(not shutil.which("node"), reason="Node needed for extra poses")
def test_extended_sweep_sees_an_interference_between_ordinary_samples():
    import math
    from matterfactory.sweep import sample_motion

    d = fan(0)
    a = math.pi / 32
    d["parts"] = [
        {
            "id": "stop",
            "pivot": [0, 0, 0],
            "drive": ["fixed", "z", 0],
            "brushes": [["ball", "steel", "112233", 0.9 * math.cos(a), 1.1 + 0.9 * math.sin(a), 0, 0.035]],
        },
        {
            "id": "pendant",
            "pivot": [0, 1.1, 0],
            "drive": ["spin", "z", 1],
            "brushes": [["ball", "bronze", "663311", 0.9, 1.1, 0, 0.035]],
        },
    ]
    ordinary = sample_motion(d)
    assert ordinary["poses"] == 33 and not ordinary["contacts"]
    extra = sample_motion(d, extended=True)
    assert extra["span"]["periodic"] and extra["poses"] > 150
    assert extra["warnings"] and extra["contacts"][0]["at"] >= 33
    assert extra["contacts"][0]["state"]["spin"] == pytest.approx(a, abs=0.03)
    assert extra["under"] is None
    d["parts"][1]["pivot"][1] = 0.9
    d["parts"][1]["drive"][2] = 2 / 3
    r = sample_motion(d, extended=True)
    assert r["under"]["part"] == "pendant" and r["span"]["turns"] == 3
    assert any("floor clearance" in note for note in r["warnings"])


@pytest.mark.skipif(not shutil.which("lua"), reason="Lua needed for the rider")
def test_counterrotating_pedals_with_bored_spindles():
    from matterfactory.rider import simulate
    from matterfactory.fit import anchors, substrate

    d = roadster(0)
    crank = d["parts"][-1]
    assert crank["id"] == "pedals"
    crank["brushes"] = [["rod", "steel", "111111", -0.095, 0.318, -0.11, -0.095, 0.318, 0.11, 0.015]]
    for sign, side in ((-1, "left"), (1, "right")):
        x, y, z = -0.095 + 0.117 * sign, 0.318 + 0.106 * sign, 0.158 * sign
        tread = dict(
            id=side,
            parent="pedals",
            pivot=[x, y, z],
            drive=["crank", "z", -1],
            brushes=[
                ["box", "rubber", "333333", x, y, z, 0.115, 0.055, 0.067],
                ["rod", "cut", "000000", x, y, z - 0.06, x, y, z + 0.06, 0.02],
                ["box", "plastic", "eecc00", x + 0.05, y, z, 0.018, 0.021, 0.055],
            ],
        )
        d["parts"].append(tread)
        assert not substrate(tread, tread["pivot"])
    fit = anchors(d)
    for side in ("left", "right"):
        pad = fit["feet"][side[0]]
        assert pad["body"]["id"] == side
        assert pad["at"][:2] == pad["body"]["pivot"][:2]
        assert 0.18 < abs(pad["at"][2]) < 0.192
        assert pad["support"][1] == pytest.approx(0.0275)
    result, _ = simulate(d)
    assert result["frames"] == 433 and result["passed"] and result["sole_error_m"] < 1e-8
    # A different ratio no longer keeps the sole level.
    d["parts"][-1]["drive"][2] = -2
    assert "feet" not in anchors(d)


@pytest.mark.skipif(not shutil.which("lua"), reason="Lua needed for the controller simulation")
def test_followers_share_an_offset_crank_without_displacing_the_rest_pose(tmp_path):
    import math
    from matterfactory.controls import exercise
    from matterfactory.frames import follower, limits
    from matterfactory.inspection import operated

    d = fan(0)
    for i, kind in enumerate(("reciprocate", "stroke", "rock", "sweep")):
        phase = 120 if i % 2 == 0 else -120
        amount = 0.087 if i < 2 else 32
        p = dict(
            id="cam" + str(i),
            pivot=[1, 1, 1],
            drive=[kind, "y", amount],
            phase=phase,
            brushes=[["box", "bronze", "cb8322", 1, 1, 1, 0.1, 0.1, 0.1]],
        )
        d["parts"].append(p)
        assert follower(p, 0) == pytest.approx(0)
        assert follower(p, math.tau) == pytest.approx(0)
        a, b = limits(p)
        assert a < 0 < b
        assert b - a == pytest.approx(amount * (2 if i % 2 == 0 else 1))
        if i < 2:
            delta = -math.sqrt(3) if kind == "reciprocate" else -0.5
            assert follower(p, math.pi) == pytest.approx(delta)
            assert list(operated(p, {(0, 0, 0): True}, density=128, phase=math.pi)) == [
                (0, round(amount * delta * 128), 0)
            ]
    folder = compiler.script_folder(tmp_path, d)
    folder.mkdir(parents=True)
    for name, src in compiler.source(d).items():
        (folder / name).write_text(src)
    report = exercise(d, tmp_path, compiler.key(d))
    assert report["passed"] and report["moved"] == summary(d)["moving"]
    d["parts"][-1]["phase"] = 361
    with pytest.raises(Invalid, match="phase"):
        check(d)
    del d["parts"][-1]["phase"]
    d["parts"][0]["phase"] = 0
    with pytest.raises(Invalid, match="cyclic"):
        check(d)


@pytest.mark.skipif(not shutil.which("node"), reason="Node needed for profile intersections")
def test_interfaces_measure_subcell_overlap_and_respect_cut_order():
    from matterfactory.audit import check_interfaces

    d = fan(0)
    d["parts"] = [
        dict(
            id="journal",
            pivot=[0, 1, 0],
            drive=["fixed", "z", 0],
            brushes=[["box", "steel", "888888", 0, 1, -0.05, 0.10, 0.10, 0.10]],
        ),
        dict(
            id="slider",
            pivot=[0, 1, 0],
            drive=["slide", "z", 0.04],
            brushes=[["box", "wood", "aa9988", 0, 1, 0.049, 0.10, 0.10, 0.10]],
        ),
    ]
    report = check_interfaces(d)
    assert report["rays"] > 0 and len(report["pairs"]) == 1
    pair = report["pairs"][0]
    assert pair["pair"] == ["journal", "slider"]
    row = next(o for o in pair["observations"] if o["direction"] == "z")
    assert row["max_mm"] == pytest.approx(1)
    assert row["volume_mm3"] == pytest.approx(10000)
    d["parts"][1]["brushes"][0][5] = 0.05
    assert not check_interfaces(d)["pairs"]
    d["parts"][1]["brushes"][0][5] = 0.049
    d["parts"][0]["brushes"].append(["box", "cut", "000000", 0, 1, 0, 0.12, 0.12, 0.02])
    assert not check_interfaces(d)["pairs"]
    d["parts"][0]["brushes"].append(["box", "bronze", "aa8733", 0, 1, -0.005, 0.025, 0.02, 0.02])
    assert check_interfaces(d)["pairs"]


def test_native_inventory_includes_local_probes_and_checks_each_body(tmp_path):
    from matterfactory.materials import compare, inventory, remeasure, targets

    d = fan(0)
    d["parts"] = [
        dict(
            id="iron",
            drive=["fixed", "z", 0],
            pivot=[0, 0, 0],
            brushes=[
                ["box", "steel", "333333", 0, 0.5, 0, 0.4, 0.4, 0.4],
                ["rod", "bronze", "cb8322", 0, 0.4, 0, 0, 0.6, 0, 0.06],
                ["box", "cut", "000000", 0, 0.5, 0, 0.04, 0.05, 0.05],
            ],
        ),
        dict(
            id="pin",
            drive=["slide", "z", 0.16],
            pivot=[0, 1.1, 0],
            brushes=[["rod", "steel", "333333", 0, 1, -0.15, 0, 1, 0.15, 0.075]],
        ),
    ]
    check(d)
    billet, shaft = targets(d)
    assert billet["materials"] == ["bronze", "steel"] and shaft["materials"] == ["steel"]
    assert billet["size"] == [0.52, 0.52, 0.52] and shaft["centre"] == [0, 1, 0]
    rows = [
        dict(status="success", id="iron", stats=dict(steel=0.061)),
        dict(status="success", id="pin", stats=dict(steel=0.005)),
    ]
    a = compare(d, tmp_path, rows)
    assert a["summary"]["density"] == 76
    assert a["summary"]["missing"] == [["iron", "bronze"]]
    removed = [dict(part="iron", stats=dict(bronze=0.002, steel=0.0001))]
    a = compare(d, tmp_path, rows, removed)
    assert a["summary"]["tested"] == a["summary"]["matched"] == 3
    assert a["parts"]["iron"]["actual_cubic_metres"] == pytest.approx(0.0631)
    assert a["parts"]["iron"]["studio_cubic_metres"]["steel"] == pytest.approx(0.0611)
    assert a["parts"]["pin"]["actual_cubic_metres"] == pytest.approx(0.005)
    native = tmp_path / "native"
    native.mkdir()
    removed[0].update(status="success", material="bronze", amount=0.002)
    trace = dict(targets=targets(d), trace=dict(done=True, rows=rows))
    cores = dict(targets=[dict(part="iron", material="bronze")], observed=removed, matched=1)
    for k, obj in (("removed", trace), ("interiors", cores), ("composition", a)):
        (native / (k + ".json")).write_text(encode(obj))
    recomputed = remeasure(d, tmp_path, a["summary"])
    assert inventory(recomputed) == [
        ["iron", "bronze", a["parts"]["iron"]["grid_cells"]["bronze"], 0.002],
        ["iron", "steel", a["parts"]["iron"]["grid_cells"]["steel"], pytest.approx(0.0611)],
        ["pin", "steel", a["parts"]["pin"]["grid_cells"]["steel"], 0.005],
    ]
    # A receipt claiming the same number of matching parts can still contain a changed volume.
    forged = copy.deepcopy(a)
    forged["parts"]["pin"]["studio_cubic_metres"]["steel"] *= 2
    (native / "composition.json").write_text(encode(forged))
    with pytest.raises(Invalid, match="counts changed"):
        remeasure(d, tmp_path, a["summary"])
    cores["observed"][0]["material"] = "steel"
    (native / "interiors.json").write_text(encode(cores))
    with pytest.raises(Invalid, match="depth probe"):
        remeasure(d, tmp_path, a["summary"])
    with pytest.raises(Invalid, match="Missing"):
        compare(d, tmp_path, rows[:1])
    with pytest.raises(Invalid, match="Incomplete"):
        compare(d, tmp_path, list(reversed(rows)))
    for stats in ({"paint": 1.0}, {"steel": -1}, {"steel": float("inf")}, {"steel": True}):
        rows[-1]["stats"] = stats
        with pytest.raises(Invalid, match="Invalid native"):
            compare(d, tmp_path, rows)


def test_native_package_blocks_aliases_and_escapes_titles():
    from matterfactory.prefabs import reserve, guide

    paths, guids = set(), set()
    reserve("a/Fork.am.zma", paths, "1" * 32, guids)
    with pytest.raises(Invalid, match="Duplicate"):
        reserve("a/fork.AM.ZMA", paths, "2" * 32, guids)
    with pytest.raises(Invalid, match="Duplicate"):
        reserve("b/Wheel.am.zma", paths, "1" * 32, guids)
    row = dict(
        key="MF0123456789ab",
        name='<img src=x onerror="evil">',
        mode="ride",
        status="built",
        volumes=5,
        source="Recipes/sample.json",
        prefab="Montage/p/p.aePrefab",
    )
    data = guide([row], {row["key"]: "Drawings/test.png"}).decode()
    assert "<img src=x" not in data and "&lt;img" in data
    assert "Server checked" in data and "Drawings/test.png" in data


def test_native_package_requires_checked_assets_and_a_matching_engine(lib, tmp_path, monkeypatch):
    from matterfactory import collection, prefabs
    from matterfactory.cli import parser

    with pytest.raises(SystemExit):
        parser().parse_args(["export", "prop.zip", "--prefabs", "--compact"])
    monkeypatch.setattr(collection, "MIN_SOURCE", 0)
    f = Factory(lib)
    s = f.run(Plan())[0]
    dest = tmp_path / "pack.zip"
    with pytest.raises(Invalid, match="server-checked"):
        collection.export(lib, dest, prefabs=True)
    with pytest.raises(Invalid, match="either"):
        collection.export(lib, dest, prefabs=True, compact=True)
    with pytest.raises(Invalid, match="server-checked"):
        prefabs.prefab_files(lib, s["id"])
    root = lib.folder(s["id"]) / "native"
    root.mkdir()
    (root / "server.json").write_text(json.dumps(dict(runtime=dict(version="80.0.0", hash="x" * 40))))
    receipt = lib.get(s["id"])
    monkeypatch.setattr(lib, "get", lambda _i: dict(receipt, status="built"))
    with pytest.raises(Invalid, match="Studio revision"):
        prefabs.prefab_files(lib, s["id"])
    assert not dest.exists()


@pytest.mark.skipif(
    not shutil.which("lua") or not shutil.which("node"), reason="Lua and Node needed for body clearance"
)
def test_rider_sweep_distinguishes_grip_contacts_from_body_interference():
    from matterfactory.rider import clearance, simulate

    d = roadster(0)
    good = clearance(d)
    assert good["passed"] and good["frames"] == 669 and not good["blocked"]
    assert good["bothHands"] == good["rideFrames"] == 432
    assert good["inspect"] == []
    # The grips, saddle and pedals still fit even with a block inside the operator's chest.
    frame = next(p for p in d["parts"] if p["id"] == "frame")
    frame["brushes"].append(["box", "steel", "221313", -0.23, 1.45, 0, 0.25, 0.25, 0.25])
    reach, _ = simulate(d)
    assert reach["passed"]
    bad = clearance(d)
    assert not bad["passed"] and "ride/frame/pilot" in bad["inspect"]


@pytest.mark.parametrize("side", [-1, 1])
def test_parking_reserves_space_for_a_pannier_on_either_side(side):
    from matterfactory.fit import parking

    d = roadster(0)
    frame = next(p for p in d["parts"] if p["id"] == "frame")
    frame["brushes"].append(["box", "wood", "654321", 0, 0.45, side * 0.75, 0.6, 0.3, 0.4])
    result = parking(d)
    assert result["exit_z"] == pytest.approx(-side * 0.82)
    lo, hi = result["extent"][96:98]
    assert (hi if side > 0 else -lo) >= 1274
    assert not lo <= 1000 * result["exit_z"] <= hi
    # Ignore a canopy high enough to walk underneath.
    frame["brushes"].append(["box", "wood", "654321", 0, 2.0, 0, 0.6, 0.12, 2.5])
    assert parking(d) == result


def test_section_rays_survive_an_axial_hole_and_a_thin_spacer(tmp_path):
    from matterfactory.inspection import ray_targets

    d = roadster(0)
    wheel = d["parts"][0]
    x, y, _ = wheel["pivot"]
    wheel["brushes"] = [
        ["rod", "rubber", "888888", x, y, -0.035, x, y, 0.035, 0.24],
        ["rod", "cut", "000000", x, y, -0.055, x, y, 0.055, 0.21],
    ]
    targets = ray_targets(d)[wheel["id"]]
    assert len(set(map(tuple, targets))) == 4
    for px, py in targets:
        assert 0.21**2 < (px - x) ** 2 + (py - y) ** 2 < 0.24**2
    wheel["brushes"][0][5] = -0.009
    wheel["brushes"][0][8] = 0.009
    assert len(ray_targets(d)[wheel["id"]]) == 4

    class Miss:
        out = tmp_path

        @staticmethod
        def lua(name, variable, program):
            assert "local sections=" in program
            assert "Cast:Ray" in program and "sections[p.id]" in program
            return dict(
                mesh=0,
                parts=[
                    dict(
                        id=p["id"],
                        occupied=True,
                        editable=True,
                        volume=1,
                        localPos=p["pivot"],
                        vpm=128,
                        hits=0,
                        rays=[],
                    )
                    for p in d["parts"]
                ],
            )

    # Rasterization may select a line, but only a real hit passes the inspection.
    with pytest.raises(Invalid, match="No native solid ray"):
        studio.inspect_geometry(Miss(), d, "misses.json")
    assert json.loads((tmp_path / "misses.json").read_text())["parts"][0]["hits"] == 0


@pytest.mark.parametrize("prefab_only", [True, False])
def test_server_bake_still_preserves_replay_files_without_a_second_demo_zip(
    tmp_path, monkeypatch, prefab_only
):
    from types import SimpleNamespace

    demo = {"Scenes/demo.aeScene": b"scene", "Scenes/demo.aeScene.zma": b"scene-meta"}
    body = {"sample.aePrefab": b"prefab", "sample.aePrefab.zma": b"prefab-meta"}
    monkeypatch.setattr(studio, "dependencies", lambda *_: ({"sample.aePrefab"}, {"Scenes/demo.aeScene"}))
    monkeypatch.setattr(studio, "read_files", lambda *_: body | demo)
    engine = SimpleNamespace(out=tmp_path, project=tmp_path, prefab_only=prefab_only)
    studio.package(engine, {}, tmp_path, {})
    assert (tmp_path / "Montage/Scenes/demo.aeScene").read_bytes() == b"scene"
    with zipfile.ZipFile(tmp_path / "object.zip") as z:
        assert set(z.namelist()) == {"Montage/" + k for k in body}
    assert (tmp_path / "play.zip").exists() is (not prefab_only)
    if not prefab_only:
        with zipfile.ZipFile(tmp_path / "play.zip") as z:
            assert set(z.namelist()) == {"Montage/" + k for k in (body | demo)}


@pytest.mark.skipif(not shutil.which("node"), reason="Node needed for moving sections")
def test_moving_sections_distinguish_interior_holes_contacts_and_unavailable_axes():
    import math
    from matterfactory.audit import check_contacts

    d = fan(0)
    d["parts"] = [
        dict(
            id="casing",
            drive=["fixed", "z", 0],
            pivot=[0, 0.5, 0],
            brushes=[
                ["box", "wood", "551111", 0, 0.7, 0, 0.2, 0.2, 0.2],
                ["rod", "cut", "000000", 0, 0.7, -0.2, 0, 0.7, 0.2, 0.055],
            ],
        ),
        dict(
            id="rotor",
            drive=["spin", "z", 1],
            pivot=[0, 0.5, 0],
            brushes=[
                ["rod", "steel", "111111", 0.2, 0.5, -0.06, 0.2, 0.5, 0.06, 0.05],
            ],
        ),
    ]
    peak = dict(
        pair="casing/rotor", at=7, state=dict(spin=math.pi / 2, travel=0, amount=1, pulse=0, steer=0)
    )

    def section():
        result = check_contacts(d, [peak])
        assert result["density"] == 1024 and len(result["method_sha256"]) == 64
        return result["results"][0]

    q = section()
    assert q["axis"] == "z" and q["lines"] > 500 and q["hits"] == 0
    d["parts"][0]["brushes"][1][-1] = 0.04
    q = section()
    assert q["hits"] and q["first"]["brushes"] == [1, 1]
    expected = math.pi * (0.05**2 - 0.04**2) * 0.12 * 1e6
    assert q["sample_volume_cm3"] == pytest.approx(expected, rel=0.025)
    d["parts"].append(
        dict(
            id="stand",
            drive=["fixed", "y", 0],
            pivot=[0, 0, 0],
            brushes=[["box", "wood", "bbbbbb", 0, 0.1, 0, 0.4, 0.2, 0.2]],
        )
    )
    d["parts"][0]["drive"] = ["spin", "x", -1]
    assert section()["unavailable"] == "No shared measurement axis"


@pytest.mark.skipif(
    not shutil.which("node") or not shutil.which("lua"), reason="Lua and Node needed to check staged motion"
)
def test_lock_retracts_before_shutters_and_lantern_waits_for_roof(tmp_path):
    from matterfactory.beacon import beacon
    from matterfactory.controls import exercise
    from matterfactory.frames import stroke
    from matterfactory.sweep import sample_motion
    from matterfactory.audit import check_interfaces

    d = beacon(0)
    by_id = {p["id"]: p for p in d["parts"]}
    from matterfactory.render import voxels

    def sleeves(p, grid, _):
        if p["id"] in {"pennant", "ensign"}:
            x = 19 if p["id"] == "pennant" else -19
            for y in range(44, 56):
                assert grid[x, y, 0][3] == "steel"
                assert grid[x, y, 2][3] == "aluminium"

    voxels(d, density=76, visit=sleeves)
    assert stroke(by_id["cross_pin"], 0.16) == 1
    assert stroke(by_id["port"], 0.16) == 0
    assert stroke(by_id["starboard"], 0.44) == 1
    assert stroke(by_id["lantern"], 0.44) == 0
    assert stroke(by_id["lantern"], 0.61) == pytest.approx(0.5)
    assert stroke(by_id["ensign"], 0.78) == 0
    assert stroke(by_id["pennant"], 1) == 1
    assert not check_interfaces(d)["pairs"]
    report = sample_motion(d, extended=True)
    assert report["span"]["windowSamples"] >= 17 * 4
    assert not report["contacts"] and not report["warnings"]
    src = tmp_path / "source"
    compiled = compiler.compile_bundle(d, src, draw=False)
    assert exercise(d, src, compiled["key"])["passed"]
    simultaneous = copy.deepcopy(d)
    for p in simultaneous["parts"]:
        p.pop("window", None)
    assert any("lantern" in c["pair"] and c["peak"] > 100 for c in sample_motion(simultaneous)["contacts"])
    by_id["hull"]["window"] = [0, 0.5]
    with pytest.raises(Invalid, match="travel window"):
        check(d)
    del by_id["hull"]["window"]
    for value in (None, True, [True, 1], [0.2], [0.3, 0.2], [-0.1, 0.5], [0.4, 1.1], [0.51, 0.59]):
        by_id["port"]["window"] = value
        with pytest.raises(Invalid, match="travel window"):
            check(d)


@pytest.mark.skipif(not shutil.which("lua"), reason="Lua needed for the copy probe")
@pytest.mark.parametrize(
    "family,rate",
    [("beacon", 0.45), ("coffer", 0.1), ("pump", 10), ("carousel", 0.5), ("roadster", 2.4), ("fan", 1.3)],
)
def test_native_probe_covers_slow_reversible_strokes_and_all_detents(family, rate):
    from matterfactory.controls import DRIVER

    d = dict(director.workshop(family, 0), rate=rate)
    scripts = compiler.source(d)
    modules = [
        "local function " + s.lower() + "()\n" + scripts["MF " + s + ".lua"] + "\nend\n"
        for s in ("Use", "Rig", "Sound", "Motion", "Recipe")
    ]
    modules.append("local spec=recipe():manifest()")
    body = DRIVER.read_text().split("local frames,peaks", 1)[0].replace("-- @MODULES@", "\n".join(modules))
    test = (
        body
        + (HERE / "checks/native_motion.lua").read_text()
        + """
for _,v in pairs(primary.bodies) do v.pos=Vec3(0,0,0) end
local result=probeCopy(primary,other)
local t=result.timeline
assert(result.close and not result.far and result.independent and result.cue)
assert(t.maxDistance<.0001 and t.maxAxis<.0001 and t.maxFraction<1e-6)
if spec.mode=="latch" or spec.mode=="spring" then
    assert(result.amount>.999999 and t.closed<1e-6 and t.total==2*t.frames)
    if t.first.lantern then
        assert(t.first.cross_pin<t.first.port and t.first.port<t.first.lantern and t.first.lantern<t.first.ensign)
    end
elseif spec.mode=="index" then
    assert(t.total==4*t.frames and table.concat(t.stops,",")=="1,2,3,0")
elseif spec.mode=="ride" then
    assert(result.mounted and result.travel>.1)
else assert(result.amount>0) end
for _,p in ipairs(spec.parts) do
    if p.drive[1]~="fixed" then assert(result.motion[p.id]>1e-10,p.id) end
end
"""
    )
    done = subprocess.run(
        [shutil.which("lua"), "-E", "-"], input=test, text=True, capture_output=True, env={}, timeout=7
    )
    assert done.returncode == 0, done.stderr


def test_native_stroke_rejects_truncation_or_a_stuck_joint():
    d = director.workshop("beacon", 0)
    trace = dict(
        frames=80, step=1 / 80 / d["rate"], total=160, closed=0, maxAxis=0, maxDistance=0, maxFraction=0
    )
    active = dict(mode="latch", amount=1, timeline=trace)
    studio.check_timeline(d, active)
    with pytest.raises(Invalid, match="Incomplete cycle"):
        studio.check_timeline(
            d, dict(active, amount=0.4392, timeline=dict(trace, frames=61, step=0.016, total=61))
        )
    with pytest.raises(Invalid, match="return stroke"):
        studio.check_timeline(d, dict(active, timeline=dict(trace, closed=0.003)))
    with pytest.raises(Invalid, match="departed"):
        studio.check_timeline(d, dict(active, timeline=dict(trace, maxDistance=0.02)))


@pytest.mark.skipif(not shutil.which("node"), reason="Node is needed to choose interior wall sections")
def test_wall_pairs_appear_only_at_open_interiors():
    from matterfactory.walls import plan

    d = coffer(0)
    part = d["parts"][0]
    part["brushes"] = [
        ["box", "steel", "453f3f", 0, 0.45, 0, 0.7, 0.7, 0.7],
        ["box", "ceramic", "fcaaff", 0, 0.45, 0, 0.52, 0.52, 0.52],
        ["box", "cut", "000000", 0, 0.45, 0, 0.34, 0.34, 0.34],
    ]

    def selected():
        return [s for s in plan(d) if s["part"] == part["id"]]

    cells = selected()
    assert {s["axis"] for s in cells} == set("xyz")
    for s in cells:
        assert s["cut"] == 3 and s["walls"] == ["ceramic"] * 2
        assert s["radius"] == pytest.approx(0.17)
        assert s["point"] == pytest.approx([0, 0.45, 0])
    # A fully refilled box and an irrelevant remote cut both have no internal span.
    part["brushes"].extend(
        [
            ["box", "wood", "ca9154", 0, 0.45, 0, 0.35, 0.35, 0.35],
            ["ball", "cut", "000000", 1, 0.45, 0, 0.12],
        ]
    )
    assert not selected()
    # A through bore still has two opposed walls across each transverse axis.
    part["brushes"][2:] = [["rod", "cut", "000000", 0, 0.05, 0, 0, 0.85, 0, 0.135]]
    assert {s["axis"] for s in selected()} == set("xz")


def test_native_wall_hits_must_match_side_location_and_stock():
    from matterfactory.walls import compare

    cut = dict(part="cup", cut=3, axis="x")
    target = dict(**cut, point=[0.125, 0, 0], radius=0.25, walls=["wood", "steel"])
    row = {
        **cut,
        "from": [4.125, 20, -3],
        "faces": [
            dict(side=-1, hit=True, position=[3.875, 20, -3], material="wood"),
            dict(side=1, hit=True, position=[4.375, 20, -3], material="steel"),
        ],
    }
    assert compare([target], [row])["matched"] == 2
    assert compare([], [])["tested"] == 0
    bad = copy.deepcopy(row)
    bad["faces"][0].update(hit=False)
    bad["faces"][1].update(material="wood")
    assert compare([target], [bad])["matched"] == 0
    # The span alone would accept a translated pair of walls.
    bad = copy.deepcopy(row)
    for face in bad["faces"]:
        face["position"][0] += 0.025
    assert compare([target], [bad])["matched"] == 0
    with pytest.raises(Invalid, match="Missing wall"):
        compare([target], [])
    bad = copy.deepcopy(row)
    bad["from"][2] += 0.01
    with pytest.raises(Invalid, match="Wrong origin"):
        compare([target], [bad])
    with pytest.raises(Invalid, match="opposed"):
        compare([target], [dict(row, faces=row["faces"][::-1])])


def test_depth_sampling_covers_repeated_materials_in_different_parts():
    from matterfactory.inspection import core_targets

    d = coffer(0)
    for i, part in enumerate(d["parts"]):
        part["brushes"] = [
            ["box", "steel", "777777", 0.6 * i, 0.2, 0, 0.44, 0.38, 0.42],
            ["box", "ceramic", "eeeecc", 0.6 * i, 0.2, 0, 0.2, 0.16, 0.2],
        ]
    actual = core_targets(d)
    assert {(q["part"], q["material"]) for q in actual} == {
        (p["id"], m) for p in d["parts"] for m in ("ceramic", "steel")
    }


@pytest.mark.skipif(not shutil.which("node"), reason="Node is needed for measured sections")
def test_wall_receipt_returns_width_and_suppresses_changed_raw_hits(tmp_path):
    from matterfactory import walls

    d = coffer(0)
    d["parts"][0]["brushes"] = [
        ["box", "steel", "bbbbbb", 0, 0.45, 0, 0.60, 0.52, 0.62],
        ["box", "cut", "000000", 0, 0.45, 0, 0.3, 0.2, 0.4],
    ]
    targets = walls.plan(d)
    assert targets

    class Measured:
        def lua(self, action, name, script):
            assert name == "result" and action == "walls.inspect"
            assert "Force(obj)" in script and "WithMaterial()" in script
            rows = []
            for t in targets:
                base = [v + b for v, b in zip(t["point"], walls.ORIGIN, strict=True)]
                row = {"from": base, "faces": [], **{k: t[k] for k in ("axis", "cut", "part")}}
                for side, m in zip((-1, 1), t["walls"], strict=True):
                    pos = base.copy()
                    pos["xyz".index(t["axis"])] += side * (t["radius"] + 0.0005)
                    row["faces"].append(dict(side=side, hit=True, position=pos, material=m))
                rows.append(row)
            return rows

    instance = Measured()
    instance.out = tmp_path / "native"
    instance.out.mkdir()
    record = walls.inspect(instance, d, "")
    result = walls.readings(d, tmp_path, record, verify_targets=True)
    assert record["matched"] == 2 * len(targets)
    assert result["sections"][0]["actual_m"] == pytest.approx(0.301)
    assert result["sections"][0]["width_m"] == pytest.approx(0.3)
    assert "observed" not in result and "position" not in encode(result)
    path = instance.out / "walls.json"
    raw = json.loads(path.read_text())
    raw["observed"][0]["faces"][0]["position"][0] += 0.01
    path.write_text(json.dumps(raw))
    with pytest.raises(Invalid, match="measurements changed"):
        walls.readings(d, tmp_path, record)


def alignment_fixture(mode="toggle"):
    d = fan(0)
    d.update(
        mode=mode,
        rate=1 if mode == "index" else 0.25,
        parts=[
            dict(
                id="stand",
                drive=["fixed", "z", 0],
                pivot=[0, 0, 0],
                brushes=[["box", "wood", "320600", 0, 0.28, -0.04, 0.8, 0.56, 0.05]],
            ),
            dict(
                id="dial",
                drive=["spin", "z", 1],
                pivot=[0, 0.28, 0],
                brushes=[
                    ["rod", "steel", "1c3e6e", 0, 0.28, -0.01, 0, 0.28, 0.05, 0.22],
                    ["ball", "ceramic", "ffbe01", 0.165, 0.28, 0.056, 0.03],
                ],
            ),
        ],
        alignment=dict(marks=[["dial", 2, "y"]], tolerance=16),
    )
    return d


@pytest.mark.parametrize("mode", ["index", "toggle"])
def test_scored_stops_are_geometric_and_achievable(mode):
    import math
    from matterfactory.alignment import aligns, rules, exercises

    d = check(alignment_fixture(mode))
    r = rules(d)
    assert aligns(r, math.pi / 2)
    assert not aligns(r, 0)
    assert aligns(r, math.radians(105))
    assert not aligns(r, math.radians(107))
    results = [x["win"] for x in exercises(d)]
    assert results == ([True, False, False, False] if mode == "index" else [False, True, False])
    # Negative rotation can reach the same target from another direction.
    d["parts"][1]["drive"][2] = -1
    assert aligns(rules(check(d)), 3 * math.pi / 2)


@pytest.mark.parametrize(
    "part,n,axis",
    [
        ("stand", 1, "y"),
        ("dial", True, "y"),
        ("dial", 0, "y"),
        ("dial", 1, "y"),
        ("dial", 3, "y"),
        ("dial", 2, "z"),
        ("dial", 2, "x"),
        ("dial", 2, "z;"),
        ("dial", 2, []),
    ],
)
def test_bad_markers_are_rejected(part, n, axis):
    d = alignment_fixture()
    d["alignment"]["marks"] = [[part, n, axis]]
    with pytest.raises(Invalid):
        check(d)


def test_alignment_cannot_be_faked_by_a_cut_or_unreachable_pose():
    d = alignment_fixture()
    d["parts"][1]["brushes"].append(["box", "cut", "000000", 0.165, 0.28, 0.056, 0.07, 0.07, 0.07])
    with pytest.raises(Invalid, match="covers"):
        check(d)
    d["alignment"]["marks"][0][1] = 3
    with pytest.raises(Invalid, match="cut"):
        check(d)
    d = alignment_fixture()
    d["parts"][1]["drive"][2] = 0.5
    with pytest.raises(Invalid, match="integer"):
        check(d)
    d = alignment_fixture()
    d["alignment"]["tolerance"] = 1
    d["rate"] = 10
    with pytest.raises(Invalid, match="0.1 seconds"):
        check(d)
    d = alignment_fixture("index")
    d["parts"][1]["brushes"][1][4] += 0.165
    with pytest.raises(Invalid, match="detent"):
        check(d)


@pytest.mark.skipif(not shutil.which("lua"), reason="Lua needed for the score test")
@pytest.mark.parametrize("mode", ["index", "toggle"])
def test_score_observes_wins_losses_reset_cue_and_second_instance(mode, tmp_path):
    from matterfactory.controls import exercise

    d = check(alignment_fixture(mode))
    root = tmp_path / "score"
    info = compiler.compile_bundle(d, root, draw=False)
    report = exercise(d, root, info["key"])
    assert report["passed"] and report["alignment"]["wins"] == 1
    assert report["alignment"]["attempts"] == (4 if mode == "index" else 3)
    assert report["alignment"]["steps"] > 90
    plain = dict(d)
    del plain["alignment"]
    assert compiler.key(plain) != info["key"]
    assert "s.verdict" in compiler.source(d)["MF Player.lua"]
    assert "s.verdict" not in compiler.source(plain)["MF Player.lua"]


@pytest.mark.skipif(not shutil.which("node"), reason="Node needed for geometric preview scoring")
def test_preview_scores_once_only_after_all_motion_stops():
    from matterfactory.alignment import rules

    d = check(alignment_fixture())
    d["alignment"] = rules(d)
    code = """
const V=require(process.argv[1]),d=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
const parts=new Map(d.parts.map(p=>[p.id,p]));
const pose={amount:.1,spin:Math.PI*.5,active:false};
let moving=V.judge(parts,d.alignment,pose,0);
pose.amount=0;
let win=V.judge(parts,d.alignment,pose,pose.spin);
let held=V.judge(parts,d.alignment,pose,pose.spin);
pose.spin=Math.PI;
let miss=V.judge(parts,d.alignment,pose,Math.PI*.5);
console.log(JSON.stringify({moving,win,held,miss}));
"""
    obs = json.loads(
        subprocess.run(
            ["node", "-e", code, str(HERE / "web/volume.js")],
            input=encode(d),
            capture_output=True,
            text=True,
            check=True,
            timeout=10,
        ).stdout
    )
    assert obs["moving"] is None and obs["held"] is None
    assert obs["win"]["wins"] == 1 and obs["win"]["attempts"] == 1
    assert obs["miss"]["wins"] == 1 and obs["miss"]["attempts"] == 2


@pytest.mark.skipif(
    not shutil.which("lua") or not shutil.which("node"), reason="Lua and Node needed to compare controls"
)
def test_browser_riding_matches_the_lua_vehicle_and_articulated_rider(monkeypatch):
    from matterfactory import rider

    d = roadster(0)
    inputs = rider.track_inputs()
    original = rider.track_reference
    records, fit = original(d, inputs)
    assert len(records) == 186
    samples = [r["sample"] for r in records]
    assert [int(r[0]) for r, action in zip(samples, inputs, strict=True) if action[-1] == "use"] == [
        0,
        1,
        0,
        1,
        1,
    ]
    assert samples[65][7] > 0.38 and samples[-26][7] == 0
    assert max(r[11] for r in samples) > 0.8
    assert samples[-2][9] > 1 and samples[-1][9] == 0
    monkeypatch.setattr(rider, "track_reference", lambda *_: (records, fit))
    result = rider.compare_track(d)
    assert result["frames"] == len(inputs) and result["poses"] > len(d["parts"]) * len(inputs)
    assert result["fields"] == 14 * len(inputs) + 12 * result["poses"]
    assert result["peak"] < 1e-6
    glove = next(k for k in records[64] if k.startswith("@"))
    records[64][glove][0] += 0.001
    with pytest.raises(Invalid, match="Ride preview differs"):
        rider.compare_track(d)


def issue_recipe(lib, d, parent=None):
    child = lib.enqueue(author="import", design=d, parent=parent)
    record = Factory(lib).run(Plan(author="import", only=child))[0]
    assert record["status"] == "ready", record["error"]
    return record["id"]


def test_playground_is_self_contained_and_leaves_feedback_out(lib, tmp_path, monkeypatch):
    from base64 import b64decode, b64encode
    from io import BytesIO
    import re
    from matterfactory import playground

    monkeypatch.setattr(playground, "MIN_SOURCE", 0)
    out = tmp_path / "demos.html"
    case = issue_recipe(lib, coffer(1))
    with pytest.raises(Invalid, match="no rides"):
        playground.playground(lib, out)
    bike = issue_recipe(lib, roadster(2))
    puzzle = issue_recipe(lib, alignment_fixture("index"))
    lib.review(bike, "keep", "Private handling review")
    job = playground.playground(lib, out)
    assert job["rides"] == job["puzzles"] == 1 and job["editions"] == 2
    raw = out.read_text()
    assert job["sha256"] == digest(raw)
    assert not out.stat().st_mode & 0o077
    assert "Private handling review" not in raw and str(lib.home) not in raw
    assert "Content-Security-Policy" in raw and "connect-src 'none'" in raw
    script = re.findall(r"<script>(.*?)</script>", raw, re.S)
    for code in script:
        assert "'sha256-" + b64encode(bytes.fromhex(digest(code))).decode() + "'" in raw
    config = json.loads(script[0].removeprefix("const CONFIG = ").removesuffix(";"))
    s = config["initial"]
    assert config["token"] is None and s["playground"] and s["offline"] and not s["native"]
    assert s["editions"] == [puzzle, bike] and not s["toReview"] and not s["queue"]
    for row in s["items"]:
        assert not row["decision"] and row["parent"] is None
        payload = {}
        for name, value in row["media"].items():
            header, body = value.split(",", 1)
            assert header == "data:" + playground.TYPES[name] + ";base64"
            payload[name] = b64decode(body, validate=True)
        assert payload["drawing"].startswith(b"\xff\xd8")
        with zipfile.ZipFile(BytesIO(payload["recipe"])) as zip:
            assert zip.testzip() is None
            assert zip.read("design.json") == payload["design"]
            assert decode(payload["design"]) == lib.read(row["id"])
    with pytest.raises(Invalid, match="unused"):
        playground.playground(lib, out)
    assert playground.playground(lib, tmp_path / "other.html", [case])["editions"] == 1
    with pytest.raises(Invalid, match="completed"):
        playground.playground(lib, tmp_path / "missing.html", [case, 2455])
    with pytest.raises(Invalid, match="Duplicate"):
        playground.playground(lib, tmp_path / "twice.html", [case, case])


def test_picks_are_opt_in_atomic_and_cannot_enqueue_work_or_overwrite_reviews(lib, tmp_path):
    from matterfactory.playground import picks

    old = issue_recipe(lib, coffer(2))
    new = issue_recipe(lib, coffer(3), parent=old)
    bike = issue_recipe(lib, roadster(0))
    next_bike = issue_recipe(lib, roadster(0), parent=bike)
    lib.review(new, "pass", "Hand fit")
    dest = tmp_path / "choices.json"

    def pick(i):
        info = lib.get(i)["info"]
        return dict(id=i, name=info["name"], design_sha256=info["design_sha256"])

    def save(*items):
        dest.write_text(encode(dict(schema="matterfactory.picks/1", picks=list(items))))

    save(pick(bike), pick(old), pick(new))
    assert [r["action"] for r in picks(lib, dest)] == ["would keep", "superseded", "reviewed"]
    assert not lib.get(next_bike)["decision"]
    for invalid in [
        dict(pick(new), design_sha256="f" * 64),
        dict(pick(new), action="revise"),
        dict(pick(new), name="Decoy"),
        pick(bike),
        dict(pick(new), id=False),
        {"name": "Guess"},
    ]:
        save(pick(bike), invalid)
        with pytest.raises(Invalid):
            picks(lib, dest, apply=True)
        assert not lib.get(next_bike)["reviews"]
    save(pick(bike), pick(old), pick(new))
    assert [r["action"] for r in picks(lib, dest, apply=True)] == ["keep", "superseded", "reviewed"]
    assert not lib.get(old)["reviews"] and not lib.get(bike)["reviews"]
    assert lib.get(new)["decision"] == "pass" and lib.get(next_bike)["decision"] == "keep"
    assert picks(lib, dest, apply=True)[0]["action"] == "reviewed"
    assert len(lib.get(next_bike)["reviews"]) == 1 and len(lib.listing()) == 4


def test_native_puzzle_export_rechecks_physical_offsets_commands_and_score(tmp_path):
    import math
    from matterfactory.alignment import native_rounds

    d = check(alignment_fixture("index"))
    folder = tmp_path / "native"
    folder.mkdir()
    raw = folder / "copy-movement.json"

    def record(expected):
        raw.write_text(encode(dict(alignment=expected)))
        return native_rounds(d, tmp_path, expected)

    truth = dict(
        rounds=[
            dict(angles=[a], spin=math.pi * (i + 1) / 2, verdict=1 if i == 0 else -1, wins=1)
            for i, a in enumerate((0, 90, 180, 90))
        ],
        wins=1,
        steps=214,
    )
    assert record(truth)["max_angle_error_degrees"] < 0.00001
    for change in (dict(angles=[0.5]), dict(angles=[]), dict(spin=0), dict(verdict=-1), dict(wins=0)):
        bad = copy.deepcopy(truth)
        bad["rounds"][0].update(change)
        with pytest.raises(Invalid):
            record(bad)
    with pytest.raises(Invalid, match="differs"):
        native_rounds(d, tmp_path, truth)
    with pytest.raises(Invalid, match="totals"):
        record(dict(truth, steps=213))


@pytest.mark.skipif(not shutil.which("node"), reason="Node needed for native brush intervals")
def test_postbox_wrong_notches_block_the_actual_fork():
    """Lower the unlatched fork at four angles. A solid cam must block every wrong angle."""
    d = director.workshop("postbox", 1)
    parts = [p for p in d["parts"] if p.get("dial") or p["id"] == "drop_fork"]
    for p in parts:
        if p.get("dial"):
            continue
        for b in p["brushes"]:
            b[4] += p["drive"][2]
            if b[0] in ("rod", "bar"):
                b[7] += p["drive"][2]
    for turn in range(4):
        rows = json.loads(
            subprocess.run(
                ["node", str(HERE / "web/interfaces.js")],
                input=encode({"parts": parts}),
                text=True,
                capture_output=True,
                check=True,
                timeout=10,
            ).stdout
        )["pairs"]
        assert {tuple(row["pair"]) for row in rows} == {
            (name, "drop_fork")
            for name, slot in zip(("west", "central", "east"), (2, 3, 1), strict=True)
            if turn != slot
        }
        assert all(any(line["max_mm"] > 35 for line in row["observations"]) for row in rows)
        for p in parts:
            if not p.get("dial"):
                continue
            x, y, _ = p["pivot"]
            for b in p["brushes"]:

                def rotate(i):
                    b[i], b[i + 1] = x - (b[i + 1] - y), y + (b[i] - x)

                rotate(3)
                if b[0] == "box":
                    b[6], b[7] = b[7], b[6]
                if b[0] in ("rod", "bar"):
                    rotate(6)


@pytest.mark.skipif(not shutil.which("node"), reason="Node needed for independent dials")
def test_postbox_all_64_positions_open_once_and_only_for_the_three_arrows():
    from matterfactory.sorter import rules

    d = director.workshop("postbox", 1)
    d["sorter"] = rules(d)
    program = """
const V=require(process.argv[1]),d=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
const assert=require("node:assert/strict"), parts=new Map(d.parts.map(p=>[p.id,p]));
const wins=[];
for(let n=0;n<64;n++){
  const s=V.blankSort(),steps=[n%4,(n>>2)%4,n>>4];
  let sounds=0;
  const tick=()=>{sounds+=Number(V.advanceSort(parts,d,s,1/30))};
  // Set the centre last. Its target is three, so a short path to a wrong
  // combination can never go through the winning detent on its way.
  for(const i of [2,0,1]){
    for(let k=0;k<3&&s.selected!==i;k++)assert(V.pressSort(s,"dial"));
    assert.equal(s.selected,i);
    for(let j=0;j<steps[i];j++){
      assert(V.pressSort(s,"turn"));
      assert(!V.pressSort(s,"turn")&&!V.pressSort(s,"dial"));
      for(let f=0;f<30&&s.active;f++)tick();
      assert(!s.active); assert.equal(s.grant,0);
    }
  }
  for(let i=0;i<192;i++)tick();
  if(s.won){
    assert.equal(s.aligned,3);
    assert(!V.pressSort(s,"turn")&&!V.pressSort(s,"dial"));
    wins.push(steps);
  }
  assert.equal(s.grant,Number(s.won));assert.equal(sounds,Number(s.won));
}
console.log(JSON.stringify(wins));
"""
    result = subprocess.run(
        ["node", "-e", program, str(HERE / "web/volume.js")],
        input=encode(d),
        capture_output=True,
        text=True,
        check=True,
        timeout=10,
    )
    assert json.loads(result.stdout) == [[2, 3, 1]]


def test_postbox_rejects_bad_dials_and_missing_prize():
    from matterfactory.postbox import postbox
    from matterfactory.sorter import rules
    from itertools import permutations

    assert {tuple(t["turns"] for t in rules(postbox(i))["targets"]) for i in range(6)} == set(
        permutations((1, 2, 3))
    )
    for change in (
        lambda d: d.update(mode="toggle"),
        lambda d: d.update(alignment={"marks": []}),
        lambda d: d.update(sorter=[1, 1, 1]),
        lambda d: d["parts"][1].update(dial=2),
        lambda d: d["parts"][1].update(dial=True),
        lambda d: d["parts"][1].update(parent="post_office"),
        lambda d: d["parts"][2].update(drive=["spin", "z", 2]),
        lambda d: d["parts"][4].update(drive=["slide", "x", 0.22]),
        lambda d: d.update(parts=d["parts"][:5]),
        lambda d: d.pop("sorter"),
    ):
        d = postbox()
        change(d)
        with pytest.raises(Invalid):
            check(d)


@pytest.mark.skipif(not shutil.which("lua"), reason="Lua needed for the sorter control exercise")
@pytest.mark.parametrize("edition", [0, 1, 5])
def test_postbox_wheels_unlock_roof_carriage_and_wings_once_in_order(edition, tmp_path):
    from matterfactory.controls import exercise

    d = director.workshop("postbox", edition)
    root = tmp_path / "dials"
    info = compiler.compile_bundle(d, root, draw=False)
    obs = exercise(d, root, info["key"])
    assert obs["passed"] and obs["sorter"] == dict(turns=10, release_frames=144, signals=1)
    text = (compiler.script_folder(root, d) / "MF Player.lua").read_text()
    assert "E Turn" in text and "J Dial" in text and "Matched! Opening" in text
    assert "dialKeys" not in compiler.source(coffer(0))["MF Motion.lua"]


def test_creator_kit_can_validate_puzzle_types_without_control_probes(tmp_path):
    import sys

    kit = tmp_path / "kit"
    kit.mkdir()
    maker.prepare_preview_kit(kit)
    assert set(p.name for p in kit.iterdir()) == {
        "design.py",
        "render.py",
        "markers.py",
        "optics.py",
        "handbar.py",
        "fit.py",
    }
    (kit / "__init__.py").touch()
    for recipe in (
        director.workshop("postbox", 7),
        director.workshop("nightwatch", 2),
        alignment_fixture("index"),
        director.workshop("bookcart", 1),
    ):
        d = check(recipe)
        tuned = director.tune(d, {"cue": "horn" if d["cue"] != "horn" else "bell"})
        assert tuned["story"] == d["story"]
        test = """
import sys
sys.path.insert(0,sys.argv[1])
from kit.design import check,decode
check(decode(sys.stdin.buffer.read()))
"""
        subprocess.run(
            [sys.executable, "-IB", "-c", test, str(tmp_path)],
            input=encode(tuned).encode(),
            check=True,
            timeout=10,
        )


def observe_copy(d, probe, call):
    from matterfactory.controls import DRIVER

    scripts = compiler.source(d)
    modules = [
        f"local function {s.lower()}()\n" + scripts["MF " + s + ".lua"] + "\nend\n"
        for s in ("Use", "Rig", "Sound", "Motion", "Recipe")
    ]
    modules.append("local spec=recipe():manifest()")
    body = DRIVER.read_text().split("local frames,peaks", 1)[0].replace("-- @MODULES@", "\n".join(modules))
    record = (
        body
        + (HERE / "checks" / probe).read_text()
        + "\nlocal r="
        + call
        + "(primary,other,false)\n"
        + """
local function encode(t)
    if type(t)~="table" then
        if type(t)=="string" then return string.format("%q",t) end
        return tostring(t)
    end
    local items={}
    if #t>0 then
        for i,v in ipairs(t) do items[i]=encode(v) end
        return "["..table.concat(items,",").."]"
    end
    for k,v in pairs(t) do items[#items+1]=encode(k)..":"..encode(v) end
    return "{"..table.concat(items,",").."}"
end
print(encode(r))
"""
    )
    observed = json.loads(
        subprocess.run(
            [shutil.which("lua"), "-E", "-"],
            input=record,
            capture_output=True,
            text=True,
            check=True,
            timeout=7,
            env={},
        ).stdout
    )
    studio.check_timeline(d, observed)
    return observed


@pytest.mark.skipif(not shutil.which("lua"), reason="Lua needed to record round trips")
def test_postbox_remeasures_public_commands_from_rotated_marker_centres(tmp_path):
    from matterfactory.sorter import native_rounds

    d = director.workshop("postbox", 7)
    observed = observe_copy(d, "sorter.lua", "probeSorter")
    timing = observed["timeline"]["first"]
    assert timing["drop_fork"] < timing["roof_w"] < timing["messenger"] < timing["wing_w"]
    path = tmp_path / "native" / "copy-movement.json"
    path.parent.mkdir()
    path.write_text(encode(observed))
    result = native_rounds(d, tmp_path, observed)
    assert result["max_marker_error_m"] < 1e-6 and len(result["sequence"]) == 10
    observed["sorter"]["moves"][0]["centres"][1][0] += 0.025
    with pytest.raises(Invalid, match="receipt"):
        native_rounds(d, tmp_path, observed)
    path.write_text(encode(observed))
    with pytest.raises(Invalid, match="wheel motion"):
        native_rounds(d, tmp_path, observed)


def test_handcart_rejects_an_unsupported_handle_mismatched_fork_and_blocked_controls():
    from matterfactory.bookcart import bookcart
    from matterfactory.fit import anchors, substrate

    d = bookcart(1)
    fit = anchors(d)
    for k in ("l", "r"):
        x, y, z = fit["hands"][k]
        assert substrate(d["parts"][0], [x, y, z]) == "steel"
        assert substrate(d["parts"][0], [x, y + 0.031, z]) == "leather"
        assert not substrate(d["parts"][0], [x, y + 0.048, z])
    assert fit["base"] == 0.927
    assert summary(d)["interaction"] == "cart"
    assert {"roll", "steer", "swing", "slide"} <= {p["drive"][0] for p in d["parts"]}
    for change in (
        lambda d: d.update(mode="toggle"),
        lambda d: d.update(cart=True),
        lambda d: d.update(rate=6),
        lambda d: d.update(seat=[-0.31, 0.852, 0]),
        lambda d: d.update(cart=1),
        lambda d: d["parts"][0]["brushes"].append(
            ["box", "cut", "000000", -0.64, 1.025, 0.212, 0.126, 0.132, 0.07]
        ),
        lambda d: d["parts"][1].update(pivot=[0.005, 0.291, -0.449]),
        lambda d: d["parts"][2].update(pivot=[0, 0.291, 0.447]),
        lambda d: d["parts"][3].update(drive=["steer", "y", 26]),
        lambda d: d["parts"][4].update(pivot=[0.927, 0.186, 0]),
        lambda d: d.update(parts=d["parts"][:5]),
    ):
        d = bookcart()
        change(d)
        with pytest.raises(Invalid):
            check(d)


@pytest.mark.skipif(not shutil.which("lua") or not shutil.which("node"), reason="Lua and Node needed")
def test_handcart_release_interlock_reverse_controls_and_walking_pose(tmp_path):
    from matterfactory import controls, rider
    from matterfactory.bookcart import bookcart

    d = bookcart(1)
    root = tmp_path / "source"
    info = compiler.compile_bundle(d, root, draw=False)
    obs = controls.exercise(d, root, info["key"])
    assert obs["passed"] and obs["frames"] == 334
    assert obs["cart"] == dict(opened=1, locked=80, signals=2)
    assert "pedal" not in (root / "Use.md").read_text().lower()
    script = compiler.source(d)["MF Player.lua"]
    assert '"Push"' in script and '"Display"' in script
    fit, _ = rider.simulate(d)
    assert fit["passed"] and fit["hand_error_m"] < 1e-6 and fit["sole_error_m"] is None
    spatial = rider.clearance(d)
    assert spatial["frames"] == 636 and spatial["passed"] and spatial["bothHands"] == 432
    assert spatial["blocked"] == ["front"]
    result = rider.compare_track(d)
    assert result["frames"] == 387 and result["poses"] > 7000 and result["peak"] < 1e-8


def test_handcart_native_receipt_requires_both_directions_and_the_entire_parked_stroke(tmp_path):
    from matterfactory.cart import receipt
    from matterfactory.bookcart import bookcart

    d = bookcart()
    moving = [p["id"] for p in d["parts"] if p["drive"][0] != "fixed"]
    recorded = dict(
        mode="ride",
        mounted=True,
        travel=0.91,
        amount=1,
        close=True,
        far=False,
        cue=True,
        independent=True,
        cart=dict(moved=len(moving), forward=1.16, reverse=0.25, turn=0.6, served=1, blocked=80, sounds=2),
        timeline=dict(
            frames=334,
            total=334,
            step=0.02,
            first=dict.fromkeys(moving, 5),
            closed=0,
            maxFraction=0,
            maxDistance=0.000001,
            maxAxis=0.000002,
        ),
    )
    path = tmp_path / "native" / "copy-movement.json"
    path.parent.mkdir()
    path.write_text(encode(recorded))
    studio.check_timeline(d, recorded)
    assert receipt(d, tmp_path, recorded)["design_sha256"] == digest(encode(d))
    for k, v in (("blocked", 66), ("forward", 0.4), ("turn", 0), ("served", 0), ("sounds", 1)):
        altered = copy.deepcopy(recorded)
        altered["cart"][k] = v
        with pytest.raises(Invalid, match="rolling and parked"):
            studio.check_timeline(d, altered)
        with pytest.raises(Invalid, match="receipt"):
            receipt(d, tmp_path, altered)


def _claw_support(d, steps=2048):
    from collections import Counter
    from matterfactory.design import bounds
    from matterfactory.frames import stroke
    import math

    by_id = {p["id"]: p for p in d["parts"]}

    def find(p, mat):
        return [b for b in by_id[p]["brushes"] if b[1] == mat]

    fixed = next(b for b in find("breakwater", "fabric") if b[0] == "rod" and b[3] == b[6] and b[4] != b[7])
    (pad,) = find("landing", "fabric")
    (head,) = [b for b in find("octopod", "steel") if b[0] == "rod" and b[-1] > 0.05]
    base = by_id["octopod"]["brushes"][0]
    (neck,) = [b for b in find("octopod", "bronze") if b[0] == "rod" and b[7] - b[4] > 0.13]
    assert head[0] == base[0] == neck[0] == "rod"
    assert head[1] == "steel" and neck[1] == "bronze" and base[1] == "rubber"
    pads = [(p, bounds(b)) for p, b in [("breakwater", fixed), ("landing", pad)]]
    tips = [(p, bounds(find(p, "rubber")[0])) for p in ("left_hook", "right_hook")]
    head_min = bounds(head)[1][0]
    base_min = bounds(base)[1][0]
    # The radial cap covers the central 40 mm of each shoe, even at the edges of the strip.
    unit = head[-1] / 0.076
    cap = math.sqrt(head[-1] ** 2 - (0.020 * unit) ** 2)
    counts = Counter()
    span = 1
    gap = 0
    ride = []
    for i in range(steps + 1):
        fraction = i / steps
        pose = {"breakwater": (0, 0)}
        for part in d["parts"]:
            kind, axis, k = part["drive"]
            if kind != "slide" or "dial" in part:
                continue
            u, v = pose.get(part.get("parent"), (0, 0))
            value = stroke(part, fraction) * k
            assert axis in ("x", "y")
            pose[part["id"]] = (u + value, v) if axis == "x" else (u, v + value)
        sx, sy = pose["octopod"]
        px = head[3] + sx
        supported = []
        for name, ((lo, hi), (_, top), _) in pads:
            tx, ty = pose[name]
            space = base_min + sy - top - ty
            if lo + tx + base[-1] <= px <= hi + tx - base[-1] and -0.0000001 <= space < 0.005 * unit:
                supported.append(name)
                gap = max(gap, space)
        both = []
        for side, (name, ((x0, x1), (_, y1), (z0, z1))) in zip((-1, 1), tips, strict=True):
            tx, ty = pose[name]
            inside = side * ((x0 if side > 0 else x1) + tx - px)
            outside = side * ((x1 if side > 0 else x0) + tx - px)
            assert z0 < -0.02 * unit and z1 > 0.02 * unit and inside >= neck[-1] + 0.010 * unit
            space = head_min + sy - y1 - ty
            overlap = min(outside, cap) - inside
            if overlap > 0.030 * unit and -1e-8 <= space < 0.005 * unit:
                both.append((space, overlap))
        if len(both) == 2:
            supported.append("hooks")
            span = min(span, min(s[1] for s in both))
            gap = max(gap, max(s[0] for s in both))
        assert supported, ("No support", i, px, sy)
        if 0.00002 < sx < pad[3] - fixed[3] - 0.00002:
            assert "hooks" in supported, ("Dropped on approach", i, supported)
            ride.append(i)
        counts.update(supported)
    assert len(ride) > steps * 0.2 and abs(px - pad[3]) < 0.00002 and abs(sy) < 1e-8
    return dict(
        steps=steps + 1,
        supports=dict(counts),
        across=len(ride),
        worst_gap=round(gap, 7),
        least_overlap=round(span, 7),
    )


def test_tidal_claw_keeps_both_shoes_under_the_stud_in_transit():
    for edition in (0, 3, 7, 241):
        measurements = _claw_support(director.workshop("tidal", edition))
        assert measurements["least_overlap"] > 0.03
        assert measurements["worst_gap"] < 0.0056
    # The same drawing still looks convincing if one hook releases too soon.
    bad = director.workshop("tidal", 0)
    next(p for p in bad["parts"] if p["id"] == "right_hook")["window"] = [0.422, 0.55]
    with pytest.raises(AssertionError, match="No support"):
        _claw_support(check(bad))


def test_tidal_prize_has_a_continuous_tie_and_a_padded_fabric_skin():
    from math import floor
    from matterfactory.render import raster

    prize = next(p for p in director.workshop("tidal", 0)["parts"] if p["id"] == "octopod")
    cells = raster([prize], 128, visit=lambda *args: None)
    cx = floor(-0.366 * 128)

    def sample(y, side=0):
        return cells[cx + side, floor(128 * y), 0][-1]

    assert all(sample(i / 128) == "steel" for i in range(108, 156))
    assert [sample(0.967, k) for k in (0, 7, 14)] == ["steel", "rubber", "fabric"]
    assert sample(0.841, 6) == "bronze"
    assert sample(1.047, 4) == "leather"
    assert sample(1.151, 2) == "bronze"


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
def test_moving_support_reaches_the_floor_via_other_parts_and_can_be_lost(monkeypatch):
    from matterfactory.components import Part, design, BRASS
    from matterfactory.sweep import support_paths

    parts = []
    stand = Part(parts, "stand")
    stand.box(BRASS, (0, 0.31, 0), (0.1, 0.62, 0.1))
    rail = Part(parts, "rail", (0.1, 0.57, 0), ("slide", "x", 0.37))
    rail.box(BRASS, (0.1, 0.57, 0), (0.082, 0.082, 0.08))
    carriage = Part(parts, "cargo", (0.196, 0.57, 0), ("slide", "y", 0.028), parent="rail")
    carriage.box(BRASS, (0.196, 0.57, 0), (0.082, 0.082, 0.08))
    d = design("Test hoist", "Watch the load travel sideways.", "latch", "clack", 1, parts)
    exposed = support_paths(d)
    assert 0 < exposed["unlinked"] < exposed["poses"]
    assert {q["part"] for q in exposed["issues"]} == {"cargo", "rail"}
    assert all(q["first"] > 0 for q in exposed["issues"])
    # The fixed rail now bears the moving slider over its full travel. The load
    # follows the slider. It never needs a direct connection to the floor.
    stand.box(BRASS, (0.245, 0.49, 0), (0.524, 0.046, 0.09))
    caught = support_paths(d)
    assert caught["unlinked"] == 0 and caught["issues"] == []
    assert exposed["method_sha256"] == caught["method_sha256"]
    assert exposed["design_sha256"] != caught["design_sha256"]
    monkeypatch.setattr(shutil, "which", lambda *a: None)
    with pytest.raises(Invalid, match="Node"):
        support_paths(d)


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
def test_crane_changes_support_as_the_claw_delivers_its_prize():
    from matterfactory.sweep import support_paths

    original = director.workshop("tidal", 0)
    successful = support_paths(original)
    assert successful["poses"] == 855 and not successful["issues"]
    broken = copy.deepcopy(original)
    next(p for p in broken["parts"] if p["id"] == "octopod")["drive"][2] = -0.69
    # Take away the winch in the air so the load drops early on its path.
    next(p for p in broken["parts"] if p["id"] == "octopod")["window"] = [0.47, 0.60]
    report = support_paths(broken)
    assert {q["part"] for q in report["issues"]} == {"octopod"}
    assert 0 < report["unlinked"] < report["poses"]


def test_checked_drawing_palette_leaves_the_recipe_and_volumes_unchanged(tmp_path, monkeypatch):
    from PIL import Image, ImageStat, ImageChops
    from matterfactory.cli import parser
    from matterfactory.render import indexed_drawing

    data = director.workshop("tidal", 0)
    expected = copy.deepcopy(data)
    for args in (["run", "--family", "tidal"], ["import", "prop.json"]):
        assert not parser().parse_args(args).indexed_drawings
        assert parser().parse_args(args + ["--indexed-drawings"]).indexed_drawings
    with pytest.raises(Invalid):
        Plan(indexed=1).validate()
    monkeypatch.setattr(compiler, "sounds", lambda *args: None)
    plain = compiler.compile_bundle(data, tmp_path / "plain")
    small = compiler.compile_bundle(data, tmp_path / "small", indexed=True)
    assert data == expected and "drawing_encoding" not in plain
    assert small["drawing_encoding"] == "bounded-palette-v1"
    for field in ("key", "design_sha256", "drawing_cells"):
        assert plain[field] == small[field]
    for path, sha in plain["files"].items():
        if not path.endswith(".png"):
            assert small["files"][path] == sha
    with (
        Image.open(tmp_path / "plain/proof.png") as original,
        Image.open(tmp_path / "small/proof.png") as pic,
    ):
        assert original.mode == "RGB" and original.size == pic.size
        assert (
            pic.mode == "P"
            and (tmp_path / "small/proof.png").stat().st_size
            < (tmp_path / "plain/proof.png").stat().st_size
        )
        delta = ImageStat.Stat(ImageChops.difference(original, pic.convert("RGB")))
        assert max(delta.rms) <= 2.25 and max(top for _, top in delta.extrema) <= 32
    # Colour-rich data must retain the RGB representation when no short palette fits.
    grid = Image.new("RGB", (256, 256))
    grid.putdata([(x, y, (31 * x + 17 * y) % 256) for x in range(256) for y in range(256)])
    assert indexed_drawing(grid) is grid


@pytest.mark.parametrize("plan", ["tidal", "bookcart", "roadster", "postbox"])
def test_canonical_recipe_order_preserves_brush_order_and_safe_legacy_reads(tmp_path, monkeypatch, plan):
    d = director.workshop(plan, 0)
    restored = check(decode(encode(d)))
    assert compiler.key(d) == compiler.key(restored)
    expected = compiler.source(d)
    assert compiler.source(restored) == expected
    old = compiler.source(d, legacy_order=True)
    assert old["MF Recipe.lua"] != expected["MF Recipe.lua"]
    monkeypatch.setattr(compiler, "sounds", lambda *args: None)
    root = tmp_path / "source"
    second = tmp_path / "imported"
    info = compiler.compile_bundle(d, root, False)
    recompilation = compiler.compile_bundle(restored, second, False)
    assert info["files"] == recompilation["files"]
    assert check(decode((root / "design.json").read_bytes(), limit=500_000)) == d
    path = compiler.verify_source(root, d) / "MF Recipe.lua"
    path.write_text(old["MF Recipe.lua"])
    compiler.verify_source(root, d)
    if shutil.which("lua"):
        from matterfactory.controls import exercise

        assert exercise(d, root, info["key"])["passed"]
    path.write_text(old["MF Recipe.lua"] + "\nreturn {}\n")
    with pytest.raises(Invalid, match="Changed Lua"):
        compiler.verify_source(root, d)
    path.write_text(old["MF Recipe.lua"].replace("brushes =", "spoiled =", 1))
    with pytest.raises(Invalid, match="Changed Lua"):
        compiler.verify_source(root, d)
    if shutil.which("lua"):
        with pytest.raises(Invalid, match="Unexpected Lua part data"):
            exercise(d, root, info["key"])


@pytest.mark.parametrize("side", [-1, 1])
def test_cart_release_does_not_extend_side_stock_to_operator_centreline(side):
    from matterfactory.bookcart import bookcart
    from matterfactory.fit import parking

    d = bookcart()
    # The outer corner of a door is the only stock reaching this strip.
    d["parts"][0]["brushes"].append(["box", "wood", "9a6040", -0.74, 0.9, side * 0.65, 0.15, 0.32, 0.242])
    x = d["seat"][0]
    offset = 2 * (int(x * 20 // 1) + 48)
    lo, hi = parking(d)["extent"][offset : offset + 2]
    assert lo < side * 650 < hi
    # Inverting a cart turn can leave either sign of round-off at the hip.
    for z in (-1e-10, 0, 1e-10):
        assert not lo < z < hi
    d["parts"][0]["brushes"][-1][5] = 0
    lo, hi = parking(d)["extent"][offset : offset + 2]
    assert lo < 0 < hi


@pytest.mark.skipif(not shutil.which("lua"), reason="Lua needed for the two-axis exercise")
@pytest.mark.parametrize("edition,rate", [(0, 0.5), (1, 2), (4, 1.84)])
def test_scope_reconstructs_bearings_and_requires_distinct_stars(tmp_path, edition, rate):
    from matterfactory.sight import native_rounds

    d = director.workshop("nightwatch", edition)
    d["rate"] = rate
    observed = observe_copy(d, "sight.lua", "probeSight")
    assert (
        observed["timeline"]["first"]["hatch_b"]
        < observed["timeline"]["first"]["firefly"]
        < observed["timeline"]["first"]["port_array"]
    )
    path = tmp_path / "native" / "copy-movement.json"
    path.parent.mkdir()
    path.write_text(encode(observed))
    from matterfactory import sightlines

    with pytest.raises(Invalid, match="Missing recorded sight"):
        native_rounds(d, tmp_path, observed)
    rows = optic_fixture(d)
    observed["optical"] = sightlines.compare(d, rows)
    (path.parent / "sight-lines.json").write_text(encode(rows))
    r = native_rounds(d, tmp_path, observed)
    assert r["max_direction_error"] < 1e-6 and r["observed"]["repeats"] > 0
    move = observed["sight"]["moves"][0]
    move["direction"][0] += 0.001
    with pytest.raises(Invalid, match="receipt"):
        native_rounds(d, tmp_path, observed)
    path.write_text(encode(observed))
    with pytest.raises(Invalid, match="bearing"):
        native_rounds(d, tmp_path, observed)
    move["direction"][0] -= 0.001
    move["found"] = 2
    path.write_text(encode(observed))
    with pytest.raises(Invalid, match="score"):
        native_rounds(d, tmp_path, observed)


def test_telescope_checks_ordered_cuts_and_off_axis_obstructions():
    from matterfactory.optics import axes, first
    from matterfactory.nightwatch import nightwatch

    d = nightwatch()
    frame, pan, tube = d["parts"][:3]
    x, y, z = tube["pivot"]
    tube["brushes"].append(["rod", "steel", "000000", x, y, z - 0.19, x, y, z - 0.15, 0.032])
    with pytest.raises(Invalid, match="obstructed"):
        check(d)
    tube["brushes"].append(["box", "cut", "000000", x, y, z - 0.17, 0.04, 0.04, 0.072])
    check(d)
    # A pin blocks one off-centre ray even though the centre remains clear.
    tube["brushes"].append(
        ["bar", "steel", "000000", x + 0.016, y, z - 0.19, x + 0.016, y, z - 0.15, 0.011]
    )
    assert first(tube["brushes"], [x, y, z], [0, 0, -1], -0.5, 0.8)[1] == 0
    with pytest.raises(Invalid, match="obstructed"):
        check(d)
    tube["brushes"].pop()
    r, _, v = axes(-2, 1)
    frame["brushes"].append(
        [
            "ball",
            "ceramic",
            "ff00ff",
            *[round(a + 0.78 * b, 5) for a, b in zip(pan["pivot"], v, strict=True)],
            0.024,
        ]
    )
    with pytest.raises(Invalid, match="obscures"):
        check(d)
    frame["brushes"].pop()
    tube["brushes"] = [["ball", "steel", "ff0000", x + 0.2, y, z, 0.05]]
    with pytest.raises(Invalid, match="hollow"):
        check(d)


def test_survey_rejects_bad_axis_parent_and_unreachable_or_occluded_markers():
    from matterfactory.nightwatch import nightwatch

    for mutate in (
        lambda d: d.update(mode="latch"),
        lambda d: d.update(sorter=[1, 2, 3]),
        lambda d: d["sight"]["stars"].pop(),
        lambda d: d["sight"].update(pan=[]),
        lambda d: d["sight"]["stars"][0].__setitem__(1, True),
        lambda d: d["sight"]["stars"][0].__setitem__(0, "telescope"),
        lambda d: d["sight"]["stars"].__setitem__(0, d["sight"]["stars"][1]),
        lambda d: d["parts"][1].update(window=[0, 1]),
        lambda d: d["parts"][2].pop("parent"),
        lambda d: d["parts"][2]["pivot"].__setitem__(0, 0.09),
        lambda d: d["parts"][3].update(parent="alidade"),
        lambda d: d["parts"][0]["brushes"][d["sight"]["stars"][0][1] - 1].__setitem__(4, 1.257),
        lambda d: d["parts"][0]["brushes"].append(d["parts"][0]["brushes"][d["sight"]["stars"][0][1] - 1]),
    ):
        d = nightwatch()
        mutate(d)
        with pytest.raises(Invalid):
            check(d)


@pytest.mark.skipif(not shutil.which("node"), reason="Preview requires Node")
def test_surveys_in_browser_follow_all_six_layouts_and_long_and_short_routes():
    from matterfactory.sight import exercise, route, rules

    script = """
    const v=require(process.argv[1]),[d,paths]=JSON.parse(require("fs").readFileSync(0,"utf8"));
    const p=new Map(d.parts.map(a=>[a.id,a]));
    const assert=require("node:assert/strict");
    for(const path of paths){
      const s=v.blankSight(d);
      let signals=0;
      for(const [cmd,x,y,hit,total] of path){
        assert(v.pressSight(s,cmd==="use"?"pan":"tilt"));
        assert(!v.pressSight(s,"pan"));
        while(s.active)signals+=Number(v.advanceSight(p,d,s,1/59));
        assert.deepEqual([s.az,s.el,s.hit,s.found,signals],[x/2,y/2,hit,total,total]);
      }
      assert.equal(s.stars,7);assert(!v.pressSight(s,"pan"));
      for(let i=0;i<120;i++)v.advanceSight(p,d,s,1/59);
      assert.equal(s.grant,1);
      const old=JSON.stringify(s);
      for(const k in v.motionTracks(d))for(const t of [0,.5,1]){
        const u=v.motionPose(d,k,t);
        for(const a of d.parts)assert(v.joint(a,u,76,p).turn.every(Number.isFinite));
      }
      assert.equal(JSON.stringify(s),old);
    }
    """
    for i in range(6):
        d = director.workshop("nightwatch", i)
        goals = rules(d)
        paths = [route(d), route(d, first_pan=True), exercise(goals["targets"])[0]]
        d["sight"] = goals
        subprocess.run(
            ["node", "-e", script, str(HERE / "web/volume.js")],
            input=json.dumps([d, paths]),
            text=True,
            check=True,
            timeout=8,
        )


def optic_fixture(d):
    from matterfactory.sightlines import ORIGIN, plan

    rows = plan(d)
    for row in rows:
        for field in ("origin", "position"):
            row[field] = [x + y for x, y in zip(row[field], ORIGIN, strict=True)]
    return rows


@pytest.mark.skipif(not shutil.which("lua"), reason="Lua needed for ray probe syntax")
def test_optical_measurement_requires_expected_first_hits(tmp_path, monkeypatch):
    from matterfactory import sightlines
    from types import SimpleNamespace

    d = director.workshop("nightwatch", 27)
    rows = optic_fixture(d)
    assert len(rows) == 75
    calls = []

    def invoke(label, var, code):
        subprocess.run(["lua", "-E", "-"], input="if false then\n" + code + "\nend", text=True, check=True)
        if label == "sight.inspect":
            assert var == "rows" and "Cast:Ray" in code
            i = len(calls)
            calls.append(i)
            return rows[i * 25 : i * 25 + 25]
        assert var == "true"
        return True

    monkeypatch.setattr(sightlines.time, "sleep", lambda delay: None)
    root = tmp_path / "native"
    root.mkdir()
    r = sightlines.inspect(SimpleNamespace(out=root, lua=invoke), d, "local h={}\n")
    assert len(calls) == 3 and r["target_hits"] == 27 and r["wall_hits"] == 48
    assert sightlines.readings(d, tmp_path, dict(optical=r))["summary"] == r
    for i, k, mark, text in (
        (0, "part", "telescope", "obstruction"),
        (1, "examined", 1, "obstruction"),
        (16, "material", "air", "material"),
        (24, "delta", [0, 0, 0], "Misdirected"),
        (74, "position", [4, 20, -3], "outside tolerance"),
    ):
        old = rows[i][k]
        rows[i][k] = mark
        with pytest.raises(Invalid, match=text):
            sightlines.compare(d, rows)
        rows[i][k] = old
    rows[2]["position"][0] += 0.001
    (root / "sight-lines.json").write_text(encode(rows))
    with pytest.raises(Invalid, match="receipt"):
        sightlines.readings(d, tmp_path, dict(optical=r))


def test_recipe_resolution_is_readable_and_old_exact_templates_still_verify(tmp_path, monkeypatch):
    d = director.workshop("roadster", 0)
    monkeypatch.setattr(compiler, "sounds", lambda *args: None)
    root = tmp_path / "source"
    compiler.compile_bundle(d, root, False)
    path = compiler.verify_source(root, d) / "MF Recipe.lua"
    assert "128 voxels per metre" in path.read_text()
    if shutil.which("lua"):
        subprocess.run(
            [
                "lua",
                "-e",
                """
local r=dofile(arg[1])
local info=r:resolution()
assert(info.defaultVpm==128 and info.installedVpm==128)
assert(#info.parts==#r:manifest().parts)
for i,p in ipairs(info.parts) do
    assert(p.id==r:manifest().parts[i].id and p.vpm==128 and p.suggestedVpm==128)
end
""",
                "-",
                str(path),
            ],
            input=b"",
            check=True,
        )
    for old in (False, True):
        body = compiler.source(d, legacy_order=old)["MF Recipe.lua"]
        archived = body.replace(compiler.RESOLUTION_GUIDE, "")
        path.write_text(archived)
        compiler.verify_source(root, d)
        path.write_text(body.replace("local base=128", "local base=64"))
        with pytest.raises(Invalid, match="Changed Lua"):
            compiler.verify_source(root, d)
