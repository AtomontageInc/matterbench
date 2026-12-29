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


def test_clean_checkout_requires_all_three_checks_and_reports_browser_timeouts():
    check = runpy.run_path("scripts/cleanroom.py")["check_signal"]
    checks = [dict(id=k, status="pass") for k in ("walk", "spin", "switch")]
    grade = dict(status="success", checks=checks, total=3, passed=3)
    check(grade, "initial run")
    with pytest.raises(RuntimeError, match="switch missing"):
        check({**grade, "checks": [checks[0], checks[1], checks[0]]}, "re-evaluation")
    with pytest.raises(RuntimeError, match="spin fail"):
        check({**grade, "checks": [checks[0], dict(id="spin", status="fail"), checks[2]]}, "initial run")
    grade.update(
        status="infrastructure_error",
        errors=['private diagnostic · Timeout 12000ms exceeded. waiting for locator("#hud[hidden]")'],
        checks=[dict(id=k["id"], status="review") for k in checks],
        passed=0,
    )
    with pytest.raises(RuntimeError, match="re-evaluation .*12000 ms waiting for the first frame") as error:
        check(grade, "re-evaluation")
    assert "private diagnostic" not in str(error.value)


def test_pilot_only_restore_checks_both_inventories():
    full = FETCH["entries"](Path("examples"))
    pilots = FETCH["pilot_entries"](full)
    assert len(pilots) == 15
    assert "exp-9e403da8046d-001.zip" in pilots
    assert "exp-3e9af76174be-001.zip" not in pilots
    chosen = next(iter(pilots))
    with pytest.raises(ValueError, match="checksum list"):
        FETCH["pilot_entries"]({**full, chosen: "0" * 64})
    with pytest.raises(ValueError, match="checksum list"):
        FETCH["pilot_entries"]({k: v for k, v in full.items() if k != chosen})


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
        f.geturl = lambda: FETCH["HOST"] + "/" + ARCHIVE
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
    assert opener.open.call_args.args[0].full_url == (
        "https://raw.githubusercontent.com/AtomontageInc/matterbench/"
        "2479b33b9e4f21d3da610613c6dadf63f7789d88/examples/" + ARCHIVE
    )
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
