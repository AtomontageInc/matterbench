"""Black-box play of the static gallery on loopback. No engine handles or test mode."""

import argparse
import http.server
import json
import os
import re
import threading
from contextlib import contextmanager
from functools import partial
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send_head(self):
        """Allow native video scrubbing when testing the static site on loopback."""
        self.remaining = None
        path = urlsplit(self.path).path
        if path != "/farm/walkthrough.mp4":
            return super().send_head()
        file = Path(self.directory) / "farm" / "walkthrough.mp4"
        request = self.headers.get("Range", "")
        match = re.fullmatch(r"bytes=([0-9]{0,18})-([0-9]{0,18})", request)
        if not file.is_file() or (request and (not match or not any(match.groups()))):
            return super().send_head()
        size = file.stat().st_size
        first, last = 0, size - 1
        if match:
            left, right = match.groups()
            first = int(left) if left else max(0, size - int(right))
            if left and right:
                last = min(int(right), last)
            if first > last:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return None
        self.remaining = last - first + 1
        self.send_response(206 if match else 200)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Type", "video/mp4")
        self.send_header("Content-Length", str(self.remaining))
        if match:
            self.send_header("Content-Range", f"bytes {first}-{last}/{size}")
        self.end_headers()
        stream = file.open("rb")
        stream.seek(first)
        return stream

    def copyfile(self, source, outputfile):
        if self.remaining is None:
            return super().copyfile(source, outputfile)
        try:
            while self.remaining and (chunk := source.read(min(65536, self.remaining))):
                outputfile.write(chunk)
                self.remaining -= len(chunk)
        except (BrokenPipeError, ConnectionResetError):
            # Browsers cancel pending media requests on seek or navigation.
            pass


@contextmanager
def local_site(path):
    if not (path / ".matterbench").is_file() or not (path / "index.html").is_file():
        raise ValueError("Choose a generated site")
    handler = partial(Quiet, directory=str(path.resolve()))
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        background = threading.Thread(target=server.serve_forever, daemon=True)
        background.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/"
        finally:
            server.shutdown()
            background.join(timeout=4)


def check(path):
    catalog = json.loads((path / "catalog.json").read_text())

    def pick(task):
        candidates = [
            r
            for r in catalog["runs"]
            if r["configuration"]["task"] == task
            and r["configuration"]["model"] == "fixture"
            and r.get("source") == "world.json"
        ]
        if not candidates:
            raise ValueError(f"Missing {task} control. Use matterbench site --examples")
        return candidates[0]["id"]

    with local_site(path) as base, sync_playwright() as pw:
        browser = pw.chromium.launch(
            chromium_sandbox=os.environ.get("MB_CONTAINER") != "1",
            args=["--enable-unsafe-swiftshader", "--disable-dev-shm-usage"],
        )
        context = browser.new_context(viewport={"width": 960, "height": 600}, service_workers="block")
        errors = []
        context.on("weberror", lambda e: errors.append(str(e.error)))
        context.on(
            "request",
            lambda r: errors.append("Unexpected remote request") if not r.url.startswith(base) else None,
        )
        first = context.new_page()
        first.goto(base + "data/" + pick("signal") + "/play.html")
        expect(first.locator("#state")).to_have_text("Light on")
        first.keyboard.press("e")
        expect(first.locator("#state")).to_have_text("Light off")
        first.locator('[data-key="e"]').click()
        expect(first.locator("#state")).to_have_text("Light on")
        if catalog.get("starting_floor"):
            (sample,) = (
                r
                for r in catalog["starting_floor"]["cases"]
                if r["model"] == "qwen3-4b" and r["seed"] == 716 and r["workflow"] == "assembly"
            )
            assert sample["amended_sha256"] and sample["recorded"]["walk"] == "fail"
            assert sample["replayed"]["walk"] == "pass"
            for prefix in ("data/", "field/floors/"):
                first.goto(base + prefix + sample["run"] + "/play.html")
                expect(first.locator("[data-floor-notice]")).to_have_count(int(prefix != "data/"))
                expect(first.locator("#state")).to_have_text("Light on")
                first.keyboard.press("e")
                expect(first.locator("#state")).to_have_text("Light off")
                first.keyboard.press("e")
                expect(first.locator("#state")).to_have_text("Light on")
        first.goto(base + "data/" + pick("treasure") + "/play.html")
        expect(first.locator("#state")).to_contain_text("1 player")
        with context.expect_page() as joined:
            first.locator("#join").click()
        second = joined.value

        def state(label):
            for page in [first, second]:
                expect(page.locator("#state")).to_have_text(label + " · 2 players", timeout=12000)

        state("Locked · 0 / 10")
        for _ in range(4):
            first.keyboard.press("a")
        state("Locked · 0 / 10")
        for _ in range(4):
            second.keyboard.press("d")
        state("Unlocked · 0 / 10")
        for i in range(10):
            page = [first, second][i % 2]
            page.keyboard.press("w")
            page.keyboard.press("w")
            state(("Victory · " if i == 9 else "") + f"Unlocked · {i + 1} / 10")
        second.locator('[data-key="r"]').click()
        state("Locked · 0 / 10")
        second.close()
        first.goto(base + "#task/" + pick("evolving"))
        expect(first.locator(".turn")).to_have_count(10)
        for i in [0, 4, 9]:
            first.locator(".turn").nth(i).click()
            expect(first.locator(".version").get_by_role("heading")).to_have_text(f"Turn {i + 1} of 10")
            first.locator(".version [data-play]").click()
            first.frame_locator("iframe").locator("canvas").wait_for()
            src = first.locator("iframe").get_attribute("src")
            assert f"/steps/{i + 1:02d}/" in src
            first.locator("#close").click()
        browser.close()
        assert not errors, errors[:5]
        print(
            "HTTP playback verified · switch · two-player puzzle · 10 replicated pickups · victory · reset · 3 saved scenes"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("site", type=Path, nargs="?", default=Path("site"))
    check(parser.parse_args().site)
