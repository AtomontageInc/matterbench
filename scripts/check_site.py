"""Exercise the actual generated static site, including direct file access and local playback."""

import csv
from collections import Counter
import hashlib
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import urlparse, unquote
from playwright.sync_api import expect, sync_playwright
from count_signal import count as recount


def check_guides(folder):
    root = folder.resolve()
    for guide in root.rglob("*.md"):
        if guide.relative_to(root).parts[0] == "data":
            continue
        for href in re.findall(r"\]\(([^)]+)\)", guide.read_text(encoding="utf-8")):
            ref = urlparse(href)
            if ref.scheme in ("https", "http", "mailto") or not ref.path:
                continue
            target = (guide.parent / unquote(ref.path)).resolve()
            assert target.is_relative_to(root) and target.is_file(), (guide, href)


def check_totals(folder, data):
    if "peer_review" in data:
        content = json.loads((folder / "field/peer-motion.json").read_text())
        assert content["sample"] == data["peer_review"]["sample"]
        assert content["groups"] == data["peer_review"]["groups"]
        assert content["sample"]["stationary_at_endpoint_pass"]
        assert content["sample"]["replayed"] == "pass"
        assert "Did both players move?" in (folder / "field/clients.html").read_text()
        assert sum(r["group"] == "field" for r in content["cases"]) == 60
        assert len(content["cases"]) == sum(r["n"] for r in content["groups"])
        with (folder / "field/peer-motion.csv").open(newline="", encoding="utf-8") as f:
            clients = list(csv.DictReader(f))
        assert len(clients) == len(content["cases"]) * 2
        for i, row in enumerate(content["cases"]):
            pair = clients[i * 2 : i * 2 + 2]
            assert [r["client"] for r in pair] == ["1", "2"]
            assert all((r["run"], int(r["turn"])) == (row["run"], row["turn"]) for r in pair)
            assert all(r["observed_movement"] == "True" for r in pair) == (row["replayed"] == "pass")
            assert row["prior"] == (row["turn"] == 8)
            assert row["prior"] or row["recorded"] == row["replayed"]
    if clip := data.get("farm_reference", {}).get("recording"):
        farm = folder / "farm"
        log = json.loads((farm / "walkthrough.json").read_text())
        assert clip["seconds"] == log["seconds"] == 82
        assert len(log["sounds"]) == clip["sounds"]
        assert "walkthrough.vtt" in (farm / "watch.html").read_text()
        assert (farm / "walkthrough.mp4").stat().st_size == clip["bytes"]
        assert set(log["files"]) == {"walkthrough.mp4", "walkthrough.vtt"}
        for name, sha in log["files"].items():
            assert hashlib.sha256((farm / name).read_bytes()).hexdigest() == sha
    if "edition" in data:
        edition = data["edition"]
        rows = data["runs"]
        assert (
            edition["archive_manifest_sha256"]
            == hashlib.sha256((folder / "SHA256SUMS").read_bytes()).hexdigest()
        )
        assert edition["trials"] == len(rows) == edition["models"] + edition["controls"]
        assert edition["models"] == sum(row["kind"] == "model" for row in rows)
        assert edition["models"] == sum(edition["allocations"].values()) + edition["pilots"]
        assert edition["calls"] == sum(row["metrics"]["model_calls"] for row in rows)
        assert edition["experiments"] == len(data["experiments"])
        assert edition["archive_manifest_sha256"] in (folder / "results/index.html").read_text()
    floors = data.get("starting_floor")
    if floors:
        assert floors == json.loads((folder / "field/starting-floor.json").read_text())
        with (folder / "field/starting-floor.csv").open(newline="", encoding="utf-8") as f:
            pairs = {r["run"]: r for r in csv.DictReader(f)}
        assert len(pairs) == len(floors["cases"]) == 60
        assert len(floors["groups"]) == 6
        for r in floors["cases"]:
            key = r["run"]
            dest = folder / "field" / "floors" / key
            assert dest.exists() == bool(r["amended_sha256"])
            assert bool(pairs[key]["amended_sha256"]) == dest.exists()
            if dest.exists():
                assert "data-floor-notice" in (dest / "play.html").read_text()
                assert hashlib.sha256((dest / "world.json").read_bytes()).hexdigest() == r["amended_sha256"]
                for name, sha in r["frames"].items():
                    content = (dest / (name + ".png")).read_bytes()
                    assert hashlib.sha256(content).hexdigest() == sha
                    assert (name in r["unchanged_views"]) == (
                        content == (folder / "data" / key / (name + ".png")).read_bytes()
                    )
    review = data.get("railway_review")
    if review:

        def table(name):
            with (folder / name).open(newline="", encoding="utf-8") as f:
                return list(csv.DictReader(f))

        changes = {r["run"] for r in review["cases"] if r["changed"]}
        edits = table("edits.csv")
        for model, report in data["field"]["evolving"].items():
            rejected = [
                r
                for r in edits
                if r["variant"] == "field-v1"
                and r["task"] == "evolving"
                and r["model"] == model
                and r["rejection"]
            ]
            assert all(
                row["batch"] == "build_error" and row["rendered"] in ("", "False") for row in rejected
            )
            assert report["editor"] == {
                "rejected": len(rejected),
                "projects_affected": len({r["run"] for r in rejected}),
                "reasons": dict(Counter(r["rejection"] for r in rejected)),
            }
        assert len(changes) == review["changes"] == 3 and review["rechecked"] == 0
        assert set(data["field"]["review"]["corrections"]) == changes
        for name in ("sessions", "checks"):
            field_rows = table("field/" + name + ".csv")
            assert {r["run"] for r in field_rows if r["correction"]} == changes
            for r in field_rows:
                if name == "sessions":
                    assert int(r["passed"]) - int(r["reviewed_passed"]) == int(r["run"] in changes)
                else:
                    changed = r["run"] in changes and r["criterion"] == "descend"
                    assert bool(r["correction"]) == changed
                    assert r["reviewed_outcome"] == ("fail" if changed else r["outcome"])
        if data.get("edition"):
            records = table("field/sessions.csv")
            for name, counts in data["edition"]["starter_tasks"].items():
                chosen = [r for r in records if r["task"] == name]
                assert len(chosen) == counts["n"] == 15
                assert counts["rendered"] == sum(r["render"] == "True" for r in chosen)
                assert counts["any"] == sum(int(r["reviewed_passed"]) > 0 for r in chosen)
                assert counts["all"] == sum(r["reviewed_passed"] == r["automatic"] for r in chosen)
        checks = table("checks.csv")
        timeline = {}
        for r in checks:
            if (
                r["variant"] == "field-v1"
                and r["task"] == "evolving"
                and int(r["introduced"]) > 1
                and r["probe"] != "review"
            ):
                timeline.setdefault((r["run"], r["check"]), {})[int(r["turn"])] = r["observation"]
        when = table("field/timing.csv")
        assert len(timeline) == len(when) == 105
        for r in when:
            values = timeline.pop((r["run"], r["criterion"]))
            n = int(r["requested"])
            assert (
                sorted(values) == list(range(n, 11))
                and r["final"] == values[10]
                and r["at_request"] == values[n]
            )
            first = min((k for k, v in values.items() if v == "pass"), default=None)
            assert r["first_observed_pass"] == str(first or "")
            assert int(r["missing"]) == sum(v == "unobserved" for v in values.values())
            assert (r["timing"] == "later") == (values[n] == "fail" and first is not None)
        for row in checks:
            if row["run"] in changes and row["check"] == "descend":
                assert row["observation"] == "pass" and row["reviewed_observation"] == "fail"
                assert row["correction"]
            else:
                assert row["observation"] == row["reviewed_observation"] and not row["correction"]
        for name, old, corrected in [
            ("trials.csv", "verified", "reviewed_verified"),
            ("edits.csv", "passed", "reviewed_passed"),
        ]:
            rows = table(name)
            assert {r["run"] for r in rows if r["correction"]} == changes
            for r in rows:
                assert int(r[old]) - int(r[corrected]) == int(r["run"] in changes)
        positions = table("field/railway-positions.csv")
        assert len(positions) == 195
        for case in review["cases"]:
            points = [r for r in positions if r["run"] == case["run"]]
            assert [int(r["w_presses"]) for r in points] == list(range(13))
            assert [[float(r[k]) for k in ("x", "height", "z")] for r in points] == case["positions"]
            assert [r["supported"] == "True" for r in points] == case["support"]
    for study in ("field", "family"):
        if not data.get(study):
            continue
        with (folder / "checks.csv").open(newline="", encoding="utf-8") as f:
            rebuilt = recount(csv.DictReader(f), study)
        original = data[study]["signal"]
        assert set(rebuilt) == set(original)
        for model, result in rebuilt.items():
            published = original[model]
            for key in ("both", "edits_only", "assembly_only", "neither", "difference_pp"):
                assert result[key] == published[key], (study, model, key)
            for kit in ("edits", "assembly"):
                for key in ("n", "complete_auto"):
                    assert result[kit][key] == published[kit][key], (study, model, kit, key)
                actions = published[kit]["criteria"]
                assert set(actions) == set(result[kit]["criteria"])
                for key, counts in actions.items():
                    rebuilt_counts = result[kit]["criteria"][key]
                    assert {k: rebuilt_counts[k] for k in ("pass", "fail", "unobserved")} == counts


def check_beacon(page, report):
    models = list(report["signal"].values())
    cohorts = [m[kit] for m in models for kit in ("edits", "assembly")]
    expect(page.locator(".signal-matrix a")).to_have_count(len(cohorts) * 10)
    expect(page.locator('[data-signal-view="all"]')).to_have_attribute("aria-pressed", "true")
    original = page.locator(".dot-line a").evaluate_all("links=>links.map(a=>a.href)")
    for action in ("walk", "spin", "switch", "all"):
        choice = page.locator(f'[data-signal-view="{action}"]')
        choice.click()
        expect(choice).to_have_attribute("aria-pressed", "true")
        expect(page.locator(".beacon-select [aria-pressed=true]")).to_have_count(1)
        assert page.locator(".dot-line a").evaluate_all("links=>links.map(a=>a.href)") == original
        counts = [g["complete_auto"] if action == "all" else g["criteria"][action]["pass"] for g in cohorts]
        assert page.locator(".dot-line a.hit").count() == sum(counts)
        assert sorted(page.locator(".dot-group b").all_text_contents()) == sorted(f"{k}/10" for k in counts)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def check(folder):
    home = (folder / "index.html").resolve().as_uri()
    data = json.loads((folder / "catalog.json").read_text())
    if data.get("linked_guides"):
        check_guides(folder)
    check_totals(folder, data)
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            chromium_sandbox=os.environ.get("MB_CONTAINER") != "1",
            args=["--enable-unsafe-swiftshader", "--disable-dev-shm-usage"],
        )
        if data.get("studies"):
            static = browser.new_page(java_script_enabled=False)
            static.on("requestfailed", lambda req: errors.append(req.url))
            static.goto(home)
            expect(static.locator("main a[href='pilots/index.html']")).to_be_visible()
            static_pages = ["pilots/index.html", "downloads/report.html"]
            if data.get("edition"):
                static_pages.append("results/index.html")
                expect(static.locator("main a[href='results/index.html']")).to_be_visible()
            if data.get("handbook"):
                static_pages += ["guides/index.html", *data["handbook"].values()]
                expect(static.locator("main a[href='guides/index.html']")).to_be_visible()
            anchors, targets = set(), set()
            static_pages += [f"{k}/index.html" for k in ("field", "axes", "family") if data.get(k)]
            for page in static_pages:
                static.goto((folder / page).resolve().as_uri())
                expect(static.locator("main h1")).to_be_visible()
                expect(static.locator("body")).to_have_css("background-color", "rgb(16, 20, 22)")
                for w in (320, 1280):
                    static.set_viewport_size({"width": w, "height": 760})
                    assert static.evaluate("document.documentElement.scrollWidth <= innerWidth"), (w, page)
                if page.startswith("guides/"):
                    identifiers = static.locator("[id]").evaluate_all("ls => ls.map(a=>a.id)")
                    assert len(identifiers) == len(set(identifiers)), page
                    anchors.update((page, k) for k in identifiers)
                for url in static.locator("a[href],img").evaluate_all("ls => ls.map(a=>a.href||a.src)"):
                    ref = urlparse(url)
                    if ref.scheme == "https":
                        continue
                    target = Path(unquote(ref.path)).resolve()
                    assert (
                        ref.scheme == "file"
                        and target.is_relative_to(folder.resolve())
                        and target.is_file()
                    ), url
                    position = target.relative_to(folder.resolve()).as_posix()
                    if position.startswith("guides/") and ref.fragment:
                        targets.add((position, unquote(ref.fragment)))
            assert not targets - anchors, targets - anchors
            static.close()
        p = browser.new_page(viewport={"width": 1366, "height": 920})
        p.set_default_timeout(22000)
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.on("requestfailed", lambda r: errors.append(r.url))

        def navigate(fragment):
            p.goto(home + fragment)
            expect(p.locator("main")).to_have_attribute("data-route", fragment, timeout=22000)

        p.goto(home)
        p.wait_for_selector("main h1")
        expect(p.locator("body")).to_have_css("background-color", "rgb(16, 20, 22)")
        p.evaluate("document.fonts.ready")
        assert p.evaluate("""() => [...document.fonts].some(face =>
          face.family.includes('Public Sans') && face.status==='loaded')""")
        p.keyboard.press("Tab")
        expect(p.locator(".skip")).to_be_focused()
        p.keyboard.press("Enter")
        expect(p.locator("main")).to_be_focused()
        if data.get("field"):
            check_beacon(p, data["field"])
        forward = p.locator('#featured [data-delta="1"]')
        if forward.count():
            forward.focus()
            p.keyboard.press("Enter")
            expect(forward).to_be_focused()
            p.locator('#featured [data-delta="-1"]').click()
        if any(r["source"] == "world.json" and "overview" in r["captures"] for r in data["runs"]):
            p.locator("#featured [data-play]").click()
            frame = p.frame_locator("iframe")
            frame.locator("canvas").wait_for()
            frame.locator("#mode").click()
            assert frame.locator("#mode").inner_text() == "Overview"
            p.locator("#close").click()
        p.locator("nav a[href='#explore']").focus()
        p.keyboard.press("Enter")
        expect(p.locator("main")).to_have_attribute("data-route", "#explore")
        expect(p.locator("main")).to_be_focused()
        expect(p.locator("[data-filter]")).to_have_count(11)
        if data["runs"]:
            # Walk the whole gallery in small groups to avoid decoding hundreds of frames at once.
            expect(p.locator("#matches article.card")).to_have_count(len(data["runs"]))
            assert p.locator("#matches img").evaluate_all("""async images => {
                for (let i=0; i<images.length; i+=8) {
                    const batch=images.slice(i, i+8);
                    for (const img of batch) img.loading='eager';
                    await new Promise(resolve=>requestAnimationFrame(resolve));
                    await Promise.all(batch.map(img=>img.decode()));
                    if (!batch.every(img=>img.complete && img.naturalWidth && img.naturalHeight)) return false;
                }
                return true;
            }""")
            p.locator('[data-filter="Task"]').select_option(index=1)
            p.locator("#table").click()
            assert 0 < p.locator("tbody tr").count() <= len(data["runs"])
            p.locator("#clear").click()
            expect(p.locator("tbody tr")).to_have_count(len(data["runs"]))
            query = p.locator("#find-trial")
            sample = data["runs"][0]
            query.fill(sample["id"].upper())
            expect(p.locator("tbody tr")).to_have_count(1)
            expect(p.locator("tbody a").first).to_have_attribute("href", "#task/" + sample["id"])
            p.reload()
            expect(query).to_have_value(sample["id"].upper())
            expect(p.locator("tbody tr")).to_have_count(1)
            query.fill(sample["experiment"] + ".zip")
            expect(p.locator("tbody tr")).to_have_count(
                len(data["experiments"][sample["experiment"]]["runs"])
            )
            query.fill('No matches / "><b> & #')
            expect(p.locator("#matches .empty")).to_be_visible()
            p.reload()
            expect(query).to_have_value('No matches / "><b> & #')
            expect(p.locator("#matches .empty")).to_be_visible()
            p.locator("#clear").click()
            p.locator("#only-preview").check()
            p.locator("#only-models").check()
            expected = sum(r["source"] == "world.json" and r["kind"] == "model" for r in data["runs"])
            expect(p.locator("tbody tr")).to_have_count(expected)
            p.locator("#other-filters").click()
            expect(p.locator('[data-filter="Guide"]')).to_be_visible()
            p.locator('[data-filter="Guide"]').select_option(index=1)
            p.reload()
            expect(p.locator("#other-filters")).to_have_attribute("aria-expanded", "true")
            expect(p.locator("#only-models")).to_be_checked()
            expect(p.locator("#only-preview")).to_be_checked()
            p.locator("#clear").click()
            expect(p.locator("tbody tr")).to_have_count(len(data["runs"]))
            expect(p.locator("#only-preview")).not_to_be_checked()
            seeds = [r["configuration"].get("sample_seed") for r in data["runs"]]
            if any(seeds):
                seed = next(s for s in seeds if s)
                query.fill(str(seed))
                expect(p.locator("tbody tr")).to_have_count(seeds.count(seed))
            sources = [{s.get("source_sha256") for s in r["steps"]} for r in data["runs"]]
            source = next((s for hashes in sources for s in hashes if s), None)
            if source:
                query.fill(source)
                expect(p.locator("tbody tr")).to_have_count(sum(source in hashes for hashes in sources))
            p.locator("#clear").click()
        ids = list(dict.fromkeys(r["configuration"]["task"] for r in data["runs"]))
        for w in [320, 390, 768, 1024, 1440]:
            p.set_viewport_size({"width": w, "height": 940})
            trials = (
                [r["id"] for r in data["runs"]]
                if w == 1440
                else [
                    next(r["id"] for r in data["runs"] if r["configuration"]["task"] == tid) for tid in ids
                ]
            )
            if data.get("source") or data["setup"].get("repository"):
                expect(p.locator("#repo")).to_be_visible()
            routes = ["home", "explore", "history", "method", "reproduce"]
            if data.get("studies"):
                routes += ["findings"]
            if data.get("controls_replay"):
                routes += ["controls"]
            if data.get("visual_pairs"):
                routes += ["look/" + name for name in sorted({v["task"] for v in data["visual_pairs"]})]
            routes += ["tasks"]
            if data.get("farm_reference", {}).get("captures"):
                routes += ["farm"]
            if data.get("validation"):
                routes += ["validation", "validation/village-translated"]
            if data.get("village_walking"):
                routes += ["walk", "walk/village-intact"]
            if data.get("railway_review"):
                routes += ["descent", "descent/railway-intact", "descent/railway-start-below"]
            if data.get("starting_floor"):
                routes.append("floor")
            if data.get("axes"):
                routes += ["axes/signal", "axes/village", "explore/axes"]
            if data.get("family"):
                routes += ["family", "explore/family"]
            if data.get("field"):
                routes += [
                    "field/" + k
                    for k in (
                        "signal",
                        "lighthouse",
                        "village",
                        "railway",
                        "treasure",
                        "evolving",
                        "source",
                        "data",
                    )
                ]
            routes += ["experiment/" + key for key in data["experiments"]]
            routes += ["task/" + rid for rid in trials]
            for route in routes:
                navigate("#" + route)
                p.evaluate("document.fonts.ready")
                if route == "findings":
                    assert p.locator("article.finding").count() == len(data["studies"])
                    assert p.locator(".finding button[data-play], .finding .source-preview").count() == len(
                        data["studies"]
                    )
                    assert p.locator("table tbody tr").count() == len(data["experiments"])
                if route.startswith("experiment/"):
                    assert p.locator("#experiment").input_value() == route.split("/")[1]
                if route == "controls":
                    expect(p.locator(".replay-table tbody a")).to_have_count(
                        len(data["controls_replay"]["results"])
                    )
                    expect(p.locator(".replay-frames img")).to_have_count(2)
                if route.startswith("look/"):
                    expect(p.locator(".look-pair img")).to_have_count(2)
                    assert not p.locator(".look-pair [data-play]").count()
                    assert "Qwen" not in p.locator(".look-area").inner_text()
                    p.locator("[data-view=ground]").click()
                    assert p.locator(".look-pair img").evaluate_all(
                        "async imgs => {await Promise.all(imgs.map(i=>i.decode())); return imgs.every(i=>i.src.endsWith('/ground.png') && i.naturalWidth===960)}"
                    )
                    before = p.locator(".look-pair img").evaluate_all("imgs => imgs.map(i=>i.src).sort()")
                    p.locator(".look-choices label").first.click()
                    p.locator(".look-choices label").last.click()
                    p.locator("#reveal").click()
                    expect(p.locator(".look-pair [data-play]")).to_have_count(2)
                    expect(p.locator(".look-reveal")).to_contain_text("You preferred World A.")
                    ids_now = sorted(src.split("/")[-2] for src in before)
                    assert any(sorted(i["ids"]) == ids_now for i in data["visual_pairs"])
                    assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    if p.locator("#another").count():
                        p.locator("#another").click()
                        p.locator("[data-view=ground]").click()
                        now = p.locator(".look-pair img").evaluate_all("imgs => imgs.map(i=>i.src).sort()")
                        assert now != before and not p.locator(".look-choices :checked").count()
                if route == "floor":
                    expect(p.locator("[data-floor-run]")).to_have_count(60)
                    expect(p.locator("#floor-choice option")).to_have_count(60)
                    expect(p.locator(".floor-pair .card")).to_have_count(2)
                    expect(p.locator(".floor-pair img")).to_have_count(2)
                    p.locator('[data-floor-view="ground"]').click()
                    expect(p.locator(".floor-pair img[src$='ground.png']")).to_have_count(2)
                    expect(p.locator("#floor-image-match")).to_contain_text("Identical PNGs")
                    p.locator('[data-floor-view="overview"]').click()
                    expect(p.locator(".floor-pair img[src$='overview.png']")).to_have_count(2)
                    rows = data["starting_floor"]["cases"]
                    choices = rows if w == 1440 else [next(t for t in rows if t["amended_sha256"])]
                    for row in choices:
                        key = row["run"]
                        p.locator("#floor-choice").select_option(key)
                        expect(p.locator(".floor-grid [aria-current]")).to_have_attribute(
                            "data-floor-run", key
                        )
                        expect(p.locator(".floor-pair [data-play^='field/floors/']")).to_have_count(
                            int(bool(row["amended_sha256"]))
                        )
                        assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
                if route == "descent":
                    expect(p.locator("#rail-choice option")).to_have_count(17)
                    expect(p.locator(".rail-alert")).to_have_count(3)
                    expect(p.locator("#rail-verdict")).to_have_text("Pass → Fail")
                    p.locator("#rail-next").click()
                    expect(p.locator("#rail-label")).to_have_text("Step 1 of 12")
                    p.locator("#rail-back").click()
                    expect(p.locator("#rail-label")).to_have_text("Step 0 of 12")
                    for row in data["railway_review"]["cases"]:
                        p.locator("#rail-choice").select_option(row["run"])
                        expect(p.locator("main")).to_have_attribute("data-route", "#descent/" + row["run"])
                        verdict = "Pass → Fail" if row["changed"] else "Fail"
                        expect(p.locator("#rail-verdict")).to_have_text(verdict)
                        assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
                if route == "descent/railway-intact":
                    p.locator("#rail-step").press("End")
                    expect(p.locator("#rail-position")).to_contain_text("Y −3 m")
                    expect(p.locator("#rail-verdict")).to_have_text("Pass")
                if route == "walk":
                    expect(p.locator("#walk-choice option")).to_have_count(17)
                    p.locator('[data-path-index="1"]').click()
                    expect(p.locator('[data-line-index="1"]')).to_be_visible()
                    expect(p.locator('[data-line-index="0"]')).to_be_hidden()
                    for row in data["village_walking"]:
                        p.locator("#walk-choice").select_option(row.get("run") or row["control"])
                        assert p.locator(".walk-plan").count() == int("spawn" in row)
                        assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
                if route.startswith("axes/"):
                    task = route.split("/")[-1]
                    expect(p.locator("[data-axis]")).to_have_count(20)
                    for pair in data["axes"]["tasks"][task]["pairs"]:
                        p.locator("#seed-choice").select_option(str(pair["seed"]))
                        assert p.locator(".axis-pair .card").count() == 2
                        assert p.locator("[data-axis][aria-current=true]").count() == 2
                        for k in ("base", "axes"):
                            assert p.locator(f".axis-pair a[href^='#task/{pair[k]}/']").count()
                        assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    p.locator("[data-axis=base]").first.click()
                    assert p.locator("#seed-choice").input_value() == str(
                        data["axes"]["tasks"][task]["pairs"][0]["seed"]
                    )
                if route == "field/source" and (reading := data["field"]["source"].get("inspection")):
                    section = p.locator(".source-reading")
                    expect(section.locator("h3")).to_have_text(reading["title"])
                    expect(section.locator("img")).to_have_attribute("alt", reading["alt"])
                    section.locator("img").scroll_into_view_if_needed()
                    section.locator("img").evaluate("img=>img.decode()")
                    assert section.locator("img").evaluate("img=>img.naturalWidth") == 960
                    file = "data/" + reading["id"] + "/main.js.txt"
                    assert (folder / file).is_file()
                    expect(section.locator(f'a[href="{file}"]')).to_have_count(1)
                if route in ("field/signal", "family"):
                    report = data["field" if route == "field/signal" else "family"]
                    allocated = list(report["signal"].values())
                    check_beacon(p, report)
                    for j in range(10):
                        seed = allocated[0]["pairs"][j]["seed"]
                        p.locator("#seed-choice").select_option(str(seed))
                        assert p.locator(".paired-samples .card").count() == 2 * len(allocated)
                        for item in allocated:
                            pair = item["pairs"][j]
                            assert p.locator(
                                f".paired-samples a[href='#task/{pair['edits']}/{pair['assembly']}']"
                            ).count()
                        assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
                if route in ("explore/axes", "explore/family"):
                    p.locator("#table").click()
                    expect(p.locator("tbody tr")).to_have_count(40)
                assert p.evaluate("document.documentElement.scrollWidth <= innerWidth"), (w, route)
                assert p.evaluate(
                    "document.querySelector('nav').scrollWidth<=document.querySelector('nav').clientWidth+1"
                ), w
                if w == 1440:
                    for url in p.locator("a[href],button[data-play]").evaluate_all(
                        "ls=>ls.map(a=>a.dataset.play||a.href)"
                    ):
                        if url.startswith("https://"):
                            continue
                        if url.startswith("file:"):
                            target = Path(unquote(urlparse(url).path))
                        else:
                            target = folder / url
                        if not target.is_file():
                            errors.append(str(target))
        # Follow stored evidence from the progress grid for every sequence,
        # including older trials with an unrenderable final attempt.
        for r in data["runs"]:
            if len(r["steps"]) < 2:
                continue
            navigate("#history/" + r["id"])
            expect(p.locator(".timeline")).to_have_attribute("data-run", r["id"])
            if r["configuration"]["variant"] == "field-v1":
                navigate("#history/" + r["id"] + "/1-walk")
                expect(p.locator(".audit-detail")).to_be_focused()
                expect(p.locator(".version h3")).to_have_text(f"Turn 1 of {len(r['steps'])}")
            assert p.locator(".metric-cell").count() == sum(s["grade"]["total"] for s in r["steps"])
            missing = sum(
                s["grade"]["total"]
                for s in r["steps"]
                if not all(
                    s["grade"]["execution"].get(k) is True
                    for k in ("build", "render", "runtime", "connection")
                )
            )
            expect(p.locator(".metric-cell.unobserved")).to_have_count(missing)
            if missing:
                p.locator(".metric-cell.unobserved").first.click()
                expect(p.locator(".audit-detail")).to_contain_text("No live test")
            for index in {0, len(r["steps"]) - 1}:
                p.locator(f'.metric-cell[data-select-turn="{index}"]').first.click()
                expect(p.locator(".metric-cell[aria-current]")).to_have_count(1)
                key = r["steps"][index]["grade"]["checks"][0]["id"]
                expect(p.locator(".audit-detail a")).to_have_attribute(
                    "href", f"#history/{r['id']}/{index + 1}-{key}"
                )
                expect(p.locator(".audit-detail")).to_contain_text(
                    r["steps"][index]["grade"]["checks"][0]["criterion"]
                )
                expect(p.locator(".version").get_by_role("heading")).to_have_text(
                    f"Turn {index + 1} of {len(r['steps'])}"
                )
            for button in p.locator(".turn").all():
                button.click()
                for url in p.locator(".version a,.version button[data-play]").evaluate_all(
                    "ls=>ls.map(a=>a.dataset.play||a.href)"
                ):
                    target = Path(unquote(urlparse(url).path)) if url.startswith("file:") else folder / url
                    assert target.is_file(), (r["id"], target)
            if p.locator("#sequence-select").count():
                p.locator("#sequence-select").select_option(index=0)
                expect(p.locator(".timeline")).to_have_attribute(
                    "data-run", p.locator("#sequence-select").input_value()
                )
        if data.get("controls_replay"):
            navigate("#controls")
            for attempt in data["controls_replay"]["results"]:
                p.locator("#replay-run").select_option(attempt["run"])
                p.locator("#replay-mode").select_option(attempt["layout"])
                assert p.url.endswith("#controls/" + attempt["run"] + "/" + attempt["layout"])
                expect(p.locator("#replay-original")).to_have_attribute("href", "#task/" + attempt["run"])
                assert p.locator(".replay-frames img").evaluate_all(
                    "async images => {await Promise.all(images.map(i=>i.decode())); return images.every(i=>i.naturalWidth===960 && i.naturalHeight===600)}"
                )
                assert p.locator(".replay-frames img").evaluate_all(
                    "imgs => imgs.map(i=>i.getAttribute('src'))"
                ) == [
                    "controls-replay/" + attempt["run"] + "/" + attempt["layout"] + "/" + name
                    for name in ("overview.png", "ground.png")
                ]
        # Practical code must remain inert even when it contains markup.
        for rid, text in data.get("excerpts", {}).items():
            trial = next(r for r in data["runs"] if r["id"] == rid)
            assert trial["media"] and trial["source"] in ("main.js.txt", "World.lua.txt")
            source = (folder / "data" / rid / trial["source"]).read_text()
            assert text == source[:12000] + ("\n… See the full source file." if len(source) > 12000 else "")
            if not text:
                continue
            navigate("#task/" + rid)
            first = p.locator(".compare").first
            code = first.locator(".source-preview pre")
            expect(code).to_be_visible()
            assert code.locator("span").all_text_contents() == text.split("\n")
            assert code.locator("span *").count() == 0
            assert first.locator("button[data-play]").count() == 0
            if trial["configuration"].get("vm_source_only"):
                expect(first).to_contain_text("Player checks untested")
            if first.locator(".only-capture").count():
                captures = first.locator(".only-capture")
                if captures.get_attribute("open") is None:
                    captures.locator("summary").click()
                captures.locator("button[data-img]").last.click()
                assert captures.locator("img").get_attribute("src").endswith(trial["captures"][-1] + ".png")
        for experiment in data["experiments"]:
            current = [r for r in data["runs"] if r["experiment"] == experiment]
            jobs = [r["configuration"] for r in current]

            def values(name):
                return {c.get(name) for c in jobs}

            if len(jobs) < 2 or not all(r["kind"] == "model" for r in current):
                continue
            if any(j.get("vm_source_only") for j in jobs) and len(values("environment")) == 2:
                navigate("#experiment/" + experiment)
                expect(p.locator(".by-seed tbody tr")).to_have_count(len(values("sample_seed")))
                expect(p.locator(".by-seed tbody a")).to_have_count(len(jobs))
                assert all(
                    t in ("accepted", "rejected", "unknown")
                    for t in p.locator(".by-seed tbody a").all_text_contents()
                )
            if any(
                len(values(k)) != 1
                for k in (
                    "task_sha256",
                    "track",
                    "environment",
                    "seconds",
                    "max_cost",
                    "assets",
                    "sdk",
                    "variant",
                    "agent",
                )
            ):
                continue
            axes = [k for k in ("documentation_variant", "model", "workflow") if len(values(k)) > 1]
            if len(axes) != 1 or len(jobs) != len(values(axes[0])) * len(values("sample_seed")):
                continue
            axis = axes[0]
            navigate("#experiment/" + experiment)
            assert p.locator(".by-seed tbody tr").count() == len(values("sample_seed"))
            assert p.locator(".by-seed tbody a").count() == len(jobs)
            if axis == "documentation_variant":
                assert p.locator("article details pre").count() == len(values(axis))
            for r in current:
                navigate("#task/" + r["id"])
                b = p.locator('[data-side="B"]').input_value()
                other = next(j["configuration"] for j in current if j["id"] == b)
                assert (
                    other["sample_seed"] == r["configuration"]["sample_seed"]
                    and other[axis] != r["configuration"][axis]
                )
        browser.close()
    assert not errors, errors[:8]
    print(f"Site verified at five widths, {len(data['runs'])} records, {len(ids)} recorded tasks")


if __name__ == "__main__":
    check(Path(sys.argv[1] if len(sys.argv) > 1 else "site"))
