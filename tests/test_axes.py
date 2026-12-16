from collections import Counter
import runpy

from matterbench.core import read
from matterbench.plan import technical_guide


def test_axes_change_is_exactly_one_insertion():
    v = read("matterbench/guides/variants.json")["axes"]
    extra = v["replacement"].removeprefix(v["find"])
    assert v["replacement"].startswith(v["find"])
    assert not any(c.isdigit() for c in extra)
    assert "[" not in extra and "signal" not in extra and "village" not in extra
    _, a = technical_guide("threejs", "controlled", "assembly", "base")
    _, b = technical_guide("threejs", "controlled", "assembly", "axes")
    assert a != b and b.replace(extra, "") == a


def test_axes_plan_is_balanced_and_changes_only_the_documentation():
    script = runpy.run_path("scripts/axes_pilot.py")
    specs = list(script["designs"]())
    old = read("docs/axes-plan.json")
    observed = Counter()
    for spec, archived in zip(specs, old, strict=True):
        assert script["summary"](spec)["order"] == archived["order"]
        assert spec["command"] == archived["command"]
        assert len(spec["jobs"]) == 10
        jobs = spec["jobs"]
        for job in jobs:
            assert job["model"] == "qwen3-4b" and job["model_config"]["max_output"] == 1400
            assert job["workflow"] == "assembly" and job["seconds"] == 600
            assert job["variant"] == "axes-v1" and job["agent"] == "source-agent-v1"
            observed[job["task"], job["sample_seed"], job["documentation_variant"]] += 1
            pair = [r for r in jobs if r["sample_seed"] == job["sample_seed"]]
            assert len(pair) == 2
            assert {k for k in job if pair[0][k] != pair[1][k]} == {
                "guide_key",
                "documentation",
                "documentation_variant",
            }
    planned = Counter(
        (task, seed, guide)
        for task, start in (("signal", 831), ("village", 851))
        for seed in range(start, start + 10)
        for guide in ("base", "axes")
    )
    assert observed == planned


def test_floor_support_accepts_footprint_edges_and_respects_height_and_roles():
    from matterbench.axes import floor_support

    def floor(x=1, y=-0.25, z=2, role="floor"):
        return ["box", x, y, z, 2, 0.5, 4, 0, 0, 0, "red", role]

    def measured(*parts):
        return floor_support({"spawn": [0, 0, 0], "parts": parts})

    assert measured(floor()) == {"support": "pass", "foot_y": 0, "nearest_top_y": 0, "covering_floors": 1}
    assert measured(floor(x=1.00001), floor(z=-2.00001), floor(role="wall"))["nearest_top_y"] is None
    assert measured(floor(y=-0.201))["support"] == "pass"
    assert measured(floor(y=-0.301))["support"] == "fail"
    assert measured(floor(y=3), floor())["nearest_top_y"] == 0
    assert measured(floor(y=4))["support"] == "fail"
    assert measured()["support"] == "fail"


def axes_row(seed, guide):
    return {
        "id": f"test-{guide}-{seed}",
        "configuration": {
            "model": "qwen3-4b",
            "workflow": "assembly",
            "task": "signal",
            "environment": "threejs",
            "sample_seed": seed,
            "documentation_variant": guide,
            "guide_key": "guide",
        },
        "status": "interrupted",
        "steps": [],
        "metrics": {"wall_seconds": 1.5, "input_tokens": None, "output_tokens": None, "model_calls": 0},
    }


def test_balanced_pairs_include_every_missed_attempt(tmp_path):
    import pytest
    from matterbench import axes
    from matterbench.core import catalog

    seeds = axes.TASKS["signal"]
    tasks = catalog()
    rs = [axes.observation(axes_row(i, g), {}, tasks, tmp_path) for g in axes.GUIDES for i in seeds]
    d = axes.compare(rs, seeds)
    assert d["base"]["wilson95"] == [0, 0.2775]
    assert d["axes"]["n"] == d["joint"]["neither"] == len(seeds)
    assert d["base"]["support"]["unobserved"] == 10
    assert d["axes"]["input_tokens"] is None
    for i in [0, 1, 10, 12, 13]:
        rs[i].update(support="pass", sha256="same", input_tokens=1024)
    d = axes.compare(rs[::-1], seeds)
    assert d["joint"] == {"both": 1, "base_only": 1, "axes_only": 2, "neither": 6}
    assert d["difference_pp"] == 10
    assert d["base"]["distinct_sources"] == 1
    assert d["base"]["measured_inputs"] == 2 and d["base"]["input_tokens"] == 2048
    assert d["axes"]["support"] == {"pass": 3, "fail": 0, "unobserved": 7}
    axes.save_report({"tasks": {"signal": d}, "sessions": rs}, tmp_path)
    assert len((tmp_path / "sessions.csv").read_text().splitlines()) == 21
    assert len((tmp_path / "pairs.csv").read_text().splitlines()) == 11
    with pytest.raises(ValueError, match="assignment"):
        axes.compare(rs[:-1], seeds)
    with pytest.raises(ValueError, match="assignment"):
        axes.compare(rs + [rs[0]], seeds)
    rs[0].update(turns=1, input_sha256="changed")
    rs[10].update(turns=1, input_sha256="original")
    with pytest.raises(ValueError, match="Unmatched"):
        axes.compare(rs, seeds)


def test_world_and_request_are_bound_to_the_recorded_attempt(tmp_path):
    import pytest
    from matterbench import axes
    from matterbench.core import catalog, digest, write

    tasks = catalog()
    meta = {"tasks": tasks, "routes": {"signal": []}, "instructions": {"guide": "System instructions."}}
    r = axes_row(831, "base")
    folder = tmp_path / r["id"] / "steps/01/attempt-1"
    body = axes.study.batch_request(meta, r["configuration"])
    call = {
        "event": "request",
        "seed": 831,
        "prompt": f"<|im_start|>system\nSystem instructions.<|im_end|>\n<|im_start|>user\n{body}<|im_end|>\n<|im_start|>assistant\n",
    }
    write(folder / "calls.json", [call])
    write(folder / "input.txt", body)
    write(folder / "world.json", {"spawn": [0, 0, 0], "parts": []})
    grade = {
        "execution": dict.fromkeys(("runtime", "render", "connection", "build"), True),
        "checks": [{"id": k, "status": "fail"} for k in ("walk", "spin", "switch")],
    }
    r["steps"] = [
        {
            "turn": 1,
            "grade": grade,
            "attempts": 1,
            "artifact": "steps/01/attempt-1",
            "source_sha256": digest((folder / "world.json").read_bytes()),
        }
    ]
    assert axes.observation(r, meta, tasks, tmp_path)["support"] == "fail"
    write(folder / "world.json", {})
    with pytest.raises(ValueError, match="snapshot"):
        axes.observation(r, meta, tasks, tmp_path)
    grade["execution"]["render"] = False
    assert axes.observation(r, meta, tasks, tmp_path)["support"] == "unobserved"
    write(folder / "calls.json", [dict(call, seed=832)])
    with pytest.raises(ValueError, match="recorded request"):
        axes.observation(r, meta, tasks, tmp_path)
    write(folder / "calls.json", [call])
    write(folder / "input.txt", body + " Added hint.")
    with pytest.raises(ValueError, match="recorded request"):
        axes.observation(r, meta, tasks, tmp_path)
