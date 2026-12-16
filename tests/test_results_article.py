from hashlib import sha256
import pytest

from matterbench import results_article as article
from matterbench.study import MODELS


def test_partial_results_remain_separate(tmp_path):
    assert article.inventory(tmp_path, {"field": {"sessions": []}}) is None


def study_set():
    return {
        "field": {"sessions": [{"id": "a"}, {"id": "b"}]},
        "axes": {"sessions": [{"run": "c"}]},
        "family": {"sessions": [{"id": "d"}]},
        "farm_pilot": {"sessions": [{"run": "e"}]},
        "starting_floor": {"cases": []},
        "railway_review": {"recorded": 3},
        "village_walking": [{"run": "a"}],
        "runs": [
            {
                "id": key,
                "kind": "model" if key != "g" else "fixture",
                "metrics": {"model_calls": i},
                "started": str(i),
            }
            for i, key in enumerate("abcdefg")
        ],
        "experiments": {"one": {}, "two": {}},
        "setup": {"version": "1"},
    }


def test_edition_calls_pilots_and_digest(tmp_path):
    data = study_set()
    manifest = b"abc  experiment.zip\n"
    (tmp_path / "SHA256SUMS").write_bytes(manifest)
    results = article.inventory(tmp_path, data)
    assert results == {
        "trials": 7,
        "models": 6,
        "controls": 1,
        "calls": 21,
        "experiments": 2,
        "version": "1",
        "latest_start_utc": "6",
        "pilots": 1,
        "archive_manifest_sha256": sha256(manifest).hexdigest(),
        "allocations": {"field": 2, "guide": 1, "family": 1, "farm": 1},
    }


@pytest.mark.parametrize("collision", ["a", "g", "z"])
def test_inventory_rejects_reuse_controls_and_missing(tmp_path, collision):
    data = study_set()
    data["axes"]["sessions"][0]["run"] = collision
    with pytest.raises(ValueError, match="separate model trials"):
        article.inventory(tmp_path, data)


def test_opening_example_checks_the_images_and_observations():
    case = {
        "workflow": "assembly",
        "model": "qwen3-4b",
        "seed": 716,
        "run": "model-716",
        "spawn": [0, 0, 5],
        "baseline": {"forward": [0, 0, 5]},
        "diagnostic": {"forward": [0, 0, 4]},
        "recorded": {"walk": "fail", "switch": "pass", "spin": "pass"},
        "replayed": {"walk": "pass", "switch": "pass", "spin": "pass"},
        "unchanged_views": ["ground"],
    }
    data = {"starting_floor": {"cases": [case]}}
    assert article.example(data) == "model-716"
    case["unchanged_views"].append("overview")
    with pytest.raises(ValueError, match="opening example"):
        article.example(data)
    case["unchanged_views"].pop()
    case["replayed"]["spin"] = "fail"
    with pytest.raises(ValueError, match="opening example"):
        article.example(data)


def test_identical_views_refer_only_to_newly_moving_players():
    def row(before, after, views, amended=True):
        return {
            "recorded": {"walk": before},
            "replayed": {"walk": after},
            "unchanged_views": views,
            "amended_sha256": "abc" if amended else None,
        }

    report = {
        "cases": [
            row("fail", "pass", ["ground"]),
            row("fail", "pass", ["overview"]),
            row("fail", "fail", ["ground"]),
            row("fail", "unobserved", []),
            row("pass", "pass", ["ground"], False),
        ],
        "groups": [{"changes": {"new": 1}}],
    }
    summary = article.floor_observations(report)
    assert "4 scenes" in summary and "pass in 2" in summary and "In 1 of those" in summary


def test_gain_denominator_includes_unknowns_and_existing_passes():
    field = {
        "evolving": {
            key: {
                "incoming": {
                    "new_pass": 1,
                    "still_failed": 2,
                    "already_passed": 4,
                    "lost": 2,
                    "manual": 3,
                    "inconclusive": 1,
                },
                "preservation": {"pass": 4, "fail": 1, "unobserved": 1},
            }
            for key in MODELS
        }
    }
    assert article.history_rows(field) == [
        (label, "1 / 10", 2, 4, 2, 1, "4 / 6") for label in MODELS.values()
    ]
    for row in field["evolving"].values():
        row["incoming"].update(new_pass=0, still_failed=0)
        row["preservation"] = {"pass": 0}
    assert article.history_rows(field)[0][1:] == ("0 / 7", 0, 4, 2, 1, "No prior passes")


def test_town_links_require_supporting_observations():
    def turn(status):
        return {
            "grade": {
                "execution": dict.fromkeys(("runtime", "render", "connection", "build"), True),
                "checks": [{"id": "npcs", "status": status}],
            }
        }

    case = {
        "configuration": {
            "task": "evolving",
            "variant": "field-v1",
            "model": "qwen3-4b",
            "sample_seed": 754,
        },
        "id": "a-town",
        "steps": [{}] * 4 + [turn(s) for s in ("fail", "pass", "pass", "fail", "review", "review")],
    }
    data = {"runs": [case]}
    assert "#history/a-town/6-npcs" in article.late_example(data)
    case["steps"][4] = turn("pass")
    assert not article.late_example(data)


def test_starter_counts_apply_the_review_without_altering_the_record():
    checks = {"descend": "pass", "board": "fail"}
    rows = [
        {"task": "railway", "id": "a", "render": True, "checks": checks},
        {"task": "lighthouse", "id": "b", "render": True, "checks": {"beam": "pass", "enter": "pass"}},
        {
            "task": "lighthouse",
            "id": "c",
            "render": None,
            "checks": {"beam": "unobserved", "enter": "unobserved"},
        },
        {"task": "village", "id": "d", "render": True, "checks": {"interiors": "pass"}},
    ]
    report = {
        "sessions": rows,
        "review": {"corrections": {"a": {"criterion": "descend", "reviewed": "fail"}}},
    }
    counts = article.starter_counts(report)
    assert counts["railway"] == {"n": 1, "rendered": 1, "any": 0, "all": 0}
    assert counts["lighthouse"] == {"n": 2, "rendered": 1, "any": 1, "all": 1}
    assert counts["village"]["any"] == counts["village"]["all"] == 1
    assert checks["descend"] == "pass"
