"""Exercise the public phone viewer on loopback with two real Chromium touch contacts.

Use with an authored gallery built by matterbench site --examples. The tap and
swipe tests cover the distributed player. They do not grade archived creations.
"""

from pathlib import Path
import argparse
import json
import math
import os

from check_play import local_site
from playwright.sync_api import expect, sync_playwright


OBSERVER = """
const dev=window.__THREE_DEVTOOLS__=new EventTarget();
dev.addEventListener("observe",({detail:renderer})=>{
  if (!renderer.isWebGLRenderer) return;
  const draw=renderer.render;
  renderer.render=function(scene,camera) {
    if(scene.isScene && camera.isPerspectiveCamera) {
      window.pose={xyz:camera.position.toArray(),yaw:camera.rotation.y};
    }
    return draw.apply(this,arguments);
  };
});
"""


def simultaneous(page):
    cdp = page.context.new_cdp_session(page)
    pad = page.locator(".move-stick").bounding_box()
    viewport = page.viewport_size

    def send(kind, *points):
        contacts = [
            dict(x=x, y=y, id=i, radiusX=3, radiusY=3, force=0.8) for i, (x, y) in enumerate(points, 1)
        ]
        cdp.send("Input.dispatchTouchEvent", dict(type=kind, touchPoints=contacts))

    x, y = pad["x"] + pad["width"] / 2, pad["y"] + pad["height"] / 2
    right, middle = viewport["width"] * 0.56, viewport["height"] * 0.47
    try:
        send("touchStart", (x, y))
        send("touchMove", (x, y - 39))
        page.wait_for_timeout(330)
        send("touchStart", (x, y - 39), (right, middle))
        for i in range(1, 6):
            send("touchMove", (x, y - 39), (right + 14 * i, middle + 3 * i))
            page.wait_for_timeout(36)
    finally:
        send("touchEnd")
        cdp.detach()


def check_layout(page):
    problems = page.evaluate("""() => {
      const bad=[],rects=[];
      for (const el of document.querySelectorAll('#hud button,.move-stick')) {
        const {left, top, right, bottom, width, height}=el.getBoundingClientRect();
        if (!width || !height) continue;
        const name = el.textContent || 'stick';
        if (width < 44 || height < 44 || left < 0 || top < 0 ||
            right > innerWidth || bottom > innerHeight) bad.push(name);
        if (!el.contains(document.elementFromPoint((left+right)/2,(top+bottom)/2))) bad.push(name);
        if (rects.some(([x,y,r,b])=>left<r && right>x && top<b && bottom>y)) bad.push(name);
        rects.push([left,top,right,bottom]);
      }
      if (document.documentElement.scrollWidth>innerWidth ||
          document.documentElement.scrollHeight>innerHeight) bad.push("overflow");
      return bad;
    }""")
    assert not problems, problems


def check(path, screenshots=None):
    if screenshots:
        screenshots.mkdir(parents=True, exist_ok=True)
    records = json.loads((path / "catalog.json").read_bytes())["runs"]

    def pick(task):
        return next(
            r["id"]
            for r in records
            if r["configuration"]["task"] == task
            and r["configuration"]["model"] == "fixture"
            and r.get("source") == "world.json"
        )

    with local_site(path) as base, sync_playwright() as pw:
        browser = pw.chromium.launch(
            chromium_sandbox=os.environ.get("MB_CONTAINER") != "1",
            args=["--enable-unsafe-swiftshader", "--disable-dev-shm-usage"],
        )
        try:
            for w, h in [(390, 844), (844, 390)]:
                ctx = browser.new_context(
                    viewport=dict(width=w, height=h),
                    is_mobile=True,
                    has_touch=True,
                    device_scale_factor=1,
                    service_workers="block",
                )
                ctx.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
                page = ctx.new_page()
                page.add_init_script(OBSERVER)
                errors = []
                page.on("pageerror", lambda e: errors.append(str(e)))
                for task in ("signal", "lighthouse", "evolving"):
                    page.goto(base + "data/" + pick(task) + "/play.html")
                    expect(page.locator(".move-stick")).to_be_visible(timeout=22000)
                    page.wait_for_function("!!window.pose")
                    check_layout(page)
                    if screenshots:
                        page.screenshot(path=screenshots / f"{task}-{w}.jpg")
                    if task == "signal":
                        start = page.evaluate("pose")
                        simultaneous(page)
                        page.wait_for_function("Math.abs(pose.yaw)>.1")
                        after = page.evaluate("pose")
                        assert math.dist(start["xyz"], after["xyz"]) > 0.24
                        page.wait_for_timeout(350)
                        assert math.dist(after["xyz"], page.evaluate("pose.xyz")) < 0.025
                        page.locator("[data-key=e]").tap()
                        expect(page.locator("#state")).to_have_text("Light off")
                        page.locator("#mode").tap()
                        expect(page.locator(".move-stick")).to_be_hidden()
                        page.locator("[data-key=r]").tap()
                        expect(page.locator("#state")).to_have_text("Light on")
                        expect(page.locator(".move-stick")).to_be_visible()
                        page.wait_for_function(
                            "p=>Math.hypot(...pose.xyz.map((x,i)=>x-p[i]))<.001", arg=start["xyz"]
                        )
                        print(w, "two fingers, release, action, overview and reset passed", flush=True)
                    if task == "evolving":
                        page.locator("[data-key=n]").tap()
                        expect(page.locator("[data-key=n]")).to_have_text("Day")
                        expect(page.locator("[data-key=f]")).to_have_text("Hatch")
                        expect(page.locator("[data-key=e]")).to_have_text("Board")
                assert not errors, errors
                ctx.close()
        finally:
            browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path)
    parser.add_argument("--screenshots", type=Path)
    args = parser.parse_args()
    check(args.site, args.screenshots)
