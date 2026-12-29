import os
import shutil
from pathlib import Path
import pytest


@pytest.fixture
def checkout(tmp_path, monkeypatch, request):
    """Empty artifact root. No model or service credentials, even when present on the host."""
    root = Path(__file__).resolve().parents[1]
    for name in ("suites", "tasks"):
        shutil.copytree(root / name, tmp_path / name)
    for name in ("package.json", "package-lock.json", "task.schema.json", "models.json", "benchmark.json"):
        shutil.copyfile(root / name, tmp_path / name)
    if request.node.get_closest_marker("archived_renderer") and (root / "node_modules").is_dir():
        (tmp_path / "node_modules").symlink_to(root / "node_modules", target_is_directory=True)
    for key in list(os.environ):
        if key.endswith("_API_KEY") or key.startswith("VIRTUALMATTER_") or key == "MB_WEIGHTS_DIR":
            monkeypatch.delenv(key)
    monkeypatch.chdir(tmp_path)
    return tmp_path
