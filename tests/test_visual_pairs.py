from copy import deepcopy

from matterbench.core import digest, read, write
from matterbench.visual_pairs import eligible, pairs, publish


def samples(tmp_path):
    task = read("tasks/signal.json")
    experiments = {"demo": {"tasks": {"signal": task}}}
    a = {
        "id": "record-a",
        "experiment": "demo",
        "kind": "model",
        "source": "world.json",
        "configuration": {
            "task": "signal",
            "model": "one",
            "workflow": "assembly",
            "agent": "source-agent-v1",
            "seconds": 500,
            "track": "controlled",
            "sample_seed": 12,
            "environment": "threejs",
            "task_sha256": digest(task),
            "run": "record-a",
            "documentation": "common",
        },
        "captures": ["overview", "ground"],
        "steps": [{"turn": 1}],
        "grade": {
            "execution": dict.fromkeys(("runtime", "render", "connection", "build"), True),
            "checks": [{"id": k, "status": "fail"} for k in ("walk", "spin", "switch")],
        },
    }
    b = deepcopy(a)
    b["id"] = "record-b"
    b["configuration"].update(run="record-b", model="two")
    for item in (a, b):
        for v in item["captures"]:
            write(tmp_path / "data" / item["id"] / (v + ".png"), (v + item["id"]).encode())
    return experiments, [a, b]


def test_pairs_do_not_select_on_winners_and_require_unique_views(tmp_path):
    exp, entries = samples(tmp_path)
    folder = tmp_path / "data"
    assert pairs(exp, entries, folder)[0]["contrast"] == "model"
    first = pairs(exp, entries, folder)
    entries[1]["grade"]["checks"][0]["status"] = "pass"
    assert pairs(exp, entries[::-1], folder) == first
    data = {"experiments": exp, "runs": entries}
    publish(tmp_path, data)
    assert read(tmp_path / "visual-pairs.json") == first == data["visual_pairs"]
    for v in entries[0]["captures"]:
        write(folder / "record-b" / (v + ".png"), (v + "record-a").encode())
    assert pairs(exp, entries, folder) == []


def test_unrendered_or_incomplete_views_are_ineligible(tmp_path):
    exp, entries = samples(tmp_path)
    task = exp["demo"]["tasks"]["signal"]
    good = entries[0]
    assert eligible(good, task)
    for k, v in (
        ("captures", ["overview"]),
        ("source", "world.json.txt"),
        ("steps", []),
        ("kind", "fixture"),
    ):
        assert not eligible({**good, k: v}, task)
    for name in good["grade"]["execution"]:
        bad = deepcopy(good)
        bad["grade"]["execution"][name] = None
        assert not eligible(bad, task)
    bad = deepcopy(good)
    bad["grade"]["checks"][0]["status"] = "review"
    assert not eligible(bad, task)


def test_matching_excludes_other_factors_and_requires_a_real_contrast(tmp_path):
    exp, entries = samples(tmp_path)
    folder = tmp_path / "data"
    a, b = entries
    for name, val in (
        ("workflow", "edits"),
        ("seconds", 501),
        ("sample_seed", 13),
        ("sdk", "different"),
        ("agent", "other"),
        ("documentation", "different"),
    ):
        bad = deepcopy(b)
        bad["configuration"][name] = val
        assert not pairs(exp, [a, bad], folder)
    b["configuration"]["model"] = "one"
    assert not pairs(exp, [a, b], folder)
    b["configuration"].update(documentation="new", documentation_variant="alternate", guide_key="v2")
    assert pairs(exp, entries, folder)[0]["contrast"] == "guide"
    exp["another"] = exp["demo"]
    b["experiment"] = "another"
    assert not pairs(exp, entries, folder)
