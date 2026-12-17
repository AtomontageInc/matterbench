import hashlib
import io
import runpy
import subprocess
from pathlib import Path
from unittest.mock import Mock

import pytest

from matterbench.audit import historical_task, PILOT_REVISION
from matterbench.core import archive_catalog

FETCH = runpy.run_path("scripts/fetch_examples.py")
ARCHIVE = "exp-ab1234567890-001.zip"


def test_released_history_standalone(monkeypatch, tmp_path):
    def no_git(*args, **kwargs):
        pytest.fail("Released history must not need Git")

    monkeypatch.setattr(subprocess, "run", no_git)
    assert historical_task(PILOT_REVISION, "evolving")["version"] == "1.0.0"
    assert historical_task(PILOT_REVISION, "signal") == archive_catalog()["signal"]
    with pytest.raises(ValueError):
        historical_task(PILOT_REVISION, "other")
    monkeypatch.chdir(tmp_path)
    output = Path("docs/history") / f"{PILOT_REVISION}.json"
    output.parent.mkdir(parents=True)
    output.write_text("{}")
    with pytest.raises(ValueError, match="hash mismatch"):
        historical_task(PILOT_REVISION, "evolving")


def test_archive_download_checks_before_writing_and_retains_prior(tmp_path):
    path = tmp_path / ARCHIVE
    opener = Mock()
    data = b"sample bytes"
    expected = hashlib.sha256(data).hexdigest()

    def response(data):
        f = io.BytesIO(data)
        f.status = 200
        f.geturl = lambda: FETCH["HOST"] + "/downloads/" + ARCHIVE
        opener.open.return_value = f

    response(data + b"!")
    with pytest.raises(ValueError):
        FETCH["fetch"](path, expected, opener)
    assert not path.exists()
    response(data)
    assert FETCH["fetch"](path, expected, opener) == "downloaded"
    assert FETCH["fetch"](path, expected, opener) == "verified"
    path.write_bytes(b"retain this")
    with pytest.raises(ValueError):
        FETCH["fetch"](path, expected, opener)
    assert path.read_bytes() == b"retain this"
    assert opener.open.call_count == 2
    assert opener.open.call_args.args[0].get_header("User-agent").startswith("MatterBench/")


def test_allowlist_requires_exact_unique_filenames(tmp_path):
    hashes = tmp_path / "SHA256SUMS"
    line = "f" * 64 + "  " + ARCHIVE + "\n"
    hashes.write_text(line)
    assert FETCH["entries"](tmp_path) == {ARCHIVE: "f" * 64}
    for invalid in ("", line + line, line.replace("exp-", "../exp-"), line.replace(".zip", ".js")):
        hashes.write_text(invalid)
        with pytest.raises(ValueError):
            FETCH["entries"](tmp_path)
