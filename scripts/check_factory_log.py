"""Audit a MatterLibrary snapshot and optionally prepare a static Cloudflare release offline."""

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
from urllib.parse import urlsplit

from PIL import Image
from playwright.sync_api import sync_playwright

from matterfactory.design import digest
from matterfactory.log_native import check_native
from matterfactory.log_site import ASSETS, GUEST, PHOTOS, STATIC
from matterfactory.log_studies import FORMAT, MEDIA_ID, STANDARD, check_movie, resolution


HEADERS = """/*
  Content-Security-Policy: default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; media-src 'self'; connect-src 'none'; font-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'; object-src 'none'
  Referrer-Policy: no-referrer
  Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=(), usb=()
  X-Content-Type-Options: nosniff
  X-Frame-Options: DENY
  Cross-Origin-Resource-Policy: same-origin
  Cache-Control: public, max-age=0, must-revalidate
"""

ROUTES = """/studies / 200
/studies/ / 200
/activity / 200
/activity/ / 200
/props/:job / 200
/props/:job/ / 200
/props/:job/:angle / 200
/props/:job/:angle/ / 200
"""


def check_study(study, design):
    pictures = design["pictures"]
    fields = {"proof", "baked", "keywords", "tuning", "views"}
    if study.keys() not in (fields, fields | {"resolution"}):
        raise ValueError("Unexpected study field")
    if "resolution" in study:
        resolution(study["resolution"], design["parts"], design["moving"])
    images = {}
    for view in study["views"]:
        motion = view.get("kind") == "motion"
        fields = {"id", "kind", "key", "caption"} | ({"poster"} if motion else set())
        if view.keys() != fields or view["kind"] not in FORMAT:
            raise ValueError("Unexpected study view")
        name = view["id"]
        if not MEDIA_ID.fullmatch(name) or name == "small" or name in images:
            raise ValueError("Invalid study view id")
        if not re.fullmatch("[a-f0-9]{24}", view["key"]):
            raise ValueError("Invalid study asset")
        if motion and (view["poster"] not in images or images[view["poster"]]["kind"] == "motion"):
            raise ValueError("Missing or invalid motion poster")
        images[name] = view
    for name in STANDARD:
        if (
            name not in images
            or images[name]["kind"] == "motion"
            or pictures.get(name) != images[name]["key"]
        ):
            raise ValueError("Missing or mismatched standard view")
    if images["front"]["kind"] != "capture":
        raise ValueError("A study needs a player cover")


def check_fields(data):
    """Keep accidental workbench fields out of the public record at every level."""
    if (
        data.keys() != {"version", "library", "briefs", "events", "current", "designs"}
        or data["version"] != 1
    ):
        raise ValueError("Unexpected public record format")
    event_fields = {
        "id",
        "at",
        "author",
        "status",
        "design",
        "parent",
        "origin",
        "pictures",
        "brief",
        "shared",
        "change",
        "station",
        "guest",
        "model",
        "study",
        "native",
    }
    design_fields = {
        "name",
        "description",
        "mode",
        "parts",
        "moving",
        "brushes",
        "size",
        "materials",
        "pictures",
    }
    views = {"small", *PHOTOS}
    for event in data["events"]:
        if not event.keys() <= event_fields or not event.get("pictures", {}).keys() <= views:
            raise ValueError("Unexpected public event field")
        if "native" in event:
            if "study" in event or not set(event["native"]["related"]) <= set(data["current"]):
                raise ValueError("Unexpected native collection or related recipe")
            check_native(event["native"], data["designs"][str(event["design"])])
        if "study" in event:
            check_study(event["study"], data["designs"][str(event["design"])])
        if not event.get("guest", {}).keys() <= set(GUEST):
            raise ValueError("Unexpected public player capture")
    for design in data["designs"].values():
        if design.keys() != design_fields or not design["pictures"].keys() <= views:
            raise ValueError("Unexpected public design field")


def audit(folder):
    if not __debug__:
        raise RuntimeError("Run the release checks with Python assertions enabled")
    for path in folder.rglob("*"):
        assert not path.is_symlink(), path
    script = (folder / "records.js").read_text()
    assert script.startswith("const FactoryLog = ") and script.endswith(";\n")
    data = json.loads(script.removeprefix("const FactoryLog = ")[:-2])
    check_fields(data)
    jobs = {e["id"]: e for e in data["events"]}
    assert len(jobs) == len(data["events"])
    assert {str(e["design"]) for e in jobs.values()} == data["designs"].keys()
    current = set(data["current"])
    assert len(current) == len(data["current"]) and current <= jobs.keys()
    files = set()
    native_media = set()
    for e in jobs.values():
        assert e["origin"] in jobs and (not e["parent"] or e["parent"] in jobs)
        design = data["designs"][str(e["design"])]
        assert design["name"] and design["description"]
        photos = e.get("pictures", design["pictures"])
        assert photos.keys() >= {"small", "front"}
        if "shared" in e:
            assert data["briefs"][e["shared"]]
        for key in [*photos.values(), *e.get("guest", {}).values()]:
            assert re.fullmatch("[a-f0-9]{24}", key)
            files.add("views/" + key + ".webp")
        if "native" in e:
            native_media.update(photos.values())
            native_media.update(v["key"] for v in e["native"]["views"])
        for view in (e.get("study") or e.get("native") or {}).get("views", []):
            key = view["key"]
            files.add(f"motion/{key}.mp4" if view["kind"] == "motion" else f"views/{key}.webp")
    names = {path.relative_to(folder).as_posix() for path in folder.rglob("*") if path.is_file()}
    assert names == files | set(STATIC) | {"records.js"}, "Unexpected or absent log files"
    for name in sorted(files):
        if name.endswith(".mp4"):
            path = folder / name
            assert digest(path.read_bytes())[:24] == path.stem
            check_movie(path)
            continue
        with Image.open(folder / name) as image:
            if Path(name).stem in native_media:
                assert digest((folder / name).read_bytes())[:24] == Path(name).stem
            assert image.format == "WEBP" and image.width <= 1152 and image.height <= 1152
            assert not {"exif", "icc_profile", "xmp"} & image.info.keys()
            image.load()
    return data, names


def exercise(folder, data, files, *, hosted=False):
    origin = "https://library.example.test"
    downloads = hosted and (folder / "api/v1/catalog.json").is_file()
    issues = []

    def fixture(route):
        url = urlsplit(route.request.url)
        path = url.path.removeprefix("/") or "index.html"
        if hosted and re.fullmatch(r"(?:activity|studies|props/[1-9]\d*(?:/[a-z][a-z0-9-]*)?)/?", path):
            path = "index.html"
        if url.netloc != "library.example.test" or path not in files or route.request.method != "GET":
            issues.append("Unexpected request " + path)
            route.abort()
        else:
            route.fulfill(path=folder / path)

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for w, h in ((1360, 880), (390, 844), (844, 390)):
            touch = w < 1000
            page = browser.new_page(viewport={"width": w, "height": h}, is_mobile=touch, has_touch=touch)
            page.set_default_timeout(5000)
            page.route("**/*", fixture)
            page.on("pageerror", lambda e: issues.append(str(e)))
            page.on("console", lambda m: issues.append(m.text) if m.type == "error" else None)
            page.goto(origin + "/")
            page.evaluate("document.fonts.ready")
            peer = page.get_by_role("link", name="MatterBench", exact=True)
            assert peer.is_visible() and peer.get_attribute("href") == "https://bench.virtualmatter.ai/"
            home = page.get_by_role("link", name="Make with Virtual Matter", exact=True)
            assert home.is_visible() and home.get_attribute("href") == "https://virtualmatter.ai/"
            assert home.inner_text().splitlines() == ["Make with", "Virtual Matter"]
            assert home.locator("img").count() == 0
            assert home.evaluate("""a => {
                const label = a.querySelector('span'), style = getComputedStyle(label);
                const line = parseFloat(style.lineHeight);
                return line <= 1.1 * parseFloat(style.fontSize)
                    && Math.abs(label.getBoundingClientRect().height - 2 * line) < 1;
            }""")
            assert home.evaluate("a => a.nextElementSibling.matches('a.peer')")
            if w == 390:
                page.set_viewport_size({"width": 320, "height": h})
                brand_box = page.locator("header .brand").bounding_box()
                home_box, peer_box = home.bounding_box(), peer.bounding_box()
                assert brand_box["x"] + brand_box["width"] + 4 <= home_box["x"]
                assert home_box["x"] + home_box["width"] + 4 <= peer_box["x"]
                assert home_box["height"] <= 40 and peer_box["x"] + peer_box["width"] <= 320
                assert page.evaluate("document.body.scrollWidth <= window.innerWidth")
                page.set_viewport_size({"width": w, "height": h})
            assert page.locator("nav [aria-current]").inner_text() == "Gallery"
            assert page.evaluate("document.body.scrollWidth <= window.innerWidth")
            assert int(page.inner_text("#total").replace(",", "")) == len(data["current"])
            if not data["current"]:
                assert page.is_visible("#empty")
                page.close()
                continue

            def press(selector):
                element = page.locator(selector).first
                if touch:
                    element.tap()
                else:
                    element.click()

            press("[data-angle=section]")
            press(".card")
            page.wait_for_selector("#detail[open]")
            assert page.evaluate("document.querySelector('#detail').scrollWidth <= innerWidth")
            assert page.title().endswith(" · MatterLibrary")
            assert not page.locator("#library, #library-home").count()
            assert page.locator("footer .api-link").is_visible() == downloads
            package = page.locator("#recipe")
            assert package.is_visible() == downloads
            if downloads:
                number = int(page.inner_text("#item-number").removeprefix("#"))
                assert number in data["current"]
                expected_zip = f"/api/v1/recipes/{number}.zip"
                if not next(e for e in data["events"] if e["id"] == number).get("native"):
                    expected_zip += "?studio=1"
                assert package.get_attribute("href") == expected_zip
                assert page.locator(".access code").inner_text() == f"matterlibrary get {number}"
                assert page.locator(".access a").get_attribute("href") == "/api/"
            page.evaluate("""Object.defineProperty(navigator, "clipboard",
                {value: {writeText: async url => { window.copiedURL = url }}})""")
            press("#copy")
            copied = page.evaluate("window.copiedURL")
            if data["library"]:
                job = page.inner_text("#item-number").removeprefix("#")
                pose = page.locator("#views [aria-pressed=true]").get_attribute("data-view")
                suffix = "" if pose == "front" else "/" + pose
                assert copied == f"https://library.virtualmatter.ai/props/{job}{suffix}"
            else:
                assert copied == page.url
            page.locator("#image").evaluate("img => img.decode()")
            press("#picture")
            press("#zoom .dismiss")
            press("#brief summary")
            assert page.inner_text("#brief p")
            press("#timeline summary")
            assert page.locator("#timeline a").count()
            direct = page.url
            if hosted:
                assert direct.startswith(origin + "/props/")
            name = page.inner_text("#name")
            press("#detail .dismiss")
            page.wait_for_selector("#detail", state="hidden")
            page.fill("#query", name)
            assert page.locator(".card").count()
            page.fill("#query", "no-results-99ac08ff00")
            assert page.is_visible("#empty")
            press("#reset")
            press("[data-mode=activity]")
            assert page.locator("nav [aria-current]").inner_text() == "Activity"
            if hosted:
                assert page.url == origin + "/activity"
                page.reload()
                page.wait_for_selector(".row")
            assert page.inner_text("#matches").split()[0] == str(len(data["events"]))
            page.select_option("#filter", "review")
            count = sum(e["status"] == "needs_review" for e in data["events"])
            assert page.inner_text("#matches").split()[0] == str(count)
            if downloads and count:
                press(".row")
                page.wait_for_selector("#detail[open]")
                assert package.is_hidden() and package.get_attribute("href") is None
                assert page.locator(".access").is_hidden()
            page.goto(direct)
            page.reload()
            assert page.inner_text("#name") == name
            assert page.locator("#views [aria-pressed=true]").count() == 1
            studies = [e for e in data["events"] if e.get("study") and e["id"] in data["current"]]
            if studies:
                page.goto(origin + ("/studies" if hosted else "/#studies"))
                page.reload()
                assert page.input_value("#filter") == "studies"
                assert page.locator(".card").count() == min(48, len(studies))
                press(".card")
                page.wait_for_selector("#detail[open]")
                assert "Virtual Matter" in page.inner_text("#caption")
                selected = int(page.inner_text("#item-number").removeprefix("#"))
                current = next(e for e in studies if e["id"] == selected)
                guide = current["study"].get("resolution")
                if guide:
                    press("#resolution > summary")
                    assert (
                        page.inner_text("#resolution summary strong") == f"{guide['defaultVpm']} voxels/m"
                    )
                    assert page.locator(".density-group").count() == len(guide["groups"])
                    press(".density-group > summary")
                    assert page.locator(".density-group").first.locator("dt").all_text_contents() == [
                        name for name, _ in guide["groups"][0]["parts"]
                    ]
                    assert page.evaluate("document.querySelector('#detail').scrollWidth <= innerWidth")
                    if data["library"]:
                        page.evaluate("""Object.defineProperty(navigator, "clipboard",
                            {value: {writeText: async url => { window.copiedURL = url }}})""")
                        press("#copy")
                        assert page.evaluate("window.copiedURL").endswith("#resolution")
                    press("#resolution > summary")
                else:
                    assert page.locator("#resolution").is_hidden()
                assert not page.locator("#picture").is_hidden()
                if page.locator("#frames:visible").count():
                    press("#frames .advance")
                    assert not page.locator("[data-frame=front][aria-pressed=true]").count()
                    press("#frames .rewind")
                    assert page.locator("[data-frame=front][aria-pressed=true]").count()
                press("#views [data-kind=drawing]")
                assert "Recipe drawing" in page.inner_text("#caption")
                if page.locator("#views [data-kind=motion]").count():
                    press("#views [data-kind=motion]")
                    assert page.locator("#film").evaluate(
                        "async video => { await video.play(); return video.readyState >= 2; }"
                    )
                    assert page.locator("#film").is_visible()
                    press("#views [data-kind=capture]")
                    assert page.locator("#film").is_hidden()
                press("#detail .dismiss")
                page.wait_for_selector("#detail", state="hidden")
                assert page.input_value("#filter") == "studies"
                press("#clear")
                assert page.input_value("#filter") == "all"
                assert page.evaluate("document.body.scrollWidth <= window.innerWidth")
            page.close()
        browser.close()
    assert not issues, issues[:4]


def check_templates(folder):
    for name, source in STATIC.items():
        if (folder / name).read_bytes() != source.read_bytes():
            raise ValueError(f"Unexpected Library source in {name}")


def community_assets(root, html, headers):
    for name in ("community.js", "community.css", "admin.js", "admin.css"):
        shutil.copyfile(ASSETS / name, root / name)
    html = html.replace(
        '<script defer src="/factory.js"></script>',
        '<script defer src="/publications.js"></script>\n  <script defer src="/admin.js"></script>\n  <script defer src="/community.js"></script>\n  <script defer src="/factory.js"></script>',
    ).replace(
        "</head>",
        '  <link rel="stylesheet" href="/community.css">\n  <link rel="stylesheet" href="/admin.css">\n</head>',
    )
    headers += (
        "/api/v1/git/*\n  Content-Disposition: attachment\n  Content-Type: application/octet-stream\n"
    )
    headers += "/git/*\n  Content-Type: application/octet-stream\n"
    return html.replace("connect-src 'none'", "connect-src 'self'"), headers.replace(
        "connect-src 'none'", "connect-src 'self'"
    )


def version_catalog(root):
    """Preserve v1 readers while sharing the reviewed files in both catalogs."""
    full = root / "api/v2"
    old = root / "api/v1"
    index = json.loads((old / "catalog.json").read_bytes())
    # Same immutable files, separate catalog. Atomic replacement leaves v2 intact.
    shutil.copytree(old, full, copy_function=os.link)
    legacy = [item for item in index["recipes"] if item["kind"] != "native"]
    index.update(count=len(legacy), recipes=legacy, latest="/api/v2/catalog.json")
    swap = old / "catalog.tmp"
    swap.write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")) + "\n")
    swap.replace(old / "catalog.json")


def stage(
    folder,
    out,
    data,
    files,
    *,
    recipes=None,
    kits=None,
    publications=None,
    native_kits=None,
    source_revisions=None,
):
    """Keep the original offline bundle and emit only reviewed static files for Workers."""
    if data["library"] is not True or out.exists() or out.is_symlink():
        raise ValueError("Supply a --library export and a new release directory")
    if native_kits and not publications:
        raise ValueError("Native kits require --publications")
    if publications and not recipes:
        raise ValueError("A publication manifest requires the reviewed source release")
    if kits and not recipes:
        raise ValueError("Specify --recipes to export study source")
    check_templates(folder)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        root = Path(tmp) / "dist"
        (root / "views").mkdir(parents=True)
        for name in files:
            if name.startswith("motion/"):
                (root / "motion").mkdir(exist_ok=True)
            shutil.copyfile(folder / name, root / name)
        html = (root / "index.html").read_text()
        html = html.replace('<html lang="en">', '<html lang="en" data-routing="path">')
        html = html.replace('href="./index.html"', 'href="/"')
        html = html.replace('href="#gallery"', 'href="/"').replace('href="#activity"', 'href="/activity"')
        html = re.sub(r'((?:src|href)=")(?![a-z]+:|/|#)', r"\1/", html)
        headers = HEADERS
        if source_revisions and not publications:
            raise ValueError("Source revisions need the original approved publication manifest")
        revision_bases = (
            {int(i) for i in json.loads(source_revisions.read_bytes())["items"]}
            if source_revisions
            else set()
        )
        if recipes:
            from matterfactory.recipe_catalog import prepare_downloads

            html = prepare_downloads(
                root,
                data,
                recipes,
                kits,
                html,
                publications=bool(publications),
                native_kits=native_kits,
                revision_bases=revision_bases,
            )
            headers += "/api/v1/*\n  Access-Control-Allow-Origin: *\n"
            headers += "/api/v1/recipes/*\n  Content-Disposition: attachment\n"
        if publications:
            from matterfactory.library import Library
            from matterfactory.provenance import prepare_history

            prepare_history(root, data, Library(recipes), json.loads(publications.read_bytes()))
            if source_revisions:
                from matterfactory.source_revisions import apply_revisions

                apply_revisions(root, source_revisions)
            html, headers = community_assets(root, html, headers)
            files = set(files) | {
                "publications.js",
                "community.js",
                "community.css",
                "admin.js",
                "admin.css",
            }
        if native_kits:
            version_catalog(root)
            headers += "/api/v2/*\n  Access-Control-Allow-Origin: *\n/api/v2/recipes/*\n  Content-Disposition: attachment\n/api/v2/git/*\n  Content-Disposition: attachment\n  Content-Type: application/octet-stream\n"
        (root / "index.html").write_text(html)
        (root / "_headers").write_text(headers)
        (root / "_redirects").write_text(ROUTES)
        exercise(root, data, files, hosted=True)
        root.rename(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--cloudflare", type=Path, help="Prepare a new Workers Static Assets directory")
    parser.add_argument(
        "--recipes",
        type=Path,
        metavar="HOME",
        help="Also distribute source for the reviewed current props from this private MatterFactory home",
    )
    parser.add_argument("--kits", type=Path, help="Verified study Kits directory for --recipes")
    parser.add_argument(
        "--publications",
        type=Path,
        help="Reviewed release manifest for maker credits, diffs and Git bundles",
    )
    parser.add_argument(
        "--native-kits", type=Path, help="Reviewed native recipe ZIP directory for --publications"
    )
    parser.add_argument(
        "--source-revisions",
        type=Path,
        help="Append reviewed operator revisions to the original Git and ZIP releases",
    )
    args = parser.parse_args()
    if (
        args.recipes or args.kits or args.publications or args.native_kits or args.source_revisions
    ) and not args.cloudflare:
        parser.error("Recipe downloads need --cloudflare and a separate output directory")
    folder = args.folder.resolve()
    data, files = audit(folder)
    if args.cloudflare:
        check_templates(folder)
    exercise(folder, data, files)
    if args.cloudflare:
        stage(
            folder,
            args.cloudflare.absolute(),
            data,
            files,
            recipes=args.recipes,
            kits=args.kits,
            publications=args.publications,
            native_kits=args.native_kits,
            source_revisions=args.source_revisions,
        )
    print(
        json.dumps(
            {
                "props": len(data["current"]),
                "downloads": len(data["current"]) if args.recipes else 0,
                "events": len(data["events"]),
                "images": sum(file.endswith(".webp") for file in files),
                "clips": sum(file.endswith(".mp4") for file in files),
                "status": Counter(e["status"] for e in data["events"]),
                "browser": "Chromium desktop, emulated portrait and landscape",
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
