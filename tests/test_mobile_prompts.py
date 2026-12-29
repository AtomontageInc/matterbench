"""Every new creative request must include the same mobile contract."""

from matterbench.core import archive_catalog, catalog, digest, read, suite
from matterbench.plan import plan
from matterbench.cli import historical_parser as parser


def test_mobile_wording_matches_all_turns_and_planned_inputs():
    tasks = catalog()
    original = archive_catalog()
    contract, medium = tasks["signal"]["turns"][0]["prompt"].split("\n\n")[-2:]
    assert "native medium" in medium and "editable" in medium
    for part in (
        "phone in portrait and landscape",
        "on-screen stick",
        "drag to look around at the same time",
        "every player action",
        "reset and an overview",
        "without a keyboard, mouse or pointer lock",
    ):
        assert part in contract
    for name, task in tasks.items():
        spec = plan(parser().parse_args(["run", "--dry-run", "--task", name]))
        assert spec["tasks"][name] == task
        assert spec["jobs"][0]["task_sha256"] == digest(task)
        for turn in task["turns"]:
            assert turn["prompt"].endswith(contract + "\n\n" + medium)
        if name in original:
            assert task["version"] != original[name]["version"]
            for old, new in zip(original[name]["turns"], task["turns"], strict=True):
                assert new["prompt"] == old["prompt"] + "\n\n" + contract + "\n\n" + medium
                assert new["requirements"] == old["requirements"]
    for s in ("starter", "farm", "smoke"):
        for name, version in suite(s)["tasks"].items():
            assert tasks[name]["version"] == version


def test_frontier_requests_include_the_phone_brief_before_any_platform_guide():
    frozen = read("phase2/registration-voxel/protocol.json")
    for name, task in frozen["tasks"].items():
        turns = catalog()[name]["turns"]
        for turn, request in zip(turns, task["requests"], strict=True):
            assert request["brief"].startswith(turn["prompt"] + "\n\n")
            assert 'device="portrait"' in request["brief"]
            assert 'op="swipe"' in request["brief"]


def test_allocation_includes_the_medium_rules_on_each_platform():
    spec = plan(
        parser().parse_args(
            [
                "run",
                "--dry-run",
                "--task",
                "evolving",
                "--environment",
                "virtualmatter,threejs",
                "--track",
                "practical",
            ]
        )
    )
    vm = spec["instructions"]["virtualmatter"]
    web = spec["instructions"]["threejs"]
    for part in ("native voxels", "server-side Vox", "VoxelData", "Never substitute Mesh", "moving parts"):
        assert part in vm
    assert "editable Three.js geometry" in web
    assert "VoxelData" not in web


def test_registration_includes_both_environment_rules_in_each_launch():
    from pathlib import Path
    import subprocess
    import sys

    folder = Path("phase2/registration-voxel")
    # Use a clean interpreter to avoid importing another registration named brief.
    subprocess.run(
        [
            sys.executable,
            "-I",
            "-c",
            """import hashlib, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path.cwd()))
import brief, medium
plan = json.loads(pathlib.Path("protocol.json").read_text())
for name, task in plan["tasks"].items():
    for row in task["requests"]:
        request = brief.request(name, row["number"])
        assert hashlib.sha256(request.encode()).hexdigest() == row["brief_sha256"]
        assert medium.COMMON in request and brief.MOBILE in request
        for arm in ("VM", "THREE"):
            rule = getattr(medium, arm)
            assert getattr(brief, arm).startswith(rule)
            assert "every request" in rule and "physical" in rule
            assert ("native Vox API" in rule) == (arm == "VM")
""",
        ],
        cwd=folder,
        check=True,
    )
