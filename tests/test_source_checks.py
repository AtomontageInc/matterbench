"""No provider, browser or editor is needed for these adapter boundary checks."""

import json
from pathlib import Path

import pytest

from matterbench import adapters, offline, runner
from matterbench.adapters import parse_evidence, practical_evidence
from matterbench.budget import Clock, Halt
from matterbench.cli import historical_parser as parser
from matterbench.core import lines, read
from matterbench.plan import allocate, plan
from matterbench.raw import parse_source


def prepared(*extra):
    return plan(
        parser().parse_args(
            [
                "compare",
                "--task",
                "signal",
                "--model",
                "qwen-local",
                "--track",
                "practical",
                "--vm-source-only",
                *extra,
            ]
        )
    )


def test_parse_only_does_not_evaluate_javascript(checkout):
    # This is an authored test. The CLI only parses model source in Docker.
    assert parse_source(b"import './missing.js'; throw new Error('inert');", "javascript")["syntax"]
    assert not parse_source(b"function broken(", "javascript")["syntax"]


def test_syntax_worker_keeps_the_offline_boundary(monkeypatch):
    seen = []

    def fake(cmd, seconds, *, data):
        seen.append((cmd, data))
        return 0, b'{"syntax":true,"compiler":"Lua 5.4.4","errors":[]}', b""

    monkeypatch.setattr(adapters.shutil, "which", lambda _: "docker")
    monkeypatch.setattr(adapters, "limited", fake)
    for parser_only, image in ((True, adapters.SYNTAX_IMAGE), (False, adapters.IMAGE)):
        result = adapters.isolated_parse("return 1", "lua", Clock(30), parser_only=parser_only)
        assert result["syntax"]
        cmd, content = seen[-1]
        assert content == b"return 1"
        assert cmd[-5:] == [image, "-m", "matterbench.raw", "--syntax-only", "lua"]
        assert {"--network=none", "--read-only", "--cap-drop=ALL", "--pull=never"} <= set(cmd)
        assert not any(part in cmd for part in ("--mount", "-v", "-e", "--env"))
    with pytest.raises(ValueError, match="requires a source language"):
        adapters.offline_worker("", Clock(1), parser_only=True)
    assert len(seen) == 2


def test_parser_only_image_cannot_enter_the_browser_path(monkeypatch):
    from matterbench.raw import inspect

    monkeypatch.setenv("MB_PARSER_ONLY", "1")
    with pytest.raises(ValueError, match="only accepts syntax checks"):
        inspect(b"throw new Error('inert')")


@pytest.mark.parametrize(
    "extra",
    [
        ["--allow-paid"],
        ["--model", "fixture"],
        ["--model", "openai", "--dry-run"],
        ["--track", "controlled"],
        ["--environment", "threejs"],
        ["--workflow", "repair"],
        ["--task", "evolving"],
    ],
)
def test_preparation_fails_closed(checkout, extra):
    with pytest.raises(ValueError, match="--vm-source-only"):
        prepared(*extra)


def test_no_live_option_with_preparation(checkout):
    with pytest.raises(SystemExit):
        prepared("--vm-test")


def test_matching_source_jobs(checkout):
    matrix = prepared("--trials", "3", "--seed", "401")
    assert len(matrix["jobs"]) == 6 and "--vm-source-only" in matrix["command"]
    for seed in range(401, 404):
        pair = [j for j in matrix["jobs"] if j["sample_seed"] == seed]
        assert len(pair) == 2 and len({j["task_sha256"] for j in pair}) == 1
        assert {j["environment"] for j in pair} == {"threejs", "virtualmatter"}
        for job in pair:
            assert not job["vm_test"]
            assert bool(job.get("vm_source_only")) == (job["environment"] == "virtualmatter")


@pytest.mark.parametrize("accepted", [False, True])
def test_source_never_starts_an_editor_or_counts_as_success(checkout, monkeypatch, accepted):
    matrix = prepared("--environment", "virtualmatter")
    root = allocate(matrix)

    def parse(raw, language, clock):
        assert language == "lua"
        return dict(syntax=accepted, compiler="Lua 5.4.4", errors=[] if accepted else ["syntax error"])

    def forbidden(*args, **kwargs):
        pytest.fail("No execution or hosted operation expected")

    monkeypatch.setattr(offline, "infer", lambda *args: "return {}" if accepted else "return {")
    monkeypatch.setattr(runner, "VM", forbidden)
    monkeypatch.setattr(runner, "web", forbidden)
    monkeypatch.setattr(runner, "syntax_check", forbidden)
    monkeypatch.setattr(runner, "isolated_parse", parse)
    (r,) = runner.execute(root)
    (group,) = read(root / "summary.json")
    assert group["success_rate"] is group["wilson95"] is None
    assert group["parser_observed"] == 1 and group["parsed"] == int(accepted)
    assert r["status"] == ("blocked" if accepted else "build_error")
    assert r["grade"]["execution"]["syntax"] is accepted
    assert r["grade"]["execution"]["runtime"] is None
    assert r["grade"]["passed"] == 0 and r["grade"]["review"] == 3
    assert r["metrics"]["failed_tool_calls"] == int(not accepted)
    trial = root / r["id"]
    assert [v["tool"] for v in lines(trial / "steps/01/attempt-1/tools.jsonl")] == [
        "write_source",
        "parse_lua",
    ]
    replay, grades = runner.reevaluate(trial)
    assert grades[0] == r["grade"] and read(replay / "01/observation.json")["syntax"] is accepted


def test_default_editor_guard_still_precedes_generation(checkout, monkeypatch):
    cfg = parser().parse_args(
        [
            "run",
            "--task",
            "signal",
            "--environment",
            "virtualmatter",
            "--track",
            "practical",
            "--model",
            "qwen-local",
        ]
    )
    monkeypatch.setattr(offline, "infer", lambda *a: pytest.fail("No provider expected"))
    (r,) = runner.execute(allocate(plan(cfg)))
    assert r["status"] == "blocked" and r["metrics"]["model_calls"] == 0 and not r["steps"]
    assert "--vm-source-only" in r["grade"]["errors"][0]


@pytest.mark.parametrize(
    "available,selected",
    [
        ([adapters.SYNTAX_IMAGE], adapters.SYNTAX_IMAGE),
        ([adapters.SYNTAX_IMAGE, adapters.IMAGE], adapters.SYNTAX_IMAGE),
        ([adapters.IMAGE], adapters.IMAGE),
        ([], None),
    ],
)
def test_native_local_generation_uses_the_planned_lua_worker(checkout, monkeypatch, available, selected):
    from matterbench.cli import parser as current_parser

    def inspect(args, **kwargs):
        if args[0] == "docker" and args[-1] in available:
            return "id-" + args[-1]

    def parse(raw, language, clock, *, parser_only=False):
        assert raw == "return {}" and language == "lua"
        assert parser_only == (selected == adapters.SYNTAX_IMAGE)
        return dict(syntax=True, compiler="Lua 5.4.4", errors=[])

    calls = []

    def infer(*args):
        calls.append("generate")
        return "return {}"

    monkeypatch.setattr("matterbench.plan.tool_output", inspect)
    monkeypatch.setattr(offline, "infer", infer)
    monkeypatch.setattr(runner, "isolated_parse", parse)
    args = current_parser().parse_args(
        ["run", "--task", "signal", "--model", "qwen3-4b", "--vm-source-only"]
    )
    matrix = plan(args)
    assert matrix["host"]["worker_image_id"] == ("id-" + selected if selected else None)
    root = allocate(matrix)
    (result,) = runner.execute(root)
    if not selected:
        assert not calls and not result["steps"]
        assert result["status"] == "infrastructure_error"
        assert "Dockerfile.syntax" in result["grade"]["errors"][0]
        return
    assert result["configuration"]["parser_image"] == selected
    assert result["status"] == "blocked" and result["grade"]["execution"]["syntax"]
    assert runner.reevaluate(root / result["id"])[1] == [result["grade"]]
    assert calls == ["generate"]


def test_archived_and_new_local_conditions_compare_in_either_order(checkout, monkeypatch):
    from matterbench.grading import aggregate

    original = prepared("--environment", "virtualmatter")
    monkeypatch.setattr(offline, "infer", lambda *args: "return {}")
    monkeypatch.setattr(
        runner, "isolated_parse", lambda *args: dict(syntax=True, compiler="Lua 5.4.4", errors=[])
    )
    (old,) = runner.execute(allocate(original))
    changed = dict(old["configuration"], local_device="metal", parser_image=adapters.SYNTAX_IMAGE)
    new = dict(old, configuration=changed)
    assert len(aggregate([old, new])) == 2
    for one, two in ((old, new), (new, old)):
        assert set(runner.regression(one, two)["changed_factors"]) == {"local_device", "parser_image"}


def test_parser_never_supplies_a_grade_or_capture(checkout):
    record = dict(compiler="Lua 5.4.4", errors=[], syntax=True, status="success", runtime=True)
    parsed = parse_evidence(record, "lua")
    assert set(parsed) == {"syntax", "compiler", "errors"}
    for key, value in [
        ("syntax", 1),
        ("probes", {"spin": "pass"}),
        ("publication", True),
        ("compiler", "v22"),
    ]:
        with pytest.raises(Halt):
            parse_evidence({**record, key: value}, "lua")
    rejected = dict(compiler="v22.22.3", syntax=False, errors=["bad syntax"], build=False)
    obs = practical_evidence(json.dumps(rejected).encode(), Path("screens"))
    assert not obs["build"] and obs["syntax"] is False and "runtime" not in obs
    assert not Path("screens").exists()


@pytest.mark.parametrize(
    "snippet",
    [
        "while true do end",
        "while(true)do main() end",
        "while -- comment\ntrue --[[ok]] do end",
        "function main() while true do update() end end\nmain()",
        "\x1bLua",
    ],
)
def test_unconditional_loop_stopped_before_any_upload(checkout, snippet):
    from matterbench.adapters import VM
    from matterbench.budget import Clock

    with pytest.raises(Halt, match="No upload") as blocked:
        VM(checkout, Clock(5), "preflight").deploy(snippet, checkout / "screens")
    assert blocked.value.status == "blocked" and not (checkout / "mirror").exists()


def test_quoted_loop_and_comments_are_inert():
    from matterbench.adapters import literal_lua_loop

    for raw in [
        "-- while true do",
        'print("while true do")',
        "s='\\' while true do'",
        "print([==[while true do]==])",
        "--[=[while true do]=]",
        "while count < 10 do count=count+1 end",
    ]:
        assert not literal_lua_loop(raw)
        assert literal_lua_loop(raw + "\nwhile true do end")


@pytest.mark.parametrize("target,variant", [("virtualmatter", "lifecycle"), ("threejs", "core")])
def test_source_guides_isolate_the_documentation_change(checkout, target, variant):
    from matterbench.core import digest

    args = [
        "compare",
        "--task",
        "signal",
        "--environment",
        target,
        "--model",
        "qwen-1.5b",
        "--track",
        "practical",
        "--documentation",
        "base," + variant,
        "--trials",
        "3",
        "--seed",
        "411",
    ]
    if target == "virtualmatter":
        args += ["--vm-source-only"]
    d = plan(parser().parse_args(args))
    assert len(d["jobs"]) == 6 and len(d["instructions"]) == 2
    for seed in range(411, 414):
        base, alternate = sorted(
            (c for c in d["jobs"] if c["sample_seed"] == seed), key=lambda c: c["documentation_variant"]
        )
        assert {k for k in base if base[k] != alternate[k]} == {
            "guide_key",
            "documentation",
            "documentation_variant",
        }
        for row in (base, alternate):
            assert digest(d["instructions"][row["guide_key"]]) == row["documentation"]


@pytest.mark.archived_renderer
def test_public_source_appears_only_as_opt_in_text(checkout, monkeypatch):
    from matterbench.publish import build_site
    from playwright.sync_api import sync_playwright

    source = '-- A <b>literal</b> & "quotes" in the code.\nreturn {}'
    matrix = prepared("--environment", "virtualmatter")
    root = allocate(matrix)
    monkeypatch.setattr(offline, "infer", lambda *args: source)
    monkeypatch.setattr(
        runner,
        "isolated_parse",
        lambda *args: dict(syntax=True, compiler="Lua 5.4.4", errors=[]),
    )
    (r,) = runner.execute(root)
    out = Path("local-gallery")
    build_site(out)
    assert read(out / "catalog.json")["excerpts"] == {}
    assert source not in (out / "records.js").read_text()
    page = build_site(out, reviewed=[matrix["id"]])
    assert read(out / "catalog.json")["excerpts"] == {r["id"]: source}
    assert "<b>literal" not in (out / "records.js").read_text()
    assert not list(out.rglob("*.lua"))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(chromium_sandbox=True)
        p = browser.new_page()
        p.goto(page.resolve().as_uri() + "#task/" + r["id"])
        code = p.locator(".source-preview pre")
        code.wait_for()
        assert code.locator("span").all_text_contents() == source.splitlines()
        assert not code.locator("b").count()
        assert not p.locator("[data-play]").count()
        browser.close()
