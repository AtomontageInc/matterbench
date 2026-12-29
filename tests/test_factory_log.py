"""Exercise the public log boundary without a model, Studio, browser or WebP installation."""

import json
from pathlib import Path
import runpy
from xml.etree import ElementTree

import pytest

from matterfactory import log_site
from matterfactory.design import Invalid, digest
from matterfactory.factory import integrity
from matterfactory.library import Library


@pytest.fixture
def local(tmp_path, monkeypatch):
    def encoder(cmd, *, input, **options):
        assert cmd[0] == "cwebp" and "-metadata" in cmd and "none" in cmd
        assert options["check"]
        Path(cmd[cmd.index("-o") + 1]).write_bytes(b"encoded-" + input)

    monkeypatch.setattr(log_site.shutil, "which", lambda cmd: cmd)
    monkeypatch.setattr(log_site.subprocess, "run", encoder)
    return Library(tmp_path / "factory")


def add(lib, author, sha, *, parent=None, status="ready", story="Ride to the canal."):
    if author == "codex":
        request = {"change": "Private revision"} if parent else {"brief": "Private commission"}
    else:
        request = {}
    i = lib.enqueue(author=author, parent=parent, **request)
    lib.claim(author, only=i)
    folder = lib.folder(i)
    for name in ("source", "inspection", "native/desktop"):
        (folder / name).mkdir(parents=True)
    (folder / "recipe.zip").write_bytes(b"private recipe")
    if status != "needs_review":
        (folder / "checksums.json").write_text(json.dumps(integrity(folder)))
    (folder / "events.jsonl").write_text(
        json.dumps({"time": f"2025-02-01T10:0{i}:00+01:00", "status": status, "note": "Private operator"})
        + "\n"
        + json.dumps({"time": "2030-01-01T10:01:00Z", "stage": "Private note"})
    )
    (folder / "source/proof.png").write_bytes(sha.encode())
    (folder / "inspection/operated.png").write_bytes(b"operated")
    (folder / "inspection/mounted.png").write_bytes(f"rider {i}".encode())
    (folder / "native/desktop/view.jpg").write_bytes(b"guest")
    (folder / "native/desktop/engine.log").write_text("Private engine log")
    report = {"design_sha256": digest(sha), "materials": {"bronze": 800}, "raw": "Private scan"}
    (folder / "inspection/report.json").write_text(json.dumps(report))
    info = {
        "name": "Canal cycle",
        "story": story,
        "parts": 4,
        "operations": 88,
        "moving": 2,
        "size_m": [1.1, 1.2, 0.6],
        "mode": "ride",
        "design_sha256": digest(sha),
        "files": {"proof.png": digest(sha)},
        "debug": "Private detail",
    }
    lib.update(
        i,
        status=status,
        info=info,
        fingerprint=digest(sha),
        maker={"model": "recorded-model" if author == "codex" else None, "notes": "Private notes"},
        result={"url": "https://example.test/secret"},
        workflow="Private workflow",
        error="Private error",
    )
    return i


def read_log(out):
    script = (out / "records.js").read_text()
    assert script.startswith("const FactoryLog = ") and script.endswith(";\n")
    return json.loads(script.removeprefix("const FactoryLog = ")[:-2])


def test_matterlibrary_mark_preserves_and_mirrors_bench():
    bench = ElementTree.parse("matterbench/web/mark.svg")
    library = ElementTree.parse(log_site.STATIC["mark.svg"])
    href = "{http://www.w3.org/1999/xlink}href"
    original = bench.find("{*}image")
    mirrored = library.find("{*}image")
    assert library.findtext("{*}title") == "MatterLibrary"
    assert mirrored.get(href) == original.get(href)
    assert mirrored.get("transform") == "translate(192 0) scale(-1 1) " + original.get("transform")
    assert mirrored.get("filter") == "url(#red)"
    assert library.find(".//{*}filter[@id='red']/{*}feFlood").get("flood-color") == "#ff3944"
    html = (log_site.ASSETS / "index.html").read_text()
    assert 'rel="icon" href="mark.svg"' in html
    assert 'img src="mark.svg"' in html and ">MatterLibrary</a>" in html
    assert 'href="https://bench.virtualmatter.ai/"' in html and 'src="bench-mark.svg"' in html
    assert log_site.STATIC["bench-mark.svg"].samefile("matterbench/web/mark.svg")
    link = '<a class="vm" href="https://virtualmatter.ai/"><span>Make with<br>Virtual Matter</span></a>'
    assert link in html and html.split(link)[1].lstrip().startswith('<a class="peer"')
    assert "virtual-matter.webp" not in html and "virtual-matter.webp" not in log_site.STATIC


def test_public_release_keeps_offline_copy_and_direct_links(local, tmp_path, monkeypatch):
    checker = runpy.run_path("scripts/check_factory_log.py")
    stage = checker["stage"]
    monkeypatch.setitem(stage.__globals__, "exercise", lambda *args, **kwargs: None)
    src, dest = tmp_path / "snapshot", tmp_path / "release"
    log_site.build_log(local, src, library=True)
    data, files = checker["audit"](src)
    with pytest.raises(ValueError, match="--library"):
        stage(src, dest, {**data, "library": False}, files)
    stage(src, dest, data, files)
    assert read_log(dest) == data
    assert 'href="./index.html"' in (src / "index.html").read_text()
    page = (dest / "index.html").read_text()
    assert 'data-routing="path"' in page and 'href="/"' in page
    assert 'href="/mark.svg"' in page and 'src="/records.js"' in page
    assert 'href="/site-header.css"' in page and 'href="/activity"' in page
    assert 'href="https://virtualmatter.ai/"><span>Make with<br>Virtual Matter</span></a>' in page
    assert not (dest / "virtual-matter.webp").exists() and not (src / "virtual-matter.webp").exists()
    assert 'href="#activity"' in (src / "index.html").read_text()
    assert "connect-src 'none'" in (dest / "_headers").read_text()
    routes = (dest / "_redirects").read_text().splitlines()
    assert {"/activity / 200", "/props/:job / 200", "/props/:job/:angle / 200"} <= set(routes)
    assert all(line.endswith(" / 200") for line in routes)
    assert not (src / "_redirects").exists()
    with pytest.raises(ValueError, match="new release directory"):
        stage(src, dest, data, files)
    (src / "factory.js").write_text("location.href='https://example.org'")
    with pytest.raises(ValueError, match="Unexpected Library source"):
        stage(src, tmp_path / "bad", data, files)


def test_reject_unreviewed_fields_in_public_snapshot(local, tmp_path):
    checker = runpy.run_path("scripts/check_factory_log.py")
    out = tmp_path / "site"
    log_site.build_log(local, out, library=True)
    raw = (out / "records.js").read_text()
    (out / "records.js").write_text(raw.replace('{"version":', '{"operator":"internal","version":'))
    with pytest.raises(ValueError, match="Unexpected public"):
        checker["audit"](out)


def test_edition_lineage_and_privacy(local, tmp_path):
    a = add(local, "codex", "one")
    b = add(local, "codex", "two", parent=a)
    c = add(local, "rebake", "two", parent=b, status="built")
    add(local, "rebake", "two", parent=b, status="needs_review")
    credits = tmp_path / "credits.json"
    credits.write_text(
        json.dumps(
            {
                str(a): {"sha": digest("one"), "brief": "Design a canal cycle.", "guest": True},
                str(b): {"sha": digest("two"), "change": "Moved the pedals."},
            }
        )
    )
    out = tmp_path / "site"
    stats = log_site.build_log(local, out, credits=credits)
    log = read_log(out)
    assert log["current"] == [c] and not log["library"]
    assert stats["events"] == 4 and stats["props"] == 1 and stats["designs"] == 2
    first, revision, bake, review = log["events"]
    assert first["at"] == "2025-02-01T09:01:00Z"
    assert first["model"] == "recorded-model" and first["brief"] == "Design a canal cycle."
    assert first["guest"].keys() == {"view"} and "guest" not in revision
    assert revision["change"] == "Moved the pedals."
    assert {e["origin"] for e in log["events"]} == {a}
    assert bake["design"] == revision["design"] and bake["parent"] == b and "model" not in bake
    assert bake["pictures"]["rider"] != log["designs"][str(b)]["pictures"]["rider"]
    assert review["status"] == "needs_review" and "error" not in review
    assert set(p.name for p in out.iterdir()) == {*log_site.STATIC, "records.js", "views"}
    assert not any(
        b"private" in f.read_bytes().lower()
        for f in out.rglob("*")
        if f.is_file() and f.suffix in {".webp", ".js"}
    )
    assert not any(f.suffix != ".webp" for f in (out / "views").iterdir())
    before = (out / "records.js").read_bytes()
    with pytest.raises(Invalid, match="new directory"):
        log_site.build_log(local, out)
    assert (out / "records.js").read_bytes() == before


def test_shared_and_missing_briefs(local, tmp_path):
    add(local, "workshop", "one", story="Test </script><script>prompt(1)</script>")
    add(local, "workshop", "two")
    add(local, "workshop", "three")
    notes = tmp_path / "credits.json"
    notes.write_text(
        json.dumps(
            {
                str(i): {"sha": digest(sha), "brief": "Build an interior.", "shared": True}
                for i, sha in [(1, "one"), (2, "two")]
            }
        )
    )
    out = tmp_path / "site"
    log_site.build_log(local, out, credits=notes, library=True)
    log = read_log(out)
    assert log["library"] and log["briefs"] == ["Build an interior."]
    a, b, c = log["events"]
    assert a["shared"] == b["shared"] == 0
    assert "model" not in a and "brief" not in c and "shared" not in c
    assert "<script>" not in (out / "records.js").read_text()
    assert "<script>" in log["designs"]["1"]["description"]


@pytest.mark.parametrize("kind", ["prompt", "wrong_hash", "image", "link", "note", "package"])
def test_failed_export_leaves_no_site(local, tmp_path, kind):
    item = add(local, "codex", "one")
    path = local.folder(item)
    picture = path / "source/proof.png"
    credit = {"sha": digest("one")}
    if kind == "prompt":
        credit["brief"] = "Read /Users/example/private first"
    if kind == "wrong_hash":
        credit["sha"] = digest("old")
    if kind == "image":
        picture.write_bytes(b"changed")
    if kind == "link":
        picture.unlink()
        picture.symlink_to(path / "recipe.zip")
    if kind == "note":
        credit["note"] = "Private comment"
    if kind == "package":
        (path / "recipe.zip").write_bytes(b"changed")
    notes = tmp_path / "credits.json"
    notes.write_text(json.dumps({str(item): credit}))
    out = tmp_path / "site"
    with pytest.raises(Invalid):
        log_site.build_log(local, out, credits=notes)
    assert not out.exists() and not list(tmp_path.glob(".log-*"))
