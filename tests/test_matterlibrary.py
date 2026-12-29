"""Offline recipe exchange tests. Never call a provider, run downloaded code or open Studio."""

from io import BytesIO
import json
from pathlib import Path
import runpy
import stat
import subprocess
import sys
import zipfile

import pytest

from matterfactory import log_site
from matterfactory import matterlibrary as cli
from matterfactory import recipe_catalog as rc
from matterfactory.design import digest, encode, summary
from matterfactory.editions import roadster
from matterfactory.library import Library


@pytest.fixture
def source(tmp_path):
    lib = Library(tmp_path / "factory")
    design = roadster(2)
    info = summary(design)
    number = lib.enqueue(author="workshop", family="auto")
    lib.claim("workshop", only=number)
    job = lib.folder(number)
    root = job / "source"
    # This edition predates the current compiler. Its recorded audio path is still authoritative.
    info.update(key="MF0123456789ab", files={})
    old = root / "Montage" / "MatterFactory" / info["key"]
    old.mkdir(parents=True)
    (root / "design.json").write_text(encode(design))
    (old / "MF Recipe.lua").write_text("unreviewed controller")
    (job / "private.log").write_text("private data")
    for slot in rc.MF_SOUNDS:
        name = old / f"MF {slot}.ogg"
        body = b"OggS\x00vorbis" + slot.encode()
        name.write_bytes(body)
        info["files"][name.relative_to(root).as_posix()] = digest(body)
    lib.update(number, status="ready", info=info)
    view = {"small": "1" * 24, "front": "2" * 24}
    record = dict(id=number, design=number, status="ready", brief="public brief")
    display = dict(
        name=design["name"],
        description=design["story"],
        mode=design["mode"],
        materials=["wool", "wood"],
        pictures=view,
        parts=len(design["parts"]),
        moving=info["moving"],
    )
    data = {
        "current": [number],
        "events": [record, dict(record, id=99, status="needs_review")],
        "designs": {str(number): display},
        "library": True,
    }
    return lib, data, old


@pytest.fixture
def api(source, tmp_path):
    lib, data, _ = source
    out = tmp_path / "public"
    rc.catalog(lib, data, out)
    return out


def test_catalog_is_curated_repeatable_and_does_not_copy_the_job(source, api, tmp_path):
    lib, data, old = source
    second = tmp_path / "other"
    index = rc.catalog(lib, data, second)
    assert index["count"] == 1 and index["client"]["sha256"] == digest(rc.CLI.read_bytes())
    assert sorted(str(f.relative_to(second)) for f in second.rglob("*") if f.is_file()) == [
        "catalog.json",
        "matterlibrary.py",
        "recipes/1.zip",
    ]
    assert (api / "catalog.json").read_bytes() == (second / "catalog.json").read_bytes()
    c = cli.Catalog(api / "catalog.json")
    item = c.resolve(1)
    assert item["entry"].startswith("Montage/MatterFactory/") and old.name not in item["entry"]
    files = c.files(item)
    assert len(files) == 14 and b"self:resolution()" in files[item["entry"]]
    assert json.loads(files["design.json"]) == roadster(2)
    assert not any(b"private data" in x or b"unreviewed controller" in x for x in files.values())
    assert sum(k.endswith(".ogg") for k in files) == 3
    assert (old / "MF Recipe.lua").read_text() == "unreviewed controller"
    with pytest.raises(ValueError, match="new catalog"):
        rc.catalog(lib, data, api)
    with pytest.raises(ValueError, match="current"):
        rc.catalog(lib, data, tmp_path / "bad", selected=[99])
    with pytest.raises(ValueError, match="Unreviewed"):
        rc.catalog(lib, dict(data, current=[99]), tmp_path / "bad")
    assert not (tmp_path / "bad").exists()


@pytest.mark.parametrize("reason", ["design", "audio", "symlink", "wrong title", "duplicate"])
def test_failed_release_leaves_no_partial_downloads(source, tmp_path, reason):
    lib, data, old = source
    f = old / "MF click.ogg"
    if reason == "audio":
        f.write_bytes(b"changed")
    elif reason == "design":
        (lib.folder(1) / "source/design.json").write_text(encode(roadster(3)))
    elif reason == "symlink":
        real = tmp_path / "real"
        f.rename(real)
        f.symlink_to(real)
    elif reason == "wrong title":
        data["designs"]["1"]["name"] = "Other"
    else:
        data["current"].append(1)
    with pytest.raises(ValueError):
        rc.catalog(lib, data, tmp_path / "bad")
    assert not (tmp_path / "bad").exists()


def test_study_is_pinned_and_has_its_density_guide(tmp_path):
    kits = tmp_path / "Kits"
    (kits / "Studies").mkdir(parents=True)
    display = dict(
        name="Fan palm",
        description="Wind in the leaves",
        mode="Wind",
        parts=2,
        moving=1,
        pictures={"small": "a" * 24},
        materials=["wood"],
    )
    guide = dict(
        defaultVpm=64,
        groups=[
            dict(label="Leaves", vpm=128, parts=[["Frond", 64]]),
            dict(label="Trunk", vpm=64, parts=[["Stem", 64]]),
        ],
    )
    data = dict(
        events=[
            dict(
                id=80002,
                status="built",
                design=80002,
                study=dict(keywords=["tree", "tropical"], resolution=guide),
            )
        ],
        current=[80002],
        designs={"80002": display},
    )
    sources = {
        "Studies/ML Palm.lua": b"-- palm",
        "Studies/ML Viewer.lua": b"-- viewer",
        "Place Palm.lua": b"-- demo",
    }
    for slot in rc.STUDY_SOUNDS:
        sources["Studies/ML Palm " + slot + ".ogg"] = b"OggS\x00vorbis" + slot.encode()
    entry = dict(
        id="palm",
        lua="Studies/ML Palm.lua",
        sha256=digest(sources["Studies/ML Palm.lua"]),
        demo="Place Palm.lua",
        title=display["name"],
        description=display["description"],
        category="Plant",
        settings={"height": 4},
        allowed={},
        controls=[dict(id="wind", title="Breeze", key="E")],
        objects=2,
        joints=1,
        anchors={"Crown": [0, 4, 0]},
        bounds={},
        editions=[],
        adaptation="Set the height.",
        resolution=dict(
            defaultVpm=64,
            parts=[dict(id="Frond", originalVpm=64, group="a"), dict(id="Stem", originalVpm=64, group="b")],
            groups=[dict(label="Leaves", id="a", vpm=128), dict(label="Trunk", id="b", vpm=64)],
        ),
    )
    sources["catalog.json"] = json.dumps({"items": [entry], "private": "test record"}).encode()
    for path, body in sources.items():
        (kits / path).write_bytes(body)
    (kits / "SHA256SUMS").write_text("".join(f"{digest(blob)}  {p}\n" for p, blob in sources.items()))
    out = tmp_path / "api"
    rc.catalog(None, data, out, kits)
    c = cli.Catalog(out / "catalog.json")
    item = c.resolve(cli.SITE + "/props/80002/motion#resolution")
    assert c.resolve("Palm") == c.resolve("breeze") == c.resolve("tree") == c.resolve("crown") == item
    result = cli.inspect_recipe(c, item)
    assert result["kit"]["resolution"] == guide and result["kit"]["settings"] == {"height": 4}
    assert result["kit"]["controls"][0]["key"] == "E"
    assert c.files(item)[entry["lua"]] == sources[entry["lua"]]
    assert "test record" not in repr(result) and "private" not in result["kit"]

    # A newer viewer can serve new packages while older releases retain their
    # exact archive bytes and the same public import path.
    viewer = "Studies/ML Viewer.lua"
    original = sources[viewer]
    version = digest(original)
    archived = f"Viewers/{version}/ML Viewer.lua"
    (kits / archived).parent.mkdir(parents=True)
    (kits / archived).write_bytes(original)
    (kits / viewer).write_bytes(b"-- new viewer")
    sources[archived], sources[viewer] = original, b"-- new viewer"
    entry["viewerSha256"] = version
    sources["catalog.json"] = json.dumps({"items": [entry]}).encode()
    (kits / "catalog.json").write_bytes(sources["catalog.json"])
    (kits / "SHA256SUMS").write_text("".join(f"{digest(blob)}  {p}\n" for p, blob in sources.items()))
    again = tmp_path / "again"
    rc.catalog(None, data, again, kits)
    assert (out / item["archive"]).read_bytes() == (again / item["archive"]).read_bytes()
    sums = rc.study_index(kits)[1]
    latest, _, _ = rc.study(
        kits, {k: v for k, v in entry.items() if k != "viewerSha256"}, sums, display, guide
    )
    assert latest[viewer] == b"-- new viewer"
    for bad in ("../escape", None, True, "1" * 64):
        with pytest.raises(ValueError, match="viewer"):
            rc.study(kits, {**entry, "viewerSha256": bad}, sums, display, guide)
    (kits / archived).write_bytes(b"-- modified")
    with pytest.raises(ValueError, match="Changed recipe member"):
        rc.catalog(None, data, tmp_path / "changed-viewer", kits)
    (kits / archived).write_bytes(original)
    guide["groups"][0]["vpm"] = 32
    with pytest.raises(ValueError, match="resolution"):
        rc.catalog(None, data, tmp_path / "bad", kits)
    guide["groups"][0]["vpm"] = 128
    (kits / entry["lua"]).write_bytes(b"changed")
    with pytest.raises(ValueError, match="Changed recipe"):
        rc.catalog(None, data, tmp_path / "bad", kits)


def test_cli_runs_in_isolation_and_never_overwrites(api, tmp_path):
    def run(*args):
        return subprocess.run(
            [
                sys.executable,
                "-IB",
                str(api / "matterlibrary.py"),
                "--catalog",
                str(api / "catalog.json"),
                *args,
            ],
            capture_output=True,
            text=True,
            cwd=tmp_path,
        )

    assert run("--version").stdout.strip().endswith(cli.VERSION)
    hits = json.loads(run("search", "WoOd", "--json").stdout)
    assert hits["total"] == 1 and hits["results"][0]["id"] == 1
    url = hits["results"][0]["page"]
    view = json.loads(run("info", url + "/turn#resolution", "--json").stdout)
    assert view["id"] == 1 and view["kit"]["defaultVpm"] == 128
    assert run("read", "#1", "--count", "1").stdout.startswith("-- Rest-space")
    assert run("read", "1", "--file", "../catalog.json").returncode == 1
    assert run("get", "1", "--sha256", "f" * 64).returncode == 1
    dest = tmp_path / "matterlibrary-1"
    assert not dest.exists()
    result = run("get", view["name"], "--sha256", view["sha256"], "--json")
    assert result.returncode == 0, result.stderr
    assert Path(json.loads(result.stdout)["source"]) == dest / view["entry"]
    (dest / "README.md").write_text("my edits")
    assert run("get", "1").returncode == 1
    assert (dest / "README.md").read_text() == "my edits"
    assert run("show", "99").returncode == 1
    assert run("get", "https://elsewhere.test/props/1").returncode == 1
    assert run("list", "--limit", "0").returncode == 1


def test_catalog_search_and_alias_are_distinct(api):
    file = api / "catalog.json"
    d = json.loads(file.read_text())
    first = d["recipes"][0]
    second = dict(
        first, id=10, archive="recipes/10.zip", name="Máritime Shelter", alias="fort", tags=["fort", "wood"]
    )
    d.update(count=2, recipes=[first, second])
    file.write_text(json.dumps(d))
    c = cli.Catalog(file)
    assert c.resolve("fort") == c.resolve("maritime") == c.resolve("#10") == second
    assert c.resolve(cli.SITE + "/#prop/10/front") == second
    assert c.search("wood", 1, 1)["total"] == 2
    assert c.search("wood", 1, 1)["results"][0]["id"] == 10
    assert c.search("99")["total"] == 0
    with pytest.raises(ValueError, match="Ambiguous"):
        c.resolve("wood")
    with pytest.raises(ValueError, match="catalog"):
        cli.Catalog("http://example.test/catalog.json")


@pytest.mark.parametrize(
    "change",
    [
        dict(archive="../private.zip"),
        dict(archive="https://elsewhere.test/file.zip"),
        dict(id=True),
        dict(bytes=-1),
        dict(preview="file:///tmp/other"),
        dict(name="\x1b[34m"),
        dict(sha256="hello"),
        dict(tags=[None]),
        dict(moving=999),
        dict(defaultVpm=0),
        dict(alias="A/B"),
    ],
)
def test_bad_index_is_rejected(api, change):
    file = api / "catalog.json"
    d = json.loads(file.read_text())
    d["recipes"][0].update(change)
    with pytest.raises(ValueError):
        cli.validate_index(d)


@pytest.mark.parametrize(
    "extra",
    [
        "../../other.lua",
        "/tmp/x.lua",
        "..\\files.lua",
        "script.exe",
        "CON.lua",
        "readme.md",
        "some.link",
        "link.lua",
    ],
)
def test_unsafe_archive_members_are_rejected_before_writing(api, tmp_path, extra):
    c = cli.Catalog(api / "catalog.json")
    item = c.resolve(1)
    original = c.location(item).read_bytes()
    buf = BytesIO(original)
    with zipfile.ZipFile(buf, "a") as z:
        info = zipfile.ZipInfo(extra)
        if extra == "link.lua":
            info.external_attr = (stat.S_IFLNK | 0o777) << 16
        z.writestr(info, "other.lua")
    blob = buf.getvalue()
    with pytest.raises(ValueError, match="differs"):
        cli.package_files(blob, item)
    with pytest.raises(ValueError):
        cli.package_files(blob, dict(item, bytes=len(blob), sha256=digest(blob)))
    assert not (tmp_path / "other.lua").exists()


def test_mcp_negotiates_and_only_fetch_writes_to_cache(api, tmp_path):
    c = cli.Catalog(api / "catalog.json")
    cache = tmp_path / "agent"

    def call(method, **params):
        return cli.rpc(c, dict(jsonrpc="2.0", id=4, method=method, params=params), cache)

    assert cli.rpc(c, dict(jsonrpc="2.0", method="notifications/initialized"), cache) is None
    init = call("initialize", protocolVersion="2025-06-18")["result"]
    assert init["protocolVersion"] == "2025-06-18" and init["capabilities"] == {"tools": {}}
    discovery = call("server/discover")["result"]
    assert discovery["supportedVersions"] == [cli.MODERN] and discovery["resultType"] == "complete"
    meta = {cli.KEY + "protocolVersion": cli.MODERN}
    tools = call("tools/list", _meta=meta)["result"]
    assert tools["_meta"][cli.KEY + "serverInfo"] == cli.SERVER
    assert [t["name"] for t in tools["tools"]] == [
        "search_recipes",
        "get_recipe",
        "read_recipe",
        "plan_import",
        "fetch_recipe",
    ]
    assert call("remove_recipe")["error"]["code"] == -32601

    def run(name, **args):
        result = call("tools/call", name=name, arguments=args)["result"]
        assert not result["isError"], result
        return json.loads(result["content"][0]["text"])

    assert run("search_recipes", query="wood")["total"] == 1
    assert run("get_recipe", recipe="1")["kit"]["kind"] == "workshop"
    assert run("read_recipe", recipe="1", start=1, count=2)["next_line"] == 3
    for name, args in [
        ("read_recipe", dict(recipe="1", file="../../private.log")),
        ("read_recipe", dict(recipe="1", count=True)),
        ("fetch_recipe", dict(recipe="1", out="/tmp")),
        ("get_recipe", dict(recipe="1", catalog="file:///private")),
        ("fetch_recipe", dict(recipe="99")),
    ]:
        assert call("tools/call", name=name, arguments=args)["result"]["isError"]
    assert not cache.exists()
    saved = run("fetch_recipe", recipe="1")
    assert Path(saved["directory"]).parent == cache
    assert run("fetch_recipe", recipe="1") == saved
    Path(saved["source"]).write_text("-- user changes")
    assert call("tools/call", name="fetch_recipe", arguments={"recipe": "1"})["result"]["isError"]
    assert Path(saved["source"]).read_text() == "-- user changes"


def test_release_opt_in_is_required_for_source(source, tmp_path, monkeypatch):
    lib, data, _ = source
    checker = runpy.run_path("scripts/check_factory_log.py")
    stage = checker["stage"]
    monkeypatch.setitem(stage.__globals__, "exercise", lambda *a, **kw: None)
    base = tmp_path / "gallery"
    (base / "views").mkdir(parents=True)
    for name, path in log_site.STATIC.items():
        (base / name).write_bytes(path.read_bytes())
    thumb = "views/" + "1" * 24 + ".webp"
    (base / thumb).write_bytes(b"preview")
    files = set(log_site.STATIC) | {thumb}
    private, public = tmp_path / "offline", tmp_path / "public"
    stage(base, private, data, files)
    assert not (private / "api").exists() and "data-recipes" not in (private / "index.html").read_text()
    stage(base, public, data, files, recipes=lib.home)
    assert 'data-recipes="v1"' in (public / "index.html").read_text()
    assert cli.Catalog(public / "api/v1/catalog.json").resolve("1")["id"] == 1
    guide = (public / "api/index.html").read_text()
    hints = (public / "llms.txt").read_text()
    assert "recipes/1.zip" in guide and "fetch_recipe" in hints
    for term in ("git-source", "comment_recipe", "git.clone", "--maker", "feedback", "checkout"):
        assert term not in guide and term not in hints
    assert (public / "api/v1/matterlibrary.py").read_bytes() == rc.CLI.read_bytes()
    assert not (public / "api/v1/recipes/99.zip").exists()
    assert not any(p.name in {"factory.sqlite3", "private.log"} for p in public.rglob("*"))

    _, _, row = _publication(source, public / "api/v1", tmp_path)
    approvals = tmp_path / "approval.json"
    approvals.write_text(json.dumps({"1": row}))
    hosted = tmp_path / "hosted"
    stage(base, hosted, data, files, recipes=lib.home, publications=approvals)
    guide = (hosted / "api/index.html").read_text()
    assert "comment_recipe" in guide and 'id="git-source"' in guide
    assert "git.clone" in (hosted / "llms.txt").read_text()
    assert (hosted / "git/1.git/HEAD").exists() and (hosted / "community.js").exists()
    for name in ("admin.js", "admin.css"):
        assert (hosted / name).is_file()
        assert '"/' + name + '"' in (hosted / "index.html").read_text()
        assert not (private / name).exists()
    tree = json.loads((hosted / "released/1.json").read_bytes())
    original = cli.Catalog(hosted / "api/v1/catalog.json")
    item = original.resolve(1)
    assert tree["head"] == item["git"]["head"]
    assert set(tree["files"]) == set(original.files(item)) | {"MatterLibrary.json"}
    assert set(tree["files"].values()) <= set(tree["objects"])


def test_status_change_disables_stale_approval(source, tmp_path):
    lib, data, _ = source
    data["events"][0]["status"] = "built"
    with pytest.raises(ValueError, match="status changed"):
        rc.catalog(lib, data, tmp_path / "bad")
    assert not (tmp_path / "bad").exists()


def test_source_distribution_rejects_private_references_and_loaders():
    for text in (
        "https://example.test/work",
        "/Users/test/project",
        "loadfile('another')",
        "os.execute('other')",
    ):
        with pytest.raises(ValueError):
            rc.validate_payload({"src.lua": text.encode()})


def _publication(source, api, tmp_path):
    from matterfactory.provenance import prepare_history

    lib, data, _ = source
    data["events"] = data["events"][:1]
    event = data["events"][0]
    event.update(at="2026-03-01T10:00:00Z", origin=1, parent=None)
    item = json.loads((api / "catalog.json").read_bytes())["recipes"][0]
    row = dict(
        maker="a-maker",
        publisher="publisher",
        title=item["name"],
        origin=1,
        sha256=item["sha256"],
        publishedAt="2026-03-02T10:00:00Z",
        sourceAt="2026-03-03T10:00:00Z",
    )
    root = tmp_path / "gallery"
    (root / "api").mkdir(parents=True)
    api.rename(root / "api/v1")
    prepare_history(root, data, lib, {"1": row})
    catalog = cli.Catalog(root / "api/v1/catalog.json")
    catalog.refresh()
    return catalog, root, row


def test_standalone_git_history_and_exact_maker_filter(source, api, tmp_path):
    c, root, row = _publication(source, api, tmp_path)
    assert c.search(maker="a-maker")["total"] == 1
    assert c.search("@A-MAKER")["total"] == 1
    assert c.search(maker="publisher")["total"] == 0
    assert c.search(maker="a")["total"] == 0
    item = c.resolve(1)
    release = cli.history(c, item)
    assert release["publisher"] == "publisher" and release["maker"] == "a-maker"
    assert release["events"][0]["at"] < release["publishedAt"] < release["sourceAt"]
    assert item["sha256"] == row["sha256"]
    folder = tmp_path / "own"
    result = cli.checkout(c, item, folder)
    assert result["head"] == item["git"]["head"]
    assert subprocess.check_output(["git", "-C", str(folder), "remote"]) == b""
    assert subprocess.check_output(["git", "-C", str(folder), "rev-list", "--count", "HEAD"]) == b"2\n"
    people = subprocess.check_output(["git", "-C", str(folder), "log", "--format=%an %cn"])
    assert people.splitlines() == [b"@a-maker @publisher"] * 2
    for name, value in c.files(item).items():
        assert (folder / name).read_bytes() == value
    with pytest.raises(ValueError, match="new directory"):
        cli.checkout(c, item, folder)
    (root / "api/v1" / item["git"]["file"]).write_bytes(b"invalid")
    with pytest.raises(ValueError, match="bundle differs"):
        cli.checkout(c, item, tmp_path / "bad")
    assert not (tmp_path / "bad").exists()


def test_empty_public_catalog_and_malformed_edit_history(source, api, tmp_path):
    c, _, _ = _publication(source, api, tmp_path)
    item = c.resolve(1)
    assert not cli.validate_index(dict(schema="matterlibrary/v1", count=0, recipes=[]))
    for parents in ("abcdef", ["HEAD"], [None], ["a" * 40] * 1025):
        row = dict(item, git=dict(item["git"], parents=parents))
        with pytest.raises(ValueError, match="Unexpected Git release"):
            cli.validate_index(dict(schema="matterlibrary/v1", count=1, recipes=[row]))
    row = dict(item, git=dict(item["git"], parents=["f" * 40]))
    with pytest.raises(ValueError, match="commits differ"):
        cli.checkout(c, row, tmp_path / "unverified")
    assert not (tmp_path / "unverified").exists()


def test_later_workshop_history_cannot_rewrite_a_released_git_commit(source, api, tmp_path):
    from matterfactory.provenance import make_bundle

    c, _, credits = _publication(source, api, tmp_path)
    item = c.resolve(1)
    release = cli.history(c, item)
    for key in ("git", "id", "sourceAt", "sha256"):
        release.pop(key)
    release["events"].append(dict(id=9, at="2026-03-04T10:00:00Z", status="ready"))
    again = make_bundle(tmp_path / "again.bundle", release, c.files(item), credits, tmp_path / "again.git")
    assert again["head"] == item["git"]["head"] and again["catalog"] == item["git"]["catalog"]
    assert len(release["events"]) == 2


def test_publication_review_cannot_drift(source, api, tmp_path):
    from matterfactory.provenance import verified, design_diff

    c, _, row = _publication(source, api, tmp_path)
    item = c.resolve(1)
    for k, v in [
        ("maker", "Name Here"),
        ("origin", 5),
        ("sha256", "1" * 64),
        ("publishedAt", "2027-01-01T00:00:00Z"),
    ]:
        with pytest.raises(ValueError):
            verified(dict(row, **{k: v}), source[1]["events"][0], item)
    first = {"parts": [dict(id="door", brushes=["private"])]}
    second = {"parts": [dict(id="door", brushes=[2, 3]), dict(id="wheel", brushes=[5])]}
    assert design_diff(first, first) == {}
    assert design_diff(first, second) == dict(
        added=["wheel"], changed=["door"], brushes=[1, 3], objects=[1, 2]
    )


def test_agent_tool_is_opt_in_bound_to_origin_and_explicit(monkeypatch, api, tmp_path):
    token = "mlc_" + "f" * 64
    monkeypatch.setenv("MATTERLIBRARY_AGENT_TOKEN", token)
    c = cli.Catalog(api / "catalog.json")
    c.allow_comments = True
    with pytest.raises(ValueError, match="official"):
        cli.post_comment(c, 1, "Hello", "note", True, "x" * 20)
    assert cli.COMMENT_TOOL not in cli.tools_for(c)
    c = cli.Catalog(cli.DEFAULT_CATALOG)
    assert cli.COMMENT_TOOL not in cli.tools_for(c)
    c.allow_comments = True
    assert cli.COMMENT_TOOL in cli.tools_for(c)
    args = dict(recipe="80002", text="Works.", kind="worked", operation_id="n" * 24, confirm=False)
    with pytest.raises(ValueError):
        cli.invoke(c, "comment_recipe", args, tmp_path)

    class Opener:
        def open(self, req, timeout):
            assert req.full_url == "https://library.virtualmatter.ai/community/items/80002/comment"
            assert req.get_header("Authorization") == "Bearer " + token
            assert json.loads(req.data) == dict(text="Works.", kind="worked", nonce="n" * 24)
            r = BytesIO(b'{"posted":123,"feedback":{}}')
            r.status = 200
            return r

    monkeypatch.setattr(cli, "build_opener", lambda *a: Opener())
    args["confirm"] = True
    assert cli.invoke(c, "comment_recipe", args, tmp_path)["comment"] == 123


def test_public_git_clone_is_read_only_and_minimal(source, api, tmp_path):
    from functools import partial
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
    from threading import Thread
    from matterfactory.provenance import git_run

    catalog, root, _ = _publication(source, api, tmp_path)
    release = catalog.resolve(1)["git"]
    assert release["clone"] == cli.SITE + "/git/1.git"
    exposed = root / "git/1.git"
    files = {p.relative_to(exposed).as_posix() for p in exposed.rglob("*") if p.is_file()}
    assert len(files) == 5
    assert files >= {"HEAD", "info/refs", "objects/info/packs"}
    assert len(list((exposed / "objects/pack").glob("pack-*.idx"))) == 1
    assert len(list((exposed / "objects/pack").glob("pack-*.pack"))) == 1
    assert (exposed / "info/refs").read_text() == release["head"] + "\trefs/heads/main\n"
    with ThreadingHTTPServer(
        ("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(root))
    ) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            repo = tmp_path / "independent"
            url = f"http://127.0.0.1:{server.server_port}/git/1.git"
            git_run(tmp_path, "clone", "--origin", "library", "--template=", "--", url, str(repo))
            assert git_run(repo, "remote") == b"library\n"
            assert git_run(repo, "rev-parse", "HEAD").decode().strip() == release["head"]
            for name, data in catalog.files(catalog.resolve(1)).items():
                assert (repo / name).read_bytes() == data
            git_run(repo, "fsck", "--strict")
        finally:
            server.shutdown()
            thread.join()


def _native_fixture(tmp_path, **extra):
    """Small inert model, archive metadata and controller, independent of Studio."""
    folder = tmp_path / "approved"
    folder.mkdir(exist_ok=True)
    view = {"front": "1" * 24, "small": "2" * 24}
    guide = {
        "defaultVpm": 128,
        "note": "Keep the shell separate.",
        "groups": [{"label": "Shell", "vpm": 128, "parts": [["Shell", 256]]}],
        "layouts": [],
    }
    files = {
        "Recipe.lua": b"return {}",
        "Use.lua": b"return {}",
        "README.md": b"Read me",
        "Project/Parts/Shell.am": b"AMSCENE\x00physical data",
        "Project/Parts/Shell.am.zma": b"<atomontage/>",
        "Project/Radio.aePrefab": b"<atomontage/>",
        "Project/Radio.aePrefab.zma": b"<atomontage/>",
        **extra,
    }
    meta = dict(
        schema="matterlibrary-recipe/v1",
        id=81019,
        name="Radio",
        kind="native",
        engine=rc.ENGINE,
        maker="a-maker",
        publisher="publisher",
        collection="Field kits",
        category="equipment",
        entry="Recipe.lua",
        install="Use.lua",
        parts=1,
        defaultVpm=128,
        resolution=guide,
        sha256={k: digest(v) for k, v in files.items()},
    )
    files["recipe.json"] = json.dumps(meta).encode()
    file = folder / "81019.zip"
    with zipfile.ZipFile(file, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for name, value in files.items():
            z.writestr(name, value)
    native = dict(
        collection=meta["collection"],
        category=meta["category"],
        resolution=guide,
        keywords=["portable"],
        proof="In the player",
        tuning="Move the radio",
        order=1,
        scripts=2,
        models=1,
        sounds=0,
        files=len(files),
        bytes=file.stat().st_size,
        sha256=digest(file.read_bytes()),
        related=[],
        views=[dict(id="front", kind="capture", key=view["front"], caption="Full assembly")],
    )
    event = dict(
        id=81019,
        at="2026-03-01T10:00:00Z",
        design=81019,
        origin=81019,
        parent=None,
        status="built",
        native=native,
        author="import",
        model="Imported",
        brief="Radio kit",
    )
    design = dict(
        name=meta["name"],
        description="A field radio.",
        mode="place",
        parts=1,
        moving=0,
        brushes=0,
        size=[0.2, 0.3, 0.2],
        materials=["paint"],
        pictures=view,
    )
    return folder, event, design, files


def test_native_catalog_legacy_clients_and_asset_scope(source, tmp_path):
    from matterfactory.log_native import check_native

    version_catalog = runpy.run_path("scripts/check_factory_log.py")["version_catalog"]
    from matterfactory.provenance import verified

    lib, data, _ = source
    folder, event, design, files = _native_fixture(tmp_path)
    check_native(event["native"], design)
    data["current"].append(event["id"])
    data["events"].append(event)
    data["designs"][str(event["id"])] = design
    with pytest.raises(ValueError, match="verified native"):
        rc.catalog(lib, data, tmp_path / "unverified")
    root = tmp_path / "release"
    rc.catalog(lib, data, root / "api/v1", native_kits=folder)
    version_catalog(root)
    web = cli.Catalog(root / "api/v2/catalog.json")
    legacy = cli.Catalog(root / "api/v1/catalog.json")
    assert legacy.search()["total"] == 1
    assert web.search()["total"] == 2
    assert web.search("@A-MAKER portable")["total"] == 1
    assert web.files(web.resolve(1)) == legacy.files(legacy.resolve(1))
    row = web.resolve("Radio")
    assert web.files(row) == files
    assert cli.read_source(web, row, "Project/Radio.aePrefab")["text"] == "<atomontage/>"
    with pytest.raises(ValueError, match="text file"):
        cli.read_source(web, row, "Project/Parts/Shell.am")
    credits = dict(
        maker="a-maker",
        publisher="publisher",
        title="Radio",
        origin=81019,
        publishedAt=event["at"],
        sourceAt=event["at"],
        sha256=row["sha256"],
    )
    verified(credits, event, row)
    with pytest.raises(ValueError, match="Review public"):
        verified(dict(credits, maker="someone-else"), event, row)
    with pytest.raises(ValueError, match="differs"):
        rc.native_archive(folder, 81019, "Radio", dict(event["native"], sha256="0" * 64))
    with pytest.raises(ValueError, match="Bad archive"):
        cli.validate_index(
            dict(
                schema="matterlibrary/v1",
                count=1,
                recipes=[dict(row, kind="workshop", bytes=cli.ARCHIVE_LIMIT + 1)],
            )
        )


@pytest.mark.parametrize(
    "filename,payload,pattern",
    [
        ("Project/file.am", b"not a voxel file", "signature"),
        ("Project/file.ogg", b"OggSerror", "audio"),
        ("Project/unlisted.am", b"AMSCENE\x00binary", "asset metadata"),
        ("Project/Code.lua", b'load("test")', "source loader"),
        ("Project/CC Player/Controller Human.lua", b"return {}", "native controller"),
        ("Project/file.mp3", b"invalid", "signature"),
        ("Project/note.md", b"external https://example.invalid", "private or external"),
        ("Project/file.js", b"extra", "Unsupported"),
        ("Project/../stock.lua", b"return {}", "Unsafe"),
        ("Readme.md", b"extra", "Unexpected recipe member"),
    ],
)
def test_native_import_rejects_unreviewed_content(tmp_path, filename, payload, pattern):
    folder, event, design, _ = _native_fixture(tmp_path, **{filename: payload})
    with pytest.raises(ValueError, match=pattern):
        rc.native_archive(folder, event["id"], design["name"], event["native"])


def test_native_snapshot_includes_only_approved_images_and_is_reusable(tmp_path):
    from types import SimpleNamespace
    from matterfactory.log_native import append_native

    folder, event, design, _ = _native_fixture(tmp_path)
    plate = event["native"]
    view = folder / "views"
    view.mkdir()
    contents = b"RIFF\x10\x00\x00\x00WEBPtest image"
    key = digest(contents)[:24]
    (view / f"{key}.webp").write_bytes(contents)
    (view / "ignored.webp").write_bytes(b"not selected")
    design["pictures"] = {"front": key, "small": key}
    plate["views"][0]["key"] = key
    path = folder / "native.json"
    item = {k: event[k] for k in ("id", "at", "native", "model", "brief")}
    item["design"] = design
    path.write_text(json.dumps({"schema": "matterlibrary-native/v1", "items": [item]}))
    captures = tmp_path / "public"
    captures.mkdir()

    def fresh():
        return dict(current=[], events=[], designs={})

    data = fresh()
    append_native(data, path, SimpleNamespace(path=captures))
    assert data["events"] == [event]
    assert data["designs"] == {81019: design}
    assert [f.name for f in captures.iterdir()] == [key + ".webp"]
    with pytest.raises(ValueError, match="Duplicate"):
        append_native(data, path, SimpleNamespace(path=captures))
    (view / f"{key}.webp").write_bytes(contents + b"tamper")
    with pytest.raises(ValueError, match="Changed native"):
        append_native(fresh(), path, SimpleNamespace(path=captures))


def test_uid_revision_keeps_the_parent_and_checks_inventories_before_staging(
    source, api, tmp_path, monkeypatch
):
    from matterfactory import asset_uids as ids
    from matterfactory import source_revisions as revisions

    c, root, row = _publication(source, api, tmp_path)
    revisions.write_script(root, "records.js", "FactoryLog", source[1])
    old = c.resolve(1)
    original = c.files(old)
    files = dict(original)
    meta = json.loads(files["recipe.json"])
    roles = {role: f"{i:032x}" for i, role in enumerate(ids.WORKSHOP_ROLES, 1)}
    records = {
        roles[role]: {
            "type": "AudioFile" if role in ids.AUDIO_ROLES else "LuaFile",
            "member": "Montage/" + meta["assetFolder"] + "/" + member,
        }
        for role, member in ids.WORKSHOP_ROLES.items()
    }
    receipt = {"assetUids": records, "bindings": {**roles, "touch": ids.TOUCH}}
    ids.bind_source(files, meta, receipt)
    files["recipe.json"] = rc.dump(meta)
    update = tmp_path / "updates/1"
    update.mkdir(parents=True)
    change = {"base": old["sha256"], "head": old["git"]["head"], "files": {}}
    for path, body in files.items():
        if original[path] != body:
            (update / path).write_bytes(body)
            change["files"][path] = digest(body)
    spec = {
        "schema": "matterlibrary-operator-updates/v1",
        "actor": "maintainer",
        "at": "2026-03-04T10:00:00Z",
        "items": {"1": change},
    }
    manifest = tmp_path / "revisions.json"
    manifest.write_bytes(rc.dump(spec))
    revisions.apply_revisions(root, manifest)
    with pytest.raises(ValueError, match="Review current source"):
        revisions.apply_revisions(root, manifest)
    c = cli.Catalog(root / "api/v1/catalog.json")
    new = c.resolve(1)
    assert new["git"]["parents"] == [old["git"]["head"]]
    assert new["sourceAt"] == row["sourceAt"] and new["maker"] == row["maker"]
    assert cli.history(c, new)["edits"][-1]["actor"] == "maintainer"
    assert c.files(new) == files
    repo = tmp_path / "with-both-versions"
    cli.checkout(c, new, repo)
    assert (
        subprocess.check_output(["git", "-C", str(repo), "show", "HEAD^:recipe.json"])
        == original["recipe.json"]
    )

    # A model can't choose a path, fetch the archive or make scene changes by planning.
    saved = c.files
    monkeypatch.setattr(c, "files", lambda item: pytest.fail("Preflight fetched the archive"))
    cache = tmp_path / "cache"
    plan = cli.invoke(c, "plan_import", {"recipes": [1]}, cache)
    assert not plan["projectChecked"] and plan["new"] == 10 and plan["requiresEngine"] == [ids.TOUCH]
    assert "assets" not in plan and plan["recipes"][0]["git"] == new["git"]["head"]
    with pytest.raises(ValueError, match="arguments"):
        cli.invoke(c, "plan_import", {"recipes": [1], "project": "/tmp"}, cache)
    for bad in ([], [True], ["1"], [1] * 33):
        with pytest.raises(ValueError, match="numeric"):
            cli.invoke(c, "plan_import", {"recipes": bad}, cache)

    c.project = tmp_path / "local"
    c.project.mkdir()
    token = roles["recipe"]
    member = records[token]["member"]
    studio = cli.studio_files(files)
    (c.project / "Moved.lua").write_bytes(studio[member])
    (c.project / "Moved.lua.zma").write_bytes(studio[member + ".zma"])
    reuse = cli.invoke(c, "plan_import", {"recipes": [1]}, cache)
    assert reuse["projectChecked"] and reuse["new"] == 9 and reuse["reused"] == 1
    (c.project / "Moved.lua").write_bytes(b"edited")
    conflict = cli.invoke(c, "plan_import", {"recipes": [1]}, cache)
    assert conflict["conflicts"] == [token] and conflict["conflictsCount"] == 1
    assert not cache.exists()
    assert cli.plan_import(c, [1], c.project)[1] == {}
    monkeypatch.setattr(c, "files", saved)
    location = c.index.parent / new["inventory"]["file"]
    body = location.read_bytes()
    location.write_bytes(body + b"?")
    with pytest.raises(ValueError, match="size limit"):
        cli.plan_import(c, [1])
    payload = json.loads(body)
    payload["release"]["git"] = old["git"]["head"]

    def replace_inventory():
        data = cli.inventory_bytes(payload)
        location.write_bytes(data)
        new["inventory"].update(bytes=len(data), sha256=digest(data))

    replace_inventory()
    with pytest.raises(ValueError, match="different release"):
        cli.plan_import(c, [1])
    payload["release"]["git"] = new["git"]["head"]
    del payload["assets"][token]
    replace_inventory()
    with pytest.raises(ValueError, match="differs from UID inventory"):
        cli.plan_import(c, [1])
