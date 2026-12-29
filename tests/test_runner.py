from pathlib import Path
import json
import pytest
from matterbench import runner
from matterbench.bundles import portable, verify
from matterbench.cli import historical_parser as parser
from matterbench.core import read, write
from matterbench.grading import summary, grade, wilson, aggregate
from matterbench.plan import allocate, plan
from matterbench.budget import Halt


def jobs(*args):
    return allocate(plan(parser().parse_args(["run", "--task", "signal", *args])))


def test_linked_guides_use_only_archive_files(tmp_path):
    from zipfile import ZipFile
    from matterbench.publish import link_guides

    site = tmp_path / "site"
    write(tmp_path / "private.txt", "host only")
    write(site / "index.html", "home")
    write(site / "downloads/exp-abc.zip", b"reviewed")
    with ZipFile(site / "repository.zip", "w") as public:
        public.writestr(
            "README.md",
            "[home](site/index.html#history) [guide](docs/run.md) [web](https://example.com)",
        )
        public.writestr(
            "docs/run.md",
            "[code](../scripts/a.mjs) [run](../examples/exp-abc.zip) [other](../../private.txt)",
        )
        public.writestr("scripts/a.mjs", "export {}")
        public.writestr("../escaped.md", "unexpected")
    link_guides(site, [])
    assert "[home](index.html#history)" in (site / "README.md").read_text()
    assert "[web](https://example.com)" in (site / "README.md").read_text()
    assert "../downloads/exp-abc.zip" in (site / "docs/run.md").read_text()
    assert (site / "scripts/a.mjs.txt").read_text() == "export {}"
    assert not (site / "scripts/a.mjs").exists()
    assert not (tmp_path / "escaped.md").exists()
    assert not list(site.rglob("private.txt"))


def fake(raw, c, step, folder, clock, vm):
    desc = json.loads(raw)
    active = any(p[-1] == "beam" for p in desc["parts"])

    def probe(ok):
        return dict(status="pass" if ok else "fail", evidence="stub")

    return dict(
        build=True,
        render=True,
        runtime=True,
        connection=True,
        errors=[],
        probes={"walk": probe(True), "spin": probe(active), "switch": probe(active)},
    )


@pytest.fixture
def simulated(checkout, monkeypatch):
    monkeypatch.setattr(runner, "assess", fake)
    return checkout


def test_repair_keeps_failed_round(simulated):
    root = jobs("--model", "fixture-static", "--workflow", "repair")
    (r,) = runner.execute(root)
    assert (
        r["status"] == "success"
        and r["metrics"]["retries"] == 1
        and not r["metrics"]["first_attempt_success"]
    )
    first = root / r["id"] / "steps/01/attempt-1"
    assert read(first / "grade.json")["status"] == "functional_failure"
    assert "Preserve" in (first.parent / "attempt-2/input.md").read_text()
    assert len(list(root.glob("*/steps/*/attempt-*/source/world.json"))) == 2
    assert runner.execute(root) == [r]
    saved = read(root / r["id"] / "result.json")
    f, rs = runner.reevaluate(root / r["id"])
    assert rs[-1]["status"] == "success" and (f / "result.json").exists()
    assert saved == read(root / r["id"] / "result.json")
    write(first.parent / "attempt-2/source/world.json", "{}")
    with pytest.raises(ValueError, match="hash"):
        runner.reevaluate(root / r["id"])
    with pytest.raises(ValueError, match="changed"):
        portable(root, Path("copy"))


def test_resumed_attempt_is_never_relaunched(simulated):
    root = jobs("--trials", "2")
    cfg = read(root / "manifest.json")["jobs"]
    (root / cfg[0]["run"]).mkdir()
    first, second = runner.execute(root)
    assert (
        first["status"] == "interrupted"
        and first["metrics"]["attempts"] == 0
        and second["status"] == "success"
    )
    assert len(runner.execute(root)) == 2


def test_timeout_classification(checkout, monkeypatch):
    def timeout(*args):
        raise Halt("timeout", "quota")

    monkeypatch.setattr(runner, "assess", timeout)
    (r,) = runner.execute(jobs("--workflow", "repair"))
    assert r["status"] == "timeout" and not r["metrics"]["retries"]
    assert r["metrics"]["failed_tool_calls"] == 1


def test_hidden_future_and_retention(simulated):
    root = allocate(plan(parser().parse_args(["run", "--task", "evolving"])))
    (r,) = runner.execute(root)
    folder = root / r["id"]
    task = read(folder / "task.json")
    assert len(r["steps"]) == 10
    for i, step in enumerate(r["steps"]):
        request = (folder / step["artifact"] / "input.md").read_text()
        assert task["turns"][i]["prompt"] in request
        for future in task["turns"][i + 1 :]:
            assert future["prompt"] not in request
        assert step["grade"]["status"] == "needs_review"
        if i:
            assert step["grade"]["preservation"]["retention"] == 1
            assert step["geometry"]["unchanged_parts"] > 0
    assert r["grade"]["total"] == 14
    assert summary([r])["modifications"] == 9


def test_regression_and_total_cost(simulated):
    root = jobs("--models", "fixture,fixture-static", "--seed", "3")
    success, fail = sorted(runner.execute(root), key=lambda r: r["status"], reverse=True)
    diff = runner.regression(success, fail)
    assert diff["regressions"] == ["spin", "switch"] and not diff["gains"]
    for r, cost in zip([success, fail], [0.25, 0.75]):
        r["metrics"].update(cost_kind="api_estimate", inference_usd=cost)
    s = summary([success, fail])
    assert s["success_rate"] == 0.5 and s["cost_per_success_usd"] == 1 and s["requirements_per_dollar"] == 4
    assert len(aggregate([success, fail])) == 2
    fail["metrics"]["inference_usd"] = None
    assert summary([success, fail])["cost_per_success_usd"] is None
    assert wilson(0, 0) is None and wilson(0, 3)[1] > 0.5
    with pytest.raises(ValueError):
        fail["configuration"]["track"] = "other"
        runner.regression(success, fail)


def test_lost_evidence_never_passes(checkout):
    t = read("tasks/signal.json")
    before = grade(t, 1, dict(probes={"spin": {"status": "pass", "evidence": "old"}}))
    after = grade(t, 1, dict(failure="timeout"), before)
    assert after["preservation"]["unverified"] == ["spin"]
    assert after["preservation"]["regression_rate"] is None and after["passed"] == 0


def test_export_integrity_and_redaction(simulated, monkeypatch):
    root = jobs()
    (r,) = runner.execute(root)
    secret = root / r["id"] / "execution/private-editor.json"
    write(secret, {"url": "https://private-url.invalid/"})
    write(root / "secrets.env", "private-customer")
    monkeypatch.setenv("MB_REDACT", "private-customer")
    folder = portable(root, Path("export"))
    assert verify(folder) == 1
    assert not list(folder.rglob("private-editor.json"))
    for file in folder.rglob("*"):
        if file.is_file():
            assert b"private-customer" not in file.read_bytes() and b"private-url" not in file.read_bytes()
    write(folder / "appendix.txt", "tampered")
    with pytest.raises(ValueError):
        verify(folder)
    (root / "symlink").symlink_to(secret)
    with pytest.raises(ValueError):
        portable(root, Path("copy"))


def test_public_source_requires_review(simulated):
    root = jobs()
    (r,) = runner.execute(root)
    r["configuration"]["agent"] = "source-agent-v1"
    write(root / r["id"] / "result.json", r)
    restricted = portable(root, Path("a"))
    assert not list(restricted.rglob("world.json")) and not list(restricted.rglob("*.png"))
    allowed = portable(root, Path("b"), reviewed=True)
    assert list(allowed.rglob("world.json"))


def test_partial_artifacts_survive_timeout(checkout, monkeypatch):
    def interrupted(c, turn, old, correction):
        if correction:
            raise Halt("timeout", "revision timed out")
        return "{}"

    def build_error(*args):
        raise Halt("build_error", "invalid")

    monkeypatch.setattr(runner, "source_for", interrupted)
    monkeypatch.setattr(runner, "assess", build_error)
    root = jobs("--workflow", "repair")
    (r,) = runner.execute(root)
    assert r["status"] == "timeout" and not r["steps"] and r["metrics"]["retries"] == 1
    dest = portable(root, Path("copy"))
    out = read(dest / r["id"] / "result.json")
    assert [a["status"] for a in out["attempt_log"]] == ["build_error", "timeout"]
    assert (dest / r["id"] / "steps/01/attempt-1/world.json.txt").is_file()


def test_plan_tampering_stops_resume(simulated):
    root = jobs()
    p = read(root / "manifest.json")
    p["jobs"][0]["max_cost"] = 100000
    write(root / "manifest.json", p)
    with pytest.raises(ValueError, match="fingerprint"):
        runner.execute(root)


def test_archive_audit_uses_local_rules(simulated):
    from matterbench.bundles import archive, fingerprint
    from matterbench.audit import audit

    root = jobs("--model", "fixture-static")
    (r,) = runner.execute(root)
    folder = portable(root, Path("evidence"))
    file = Path("trial.zip")
    archive(folder, file)
    assert verify(file) == 1
    _, result = audit(file, r["id"], 1)
    assert result["differences"] == 0 and not result["skipped"]

    # A submitter can rebuild checksums. The verifier still checks actual behavior.
    public = read(folder / r["id"] / "result.json")
    public["steps"][0]["grade"]["status"] = "success"
    write(folder / r["id"] / "result.json", public)
    write(folder / "checksums.json", fingerprint(folder))
    archive(folder, file)
    _, result = audit(file)
    assert result["differences"] == 1
    assert result["snapshots"][0]["changes"]["status"]["observed"] == "functional_failure"
    with pytest.raises(ValueError):
        audit(file, "absent")
    with pytest.raises(ValueError):
        audit(file, step=1)


def test_summary_regrade_keeps_existing_files_and_the_same_results(simulated):
    import runpy
    from matterbench.bundles import archive

    script = Path(__file__).resolve().parents[1] / "scripts/recheck_examples.py"
    verify_set = runpy.run_path(str(script))["check"]
    root = jobs("--model", "fixture-static")
    runner.execute(root)
    Path("examples").mkdir()
    archive(portable(root, Path("evidence")), Path("examples") / (root.name + ".zip"))
    prior = Path("exports/audits/previous/report.json")
    write(prior, {"kept": True})
    assert verify_set(Path("summary"), summary_only=True) == 0
    assert list(prior.parents[1].rglob("*.json")) == [prior] and read(prior) == {"kept": True}
    assert verify_set(Path("full")) == 0
    assert list(prior.parents[1].glob("*/audit.json"))
    for name in ("independent-audits.json", "transitions.json"):
        assert read(Path("summary") / name) == read(Path("full") / name)


@pytest.mark.parametrize("filename", ["../test.txt", "/outside.txt", "a\\b.txt", "page.html", "a/../b.txt"])
def test_archive_refuses_untrusted_paths(checkout, filename):
    import zipfile

    with zipfile.ZipFile("bad.zip", "w") as z:
        z.writestr(filename, "inert")
    with pytest.raises(ValueError, match="archive path"):
        verify(Path("bad.zip"))


def test_archive_rejects_case_collision(checkout):
    import zipfile

    with zipfile.ZipFile("bad.zip", "w") as z:
        z.writestr("a.txt", "first")
        z.writestr("A.txt", "second")
    with pytest.raises(ValueError, match="archive path"):
        verify(Path("bad.zip"))


def test_site_refuses_unrelated_or_protected_directories(checkout):
    from matterbench.publish import build_site

    write(Path("notes/.matterbench"), "unrelated file")
    write(Path("notes/original.txt"), "keep")
    for out in ["notes", "runs/one", "private/out", ".git/site", "..", "."]:
        with pytest.raises(ValueError):
            build_site(Path(out))
    assert Path("notes/original.txt").read_text() == "keep"


def test_explicit_revision_only_reads_task_data(checkout, monkeypatch):
    from matterbench.audit import historical_task
    from types import SimpleNamespace
    import subprocess

    calls = []

    def lookup(command, **kwargs):
        calls.append(command)
        return SimpleNamespace(returncode=0, stdout=Path("tasks/signal.json").read_bytes())

    monkeypatch.setattr(subprocess, "run", lookup)
    for spec in ("HEAD", "../../objects", "--help", "0" * 39):
        with pytest.raises(ValueError):
            historical_task(spec, "signal")
    assert not calls
    assert historical_task("c" * 40, "signal") == read("tasks/signal.json")
    assert calls == [["git", "cat-file", "blob", "c" * 40 + ":tasks/signal.json"]]


def test_unsupported_vm_fixture_does_not_open_an_editor(checkout, monkeypatch):
    def should_not_start(*args):
        pytest.fail("No remote operations on an unsupported job")

    monkeypatch.setattr(runner.VM, "start", should_not_start)
    root = jobs("--environment", "virtualmatter", "--vm-test", "--model", "fixture-static")
    (r,) = runner.execute(root, vm_test=True)
    assert r["status"] == "unsupported" and r["metrics"]["model_calls"] == 0


def test_practical_evidence_cannot_submit_grades(checkout):
    import base64
    import io
    from PIL import Image
    from matterbench.adapters import practical_evidence

    buf = io.BytesIO()
    Image.new("RGB", (960, 600), "white").save(buf, format="PNG")
    shot = base64.b64encode(buf.getvalue()).decode()
    response = dict(
        overview=shot,
        ground=shot,
        syntax=True,
        compiler="v22.22.3",
        build=True,
        runtime=True,
        render=True,
        errors=[],
        probes={},
        status="success",
    )
    ok = practical_evidence(json.dumps(response).encode(), Path("screens"))
    assert not ok["probes"] and "status" not in ok
    assert grade(read("tasks/signal.json"), 1, ok)["status"] == "needs_review"
    for extra in [
        {"probes": {"walk": {"status": "pass"}}},
        {"publication": True},
        {"runtime": "yes"},
        {"ground": ""},
    ]:
        with pytest.raises(Halt):
            practical_evidence(json.dumps({**response, **extra}).encode(), Path("screens"))


def test_modification_cost_includes_unfinished_charges(simulated):
    from copy import deepcopy

    (r,) = runner.execute(jobs())
    r["metrics"].update(cost_kind="api_estimate", inference_usd=1.5)
    r["steps"][0]["usd"] = 1.0
    complete = deepcopy(r)
    complete["steps"].append({**complete["steps"][0], "turn": 2, "usd": 0.5})
    unfinished = deepcopy(r)
    unfinished["status"] = "timeout"
    unfinished["metrics"]["inference_usd"] = 1.25
    assert summary([complete, unfinished])["cost_per_successful_modification"] == 0.75
    unfinished["metrics"]["inference_usd"] = None
    assert summary([complete, unfinished])["cost_per_successful_modification"] is None


def test_transition_attribution_requires_valid_execution():
    from matterbench.audit import incoming_changes

    reqs = [
        {"id": name, "probe": name} for name in ("early", "fresh", "lost", "still", "review", "unobserved")
    ]

    def response(statuses):
        return {
            "execution": dict(build=True, runtime=True, render=True, connection=True),
            "checks": [dict(id=req["id"], status=s, evidence="test") for req, s in zip(reqs, statuses)],
        }

    first = response(["pass", "fail", "pass", "fail", "review", "review"])
    second = response(["pass", "pass", "fail", "fail", "review", "pass"])
    assert [r["change"] for r in incoming_changes(reqs, first, second)] == [
        "already_passed",
        "new_pass",
        "lost",
        "still_failed",
        "manual",
        "inconclusive",
    ]
    first.update(status="runtime_error")
    first["execution"]["runtime"] = False
    assert {r["change"] for r in incoming_changes(reqs, first, second)} == {"manual", "inconclusive"}


def test_incoming_request_uses_previous_scene_and_new_probe_set(simulated, monkeypatch):
    from matterbench.audit import audit
    from matterbench.bundles import archive

    root = allocate(plan(parser().parse_args(["run", "--task", "evolving"])))
    (r,) = runner.execute(root)
    folder = portable(root, Path("portable"))
    archive(folder, Path("test.zip"))
    seen = []

    def record(raw, c, step, folder, clock, vm):
        from matterbench.core import digest

        seen.append((step, digest(raw.encode())))
        return fake(raw, c, step, folder, clock, vm)

    monkeypatch.setattr(runner, "assess", record)
    _, data = audit(Path("test.zip"), run=r["id"], step=6, transitions=True)
    assert seen == [(6, r["steps"][i]["source_sha256"]) for i in [5, 4]]
    assert data["transitions"][0]["requirements"][0]["id"] == "night"
    assert data["transitions"][0]["requirements"][0]["change"] == "inconclusive"
    seen.clear()
    _, data = audit(Path("test.zip"), run=r["id"], step=10, transitions=True)
    assert len(seen) == 1 and data["transitions"][0]["requirements"][0]["change"] == "manual"
