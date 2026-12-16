"""Build the optional disposable worker on a host with ample space, then test WebGL."""

import shutil
import subprocess
from pathlib import Path

IMAGE = "matterbench:0.1.0"


def available(root):
    return shutil.disk_usage(root).free / 1024**3


def build(root):
    """Stop the build client before a low-space checkout volume fills up."""
    with subprocess.Popen(["docker", "build", "--tag", IMAGE, "."], cwd=root) as process:
        try:
            while True:
                try:
                    code = process.wait(timeout=1)
                    if code:
                        raise SystemExit(
                            f"Worker build failed with exit {code}. Do not use partial images."
                        )
                    return
                except subprocess.TimeoutExpired:
                    if available(root) < 3:
                        raise SystemExit("Stopping build with under 3 GiB free. Check Docker storage.")
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()


def main():
    root = Path(__file__).resolve().parents[1]
    free = available(root)
    if free < 6:
        raise SystemExit(
            f"Only {free:.2f} GiB free on the checkout volume. "
            "Use the native runner or a dedicated build host with at least 6 GiB free."
        )
    if not shutil.which("docker"):
        raise SystemExit("Install Docker or use the native controlled track")
    subprocess.run(["docker", "info", "--format", "{{.ServerVersion}}"], check=True)
    build(root)
    subprocess.run(
        [
            "docker",
            "run",
            "--rm",
            "--pull=never",
            "--network=none",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "--memory=1200m",
            "--cpus=2",
            "--pids-limit=170",
            "--read-only",
            "--tmpfs",
            "/tmp:rw,size=256m",
            "--shm-size=256m",
            "--entrypoint",
            "timeout",
            IMAGE,
            "60s",
            "matterbench",
            "doctor",
        ],
        check=True,
    )


if __name__ == "__main__":
    main()
