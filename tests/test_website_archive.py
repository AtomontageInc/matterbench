"""The offline project guide links to the editorial sources in the public snapshot."""

from pathlib import Path
import re
from urllib.parse import unquote, urlparse
from zipfile import ZipFile

from matterbench import snapshot
from matterbench.publish import link_guides


def test_site_editing_guide_uses_only_snapshot_entries(tmp_path):
    site = tmp_path / "site"
    site.mkdir()
    with ZipFile(site / "repository.zip", "w") as archive:
        archive.writestr("README.md", "[edit](website/README.md) [capture](phase2/settled-views.patch)")
        archive.writestr("phase2/settled-views.patch", "settled views")
        archive.writestr(
            "website/README.md",
            "[text](copy/home.toml) [folder](copy/) [layout](templates/) "
            "[licence](static/OFL.txt) [renderer](preview.py)",
        )
        archive.writestr("website/copy/home.toml", 'title = "Town"')
        archive.writestr("website/copy/../bad.toml", "private")
        archive.writestr("website/templates/card.html", "<script>throw 1</script>")
        archive.writestr("website/static/OFL.txt", "Font licence")
        archive.writestr("website/preview.py", "print('Preview')")
    link_guides(site, [])
    guide = (site / "website/README.md").read_text()
    assert "[folder](copy/contents.txt)" in guide
    assert (site / "phase2/settled-views.patch").read_text() == "settled views"
    assert (site / "website/copy/home.toml").read_text() == 'title = "Town"'
    assert (site / "website/static/OFL.txt").read_text() == "Font licence"
    assert (site / "website/preview.py.txt").read_text() == "print('Preview')"
    assert "home.toml" in (site / "website/copy/contents.txt").read_text()
    assert "bad.toml" not in (site / "website/copy/contents.txt").read_text()
    assert "card.html" in (site / "website/templates/contents.txt").read_text()
    assert not list(site.rglob("*.html"))
    assert not list(site.rglob("bad.toml"))
    assert "website" in snapshot.PUBLIC_SOURCE and "website" not in snapshot.BUILD


def test_gallery_can_open_supplement_folders_without_a_trailing_slash(tmp_path):
    with ZipFile(tmp_path / "repository.zip", "w") as archive:
        archive.writestr("README.md", "[review](phase2/ENGINEERING.md)")
        archive.writestr("phase2/ENGINEERING.md", "[supplement](supplements/e05-07#screens)")
        archive.writestr(
            "phase2/supplements/e05-07/README.md",
            "# Screens\n[one](hunt/player-1) [two](hunt/player-2/) [input](hunt/pair.json)",
        )
        archive.writestr("phase2/supplements/e05-07/hunt/player-1/start.jpg", "first")
        archive.writestr("phase2/supplements/e05-07/hunt/player-2/replay.jpg", "last")
        archive.writestr("phase2/supplements/e05-07/hunt/pair.json", "{}")
    link_guides(tmp_path, [])
    guide = tmp_path / "phase2/ENGINEERING.md"
    assert guide.read_text() == "[supplement](supplements/e05-07/README.md#screens)"
    root = tmp_path / "phase2/supplements/e05-07"
    text = (root / "README.md").read_text()
    for player, frame in ((1, "start.jpg"), (2, "replay.jpg")):
        path = f"hunt/player-{player}/contents.txt"
        assert f"]({path})" in text and frame in (root / path).read_text()
    assert "[input](hunt/pair.json)" in text and (root / "hunt/pair.json").is_file()
    assert not list(tmp_path.rglob("*.jpg"))


def test_research_guides_link_only_to_available_local_sources():
    """Some observation scripts are published solely on the evidence website."""
    root = Path.cwd().resolve()
    for guide in (root / "phase2").glob("*.md"):
        for href in re.findall(r"\]\(([^)]+)\)", guide.read_text()):
            ref = urlparse(href)
            if ref.scheme or not ref.path or ref.path.startswith("/"):
                continue
            target = (guide.parent / unquote(ref.path)).resolve()
            assert target.is_relative_to(root) and target.exists(), (guide.name, href)
