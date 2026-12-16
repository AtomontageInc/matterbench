"""Download a pinned GGUF from the publisher. No repository model code is executed."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
import urllib.request

WEIGHTS = json.loads((Path(__file__).resolve().parents[1] / "matterbench/guides/weights.json").read_text())


def verify(path, rule):
    with path.open("rb") as f:
        if (
            path.stat().st_size != rule["length"]
            or hashlib.file_digest(f, "sha256").hexdigest() != rule["sha256"]
        ):
            raise SystemExit("GGUF size or SHA-256 mismatch")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", nargs="?", choices=WEIGHTS, default="qwen-local")
    rule = WEIGHTS[parser.parse_args().model]
    out = Path(os.environ.get("MB_WEIGHTS_DIR", ".cache")) / rule["filename"]
    out.parent.mkdir(exist_ok=True)
    if out.exists():
        verify(out, rule)
    else:
        if shutil.disk_usage(out.parent).free < max(5 * 1024**3, rule["length"] + 3 * 1024**3):
            raise SystemExit("Need at least 5 GiB free before a download and 3 GiB afterward")
        url = f"https://huggingface.co/{rule['repo']}/resolve/{rule['revision']}/{out.name}"
        with tempfile.TemporaryDirectory(dir=out.parent) as temp:
            part = Path(temp) / out.name
            with urllib.request.urlopen(url, timeout=90) as response, part.open("xb") as f:
                remaining = rule["length"]
                while chunk := response.read(1024**2):
                    remaining -= len(chunk)
                    if remaining < 0:
                        raise SystemExit("GGUF larger than pinned file")
                    f.write(chunk)
            verify(part, rule)
            part.rename(out)
    print("verified", out)


if __name__ == "__main__":
    main()
