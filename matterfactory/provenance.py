"""Public release history, independent Git bundles and measured workshop changes.

A source release is additional to the gallery. Never reconstruct undisclosed Lua
or take names or publication dates from a private creator session.
"""

from datetime import datetime
from pathlib import Path
import json
import os
import re
import subprocess
import tempfile

from .design import digest, encode, need
from .log_site import public
from .matterlibrary import Catalog, SITE
from .recipe_catalog import dump

HANDLE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
RELEASE_FIELDS = {"maker", "publisher", "origin", "title", "publishedAt", "sourceAt", "sha256"}


def epoch(when):
    need(re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", when), "Invalid release time")
    return int(datetime.fromisoformat(when).timestamp())


def verified(row, job, item):
    need(
        row.keys() == RELEASE_FIELDS
        and all(0 < len(row[k]) <= 40 and HANDLE.fullmatch(row[k]) for k in ("maker", "publisher"))
        and type(row["origin"]) is int
        and 0 < job["id"] <= 1_000_000
        and row["origin"] == job["origin"]
        and row["title"] == item["name"]
        and row["sha256"] == item["sha256"]
        and row["maker"] == item.get("maker", row["maker"])
        and row["publisher"] == item.get("publisher", row["publisher"]),
        "Review public author, edition and source digest for #" + str(job["id"]),
    )
    need(epoch(job["at"]) <= epoch(row["publishedAt"]) <= epoch(row["sourceAt"]), "Invalid release order")


def design_diff(a, b):
    """Report changed fields and part names only. Never expose a previous recipe's brush data."""
    before, after = ({part["id"]: part for part in d["parts"]} for d in (a, b))
    delta = {}
    for key, names in [
        ("added", after.keys() - before.keys()),
        ("removed", before.keys() - after.keys()),
        ("changed", {k for k in before.keys() & after.keys() if before[k] != after[k]}),
    ]:
        if names:
            delta[key] = sorted(public(name, 100, "part name") for name in names)
    fields = sorted(k for k in (a.keys() | b.keys()) - {"parts"} if a.get(k) != b.get(k))
    if fields:
        delta["fields"] = fields
    if list(before) != list(after) and before.keys() == after.keys():
        delta["order"] = True
    for name, count in [
        ("objects", lambda d: len(d["parts"])),
        ("brushes", lambda d: sum(len(p["brushes"]) for p in d["parts"])),
    ]:
        if count(a) != count(b):
            delta[name] = [count(a), count(b)]
    return delta


def history(lib, data, family, credits):
    records = []
    by_id = {e["id"]: e for e in family}
    for e in sorted(family, key=lambda e: (e["at"], e["id"])):
        number = e["id"]
        design = data["designs"][str(e["design"])]
        record = {
            "id": number,
            "at": e["at"],
            "status": e["status"],
            "name": design["name"],
            "design": e["design"],
            "parent": e["parent"],
        }
        for k in ("model", "change"):
            if k in e:
                record[k] = e[k]
        if e["parent"] or e["design"] != number:
            previous = by_id[e["parent"] or e["design"]]
            record["comparedWith"] = previous["id"]
            if previous["design"] == e["design"]:
                record["diff"] = {}
            elif not any(key in entry for key in ("study", "native") for entry in (e, previous)):
                record["diff"] = design_diff(lib.read(previous["id"]), lib.read(number))
        records.append(record)
    return dict(
        schema="matterlibrary-history/v1",
        origin=credits["origin"],
        maker=credits["maker"],
        publisher=credits["publisher"],
        publishedAt=credits["publishedAt"],
        remixOf=None,
        events=records,
    )


def git_run(root, *args, body=None):
    """Fresh, empty, local repository. No hooks, external remotes or user identity."""
    env = {
        "PATH": os.environ["PATH"],
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_TERMINAL_PROMPT": "0",
        "LC_ALL": "C",
    }
    return subprocess.run(
        ["git", "-c", "core.hooksPath=" + os.devnull, "-c", "pack.threads=1", *args],
        cwd=root,
        env=env,
        input=body,
        capture_output=True,
        check=True,
        timeout=60,
    ).stdout


def git_commit(credits, when, message, files, *, parent=None):
    """Separate the originating maker from the account that released their work."""

    def actor(handle):
        return f"@{handle} <{handle}@makers.invalid> {epoch(when)} +0000"

    msg = message.encode("utf-8") + b"\n"
    header = (
        "commit refs/heads/main\n"
        f"author {actor(credits['maker'])}\n"
        f"committer {actor(credits['publisher'])}\n"
        f"data {len(msg)}\n"
    )
    body = bytearray(header.encode() + msg + b"\n")
    if parent is not None:
        need(re.fullmatch("[0-9a-f]{40}", parent), "Unexpected Git parent")
        body.extend(f"from {parent}\n".encode())
    for path, raw in sorted(files.items()):
        need(re.fullmatch(r"[a-zA-Z0-9_ ./-]+", path) and ".." not in path, "Unexpected Git path")
        body.extend(f'M 100644 inline "{path}"\ndata {len(raw)}\n'.encode() + raw + b"\n")
    return body + b"\n"


def publish_git(repo, target, head):
    """Expose just one released ref and its objects via Git's read-only HTTP transport."""
    git_run(repo, "repack", "-a", "-d", "--no-write-bitmap-index")
    git_run(repo, "update-server-info")
    expected = f"{head}\trefs/heads/main\n"
    need((repo / "info/refs").read_text() == expected, "Unexpected public refs")
    need((repo / "HEAD").read_text() == "ref: refs/heads/main\n", "Unexpected public HEAD")
    pack_file = (repo / "objects/info/packs").read_text().strip()
    need(re.fullmatch(r"P pack-[0-9a-f]{40}\.pack", pack_file), "Expected one Git pack")
    pack = Path("objects/pack") / pack_file[2:]
    git_run(repo, "verify-pack", str(pack.with_suffix(".idx")))
    git_run(repo, "fsck", "--strict", "--no-dangling")
    target.mkdir(parents=True)
    for name in ("HEAD", "info/refs", "objects/info/packs", pack, pack.with_suffix(".idx")):
        dest = target / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes((repo / name).read_bytes())


def write_release_tree(repo, head, dest):
    """Pin original Git objects so an online edit need not expand native binary payloads."""
    files = {}
    for entry in git_run(repo, "ls-tree", "-r", "-z", head).split(b"\0"):
        if not entry:
            continue
        props, name = entry.decode().split("\t")
        mode, kind, oid = props.split()
        need(mode == "100644" and kind == "blob", "Expected a plain release file")
        files[name] = oid
    objects = git_run(repo, "rev-list", "--objects", "--no-object-names", head).decode().splitlines()
    need(head in objects and set(files.values()) <= set(objects), "Missing release objects")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(dump(dict(head=head, files=files, objects=objects)))


def make_bundle(out, record, files, credits, target, tree=None):
    """One closed history per item, with immutable documentation of its two public releases."""
    title = credits["title"]
    # Later activity remains available in the live history. The original
    # catalog commit must still describe the day it was published.
    cutoff = epoch(credits["publishedAt"])
    snapshot = dict(record, events=[e for e in record["events"] if epoch(e["at"]) <= cutoff])
    body = git_commit(
        credits,
        credits["publishedAt"],
        "Catalog release · " + title,
        {"MatterLibrary.json": dump(snapshot)},
    )
    body += git_commit(
        credits,
        credits["sourceAt"],
        "Source release · " + title + "\n\nPackage SHA-256 " + credits["sha256"],
        files,
    )
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        git_run(temp, "init", "-q", "--bare", "--template=", "--object-format=sha1", "-b", "main")
        git_run(temp, "fast-import", "--quiet", body=body)
        commits = git_run(temp, "rev-list", "--reverse", "HEAD").decode().splitlines()
        need(len(commits) == 2, "Incomplete release history")
        git_run(temp, "bundle", "create", str(out.absolute()), "HEAD", "refs/heads/main")
        git_run(temp, "bundle", "verify", str(out.absolute()))
        publish_git(Path(temp), target, commits[1])
        if tree is not None:
            write_release_tree(temp, commits[1], tree)
    blob = out.read_bytes()
    return dict(
        file="git/" + out.name,
        bytes=len(blob),
        sha256=digest(blob),
        head=commits[1],
        catalog=commits[0],
        clone=f"{SITE}/git/{target.name}",
    )


def prepare_history(root, data, lib, approvals):
    """Enrich an already staged public API. The original source packages stay byte-identical."""
    api = root / "api/v1"
    catalog = Catalog(api / "catalog.json")
    catalog.refresh()
    index = json.loads((api / "catalog.json").read_bytes())
    need(set(approvals) == {str(i) for i in catalog.items}, "Review the exact publication list")
    families = {}
    for e in data["events"]:
        families.setdefault(e["origin"], []).append(e)
    jobs = {e["id"]: e for e in data["events"]}
    attachments = {}
    roots = {}
    (api / "history").mkdir()
    (api / "git").mkdir()
    for item in index["recipes"]:
        i = item["id"]
        credits = approvals[str(i)]
        verified(credits, jobs[i], item)
        origin = credits["origin"]
        need(origin not in roots, "More than one current edition for an origin")
        roots[origin] = i
        record = history(lib, data, families[origin], credits)
        bundle = make_bundle(
            api / "git" / f"{i}.bundle",
            record,
            catalog.files(item),
            credits,
            root / "git" / f"{i}.git",
            root / "released" / f"{i}.json",
        )
        summary = {k: credits[k] for k in ("maker", "publisher", "publishedAt", "origin", "sourceAt")}
        info = dict(summary, remixOf=None, history=f"history/{i}.json", git=bundle)
        item.update(info)
        record.update(id=i, sourceAt=credits["sourceAt"], sha256=item["sha256"], git=bundle)
        (api / info["history"]).write_bytes(dump(record))
        attachments[str(origin)] = dict(
            summary,
            id=i,
            title=item["name"],
            sha256=item["sha256"],
            diffs={
                str(r["id"]): dict(previous=r["comparedWith"], diff=r["diff"])
                for r in record["events"]
                if "diff" in r
            },
        )
    (api / "catalog.json").write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")) + "\n")
    (root / "publications.js").write_text(
        "const Publications = " + encode(attachments).replace("<", "\\u003c") + ";\n"
    )
    return index
