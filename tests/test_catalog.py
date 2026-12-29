from copy import deepcopy
from pathlib import Path

import pytest
from matterbench.cli import historical_parser as parser
from matterbench.core import catalog, check_task, ident, read, suite, write
from matterbench.fixtures import generate
from matterbench.plan import allocate, plan
from matterbench.world import validate


def options(*args):
    return parser().parse_args(["compare", "--suite", "smoke", *args])


def test_catalog(checkout):
    assert set(suite("starter")["tasks"]) == {"lighthouse", "village", "railway", "treasure", "evolving"}
    assert len(catalog()["evolving"]["turns"]) == 10
    for task in catalog().values():
        previous = None
        for n in range(1, len(task["turns"]) + 1):
            previous = validate(generate(task["id"], n, previous, "fixture"))


def test_new_task(checkout):
    base = catalog()["signal"]
    base.update(id="new", number="101")
    write("tasks/new.json", base)
    assert catalog()["new"] == base
    base["turns"].append(deepcopy(base["turns"][0]))
    with pytest.raises(ValueError, match="unique"):
        check_task(base)
    del base["title"]
    with pytest.raises(ValueError):
        check_task(base)


def test_pinned_suite_version(checkout):
    t = read("tasks/railway.json")
    t["version"] = "1.0.1"
    write("tasks/railway.json", t)
    with pytest.raises(ValueError):
        suite("starter")


def test_matrix_and_no_dry_run_writes(checkout):
    args = options(
        "--models", "fixture,fixture-static", "--workflows", "direct,repair", "--trials", "2", "--dry-run"
    )
    p = plan(args)
    assert len(p["jobs"]) == 16
    assert {r["environment"] for r in p["jobs"]} == {"virtualmatter", "threejs"}
    assert len({r["task_sha256"] for r in p["jobs"]}) == 1
    assert p["jobs"] == plan(args)["jobs"]
    assert not Path("runs").exists()
    original = p["plan_id"]
    args.seed += 1
    assert plan(args)["plan_id"] != original
    assert [
        a.name
        for a in (
            allocate(p),
            allocate(
                plan(
                    options(
                        "--models",
                        "fixture,fixture-static",
                        "--workflows",
                        "direct,repair",
                        "--trials",
                        "2",
                        "--dry-run",
                    )
                )
            ),
        )
    ] == [original + "-001", original + "-002"]


@pytest.mark.parametrize("bad", ["../trial", "../", "/tmp/x", ".", "X", "x;cat", "a" * 120, "a\nb"])
def test_invalid_ident(bad):
    with pytest.raises(ValueError):
        ident(bad)


@pytest.mark.parametrize(
    "bad",
    [
        ["--trials", "0"],
        ["--max-time", "nan"],
        ["--experiment-cost", "-1"],
        ["--model", "openai"],
        ["--workflow", "structured"],
        ["--environment", "foo"],
        ["--max-cost", "inf"],
    ],
)
def test_config_refused(checkout, bad):
    with pytest.raises(ValueError):
        plan(options(*bad))


def test_world_is_data_only():
    w = generate("signal", 1, None, "fixture")
    for bad in [
        {"score": 1},
        {"probes": {"walk": True}},
        {"parts": [["eval", "alert()"]]},
        {"spawn": [0, True, 0]},
        {"goal": "x" * 261},
        {"views": {"bad": [1] * 6}},
        {"parts": w["parts"] * 100},
        {"spawn": [1, float("nan"), 1]},
    ]:
        with pytest.raises(ValueError):
            validate({**w, **bad})
    w["parts"][0][7] = "url(https://example.invalid)"
    with pytest.raises(ValueError):
        validate(w)
