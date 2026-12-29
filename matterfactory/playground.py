"""A single offline HTML file of playable examples, with an opt-in shortlist."""

from base64 import b64encode
from collections import Counter
import json
import os
from pathlib import Path
import re
import shutil
import stat
import tempfile

from .collection import compact_members, members, RANK
from .design import decode, digest, need
from .factory import MIN_SOURCE
from .library import ident
from .room import markup, status

TYPES = dict(
    drawing="image/jpeg",
    sound="audio/ogg",
    click="audio/ogg",
    mechanism="audio/ogg",
    recipe="application/zip",
    design="application/json",
)


def _inline(lib, row):
    files = dict(compact_members(lib, row, dict(members(lib, row))))
    need(set(row["media"]) == set(TYPES), "Unexpected media in selection")
    for kind, name in row["media"].items():
        raw, sha = files[name]
        need(digest(raw) == sha, "Changed media in selection")
        row["media"][kind] = f"data:{TYPES[kind]};base64," + b64encode(raw).decode("ascii")
    row.update(parent=None, decision="")
    row.pop("revision", None)


def _lockdown(page):
    # No fetches, external images, telemetry, form submission or plugin content.
    # Pin the exact script bodies, including the escaped data block.
    scripts = re.findall(r"<script>(.*?)</script>", page, re.S)
    need(bool(scripts), "No viewer scripts")
    hashes = " ".join(
        "'sha256-" + b64encode(bytes.fromhex(digest(s))).decode("ascii") + "'" for s in scripts
    )
    policy = (
        "default-src 'none'; base-uri 'none'; form-action 'none'; connect-src 'none'; "
        "img-src data:; media-src data:; style-src 'unsafe-inline'; script-src " + hashes
    )
    return page.replace(
        "<head>",
        '<head>\n  <meta http-equiv="Content-Security-Policy" content="' + policy + '">',
        1,
    )


def playground(lib, dest, ids=(), *, fort_yard=False):
    """Bundle the current rides and marker puzzles, or exactly the requested editions."""
    dest = Path(dest).expanduser().absolute()
    need(
        dest.suffix.lower() == ".html" and not dest.exists() and not dest.is_symlink(),
        "Choose an unused .html filename",
    )
    need(dest.parent.is_dir(), "Choose an existing destination directory")
    snapshot = status(lib, offline=True)
    desired = {ident(i) for i in ids}
    need(len(desired) == len(ids), "Duplicate selection")
    eligible = set(snapshot["editions"])
    records = []
    volumes = {}
    for row in snapshot["items"]:
        i = row["id"]
        if i not in (desired or eligible) or row["status"] not in RANK or not row["info"]:
            continue
        key = row["info"]["design_sha256"]
        data = snapshot["volumes"].get(key)
        need(data, "Cannot verify design #" + str(i))
        if (
            not desired
            and not fort_yard
            and "sight" not in data
            and "sorter" not in data
            and "alignment" not in data
            and data["mode"] != "ride"
        ):
            continue
        _inline(lib, row)
        volumes[key] = data
        records.append(row)
    if desired:
        need(len(records) == len(desired), "Select only completed editions with recipes")
    need(
        records,
        "There are no rides or scored puzzles yet. Select completed editions to include other props.",
    )
    snapshot.update(
        items=records,
        volumes=volumes,
        queue={},
        backlog=0,
        toReview=[],
        editions=[row["id"] for row in records],
        latest=records[0]["id"],
        more=False,
        counts=dict(Counter(r["status"] for r in records)),
        freeGB=None,
        native=False,
        roomForBake=False,
        roomForPrefab=False,
        roomForRecipe=False,
        portable=True,
        compact=True,
        playground=True,
    )
    if fort_yard:
        from .outpost import course

        snapshot["fortYard"] = course(volumes)
    page = _lockdown(markup(snapshot)).encode()
    need(
        shutil.disk_usage(dest.parent).free > len(page) + MIN_SOURCE,
        "Insufficient space to save this selection",
    )
    with tempfile.TemporaryDirectory(dir=dest.parent, prefix=".playground-") as tmp:
        path = Path(tmp) / "page.html"
        path.write_bytes(page)
        path.chmod(0o600)
        need(digest(path.read_bytes()) == digest(page), "Changed page")
        os.link(path, dest)
    return dict(
        file=str(dest),
        editions=len(records),
        rides=sum(d["mode"] == "ride" for d in volumes.values()),
        puzzles=sum("sight" in d or "alignment" in d or "sorter" in d for d in volumes.values()),
        bytes=len(page),
        sha256=digest(page),
    )


def picks(lib, source, *, apply=False):
    """Match exact reviewed designs, skip stale editions and protect existing decisions."""
    path = Path(source).expanduser().absolute()
    need(
        stat.S_ISREG(path.lstat().st_mode) and path.stat().st_size <= 500_000,
        "Expected a small choices file",
    )
    with path.open("rb") as stream:
        data = decode(stream.read(500_001), limit=500_000)
    need(
        type(data) is dict
        and set(data) == {"schema", "picks"}
        and data["schema"] == "matterfactory.picks/1"
        and type(data["picks"]) is list
        and data["picks"],
        "Missing choices",
    )
    seen = set()
    report = []
    with lib.transaction(write=apply) as con:
        current = set(lib.editions())
        for row in data["picks"]:
            need(
                type(row) is dict and set(row) == {"id", "name", "design_sha256"},
                "Unexpected choice fields",
            )
            i = ident(row["id"])
            key = row["design_sha256"]
            need(
                type(key) is str and re.fullmatch("[a-f0-9]{64}", key) and key not in seen,
                "Invalid or repeated choice",
            )
            seen.add(key)
            original = lib.get(i)
            info = original.get("info")
            need(
                info
                and original["status"] in RANK
                and info["name"] == row["name"]
                and info["design_sha256"] == key,
                "Choice differs from this library",
            )
            lib.read(i)
            matches = con.execute(
                "SELECT id,info,decision FROM jobs WHERE fingerprint=(SELECT fingerprint FROM jobs WHERE id=?) ORDER BY id DESC",
                (i,),
            ).fetchall()
            target = next(
                (
                    x["id"]
                    for x in matches
                    if x["id"] in current and x["info"] and json.loads(x["info"])["design_sha256"] == key
                ),
                None,
            )
            if not target:
                action = "superseded"
            elif any(x["decision"] for x in matches):
                action = "reviewed"
            else:
                action = "keep" if apply else "would keep"
                if apply:
                    lib.record_decision(con, target, "keep", "", None)
            report.append(dict(id=i, name=info["name"], target=target, action=action))
    return report
