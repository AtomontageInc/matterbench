from copy import deepcopy
from pathlib import Path
import pytest
from matterbench import offline, runner
from matterbench.browser import inspect
from matterbench.cli import historical_parser as parser
from matterbench.core import digest, encode, lines, read, write
from matterbench.edits import apply_edits
from matterbench.plan import allocate, plan

FLOOR = ["floor", 0, 0, 0, 10, 14, "moss"]
BEAM = ["beam", 0, 4, 0, 4]


def test_batch_preserves_or_rejects_complete_changes():
    base = apply_edits(None, encode([FLOOR, BEAM]))
    before = deepcopy(base)
    revised = apply_edits(base, encode([["remove", 1], ["spawn", 0, 0, 1], ["npc", 2, 0, 1]]))
    assert base == before and revised["parts"][0] == base["parts"][0]
    assert [p[-1] for p in revised["parts"]] == ["floor", "npc"]
    with pytest.raises(ValueError, match="absent"):
        apply_edits(base, encode([["remove", 1], ["remove", 1]]))
    assert base == before


@pytest.mark.parametrize(
    "bad",
    [
        [],
        [["spawn", 0, 0, 0]],
        [FLOOR] * 13,
        [["enable", "build_error"], FLOOR],
        [["floor", 0, 0, 0, -1, 1, "moss"]],
        [["lamp", float("inf"), 1, 0]],
        [["remove", True]],
        [["grade", 0, 0, 0]],
        {"parts": []},
    ],
)
def test_bad_commands(bad):
    import json

    with pytest.raises(ValueError):
        apply_edits(None, json.dumps(bad))


def test_edit_kit_does_not_supply_signal_by_default():
    base = apply_edits(None, encode([["spawn", 0, 0, 5], FLOOR]))
    assert len(base["parts"]) == 1 and not base["features"]


@pytest.mark.archived_renderer
def test_archived_edit_kit_signal_playback(checkout):
    base = apply_edits(None, encode([["spawn", 0, 0, 5], FLOOR]))
    world = apply_edits(base, encode([BEAM, ["enable", "toggle"]]))
    result = inspect(world, checkout / "evidence", "signal", 1)
    assert result["runtime"] and all(p["status"] == "pass" for p in result["probes"].values())


def test_independent_guides(checkout):
    p = plan(
        parser().parse_args(
            ["run", "--task", "signal", "--model", "qwen-local", "--workflows", "structured,edits"]
        )
    )
    assert len(p["instructions"]) == 2 and len({j["documentation"] for j in p["jobs"]}) == 2
    assert len({j["grammar_sha256"] for j in p["jobs"]}) == 2
    for j in p["jobs"]:
        text = runner.inputs(p, j)[1]
        assert digest(text) == j["documentation"]
        assert ("edit_scene" in j["toolset"]) == ("persistent 3D scene" in text)
    with pytest.raises(ValueError):
        plan(parser().parse_args(["run", "--task", "signal", "--workflow", "edits"]))


def test_edit_agent_failure_stays_visible_and_does_not_replace_project(checkout, monkeypatch):
    def generate(c, system, prompt, turn, revision, clock, path):
        assert revision == 1
        if turn == 3:
            assert "batch rejected" in prompt and "#83a551" in prompt
        commands = [FLOOR] if turn == 1 else [["remove", 90]] if turn == 2 else [["lamp", turn, 1, 1]]
        response = encode(commands)
        write(path / "response.txt", response)
        return response

    def render(raw, c, step, folder, clock, vm):
        if "rejected_edits" in raw:
            raise runner.Halt("build_error", "rejected")
        return dict(build=True, render=True, runtime=True, connection=True, errors=[], probes={})

    monkeypatch.setattr(offline, "infer", generate)
    monkeypatch.setattr(runner, "assess", render)
    p = plan(
        parser().parse_args(["run", "--task", "evolving", "--model", "qwen-local", "--workflow", "edits"])
    )
    root = allocate(p)
    (r,) = runner.execute(root)
    assert r["steps"][1]["grade"]["status"] == "build_error"
    assert len(r["steps"]) == 10 and r["metrics"]["attempts"] == 10
    assert not r["metrics"]["retries"] and r["metrics"]["failed_tool_calls"] >= 1
    assert len(read(root / r["id"] / "source/world.json")["parts"]) == 9
    for step in r["steps"]:
        path = root / r["id"] / step["artifact"]
        for future in read("tasks/evolving.json")["turns"][step["turn"] :]:
            assert future["prompt"] not in (path / "input.md").read_text()
        edit = lines(path / "tools.jsonl")[0]
        if step["turn"] == 2:
            assert edit["before"] == edit["after"] and edit["status"] == "build_error"
        else:
            assert edit["after"] == step["source_sha256"]
    assert not Path("private").exists()


def test_documentation_is_one_matched_change(checkout):
    import json
    from matterbench.adapters import GUIDES

    args = parser().parse_args(
        [
            "compare",
            "--environment",
            "threejs",
            "--task",
            "signal",
            "--model",
            "qwen-local",
            "--workflow",
            "edits",
            "--documentation",
            "base,no-example",
            "--trials",
            "3",
            "--seed",
            "191",
        ]
    )
    p = plan(args)
    assert "--documentation base,no-example" in p["command"]
    assert len(p["jobs"]) == 6 and len(p["instructions"]) == 2
    patch = json.loads((GUIDES / "variants.json").read_text())["no-example"]
    for seed in range(191, 194):
        a, b = sorted(
            (j for j in p["jobs"] if j["sample_seed"] == seed), key=lambda j: j["documentation_variant"]
        )
        assert set(k for k in a if b[k] != a[k]) == {"documentation_variant", "documentation", "guide_key"}
        assert runner.inputs(p, a)[1].replace(patch["find"], patch["replacement"]) == runner.inputs(p, b)[1]
    args.workflow = "structured"
    with pytest.raises(ValueError, match="incompatible documentation"):
        plan(args)
    args.documentation = "missing"
    with pytest.raises(ValueError, match="incompatible documentation"):
        plan(args)


def test_ninth_beam_refuses_the_whole_transaction(checkout):
    from matterbench.plan import technical_guide

    state = apply_edits(None, encode([FLOOR] + [BEAM] * 8))
    before = deepcopy(state)
    with pytest.raises(ValueError, match="Too many dynamic lights"):
        apply_edits(state, encode([["remove", 0], BEAM]))
    assert state == before
    _, text = technical_guide("threejs", "controlled", "edits", "limits")
    assert "eight beams" in text
    _, base = technical_guide("threejs", "controlled", "edits", "base")
    assert "eight beams" not in base


def test_paired_model_pilot_keeps_all_other_factors_fixed(checkout):
    args = parser().parse_args(
        "compare --task signal --environment threejs --models qwen-local,qwen-1.5b --workflow edits --documentation no-example --trials 3 --seed 301 --max-time 120".split()
    )
    p = plan(args)
    assert len(p["jobs"]) == 6 and len(p["instructions"]) == 1
    for seed in range(301, 304):
        a, b = (j for j in p["jobs"] if j["sample_seed"] == seed)
        assert {k for k in a if b[k] != a[k]} == {"model", "model_config"}
        assert {k for k in a["model_config"] if b["model_config"][k] != a["model_config"][k]} == {
            "model",
            "sha256",
        }
        assert runner.inputs(p, a) == runner.inputs(p, b)
        for job in [a, b]:
            assert offline.pinned(job["model"], job["model_config"])
    config = read("models.json")
    config["qwen-1.5b"]["sha256"] = config["qwen-local"]["sha256"]
    write("models.json", config)
    with pytest.raises(ValueError, match="pinned local"):
        plan(args)


@pytest.mark.parametrize("alias", ["qwen-local", "qwen-1.5b"])
def test_verify_weights_before_generation(alias, checkout):
    from matterbench.budget import Halt

    c = {"model": alias, "model_config": read("models.json")[alias]}
    with pytest.raises(Halt, match=f"fetch_model.py {alias}"):
        offline.checked_weights(c)
    Path(".cache").mkdir()
    (Path(".cache") / offline.WEIGHTS[alias]["filename"]).write_bytes(b"partial")
    with pytest.raises(Halt, match="SHA-256 mismatch"):
        offline.checked_weights(c)
    c["model_config"]["temperature"] = 0.5
    with pytest.raises(Halt, match="Unexpected model configuration"):
        offline.checked_weights(c)
