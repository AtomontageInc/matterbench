from pathlib import Path
from zipfile import ZipFile
import runpy

import pytest

from matterbench.core import digest, read
from matterbench.snapshot import RUNNERS

prepare = runpy.run_path("scripts/prepare_replication.py")["prepare"]


@pytest.mark.parametrize("key", RUNNERS)
def test_current_lockfiles_without_changing_original_runner(tmp_path, key):
    dest = tmp_path / "prepared"
    changed = prepare(key, dest)
    assert not (dest / "runs").exists() and not (dest / ".git").exists()
    assert read(dest / "replication-inputs.json")["replacement_files"] == changed
    for name in ("pyproject.toml", "uv.lock"):
        assert (dest / name).read_bytes() == Path(name).read_bytes()
    with ZipFile(Path("runners") / (key + "-runner.zip")) as original:
        for name in ("package.json", "package-lock.json"):
            assert (dest / name).read_bytes() == original.read(name)
    archived = dest / "matterbench"
    actual = digest(
        {str(p.relative_to(archived)): digest(p.read_bytes()) for p in archived.rglob("*") if p.is_file()}
    )
    assert actual == RUNNERS[key][1]
    with pytest.raises(FileExistsError):
        prepare(key, dest)


def test_refuse_new_runner_at_existing_path(tmp_path):
    target = tmp_path / "exists"
    target.write_text("unchanged")
    with pytest.raises(FileExistsError):
        prepare("field", target)
    assert target.read_text() == "unchanged"
