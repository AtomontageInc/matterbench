"""Public wording edits leave registered results intact. No network or browser required."""

import csv
import hashlib
import json
from pathlib import Path
import runpy
import subprocess

import pytest

api = runpy.run_path("website/preview.py")
pages = runpy.run_path("website/pages.py")


def test_complete_site_layer_and_registered_counts():
    generated, pictures = api["build"]()
    data = json.loads(generated["phase2/overview.json"])
    assert "phase2/results/e03/01/vm/overview.jpg" in pictures
    for slug in ("calibration", "tasks", "voxel", "mobile", "protocol"):
        assert f"phase2/{slug}/index.html" in generated
    for name, value in generated.items():
        if not name.endswith(".html"):
            continue
        header = value.decode().split("</header>", 1)[0]
        assert header.count('href="mailto:bench@atomontage.com"') == 1
        assert 'href="https://github.com/AtomontageInc/matterbench"' in header
    home = generated["index.html"].decode()
    assert home.count("data-latest-town") == 1
    progress = json.loads(generated["phase2/benchmarks/data.json"])["scene_progress"]
    assert f"{data['submitted_requests']} of 72 requests published" in home
    assert f"{progress['at_final_request']} of 18 worlds at their final request" in home
    scheduled = generated["phase2/benchmarks/iterated-scene/index.html"].decode()
    scheduled = scheduled.split("data-schedule>", 1)[1].split("</details>", 1)[0]
    assert home.count('href="/phase2/benchmarks/iterated-scene/#progress"') == 1
    assert (
        'id="progress" data-schedule>' in generated["phase2/benchmarks/iterated-scene/index.html"].decode()
    )
    assert scheduled.count("<progress ") == 9
    for group in progress["comparisons"]:
        assert (
            f'<progress value="{group["published_requests"]}" max="{group["planned_requests"]}" '
            f'aria-label="{group["slot"].upper()} published requests"'
        ) in scheduled
        slot = group["slot"]
        saved = group["published_requests"]
        if group["planned_requests"] > 2 and saved:
            n = saved // 2
            assert (
                f'href="/phase2/results/{slot}/#stage-{n}" data-town-step="{slot}">Open request {n} of 10</a>'
            ) in scheduled
        else:
            assert f'data-town-step="{slot}"' not in scheduled
    episode = generated["phase2/results/e04/index.html"].decode()
    saved = episode.count("<article data-stage")
    assert f"{saved} of 10 requests published per world" in episode
    assert 'data-planned="10"' in episode
    assert f'max="{saved}" step="1"' in episode
    lighting = episode.split('id="stage-6">', 1)[1].split("</article>", 1)[0]
    assert "workspace credits" in lighting
    assert "river surface" in lighting
    for view in ("day", "night", "return", "walk"):
        assert lighting.count(f'data-view="{view}"') == 1
        assert lighting.count(f'data-path-{view}="') == 2
    for pair in data["pairs"]:
        slot = pair["slot"]
        assert pair["path"] in home
        detail = generated[f"phase2/results/{slot}/index.html"].decode()
        assert detail.count("<article data-stage ") == pair["saved"]
        for arm in ("three", "vm"):
            item = Path(f"phase2/results/{slot}/{pair['saved']:02d}/{arm}/result.json")
            actual = json.loads(item.read_text())["review"]["counts"]
            assert actual == pair[arm]["final_counts"]


def test_wording_is_plain_text_and_requires_placeholders(tmp_path):
    source = tmp_path / "home.toml"
    source.write_text('title = "<test> & {count}"\n')
    w = pages["Wording"](tmp_path)
    assert w.html("home.title", count=2) == "&lt;test&gt; &amp; 2"
    with pytest.raises(ValueError):
        w.html("home.title")
    with pytest.raises(ValueError):
        w.html("home.nonexistent")
    source.write_text('title = "{count.__class__}"\n')
    with pytest.raises(ValueError):
        pages["Wording"](tmp_path).plain("home.title", count=1)


def test_preview_never_serves_arbitrary_paths_or_accepts_tampered_images(tmp_path):
    for name in ("/", "a/../b", "//example.test/", "C:/foo", ".git/config", "private/.env", "a//b"):
        with pytest.raises(ValueError):
            api["filename"](name)
    with pytest.raises(ValueError):
        api["verified"](b"\xff\xd8jpeg", "test.jpg", "0" * 64)
    with pytest.raises(FileExistsError):
        api["export"](tmp_path, {"index.html": b"hi"})


def test_editorial_change_is_local_to_rendered_text(monkeypatch):
    site = pages["render"]
    before = dict(site())
    monkeypatch.setitem(pages["words"].items, "home.title", "An editor’s <new> question?")
    after = dict(site())
    assert b"&lt;new&gt;" in after["index.html"]
    assert {key for key, body in before.items() if after[key] != body} == {"index.html"}


def test_tower_probe_correction_preserves_the_archived_review():
    path = Path("phase2/results/v03/01/three/result.json")
    before = path.read_bytes()
    row = json.loads(before)
    card = pages["requirements"](row)
    assert "9 of 11 hit" in card and "Original record" in card
    assert "Eleven roof, wall and jamb rays met each structure" not in card
    assert (
        "Eleven roof, wall and jamb rays met each structure"
        in row["review"]["requirements"]["buildings"]["observation"]
    )
    assert path.read_bytes() == before
    row["review"]["requirements"]["buildings"]["outcome"] = "partial"
    with pytest.raises(ValueError, match="Review note"):
        pages["requirements"](row)


@pytest.mark.parametrize("turn,meshes", [(4, 32), (5, 27), (6, 27), (7, 27)])
def test_orchard_local_notes_match_all_three_ride_records(turn, meshes):
    folder = Path(f"phase2/results/e04/{turn:02d}/three")
    row = json.loads((folder / "result.json").read_bytes())
    original = row["review"]["requirements"]["medium"]["observation"]
    for ride in ("ride-desktop", "controls-portrait", "controls-landscape"):
        key = f"{ride}/travel.csv"
        raw = (folder / key).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == row["review"]["evidence_digest"][key]
        rows = list(csv.DictReader(raw.decode().splitlines()))
        assert len(rows) >= 171
        assert {(int(r["mesh_count"]), int(r["triangles"])) for r in rows} == {(meshes, 9636)}
    card = pages["requirements"](row)
    assert f"{meshes} visible mesh objects" in card
    if turn in (5, 6):
        assert "32 visible mesh objects" in original and "32 visible mesh objects" not in card
        assert "Original record" in card
        row["review"]["evidence_digest"]["ride-desktop/travel.csv"] = "0" * 64
        with pytest.raises(ValueError, match="Review note"):
            pages["requirements"](row)


def test_latest_town_link_goes_to_a_paired_view():
    def snapshots(n):
        return [
            json.loads(Path(f"phase2/results/e04/{n:02d}/{arm}/result.json").read_bytes())
            for arm in ("vm", "three")
        ]

    assert "#stage-4-train" in pages["latest_town"]({"e04": [snapshots(4)]})
    residents = [
        json.loads(Path(f"phase2/results/e05/05/{arm}/result.json").read_bytes()) for arm in ("vm", "three")
    ]
    linked = pages["latest_town"]({"e04": [snapshots(10)], "e05": [residents]})
    assert 'href="/phase2/results/e05/#stage-5-people"' in linked and "Moving townspeople" in linked
    del residents[1]["review"]["evidence_digest"][pages["feature_asset"](residents[1], "people")]
    assert '#stage-5"' in pages["latest_town"]({"e05": [residents]})
    six, seven = snapshots(6), snapshots(7)
    assert "#stage-6-night" in pages["latest_town"]({"e04": [six]})
    link = pages["latest_town"]({"e04": [six, seven]})
    assert 'href="/phase2/results/e04/#stage-7-together"' in link and "Cooperative hunt" in link
    eight = snapshots(8)
    latest = pages["latest_town"]({"e04": [six, seven, eight]})
    assert 'href="/phase2/results/e04/#stage-8-district"' in latest and "New district" in latest
    nine = snapshots(9)
    visitors = pages["latest_town"]({"e04": [six, seven, eight, nine]})
    assert 'href="/phase2/results/e04/#stage-9-partner"' in visitors and "A second player" in visitors
    final = pages["latest_town"]({"e04": [six, seven, eight, nine, snapshots(10)]})
    assert 'href="/phase2/results/e04/#stage-10-night"' in final and "Visual polish" in final
    photo = pages["feature_asset"](seven[0], "together")
    del seven[0]["review"]["evidence_digest"][photo]
    assert '#stage-7"' in pages["latest_town"]({"e04": [six, seven]})


@pytest.mark.parametrize("arm", ["vm", "three"])
@pytest.mark.parametrize("turn", [7, 8, 9, 10])
def test_links_point_to_the_two_player_trace_used_in_the_review(arm, turn):
    folder = Path(f"phase2/results/e04/{turn:02d}/{arm}")
    row = json.loads((folder / "result.json").read_bytes())
    proof = pages["replication"](row, folder)
    pairs = [p for p in row["review"]["requirements"]["hunt"]["evidence"] if p.endswith("/pair.json")]
    if turn == 9 and arm == "vm":
        assert set(pairs) == {"hunt/pair.json", "replay/pair.json"}
        assert '/replay/pair.json">Interrupted Play again check</a>' in proof
        assert '/replay/pair.json">Both players’ readings</a>' not in proof
        assert '/hunt/pair.json">Both players’ readings</a>' in proof
    else:
        assert len(pairs) == 1
        assert f'/{pairs[0]}">Both players’ readings</a>' in proof
    if turn == 7:
        assert pairs[0] == ("hunt-b/pair.json" if arm == "vm" else "hunt-c/pair.json")
    if arm == "three":
        anchor = {
            7: "replay-the-alderbeck-hunt",
            8: "replay-the-alderbeck-hunt",
            9: "follow-a-second-player",
            10: "repeat-the-two-player-check",
        }[turn]
        assert f'phase2/README.md#{anchor}">Replay both players locally' in proof
    if turn == 10:
        files = (
            [
                "roofs/replay.csv",
                "interior-check/replay.csv",
                "festival/replay.csv",
                "trains/pair.json",
                "trains-b/pair.json",
            ]
            if arm == "vm"
            else ["festival/air.json", "festival/roofs.json", "wave/pair.json"]
        )
        for path in files:
            assert f'/{arm}/{path}">' in proof
            assert path in row["review"]["evidence_digest"]


def test_gallery_sizes_the_observed_player_in_each_town():
    checks = {
        "/phase2/results/e05/07/vm/phone/landscape-reset.jpg": "landscape",
        "/phase2/results/e05/07/vm/phone/portrait-reset.jpg": "portrait",
        "/phase2/results/e05/07/vm/overview.jpg": None,
        "/phase2/results/e05/07/vm/notice/start-2.jpg": None,
        "/phase2/results/e05/07/three/hunt/frames.jpg": None,
    }
    for slot, portraits in (("e04", {"roles", "together"}), ("e05", {"roles", "again"})):
        for arm in ("vm", "three"):
            folder = Path(f"phase2/results/{slot}/07/{arm}")
            row = json.loads((folder / "result.json").read_bytes())
            for view in ("roles", "first", "together", "again"):
                frame = pages["feature_asset"](row, view)
                assert frame in row["review"]["evidence_digest"]
                checks[f"/{folder}/{frame}"] = "portrait" if view in portraits else "landscape"

    mock = """
    const location={},addEventListener=()=>{};
    const document={querySelectorAll:()=>[],documentElement:{classList:{add(){}}}};
    """
    script = Path("website/static/study.js").read_text()
    runner = "console.log(JSON.stringify(JSON.parse(process.argv[2]).map(captureLayout)));"
    actual = subprocess.check_output(
        ["node", "-", json.dumps(list(checks))], text=True, input=mock + script + "\n" + runner
    )
    assert json.loads(actual) == list(checks.values())
