"""Append reviewed operator fixes to staged MatterLibrary Git histories.

Run only on a fresh unpacked release, after approval checks and before splitting
the two API catalogs. Neither the source kits nor the published originals change.
"""

import hashlib
from io import BytesIO
import json
import os
from pathlib import Path
import tempfile
import zipfile

from .design import digest, need
from .matterlibrary import (
    inventory_bytes,
    package_files,
    release_inventory,
    studio_files,
    validate_index,
)
from .provenance import HANDLE, epoch, git_commit, git_run, write_release_tree
from .recipe_catalog import dump, unsafe


def rewrite(target, data):
    """Preserve shared blocks on a copy-on-write staging volume."""
    need(target.stat().st_nlink == 1, "Use a fresh staging copy, never hardlink a release")
    with target.open("r+b") as output:
        for i in range(0, len(data), 65536):
            block = data[i : i + 65536]
            if output.read(len(block)) != block:
                output.seek(i)
                output.write(block)
        output.truncate(len(data))


def package(original, changed):
    result = BytesIO()
    with zipfile.ZipFile(BytesIO(original)) as src, zipfile.ZipFile(result, "w") as out:
        for name in src.namelist():
            info = src.getinfo(name)
            content = changed[name] if name in changed else src.read(info)
            out.writestr(info, content)
    return result.getvalue()


def append_pack(base, addition):
    """Both Git-produced packs are self-contained. Preserve every compressed entry."""
    for pack in (base, addition):
        need(
            pack[:8] == b"PACK\x00\x00\x00\x02" and hashlib.sha1(pack[:-20]).digest() == pack[-20:],
            "Invalid Git pack",
        )
    count = sum(int.from_bytes(p[8:12], "big") for p in (base, addition))
    body = base[:8] + count.to_bytes(4, "big") + base[12:-20] + addition[12:-20]
    return body + hashlib.sha1(body).digest()


def amend_git(root, item, patch, actor, at, message):
    info = item["git"]
    bundle = root / "api/v1" / info["file"]
    previous = bundle.read_bytes()
    need(digest(previous) == info["sha256"], "Mismatched Git bundle")
    bare = root / "git" / (str(item["id"]) + ".git")
    packs = bare / "objects/pack"
    (old,) = packs.glob("*.pack")
    payload = previous.split(b"\n\n", 1)[1]
    need(payload == old.read_bytes(), "Git HTTP and bundle packs differ")
    with tempfile.TemporaryDirectory(dir=root.parent) as tmp:
        repo = Path(tmp)
        git_run(repo, "init", "-q", "--bare", "--template=", "--object-format=sha1", "-b", "main")
        for path in (old, old.with_suffix(".idx")):
            os.link(path, repo / "objects/pack" / path.name)
        commit = git_commit(
            {"maker": actor, "publisher": actor},
            at,
            message + "\n\nPackage SHA-256 " + item["sha256"],
            patch,
            parent=info["head"],
        )
        git_run(repo, "fast-import", "--quiet", body=commit)
        head = git_run(repo, "rev-parse", "HEAD").decode().strip()
        parents = [*info.get("parents", []), info["head"]]
        need(
            git_run(repo, "rev-list", "--reverse", "HEAD").decode().splitlines()
            == [info["catalog"], *parents, head],
            "Changed Git ancestry",
        )
        increment = git_run(
            repo, "pack-objects", "--stdout", "--revs", body=(head + "\n^" + info["head"] + "\n").encode()
        )
        pack = append_pack(payload, increment)
        write_release_tree(repo, head, root / "released" / f"{item['id']}.json")
    header = f"# v2 git bundle\n{head} HEAD\n{head} refs/heads/main\n\n".encode()
    updated = header + pack
    rewrite(bundle, updated)
    name = packs / ("pack-" + pack[-20:].hex() + ".pack")
    old.with_suffix(".idx").unlink()
    old.rename(name)
    rewrite(name, pack)
    # Verify the exact bytes that clients will receive, not just the intermediate repo.
    with tempfile.TemporaryDirectory(dir=root.parent) as tmp:
        repo = Path(tmp)
        git_run(repo, "init", "-q", "--bare", "--template=", "--object-format=sha1", "-b", "main")
        staged = repo / "objects/pack" / name.name
        os.link(name, staged)
        git_run(repo, "index-pack", "--strict", str(staged.absolute()))
        git_run(repo, "update-ref", "refs/heads/main", head)
        git_run(repo, "bundle", "verify", str(bundle.absolute()))
        git_run(repo, "fsck", "--strict", "--no-dangling")
        name.with_suffix(".idx").write_bytes(staged.with_suffix(".idx").read_bytes())
    (bare / "info/refs").write_text(f"{head}\trefs/heads/main\n")
    (bare / "objects/info/packs").write_text(f"P {name.name}\n\n")
    item["git"] = dict(info, parents=parents, head=head, bytes=len(updated), sha256=digest(updated))


def script_data(root, name, label):
    path = root / name
    source = path.read_text().strip()
    prefix = f"const {label} = "
    need(source.startswith(prefix) and source.endswith(";"), "Missing gallery data")
    return json.loads(source[len(prefix) : -1])


def write_script(root, name, label, data):
    value = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace(
        "<", "\\u003c"
    )
    (root / name).write_text(f"const {label} = " + value + ";\n")


def write_inventory(api, item, files, *, with_object=False):
    """Emit only UID records, revisions and sizes for a single immutable release."""
    relative = f"inventory/{item['id']}.json"
    path = api / relative
    path.parent.mkdir(exist_ok=True)
    data = inventory_bytes(release_inventory(item, studio_files(files), with_object=with_object))
    with path.open("xb") as stream:
        stream.write(data)
    item["inventory"] = dict(file=relative, bytes=len(data), sha256=digest(data))


def apply_revisions(root, manifest):
    """Inputs pin both the base version and each new, reviewed text member."""
    spec = json.loads(manifest.read_bytes())
    need(spec["schema"] == "matterlibrary-operator-updates/v1", "Unknown update manifest")
    actor, at = spec["actor"], spec["at"]
    need(HANDLE.fullmatch(actor) and len(actor) <= 40, "Invalid maintenance account")
    api = root / "api/v1"
    index = json.loads((api / "catalog.json").read_bytes())
    rows = {str(row["id"]): row for row in validate_index(index)}
    need(spec["items"] and spec["items"].keys() <= rows.keys(), "Unknown revision target")
    gallery = script_data(root, "records.js", "FactoryLog")
    pubs = script_data(root, "publications.js", "Publications")
    events = {e["id"]: e for e in gallery["events"]}
    for number, change in spec["items"].items():
        item = rows[number]
        need(
            change["base"] == item["sha256"]
            and change["head"] == item["git"]["head"]
            and epoch(at) > epoch(item.get("revisedAt", item["sourceAt"])),
            "Review current source for #" + number,
        )
        archive = api / item["archive"]
        original = archive.read_bytes()
        files = package_files(original, item)
        before = json.loads(files["recipe.json"])
        allowed = {"recipe.json", "README.md", item["install"]}
        if item["kind"] == "native":
            allowed.add(item["entry"])
        patch = {}
        delta = []
        for name, sha in sorted(change["files"].items()):
            need(name in allowed and name in files and "/" not in name, "Unapproved operator member")
            path = manifest.parent / "updates" / number / name
            need(
                path.resolve() == path.absolute() and path.is_file() and path.stat().st_size <= 1_000_000,
                "Invalid revision input",
            )
            data = path.read_bytes()
            need(
                digest(data) == sha and not unsafe(data.decode()) and files[name] != data,
                "Review patch " + str(path),
            )
            patch[name] = data
            delta.append(dict(key="file", path=name, **{"from": digest(files[name]), "to": sha}))
        need("recipe.json" in patch, "Missing revised manifest")
        blob = package(original, patch)
        item.update(bytes=len(blob), sha256=digest(blob), revisedAt=at)
        revised = package_files(blob, item)
        after = json.loads(revised["recipe.json"])
        mutable = {"assetUids", "bindings", "engineAssets", "sha256"}
        need(
            {k: v for k, v in before.items() if k not in mutable}
            == {k: v for k, v in after.items() if k not in mutable},
            "Unexpected change to recipe provenance",
        )
        need(revised == files | patch and "assetUids" in after, "Unexpected package changes")
        amend_git(root, item, patch, actor, at, "Resolve Virtual Matter assets by UID · " + item["name"])
        profile = change.get("objectProfile")
        need(profile in (None, "portable-study/v1"), "Unsupported object profile")
        write_inventory(api, item, revised, with_object=bool(profile))
        rewrite(archive, blob)
        record = api / item["history"]
        history = json.loads(record.read_bytes())
        history.update(git=item["git"], sha256=item["sha256"], revisedAt=at)
        history.setdefault("edits", []).append(dict(actor=actor, at=at, action="edit", delta=delta))
        record.write_bytes(dump(history))
        entry = pubs[str(item["origin"])]
        need(entry["id"] == item["id"], "Different published edition")
        entry["sha256"] = item["sha256"]
        entry.setdefault("edits", []).insert(0, dict(actor=actor, at=at, fields=["asset UID bindings"]))
        if item["kind"] == "native":
            events[item["id"]]["native"].update(sha256=item["sha256"], bytes=item["bytes"])
    validate_index(index)
    write_script(root, "records.js", "FactoryLog", gallery)
    write_script(root, "publications.js", "Publications", pubs)
    (api / "catalog.json").write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")) + "\n")
    return index
