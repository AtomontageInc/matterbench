from pathlib import Path
from zipfile import ZipFile

import pytest

from matterbench import snapshot
from matterbench.core import digest


def test_release_does_not_package_private_logs_or_unreviewed_experiments(tmp_path, monkeypatch):
    present = {
        "HEAD": {"matterbench", "STATUS.md", "examples", "IMPLEMENTATION_LOG.md", "private", "runs"},
        "HEAD:examples": {"trials.csv", "exp-abc.zip", "scratch"},
    }
    observed = {}
    monkeypatch.setattr(snapshot, "tracked", present.__getitem__)
    monkeypatch.setattr(snapshot, "archive", lambda path, ref, paths: observed.update({path: paths}))
    snapshot.current(tmp_path, ("trials.csv", "edits.csv"))
    assert observed == {tmp_path / "repository.zip": {"matterbench", "examples/trials.csv"}}
    assert "private" not in snapshot.PUBLIC_SOURCE and ".git" not in snapshot.BUILD


def test_historical_package_digest_includes_all_viewer_assets(tmp_path):
    with ZipFile(tmp_path / "package.zip", "w") as archive:
        archive.writestr("matterbench/core.py", b"a")
        archive.writestr("matterbench/web/style.css", b"b")
        archive.writestr("README.md", b"c")
        assert snapshot.runner_digest(archive) == digest(
            {"core.py": digest(b"a"), "web/style.css": digest(b"b")}
        )


def test_original_packages_work_without_development_history(tmp_path, monkeypatch):
    def reject_git(*_args, **_kwargs):
        raise AssertionError("A fresh copy must work without Git history")

    monkeypatch.setattr(snapshot.subprocess, "run", reject_git)
    packages = snapshot.runners(tmp_path)
    assert set(packages) == set(snapshot.RUNNERS)
    for key in packages:
        bundle = key + "-runner.zip"
        assert (tmp_path / bundle).read_bytes() == (Path("runners") / bundle).read_bytes()


def test_refuse_modified_runner_package(tmp_path):
    (tmp_path / "field-runner.zip").write_bytes(b"changed")
    output = tmp_path / "out.zip"
    with pytest.raises(ValueError, match="package mismatch"):
        snapshot.copy_runner("field", output, tmp_path)
    assert not output.exists()


def test_study_downloads_match_frozen_versions_when_available(tmp_path):
    if not Path(".git").exists():
        pytest.skip("Extracted source has no historical revisions")
    packages = snapshot.runners(tmp_path)
    for name in packages:
        revision, expected, script = snapshot.RUNNERS[name]
        path = tmp_path / (name + "-runner.zip")
        assert packages[name]["sha256"] == digest(path.read_bytes())
        with ZipFile(path) as source:
            names = source.namelist()
            assert source.comment.decode() == revision
            assert snapshot.runner_digest(source) == expected
            assert script in names and "README.md" in names and "SECURITY.md" in names
            assert not any(n.startswith(("private/", "examples/", ".git/", "runs/")) for n in names)
            assert all(p not in names for p in ("STATUS.md", "FINDINGS.md", "IMPLEMENTATION_LOG.md"))
