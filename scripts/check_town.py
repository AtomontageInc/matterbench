"""Check a private Town Works editor in Chromium, or measure the building layouts.

A recipe preview is not a hosted Virtual Matter guest. This never starts inference
or creates a project. Choose a new output directory to keep the very first view.
"""

import argparse
from base64 import b64decode
import gzip
from io import BytesIO
import json
from pathlib import Path
import re
from zipfile import ZipFile

from playwright.sync_api import sync_playwright

from matterfactory import compiler
from matterfactory.design import encode, digest
from matterfactory.routes import measure
from matterfactory.sweep import sample_motion
from matterfactory.town import layouts, make
from matterfactory.town_editor import LABELS


def paths(out):
    failures = []
    with (out / "routes.jsonl").open("x") as f:
        for key in LABELS:
            for plan in layouts(key):
                result = measure(plan)
                sweep = sample_motion(plan.recipe)
                r = dict(
                    settings=plan.settings, contacts=sweep["contacts"], warnings=sweep["warnings"], **result
                )
                print(encode(r), file=f, flush=True)
                if r["contacts"] or r["warnings"] or not r["passed"]:
                    failures.append(plan.settings)
    assert not failures, failures


def programs(editor, out):
    content = editor.read_text()
    raw = content.split("const CATALOG=", 1)[1].split(";</script>", 1)[0]
    styles = json.loads(raw)["styles"]
    assert styles.keys() == LABELS.keys()
    with (out / "programs.jsonl").open("x") as f:
        for k, entry in styles.items():
            group = json.loads(gzip.decompress(b64decode(entry["pack"])))
            assert len(group["variants"]) == entry["n"]
            seen = set()
            for row in group["variants"]:
                seen.add(encode(row["params"]))
                for c in (None, "#ed7a99"):
                    d = make(k, **row["params"], color=c).recipe
                    colors = []
                    for base, curve in row["swatches"]:
                        ramp = b64decode(curve)
                        colors.append(
                            base if c is None else bytes(ramp[v] for v in bytes.fromhex(c[1:])).hex()
                        )

                    def sub(text):
                        return re.sub("@([0-9]+)@", lambda m: colors[int(m[1])], text)

                    stamp = sub(row["recipe"])
                    assert stamp == encode(d)
                    uid = "MF" + digest(stamp + row["suffix"])[:12]
                    scripts = {name: v.replace("@@KEY@@", uid) for name, v in group["shared"].items()}
                    scripts["MF Recipe.lua"] = sub(row["lua"]).replace("@@KEY@@", uid)
                    assert scripts == compiler.source(d)
                    print(
                        encode(dict(key=k, settings=row["params"], color=c, id=uid, sha256=digest(stamp))),
                        file=f,
                        flush=True,
                    )
            assert seen == {
                encode({n: v for n, v in p.settings.items() if n not in ("style", "color")})
                for p in layouts(k)
            }


def pinch(page):
    c = page.context.new_cdp_session(page)
    pane = page.locator("canvas")
    pane.scroll_into_view_if_needed()
    box = pane.bounding_box()
    x, y = box["x"] + box["width"] * 0.5, box["y"] + box["height"] * 0.5

    def touch(op, points):
        c.send(
            "Input.dispatchTouchEvent",
            dict(
                type="touch" + op,
                touchPoints=[dict(x=x + i, y=y + j, id=n) for n, (i, j) in enumerate(points, 1)],
            ),
        )

    touch("Start", [(-42, 0)])
    touch("Move", [(28, 17)])
    touch("End", [])
    touch("Start", [(-36, 0), (36, 0)])
    touch("Move", [(-52, 0), (52, 0)])
    touch("End", [])
    c.detach()


def capture(page, out, name):
    page.wait_for_timeout(2100)
    page.screenshot(path=out / (name + ".jpg"), quality=83, type="jpeg", full_page=True)
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
    assert page.locator("#status").text_content() == ""
    assert "samples" in page.locator("#count").text_content()


def downloads(page, expected):
    with page.expect_download() as grab:
        page.locator("#kit").click()
    with ZipFile(BytesIO(grab.value.path().read_bytes())) as z:
        assert not z.testzip() and len(z.namelist()) == 13
        assert z.read("design.json").decode().strip() == encode(expected)
        prefix = "Montage/MatterFactory/" + compiler.key(expected) + "/"
        for name, src in compiler.source(expected).items():
            path = name if name == "Install.lua" else prefix + name
            assert z.read(path).decode() == src
        for effect in ["cue", "click", "mechanism"]:
            assert z.read(prefix + "MF " + effect + ".ogg").startswith(b"OggS")
    with page.expect_download() as grab:
        page.locator("#json").click()
    assert grab.value.path().read_text().strip() == encode(expected)


def exercise(page, url, phone, out):
    blockers = []
    page.on("pageerror", lambda e: blockers.append(str(e)))
    page.on(
        "request",
        lambda req: blockers.append(req.url[:64]) if req.url.startswith(("http:", "https:")) else None,
    )
    page.set_default_timeout(22000)
    page.goto(url)
    page.locator('body[data-ready="fort-medieval"]').wait_for()
    capture(page, out, "portrait" if phone else "desktop")
    logo = page.locator('header a[href="https://virtualmatter.ai/"] img[alt="Virtual Matter"]')
    assert logo.is_visible() and logo.evaluate("img => img.naturalWidth===733 && img.naturalHeight===204")

    def press(q):
        loc = page.locator(q)
        loc.tap() if phone else loc.click()

    press('#styles [data-value="fort-colonial"]')
    page.locator('body[data-ready="fort-colonial"]').wait_for()
    press('[data-field="towers"] [data-value="2"]')
    press('#colors [aria-label="Blue"]')
    press("#action")
    page.locator("#pose").filter(has_text="Entrance open").wait_for()
    capture(page, out, "touch-open" if phone else "open")
    downloads(page, make("fort-colonial", color="blue", towers=2).recipe)
    press("#cue")
    if phone:
        pinch(page)
        capture(page, out, "pinch")
        page.set_viewport_size(dict(width=844, height=390))
    else:
        page.locator("canvas").press("ArrowLeft")
        page.keyboard.press("j")
    press("#in")
    page.locator("#axis").select_option("y")
    page.locator("#depth").press("ArrowLeft")
    capture(page, out, "landscape" if phone else "section")
    assert page.locator("#mm").text_content().endswith(" m")
    press("#reset")
    assert page.locator("#depth").input_value() == "1000"
    press('[data-group="home"]')
    page.locator('body[data-ready="cottage"]').wait_for()
    press('[data-value="apartments"]')
    page.locator('body[data-ready="apartments"]').wait_for()
    page.locator("#dim_width").select_option("12")
    press('[data-field="rooms"] [data-value="9"]')
    page.locator("#custom").fill("#fe1094")
    page.locator("#hex").filter(has_text="#fe1094").wait_for()
    page.wait_for_timeout(400)
    downloads(page, make("apartments", width=12, rooms=9, color="#fe1094").recipe)
    page.locator("#dim_width").select_option("8")
    page.locator("#metrics").filter(has_text="6 rooms").wait_for()
    press("#restore")
    page.locator('body[data-ready="apartments"]').wait_for()
    assert page.locator("#dim_width").input_value() == "10"
    if not phone:
        for k in ("garden", "bakery", "fort-tribal", "fort-adobe"):
            if k == "fort-tribal":
                press('[data-group="fort"]')
            press(f'#styles [data-value="{k}"]')
            page.locator(f'body[data-ready="{k}"]').wait_for()
            downloads(page, make(k).recipe)
    assert not blockers, blockers


def browser(editor, out):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            headless=True,
            args=["--disable-background-networking", "--enable-unsafe-swiftshader", "--disk-cache-size=1"],
        )
        try:
            for phone in (False, True):
                ctx = browser.new_context(
                    viewport=dict(width=390, height=844) if phone else dict(width=1350, height=864),
                    is_mobile=phone,
                    has_touch=phone,
                    offline=True,
                )
                ctx.tracing.start(screenshots=False, snapshots=False, sources=False)
                try:
                    exercise(ctx.new_page(), editor.as_uri(), phone, out)
                finally:
                    ctx.tracing.stop(path=out / ("touch.zip" if phone else "desktop.zip"))
                    ctx.close()
        finally:
            browser.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--editor", type=Path)
    parser.add_argument("--programs", action="store_true", help="Recompile every layout twice")
    parser.add_argument("--routes", action="store_true", help="Check all building routes and joint motion")
    args = parser.parse_args()
    if not args.editor and (args.programs or not args.routes):
        parser.error("Use --editor path.html, --routes or both")
    args.out.mkdir(mode=0o700, parents=True)
    if args.editor:
        browser(args.editor.absolute(), args.out)
        if args.programs:
            programs(args.editor, args.out)
    if args.routes:
        paths(args.out)


if __name__ == "__main__":
    main()
