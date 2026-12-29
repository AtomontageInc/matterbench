"""Exercise the private review UI on disposable recipes. No creator, Studio or HTTP requests."""

from __future__ import annotations

from pathlib import Path
import tempfile

from playwright.sync_api import sync_playwright

from matterfactory.editions import bookcart, coffer, fan, roadster, postbox, nightwatch
from matterfactory.factory import Factory, Plan
from matterfactory.library import Library
from matterfactory.playground import picks, playground
from matterfactory.room import gallery


def check_page(page, url, phone):
    page.set_default_timeout(12000)
    page.goto(url + "#library?ids=2,1,3,2&angle=operate")
    cards = page.locator("#cards .card")
    cards.first.wait_for()
    assert cards.evaluate_all("c=>c.map(b=>b.dataset.id)") == ["2", "1", "3"]
    assert page.locator("#angle").input_value() == "operate"
    page.wait_for_function('document.querySelector("#cards img").naturalWidth>0')
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1")
    cards.first.click()
    assert page.url.endswith("#2") and page.locator("#next").is_disabled()
    if phone:
        page.locator("#prev").tap()
    else:
        page.keyboard.press("ArrowLeft")
    assert page.url.endswith("#1")
    assert page.locator('[data-tab="operate"]').first.get_attribute("aria-pressed") == "true"
    page.locator("#prev").click()
    assert page.url.endswith("#3") and page.locator("#prev").is_disabled()
    page.locator("#nav-library").click()
    assert cards.count() == 3
    page.goto(url + "#library?q=rideable&angle=section")
    page.wait_for_function('document.querySelector("#query").value==="rideable"')
    assert cards.count() == 1 and cards.first.get_attribute("data-id") == "1"
    assert page.locator("#angle").input_value() == "section"
    page.goto(url + "#library?ids=1,2%3Csvg%3E")
    assert "Invalid edition list" in page.locator("#toast").text_content()

    page.goto(url + "#layers-1")
    page.locator("#strata button").first.wait_for()
    assert page.locator("#dialog").evaluate("d=>d.scrollWidth<=d.clientWidth+1")
    assert page.locator("#cutSheet").evaluate(
        'e=>e.getContext("2d").getImageData(0,0,e.width,e.height).data.some((v,i)=>i%4===0&&v<100)'
    )
    before = page.locator("#locus").text_content()
    sheet = page.locator("#cutSheet")
    if phone:
        sheet.tap(position={"x": 63, "y": 82})
    else:
        sheet.press("ArrowRight")
    after = page.locator("#locus").text_content()
    assert after != before
    page.locator("#cutBookmark").click()
    address = page.locator("#cutAddress").input_value()
    assert address.startswith(url + "#layers-1?part=") and "&depth=" in address
    page.locator('[data-action="close"]').click()
    page.goto(address)
    page.locator("#locus").filter(has_text=after).wait_for()
    page.locator("#cutBookmark").click()
    assert page.locator("#cutAddress").input_value() == address
    page.locator('[data-action="close"]').click()
    page.goto(url + "#view-1")
    page.wait_for_function('document.getElementById("cells")?.textContent.length>0')
    assert page.locator("#panel-error").text_content() == ""
    page.locator("#operate").click()
    page.locator("#restore").click()
    page.locator("#plane").select_option("y")
    assert page.locator("#dialog").evaluate("d=>d.scrollWidth<=d.clientWidth+1")
    page.locator("#inspectTravel").click()
    page.locator("#trackSelect").select_option("steer")
    page.locator("#nextPose").click()
    assert page.locator("#seek").input_value() == "510"
    page.locator("#bookmarkPose").click()
    link = page.locator("#poseAddress").input_value()
    assert link.startswith(url + "#view-1?at=510&track=steer&axis=y&cut=500")
    page.goto(url + "#library")
    page.locator("#dialog").wait_for(state="hidden")
    page.goto(link)
    page.locator("#seek").wait_for()
    assert page.locator("#trackSelect").input_value() == "steer"
    assert page.locator("#seek").input_value() == "510"
    assert page.locator("#depth").input_value() == "500"
    page.locator("#inspectTravel").click()
    assert page.locator("#operate").is_visible()
    page.goto(url + "#ride-1")
    page.locator("#testTrack").wait_for()
    assert page.url.endswith("#ride-1")
    assert page.locator("#dialog").evaluate("d=>d.scrollWidth<=d.clientWidth+1")
    assert page.locator("#rideRoom button").evaluate_all(
        """els=>els.every(e=>{
         const r=e.getBoundingClientRect();
         return r.width>=40 && r.height>=40 && r.left>=0 && r.right<=innerWidth &&
          r.top>=0 && r.bottom<=innerHeight
        })"""
    )
    for selector, key in [("trackSound", "m"), ("board", "e"), ("trackCue", "j"), ("trackView", "o")]:
        if phone:
            page.locator("#" + selector).tap()
        else:
            page.keyboard.press(key)
    page.wait_for_function('document.getElementById("board").textContent==="Step off"')
    assert page.locator("#trackSound").get_attribute("aria-pressed") == "true"
    assert page.locator("#trackView").text_content() == "Follow"
    if phone:
        page.locator("#board").tap()
        page.locator("#trackReset").tap()
    else:
        page.keyboard.press("e")
        page.keyboard.press("r")
    assert page.locator("#board").text_content() == "Ride"
    assert page.locator("#trackView").text_content() == "Overview"
    page.goto(url + "#view-1")
    page.locator("#operate").wait_for()
    assert page.locator("#testTrack").count() == 0
    assert not page.locator("#dialog").evaluate("d=>d.classList.contains('track')")
    page.goto(url + "#library")
    page.locator("#dialog").wait_for(state="hidden")
    assert cards.count() == 6


def check_cart(page, url, phone):
    page.goto(url + "#ride-5")
    page.get_by_role("group", name="Handcart preview").wait_for()
    assert page.locator("#dialog").evaluate("d=>d.scrollWidth<=d.clientWidth+1")
    for selector, key, label in [
        ("board", "e", "Let go"),
        ("trackCue", "j", "Close"),
        ("board", "e", "Push"),
        ("trackCue", "j", "Open"),
        ("board", "e", "Let go"),
        ("trackReset", "r", "Reset"),
    ]:
        if phone:
            page.locator("#" + selector).tap()
        else:
            page.keyboard.press(key)
        if key == "r":
            selector, label = "board", "Push"
        page.wait_for_function(
            "([id,text])=>document.getElementById(id).textContent===text",
            arg=[selector, label],
        )
    assert page.locator("#trackCue").text_content() == "Open"


def check_dials(page, url, phone):
    page.goto(url + "#view-4")
    score = page.locator("#roundScore")

    def hit(button, key):
        if phone:
            page.locator(button).tap()
        else:
            page.keyboard.press(key)

    score.filter(has_text="Dial 1 · 0/3").wait_for()
    page.locator("#inspectTravel").click()
    assert score.is_hidden()
    page.keyboard.press("e")
    page.keyboard.press("j")
    page.locator("#inspectTravel").click()
    score.filter(has_text="Dial 1 · 0/3").wait_for()
    for dial, count in enumerate((2, 1, 3), 1):
        if dial > 1:
            hit("#cue", "j")
            score.filter(has_text=f"Dial {dial} · {dial - 1}/3").wait_for()
        for click in range(count):
            hit("#operate", "e")
            up = dial - int(click + 1 < count)
            score.filter(has_text="Delivered!" if up == 3 else f"Dial {dial} · {up}/3").wait_for()
            if up == 1 and dial == 1:
                page.locator("#inspectTravel").click()
                page.locator("#previousPose").click()
                page.locator("#inspectTravel").click()
                score.filter(has_text="Dial 1 · 1/3").wait_for()
    assert page.locator("#operate").is_disabled() and page.locator("#cue").is_disabled()
    hit("#restore", "r")
    score.filter(has_text="Dial 1 · 0/3").wait_for()
    assert page.locator("#operate").is_enabled() and page.locator("#cue").is_enabled()


def check_scope(page, url, phone):
    page.goto(url + "#view-6")
    score = page.locator("#roundScore")

    def hit(button, key):
        if phone:
            page.locator(button).tap()
        else:
            page.keyboard.press(key)

    score.filter(has_text="0/3").wait_for()
    hit("#ocular", "o")
    assert page.locator("#reticle").is_visible()
    for i, key in enumerate("eeejejeej"):
        hit("#operate" if key == "e" else "#cue", key)
        if i < 8:
            page.locator("#operate:enabled").wait_for()
        if i == 3:
            score.filter(has_text="1/3 stars · Right 24° · Up 18° · On star").wait_for()
            hit("#ocular", "o")
            assert not page.locator("#reticle").is_visible()
    score.filter(has_text="Survey complete").wait_for()
    assert page.locator("#cue").is_disabled() and page.locator("#operate").is_disabled()
    hit("#restore", "r")
    score.filter(has_text="0/3").wait_for()
    assert page.locator("#operate").is_enabled() and page.locator("#cue").is_enabled()
    page.locator("#inspectTravel").click()
    page.locator("#trackSelect").select_option("tilt")
    assert "18°" in page.locator("#poseLabel").text_content()
    assert not page.locator("#ocular").is_visible()


def check_choices(page, lib, file, phone):
    page.goto(file.as_uri())
    cards = page.locator("#cards .play-item")
    cards.first.wait_for()
    assert cards.count() == 3 and page.locator("#savePicks").is_disabled()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1")
    page.locator('[data-filter="Rides"]').click()
    assert cards.count() == 1
    choice = cards.locator('[data-action="pick"]')
    if phone:
        choice.tap()
    else:
        choice.click()
    assert choice.get_attribute("aria-pressed") == "true"
    page.locator('[data-filter="Picks"]').click()
    assert cards.count() == 1
    with page.expect_download() as downloaded:
        page.locator("#savePicks").click()
    preview = picks(lib, downloaded.value.path())
    assert len(preview) == 1 and preview[0]["action"] == "would keep" and preview[0]["id"] == 1
    assert not lib.get(1)["reviews"]
    choice.click()
    assert not cards.count() and page.locator("#savePicks").is_disabled()


def main():
    with tempfile.TemporaryDirectory() as temp:
        lib = Library(Path(temp) / "gallery")
        for design in (roadster, coffer, fan, postbox, bookcart, nightwatch):
            i = lib.enqueue(author="import", design=design(0))
            job = Factory(lib).run(Plan(author="import", only=i))[0]
            assert job["status"] == "ready", job["error"]
        url = gallery(lib).as_uri()
        samples = Path(temp) / "samples.html"
        playground(lib, samples, [1, 2, 3])
        with sync_playwright() as pw:
            browser = pw.chromium.launch(
                headless=True, args=["--disable-background-networking", "--enable-unsafe-swiftshader"]
            )
            try:
                for width, height in [(1365, 920), (390, 844), (844, 390)]:
                    phone = width < 1000
                    page = browser.new_page(
                        viewport=dict(width=width, height=height),
                        has_touch=phone,
                        is_mobile=phone,
                        offline=True,
                    )
                    errors = []
                    page.on("pageerror", lambda e: errors.append(str(e)))
                    page.on("request", lambda r: errors.append(r.url) if r.url.startswith("http") else None)
                    check_page(page, url, phone)
                    check_dials(page, url, phone)
                    check_cart(page, url, phone)
                    check_scope(page, url, phone)
                    check_choices(page, lib, samples, phone)
                    page.close()
                    assert not errors, errors[:3]
                    print(
                        width,
                        height,
                        "Selection, recipe motion, cut links, riding, carts, dials, telescope and picks passed",
                    )
            finally:
                browser.close()


if __name__ == "__main__":
    main()
