"""Every new creative request must include the same mobile contract."""

from matterbench.core import archive_catalog, catalog, digest, read, suite
from matterbench.plan import plan
from matterbench.cli import parser


def test_mobile_wording_matches_all_turns_and_planned_inputs():
    tasks = catalog()
    original = archive_catalog()
    contract = tasks["signal"]["turns"][0]["prompt"].split("\n\n")[-1]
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
            assert turn["prompt"].endswith(contract)
        if name in original:
            assert task["version"] != original[name]["version"]
            for old, new in zip(original[name]["turns"], task["turns"], strict=True):
                assert new["prompt"] == old["prompt"] + "\n\n" + contract
                assert new["requirements"] == old["requirements"]
    for s in ("starter", "farm", "smoke"):
        for name, version in suite(s)["tasks"].items():
            assert tasks[name]["version"] == version


def test_frontier_requests_include_the_phone_brief_before_any_platform_guide():
    frozen = read("phase2/registration-mobile/protocol.json")
    for name, task in frozen["tasks"].items():
        turns = catalog()[name]["turns"]
        for turn, request in zip(turns, task["requests"], strict=True):
            assert request["brief"].startswith(turn["prompt"] + "\n\n")
            assert 'device="portrait"' in request["brief"]
            assert 'op="swipe"' in request["brief"]
