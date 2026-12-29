from collections import Counter
import runpy
import shlex

import pytest

from matterbench.cli import historical_parser as parser
from matterbench.core import read
from matterbench.offline import context_tokens, pinned
from matterbench.plan import plan
from matterbench.runner import inputs


def test_window_limits_and_unchanged_earlier_defaults():
    assert context_tokens({"model": "qwen-1.5b", "workflow": "assembly"}) == 16384
    assert context_tokens({"model": "qwen-1.5b", "workflow": "edits"}) == 8192
    assert context_tokens({"model": "smollm2-1.7b", "workflow": "assembly"}) == 8192
    flag = "run --task signal --environment threejs --model smollm2-1.7b --workflow assembly"
    with pytest.raises(ValueError, match="Unsupported context window"):
        plan(parser().parse_args((flag + " --local-context 16384").split()))
    with pytest.raises(ValueError, match="only available for pinned"):
        plan(parser().parse_args("run --task signal --model fixture --local-context 8192".split()))
    job = plan(parser().parse_args(flag.split()))["jobs"][0]
    assert job["local_context"] == 8192
    assert pinned(job["model"], job["model_config"])


def test_paired_kit_and_family_design_uses_one_equal_context():
    script = runpy.run_path("scripts/family_pilot.py")
    specs = list(script["designs"]())
    archive = read("docs/family-plan.json")
    observed = Counter()
    for spec, block in zip(specs, archive, strict=True):
        assert script["summary"](spec)["order"] == block["order"]
        assert spec["command"] == block["command"]
        assert len(spec["jobs"]) == 10
        rebuilt = plan(parser().parse_args(shlex.split(spec["command"])[1:]))
        assert spec["plan_id"] == rebuilt["plan_id"]
        for job in spec["jobs"]:
            assert job["model_config"]["max_output"] == 1400
            assert job["model_config"]["temperature"] == 0.45
            assert job["variant"] == "family-v1"
            assert job["agent"] == "source-agent-v1" and job["seconds"] == 600
            assert job["local_context"] == context_tokens(job) == 8192
            assert job["track"] == "controlled" and job["task"] == "signal"
            assert job.get("documentation_variant", "base") == (
                "no-example" if job["workflow"] == "edits" else "base"
            )
            observed[job["model"], job["workflow"], job["sample_seed"]] += 1
            a, b = (j for j in spec["jobs"] if j["sample_seed"] == job["sample_seed"])
            assert {k for k in a if b[k] != a[k]} == {"model", "model_config"}
            assert inputs(spec, a) == inputs(spec, b)
    assert observed == Counter(
        (model, kit, seed)
        for model in ("qwen-1.5b", "smollm2-1.7b")
        for kit in ("edits", "assembly")
        for seed in range(901, 911)
    )


def example_sessions():
    from matterbench import family

    for model in family.MODELS:
        for kit in family.KITS:
            for seed in family.SEEDS:
                yield {
                    "id": f"{model}-{kit}-{seed}",
                    "model": model,
                    "workflow": kit,
                    "seed": seed,
                    "turns": 0,
                    "checks": {"walk": "unobserved", "spin": "unobserved", "switch": "unobserved"},
                    "status": "interrupted",
                    "seconds": 0.0,
                    "sha256": None,
                    "render": None,
                    "all_automatic": False,
                    "input_tokens": None,
                    "output_tokens": None,
                    "input_sha256": None,
                    "prompt_sha256": None,
                }


def test_followup_reports_all_allocations_and_missing_evidence(tmp_path):
    from matterbench import family
    from matterbench.field_article import family_report

    rows = list(example_sessions())
    result = family.analyze(rows)
    q = result["signal"]["qwen-1.5b"]
    assert q["edits"]["wilson95"] == [0, 0.2775] and q["assembly"]["criteria"]["walk"]["unobserved"] == 10
    assert q["neither"] == 10 and result["change_difference_pp"] == 0
    assert q["edits"]["median_input"] is None
    page = family_report({"family": result, "setup": {"sponsor": "Example sponsor"}})
    assert page.count("<table>") == 4 and "SmolLM2" in page and "901–910" in page
    family.save_report(result, tmp_path)
    assert len((tmp_path / "sessions.csv").read_text().splitlines()) == 41
    assert len((tmp_path / "pairs.csv").read_text().splitlines()) == 21
    for index in (0, 10, 20, 30, 31, 32):
        rows[index].update(
            turns=1,
            input_sha256="same",
            prompt_sha256=rows[index]["workflow"],
            all_automatic=True,
            input_tokens=512,
            output_tokens=300,
            sha256="duplicate",
            status="success",
            render=True,
            checks={"walk": "pass", "spin": "pass", "switch": "pass"},
        )
    result = family.analyze(rows[::-1])
    assert result["change_difference_pp"] == 20
    smol = result["signal"]["smollm2-1.7b"]
    assert smol["assembly_only"] == 2 and smol["both"] == 1 and smol["assembly"]["distinct_sources"] == 1
    assert smol["assembly"]["criteria"]["switch"] == {"pass": 3, "fail": 0, "unobserved": 7}
    rows[30]["prompt_sha256"] = "extra"
    with pytest.raises(ValueError, match="System prompt changed"):
        family.analyze(rows)
    rows[30]["input_sha256"] = "extra"
    with pytest.raises(ValueError, match="user requests"):
        family.analyze(rows)
    with pytest.raises(ValueError, match="assignment"):
        family.analyze(rows[:-1])


def test_frozen_design_has_four_distinct_blocks():
    from matterbench import family

    plans = family.plan_data()
    assert len({p["plan"] for p in plans}) == 4
    assert sum(p["trials"] for p in plans) == 40
    assert [(b["order"][0][1], min(item[2] for item in b["order"])) for b in plans] == [
        ("edits", 901),
        ("assembly", 901),
        ("assembly", 906),
        ("edits", 906),
    ]
