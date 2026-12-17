"""Wait at the requested Virtual Matter view before taking a still. Standard library only."""

import hashlib
import time
from pathlib import Path

SETTLE_MS = 2_000


def guest_request(request):
    """Apply the delay after input, inside the browser, only for a requested picture."""
    if request.get("close") or not request.get("image", True):
        return request
    return {**request, "wait_ms": max(request.get("wait_ms", 0), SETTLE_MS)}


def _frame_digest(path):
    with path.open("rb") as stream:
        if not stream.read(8).startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff")):
            raise ValueError("The Virtual Matter renderer did not return a PNG or JPEG")
        stream.seek(0)
        return hashlib.file_digest(stream, "sha256").hexdigest()


def capture_still(output, render, *, remaining=None):
    """Render the same pose twice. Keep both originals and return the timing receipt.

    render(path) must block until a frame is saved or raise on failure. Reuse an
    immutable pose. The CLI applies the pose when capturing, so sleeping before the
    first render alone does not give the new view time to stream. Never retry a
    failed operation or substitute the first frame if the second one fails.
    """
    output = Path(output)
    first = output.parent / "warmup" / output.name
    first.parent.mkdir(parents=True, exist_ok=True)
    for path in (first, output):
        if path.exists() or path.is_symlink():
            raise FileExistsError(path)
    render(first)
    initial = _frame_digest(first)
    seconds = SETTLE_MS / 1000
    if remaining is not None and remaining() <= seconds:
        raise TimeoutError("Insufficient time to settle the Virtual Matter view")
    start = time.monotonic_ns()
    time.sleep(seconds)
    elapsed = time.monotonic_ns() - start
    if remaining is not None and remaining() <= 0:
        raise TimeoutError("Capture deadline expired while waiting for detail")
    render(output)
    return {
        "wait_ms": elapsed // 1_000_000,
        "warmup_sha256": initial,
        "sha256": _frame_digest(output),
    }


def main():
    """Standalone reproducible two-frame capture from an authorized synced project."""
    import argparse
    import json
    import math
    import subprocess

    def vector(value):
        try:
            xyz = [float(v) for v in value.split(",")]
        except ValueError as exc:
            raise argparse.ArgumentTypeError("Use three comma-separated numbers") from exc
        if len(xyz) != 3 or not all(map(math.isfinite, xyz)):
            raise argparse.ArgumentTypeError("Use three finite numbers")
        return value

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True, help="Your authorized Virtual Matter mirror")
    parser.add_argument("--at", type=vector, required=True, help="World x,y,z in metres")
    parser.add_argument("--rot", type=vector, required=True, help="Yaw,pitch,roll in degrees")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    state = args.project / ".virtualmatter.json"
    if not state.is_file() or state.is_symlink():
        parser.error("Expected an existing synced Virtual Matter project")
    pose = ["virtualmatter", "screenshot", "--at", args.at, "--rot", args.rot, "--out"]

    def render(path):
        subprocess.run(
            [*pose, str(path.absolute())],
            cwd=args.project,
            timeout=120,
            check=True,
            stdout=subprocess.DEVNULL,
        )

    receipt = capture_still(args.out, render)
    print(json.dumps({"at": args.at, "rot": args.rot, **receipt}))


if __name__ == "__main__":
    main()
