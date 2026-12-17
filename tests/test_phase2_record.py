from pathlib import Path
import subprocess
import sys


def test_recompute_registered_observations_without_credentials(tmp_path):
    root = Path(__file__).resolve().parents[1]
    result = subprocess.run(
        [sys.executable, "-I", str(root / "phase2" / "verify.py")],
        cwd=tmp_path,
        env={},
        text=True,
        capture_output=True,
        check=True,
        timeout=30,
    )
    assert "18 registered creations and 72 planned requests" in result.stdout
    assert "Calibration C01 is excluded from scoring." in result.stdout
    assert result.stdout.count('"within_30cm": 48') == 2
