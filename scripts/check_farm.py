"""Drive the authored farm with keyboard input and compare real scene transforms and frames.

No model record is graded. The capture clock steps the same simulation the visible player uses.
"""

import argparse
import math
import os
import shutil
import tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image, ImageChops
from matterbench.core import read, write, digest
from matterbench.reference import build_farm, CAPTURES


def check(dest):
    if dest.exists() and any(dest.iterdir()):
        raise FileExistsError("Use a new output directory")
    dest.mkdir(parents=True, exist_ok=True)
    records, errors, shots = [], [], {}
    with tempfile.TemporaryDirectory() as td, sync_playwright() as pw:
        path = Path(td)
        inputs = build_farm(path / "farm")
        shutil.copyfile("matterbench/web/mark.svg", path / "mark.svg")
        shutil.copyfile(
            "node_modules/@fontsource-variable/public-sans/files/public-sans-latin-wght-normal.woff2",
            path / "public-sans.woff2",
        )
        browser = pw.chromium.launch(
            chromium_sandbox=os.environ.get("MB_CONTAINER") != "1",
            args=["--enable-unsafe-swiftshader", "--disable-dev-shm-usage", "--mute-audio"],
        )
        page = browser.new_page(
            viewport={"width": 960, "height": 600}, device_scale_factor=1, service_workers="block"
        )
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("requestfailed", lambda req: errors.append(req.failure))
        page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
        page.add_init_script("""{
          const make = AudioContext.prototype.createOscillator;
          window.startedTones=[];
          AudioContext.prototype.createOscillator=function(...args){
            const o=make.apply(this,args), start=o.start;
            o.start=function(...args){window.startedTones.push([o.type,Math.round(o.frequency.value)]);return start.apply(o,args);};
            return o;
          };
        }""")
        home = (path / "farm/index.html").as_uri()
        page.goto(home + "?capture")
        page.wait_for_selector("body[data-ready=true]", state="attached", timeout=40000)
        browser_version = browser.version

        def step(dt=0, key="", label=""):
            if key:
                page.keyboard.press(key)
            s = page.evaluate("dt=>{farmView.advance(dt);return farmView.read()}", dt)
            records.append(dict(dt=dt, action=label or key, **s))
            return s

        def capture(name):
            raw = page.screenshot(type="png")
            write(dest / f"{name}.png", raw)
            shots[name] = digest(raw)

        def walk(key, seconds):
            page.keyboard.down(key)
            s = step(seconds, label=f"hold {key}")
            page.keyboard.up(key)
            return s["eye"]

        def distance(a, b):
            return math.hypot(a[0] - b[0], a[2] - b[2])

        def at_trough(s):
            return distance(s["cow"]["feet"], [1.03, 0, 1.69])

        def feeding(number):
            before = records[-1]
            assert before["feed"] == 0 and at_trough(before) > 1.65
            start = step(0.02, "e")
            assert start["feed"] > 0.98
            if number == 1:
                capture("refill")
            h0 = start["cow"]["head"][1]
            for _ in range(13):
                mid = step(0.6)
                if mid["feed"] < 0.82:
                    break
            assert 0.12 < mid["feed"] < 0.82 and at_trough(mid) < 0.15
            assert mid["cow"]["head"][1] < h0 - 0.2 or mid["cow"]["head"][1] < 1.02
            assert mid["cow"]["nod"] > 0.28
            if number == 1:
                capture("eating")
            later = step(0.42, "e")  # Attempts during a meal must not replenish the trough.
            assert later["feed"] < mid["feed"]
            empty = step(2.34)
            assert empty["feed"] == 0
            away = step(5.3)
            assert at_trough(away) > 2.0 and away["feed"] == 0
            if number == 1:
                capture("departure")
            return dict(
                cow_distance_before=round(at_trough(before), 2),
                distance_at_meal=round(at_trough(mid), 2),
                distance_after=round(at_trough(away), 2),
                head_height_at_meal=round(mid["cow"]["head"][1], 2),
                fill_fraction=[round(r["feed"], 3) for r in (before, start, mid, later, empty, away)],
            )

        step()
        capture("overview")
        step(0, "2")
        capture("herd")
        step(0, "1")
        for dt in (0.7, 1.45, 2.1, 1.55, 3.54, 2.07, 2.22, 2.37, 3.45, 2.55, 3.5, 4.5):
            step(dt)
        assert math.isclose(sum(r["dt"] for r in records), 30, abs_tol=0.001)
        assert all(r["feed"] == 0 for r in records)
        motions = {}
        for species in ("cow", "pig", "hen"):
            trace = [r[species] for r in records]
            moved = max(distance(trace[0]["feet"], r["feet"]) for r in trace)
            nod = max(r["nod"] for r in trace) - min(r["nod"] for r in trace)
            assert moved > 0.51 and nod > 0.19, (species, moved, nod)
            motions[species] = dict(travel_from_start_m=round(moved, 3), neck_range_rad=round(nod, 3))
        print("30 s empty and motion", motions, flush=True)
        step(0, "2")
        meals = [feeding(1)]
        step(6.7)
        meals.append(feeding(2))
        print("Two feeding cycles", meals, flush=True)
        step(0, "v")
        approach = walk("w", 3.9)
        assert -8.65 < approach[2] < -4.7 and -2.63 < approach[0] < -0.46, approach
        capture("barn")
        wall = walk("w", 2)
        assert -9 < wall[2] < -8.2
        outside = walk("s", 3.43)
        assert outside[2] > 0
        assert set(CAPTURES) == set(shots)
        with Image.open(dest / "eating.png") as a, Image.open(dest / "refill.png") as b:
            changed = sum(
                ImageChops.difference(a.convert("RGB"), b.convert("RGB")).convert("L").histogram()[24:]
            )
            assert changed > 5000
        assert not errors, errors[:2]
        # Test the actual audio toggle with system output muted. Count oscillator starts only.
        page.evaluate("document.querySelector('#hud').hidden=false")
        page.locator("#sound").click()
        page.wait_for_selector("#sound[aria-pressed=true]")
        onset = page.evaluate("window.startedTones.length")
        step(15)
        tones = page.evaluate("window.startedTones.length")
        assert onset > 0 and tones > onset + 6
        page.locator("#sound").click()
        page.wait_for_selector("#sound[aria-pressed=false]")
        assert not errors, errors[:2]
        browser.close()
    checks = dict(
        empty_seconds=30,
        motion=motions,
        feeding=meals,
        changed_pixels=changed,
        walk=dict(inside=approach, back_wall=wall, outside=outside),
        audio=dict(oscillators_started=tones, device_output="muted", listening_judgment=None),
    )
    write(
        dest / "checks.json",
        dict(
            inputs=inputs,
            task_sha256=digest(read("tasks/farm.json")),
            browser=browser_version,
            scope="Authored reference only. These observations confer no model or human-review credit.",
            captures=shots,
            checks=checks,
            trace=records,
        ),
    )
    print("Authored farm verified", len(records), "observations", len(shots), "frames", flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", required=True, type=Path)
    check(cli.parse_args().out)
