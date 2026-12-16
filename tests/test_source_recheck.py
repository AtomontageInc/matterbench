from copy import deepcopy
from pathlib import Path
import runpy

import pytest

from matterbench.core import read, write

syntax = runpy.run_path("scripts/check_syntax.py")


def test_every_practical_model_compared_to_csv():
    if not any(Path("examples").glob("exp-*.zip")):
        pytest.skip("This check uses the downloaded example archives")
    paths, wanted = syntax["release_sources"](Path("examples"))
    reports = read("docs/source-audits.json")
    assert set(p.stem for p in paths) == {r["experiment"] for r in reports}
    syntax["verify_rows"](wanted, reports)
    subset = deepcopy(reports)
    subset[0]["results"].pop()
    with pytest.raises(ValueError, match="Missing"):
        syntax["verify_rows"](wanted, subset)
    with pytest.raises(ValueError, match="repeated"):
        syntax["verify_rows"](wanted, reports + reports[:1])
    key = reports[0]["results"][0]["run"]
    wanted[key]["last_step_source_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="disagrees"):
        syntax["verify_rows"](wanted, reports)


def test_archive_list_and_trial_selection(tmp_path):
    experiment_id = "exp-0123456789ab-001"
    headers = "track,kind,experiment,run\n"
    row = f"practical,model,{experiment_id},{experiment_id}-t0001\n"
    write(tmp_path / "trials.csv", headers + row)
    write(tmp_path / "SHA256SUMS", "0" * 64 + f"  {experiment_id}.zip\n")
    write(tmp_path / (experiment_id + ".zip"), b"wrong")
    with pytest.raises(ValueError, match="changed archive"):
        syntax["release_sources"](tmp_path)
    write(tmp_path / "trials.csv", headers + row + row)
    with pytest.raises(ValueError, match="Malformed"):
        syntax["release_sources"](tmp_path)
    write(tmp_path / "trials.csv", headers + row.replace("model", "fixture"))
    with pytest.raises(ValueError, match="No practical"):
        syntax["release_sources"](tmp_path)
    write(tmp_path / "SHA256SUMS", "0" * 64 + f"  ../{experiment_id}.zip\n")
    with pytest.raises(ValueError, match="checksum"):
        syntax["release_sources"](tmp_path)
