"""Independent browser processes exercising a reviewed control over a real loopback socket."""

import argparse
import json
import os
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

from matterbench.core import digest, now, provenance, write
from matterbench.replay import load_world, local_player


def exercise(pw, archive, run, step, count):
    world = load_world(run, step, archive)
    errors, milestones, players, sockets = [], [], [], []
    with local_player(world, shared=True) as (url, stats):

        def launch():
            browser = pw.chromium.launch(
                chromium_sandbox=os.environ.get("MB_CONTAINER") != "1",
                args=["--enable-unsafe-swiftshader", "--disable-background-networking"],
            )
            players.append(browser)
            page = browser.new_page(viewport={"width": 640, "height": 420}, service_workers="block")
            page.add_init_script("Object.defineProperty(window, 'BroadcastChannel', {value: undefined})")
            page.on("pageerror", lambda e: errors.append(type(e).__name__))
            page.on(
                "websocket",
                lambda socket: sockets.append(socket.url == url.replace("http:", "ws:") + "session"),
            )
            page.on(
                "request",
                lambda r: (
                    None
                    if urlsplit(r.url).netloc == urlsplit(url).netloc
                    else errors.append("Unexpected request")
                ),
            )
            page.set_default_timeout(12000)
            page.goto(url)
            page.locator("canvas").wait_for()
            assert page.evaluate("window.runtime === undefined && !localStorage.getItem('isolation')")
            page.evaluate("localStorage.setItem('isolation', 'previous player')")
            return page

        def state(label, *pages):
            for page in pages:
                expect(page.locator("#state")).to_have_text(label, timeout=10000)
            milestones.append(label)

        def keys(page, text):
            for k in text:
                page.keyboard.press(k)

        try:
            a = launch()
            state(f"Locked · 0 / {count} · 1 player", a)
            keys(a, "aaaa")
            state(f"Locked · 0 / {count} · 1 player", a)
            b = launch()
            state(f"Locked · 0 / {count} · 2 players", a, b)
            keys(b, "dddd")
            state(f"Unlocked · 0 / {count} · 2 players", a, b)
            for i in range(1, count + 1):
                keys(a if i % 2 else b, "ww")
                label = ("Victory · " if i == count else "") + f"Unlocked · {i} / {count}"
                state(label + " · 2 players", a, b)
                if i == 2:
                    players[1].close()
                    state(label + " · 1 player", a)
                    b = launch()
                    state(label + " · 2 players", a, b)
                    keys(b, "ddddww")
                    state(label + " · 2 players", a, b)
            b.locator('[data-key="r"]').click()
            state(f"Locked · 0 / {count} · 2 players", a, b)
            assert not errors, errors[:4]
            assert sockets == [True, True, True] and stats["resets"] == 1
        finally:
            for browser in players:
                if browser.is_connected():
                    browser.close()
    assert stats["connections"] == stats["departures"] == 3
    return dict(
        trial=run,
        step=step,
        world_digest=digest(world),
        browser=players[0].version,
        process_launches=3,
        observed_hud=milestones,
        relay=stats,
        errors=errors,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--log", type=Path)
    args = parser.parse_args()
    archive = Path("examples/exp-680a295754e2-001.zip")
    logs = []
    with sync_playwright() as pw:
        for index, step, total in [(2, 1, 10), (4, 9, 4), (4, 10, 4)]:
            run = f"{archive.stem}-t{index:04}"
            logs.append(exercise(pw, archive, run, step, total))
            print(
                f"{run} turn {step} · two profiles · disconnect and fresh rejoin · {total} pickups · victory · reset",
                flush=True,
            )
    host = provenance()
    record = dict(
        schema=1,
        checked=now(),
        host={
            k: host[k]
            for k in ("commit", "dirty", "system", "architecture", "runner_sha256", "playwright", "python")
        },
        archive_sha256=digest(archive.read_bytes()),
        scope="Supplemental controlled replays. Two concurrent Chromium processes. BroadcastChannel disabled. Loopback only. No grade changes.",
        checks=logs,
    )
    if args.log:
        write(args.log, record)
    else:
        print(json.dumps(record, indent=2))


if __name__ == "__main__":
    main()
