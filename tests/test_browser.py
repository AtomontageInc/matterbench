"""These are actual WebGL executions. No external service, credentials or generated JS."""

import os
from pathlib import Path
import pytest
from playwright.sync_api import Page, sync_playwright
from matterbench.browser import inspect
from matterbench.cli import historical_parser as parser
from matterbench.core import read
from matterbench.fixtures import generate
from matterbench.plan import allocate, plan
from matterbench.publish import build_site, report
from matterbench.reviews import blind, ingest, analyse
from matterbench.runner import execute

pytestmark = pytest.mark.archived_renderer


@pytest.mark.parametrize(
    "task,step,probes",
    [
        ("lighthouse", 1, {"enter", "stairs", "balcony", "spin"}),
        ("village", 1, {"interiors"}),
        ("railway", 1, {"descend", "board", "travel", "exit"}),
        ("treasure", 1, {"join", "puzzle", "collect", "counter", "win", "reset"}),
        ("evolving", 10, {"walk", "npcs", "night", "train", "join", "participate", "tunnels", "bridges"}),
    ],
)
def test_controlled_routes(checkout, task, step, probes, monkeypatch):
    def blocked_predicate(*args, **kwargs):
        pytest.fail("A delayed wait_for_function predicate can violate the player's script policy")

    monkeypatch.setattr(Page, "wait_for_function", blocked_predicate)
    w = None
    for i in range(1, step + 1):
        w = generate(task, i, w, "fixture")
    obs = inspect(w, checkout / "screens", task, step)
    assert obs["runtime"] and obs["render"] and not obs["errors"]
    assert probes <= set(obs["probes"])
    assert all(v["status"] == "pass" for v in obs["probes"].values()), obs["probes"]
    assert (checkout / "screens" / "overview.png").stat().st_size > 10000


def test_browser_to_archive_and_blind_html(checkout):
    args = parser().parse_args(["run", "--suite", "smoke", "--models", "fixture,fixture-static"])
    root = allocate(plan(args))
    rs = execute(root)
    assert sorted((r["status"], r["grade"]["passed"]) for r in rs) == [
        ("functional_failure", 1),
        ("success", 3),
    ]
    assert report(root).is_file()
    folder = blind([r["id"] for r in rs], 101)
    page = folder / "blind/index.html"
    html = page.read_text()
    assert all(r["id"] not in html for r in rs)
    index = build_site(Path("site"))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            chromium_sandbox=os.getenv("MB_CONTAINER") != "1", args=["--enable-unsafe-swiftshader"]
        )
        p = browser.new_page()
        p.goto(index.resolve().as_uri())
        assert p.locator(".card").count() == 1
        p.locator("#featured [data-play]").click()
        p.frame_locator("iframe").locator("canvas").wait_for()
        p.locator("#close").click()
        p.goto(page.resolve().as_uri())
        p.locator("#angles button").nth(1).click()
        p.locator("#pair img").evaluate_all("imgs => Promise.all(imgs.map(a=>a.decode()))")
        assert p.locator("#pair img").count() == 2
        p.locator("#pair button").first.click()
        assert p.locator("dialog").is_visible()
        p.locator("#close").click()
        p.locator("#who").fill("demo-rater")
        for i in range(2):
            p.evaluate(
                """() => {for(const s of document.querySelectorAll('select[data-side]'))s.value='3'}"""
            )
            p.locator("#winner").select_option("tie")
            p.locator("#reason").fill("Synthetic UI test, excluded from results.")
            if i == 0:
                p.locator("#next").click()
            else:
                with p.expect_download() as save:
                    p.locator("#next").click()
                save.value.save_as("votes.json")
        browser.close()
    answer = read("votes.json")
    assert answer["votes"][0]["viewpoints"] == ["overview", "ground"]
    assert answer["votes"][1]["viewpoints"] == ["overview"]
    ingest(folder, answer)
    result = analyse(folder)
    assert result["graders"] == 1 and not result["inconsistent_pairs"]
    assert result["human_ai_exact_agreement"] is None
    (folder / "blind/0-A-ground.png").write_bytes(b"changed")
    with pytest.raises(ValueError, match="image mismatch"):
        ingest(folder, {**answer, "grader": "another-rater"})


def test_reachable_coordinates_are_not_buildings(checkout):
    w = generate("village", 1, None, "fixture")
    w["parts"] = [p for p in w["parts"] if p[-1] == "floor"]
    obs = inspect(w, checkout / "flat", "village", 1)
    assert obs["render"] and obs["probes"]["interiors"]["status"] == "fail"


def test_out_of_frame_beam_cannot_pass_on_water_motion(checkout):
    w = generate("signal", 1, None, "fixture")
    for p in w["parts"]:
        if p[-1] == "beam":
            p[1] = 130
            p[3] = 130
    obs = inspect(w, checkout / "hidden", "signal", 1)
    assert obs["render"] and obs["probes"]["walk"]["status"] == "pass"
    assert obs["probes"]["spin"]["status"] == "fail"
    assert obs["probes"]["switch"]["status"] == "fail"
    row = next(x for x in obs["trace"] if x["action"] == "visibility")
    assert row["pixel_counts"] == {0: 0}


def test_reviewed_module_liveness_without_container_claims(checkout, monkeypatch):
    from matterbench import PKG
    from matterbench.raw import inspect as module_inspect

    monkeypatch.delenv("MB_CONTAINER", raising=False)
    with pytest.raises(ValueError, match="offline worker"):
        module_inspect(b"anything else")
    response = module_inspect((PKG / "guides/control.js").read_bytes())
    assert response["access"] == "native-authored-test"
    assert response["render"] and response["runtime"] and response["build"], response["errors"]
    assert not response["probes"]


def test_preserved_geometry_cannot_mask_removed_mechanics(checkout):
    from matterbench.adapters import web
    from matterbench.budget import Clock
    from matterbench.core import catalog, encode
    from matterbench.grading import grade
    from matterbench.replay import load_world

    # Compare against a separately observed original, then remove behavior while
    # leaving the complete part array unchanged. Both still have to render.
    task = catalog()["evolving"]
    run = "exp-680a295754e2-001-t0004"
    source = Path(__file__).resolve().parents[1] / "examples/exp-680a295754e2-001.zip"
    if source.exists():
        world = load_world(run, 9, source)
    else:
        world = None
        for n in range(1, 10):
            world = generate("evolving", n, world, "fixture")
    config = {"task": "evolving", "environment": "threejs", "track": "controlled"}
    before = grade(task, 9, web(encode(world), config, checkout / "baseline", 9, Clock(60)))
    assert before["passed"] == 8
    after = {**world, "features": [x for x in world["features"] if x not in ("night", "ride")]}
    result = grade(task, 10, web(encode(after), config, checkout / "changed", 10, Clock(60)), before)
    assert result["execution"]["render"] and result["status"] == "functional_failure"
    assert set(result["preservation"]["regressions"]) == {"train", "night"}
    assert {"walk", "bridges", "tunnels", "npcs", "join", "participate"} <= set(
        result["preservation"]["retained"]
    )


def test_short_visible_light_is_separated_from_original_grade(checkout):
    from matterbench.edits import apply_edits

    world = apply_edits(
        None, '[["spawn",0,0,5],["floor",0,0,0,3,14,"sand"],["beam",0,4,0,0.6],["enable","toggle"]]'
    )
    world["views"] = {"overview": [2, 5, 3, 0, 4, 0]}
    observed = inspect(world, checkout / "small", "signal", 1)
    assert observed["probes"]["walk"]["status"] == "pass"
    assert observed["probes"]["spin"]["status"] == observed["probes"]["switch"]["status"] == "fail"
    assert "restored: []" in observed["probes"]["switch"]["evidence"]
    beam = observed["beacon"]
    assert beam["qualified"] == [] and beam["isolated_pixels"]["0"] >= 50
    assert beam["without_length_floor"] == {"spin": True, "switch": True}
