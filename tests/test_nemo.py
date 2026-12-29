import csv
import json

import pytest

from matterbench import model_trials as models


def original():
    trials = json.loads((models.DEFAULT / "models.json").read_bytes())["trials"]
    return {r["id"]: r for r in trials}


def report():
    return json.loads((models.DEFAULT / "nemo.json").read_bytes())


def test_team_model_identity_and_no_submission():
    items = models.validate_nemo(models.DEFAULT, report(), original(), media=True)
    for task in ("lighthouse", "village", "knocker"):
        row = items["nemo-" + task]
        assert row["model"] == "NemoChonk-Nano"
        assert row["status"] == "no_build" and not row["timeout"]
        assert not row["source_sha256"] and not row["play"] and not row.get("trace")
        assert sum(row["tools"].values()) == 160
        assert not {"checks", "score", "visits"}.intersection(row)
        if task != "knocker":
            assert row["inventory"]["nonempty"] == 3 and row["new_volumes"] == 0


def test_repeated_requests_and_retained_results():
    rows = report()["trials"]
    counts = {row["task"]: models.check_action_log(models.DEFAULT, row) for row in rows}
    for task, repeated, removed, reads in (
        ("lighthouse", 114, 113, 42),
        ("village", 118, 114, 44),
        ("knocker", 76, 76, 51),
    ):
        assert counts[task]["repeated"] == repeated
        assert counts[task]["previous_result_removed"] == removed
        assert counts[task]["removed_by_action"]["read_file"] == reads


@pytest.mark.parametrize(
    "field,invalid",
    [
        ("model", "Mistral-5-Nano"),
        ("unique_requests", 160),
        ("timeout", True),
        ("score", 0),
        ("source_sha256", "0" * 64),
        ("output_tokens", 0),
        ("status", "built"),
        ("starter_files", 1),
    ],
)
def test_no_alias_or_credit_without_a_submission(field, invalid):
    doc = report()
    doc["trials"][0][field] = invalid
    with pytest.raises(ValueError):
        models.validate_nemo(models.DEFAULT, doc, original())


def test_action_history_preserves_original_calls(tmp_path):
    row = report()["trials"][0]
    name = row["id"] + "-actions.csv"
    with (models.DEFAULT / name).open() as stream:
        rows = list(csv.DictReader(stream))
    for label, replacement in (("action", "write_file"), ("first", "2"), ("history_groups", "1")):
        with (tmp_path / name).open("w") as stream:
            writer = csv.DictWriter(stream, fieldnames=models.ACTION_COLUMNS)
            writer.writeheader()
            writer.writerows([{**rows[0], label: replacement}, *rows[1:]])
        row["action_sha256"] = models.digest((tmp_path / name).read_bytes())
        with pytest.raises(ValueError):
            models.check_action_log(tmp_path, row)


def test_context_report_reuses_the_original_attempts():
    for row in report()["trials"]:
        data = (models.DEFAULT / (row["id"] + "-actions.csv")).read_bytes()
        stats = models.context_stats(data, row["task"], 24576)
        old = models.check_action_log(models.DEFAULT, row)
        assert stats["repeated"] == old["repeated"]
        assert stats["removed"] == old["previous_result_removed"]
        assert stats["median_history"] == (8 if row["task"] == "knocker" else 3)
        assert stats["writes"] == 0
        assert stats["responses"] == 160
        assert stats["errors"] == row["tool_errors"]


def test_context_report_distinguishes_tool_errors_from_model_cutoffs():
    header = ",".join([*models.ACTION_COLUMNS, "estimate", "clipped"])
    data = "\n".join(
        [
            header,
            "1,read_file,1,1,0,5000,68,1,4900,1",
            "2,read_file,1,1,1,8100,60,2,8100,0",
            "3,response_limit,0,3,2,14000,6144,33,13900,0",
            "4,write_file,0,4,3,14800,96,34,15000,0",
            "5,write_file,1,5,4,14950,120,36,15000,0",
            "6,finish,1,6,5,15800,200,40,15800,0",
        ]
    )
    stats = models.context_stats(data.encode(), "knocker", 131072)
    assert stats["responses"] == 6 and stats["tools"] == 4 and stats["writes"] == 1
    assert stats["cutoffs"] == stats["errors"] == stats["clipped"] == 1
    assert stats["repeated"] == 1 and stats["removed"] == 0
    assert stats["median_history"] == 2.5 and stats["peak_input"] == 15800
    for old, new in [
        ("5,write_file,1", "5,run_lua,1"),
        ("3,response_limit,0", "3,finish,1"),
        ("2,read_file,1,1,1", "2,read_file,1,1,2"),
        ("14000,6144", "14000,6145"),
        ("2,8100,0", "2,124785,0"),
        ("5,write_file,1,5", "5,write_file,1,3"),
    ]:
        with pytest.raises(ValueError):
            models.context_stats(data.replace(old, new).encode(), "knocker", 131072)
