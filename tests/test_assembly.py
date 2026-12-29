"""The supplied kit must have a measurable floor and an attainable ceiling."""

from copy import deepcopy
from pathlib import Path
import pytest
from matterbench import offline, runner
from matterbench.assembly import assemble, tool_digest
from matterbench.browser import inspect
from matterbench.cli import historical_parser as parser
from matterbench.core import digest, encode, read, write
from matterbench.plan import allocate, plan

BASE = [["spawn", 0, 0, 3], ["bank", 0, 0, 0, 16, 12, "sand"]]


def test_atomic_kit_and_camera():
    source, scene = assemble(
        None,
        encode(
            BASE
            + [
                ["cabin", 2, 0, -1, "blue"],
                ["pine", 4, 0, 3, 2],
                ["skiff", 0, -0.7, 8, "teal"],
                ["goal", "Find the path!"],
                ["interior", 2, 1.3, -1, 2, 1.3, 1],
                ["stairs", 0, 0, 0, "W", 12, -0.25, 1.25, "slate"],
            ]
        ),
    )
    assert scene["views"]["interior"][0] == 2 and scene["goal"] == "Find the path!"
    assert len(scene["parts"]) > 40 and scene["parts"][-1][2] == -3.125
    saved = deepcopy(source)
    with pytest.raises(ValueError):
        assemble(source, encode([["remove", 0], ["remove", 99]]))
    assert saved == source
    result, changed = assemble(source, encode([["remove", 2], ["enable", "night"]]))
    assert len(source) == len(result) and "night" in changed["features"]
    assert not any(p[-1] == "wall" for p in changed["parts"]) and any(
        p[-1] == "wall" for p in scene["parts"]
    )


@pytest.mark.parametrize(
    "cmd",
    [
        ["bogus", 1, 2, 3],
        ["goal", "<script>"],
        ["stairs", 0, 0, 0, "W", 25, 0.2, 1, "amber"],
        ["stairs", 0, 0, 0, "E", 4, 0.3, 1, "red"],
        ["stairs", 0, 0, 0, "S", 4, -0.7, 1, "red"],
        ["enable", "always_win"],
        ["pine", 0, 0, 0, -1],
        ["bank", 0, 0, 0, 0, 0, "blue"],
        ["interior", 0, 0, 2, 2, 4, 5000],
        ["cabin", 1, 2, 3, "puce"],
    ],
)
def test_bad_commands(cmd):
    with pytest.raises((ValueError, TypeError)):
        assemble(None, encode(BASE + [cmd]))


def test_boundaries_and_no_unrequested_geometry():
    with pytest.raises(ValueError):
        assemble(None, encode([["spawn", 0, 0, 0]]))
    with pytest.raises(ValueError):
        assemble(None, encode([["gold", 0, 0, 3]] * 41))
    with pytest.raises(ValueError):
        assemble(None, encode([["beam", 0, 4, 1, 3]] * 9))
    _, w = assemble(None, encode([["pine", 0, 0, 0, 2]]))
    assert w["features"] == [] and {p[-1] for p in w["parts"]} == {"decor"}


@pytest.mark.parametrize(
    "task,cmds,expected",
    [
        ("signal", [["post", 0, 0, 0, 1, 4, 1, "red"]], set()),
        ("signal", BASE + [["beam", 0, 4, 0, 4], ["enable", "toggle"]], {"walk", "spin", "switch"}),
        ("village", BASE + [["cabin", x, 0, 0, c] for x, c in [(-4, "teal"), (4, "red")]], {"interiors"}),
        (
            "treasure",
            BASE
            + [["enable", "cooperative"], ["pad", -2, 0, 3], ["pad", 2, 0, 3]]
            + [["gold", x, 0, z] for x in (-2, 2) for z in range(-2, 3)],
            {"join", "puzzle", "collect", "counter", "win", "reset"},
        ),
    ],
)
@pytest.mark.archived_renderer
def test_controlled_kit_browser(checkout, task, cmds, expected):
    _, scene = assemble(None, encode(cmds))
    observation = inspect(scene, checkout / "evidence", task, 1)
    assert observation["runtime"] and observation["render"]
    assert {k for k, v in observation["probes"].items() if v["status"] == "pass"} == expected, observation[
        "probes"
    ]


def test_kit_plan_and_compact_history(checkout, monkeypatch):
    cfg = parser().parse_args(
        ["run", "--task", "evolving", "--model", "qwen3-4b", "--workflow", "assembly"]
    )
    p = plan(cfg)
    j = p["jobs"][0]
    assert j["toolkit_sha256"] == tool_digest("assembly") != tool_digest("edits")
    assert j["documentation"] == digest(p["instructions"]["threejs/assembly"])
    history = []

    def infer(c, system, prompt, turn, revision, clock, path):
        history.append(prompt)
        answer = encode(BASE if turn == 1 else [["remove", 78]] if turn == 2 else [["lamp", turn, 1, 1]])
        write(path / "response.txt", answer)
        return answer

    def assess(raw, c, step, folder, clock, vm):
        if "rejected_edits" in raw:
            raise runner.Halt("build_error", "rejected")
        return dict(build=True, render=True, runtime=True, connection=True, errors=[], probes={})

    monkeypatch.setattr(offline, "infer", infer)
    monkeypatch.setattr(runner, "assess", assess)
    root = allocate(p)
    (r,) = runner.execute(root)
    assert len(history) == 10 and all("hatch" not in msg for msg in history[:2])
    assert encode(BASE) in history[2] and "Previous batch rejected" in history[2]
    assert r["steps"][1]["grade"]["status"] == "build_error"
    assert len(read(root / r["id"] / "source/world.json")["parts"]) == 14
    assert (Path(root) / r["id"] / "steps/03/attempt-1/input.md").exists()
