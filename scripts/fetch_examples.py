"""Restore a missing public pilot package from the pinned upstream tree.

Standard library only. Never unpack or execute a download. Existing files are
checked and retained. The source ZIP's own SHA256SUMS supplies the allowlist.
The full research checkout carries additional archives that were never on the site.
"""

import argparse
import hashlib
import json
import os
import re
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

REVISION = "2479b33b9e4f21d3da610613c6dadf63f7789d88"
HOST = f"https://raw.githubusercontent.com/AtomontageInc/matterbench/{REVISION}/examples"
LIMIT = 25 * 1024 * 1024
LINE = re.compile(r"([0-9a-f]{64})  (exp-[a-f0-9]{12}-[0-9]{3}\.zip)")


class Direct(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError("Unexpected redirect from the archive host")


def entries(folder):
    source = folder / "SHA256SUMS"
    if folder.is_symlink() or source.is_symlink() or source.stat().st_size > 128_000:
        raise ValueError("Expected a release checksum file under examples/")
    result = {}
    for line in source.read_text(encoding="ascii").splitlines():
        match = LINE.fullmatch(line)
        if not match or match[2] in result:
            raise ValueError("Invalid archive checksum list")
        result[match[2]] = match[1]
    if not result:
        raise ValueError("Empty archive checksum list")
    return result


def pilot_entries(hashes):
    """Intersect the two reviewed inventories before making any public request."""
    record = Path("docs/history/pilot-transitions.json")
    if record.is_symlink() or record.stat().st_size > 128_000:
        raise ValueError("Expected the archived pilot transition record")
    data = record.read_bytes()
    if (
        hashlib.sha256(data).hexdigest()
        != "4df682efbb763b5838b8f4c48fc181d451df785598342d8d8fa1f6e8ad42ef56"
    ):
        raise ValueError("Changed pilot archive list")
    selected = {k + ".zip": v for k, v in json.loads(data)["archives"].items()}
    if any(hashes.get(k) != v for k, v in selected.items()):
        raise ValueError("Pilot archive missing from checksum list or changed")
    return selected


def present(target, expected):
    if target.is_symlink():
        raise ValueError(f"Refusing a symbolic link at {target}")
    if not target.exists():
        return False
    if not target.is_file() or target.stat().st_size > LIMIT:
        raise ValueError(f"Unexpected file at {target}")
    with target.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError(f"Checksum mismatch for {target}. Existing files were retained.")
    return True


def fetch(target, expected, opener):
    if present(target, expected):
        return "verified"
    url = f"{HOST}/{target.name}"
    request = urllib.request.Request(
        url,
        headers={
            "Accept-Encoding": "identity",
            "User-Agent": "MatterBench/0.1 (public evidence downloader)",
        },
    )
    with tempfile.TemporaryDirectory(dir=target.parent) as temp:
        partial = Path(temp) / "download"
        h = hashlib.sha256()
        with opener.open(request, timeout=90) as stream, partial.open("xb") as out:
            if stream.status != 200 or stream.geturl() != url:
                raise ValueError("Unexpected archive response")
            while chunk := stream.read(1024 * 128):
                if out.tell() + len(chunk) > LIMIT:
                    raise ValueError("Archive exceeds the release size limit")
                out.write(chunk)
                h.update(chunk)
        if h.hexdigest() != expected:
            raise ValueError(f"Unexpected archive bytes for {target.name}")
        os.link(partial, target)
    return "downloaded"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="Check all archives locally, without networking"
    )
    parser.add_argument("--pilots", action="store_true", help="Limit to the 15 publicly hosted packages")
    parser.add_argument("archive", nargs="*", help="Optional exact filenames from examples/SHA256SUMS")
    options = parser.parse_args()
    folder = Path("examples")
    hashes = entries(folder)
    if options.pilots:
        hashes = pilot_entries(hashes)
    if set(options.archive).difference(hashes):
        parser.error("Choose only filenames in the selected inventory from examples/SHA256SUMS")
    opener = urllib.request.build_opener(Direct)
    for name in options.archive or hashes:
        target = folder / name
        if options.check:
            if not present(target, hashes[name]):
                raise FileNotFoundError(target)
            state = "verified"
        else:
            try:
                state = fetch(target, hashes[name], opener)
            except urllib.error.HTTPError as error:
                if error.code == 404:
                    parser.error(
                        f"{name} is unavailable in the public pilot set. Restore it from the matching Git checkout."
                    )
                raise
        print(name, state, flush=True)


if __name__ == "__main__":
    main()
