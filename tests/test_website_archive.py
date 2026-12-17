"""The offline project guide links to the editorial sources in the public snapshot."""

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
