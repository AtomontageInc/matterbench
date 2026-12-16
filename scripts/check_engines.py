"""Cross-engine interface check for a reviewed gallery. No inference and no regrading."""

import argparse
import json
from pathlib import Path
import os

from playwright.sync_api import expect, sync_playwright
from check_play import local_site


def check_recording(p, clip):
    """Verify on-demand playback, captions and the absence of autoplay."""
    p.locator('a[href="farm/watch.html"]').tap()
    video = p.locator("video")
    expect(video).to_be_visible()
    assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert video.evaluate("v => v.paused && !v.autoplay && v.preload === 'none'")
    expect(p.locator("#timeline dt")).to_have_count(5)
    if not video.evaluate("""v=>v.canPlayType('video/mp4; codecs="avc1.64001f, mp4a.40.2"')"""):
        print("H.264 unavailable in this browser, checked the transcript and download only", flush=True)
        expect(p.locator('a[download][href="walkthrough.mp4"]')).to_be_visible()
        return
    video.evaluate("""v=>{
        v.muted=true;
        v.textTracks[0].mode='showing';
        v.play().catch(e=>{v.dataset.failed=e.name});
    }""")
    p.wait_for_function("""()=>{
        const v = document.querySelector('video');
        return v.dataset.failed || v.error || (v.currentTime>0 && v.textTracks[0].cues?.length>0);
    }""")
    result = video.evaluate("""v=>{
        v.pause();
        return [v.error?.message||v.dataset.failed||'',v.videoWidth,v.videoHeight,v.duration,
                v.textTracks[0].cues?.length];
    }""")
    assert result[:3] == ["", 1024, 640] and result[4] == clip["sounds"], result
    assert abs(result[3] - clip["seconds"]) < 0.1
    for t in (48.25, 67.75, 12.5):
        video.evaluate("(v,t)=>{ v.currentTime=t }", t)
        p.wait_for_function(
            """t=>{
                const v = document.querySelector('video');
                return !v.seeking && v.readyState>=2 && Math.abs(v.currentTime-t)<0.2;
            }""",
            arg=t,
        )
        cue = video.evaluate("v=>v.textTracks[0].activeCues?.[0]?.text")
        assert cue == ("[Cow lowing]" if t == 12.5 else "[Trough refill chime]"), (t, cue)


def inspect(engine, home, data):
    options = {}
    if engine.name == "chromium":
        options.update(
            chromium_sandbox=os.environ.get("MB_CONTAINER") != "1",
            args=["--enable-unsafe-swiftshader", "--disable-dev-shm-usage"],
        )
    browser = engine.launch(**options)
    context = browser.new_context(
        color_scheme="light",
        reduced_motion="reduce",
        has_touch=True,
        viewport={"width": 390, "height": 820},
    )
    p = context.new_page()
    errors = []
    p.set_default_timeout(25000)
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.on("response", lambda r: errors.append(f"{r.status} {r.url}") if r.status >= 400 else None)
    expect.set_options(timeout=18000)

    def visit(name):
        p.goto(home + "#" + name, wait_until="domcontentloaded")
        expect(p.locator("main")).to_have_attribute("data-route", "#" + name)
        p.evaluate("document.fonts.ready")
        expect(p.locator("main h1")).to_be_visible()
        assert p.evaluate("document.documentElement.scrollWidth <= innerWidth"), (
            engine.name,
            name,
            p.viewport_size,
        )
        assert not errors, errors[:5]

    visit("home")
    expect(p.locator("body")).to_have_css("background-color", "rgb(16, 20, 22)")
    assert p.evaluate("""() => [...document.fonts].some(f =>
        f.family.includes('Public Sans') && f.status==='loaded')""")
    p.locator("#featured img").evaluate("img=>img.decode()")
    # Simulate unavailable GPU support only on a separate page, never during scoring.
    featured = home + p.locator("#featured [data-play]").get_attribute("data-play")
    gpu_off = context.new_page()
    gpu_off.on("pageerror", lambda e: errors.append(str(e)))
    gpu_off.add_init_script("""const native = HTMLCanvasElement.prototype.getContext;
        HTMLCanvasElement.prototype.getContext = function(kind, ...args) {
            if (kind==='webgl2') return null;
            return native.call(this,kind,...args);
        }""")
    gpu_off.goto(featured)
    expect(gpu_off.locator("#world-poster h1")).to_have_text("The 3D player could not start")
    gpu_off.locator("#world-poster img").evaluate("img=>img.decode()")
    expect(gpu_off.locator("#hud")).not_to_be_visible()
    expect(gpu_off.locator("#world-poster a[href='world.json']")).to_be_visible()
    gpu_off.close()
    scripts_off = browser.new_page(java_script_enabled=False)
    scripts_off.goto(featured)
    expect(scripts_off.locator("#world-poster a[href='overview.png']")).to_be_visible()
    expect(scripts_off.locator("#hud")).not_to_be_visible()
    scripts_off.close()
    first = p.locator("#featured img").get_attribute("src")
    p.locator('#featured [data-delta="1"]').tap()
    expect(p.locator("#featured img")).not_to_have_attribute("src", first)
    p.locator('#featured [data-delta="-1"]').tap()
    expect(p.locator("#featured img")).to_have_attribute("src", first)
    p.locator("nav a[href='#explore']").tap()
    expect(p.locator("main")).to_have_attribute("data-route", "#explore")
    p.locator("#table").tap()
    expect(p.locator("tbody tr")).to_have_count(len(data["runs"]))
    p.locator('[data-filter="Task"]').select_option(index=1)
    assert 0 < p.locator("tbody tr").count() < len(data["runs"])
    p.locator("#clear").tap()
    expect(p.locator("tbody tr")).to_have_count(len(data["runs"]))
    p.locator("#find-trial").fill(data["runs"][-1]["id"])
    expect(p.locator("tbody tr")).to_have_count(1)
    p.locator("#clear").tap()
    p.locator("#only-preview").tap()
    expect(p.locator("tbody tr")).to_have_count(sum(r["source"] == "world.json" for r in data["runs"]))
    p.locator("#other-filters").tap()
    expect(p.locator("#more-filters")).to_be_visible()
    assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
    if data.get("visual_pairs"):
        visit("look")
        p.locator("[data-view=ground]").tap()
        p.locator(".look-choices label").last.tap()
        p.locator("#reveal").tap()
        expect(p.locator(".look-pair [data-play]")).to_have_count(2)
    if data.get("farm_reference"):
        visit("farm")
        p.locator('button[data-capture="herd"]').tap()
        p.locator("#farm-shot").evaluate("img=>img.decode()")
        expect(p.locator("[data-criterion]")).to_have_count(11)
        if clip := data["farm_reference"].get("recording"):
            check_recording(p, clip)
    evolved = next(
        r
        for r in data["runs"]
        if r["configuration"]["task"] == "evolving" and r["kind"] == "fixture" and len(r["steps"]) == 10
    )
    visit("task/" + evolved["id"])
    p.locator(".turn").first.tap()
    expect(p.locator(".version").get_by_role("heading")).to_have_text("Turn 1 of 10")
    p.locator(".turn").last.tap()
    expect(p.locator(".version").get_by_role("heading")).to_have_text("Turn 10 of 10")
    routes = [
        "home",
        "tasks",
        "explore",
        "history",
        "method",
        "reproduce",
        "findings",
        "validation",
        "controls",
    ]
    if data.get("farm_reference"):
        routes.append("farm")
    if data.get("field"):
        routes += ["field", "field/data", "field/evolving", "field/source", "walk"]
    if data.get("starting_floor"):
        routes.append("floor")
    if data.get("railway_review"):
        routes += ["field/railway", "descent", "descent/railway-intact"]
    if data.get("axes"):
        routes += ["axes/signal", "axes/village"]
    if data.get("family"):
        routes.append("family")
    for w in (320, 768, 1366):
        p.set_viewport_size({"width": w, "height": 850})
        for name in routes:
            visit(name)
    assert not errors, errors[:5]
    print(
        engine.name,
        browser.version,
        "dark theme, local font, player fallback, touch interactions and",
        len(routes),
        "routes at 320, 768 and 1366 pixels passed",
        flush=True,
    )
    browser.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path)
    parser.add_argument(
        "--engines",
        choices=["chromium", "firefox", "webkit"],
        nargs="+",
        default=["chromium", "firefox", "webkit"],
    )
    args = parser.parse_args()
    data = json.loads((args.site / "catalog.json").read_text())
    if not data.get("studies"):
        parser.error("Use a complete gallery built with matterbench site --examples")
    with local_site(args.site) as home, sync_playwright() as pw:
        for name in args.engines:
            inspect(getattr(pw, name), home, data)


if __name__ == "__main__":
    main()
