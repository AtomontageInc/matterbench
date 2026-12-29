"""Build a portable, read-only selection. Keep the queue and creator records private."""

from collections import Counter
from io import BytesIO
import json
import os
from pathlib import Path
import shutil
import tempfile
import zipfile

from .compiler import SCRIPTS
from .design import digest, need
from .factory import MIN_SOURCE, verify_delivery
from .render import view, voxels
from .room import markup, media, status
from .inspection import VIEWS

RANK = {"ready": 1, "built": 2, "verified": 3}


def select(items, kept_only):
    """Choose one complete delivery per design, retaining attempts in the library."""
    selected = {}
    for row in items:
        if row["status"] not in RANK or not row.get("info"):
            continue
        key = row["info"]["design_sha256"]
        old = selected.get(key)
        if old is None or (RANK[row["status"]], row["id"]) > (RANK[old["status"]], old["id"]):
            selected[key] = row
    if kept_only:
        kept = {
            row["info"]["design_sha256"] for row in items if row.get("info") and row["decision"] == "keep"
        }
        selected = {k: v for k, v in selected.items() if k in kept}
    return sorted(selected.values(), key=lambda r: r["id"], reverse=True)


def members(lib, row):
    i = row["id"]
    root = lib.folder(i)
    receipt = lib.get(i)
    lib.read(i)
    pinned = verify_delivery(root)
    files = media(lib, receipt)
    required = {"recipe", "design", "drawing", "sound"}
    if row["status"] in ("built", "verified"):
        required.add("prefab")
    if row["status"] == "verified":
        required.add("scene")
    need(required <= files.keys(), f"Missing delivery for #{i}")
    hashes = dict(pinned)
    for name, value in receipt["info"]["files"].items():
        hashes["source/" + name] = value
    if "section" in files:
        report = root / "inspection/report.json"
        need(report.resolve() == report and report.stat().st_size <= 120_000, "Invalid inspection path")
        record = json.loads(report.read_bytes())
        need(record["design_sha256"] == receipt["info"]["design_sha256"], "Mismatched inspection")
        for leaf in VIEWS.values():
            hashes["inspection/" + leaf] = record["files"][leaf]
        if "mounted" in files or "turn" in files:
            path = root / "inspection/rider.json"
            need(path.resolve() == path and path.stat().st_size <= 25000, "Invalid rider record")
            fit = json.loads(path.read_bytes())
            need(
                fit["design_sha256"] == receipt["info"]["design_sha256"]
                and fit["key"] == receipt["info"]["key"],
                "Mismatched rider",
            )
            for name in ("mounted.png", "turn.png"):
                hashes["inspection/" + name] = fit["drawings"][name]["sha256"]
    for path in files.values():
        key = path.relative_to(root).as_posix()
        yield path, hashes.get(key)


def compact_recipe(raw, expected):
    """Reduce only the packaging. Copy the exact installation sources and audio."""
    location = "Montage/MatterFactory/" + expected["key"] + "/"
    audio = {name: location + "MF " + name + ".ogg" for name in ("cue", "click", "mechanism")}
    names = {"Use.md", "Install.lua", "design.json", *audio.values()}
    names.update(location + name + ".lua" for name in SCRIPTS)
    with zipfile.ZipFile(BytesIO(raw)) as archive:
        wanted = names | {"manifest.json", "proof.png", "reverse.png"}
        need(
            len(archive.infolist()) == len(wanted) and set(archive.namelist()) == wanted,
            "Unexpected recipe contents",
        )
        need(sum(f.file_size for f in archive.infolist()) <= 16_000_000, "Oversized recipe")
        manifest = json.loads(archive.read("manifest.json"))
        need(
            all(manifest[k] == expected[k] for k in ("key", "design_sha256", "files")),
            "Changed source manifest",
        )
        files = {name: archive.read(name) for name in sorted(names)}
    checks = {name: digest(data) for name, data in files.items()}
    for name, sha in checks.items():
        # Three early pilot guides were covered by the original recipe ZIP hash only.
        if name != "Use.md" or name in manifest["files"]:
            need(manifest["files"].get(name) == sha, "Changed source " + name)
    manifest.update(files=checks, compact=True, source_archive_sha256=digest(raw))
    out = BytesIO()
    with zipfile.ZipFile(out, "w") as archive:
        for name, data in files.items():
            archive.writestr(zipfile.ZipInfo(name), data, compress_type=zipfile.ZIP_DEFLATED)
        archive.writestr(
            zipfile.ZipInfo("manifest.json"),
            json.dumps(manifest, indent=2).encode(),
            compress_type=zipfile.ZIP_DEFLATED,
        )
    return {
        "recipe": out.getvalue(),
        "design": files["design.json"],
        "sound": files[audio["cue"]],
        "click": files[audio["click"]],
        "mechanism": files[audio["mechanism"]],
    }


def compact_members(lib, row, originals):
    i = row["id"]
    root = lib.folder(i)
    path = root / "recipe.zip"
    need(path.resolve() == path and path.stat().st_size <= 16_000_000, "Invalid source path")
    raw = path.read_bytes()
    need(digest(raw) == originals[path], "Recipe differs from receipt")
    data = compact_recipe(raw, lib.get(i)["info"])
    # This is a new drawing from validated solids. All captured views stay in the library.
    preview = BytesIO()
    view(voxels(lib.read(i), density=48), size=(500, 350)).save(
        preview, format="JPEG", quality=88, optimize=True
    )
    data["drawing"] = preview.getvalue()
    names = {
        "drawing": "drawing.jpg",
        "recipe": "recipe.zip",
        "design": "design.json",
        "click": "click.ogg",
        "mechanism": "mechanism.ogg",
        "sound": "cue.ogg",
    }
    row["media"] = {k: (root / v).relative_to(lib.home).as_posix() for k, v in names.items()}
    for k, body in data.items():
        yield row["media"][k], (body, digest(body))


def export(lib, dest, *, kept_only=False, latest_only=False, compact=False, prefabs=False):
    """Private local archive. Include only explicitly named media, never a project tree."""
    dest = Path(dest).expanduser().absolute()
    need(
        dest.suffix.lower() == ".zip" and not dest.exists() and not dest.is_symlink(),
        "Choose an unused .zip filename",
    )
    need(dest.parent.is_dir(), "Choose an existing destination directory")
    need(not (prefabs and compact), "Choose either native prefabs or compact recipes")
    snapshot = status(lib, offline=True)
    records = select(snapshot["items"], kept_only)
    latest = set(snapshot["editions"])
    if latest_only:
        records = [row for row in records if row["id"] in latest]
    if prefabs:
        from .prefabs import shelf

        records = [row for row in records if row["status"] in ("built", "verified")]
        need(records, "There are no eligible server-checked prefabs")
        entries, catalog, page = shelf(lib, records, latest)
        return _write(dest, entries, catalog, page)
    need(records, "There are no eligible designs in this selection")
    volumes = {}
    entries = {}
    for row in records:
        i = row["id"]
        key = row["info"]["design_sha256"]
        originals = dict(members(lib, row))
        if compact:
            entries.update(compact_members(lib, row, originals))
        else:
            for path, sha in originals.items():
                entries[path.relative_to(lib.home).as_posix()] = (path, sha)
        need(key in snapshot["volumes"], f"Missing verified recipe data for #{i}")
        volumes[key] = snapshot["volumes"][key]
        row.update(decision="", parent=None)
        row.pop("revision", None)
    snapshot.update(
        items=records,
        volumes=volumes,
        queue={},
        backlog=0,
        toReview=[],
        editions=[row["id"] for row in records if row["id"] in latest],
        latest=records[0]["id"],
        more=False,
        counts=dict(Counter(r["status"] for r in records)),
        freeGB=None,
        native=False,
        roomForBake=False,
        roomForPrefab=False,
        roomForRecipe=False,
        portable=True,
        compact=compact,
    )
    page = markup(snapshot).encode()
    catalog = []
    for row in records:
        info = row["info"]
        catalog.append(
            dict(
                id=row["id"],
                name=info["name"],
                status=row["status"],
                key=info["key"],
                design_sha256=info["design_sha256"],
                latest=row["id"] in latest,
                media=row["media"],
            )
        )
    return _write(dest, entries, catalog, page)


def _write(dest, entries, catalog, page):
    estimated = sum(
        len(p) if isinstance(p, bytes) else p.stat().st_size for p, _ in entries.values()
    ) + len(page)
    need(
        shutil.disk_usage(dest.parent).free > estimated + MIN_SOURCE,
        "Insufficient space to export this collection",
    )
    hashes = {}
    with tempfile.TemporaryDirectory(dir=dest.parent, prefix=".collection-") as tmp:
        path = Path(tmp) / "collection.zip"
        with zipfile.ZipFile(path, "x") as archive:

            def add(name, data):
                need(
                    name not in hashes and not name.startswith("/") and ".." not in name.split("/"),
                    "Bad archive path",
                )
                method = (
                    zipfile.ZIP_DEFLATED
                    if name.endswith((".html", ".json", ".lua", ".am", ".aePrefab", ".zma"))
                    else zipfile.ZIP_STORED
                )
                archive.writestr(zipfile.ZipInfo(name), data, compress_type=method)
                hashes[name] = digest(data)

            add("index.html", page)
            add("catalog.json", json.dumps(catalog, indent=2, ensure_ascii=False).encode())
            for name, (file, sha) in sorted(entries.items()):
                if isinstance(file, bytes):
                    data = file
                else:
                    need(
                        file.resolve() == file and file.stat().st_size <= 64_000_000, "Changed gallery file"
                    )
                    data = file.read_bytes()
                if sha is not None:
                    need(sha == digest(data), "File differs from receipt " + name)
                add(name, data)
            add("checksums.json", json.dumps(hashes, indent=2).encode())
        with zipfile.ZipFile(path) as archive:
            need(set(archive.namelist()) == set(hashes), "Incomplete collection")
            for name, sha in hashes.items():
                need(digest(archive.read(name)) == sha, "Collection verification failed")
        path.chmod(0o600)
        # Publish only a complete file and refuse an intervening write to the same name.
        os.link(path, dest)
    return dict(
        file=str(dest),
        count=len(catalog),
        states=dict(Counter(r["status"] for r in catalog)),
        bytes=dest.stat().st_size,
    )
