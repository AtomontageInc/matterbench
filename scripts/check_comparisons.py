"""Exercise the comparison site on loopback or check the published HTTPS deployment."""

import argparse
from contextlib import contextmanager
from http.server import ThreadingHTTPServer
from itertools import combinations
from pathlib import Path
import re
import runpy
import threading
from urllib.parse import urlsplit
from xml.etree import ElementTree

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
HOST = "https://bench.virtualmatter.ai"
NAV = ["Models", "Harnesses", "Platforms", "Effort", "Instructions"]
MODELS = {
    "astra": "GPT-6.3 Astra",
    "opus": "Claude Opus 5.6",
    "sonnet": "Claude Sonnet 5.6",
    "fable": "Claude Fable 5.2",
    "nemo": "NemoChonk-Nano",
}
WIDTHS = ((1440, 940), (1024, 768), (844, 390), (390, 844), (320, 710))


@contextmanager
def serve():
    preview = runpy.run_path(str(ROOT / "website/preview.py"))
    pages = preview["build_current"]()
    assert "data/iterations.json" in pages and "data/worlds.json" in pages

    class Quiet(preview["handler"](pages, {}, True)):
        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Quiet) as server:
        background = threading.Thread(target=server.serve_forever, daemon=True)
        background.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            background.join()


def confirm_navigation(page, path, response):
    """Firefox and WebKit can expose a cache revalidation on a repeat visit."""
    assert response is not None, (path, "missing response")
    assert urlsplit(page.url).path == path, (path, page.url)
    if response.status == 304:
        # Verify the same address independently of the browser cache. Never accept a
        # redirect, an empty reply or a stale tab displaying a different comparison.
        fresh = page.request.get(path, max_redirects=0)
        try:
            assert fresh.status == 200 and fresh.body(), (path, fresh.status)
        finally:
            fresh.dispose()
    else:
        assert response.status == 200, (path, response.status)
    canonical = page.locator('link[rel="canonical"]').get_attribute("href")
    assert canonical == HOST + path, (path, canonical)


def open_page(page, path):
    confirm_navigation(page, path, page.goto(path))
    expect(page.locator("nav a")).to_have_text(NAV)
    expect(page.locator(".compare-label")).to_have_text("Compare:")
    expect(page.get_by_role("navigation", name="Compare:")).to_have_count(1)
    peer = page.locator("header").get_by_role("link", name="MatterLibrary")
    expect(peer).to_be_visible()
    expect(peer).to_have_attribute("href", "https://library.virtualmatter.ai/")
    expect(page.locator("main h1")).to_have_count(1)
    page.evaluate("async () => { await document.fonts.load('17px Public'); await document.fonts.ready; }")
    assert page.evaluate('document.fonts.check("17px Public")')
    # Pictures below the fold load on demand. Request them all before checking.
    page.evaluate("""async () => {
      const waiting = [...document.querySelectorAll('img[loading="lazy"]')];
      waiting.forEach(i => { i.loading = "eager"; });
      await Promise.all(waiting.map(i => i.decode()));
    }""")
    assert page.locator("img").evaluate_all("imgs => imgs.every(i=>i.complete && i.naturalWidth>0)"), path


def layout(page, sizes=WIDTHS):
    for w, h in sizes:
        page.set_viewport_size(dict(width=w, height=h))
        problem = page.evaluate("""() => {
          const fits = el => {
            // Firefox retains a stale box inside closed details. Test it once expanded.
            if (el.matches(".results-table") && el.closest("details:not([open])")) return true;
            const box=el.getBoundingClientRect();
            return !box.width || box.x >= -1 && box.right <= innerWidth+1;
          };
          const issues=[];
          if (document.documentElement.scrollWidth > innerWidth+1) issues.push("page overflows");
          const bar=document.querySelector("header").getBoundingClientRect().bottom;
          if ([...document.querySelectorAll("nav a")].some(el=>el.getBoundingClientRect().bottom > bar+1))
            issues.push("tabs leave the header");
          for (const el of document.querySelectorAll("nav a, .compare-label, .links, .toolbar, .cards, .badge, .view, .settings summary, .task-links a, .facts, .version, .results-table, .stats")) {
            if (!fits(el)) issues.push(el.className || el.textContent);
          }
          for (const pair of document.querySelectorAll(".cards")) {
            const rows=[...pair.querySelectorAll(".result .view")].map(v=>v.getBoundingClientRect()).filter(b=>b.width);
            const stacked=innerWidth<=970 && pair.closest(".models:not([data-pair])");
            if (!stacked && rows.some(b => Math.abs(b.top-rows[0].top)>1.5 || Math.abs(b.bottom-rows[0].bottom)>1.5))
              issues.push(["misaligned cards",rows.map(r=>[r.top,r.bottom])]);
            const spills=[...pair.querySelectorAll(".facts, .stats, .result-head, .outcome, .version")].filter(
              e=>e.clientWidth && e.scrollWidth > e.clientWidth+1);
            if (spills.length) issues.push(spills.map(el=>el.className+" "+el.textContent.trim().slice(0,55)));
            // After a resize WebKit can retain the previous intrinsic size of square grid items.
            for (const grid of pair.querySelectorAll(".version .blocks")) {
              const edge=grid.getBoundingClientRect();
              const cells=[...grid.children].map(c=>c.getBoundingClientRect());
              if (cells.length!==49 || cells.some(c=>c.width<1 || Math.abs(c.width-c.height)>1 ||
                  c.left<edge.left-1 || c.right>edge.right+1 || c.top<edge.top-1 || c.bottom>edge.bottom+1))
                issues.push("tool squares missing or clipped");
            }
          }
          return issues;
        }""")
        assert not problem, (page.url, w, problem)


def navigation(page):
    open_page(page, "/")
    expect(page.locator("nav [aria-current]")).to_have_text("Models")
    expect(page.locator(".model-grid article h2")).to_have_text(list(MODELS.values()))
    page.locator('nav a[href="/instructions/"]').click()
    expect(page.locator("nav [aria-current]")).to_have_text("Instructions")
    for mode in ("first", "arrival", "overview"):
        select_frame(page, mode)
    for position in (0, 1):
        photo = page.locator("article .shot").nth(position)
        photo.click()
        expect(page.locator("dialog img")).to_have_attribute("src", re.compile(r"/overview\.jpg$"))
        page.keyboard.press("Escape")
        expect(page.locator("dialog")).to_be_hidden()
    page.locator(".settings summary").click()
    expect(page.locator(".settings")).to_contain_text("30-minute")
    page.locator(".task-links a").last.click()
    expect(page.locator("h1")).to_have_text("Fishing village")
    expect(page.locator(".cards .badge")).to_have_text(["9/10 verified", "9/10 verified"])
    expect(page.locator(".cards")).to_contain_text("Time limit")
    for tab in ("model", "platform", "model"):
        page.locator(f'nav a[href="/{tab}/village/"]').click()
        expect(page.locator(".task-links [aria-current]")).to_have_text("Fishing village")
        expect(page.locator('[data-case="astra-village"]')).to_have_count(1)
    page.locator('.task-links a[href="/model/"]').click()
    for label, axis in zip(NAV, ("model", "harness", "platform", "effort", "instructions"), strict=True):
        page.get_by_role("navigation").get_by_text(label, exact=True).click()
        expect(page.locator("nav [aria-current]")).to_have_text(label)
        if axis == "harness":
            # The preceding model switch finished on the knocker, which has a
            # context experiment but no capture-timing pair.
            assert urlsplit(page.url).path == "/harness/context/knocker/"
            expect(page.locator(".context-pair h1")).to_contain_text("Brass octopus")
            page.locator('.harness-switch a[href="/harness/"]').click()
            expect(page.locator(".harness-switch [aria-current]")).to_have_text("Capture timing")
        assert urlsplit(page.url).path == f"/{axis}/"
        if axis == "platform":
            expect(page.locator("h1")).to_have_text("Virtual Matter 79 vs 80")
            for old, task in (("l02", "lighthouse"), ("v03", "village")):
                page.set_viewport_size(dict(width=1280, height=820))
                if task == "village":
                    page.locator('.task-links a[href="/platform/village/"]').click()
                expect(page.locator(".platform-pair .settings")).to_contain_text("GPT-6.3 Astra")
                expect(page.locator(".platform-pair article h2")).to_have_text(
                    ["Iteration 79", "Iteration 80"]
                )
                articles = page.locator('.platform-pair article[data-author="astra"]')
                expect(articles).to_have_count(2)
                expect(articles.locator(".detail-note")).to_have_text(
                    ["17 of 49 voxel tools", "49 of 49 voxel tools"]
                )
                expect(articles.first).to_have_attribute("data-case", old)
                expect(articles.last).to_have_attribute("data-case", "astra-" + task)
                for step in ("walk", "first", "overview", "player"):
                    select_frame(page, step)
                expand_results(page)
                layout(page)
            page.locator('.task-links a[href="/platform/tools/"]').click()
            expect(page.locator(".version h2")).to_have_text(["Iteration 79", "Iteration 80"])
            expect(page.locator(".version .total b")).to_have_text(["17", "49"])
            expect(page.locator(".scan svg")).to_have_count(2)
            expect(page.locator(".scan h3")).to_have_text(["Cylinder cutout", "Torus brush"])
            for name, count in (("new", 5), ("shared", 2), ("all", 7)):
                page.locator(f"[data-filter={name}]").click()
                expect(page.locator("tr[data-group]:visible")).to_have_count(count)
            page.get_by_text("Rings, arcs and profiles", exact=True).click()
            expect(page.get_by_text("Shape.Torus", exact=True)).to_be_visible()
            layout(page)
        elif axis == "model":
            models(page)
        elif axis == "effort":
            for task in ("lighthouse", "village"):
                if task == "village":
                    page.locator('.task-links a[href="/effort/village/"]').click()
                expect(page.locator(".effort-pair .settings")).to_contain_text("GPT-6.3 Astra")
                cards = page.locator('.effort-pair article[data-author="astra"]')
                expect(cards.locator("h2")).to_have_text(["Medium effort", "High effort"])
                expect(cards.first).to_have_attribute("data-case", "medium-" + task)
                expect(cards.first.get_by_text("Interrupted", exact=True)).to_be_visible()
                expect(cards.last.get_by_text("Interrupted", exact=True)).to_have_count(0)
                expect(cards.last.get_by_text("Completed", exact=True)).to_be_visible()
                expect(cards.last).to_have_attribute("data-case", "astra-" + task)
                for step in ("walk", "first", "overview", "player"):
                    select_frame(page, step)
                expand_results(page)
                expect(page.locator(".results-table thead th")).to_have_text(
                    ["Requirement", "Medium", "High"]
                )
                layout(page)
            page.get_by_text("Door knocker", exact=True).click()
            expect(page.locator(".single-note")).to_contain_text("Unverified")
            page.get_by_text("Trial and motion trace").click()
            expect(page.locator("h1")).to_contain_text("Brass octopus")
        else:
            expect(page.locator(".play-world")).to_have_count(2)
            for link in page.locator(".play-world").all():
                assert urlsplit(link.get_attribute("href")).hostname == "play.virtualmatter.ai"
            for detail in page.locator("details.vm-details summary").all():
                detail.click()
            layout(page)
            select_frame(page, "arrival")
    print("Navigation, iteration filters, matched poses, zoom, trials and evidence passed.")


def select_frame(page, frame):
    button = page.locator("[data-pose=" + frame + "]")
    button.click()
    expect(button).to_have_attribute("aria-pressed", "true", timeout=15000)
    page.wait_for_function(
        """name => {
          const photos = [...document.querySelectorAll("img.shot")];
          return photos.length && photos.every(i => i.complete && i.naturalWidth>0 &&
            i.src.endsWith("/"+name+".jpg") && i.src===i.closest("[data-case]").querySelector("a.enlarge").href);
        }""",
        arg=frame,
    )
    expect(page.locator(".view-status")).to_be_hidden()


def models(page):
    """Keep the original builds visible and switch the model pair on a phone."""
    for task in ("lighthouse", "village", "knocker"):
        page.set_viewport_size(dict(width=1440, height=920))
        if task != "lighthouse":
            page.locator(f'.task-links a[href="/model/{task}/"]').click()
        cards = page.locator(".model-grid article")
        expect(cards.locator("h2")).to_have_text(list(MODELS.values()))
        expect(cards.nth(1)).to_contain_text("Claude Code")
        expect(cards.nth(2)).to_contain_text("Claude Code")
        expect(cards.nth(3)).to_contain_text("Claude Code")
        expect(cards.nth(3)).to_have_attribute("data-author", "fable")
        expect(cards.nth(4)).to_contain_text("95B-A7B")
        expect(cards.nth(4).locator("dd")).to_have_text(["160/160", "0", re.compile(r"\d+m \d\ds")])
        expect(page.locator(".models .unavailable")).to_have_count(0)
        expect(cards.first).to_contain_text("Virtual Matter 80")
        selector = page.get_by_label("Models to compare")
        expect(selector).to_be_visible()
        choices = ["-".join(pair) for pair in combinations(MODELS, 2)]
        expect(selector.locator("option")).to_have_count(11)
        assert selector.locator("option").evaluate_all("opts => opts.map(o=>o.value)") == ["all", *choices]
        for choice in choices:
            selector.select_option(choice)
            visible = page.locator(".model-grid article:visible")
            expect(visible).to_have_count(2)
            assert visible.evaluate_all("cards => cards.map(c=>c.dataset.author)") == choice.split("-")
            assert urlsplit(page.url).query == "pair=" + choice
            within_claude = choice in ("opus-sonnet", "opus-fable", "sonnet-fable")
            expect(page.locator("[data-session-pair]:not([hidden])")).to_have_count(int(within_claude))
            if within_claude:
                expect(page.locator(".compare-tools > p")).to_contain_text("Claude Code")
                expected = page.locator(f'[data-session-pair="{choice}"]')
                expect(expected).to_have_count(1)
                expect(expected).to_contain_text("2.1.357")
            else:
                expect(page.locator(".compare-tools > p")).to_contain_text("Different coding tools")
            layout(page, ((1440, 920), (1024, 768)))
        selector.select_option("all")
        expect(page.locator(".model-grid article:visible")).to_have_count(len(MODELS))
        page.set_viewport_size(dict(width=1440, height=920))
        if task != "knocker":
            expect(cards.first).to_have_attribute("data-case", "astra-" + task)
        for i in (1, 2, 3, 4):
            expect(cards.nth(i)).to_contain_text("Virtual Matter 80")
        expect(page.locator(".single-note")).to_have_count(0)
        if task != "knocker":
            pending = cards.nth(2).get_by_text("Host unavailable", exact=True).count()
            if pending:
                assert task == "lighthouse"
                expect(cards.nth(2)).to_contain_text("No host score")
                expect(cards.nth(2).locator(".play-world[target]")).to_have_count(0)
                expect(cards.nth(2).locator("[data-replay-badge]")).to_be_visible()
            modes = ("walk", "first", "overview", "player")
            for name in modes:
                select_frame(page, name)
                if pending:
                    local = name in ("player", "walk")
                    label = cards.nth(2).locator("[data-replay-badge]")
                    if local:
                        expect(label).to_be_visible()
                    else:
                        expect(label).to_be_hidden()
                    key = "cinder-replay" if local else "sonnet-lighthouse"
                    shot = cards.nth(2).locator(".shot")
                    expect(shot).to_have_attribute("src", re.compile(f"/media/vm/{key}/{name}[.]jpg$"))
                    assert ("local Studio replay" in shot.get_attribute("alt")) == local
                    shot.click()
                    expect(page.locator("dialog img")).to_have_attribute("src", shot.get_attribute("src"))
                    page.keyboard.press("Escape")
            for link in page.locator(".play-world[target]").all():
                assert urlsplit(link.get_attribute("href")).hostname == "play.virtualmatter.ai"
            cards.nth(1).locator(".shot").click()
            expect(page.locator("dialog img")).to_have_attribute(
                "src", re.compile("/" + modes[-1] + r"\.jpg$")
            )
            page.keyboard.press("Escape")
            expect(page.locator("dialog")).to_be_hidden()
            for frame in cards.locator(".end-frame").all():
                expect(frame).to_have_attribute("src", re.compile(r"/end\.jpg$"))
                frame.click()
                expect(page.locator("dialog img")).to_have_attribute("src", re.compile(r"/end\.jpg$"))
                page.keyboard.press("Escape")
                expect(page.locator("dialog")).to_be_hidden()
        for missing in page.locator(".model-grid [data-reveal]").all():
            missing.click()
            expect(page.locator("#results")).to_have_attribute("open", "")
            expect(page.locator("#results summary")).to_be_focused()
            page.locator("#results summary").click()
        layout(page)
        for choice in choices:
            selector.select_option(choice)
            visible = page.locator(".model-grid article:visible")
            expect(visible).to_have_count(2)
            assert visible.evaluate_all("cards => cards.map(c=>c.dataset.author)") == choice.split("-")
            layout(page, ((320, 690), (390, 844)))
        page.set_viewport_size(dict(width=1440, height=920))
        expect(selector.locator('option[value="all"]')).to_be_enabled()
        selector.select_option("all")
        expect(page.locator(".model-grid article:visible")).to_have_count(len(MODELS))
        if task == "knocker":
            section = page.locator(".models")
            # A hidden recording must not provide a player for a stills-only pair.
            selector.select_option("opus-nemo")
            expect(section.locator("[data-play]")).to_be_hidden()
            expect(section.locator(".playback")).to_be_hidden()
            opus = section.locator('[data-author="opus"]')
            for name in ("profile", "held", "released", "front"):
                kind = "png" if name in ("held", "released") else "jpg"
                section.locator(f"[data-view={name}]").click()
                suffix = re.compile(rf"/{name}\.{kind}$")
                expect(opus.locator(".shot")).to_have_attribute("src", suffix)
                opus.locator(".enlarge").click()
                expect(page.locator("dialog img")).to_have_attribute("src", suffix)
                page.keyboard.press("Escape")
            expect(section.locator(".plot .legend:visible")).to_have_count(1)
            selector.select_option("opus-sonnet")
            expect(section.locator(".plot .legend:visible")).to_have_count(2)
            section.locator(".graph input").fill("106")
            expect(section.locator(".graph input")).to_have_attribute(
                "aria-valuetext", re.compile("Opus .*Sonnet")
            )
            assert "Astra" not in section.locator(".graph input").get_attribute("aria-valuetext")
            selector.select_option("all")
            expect(section.locator(".plot .legend:visible")).to_have_count(cards.locator(".shot").count())
            film(page, section, count=section.locator("[data-trace]").count())
        else:
            expand_results(page)
    expect(page.locator('nav a[href="/effort/knocker/"]')).to_have_count(1)
    print("Three briefs, session labels, model pairs, controls, captures and evidence checked.")


def context_pair(page):
    """The same ordinal and brief drive both context panels, even after one run ends."""
    for suffix in ("", "village/", "knocker/"):
        page.set_viewport_size(dict(width=1440, height=920))
        open_page(page, "/model/" + suffix)
        page.get_by_role("link", name="Compare 24K vs 128K").click()
        target = "/harness/context/" + suffix
        expect(page).to_have_url(re.compile(re.escape(target) + "$"))
        page.wait_for_load_state()  # A key pressed while the page is loading can be lost.
        expect(page.locator(".harness-switch [aria-current]")).to_have_text("Context size")
        cards = page.locator("[data-context]")
        expect(cards.locator("h2")).to_have_text(["24K context", "128K context"])
        expect(cards.locator(".response-grid i")).to_have_count(320)
        expect(cards.locator(".step-readout")).to_have_count(2)
        slider = page.locator("#response")
        expect(slider).to_have_value("1")
        slider.press("End")
        expect(page.locator(".step-index")).to_have_text("160")
        expect(cards.first.locator(".step-readout")).to_contain_text("input tokens")
        if cards.last.locator(".step-unused").count():
            expect(cards.last.locator(".step-readout")).to_have_text("No reply at this step")
        slider.press("Home")
        expect(cards.locator(".current")).to_have_count(2)
        for card, number in zip(cards.all(), (5, 11), strict=True):
            card.locator(".response-grid i").nth(number - 1).click()
            expect(slider).to_have_value(str(number))
            for panel in cards.all():
                selected = panel.locator(".current")
                expect(selected).to_have_attribute("title", re.compile(f"^{number} · "))
                expect(panel.locator(".step-readout")).to_have_text(
                    selected.get_attribute("title").split(" · ", 1)[1]
                )
        limit = cards.last.locator(".step-limit")
        if limit.count():
            limit.first.click()
            expect(cards.last.locator(".step-readout")).to_contain_text("Reply cut off")
        layout(page)
        if suffix == "knocker/":
            expect(page.locator(".context-frame")).to_have_count(0)
        else:
            expect(page.locator(".context-frame")).to_have_count(2)
            for image in page.locator(".context-frame").all():
                image.locator(".enlarge").click()
                expect(page.locator("dialog img")).to_have_attribute(
                    "src", image.locator("img").evaluate("img => img.src")
                )
                page.keyboard.press("Escape")
        page.locator(".vm-details summary").click()
        expect(page.locator(".vm-details td a[download]")).to_have_count(2)
        layout(page)
        page.locator(".harness-switch a").first.click()
        expect(page.locator(".harness-switch [aria-current]")).to_have_text("Capture timing")
        if suffix != "knocker/":
            page.locator(".harness-switch a").last.click()
            expect(page.locator(".step-control")).to_be_visible()
            assert urlsplit(page.url).path == target
    print(
        "Three matched context comparisons, keyboard and pointer selection, images and downloads checked."
    )


def claude_pair(page):
    """A shared Claude comparison should persist when the reader switches briefs or rotates."""
    page.set_viewport_size(dict(width=390, height=844))
    page.goto("/model/?pair=opus-sonnet")
    selector = page.get_by_label("Models to compare")
    for path in ("/model/", "/model/village/", "/model/knocker/"):
        if path != "/model/":
            page.locator(f'.task-links a[href="{path}?pair=opus-sonnet"]').click()
        expect(selector).to_have_value("opus-sonnet")
        expect(page.locator(".compare-tools > p")).to_contain_text("Claude Code")
        expect(page.locator(".model-grid article:visible h2")).to_have_text(
            ["Claude Opus 5.6", "Claude Sonnet 5.6"]
        )
        page.locator("#results summary").click()
        expect(page.locator("#results p[data-model-index]:visible b")).to_have_text(["Opus", "Sonnet"])
        page.get_by_text("What stayed the same?", exact=True).click()
        expect(page.locator("[data-claude-pair]")).to_be_visible()
        expect(page.locator("[data-mixed-pair]")).to_be_hidden()
        for i in (3, 4):
            expect(page.locator(f"[data-model-index='{i}']:visible")).to_have_count(0)
        if path != "/model/knocker/":
            expect(page.locator("#results thead th:visible")).to_have_text(
                ["Requirement", "Opus", "Sonnet"]
            )
            phones = page.locator("#results .phone-views a:visible")
            pending = page.get_by_text("Host unavailable", exact=True).count()
            expect(phones).to_have_count(4)
            if pending:
                expect(
                    page.locator("#results td:visible").get_by_text("Local replay", exact=True)
                ).to_have_count(1)
                expect(phones.nth(2)).to_have_attribute("href", "/media/vm/cinder-replay/portrait.jpg")
                expect(phones.nth(3)).to_have_attribute("href", "/media/vm/cinder-replay/landscape.jpg")
            elif path == "/model/":
                for i, pose in enumerate(("portrait", "landscape"), start=2):
                    expect(phones.nth(i)).to_have_attribute(
                        "href", f"/media/vm/sonnet-lighthouse/{pose}.jpg"
                    )
                expect(page.locator("#results")).to_contain_text("27/29 presses")
            for i, pose in enumerate(("portrait", "landscape")):
                phones.nth(i).click()
                expect(page.locator("dialog img.phone-view")).to_have_attribute(
                    "src", re.compile("/" + pose + r"\.jpg$")
                )
                page.keyboard.press("Escape")
                expect(phones.nth(i)).to_be_focused()
        for colleague in ("sonnet", "opus"):
            choice = colleague + "-fable"
            selector.select_option(choice)
            expect(page.locator(".model-grid article:visible h2")).to_have_text(
                [MODELS[colleague], MODELS["fable"]]
            )
            expect(page.locator("[data-session-pair]:visible")).to_have_count(1)
            note = page.locator(f'[data-session-pair="{choice}"]')
            expect(note).to_be_visible()
            expect(page.locator('a[href="/data/fable.json"]')).to_be_visible()
            expect(page.locator("#results p[data-model-index]:visible b")).to_have_text(
                [colleague.title(), "Fable"]
            )
            if path != "/model/knocker/":
                expect(page.locator("#results thead th:visible")).to_have_text(
                    ["Requirement", colleague.title(), "Fable"]
                )
                if colleague == "sonnet":
                    expect(note).to_contain_text("regions matched")
                    expect(note).to_contain_text("patches differed")
                else:
                    expect(note).to_contain_text("regions differed")
                expect(page.locator("#results .phone-views a:visible")).to_have_count(4)
            layout(page, ((390, 844), (844, 390), (1360, 820)))
            expect(selector).to_have_value(choice)
            assert urlsplit(page.url).query == "pair=" + choice
        selector.select_option("opus-sonnet")
        layout(page, ((390, 844), (844, 390), (1360, 820)))
        expect(selector).to_have_value("opus-sonnet")
        assert urlsplit(page.url).query == "pair=opus-sonnet"
    page.goto("/model/?pair=opus-opus")
    expect(selector).to_have_value("all")
    expect(page.locator(".model-grid article:visible")).to_have_count(len(MODELS))
    print("Shareable Opus, Sonnet and Fable comparisons stayed aligned on all three briefs.")


def interrupted_frame(browser, base):
    """Keep both initial pictures visible when only one new frame arrives."""
    assert urlsplit(base).hostname == "127.0.0.1"
    with browser.new_context(base_url=base) as context:
        page = context.new_page()
        open_page(page, "/instructions/")
        photos = page.locator("article .shot")
        expect(photos).to_have_count(2)
        page.route("**/l02/arrival.jpg", lambda route: route.abort(), times=1)
        page.locator("[data-pose=arrival]").click()
        expect(page.locator(".view-status")).to_be_visible()
        assert photos.evaluate_all("imgs => imgs.every(i=>i.src.endsWith('/overview.jpg'))")
        expect(page.locator("[data-pose=overview]")).to_have_attribute("aria-pressed", "true")
        select_frame(page, "arrival")
        page.evaluate("""() => ['arrival','first','overview'].forEach(
            name=>document.querySelector('[data-pose='+name+']').click())""")
        expect(page.locator("[data-pose=overview]")).to_have_attribute("aria-pressed", "true")
        assert photos.evaluate_all("imgs => imgs.every(i=>i.src.endsWith('/overview.jpg'))")
    print("Interrupted frame, retry and rapid view changes kept both sides aligned.")


def chart(section):
    slider = section.locator(".plot input")
    slider.focus()
    slider.press("Home")
    expect(slider).to_have_value("0")
    expect(slider).to_have_attribute("aria-valuetext", re.compile(r"^-0\.40 s, .+°"))
    slider.press("ArrowRight")
    expect(slider).to_have_value("1")
    slider.press("End")
    assert int(slider.input_value()) in (238, 239, 240)
    assert "°" in section.locator(".legends").inner_text()


def film(page, section, count):
    assert 1 <= count <= 3
    videos = section.locator("video")
    expect(videos).to_have_count(count)
    section.locator("[data-view=profile]").click()
    expect(section.locator("[data-view=profile]")).to_have_attribute("aria-pressed", "true")
    button = section.locator("[data-play]")
    button.click()
    expect(button).to_have_text("Pause")
    page.wait_for_function(
        """n=>{
          const films=[...document.querySelectorAll('article video:not([hidden])')];
          return films.length===n && films.every(v=>v.currentTime>0.15 && !v.paused);
        }""",
        arg=count,
        timeout=20000,
    )
    button.click()
    assert videos.evaluate_all("vs=>vs.every(v=>v.paused && v.duration>1)")
    bar = section.locator(".playback")
    speed = bar.locator("[data-speed]")
    for label in ("0.5×", "0.25×", "1×"):
        speed.click()
        expect(speed).to_have_text(label)
    seek = bar.locator("input")
    seek.fill("540")
    fractions = videos.evaluate_all("vs=>vs.map(v=>v.currentTime/Math.max(...vs.map(x=>x.duration)))")
    assert all(abs(n - 0.54) < 0.04 for n in fractions), fractions
    section.locator(".enlarge").first.click()
    expect(page.locator("dialog video[controls]")).to_be_visible()
    page.keyboard.press("Escape")
    expect(page.locator("dialog video")).to_have_count(0)
    bar.locator("[data-restart]").click()
    expect(button).to_have_text("Replay", timeout=20000)
    assert videos.evaluate_all("vs=>vs.every(v=>v.ended || v.duration-v.currentTime<.005)")
    button.click()
    page.wait_for_function(
        "() => [...document.querySelectorAll('article video:not([hidden])')].every(v=>!v.paused && v.currentTime>.05)"
    )
    section.locator("[data-view=front]").click()
    expect(videos.first).to_be_hidden()
    assert videos.evaluate_all("vs=>vs.every(v=>v.paused)")
    expect(section.locator(".play-issue")).to_be_hidden()


def showcase(page):
    """Farm poses, prop pictures and the searchable catalogue."""
    page.set_viewport_size(dict(width=1440, height=920))
    open_page(page, "/model/")
    page.locator('.task-links a[href="/model/farm/"]').click()
    expect(page.locator(".model-grid article h2")).to_have_text(
        ["GPT-6.3 Astra", "Claude Opus 5.6", "Claude Sonnet 5.6"]
    )
    expect(page.locator(".model-grid .play-world")).to_have_count(3)
    for step in ("overview", "barn", "cow", "eating", "arrival"):
        select_frame(page, step)
    page.locator("#results summary").click()
    expect(page.locator("#results tbody tr")).to_have_count(14)
    page.locator(".phone-views a").first.click()
    expect(page.locator("dialog img.phone-view")).to_be_visible()
    page.keyboard.press("Escape")
    layout(page)

    page.set_viewport_size(dict(width=1440, height=920))
    page.locator('.task-links a[href="/model/props/"]').click()
    expect(page.locator(".prop-row .prop-four img")).to_have_count(24)
    expect(page.locator(".prop-four img")).to_have_count(29)
    expect(page.locator(".no-prop")).to_have_count(1)
    expect(page.locator(".score-four h3")).to_have_count(4)
    first = page.locator(".prop-four a").first
    drawn, engine = (first.get_attribute(f"data-{kind}") for kind in ("drawn", "engine"))
    page.get_by_role("button", name="In the engine", exact=True).click()
    expect(first.locator("img")).to_have_attribute("src", engine)
    page.get_by_role("button", name="Drawing", exact=True).click()
    first.click()
    expect(page.locator("dialog img")).to_have_attribute("src", drawn)
    page.keyboard.press("Escape")
    expect(page.locator("dialog")).to_be_hidden()

    page.locator('.task-links a[href="/model/catalogue/"]').click()
    ready = page.locator("[data-catalogue][data-ready]")
    expect(ready).to_have_count(1)
    expect(page.locator(".prop:visible")).to_have_count(222)
    page.get_by_label("Search props").fill("tram car")
    expect(page.locator(".prop:not([hidden])")).not_to_have_count(222)
    page.locator('[data-prop="tramcar"] a').first.click()
    expect(page.locator(".prop-versions h3")).to_have_text(["Claude Opus 5.6", "GPT-6.3 Astra"])
    expect(page.locator(".prop-versions img")).to_have_count(2)
    expect(page.locator("#dialog-title")).to_have_text("Tram car")
    expect(page.locator(".prop-sheet dt").first).to_be_visible()
    assert urlsplit(page.url).fragment == "tramcar"
    page.keyboard.press("Escape")
    expect(page.locator("dialog")).to_be_hidden()
    expect(page).to_have_url(re.compile(r"^[^#]*$"))
    page.get_by_label("Search props").fill("no such prop")
    expect(page.locator(".prop:visible")).to_have_count(0)
    expect(page.locator(".prop-count")).to_contain_text("No design matches")
    page.get_by_label("Search props").fill("")
    page.get_by_label("Material", exact=True).select_option("copper")
    expect(page.locator(".prop:visible").first).to_be_visible()
    assert 0 < page.locator(".prop:visible").count() < 222
    page.locator(".prop:visible a, a.prop:visible").first.click()
    before = page.locator("#dialog-title").inner_text()
    page.get_by_role("button", name="Next", exact=True).click()
    expect(page.locator("#dialog-title")).not_to_have_text(before)
    page.keyboard.press("ArrowLeft")
    expect(page.locator("#dialog-title")).to_have_text(before)
    page.keyboard.press("Escape")
    page.goto("/model/catalogue/#anvil")
    page.reload()
    expect(page.locator("dialog .prop-sheet")).to_be_visible()
    expect(page.locator("dialog .prop-maker")).to_have_text("Made by Claude Opus 5.6")
    page.keyboard.press("Escape")
    print("Farm views, prop pictures and catalogue search, filters, sheets and links passed.")


def movement(page):
    open_page(page, "/knocker/")
    layout(page)
    page.set_viewport_size(dict(width=1280, height=850))
    knob = page.locator("[data-compare]")
    chart(knob)
    film(page, knob, 1)
    open_page(page, "/controls/")
    layout(page)
    page.set_viewport_size(dict(width=1280, height=850))
    groups = page.locator("[data-compare]")
    expect(groups).to_have_count(4)
    for group in groups.all():
        group.locator(".fold summary").click()
        chart(group)
    film(page, groups.first, 2)
    print(
        "Single and paired clip playback, pause, speed, seek, enlargement, restart and trace inspection checked."
    )


def catalogue(page):
    tree = ElementTree.fromstring(page.request.get("/sitemap.xml").body())
    links = [e.text for e in tree.findall(".//{*}loc")]
    assert len(links) == len(set(links)) == 23
    for target in links:
        path = urlsplit(target).path
        open_page(page, path)
        layout(page)
        expand_results(page)
        if page.locator("[data-pose]").count():
            for mode in page.locator("[data-pose]").evaluate_all("bs=>bs.map(b=>b.dataset.pose)"):
                select_frame(page, mode)
        if page.locator(".tools").count():
            for item in page.locator(".tools summary").all():
                item.click()
            layout(page)
    print(f"{len(links)} routes at {len(WIDTHS)} viewport sizes.")


def expand_results(page):
    tables = page.locator("details:has(.results-table)")
    for group in tables.all():
        if group.get_attribute("open") is None:
            group.locator("summary").first.click()
        expect(group.locator(".results-table")).to_be_visible()
    if tables.count():
        layout(page)


def run(browser, base, all_pages=False):
    errors = []
    if urlsplit(base).hostname == "127.0.0.1":
        interrupted_frame(browser, base)
    with browser.new_context(base_url=base) as context:
        page = context.new_page()
        page.set_default_timeout(12000)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("response", lambda r: errors.append((r.url, r.status)) if r.status >= 400 else None)
        page.on("console", lambda m: errors.append(m.text[:250]) if m.type == "error" else None)
        navigation(page)
        showcase(page)
        movement(page)
        claude_pair(page)
        context_pair(page)
        open_page(page, "/method/")
        layout(page)
        if all_pages:
            catalogue(page)
    with browser.new_context(base_url=base, java_script_enabled=False) as plain:
        page = plain.new_page()
        page.goto("/")
        expect(page.locator("[data-case]")).to_have_count(len(MODELS))
        expect(page.locator(".play-world").first).to_be_visible()
        expect(page.locator("[data-pose]").first).to_be_hidden()
        layout(page)
        expect(page.locator("details .results-table")).to_have_count(1)
        expand_results(page)
        page.goto("/knocker/")
        recording = page.locator('noscript a[href$="/motion.mp4"]')
        expect(recording).to_be_visible()
        assert recording.inner_text().strip() == "View recording"
        expect(page.locator("[data-play]")).to_be_hidden()
        page.goto("/model/")
        page.set_viewport_size(dict(width=390, height=844))
        expect(page.locator(".model-grid article:visible")).to_have_count(len(MODELS))
        expect(page.locator(".model-select")).to_be_hidden()
        expect(page.locator(".model-grid noscript a").first).to_be_visible()
        expand_results(page)
        page.goto("/model/catalogue/")
        expect(page.locator(".prop-filters")).to_be_hidden()
        expect(page.locator('.versus a[href="/media/props/tramcar.jpg"]')).to_have_count(1)
        expect(page.locator('.versus a[href="/media/props/astra-tramcar.jpg"]')).to_have_count(1)
        page.goto("/harness/context/")
        expect(page.locator(".step-control")).to_be_hidden()
        expect(page.locator(".response-grid")).to_have_count(2)
        page.locator(".vm-details summary").click()
        expect(page.locator(".vm-details td a[download]")).to_have_count(2)
        layout(page)
    assert not errors, errors[:6]


if __name__ == "__main__":
    from contextlib import nullcontext

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--browser", choices=("chromium", "firefox", "webkit"), default="chromium")
    ap.add_argument("--live", action="store_true", help="Check the published release over HTTPS")
    ap.add_argument("--all-pages", action="store_true", help="Inspect the layout of every listed page")
    args = ap.parse_args()
    with nullcontext(HOST) if args.live else serve() as base, sync_playwright() as pw:
        browser = getattr(pw, args.browser).launch()
        try:
            run(browser, base, args.all_pages)
            print(f"Passed on {args.browser} {browser.version} at {base}.")
        finally:
            browser.close()
