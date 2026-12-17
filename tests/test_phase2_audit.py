"""Audit the recorded data and reject edits before recomputing a comparison."""

from pathlib import Path
import runpy
import shutil

import pytest

api = runpy.run_path("phase2/audit_results.py")


def test_original_town_registration_stops_at_four():
    root = Path("phase2")
    plan = api["read"](root / "registration/protocol.json")
    rows = api["verify_pair"](root / "results", plan, "e01")
    assert len(rows) == 8
    assert all(r["review"]["counts"]["verified"] == 7 for r in rows[-2:])
    with pytest.raises(ValueError):
        api["verify_pair"](root / "results", api["read"](root / "registration-mobile/protocol.json"), "e01")


def test_downloaded_checksums_are_required(tmp_path):
    original = Path("phase2/results/e01/04/vm")
    case = tmp_path / "test"
    shutil.copytree(original, case)
    with pytest.raises(ValueError, match="Incomplete evidence"):
        api["manifest"](case, full=True)
    (case / "activity.csv").write_bytes(b"edited")
    with pytest.raises(ValueError, match="Digest mismatch"):
        api["manifest"](case, full=False)


def test_published_record_path_limits():
    for value in ("../outside", "/absolute", "xx\\zz", ".git/config", "https://example.org/a", "a//b"):
        with pytest.raises(ValueError, match="Unexpected path"):
            api["member"](value)


def test_retired_phone_pair_and_hosted_construction_records():
    root = Path("phase2")
    plan = api["read"](root / "registration-mobile/protocol.json")
    records = api["verify_pair"](root / "results", plan, "e02")
    assert len(records) == 8
    for row in records:
        checks = row["review"]["requirements"]
        assert "touch" in checks and "medium" not in checks
    with pytest.raises(ValueError):
        api["verify_pair"](root / "results", api["read"](root / "registration-voxel/protocol.json"), "e02")
    runpy.run_path("phase2/check_construction.py")["controls"]()
