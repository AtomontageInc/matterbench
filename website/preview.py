"""Preview the current MatterBench comparisons with Python 3.11 or newer.

Run python3 -I website/preview.py from a trusted checkout. This only binds
to localhost. The server never exposes a directory or runs downloaded code.
"""

from __future__ import annotations

import argparse
from functools import lru_cache
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import mimetypes
from pathlib import Path
import re
import runpy
import subprocess
from urllib.parse import quote, unquote, urlsplit

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
HOST = "https://bench.virtualmatter.ai"
LIMIT = 8 * 1024**2
CSP = (
    "default-src 'none'; connect-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data:; font-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
)


def filename(name):
    if (
        not name
        or not re.fullmatch(r"[a-zA-Z0-9_./ -]+", name)
        or any(not v or v.startswith(".") for v in name.split("/"))
    ):
        raise ValueError(f"Unexpected public path {name!r}")
    return name


def images():
    entries = {}
    base = PROJECT / "phase2"
    for manifest in [
        base / "calibration/SHA256SUMS",
        base / "objects/sha256.txt",
        *sorted((base / "results").glob("*/*/*/sha256.txt")),
    ]:
        for row in manifest.read_text(encoding="utf-8").splitlines():
            sha, name = row.split("  ", 1)
            if not name.endswith(".jpg"):
                continue
            path = filename((manifest.parent.relative_to(PROJECT) / filename(name)).as_posix())
            if not re.fullmatch("[a-f0-9]{64}", sha) or path in entries:
                raise ValueError(f"Invalid digest or duplicate path {path}")
            entries[path] = sha
    return entries


def verified(data, path, sha):
    if len(data) > LIMIT or not data.startswith(b"\xff\xd8") or hashlib.sha256(data).hexdigest() != sha:
        raise ValueError(f"Image did not match the published evidence for {path}")
    return data


@lru_cache(maxsize=96)
def fetch(path, sha):
    """Fetch one public photograph from a fixed host with no redirect or local curl configuration."""
    if not filename(path).endswith(".jpg"):
        raise ValueError(path)
    data = subprocess.run(
        [
            "curl",
            "--disable",
            "--proto",
            "=https",
            "--max-filesize",
            str(LIMIT),
            "--max-time",
            "25",
            "--retry",
            "1",
            "--fail",
            "--globoff",
            "--silent",
            "--show-error",
            HOST + "/" + quote(path, safe="/"),
        ],
        capture_output=True,
        timeout=58,
        check=True,
    ).stdout
    return verified(data, path, sha)


def photo(path, sha, offline):
    for base in (PROJECT, HERE / "media"):
        candidate = base / path
        if (
            candidate.is_file()
            and candidate.resolve().is_relative_to(base.resolve())
            and not candidate.is_symlink()
        ):
            return verified(candidate.read_bytes(), path, sha)
    if offline:
        raise FileNotFoundError(path)
    return fetch(path, sha)


def build():
    """Historical Phase 2 renderer retained for the registered replay tests."""
    code = runpy.run_path(str(HERE / "pages.py"))
    pages = {}
    for name, payload in code["render"]():
        if filename(name) in pages or not payload:
            raise ValueError(name)
        pages[name] = payload
    evidence = images()
    for path in (HERE / "media").rglob("*.jpg"):
        key = filename(path.relative_to(HERE / "media").as_posix())
        if key not in evidence:
            raise ValueError(f"Unregistered image {key}")
        verified(path.read_bytes(), key, evidence[key])
    for key, payload in pages.items():
        if not key.endswith(".html"):
            continue
        page = payload.decode()
        if re.search(r"\[\[[a-z0-9_]+\.[a-z0-9_]+\]\]", page):
            raise ValueError(f"Unresolved copy field on {key}")
        for image in re.findall(r'<img\b[^>]*\bsrc="/([^"]+\.jpg)"', page):
            if image not in evidence:
                raise ValueError(f"No recorded image for {image}")
        for asset in re.findall(r'(?:href|src)="(/phase2/[^"#]*/)(?:#[^"]*)?"', page):
            if asset.lstrip("/") + "index.html" not in pages:
                raise ValueError(f"Unknown page reference {asset}")
    return pages, evidence


def export(directory, pages):
    """Write one complete release into a new directory."""
    if (
        "_headers" in pages
        and not {"data/worlds.json", "data/iterations.json", "data/study.json"} <= pages.keys()
    ):
        raise ValueError("Incomplete Virtual Matter release")
    directory.mkdir(exist_ok=False, parents=True)
    for name, value in pages.items():
        dest = directory / filename(name)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(value)


def build_current():
    return runpy.run_path(str(HERE / "bench" / "build.py"))["build"]()


def handler(pages, evidence, offline):
    current = "_headers" in pages
    csp = re.search(r"Content-Security-Policy: (.+)", pages["_headers"].decode())[1] if current else CSP

    class Handler(BaseHTTPRequestHandler):
        def do_HEAD(self):
            self.do_GET()

        def do_GET(self):
            if self.headers.get("Host") not in {
                f"127.0.0.1:{self.server.server_port}",
                f"localhost:{self.server.server_port}",
            }:
                self.send_error(403)
                return
            try:
                path = unquote(urlsplit(self.path).path)
                if not path.startswith("/"):
                    raise ValueError()
                if path.endswith("/"):
                    path += "index.html"
                name = filename(path[1:])
            except ValueError:
                self.send_error(404)
                return
            status = 200
            if name in pages and name != "_headers":
                data = pages[name]
            elif current:
                status, name, data = 404, "404.html", pages["404.html"]
            elif name in evidence:
                try:
                    data = photo(name, evidence[name], offline)
                except (ValueError, OSError, subprocess.SubprocessError):
                    self.send_error(404 if offline else 502, "Could not verify the public photograph")
                    return
            elif not offline and (
                name.startswith(("phase2/", "generated/"))
                or name in {"archive.html", "repository.zip", "release.json", "release-sha256.txt"}
            ):
                # Visitors open generated games, archived studies and downloads on the real host.
                suffix = name.removesuffix("index.html") if name.endswith("/index.html") else name
                self.send_response(302)
                self.send_header("Location", HOST + "/" + quote(suffix, safe="/"))
                self.send_header("Referrer-Policy", "no-referrer")
                self.end_headers()
                return
            else:
                self.send_error(404)
                return
            extra = {}
            if status == 200 and name.endswith(".mp4"):
                extra["Accept-Ranges"] = "bytes"
                if request := self.headers.get("Range"):
                    match = re.fullmatch(r"bytes=(\d{0,16})-(\d{0,16})", request)
                    size = len(data)
                    start, end = size, size - 1
                    if match:
                        first, last = match.groups()
                        if first:
                            start = int(first)
                            if last:
                                end = min(int(last), end)
                        elif last:
                            start = max(0, size - int(last))
                    if start > end:
                        status, data = 416, b""
                        extra["Content-Range"] = f"bytes */{size}"
                    else:
                        status, data = 206, data[start : end + 1]
                        extra["Content-Range"] = f"bytes {start}-{end}/{size}"
            self.send_response(status)
            for key, value in extra.items():
                self.send_header(key, value)
            mime = mimetypes.guess_type(name)[0] or "application/octet-stream"
            self.send_header("Content-Type", mime + ("; charset=utf-8" if mime.startswith("text/") else ""))
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Content-Security-Policy", csp)
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            try:
                self.end_headers()
                if self.command == "GET":
                    self.wfile.write(data)
            except (BrokenPipeError, ConnectionResetError):
                # Navigation can cancel an image or a range request mid-transfer.
                self.close_connection = True

    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument(
        "--check",
        action="store_true",
        help="Validate every page and the local gallery images without network access",
    )
    action.add_argument(
        "--output", type=Path, help="Write the page layer to a new directory without serving it"
    )
    parser.add_argument("--port", default=8765, type=int)
    parser.add_argument(
        "--phase2", action="store_true", help="Render the historical research pages locally"
    )
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Use only included files (always enabled for the comparison site)",
    )
    args = parser.parse_args()
    if args.phase2:
        pages, evidence = build()
    else:
        pages, evidence = build_current(), {}
    args.offline = True
    print(f"Built {sum(key.endswith('.html') for key in pages)} pages from the public records.")
    if args.check:
        return
    if args.output:
        export(args.output, pages)
        return
    with ThreadingHTTPServer(("127.0.0.1", args.port), handler(pages, evidence, args.offline)) as server:
        print(
            f"Preview at http://127.0.0.1:{server.server_port}/  ·  Restart after edits. Ctrl-C stops the server.",
            flush=True,
        )
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
