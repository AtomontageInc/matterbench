"""Reproduce the exact release and compare every local or live file, without publishing."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
from http.server import ThreadingHTTPServer
import io
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import threading
import time
from urllib import error, request
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
HOST = "https://bench.virtualmatter.ai"
RETIRED = (
    "/play/",
    "/play/player.js",
    "/play/three.module.js",
    "/model/signal/",
    "/harness/limits/",
    "/platform/lighthouse/",
    "/data/scenes.json",
    "/data/limits.json",
    "/data/browsers.json",
    "/media/chromium/lifted.png",
    "/archive.html",
    "/repository.zip",
    "/phase2/",
    "/phase2/benchmarks/scene/",
    "/phase2/results/e03/",
    "/generated/vesper-touch/",
    "/farm/walkthrough.mp4",
    "/phase2/study.css",
    "/release-sha256.txt",
    "/_headers",
    "/private/",
    "/runs/",
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def checksum(body):
    return hashlib.sha256(body).hexdigest()


def release(pages, folder=None):
    info = json.loads(pages["release.json"])
    require(
        info["platform"] == "Virtual Matter" and info["iterations"] == [79, 80], "Wrong platform release"
    )
    require(
        "data/iterations.json" in pages
        and "data/models.json" in pages
        and "data/fable.json" in pages
        and info["fable"] == "/data/fable.json"
        and info["fable_trials"] == 3
        and "data/nemo.json" in pages
        and info["nemo"] == "/data/nemo.json"
        and info["nemo_trials"] == 3
        and "data/context.json" in pages
        and info["context"] == "/data/context.json"
        and info["context_trials"] == 3
        and "data/effort.json" in pages
        and info["effort"] == "/data/effort.json"
        and info["effort_trials"] == 2
        and info["models"] == "/data/models.json"
        and info["model_trials"] == 11
        and "data/farm.json" in pages
        and info["farm"] == "/data/farm.json"
        and info["farm_trials"] == 3
        and "data/cutaway.json" in pages
        and info["cutaway"] == "/data/cutaway.json"
        and info["cutaway_answers"] == 30
        and "data/props.json" in pages
        and info["props"] == "/data/props.json"
        and info["prop_designs"] == 222
        and info["comparisons"] == {"model": 5, "harness": 5, "platform": 2, "instructions": 2, "effort": 2}
        and not any(k.startswith(("play/", "media/scenes/", "media/browsers/")) for k in pages),
        "Unexpected release content",
    )
    attempts = json.loads(pages["data/models.json"])["trials"]
    require(len(attempts) == info["model_trials"], "Incomplete model attempts")
    fable = json.loads(pages["data/fable.json"])["trials"]
    require(
        len(fable) == info["fable_trials"]
        and {r["task"] for r in fable} == {"lighthouse", "village", "knocker"}
        and all(r["model"] == "claude-fable-5-2" for r in fable),
        "Incomplete Fable follow-up",
    )
    attempts.extend(fable)
    effort = json.loads(pages["data/effort.json"])["trials"]
    require(len(effort) == info["effort_trials"], "Incomplete effort attempts")
    nemo = json.loads(pages["data/nemo.json"])["trials"]
    require(len(nemo) == info["nemo_trials"], "Incomplete NemoChonk attempts")
    context = json.loads(pages["data/context.json"])["trials"]
    require(
        len(context) == info["context_trials"]
        and {r["paired_with"] for r in context} == {r["id"] for r in nemo},
        "Missing context comparison",
    )
    attempts.extend(context)
    attempts.extend(effort)
    attempts.extend(nemo)
    farm = json.loads(pages["data/farm.json"])["trials"]
    require(len(farm) == info["farm_trials"], "Incomplete farm attempts")
    require(
        info["worlds"] == 6 + sum(r["status"] == "built" for r in attempts) + len(farm),
        "World count changed",
    )
    manifest = pages["checksums.txt"]
    require(checksum(manifest) == info["sha256"], "Manifest changed")
    names = {k for k in pages if k not in {"_headers", "robots.txt", "release.json", "checksums.txt"}}
    expected = "".join(f"{checksum(pages[k])}  {k}\n" for k in sorted(names)).encode()
    require(manifest == expected, "Incomplete or incorrect public inventory")
    if folder is not None:
        require(folder.is_dir() and not folder.is_symlink(), "Missing staging directory")
        actual = set()
        for item in folder.rglob("*"):
            require(not item.is_symlink(), "Symlink in staging directory")
            if item.is_dir():
                continue
            name = item.relative_to(folder).as_posix()
            require(
                name in pages and item.is_file() and item.read_bytes() == pages[name],
                f"Unexpected file or bytes at {name}",
            )
            actual.add(name)
        require(set(pages) == actual, "Missing files " + str(set(pages) - actual))
    print(info["release"], f"· {len(names)} hashed files · SHA-256", info["sha256"], flush=True)
    return info


def download(pages):
    # Execute only checker bytes that match this trusted checkout, never remote code.
    with (
        ZipFile(io.BytesIO(pages["matterbench-data.zip"])) as archive,
        tempfile.TemporaryDirectory() as work,
    ):
        paths = archive.namelist()
        require(len(paths) == len(set(paths)) and archive.testzip() is None, "Bad download")
        hashes = []
        root = Path(work)
        checkers = ("verify.py", "virtual_matter.py", "model_trials.py", "showcase.py")
        for name in sorted(paths):
            if name == "SHA256SUMS":
                continue
            if name in checkers:
                trusted = (
                    ROOT / "matterbench" / ("hinge.py" if name == "verify.py" else name)
                ).read_bytes()
            else:
                key = "data/" + name
                trusted = pages[key]
            require(archive.read(name) == trusted, f"Unexpected data in {name}")
            dest = (root / name).resolve()
            require(dest.is_relative_to(root.resolve()), "Non-local archive entry")
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(trusted)
            hashes.append(f"{checksum(trusted)}  {name}\n")
        require(archive.read("SHA256SUMS") == "".join(hashes).encode(), "Download hashes changed")
        for program in checkers:
            subprocess.run(
                [sys.executable, "-IB", program],
                cwd=root,
                stdout=subprocess.DEVNULL,
                check=True,
                timeout=60,
            )
    print("All four offline checkers passed in a fresh extraction.", flush=True)


class Direct(request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError("Unexpected redirect")


def read_url(url, byte_range=None):
    headers = {"Accept-Encoding": "identity", "User-Agent": "MatterBench/1.0 release verification"}
    if byte_range:
        headers["Range"] = byte_range
    opener = request.build_opener(Direct)
    query = request.Request(url, headers=headers)
    for count in range(3):
        try:
            with opener.open(query, timeout=35) as stream:
                return stream.status, stream.headers, stream.read(8_000_000)
        except error.HTTPError as e:
            with e:
                if e.code not in (429, 500, 502, 503, 504) or count == 2:
                    return e.code, e.headers, e.read(1_000_000)
        except (TimeoutError, error.URLError):
            if count == 2:
                raise
        time.sleep(count + 1)
    raise RuntimeError(url)


def check_site(pages, base, online):
    policy = next(
        line.split(": ", 1)[1]
        for line in pages["_headers"].decode().splitlines()
        if "Content-Security-Policy:" in line
    )

    def check_file(key):
        if key in {"_headers", "404.html"}:
            return
        path = "/" + key.removesuffix("index.html")
        status, headers, body = read_url(base + path)
        require(status == 200, f"HTTP {status} at {path}")
        expected = pages[key]
        if key == "robots.txt":
            require(body.rstrip().endswith(expected.rstrip()), "Wrong site map")
        else:
            require(body == expected, f"Bytes differ at {path} · {checksum(body)}")
        if key.endswith(".html"):
            require(headers.get("Content-Security-Policy") == policy, f"Wrong page policy at {path}")
            require(headers.get("X-Content-Type-Options") == "nosniff", f"Missing type policy at {path}")
        if key.endswith(".mp4"):
            require(headers.get_content_type() == "video/mp4", f"Wrong type at {path}")
            for query, first, last in [
                ("bytes=0-1", 0, 1),
                ("bytes=-37", len(body) - 37, len(body) - 1),
                ("bytes=250-567", 250, 567),
            ]:
                partial, meta, data = read_url(base + path, query)
                require(
                    partial == 206 and data == body[first : last + 1],
                    f"Wrong range at {path}, {query} · HTTP {partial}",
                )
                require(
                    meta["Content-Range"] == f"bytes {first}-{last}/{len(body)}",
                    f"Wrong range header at {path}",
                )
            invalid, meta, _ = read_url(base + path, f"bytes={len(body)}-")
            require(
                invalid == 416 and meta["Content-Range"] == f"bytes */{len(body)}",
                f"Wrong out-of-bounds response at {path}",
            )
        if online and key == "matterbench-data.zip":
            require("attachment" in headers.get("Content-Disposition", ""), "Missing download header")

    def check_retired(path):
        status, _, data = read_url(base + path)
        require(
            status == 404 and data == pages["404.html"],
            f"Expected replacement 404 at {path} · HTTP {status}",
        )

    check_file("release.json")
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(check_file, sorted(pages)))
        list(pool.map(check_retired, RETIRED))
    print(
        f"Matched every served file and the branded 404. {len(RETIRED)} retired or private paths absent. All video ranges passed.",
        flush=True,
    )


def loopback(pages, preview):
    class Quiet(preview["handler"](pages, {}, True)):
        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Quiet) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            check_site(pages, f"http://127.0.0.1:{server.server_port}", False)
        finally:
            server.shutdown()
            thread.join()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--folder", type=Path, help="Optionally compare all staged files with a clean build"
    )
    parser.add_argument(
        "--live", action="store_true", help="Check production HTTPS in addition to loopback"
    )
    options = parser.parse_args()
    preview = runpy.run_path(str(ROOT / "website/preview.py"))
    pages = preview["build_current"]()
    release(pages, options.folder)
    download(pages)
    loopback(pages, preview)
    if options.live:
        check_site(pages, HOST, True)


if __name__ == "__main__":
    main()
