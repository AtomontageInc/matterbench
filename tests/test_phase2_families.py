"""Independent dimensional checks and synthetic votes. No credentials or external calls."""

import json
from pathlib import Path
import runpy
import subprocess
import sys

import pytest

api = runpy.run_path("phase2/families.py")
data = api["data"]()


def test_one_trial_per_creation():
    trials = [r for r in data["trials"] if r["family"] == "scene"]
    per_turn = data["scene_requests"]
    assert len(per_turn) >= 28 and len(trials) >= 8
    for row in trials:
        turns = [r for r in per_turn if r["trial_id"] == row["trial_id"]]
        assert [x["turn"] for x in turns] == list(range(1, row["turn"] + 1))
        assert turns[-1]["source_bytes"] == row["source_bytes"]
        assert row["model_id"] == "gpt-6.3-astra" and row["harness_id"] == "codex"
        assert row["max_context_tokens"] is row["max_output_tokens"] is row["object_count"] is None
        assert row["skill_reads"] == sum(t["skill_reads"] for t in turns)
        assert row["scaffold_mode"] == (
            "scaffold" if row["environment"] == "Virtual Matter" else "coldstart"
        )
    assert all(x["comparison"] not in ("e01", "e02", "c01") for x in trials)


def test_matrix_has_no_observations():
    plan = list(api["matrix"](["example-a", "example-b"]))
    assert len(plan) == 2 * 5 * 4 * 3 * 2
    assert {v["max_context_tokens"] for v in plan} == {32768, 65536, 131072}
    assert {v["harness_id"] for v in plan} == {
        "claude-code",
        "deepseek-harness",
        "pi",
        "raw-python-baseline",
    }
    assert all(v["status"] == "planned" and v["source_bytes"] is None and "earned" not in v for v in plan)
    assert len(list(api["matrix"](["example"], ["scene"], [262144]))) == 8
    with pytest.raises(ValueError):
        list(api["matrix"](["example"], ["object"], [0]))


def vote(choices):
    a = data["ballots"][0]
    return {
        "id": "a" * 32,
        "judge": "offline-test",
        "version": "mb-preference-1",
        "comparison": a["comparison"],
        "brief_sha256": a["brief_sha256"],
        "orders": [a["order"], a["order"][::-1]],
        "choices": choices,
        "family": a["family"],
    }


@pytest.mark.parametrize(
    "choices,scores",
    [
        (["A", "B"], [1512, 1488]),
        (["tie", "tie"], [1500, 1500]),
        (["A", "A"], []),
        (["uncertain", "B"], []),
    ],
)
def test_vote_order(choices, scores):
    rows, excluded = api["rankings"](data["trials"], [vote(choices)])
    assert [r["rating"] for r in rows] == scores
    assert excluded == ({} if scores else {"scene": 1})


def test_duplicate_and_mismatched_review():
    v = vote(["A", "B"])
    for cases in (
        [v, v],
        [dict(v, family="photo")],
        [dict(v, orders=v["orders"][:1])],
        [dict(v, judge="bad@code")],
        [dict(v, brief_sha256="0" * 64)],
    ):
        with pytest.raises(ValueError):
            api["rankings"](data["trials"], cases)


def test_registration_and_bridge_controls():
    subprocess.run([sys.executable, "-IB", "phase2/indexed/check.py"], check=True)
    file = Path("phase2/results/e03/01/vm/result.json")
    r = json.loads(file.read_text())
    with pytest.raises(ValueError):
        api["amendment"]({**r, "amendment": {"condition_id": "indexed-v1"}})
    with pytest.raises(ValueError):
        api["amendment"]({**r, "slot": "v02"})
    with pytest.raises(ValueError):
        api["observation"]({**r, "dimensions": dict(api["dimensions"](r), source_bytes=1)})


def test_separate_pages_and_local_ballot():
    rendered, _ = runpy.run_path("website/preview.py")["build"]()
    slugs = runpy.run_path("website/benchmarks.py")["SLUGS"]
    root = "phase2/benchmarks/"
    assert json.loads(rendered[root + "data.json"]) == data
    for key in api["FAMILIES"]:
        slug = slugs[key]
        body = rendered[root + slug + "/index.html"].decode()
        assert body.count('aria-current="page"') == 1
        assert body.count('data-dimension="') == 6
        assert body.count("data-chart") == 8
        assert body.count('data-trial="') == sum(t["family"] == key for t in data["trials"])
        assert body.index("bench-controls") < body.index('class="bench-table"')
        assert "Visual preference Elo" in body
        assert "configuration_coverage" in body
        assert 'class="config-coverage"' in body
        assert 'href="#preference"' in body
        assert 'class="elo-score"' not in body
        assert "Elo ranking (placeholder)" not in body
        old = rendered[root + key + "/index.html"].decode()
        assert f'data-benchmark-redirect href="/phase2/benchmarks/{slug}/"' in old
        assert 'http-equiv="refresh"' in old and "/" + slug + "/" in old
    script = rendered[root + "filters.js"].decode()
    for symbol in ("fetch(", "localStorage", "innerHTML", "sendBeacon", "XMLHttpRequest"):
        assert symbol not in script


def test_documentation_separates_controls_and_unavailable_scores():
    documentation = api["documentation"]
    sample = next(t for t in data["trials"] if t["trial_id"] == "v02-vm")
    others = [t for t in data["trials"] if t["trial_id"] not in {"v03-vm", "l02-vm", "l03-vm"}]
    village, lighthouse = documentation(others)
    assert village["reported"] == ["v02-vm"]
    assert village["all_verified"] == {"v02-vm": False}
    assert village["indexed_minus_control_checks"] is None
    assert lighthouse["reported"] == [] and lighthouse["first"] is None
    control = dict(
        sample,
        trial_id="v03-vm",
        comparison="v03",
        skill_available=False,
        skill_reads=0,
        condition_id="settled-v1",
        verified=10,
        partial=0,
        started_utc_seconds=sample["started_utc_seconds"] + 7200,
    )
    full = documentation([sample, control])[0]
    assert full["gap_between_starts_seconds"] == 7200 and full["first"] == "v02-vm"
    assert full["indexed_minus_control_checks"] == -1
    assert full["all_verified"] == {"v02-vm": False, "v03-vm": True}
    for change in (
        dict(brief_sha256="b" * 64),
        dict(environment="Three.js"),
        dict(skill_available=True),
        dict(model_id="wrong"),
        dict(applicable=9),
        dict(budget_seconds=900),
        dict(complete=False),
    ):
        with pytest.raises(ValueError):
            documentation([sample, dict(control, **change)])


def test_documentation_primary_measure_keeps_each_brief_separate():
    for group in data["documentation"]:
        rows = [r for r in data["trials"] if r["trial_id"] in group["reported"]]
        assert all(r["environment"] == "Virtual Matter" and r["task"] == group["task"] for r in rows)
        assert all(r["budget_seconds"] == 1800 for r in rows)
        assert set(group["reported"]) == set(group["all_verified"])
        assert (group["gap_between_starts_seconds"] is None) == (len(rows) < 2)
        assert (group["indexed_minus_control_checks"] is None) == (len(rows) < 2)


def test_registration_progress_counts_requests_and_finished_worlds_separately():
    from copy import deepcopy

    rows = data["scene_requests"]
    report = data["scene_progress"]
    assert report == api["scene_progress"](rows[::-1])
    assert (report["planned_requests"], report["planned_creations"]) == (72, 18)
    assert report["published_requests"] == len(rows)
    assert report["remaining_requests"] == 72 - len(rows)
    assert sum(r["published_requests"] for r in report["comparisons"]) == len(rows)
    earlier = [
        r
        for r in rows
        if r["comparison"] in ("e03", "l01", "v01", "e04") and (r["comparison"] != "e04" or r["turn"] <= 2)
    ]
    prior = api["scene_progress"](earlier)
    assert prior["published_requests"] == 28
    assert prior["at_final_request"] == 6
    assert prior["started_creations"] == 8
    assert prior["remaining_requests"] == 44
    assert prior["comparisons"][3]["remaining_requests"] == 16
    assert prior["comparisons"][3]["condition_id"] == "original-03"
    assert prior["comparisons"][4]["condition_id"] == "indexed-v1"
    assert api["scene_progress"]([])["remaining_requests"] == 72
    for invalid in [rows[:-1], rows + [rows[0]], rows[1:]]:
        with pytest.raises(ValueError):
            api["scene_progress"](invalid)
    modified = deepcopy(earlier)
    modified[0]["condition_id"] = "indexed-v1"
    with pytest.raises(ValueError, match="condition"):
        api["scene_progress"](modified)
    cli = subprocess.check_output([sys.executable, "-I", "phase2/families.py", "--progress"])
    assert json.loads(cli) == report


def test_coverage_counts_unique_configurations_and_keeps_incomplete_attempts():
    trials = [dict(t) for t in data["trials"] if t["family"] == "photo"]
    assert len(trials) == 2
    coverage = api["coverage"](trials)
    assert len(coverage) == 1
    group = coverage[0]
    assert group["family"] == "photo" and group["model_id"] == "claude-sonnet-5"
    assert (group["requested"], group["observed"], group["completed"]) == (24, 0, 0)
    assert len(group["unmatched"]) == 2 and len(group["missing"]) == 24
    # Match the reported window exactly, without downsampling it to a smaller cap.
    for t in trials:
        t["complete"] = False
    trials.append(dict(trials[0], trial_id="repeat", complete=True))
    group = api["coverage"](trials, windows=[1000000])[0]
    assert (group["requested"], group["observed"], group["completed"]) == (8, 2, 1)
    assert len(group["missing"]) == 6 and len(group["unmatched"]) == 0
    assert sum(len(c["trials"]) for c in group["matches"]) == 3
    with pytest.raises(ValueError):
        api["coverage"](trials + [dict(trials[0])])
    with pytest.raises(ValueError):
        api["coverage"](trials, windows=[32768, 32768])


def test_coverage_never_guesses_an_unknown_context_or_credits_the_wrong_model():
    first = next(t for t in data["trials"] if t["family"] == "scene")
    rows = [
        dict(first, trial_id="x", harness_id="pi"),
        dict(first, trial_id="y", model_id="trial-b", harness_id="pi", max_context_tokens=32768),
    ]
    groups = {v["model_id"]: v for v in api["coverage"](rows)}
    assert groups[first["model_id"]]["observed"] == 0
    assert groups[first["model_id"]]["unmatched"] == ["x"]
    assert groups["trial-b"]["observed"] == 1
    assert api["coverage"](rows, families=["photo"]) == []
    assert all(t["family"] in api["FAMILIES"] for t in data["configuration_coverage"])


def test_rankings_only_describe_observed_settings():
    site = runpy.run_path("website/pages.py")
    report = dict(data, ratings=[])
    page = site["benchmarks"]["ranking_page"](report, site["page"])
    assert "No eligible preference votes yet." in page
    # Settings are (model, context window, harness, workflow) from recorded trials.
    for header in ("Model", "Context window", "Harness", "Workflow", "Trials"):
        assert f'<th scope="col">{header}</th>' in page
    assert "claude-sonnet-5" in page and "1,000,000 tokens" in page
    assert "gpt-6.3-astra" in page and "Unrecorded" in page
    assert "claude-code" in page and "codex" in page
    assert "Small object benchmark ·" in page
    # Placeholder Elo is labeled until votes are recorded; unrecorded models are not invented.
    assert "1,500 Elo <small>placeholder</small>" in page
    assert "qwen" not in page and "32k tokens" not in page
    assert 'data-setting="model-context-harness-workflow"' in page
    ratings, _ = api["rankings"](report["trials"], [vote(["A", "B"])])
    voted = site["benchmarks"]["ranking_page"](dict(report, ratings=ratings), site["page"])
    assert "No eligible preference votes yet." not in voted
    assert "Reviewed ratings" in voted


def test_gallery_uses_registered_worlds_and_orders_by_pass_fraction():
    site = runpy.run_path("website/benchmarks.py")
    records = site["showcase_records"]()
    scores = [r["verified"] / max(1, r["applicable"]) for r in records]
    assert len(records) > 6 and scores == sorted(scores, reverse=True)
    for record, score in zip(records, scores, strict=True):
        if record["render"] == "overview render":
            assert record["slot"] in api["SLOTS"]
            assert record["url"].endswith(f"#stage-{record['turn']}")
        assert f'data-score="{score}"' in site["showcase_card"](record)
    pages, _ = runpy.run_path("website/preview.py")["build"]()
    home = pages["index.html"].decode()
    panel = home.split('id="showcase">', 1)[1].split("</section>", 1)[0]
    assert panel.count("data-showcase-card") == 6
    assert "highest fraction" in panel and "excluded" in panel
    assert all(r["image"] in panel for r in records[:6])
    scene = pages["phase2/benchmarks/iterated-scene/index.html"].decode()
    assert "one project and one creator conversation" in scene
    assert "one model run that answers one prompt" not in scene


def test_supersample_pages_state_the_luminance_policies():
    site = runpy.run_path("website/pages.py")
    page = site["benchmarks"]["supersample_page"](None, site["page"])
    for text in (
        "A · RGB average in gamma scale",
        "B · RGB average in linear light",
        "C · Luminance average in linear light",
        "D · Luminance average in linear light",
        "E · Luminance average in gamma scale",
        "F · Luminance median in linear light",
        "0.2126 R + 0.7152 G + 0.0722 B",
        "pow(c, 2.2)",
        "sRGB transfer function",
        'data-supersample-policy-scene',
        'data-supersample-policy-image',
        'data-supersample-policy-view="luminance"',
        'data-supersample-policy-view="error"',
        "The recorded render is sampled at its full resolution (960×720 pixels for a 60×45 target, 16× linear)",
    ):
        assert text in page
    # The recorded render is 960×720, so no sentence may describe it as 1280×720.
    assert "1280×720 pixels for an 80×45 target, 16× linear" not in page
    showcase = site["benchmarks"]["showcase_page"](None, site["page"])
    for text in ("data-supersample-policy-image", "A RGB average in gamma scale", "F luminance median in linear light"):
        assert text in showcase
    script = Path("website/static/supersample.js").read_text()
    for text in ("Math.pow(c, 2.2)", "1.055", "0.2126", "0.7152", "0.0722", "blockLuma[127] + blockLuma[128]"):
        assert text in script
