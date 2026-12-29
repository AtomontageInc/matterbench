#!/usr/bin/env python3
"""Read MatterLibrary from a terminal or a local MCP client. Python 3.9+, no dependencies.

A download never runs Lua, opens a world, installs a plugin or starts a model.
"""

import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import secrets
import stat
import subprocess
import sys
import tempfile
import time
import unicodedata
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, Request
import zipfile
from xml.etree import ElementTree as ET
import zlib

VERSION = "1.4.0"
SITE = "https://library.virtualmatter.ai"
DEFAULT_CATALOG = SITE + "/api/v2/catalog.json"
CATALOG_LIMIT = 8_000_000
INVENTORY_LIMIT = 512_000
ARCHIVE_LIMIT = 5_000_000
EXPANDED_LIMIT = 12_000_000
MAX_FILES = 32
NATIVE_LIMIT = 25 * 1024 * 1024
NATIVE_EXPANDED_LIMIT = 45 * 1024 * 1024
NATIVE_MAX_FILES = 1024
TEXT_EXTENSIONS = {".lua", ".json", ".md"}
NATIVE_TEXT = {".zma", ".aePrefab", ".aeTexture"}
NATIVE_SIGNATURES = {
    ".am": b"AMSCENE\x00",
    ".mp3": b"ID3",
    ".ogg": b"OggS",
    ".png": b"\x89PNG\r\n\x1a\n",
}
FORMATS = {"workshop", "study", "native"}
SHA = re.compile(r"[0-9a-f]{64}")
HANDLE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
OID = re.compile(r"[0-9a-f]{40}")
ALIAS = re.compile(r"[a-z][a-z0-9_]{0,40}")
PREVIEW = re.compile(re.escape(SITE) + r"/views/[a-f0-9]{24}\.webp")


def require(test, why):
    if not test:
        raise ValueError(why)


def checksum(data):
    return hashlib.sha256(data).hexdigest()


def compact(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("Unexpected redirect. Check the catalog address.")


def read_bytes(path, limit):
    if isinstance(path, Path):
        with path.open("rb") as f:
            data = f.read(limit + 1)
    else:
        require(urlsplit(path).scheme == "https", "Use HTTPS or a local catalog file.")
        req = Request(
            path, headers={"User-Agent": "MatterLibrary/" + VERSION, "Accept-Encoding": "identity"}
        )
        with build_opener(NoRedirect).open(req, timeout=20) as stream:
            require(stream.status == 200, "Expected HTTP 200.")
            data = stream.read(limit + 1)
    require(0 < len(data) <= limit, "File is empty or exceeds the size limit.")
    return data


def archive_limit(item):
    return NATIVE_LIMIT if item.get("kind") == "native" else ARCHIVE_LIMIT


def package_files(blob, item):
    """Check all bytes, names and expansion bounds before creating any files."""
    require(
        0 < len(blob) == item["bytes"] <= archive_limit(item) and checksum(blob) == item["sha256"],
        "Package differs from the catalog. Retry with a fresh catalog.",
    )
    native = item.get("kind") == "native"
    count = NATIVE_MAX_FILES if native else MAX_FILES
    expanded = NATIVE_EXPANDED_LIMIT if native else EXPANDED_LIMIT
    allowed = TEXT_EXTENSIONS | {".ogg"}
    if native:
        allowed |= NATIVE_TEXT | NATIVE_SIGNATURES.keys()
    with zipfile.ZipFile(io.BytesIO(blob)) as archive:
        members = archive.infolist()
        require(0 < len(members) <= count, "Unexpected recipe file count.")
        require(sum(x.file_size for x in members) <= expanded, "Oversized recipe.")
        seen = set()
        for x in members:
            name = x.filename
            parts = name.split("/")
            require(
                name == x.orig_filename
                and len(parts) <= (7 if native else 5)
                and all(
                    re.fullmatch(r"[a-zA-Z0-9][-a-zA-Z0-9_ .]{0,89}", p)
                    and p.rstrip(". ") == p
                    and ".." not in p
                    and not re.fullmatch(r"(?i)con|prn|aux|nul|com\d|lpt\d", p.split(".")[0])
                    for p in parts
                ),
                "Unsafe recipe path.",
            )
            require(Path(name).suffix in allowed, "Unsupported file type.")
            require(
                name.lower() not in seen
                and not x.flag_bits & 1
                and stat.S_IFMT(x.external_attr >> 16) in (0, stat.S_IFREG)
                and x.compress_type in (zipfile.ZIP_DEFLATED, zipfile.ZIP_STORED),
                "Unexpected recipe member.",
            )
            seen.add(name.lower())
        for name in seen:
            require(not any(str(p) in seen for p in Path(name).parents), "Conflicting recipe paths.")
        contents = {x.filename: archive.read(x) for x in members}
    if native:
        for path, body in contents.items():
            signature = NATIVE_SIGNATURES.get(Path(path).suffix)
            if signature:
                require(body.startswith(signature), "Incorrect native file signature.")
            else:
                require("\x00" not in body.decode("utf-8"), "Unexpected binary content.")
    require(
        {"recipe.json", "README.md", item["entry"], item["install"]} <= contents.keys(),
        "Missing recipe instructions, installer or Lua.",
    )
    info = json.loads(contents["recipe.json"])
    require(
        isinstance(info, dict)
        and info.get("schema") == "matterlibrary-recipe/v1"
        and all(info.get(k) == item[k] for k in ("id", "kind", "entry", "install", "name", "defaultVpm")),
        "Recipe and catalog identifiers differ.",
    )
    if native:
        require(
            info.get("sha256") == {k: checksum(v) for k, v in contents.items() if k != "recipe.json"},
            "Native inventory differs from recipe.",
        )
    return contents


def words(s):
    n = unicodedata.normalize("NFKD", str(s).casefold())
    return re.findall(r"[a-z0-9]+", "".join(c for c in n if not unicodedata.combining(c)))


def validate_index(index):
    require(isinstance(index, dict) and index.get("schema") == "matterlibrary/v1", "Unsupported catalog.")
    items = index.get("recipes")
    require(isinstance(items, list) and len(items) <= 10000, "Invalid catalog size.")
    seen, aliases = set(), set()
    for item in items:
        require(type(item) is dict, "Invalid catalog item.")
        i = item.get("id")
        require(type(i) is int and 0 < i < 2**53 and i not in seen, "Duplicate or invalid recipe ID.")
        seen.add(i)
        require(
            isinstance(item.get("kind"), str)
            and item["kind"] in FORMATS
            and isinstance(item.get("sha256"), str)
            and SHA.fullmatch(item["sha256"])
            and type(item.get("bytes")) is int
            and 0 < item["bytes"] <= archive_limit(item)
            and item.get("archive") == f"recipes/{i}.zip",
            "Bad archive record.",
        )
        for k in ("name", "description", "entry", "install", "interaction", "status", "preview"):
            require(
                isinstance(item.get(k), str) and item[k].isprintable() and item[k].strip(), "Invalid " + k
            )
        require(
            PREVIEW.fullmatch(item["preview"])
            and all(type(item.get(k)) is int for k in ("parts", "moving", "defaultVpm"))
            and 0 <= item["moving"] <= item["parts"]
            and item["parts"] > 0
            and 0 < item["defaultVpm"] <= 100000,
            "Invalid preview or part data.",
        )
        if "maker" in item or "publisher" in item:
            require(
                all(
                    isinstance(item.get(k), str) and len(item[k]) <= 40 and HANDLE.fullmatch(item[k])
                    for k in ("maker", "publisher")
                ),
                "Invalid account attribution.",
            )
        if "git" in item:
            bundle = item["git"]
            require(
                type(bundle) is dict
                and bundle.get("file") == f"git/{i}.bundle"
                and type(bundle.get("bytes")) is int
                and 0 < bundle["bytes"] <= archive_limit(item)
                and isinstance(bundle.get("sha256"), str)
                and SHA.fullmatch(bundle["sha256"])
                and all(
                    isinstance(bundle.get(k), str) and OID.fullmatch(bundle[k]) for k in ("head", "catalog")
                )
                and isinstance(bundle.get("parents", []), list)
                and len(bundle.get("parents", [])) <= 1024
                and all(isinstance(k, str) and OID.fullmatch(k) for k in bundle.get("parents", []))
                and item.get("history") == f"history/{i}.json",
                "Unexpected Git release.",
            )
        if "inventory" in item:
            record = item["inventory"]
            require(
                isinstance(record, dict)
                and record.get("file") == f"inventory/{i}.json"
                and type(record.get("bytes")) is int
                and 0 < record["bytes"] <= INVENTORY_LIMIT
                and isinstance(record.get("sha256"), str)
                and SHA.fullmatch(record["sha256"]),
                "Bad UID inventory record.",
            )
        if "alias" in item:
            alias = item["alias"]
            require(
                isinstance(alias, str) and ALIAS.fullmatch(alias) and alias not in aliases,
                "Duplicate or invalid recipe alias.",
            )
            aliases.add(alias)
        require(
            type(item.get("tags")) is list
            and all(isinstance(s, str) and s.isprintable() for s in item["tags"]),
            "Invalid tags.",
        )
        require(
            item["entry"].endswith(".lua") and item["install"].endswith(".lua"),
            "Expected Lua entry points.",
        )
    require(index.get("count") == len(seen), "Catalog count does not match.")
    return items


def score(item, tokens):
    title = words(item["name"])
    tags = words(" ".join(item["tags"]))
    other = words(item["description"] + " " + item["interaction"])
    value = 0
    for q in tokens:
        if q in title:
            value += 16
        elif q in tags:
            value += 10
        elif q in other:
            value += 6
        elif len(q) >= 3 and any(w.startswith(q) for w in title + tags + other):
            value += 3
        else:
            return -1
    if tokens and tokens == [item.get("alias")]:
        value += 40
    return value + int(item["kind"] == "study") + (80 if tokens == title else 0)


class Catalog:
    def __init__(self, source=None):
        value = str(source or os.environ.get("MATTERLIBRARY_CATALOG") or DEFAULT_CATALOG)
        if "://" in value:
            u = urlsplit(value)
            require(
                u.scheme == "https"
                and u.hostname
                and not (u.username or u.password or u.query or u.fragment)
                and u.path.endswith("/catalog.json"),
                "Use an HTTPS catalog.json URL or a local file.",
            )
            self.index = value
        else:
            self.index = Path(value).expanduser().resolve()
        self.stamp = None
        self.items = {}
        self.allow_comments = False
        self.project = None

    def refresh(self):
        if self.stamp is None or time.monotonic() - self.stamp > 60:
            data = json.loads(read_bytes(self.index, CATALOG_LIMIT))
            self.items = {row["id"]: row for row in validate_index(data)}
            self.stamp = time.monotonic()

    def location(self, item):
        return self.relative_url(item["archive"])

    def relative_url(self, member):
        if isinstance(self.index, Path):
            return self.index.parent / member
        return self.index.rsplit("/", 1)[0] + "/" + member

    def show(self, item):
        return dict(item, download=str(self.location(item)), page=SITE + "/props/" + str(item["id"]))

    def search(self, query="", limit=12, offset=0, maker=""):
        self.refresh()
        require(
            isinstance(query, str)
            and len(query) <= 256
            and type(limit) is int
            and 1 <= limit <= 100
            and type(offset) is int
            and 0 <= offset <= 10000,
            "Invalid search, limit or offset.",
        )
        if query.startswith("@") and not maker:
            maker, _, query = query.partition(" ")
        require(
            isinstance(maker, str)
            and (not maker or (len(maker) <= 41 and HANDLE.fullmatch(maker.lstrip("@").lower()))),
            "Invalid maker handle.",
        )
        tokens = words(query)
        if re.fullmatch(r"#?[0-9]+", query.strip()):
            item = self.items.get(int(query.strip().lstrip("#")))
            matched = [item] if item else []
        else:
            require(not query.strip() or tokens, "Enter letters, words or an ID.")
            ranked = [(score(i, tokens), i) for i in self.items.values()]
            matched = [row for n, row in sorted(ranked, key=lambda p: -p[0]) if n >= 0]
        if maker:
            matched = [m for m in matched if m.get("maker") == maker.lstrip("@").lower()]
        fields = (
            "id",
            "name",
            "kind",
            "interaction",
            "description",
            "page",
            "entry",
            "alias",
            "download",
            "maker",
            "publisher",
            "publishedAt",
            "git",
        )
        summaries = [
            {k: v for k, v in self.show(item).items() if k in fields}
            for item in matched[offset : offset + limit]
        ]
        return {"total": len(matched), "offset": offset, "results": summaries}

    def resolve(self, ref):
        self.refresh()
        require(isinstance(ref, str) or type(ref) is int, "Use an ID, name or gallery URL.")
        q = str(ref).strip()
        require(0 < len(q) <= 256, "Provide a recipe name or ID.")
        pasted = re.fullmatch(
            r"https://library\.virtualmatter\.ai/(?:props/|#prop/)(\d+)(?:/[a-z]+)?/?(?:#resolution)?", q
        )
        if pasted:
            q = pasted[1]
        if re.fullmatch(r"#?\d+", q):
            n = int(q.lstrip("#"))
            require(n in self.items, f"Recipe #{n} is not in this catalog.")
            return self.items[n]
        require("://" not in q, "Expected a MatterLibrary prop URL.")
        tokens = words(q)
        exact = [i for i in self.items.values() if words(i["name"]) == tokens]
        if len(exact) == 1:
            return exact[0]
        for item in self.items.values():
            if item.get("alias") == q.casefold():
                return item
        matches = self.search(q, 5)
        require(matches["total"] > 0, "No matching recipe. Try search with a shorter phrase.")
        if matches["total"] != 1:
            hint = ", ".join("#{} {}".format(i["id"], i["name"]) for i in matches["results"])
            raise ValueError(f"Ambiguous recipe. Choose an ID, for example {hint}.")
        return self.items[matches["results"][0]["id"]]

    def files(self, item):
        return package_files(read_bytes(self.location(item), item["bytes"]), item)


def history(catalog, item):
    key = item["id"]
    require(item.get("history") == f"history/{key}.json", "This release has no history.")
    doc = json.loads(read_bytes(catalog.location({"archive": item["history"]}), CATALOG_LIMIT))
    require(
        isinstance(doc, dict)
        and doc.get("schema") == "matterlibrary-history/v1"
        and all(
            doc.get(k) == item[k]
            for k in ("maker", "publisher", "publishedAt", "id", "origin", "sha256", "git")
        ),
        "Publication and recipe differ.",
    )
    if catalog.index == DEFAULT_CATALOG:
        current = community(catalog, key)
        doc["remixes"] = current["tree"]
    return doc


def community(catalog, key, comment=None):
    """Send only an explicitly authorized comment, never a maker login or browser cookie."""
    require(
        catalog.index == DEFAULT_CATALOG, "Community actions require the official MatterLibrary catalog."
    )
    require(type(key) is int and 0 < key < 10**15, "Use a numeric Library ID.")
    target = SITE + "/community/items/" + str(key)
    headers = {"Accept": "application/json", "User-Agent": "MatterLibrary/" + VERSION}
    payload = None
    if comment is not None:
        token = os.environ.get("MATTERLIBRARY_AGENT_TOKEN", "")
        require(
            re.fullmatch(r"mlc_[a-f0-9]{64}", token),
            "Set MATTERLIBRARY_AGENT_TOKEN to a temporary comment key from your Library profile.",
        )
        payload = compact(comment).encode()
        headers.update({"Content-Type": "application/json", "Authorization": "Bearer " + token})
        target += "/comment"
    req = Request(target, data=payload, headers=headers)
    try:
        with build_opener(NoRedirect).open(req, timeout=25) as response:
            data = response.read(CATALOG_LIMIT + 1)
            require(
                response.status == 200 and 0 < len(data) <= CATALOG_LIMIT, "Unavailable community response."
            )
    except HTTPError as exc:
        errors = {
            401: "Comment key is invalid or expired.",
            403: "Commenting is not allowed.",
            404: "Asset unavailable.",
            409: "This operation ID was already used.",
            429: "Please wait before posting again.",
        }
        raise ValueError(errors.get(exc.code, "Community request failed.")) from None
    value = json.loads(data)
    require(
        isinstance(value, dict) and isinstance(value.get("feedback"), dict), "Wrong community response."
    )
    return value


def post_comment(catalog, key, text, kind, confirm, nonce):
    require(confirm is True, "Confirm public posting with --confirm-public.")
    require(
        isinstance(text, str)
        and text.strip()
        and len(text) <= 1500
        and kind in ("worked", "problem", "note"),
        "Use a short comment and a supported feedback type.",
    )
    require(
        isinstance(nonce, str) and re.fullmatch(r"[a-zA-Z0-9_-]{20,72}", nonce),
        "Use 20–72 letters, digits, hyphens or underscores for the operation ID.",
    )
    result = community(catalog, key, dict(kind=kind, text=text, nonce=nonce))
    require(type(result.get("posted")) is int, "Comment was not acknowledged.")
    return dict(asset=key, comment=result["posted"], page=SITE + "/props/" + str(key))


def checkout(catalog, item, destination):
    """Verify release identity, history, file types and every byte before populating a new working tree."""
    dest = Path(destination).expanduser().absolute()
    require(not dest.exists() and not dest.is_symlink(), "Choose a new directory for the Git checkout.")
    info = item.get("git")
    require(
        info and info["file"] == f"git/{item['id']}.bundle", "This release has no standalone Git history."
    )
    bundle = read_bytes(catalog.location({"archive": info["file"]}), archive_limit(item))
    require(
        len(bundle) == info["bytes"]
        and checksum(bundle) == info["sha256"]
        and bundle.startswith(b"# v2 git bundle\n"),
        "Git bundle differs from its release.",
    )
    files = catalog.files(item)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp) / "source"
        path = Path(tmp) / "release.bundle"
        path.write_bytes(bundle)
        env = {
            "PATH": os.environ["PATH"],
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_ATTR_NOSYSTEM": "1",
            "HOME": tmp,
            "GIT_TERMINAL_PROMPT": "0",
            "LC_ALL": "C",
        }
        if os.name == "nt":
            env["SYSTEMROOT"] = os.environ["SYSTEMROOT"]

        def git(*args):
            try:
                return subprocess.run(
                    [
                        "git",
                        "-c",
                        "core.hooksPath=" + os.devnull,
                        "-c",
                        "transfer.fsckObjects=true",
                        "-c",
                        "core.autocrlf=false",
                        *args,
                    ],
                    env=env,
                    cwd=stage if stage.is_dir() else tmp,
                    check=True,
                    capture_output=True,
                    timeout=60,
                ).stdout
            except FileNotFoundError:
                raise ValueError("Install Git or use matterlibrary get for a plain source kit.") from None
            except subprocess.SubprocessError:
                raise ValueError("Git could not verify this bundle. No files were installed.") from None

        git(
            "clone",
            "--quiet",
            "--template=",
            "--no-checkout",
            "--single-branch",
            "--branch",
            "main",
            "--no-tags",
            "--",
            str(path),
            str(stage),
        )
        git("remote", "set-head", "origin", "--delete")
        git("remote", "remove", "origin")
        git("fsck", "--strict")
        require(
            git("rev-list", "--reverse", "HEAD").decode().splitlines()
            == [info["catalog"], *info.get("parents", []), info["head"]],
            "Git release commits differ.",
        )
        for rev, names in (
            (info["catalog"], {"MatterLibrary.json"}),
            *(
                (commit, set(files) | {"MatterLibrary.json"})
                for commit in [*info.get("parents", []), info["head"]]
            ),
        ):
            entries = git("ls-tree", "-r", "-z", rev).decode().split("\0")[:-1]
            require(
                len(entries) == len(names)
                and all(e.startswith("100644 blob ") and e.split("\t", 1)[-1] in names for e in entries),
                "Unexpected path or type in Git history.",
            )
        require(
            int(git("cat-file", "-s", "HEAD:MatterLibrary.json")) <= CATALOG_LIMIT,
            "Oversized Git provenance.",
        )
        record = json.loads(git("show", "HEAD:MatterLibrary.json"))
        require(
            all(record.get(k) == item[k] for k in ("maker", "publisher", "publishedAt", "origin")),
            "Git attribution differs from catalog.",
        )
        git("read-tree", "HEAD")
        # A kit can have hundreds of members. Verify sizes before writing
        # any content, then compare the staged working tree byte-for-byte.
        entries = git("ls-tree", "-r", "-l", "-z", "HEAD").decode().split("\0")[:-1]
        sizes = {e.split("\t", 1)[1]: int(e.split("\t", 1)[0].split()[-1]) for e in entries}
        require(
            all(sizes[name] == len(body) for name, body in files.items()), "Git and source package differ."
        )
        git("checkout-index", "-a")
        require(
            all((stage / name).read_bytes() == body for name, body in files.items()),
            "Git and source package differ.",
        )
        require(
            not git("status", "--porcelain") and not git("remote"),
            "Expected a clean, independent checkout.",
        )
        require(not dest.exists() and not dest.is_symlink(), "Destination changed during the download.")
        stage.rename(dest)
    return dict(
        repo=str(dest), branch="main", head=info["head"], maker=item["maker"], publisher=item["publisher"]
    )


def materialize(files, destination, reuse=False):
    """Never overwrite a local edit or run a recipe. Only the CLI can pick a destination."""
    dest = Path(destination).expanduser().absolute()
    require(not dest.is_symlink(), "Refusing to overwrite a link.")
    if dest.exists():
        require(
            reuse and dest.is_dir(), f"Destination already exists. Choose a new folder instead of {dest}."
        )
        expected = set(files)
        for name in files:
            expected.update(p.as_posix() for p in Path(name).parents if p != Path("."))
        for path in dest.rglob("*"):
            require(
                not path.is_symlink() and path.relative_to(dest).as_posix() in expected,
                "Unexpected file in cached recipe. Choose a new folder.",
            )
        for name, value in files.items():
            f = dest / name
            require(
                f.is_file()
                and f.resolve() == dest.resolve() / name
                and f.stat().st_size == len(value)
                and checksum(f.read_bytes()) == checksum(value),
                "Cached recipe changed. Use a fresh download folder.",
            )
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp) / "recipe"
        stage.mkdir(mode=0o700)
        for name, value in files.items():
            f = stage / name
            f.parent.mkdir(parents=True, exist_ok=True)
            with f.open("xb") as stream:
                stream.write(value)
        require(not dest.exists() and not dest.is_symlink(), "Destination changed during the download.")
        stage.rename(dest)
    return dest


UID = re.compile(r"[0-9a-f]{32}")


def asset_uid(value):
    require(
        isinstance(value, str) and UID.fullmatch(value) and int(value, 16), "Invalid or missing asset UID."
    )
    return value


def metadata(data):
    """The owner UID is a direct child. IDs inside ScriptMetadata refer to other assets."""
    require(
        len(data) <= 12_000_000 and b"<!" not in data.upper().replace(b"<!--", b""), "Invalid .zma data."
    )
    try:
        root = ET.fromstring(data)
    except ET.ParseError as exc:
        raise ValueError("Malformed .zma metadata.") from exc
    require(root.tag == "atomontage" and len(root.findall("id")) == 1, "Missing or ambiguous asset UID.")
    require(len(root.findall("type")) == 1 and root.findtext("type"), "Missing or ambiguous asset type.")
    return root, asset_uid(root.findtext("id")), root.findtext("type")


def revision(payload, root):
    """Compare revisions only *after* identity is established. Ignore cosmetic renames."""
    for child in list(root):
        if child.tag in ("file", "name"):
            root.remove(child)
    for node in root.iter():
        if len(node) and node.text and not node.text.strip():
            node.text = None
        if node.tail and not node.tail.strip():
            node.tail = None
    return checksum(payload), checksum(ET.tostring(root, encoding="utf-8"))


def studio_files(files):
    """Materialize declared sidecars for raw Lua/audio. Never invent IDs during download."""
    meta = json.loads(files["recipe.json"])
    records = meta.get("assetUids")
    if records is None:
        return files  # Pre-UID source downloads remain readable, never auto-bound.
    require(isinstance(records, dict) and len(records) <= len(files), "Unexpected UID inventory.")
    native = meta["kind"] == "native"
    result = dict(files)
    seen = set()
    for token, row in records.items():
        key = asset_uid(token)
        require(isinstance(row, dict), "Invalid asset UID record.")
        member, kind = row.get("member"), row.get("type")
        require(
            isinstance(member, str) and member in files and member not in seen, "Unbound asset UID " + key
        )
        seen.add(member)
        if native:
            require(member + ".zma" in files, "Missing .zma for asset UID " + key)
            _, actual, typ = metadata(files[member + ".zma"])
            require((actual, typ) == (key, kind), "Sidecar disagrees with asset UID " + key)
            continue
        require(
            member.startswith(("Montage/", "Studies/"))
            and (
                (kind == "LuaFile" and member.endswith(".lua"))
                or (kind == "AudioFile" and member.endswith(".ogg"))
            ),
            "Wrong asset type for UID " + key,
        )
        file = Path(member)
        require(re.fullmatch(r"[a-zA-Z0-9][-a-zA-Z0-9_ .]{0,89}", file.name), "Invalid sidecar label.")
        result[member + ".zma"] = (
            '<?xml version="1.0" encoding="utf-8"?>\n<atomontage>\n'
            f"\t<file>{file.name}</file>\n\t<name>{file.stem}</name>\n"
            f"\t<id>{key}</id>\n\t<type>{kind}</type>\n</atomontage>\n"
        ).encode()
    if native:
        require(seen == {f[:-4] for f in files if f.endswith(".zma")}, "Incomplete native UID index.")
        require(
            all(f in seen or f.endswith(".zma") for f in files if f.startswith("Project/")),
            "Missing project UID.",
        )
    else:
        require(
            seen == {f for f in files if f.startswith(("Montage/", "Studies/"))},
            "Incomplete source UID index.",
        )
    return result


def project_revisions(project, wanted):
    """Read the selected local asset root without ever writing into a project."""
    root = Path(project).expanduser().resolve()
    require(root.is_dir(), "Choose an existing asset root.")
    found = {}
    for path in root.rglob("*.zma"):
        if ".git" in path.relative_to(root).parts:
            continue
        require(
            path.resolve() == path and path.is_file() and path.stat().st_size <= 12_000_000,
            "Unsafe project metadata.",
        )
        node, token, _ = metadata(path.read_bytes())
        if token not in wanted:
            continue
        data = path.with_suffix("")
        require(data.resolve() == data and data.is_file(), "Missing project bytes for UID " + token)
        require(data.stat().st_size <= NATIVE_EXPANDED_LIMIT, "Oversized local asset UID " + token)
        rev = revision(data.read_bytes(), node)
        if token in found and found[token] != rev:
            found[token] = None
        else:
            found[token] = rev
    return found


def release_pin(item):
    return {"id": item["id"], "sha256": item["sha256"], "git": item.get("git", {}).get("head")}


def release_inventory(item, files, *, with_object=False):
    """Make a path-free inventory from a verified Studio kit, with revisions scoped to UIDs."""
    meta = json.loads(files["recipe.json"])
    require("assetUids" in meta, "This edition has no UID receipt. Select a UID-bound edition.")
    external = {asset_uid(a["id"]) for a in meta.get("engineAssets", [])}
    bindings = meta.get("bindings", {})
    if "touch" in bindings:
        external.add(asset_uid(bindings["touch"]))
    require(
        all(asset_uid(x) in meta["assetUids"] or x in external for x in bindings.values()),
        "Missing bound UID.",
    )
    assets = {}
    for token, row in meta["assetUids"].items():
        loc = row["member"]
        if loc.startswith("Source/"):
            continue  # Archived source references are outside the project payload.
        payload, side = files[loc], files[loc + ".zma"]
        node, actual, typ = metadata(side)
        require(actual == token, "Mismatched UID " + token)
        content, settings = revision(payload, node)
        assets[token] = {
            "type": typ,
            "bytes": len(payload) + len(side),
            "contentSha256": content,
            "settingsSha256": settings,
        }
    inventory = {
        "schema": "matterlibrary-inventory/v1",
        "release": release_pin(item),
        "requiresEngine": sorted(external),
        "assets": assets,
    }
    if with_object:
        require(
            meta["kind"] == "study"
            and set(bindings) == STUDY_ROLES | {"viewer", "touch"}
            and set(assets) == set(bindings.values()) - external
            and external == {bindings["touch"]},
            "Unexpected dependencies for the reviewed object.",
        )
        inventory["object"] = {
            "bindings": {role: bindings[role] for role in sorted(STUDY_ROLES)},
            **{k: meta[k] for k in ("settings", "allowed", "bounds", "defaultVpm")},
        }
        check_object(inventory)
    return inventory


STUDY_ROLES = {"recipe", "click", "bed", "handle", "stop"}


def check_object(data):
    """Only an explicitly reviewed isolated study may omit its presentation dependencies."""
    obj = data.get("object")
    require(
        isinstance(obj, dict)
        and set(obj) == {"bindings", "settings", "allowed", "bounds", "defaultVpm"}
        and all(isinstance(obj[k], dict) for k in ("bindings", "settings", "allowed", "bounds"))
        and type(obj["defaultVpm"]) is int
        and obj["defaultVpm"] > 0
        and set(obj["bindings"]) == STUDY_ROLES,
        "Missing or invalid object-only profile.",
    )
    for role, token in obj["bindings"].items():
        typ = "LuaFile" if role == "recipe" else "AudioFile"
        require(
            data["assets"].get(asset_uid(token), {}).get("type") == typ,
            "Missing object UID or wrong type for " + role,
        )
    return obj


def inventory_bytes(inventory):
    return (compact(inventory) + "\n").encode()


def read_inventory(catalog, item):
    record = item.get("inventory")
    if record is None:
        return release_inventory(item, studio_files(catalog.files(item)))
    body = read_bytes(catalog.relative_url(record["file"]), record["bytes"])
    require(len(body) == record["bytes"] and checksum(body) == record["sha256"], "UID inventory changed.")
    data = json.loads(body)
    require(
        isinstance(data, dict)
        and data.get("schema") == "matterlibrary-inventory/v1"
        and data.get("release") == release_pin(item)
        and type(data.get("assets")) is dict
        and len(data["assets"]) <= NATIVE_MAX_FILES
        and type(data.get("requiresEngine")) is list
        and len(data["requiresEngine"]) <= NATIVE_MAX_FILES,
        "Invalid UID inventory or different release.",
    )
    for token, row in data["assets"].items():
        asset_uid(token)
        require(
            type(row) is dict
            and set(row) == {"type", "bytes", "contentSha256", "settingsSha256"}
            and isinstance(row["type"], str)
            and row["type"].isprintable()
            and row["type"].strip()
            and type(row["bytes"]) is int
            and 0 < row["bytes"] <= NATIVE_EXPANDED_LIMIT
            and all(
                isinstance(row[k], str) and SHA.fullmatch(row[k])
                for k in ("contentSha256", "settingsSha256")
            ),
            "Invalid inventory entry for UID " + token,
        )
    for token in data["requiresEngine"]:
        asset_uid(token)
    if "object" in data:
        require(item["kind"] == "study", "Unsupported object profile.")
        check_object(data)
    return data


def plan_import(catalog, refs, project=None, *, include_files=True, object_only=False):
    """Join pinned UID inventories before reading any project bytes or staging a kit."""
    require(1 <= len(refs) <= 32, "Select 1–32 recipes per local plan.")
    selected, sources, revisions, collisions, required = {}, {}, {}, set(), set()
    total = 0
    for ref in refs:
        item = catalog.resolve(ref)
        number = item["id"]
        if number in selected:
            continue
        inventory = read_inventory(catalog, item)
        selected[number] = (item, inventory)
        if object_only:
            require("object" in inventory, f"No reviewed object-only profile for #{number}.")
            included = set(check_object(inventory)["bindings"].values())
        else:
            required.update(inventory["requiresEngine"])
            included = inventory["assets"]
        for token, row in inventory["assets"].items():
            if token not in included:
                continue
            total += 1
            rev = row["contentSha256"], row["settingsSha256"]
            if token in revisions:
                if rev != revisions[token] or row["type"] != sources[token]["type"]:
                    collisions.add(token)
                sources[token]["recipes"].append(number)
                continue
            revisions[token] = rev
            sources[token] = {**row, "recipes": [number]}
    existing = project_revisions(project, revisions) if project is not None else {}
    for token, rev in existing.items():
        if revisions[token] != rev:
            collisions.add(token)
    size = 0
    for token, row in sources.items():
        row["action"] = "conflict" if token in collisions else "reuse" if token in existing else "add"
        if row["action"] == "add":
            size += row["bytes"]
    result = {
        "schema": "matterlibrary-import/v1",
        "recipes": [release_pin(item) for item, _ in selected.values()],
        "projectChecked": project is not None,
        "references": total,
        "unique": len(sources),
        "shared": total - len(sources),
        "new": sum(r["action"] == "add" for r in sources.values()),
        "reused": sum(r["action"] == "reuse" for r in sources.values()),
        "conflicts": sorted(collisions),
        "projectBytes": size,
        "requiresEngine": sorted(required - sources.keys()),
        "assets": sources,
    }
    if object_only:
        result["objects"] = {str(n): inv["object"] for n, (_, inv) in selected.items()}
    if collisions or not include_files:
        return result, {}
    output = {}
    for number, (item, inventory) in selected.items():
        files = studio_files(catalog.files(item))
        require(
            release_inventory(item, files, with_object="object" in inventory) == inventory,
            "Package differs from UID inventory.",
        )
        meta = json.loads(files["recipe.json"])
        for token in inventory["assets"]:
            if token not in sources:
                continue
            row = sources[token]
            if row["action"] != "add" or row["recipes"][0] != number:
                continue
            loc = meta["assetUids"][token]["member"]
            # Separate storage even if two independent UIDs have identical names.
            dest = "Project/" + token + "/" + Path(loc).name
            row["member"] = dest
            output[dest] = files[loc]
            output[dest + ".zma"] = files[loc + ".zma"]
        if object_only:
            continue  # No demo operator, player, floor or viewer in the portable object.
        for member in {"README.md", "recipe.json", meta["install"], meta["entry"]}:
            if "/" not in member:
                output[f"Helpers/{number}/{member}"] = files[member]
    output["import-plan.json"] = (json.dumps(result, indent=2) + "\n").encode()
    return result, output


def paths(item, root):
    return dict(
        id=item["id"],
        name=item["name"],
        directory=str(root),
        source=str(root / item["entry"]),
        instructions=str(root / "README.md"),
        operator=str(root / item["install"]),
        sha256=item["sha256"],
    )


def read_source(catalog, item, name="", start=1, count=120):
    require(
        type(start) is int and start > 0 and type(count) is int and 1 <= count <= 300,
        "Choose a positive start line and 1–300 lines.",
    )
    files = catalog.files(item)
    name = name or item["entry"]
    require(
        name in files and Path(name).suffix in TEXT_EXTENSIONS | NATIVE_TEXT,
        "Choose a text file from this recipe.",
    )
    lines = files[name].decode("utf-8").splitlines()
    require(start <= len(lines), "Start line is past the end of the file.")
    selected = lines[start - 1 : start - 1 + count]
    while len(selected) > 1 and sum(map(len, selected)) > 24000:
        selected.pop()
    return dict(
        id=item["id"],
        file=name,
        start=start,
        total_lines=len(lines),
        next_line=start + len(selected) if start + len(selected) <= len(lines) else None,
        text="\n".join(selected)[:24000],
        truncated=len("\n".join(selected)) > 24000,
    )


# Both interfaces use the same validated catalog. A tool cannot choose an
# arbitrary network origin, output location, or local file to read.
ERRORS = (
    subprocess.SubprocessError,
    ValueError,
    TypeError,
    KeyError,
    OSError,
    zipfile.BadZipFile,
    zlib.error,
    UnicodeError,
    EOFError,
)
TARGET = {
    "type": "string",
    "description": "Recipe ID, exact name, alias, unique search phrase or MatterLibrary prop URL.",
    "minLength": 1,
    "maxLength": 256,
}
LIMIT = {"type": "integer", "minimum": 1, "maximum": 100, "default": 12}


def tool(name, description, props, required, write=False):
    return {
        "name": name,
        "description": description,
        "inputSchema": {
            "type": "object",
            "properties": props,
            "required": required,
            "additionalProperties": False,
        },
        "annotations": {
            "readOnlyHint": not write,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": True,
        },
    }


TOOLS = [
    tool(
        "search_recipes",
        "Find Virtual Matter assets by name, material, action or keyword. Empty query browses the catalog.",
        {
            "query": {"type": "string", "maxLength": 256},
            "maker": {"type": "string", "maxLength": 41},
            "limit": LIMIT,
            "offset": {"type": "integer", "minimum": 0, "maximum": 10000},
        },
        [],
    ),
    tool(
        "get_recipe",
        "Inspect one recipe, its resolution guide, Lua entry point, package URL, SHA-256 and files.",
        {"recipe": TARGET},
        ["recipe"],
    ),
    tool(
        "read_recipe",
        "Read a numbered excerpt from a verified recipe. Omit file to read its main Lua. Choose README.md for setup.",
        {
            "recipe": TARGET,
            "file": {"type": "string", "maxLength": 250},
            "start": {"type": "integer", "minimum": 1, "default": 1},
            "count": {"type": "integer", "minimum": 1, "maximum": 300, "default": 120},
        },
        ["recipe"],
    ),
    tool(
        "plan_import",
        "Preflight library IDs together by asset UID. Returns pinned releases, reuse counts, conflicts and external requirements. Reads a local asset root only if the operator configured one. Never places objects, changes files or runs Lua.",
        {
            "recipes": {
                "type": "array",
                "items": {"type": "integer", "minimum": 1, "maximum": 2**53 - 1},
                "minItems": 1,
                "maxItems": 32,
            },
            "object_only": {
                "type": "boolean",
                "default": False,
                "description": "Use the reviewed object alone. Includes parameter choices and default bounds. Fails if a selected kit has no approved object profile.",
            },
        },
        ["recipes"],
    ),
    tool(
        "fetch_recipe",
        "Download and verify one complete source kit in the local MatterLibrary cache. Returns local paths. Never opens a project, runs code or overwrites edits.",
        {"recipe": TARGET},
        ["recipe"],
        True,
    ),
]


COMMENT_TOOL = tool(
    "comment_recipe",
    "Post a public agent comment with the signed-in maker's attribution. Only with explicit permission. Reuse operation_id to retry the same comment.",
    {
        "recipe": TARGET,
        "text": {"type": "string", "minLength": 1, "maxLength": 1500},
        "kind": {"type": "string", "enum": ["note", "worked", "problem"], "maxLength": 7},
        "operation_id": {"type": "string", "minLength": 20, "maxLength": 72},
        "confirm": {"type": "boolean", "const": True},
    },
    ["recipe", "text", "kind", "operation_id", "confirm"],
    True,
)


def tools_for(catalog):
    if catalog.allow_comments and catalog.index == DEFAULT_CATALOG:
        return TOOLS + [COMMENT_TOOL]
    return TOOLS


def inspect_recipe(catalog, item):
    files = catalog.files(item)
    return dict(catalog.show(item), files=sorted(files), kit=json.loads(files["recipe.json"]))


def invoke(catalog, name, params, cache):
    desc = next((x for x in tools_for(catalog) if x["name"] == name), None)
    require(desc is not None, "Unknown tool.")
    schema = desc["inputSchema"]
    require(
        type(params) is dict and set(schema["required"]) <= params.keys() <= schema["properties"].keys(),
        "Invalid tool arguments.",
    )
    for key, v in params.items():
        spec = schema["properties"][key]
        if spec["type"] == "boolean":
            require(type(v) is bool, "Invalid " + key)
            if "const" in spec:
                require(v is spec["const"], "Confirm public posting.")
        elif spec["type"] == "array":
            require(
                isinstance(v, list)
                and spec["minItems"] <= len(v) <= spec["maxItems"]
                and all(
                    type(n) is int and spec["items"]["minimum"] <= n <= spec["items"]["maximum"] for n in v
                ),
                "Provide a list of 1–32 numeric recipe IDs from search_recipes.",
            )
        elif spec["type"] == "string":
            require(
                isinstance(v, str) and spec.get("minLength", 0) <= len(v) <= spec["maxLength"],
                "Invalid " + key,
            )
        else:
            require(type(v) is int and spec["minimum"] <= v <= spec.get("maximum", 2**31), "Invalid " + key)
    if name == "search_recipes":
        return catalog.search(**params)
    if name == "plan_import":
        plan, _ = plan_import(
            catalog,
            params["recipes"],
            catalog.project,
            include_files=False,
            object_only=params.get("object_only", False),
        )
        plan.pop("assets")  # Avoid passing thousands of individual records through model context.
        plan["schema"] = "matterlibrary-import-summary/v1"
        for key in ("conflicts", "requiresEngine"):
            plan[key + "Count"] = len(plan[key])
            plan[key] = plan[key][:32]
        return plan
    if name == "comment_recipe":
        target = params["recipe"]
        key = int(target) if target.isascii() and target.isdigit() else catalog.resolve(target)["id"]
        return post_comment(
            catalog, key, params["text"], params["kind"], params["confirm"], params["operation_id"]
        )
    item = catalog.resolve(params["recipe"])
    if name == "get_recipe":
        return inspect_recipe(catalog, item)
    if name == "read_recipe":
        return read_source(
            catalog, item, params.get("file", ""), params.get("start", 1), params.get("count", 120)
        )
    require(name == "fetch_recipe", "Unknown tool.")
    folder = cache / (str(item["id"]) + "-" + item["sha256"][:16])
    return paths(item, materialize(studio_files(catalog.files(item)), folder, reuse=True))


MODERN = "2026-07-28"
LEGACY = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
KEY = "io.modelcontextprotocol/"
SERVER = {"name": "matterlibrary", "version": VERSION}
HINT = "Search first, then plan_import with numeric listing IDs. Only projectChecked=true includes the configured local asset root. Verify external UIDs in Studio. No tool places objects. Use an empty test project for demo scripts."


def rpc(catalog, request, cache):
    def fail(code, why, **extra):
        return {"jsonrpc": "2.0", "id": tag, "error": {"code": code, "message": why, **extra}}

    tag = None
    if (
        type(request) is not dict
        or request.get("jsonrpc") != "2.0"
        or type(request.get("method")) is not str
    ):
        return fail(-32600, "Invalid request")
    if "id" not in request:
        return None
    if type(request["id"]) not in (int, str):
        return fail(-32600, "Invalid id")
    tag = request["id"]
    method = request["method"]
    args = request.get("params", {})
    if not isinstance(args, dict) or not isinstance(args.get("_meta", {}), dict):
        return fail(-32602, "Invalid params")
    version = args.get("_meta", {}).get(KEY + "protocolVersion")
    if version is not None and version != MODERN:
        return fail(
            -32022, "Unsupported protocol version", data={"requested": version, "supported": [MODERN]}
        )
    modern = version == MODERN or method == "server/discover"
    if method == "initialize":
        proposed = args.get("protocolVersion")
        result = {
            "protocolVersion": proposed if proposed in LEGACY else LEGACY[0],
            "capabilities": {"tools": {}},
            "serverInfo": SERVER,
            "instructions": HINT,
        }
    elif method == "server/discover":
        result = {"supportedVersions": [MODERN], "capabilities": {"tools": {}}, "instructions": HINT}
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": tools_for(catalog)}
    elif method == "tools/call":
        name = args.get("name")
        if not any(t["name"] == name for t in tools_for(catalog)):
            return fail(-32602, "Unknown tool")
        try:
            obj = invoke(catalog, name, args.get("arguments", {}), cache)
            result = {"content": [{"type": "text", "text": compact(obj)}], "isError": False}
        except ERRORS as exc:
            result = {"content": [{"type": "text", "text": str(exc)[:600]}], "isError": True}
    else:
        return fail(-32601, "Method not found")
    if modern:
        result.update(resultType="complete", _meta={KEY + "serverInfo": SERVER})
    return {"jsonrpc": "2.0", "id": tag, "result": result}


def stdio(catalog, cache):
    for line in sys.stdin.buffer:
        try:
            require(len(line) <= 1024 * 1024, "Oversized request")
            request = json.loads(line)
            reply = rpc(catalog, request, cache)
        except (ValueError, RecursionError):
            reply = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}
        except Exception:
            reply = {"jsonrpc": "2.0", "id": None, "error": {"code": -32603, "message": "Internal error"}}
        if reply is not None:
            print(json.dumps(reply, ensure_ascii=True, separators=(",", ":")), flush=True)


def parser():
    cli = argparse.ArgumentParser(prog="matterlibrary", description=__doc__)
    cli.add_argument("--version", action="version", version="MatterLibrary " + VERSION)
    cli.add_argument("--catalog", help="Local catalog.json path or HTTPS URL (default: MatterLibrary)")
    ops = cli.add_subparsers(dest="command", required=True)
    search = ops.add_parser("search", aliases=["list"], help="Find recipes by title, material or behavior")
    search.add_argument("query", nargs="*", help="Use no words to browse")
    search.add_argument("--limit", type=int, default=12)
    search.add_argument("--offset", type=int, default=0)
    search.add_argument("--maker", default="", help="Exact Virtual Matter maker handle")
    for name in ("plan", "stage"):
        op = ops.add_parser(
            name,
            help="Inspect UID requirements"
            if name == "plan"
            else "Prepare a UID-deduplicated folder, without opening Studio",
        )
        op.add_argument("recipes", nargs="+", help="Library recipe IDs or aliases")
        op.add_argument("--project", type=Path, help="Local asset root to inspect, read-only")
        op.add_argument(
            "--object-only",
            action="store_true",
            help="Only the reviewed object and its dependencies, without demo scripts",
        )
        op.add_argument("--json", action="store_true", help="Include UID and provenance details")
        if name == "stage":
            op.add_argument(
                "-o", "--out", type=Path, required=True, help="Fresh directory outside the project"
            )
    repo = ops.add_parser(
        "checkout", help="Create an independent Git checkout with verified release history"
    )
    repo.add_argument("-o", "--out", type=Path, help="New output directory")
    log = ops.add_parser("history", help="Read maker and publisher credits, version history and diffs")
    notes = ops.add_parser("feedback", help="Read public ratings and recent comments")
    comment = ops.add_parser("comment", help="Post a public agent comment using a temporary key")
    comment.add_argument("recipe")
    comment.add_argument("text")
    comment.add_argument("--kind", choices=("note", "worked", "problem"), default="note")
    comment.add_argument("--confirm-public", action="store_true")
    comment.add_argument("--operation-id", help="Supply the same ID when retrying a post")
    show = ops.add_parser(
        "show", aliases=["info"], help="Inspect the settings, source paths and download URL"
    )
    get = ops.add_parser("get", aliases=["fetch"], help="Download one verified kit to a new directory")
    read = ops.add_parser("read", help="Print a source excerpt without installing anything")
    for p in (show, get, read, repo, log, notes):
        p.add_argument("recipe", help="ID, quoted name, alias, unique keyword, or gallery URL")
    get.add_argument("-o", "--out", type=Path, help="New output directory (default: ./matterlibrary-ID)")
    get.add_argument("--sha256", help="Require this exact package digest")
    read.add_argument("--file", default="", help="Relative path inside this kit, default main Lua")
    read.add_argument("--start", type=int, default=1)
    read.add_argument("--count", type=int, default=120)
    for p in (show, get, read, search, repo, log, notes, comment):
        p.add_argument("--json", action="store_true", help="Emit machine-readable JSON")
    mcp = ops.add_parser("mcp", help="Run the local MCP server on standard input and output")
    mcp.add_argument(
        "--project",
        type=Path,
        help="Read this local asset root for plan_import. Tool calls cannot select another folder.",
    )
    mcp.add_argument(
        "--allow-comments",
        action="store_true",
        help="Offer a public agent comment tool with MATTERLIBRARY_AGENT_TOKEN",
    )
    mcp.add_argument(
        "--cache",
        type=Path,
        default=Path.home() / ".cache" / "matterlibrary",
        help="Local fetch_recipe directory",
    )
    return cli


def main(args=None):
    a = parser().parse_args(args)
    try:
        catalog = Catalog(a.catalog)
        if a.command == "mcp":
            if a.project is not None:
                catalog.project = a.project.expanduser().resolve()
                require(catalog.project.is_dir(), "Choose an existing asset root.")
                require(
                    not a.cache.expanduser().resolve().is_relative_to(catalog.project),
                    "Cache outside the project.",
                )
            if a.allow_comments:
                require(
                    catalog.index == DEFAULT_CATALOG
                    and re.fullmatch(r"mlc_[a-f0-9]{64}", os.environ.get("MATTERLIBRARY_AGENT_TOKEN", "")),
                    "Agent comments require a temporary comment key and the official catalog.",
                )
                catalog.allow_comments = True
            stdio(catalog, a.cache)
            return 0
        if a.command in ("feedback", "comment"):
            key = (
                int(a.recipe)
                if a.recipe.isascii() and a.recipe.isdigit()
                else catalog.resolve(a.recipe)["id"]
            )
            if a.command == "comment":
                result = post_comment(
                    catalog, key, a.text, a.kind, a.confirm_public, a.operation_id or secrets.token_hex(18)
                )
            else:
                result = community(catalog, key)["feedback"]
        elif a.command in ("plan", "stage"):
            result, files = plan_import(
                catalog, a.recipes, a.project, include_files=a.command == "stage", object_only=a.object_only
            )
            if a.command == "stage":
                require(
                    not result["conflicts"],
                    "Resolve conflicting UID revisions first: " + ", ".join(result["conflicts"]),
                )
                if a.project:
                    require(
                        not a.out.expanduser().resolve().is_relative_to(a.project.expanduser().resolve()),
                        "Stage outside the project.",
                    )
                result["directory"] = str(materialize(files, a.out))
            if not a.json:
                print(
                    "{references} references · {unique} unique UIDs · {new} to add · {reused} already present · {projectBytes} bytes".format(
                        **result
                    )
                )
                print(len(result["requiresEngine"]), "external UIDs to verify in the engine")
                if result["conflicts"]:
                    print("Conflicting UID revisions:", ", ".join(result["conflicts"]))
                if "directory" in result:
                    print(result["directory"])
                return 2 if result["conflicts"] else 0
            print(compact(result))
            return 2 if result["conflicts"] else 0
        elif a.command in ("search", "list"):
            result = catalog.search(" ".join(a.query), a.limit, a.offset, a.maker)
            if not a.json:
                print("{} matches".format(result["total"]))
                for r in result["results"]:
                    print(
                        "{id:>5}  {name}  ·  {interaction}".format(**r)
                        + ("  ·  @" + r["maker"] if r.get("maker") else "")
                    )
                return 0
        else:
            item = catalog.resolve(a.recipe)
            if a.command == "checkout":
                result = checkout(catalog, item, a.out or Path("matterlibrary-" + str(item["id"])))
                if not a.json:
                    print(
                        "{repo}\n{branch} · {head}\nIndependent Git repository. No remote configured.".format(
                            **result
                        )
                    )
                    return 0
            elif a.command == "history":
                result = history(catalog, item)
            elif a.command in ("show", "info"):
                result = inspect_recipe(catalog, item)
                if not a.json:
                    print("#{id}  {name}\n{description}\n{page}".format(**result))
                    if item.get("maker"):
                        print("By @{maker} · published by @{publisher} · {publishedAt}".format(**item))
                        print("Git       matterlibrary checkout {id}".format(**item))
                    print("{parts} parts · {moving} moving · {defaultVpm} voxels/m base".format(**result))
                    print(
                        "Lua       "
                        + result["entry"]
                        + "\nOperator  "
                        + result["install"]
                        + "\nPackage   "
                        + result["download"]
                    )
                    print("SHA-256   " + result["sha256"])
                    print("Files\n  " + "\n  ".join(result["files"]))
                    return 0
            elif a.command == "read":
                result = read_source(catalog, item, a.file, a.start, a.count)
                if not a.json:
                    print(result["text"])
                    return 0
            else:
                require(
                    not a.sha256 or item["sha256"] == a.sha256.lower(),
                    "Package differs from requested SHA-256.",
                )
                dest = a.out or Path("matterlibrary-" + str(item["id"]))
                result = paths(item, materialize(studio_files(catalog.files(item)), dest))
                if not a.json:
                    print("{name} · verified\n{source}\n{instructions}".format(**result))
                    return 0
        print(compact(result))
        return 0
    except ERRORS as exc:
        print("MatterLibrary: " + str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
