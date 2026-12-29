"""Measure one immutable response in fresh offline desktop and touch contexts."""

import argparse
import math
from pathlib import Path
import sys
import tempfile
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
import grade
from runner import read, save, digest, resolve, verify, HERE

ORIGIN = "http://127.0.0.1:8089/"
THREE = HERE.parents[1] / "node_modules/three/build"
HASHES = {
    "three.module.js": "104f56145899722094556490d787aae0617cc2fc3382f31df02d724ea1aee341",
    "three.core.js": "613e370f76638fdef83926642bf256dc9615684922de1ce1f63a8583e5d78578",
}
SIZES = {"desktop": (960, 720), "portrait": (390, 844), "landscape": (844, 390)}
POINTS = [[0, 0], [0.1, 0], [-0.1, 0], [0.7, 0], [-0.7, 0], [0, 0.18], [0, -0.18], [1.5, 0], [-1.5, 0]]


def serve(route):
    req = route.request
    path = urlparse(req.url)
    name = path.path[1:]
    if req.url != ORIGIN + name or name not in ("player.html", "player.js", *HASHES):
        route.abort()
        return
    folder = THREE if name in HASHES else HERE
    data = (folder / name).read_bytes()
    if name in HASHES and digest(data) != HASHES[name]:
        raise ValueError("Unexpected Three.js module")
    route.fulfill(
        status=200,
        body=data,
        content_type="text/html" if name.endswith(".html") else "application/javascript",
    )


def state(p):
    return p.evaluate("inspectObject.state()")


def check_controls(p, layout):
    before = state(p)
    if layout == "desktop":
        p.keyboard.down("w")
        p.wait_for_timeout(360)
        p.keyboard.up("w")
        p.mouse.move(640, 340)
        p.mouse.down()
        p.mouse.move(746, 340, steps=6)
        p.mouse.up()
        trace = {"inputs": ["W 360ms", "drag (640,340) to (746,340)", "O", "R"]}
        during = state(p)
    else:
        pos = p.locator("#walk").bounding_box()
        x, y = pos["x"] + pos["width"] / 2, pos["y"] + pos["height"] / 2
        w, h = SIZES[layout]
        cdp = p.context.new_cdp_session(p)
        events = []

        def dispatch(name, pts):
            message = dict(
                type=name,
                touchPoints=[
                    dict(id=i + 1, x=xx, y=yy, radiusX=3, radiusY=3, force=0.78)
                    for i, (xx, yy) in enumerate(pts)
                ],
            )
            events.append(message)
            cdp.send("Input.dispatchTouchEvent", message)

        dispatch("touchStart", [(x, y)])
        dispatch("touchStart", [(x, y), (0.55 * w, 0.53 * h)])
        for k in range(1, 7):
            dispatch("touchMove", [(x, y - 6 * k), (0.55 * w + 14 * k, 0.53 * h)])
            p.wait_for_timeout(50)
        during = state(p)
        dispatch("touchEnd", [])
        cdp.detach()
        trace = {"inputs": events, "buttons": ["overview", "reset"]}
    p.wait_for_timeout(130)
    released = state(p)
    p.wait_for_timeout(190)
    still = state(p)
    if layout == "desktop":
        p.keyboard.press("o")
    else:
        p.locator("#overview").tap()
    p.wait_for_timeout(90)
    overview = state(p)
    if layout == "desktop":
        p.keyboard.press("r")
    else:
        p.locator("#reset").tap()
    p.wait_for_timeout(90)
    reset = state(p)
    checked = bool(
        math.hypot(during["x"] - before["x"], during["z"] - before["z"]) > 0.06
        and abs(during["yaw"] - before["yaw"]) > 0.25
        and (layout == "desktop" or during["fingers"] == 2)
        and released == still
        and not still["fingers"]
        and overview["mode"] == "overview"
        and reset == before
        and p.evaluate("scrollY===0 && scrollX===0")
    )
    return dict(
        **trace,
        before=before,
        during=during,
        released=released,
        still=still,
        overview=overview,
        reset=reset,
        passed=checked,
    )


def inspect(b, path, family, turn, parts):
    reports = {}
    for layout, (w, h) in SIZES.items():
        page = b.new_page(
            viewport={"width": w, "height": h},
            device_scale_factor=1,
            has_touch=layout != "desktop",
            service_workers="block",
        )
        page.set_default_timeout(12000)
        page.route("**/*", serve)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        try:
            page.goto(ORIGIN + "player.html")
            page.wait_for_function("!!window.inspectObject")
            page.evaluate("p=>inspectObject.load(p)", parts)
            page.wait_for_timeout(100)
            page.screenshot(path=path / (layout + ".jpg"), quality=89)
            reports[layout] = check_controls(page, layout)
            if layout == "desktop":
                meshes = page.evaluate("inspectObject.measure()")
                rays = page.evaluate("p=>inspectObject.rays(p)", POINTS)
                save(path / "geometry.json", dict(parts=meshes, points=POINTS, hits=rays))
                page.evaluate("key=>inspectObject.frame(key)", family)
                page.wait_for_timeout(100)
                page.screenshot(path=path / "render.jpg", quality=96)
            if errors:
                raise ValueError("Player error")
        finally:
            page.close()
    save(path / "controls.json", reports)
    if family == "object":
        checks = grade.object_checks(meshes, rays)
    elif family == "iteration":
        checks = grade.bench_checks(meshes, turn)
    elif family == "photo":
        checks, metrics = grade.photo_checks(meshes, path / "render.jpg")
        save(path / "silhouette.json", metrics)
    elif family == "changes":
        checks = grade.changes(meshes)
    else:
        raise ValueError("Incorrect family")
    return {
        "controls": {k: x["passed"] for k, x in reports.items()},
        "checks": checks,
        "browser": b.version,
    }


def evaluate(path):
    meta = read(path / "receipt.json")
    if meta["inputs_sha256"] != verify() or (path / "checked.json").exists():
        raise ValueError("Unregistered input or completed observation")
    if digest((path / "prompt.txt").read_bytes()) != meta["prompt_sha256"]:
        raise ValueError("Prompt has changed")
    if meta.get("valid"):
        src = (path / "source.json").read_bytes()
        if digest(src) != meta["source_sha256"]:
            raise ValueError("Source has changed")
        with sync_playwright() as pw:
            b = pw.chromium.launch(args=["--enable-unsafe-swiftshader"])
            try:
                results = inspect(b, path, meta["family"], meta["turn"], resolve(src.decode()))
            finally:
                b.close()
    else:
        results = {"controls": {}, "checks": {}, "failure": "No valid construction"}
    save(path / "checked.json", results)
    print(meta["trial"], meta["turn"], results, flush=True)


def control():
    from briefs import GATE

    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--enable-unsafe-swiftshader"])
        try:
            p = Path(tmp)
            report = inspect(browser, p, "changes", 1, GATE)
            if not all(report["controls"].values()) or set(report["checks"].values()) != {"unchanged"}:
                raise RuntimeError(report)
            print("Authored gate control", report)
        finally:
            browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, nargs="?")
    args = parser.parse_args()
    if args.path:
        evaluate(args.path)
    else:
        control()
