"""Add reviewed, independently authored Virtual Matter builds to a read-only log.

A selection is an explicit list of captions, public facts and pinned media, never
a scan of the studies folder. No job is scheduled, claimed or inserted in SQLite.
"""

import json
import math
from pathlib import Path
import re
import subprocess

from .design import digest, need
from .log_site import file_in, iso, public


FIELDS = {
    "id",
    "at",
    "baked",
    "model",
    "name",
    "description",
    "brief",
    "mode",
    "keywords",
    "parts",
    "moving",
    "brushes",
    "size",
    "materials",
    "proof",
    "tuning",
    "views",
}
FORMAT = {"capture": "png", "drawing": "jpg", "variation": "jpg", "motion": "mp4"}
STANDARD = ("front", "action", "section", "back")
MEDIA_ID = re.compile(r"[a-z]{1,32}")


def check_movie(file):
    """The illustrated clips are short, silent H.264 previews without attached files."""
    result = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=format_name:format_tags:stream=codec_name,codec_type,width,height,duration:stream_tags",
            "-of",
            "json",
            str(file),
        ],
        capture_output=True,
        check=True,
        timeout=15,
    )
    meta = json.loads(result.stdout)
    need(
        len(meta["streams"]) == 1 and "mp4" in meta["format"]["format_name"].split(","),
        "Expected one video",
    )
    track = meta["streams"][0]
    need(
        track["codec_type"] == "video"
        and track["codec_name"] == "h264"
        and 0 < float(track["duration"]) <= 30
        and 0 < max(track["width"], track["height"]) <= 1920,
        "Use a short, silent H.264 preview",
    )
    need(
        set(meta["format"].get("tags", {}))
        <= {"major_brand", "minor_version", "compatible_brands", "encoder"}
        and set(track.get("tags", {})) <= {"language", "handler_name", "encoder", "vendor_id"},
        "Remove extra video metadata",
    )


def media(row, base, pictures):
    assets = {}
    slides = []
    angles = {}
    need(type(row["views"]) is list and 4 <= len(row["views"]) <= 60, "Check the number of views")
    for v in row["views"]:
        kind = v.get("kind")
        need(kind in FORMAT, "Unknown study media type")
        movie = kind == "motion"
        expected = {"id", "kind", "path", "sha", "caption"} | ({"poster"} if movie else set())
        need(v.keys() == expected, "Unexpected study media field")
        vid = v["id"]
        need(
            isinstance(vid, str) and MEDIA_ID.fullmatch(vid) and vid != "small" and vid not in assets,
            "Choose a unique lower-case name for each view",
        )
        caption = public(v["caption"], 120, "caption")
        folder = "Native" if kind == "capture" else "Images"
        path = v["path"]
        need(
            isinstance(path, str) and re.fullmatch(rf"Review/{folder}/[a-z0-9-]+\.{FORMAT[kind]}", path),
            "Unexpected study file path",
        )
        src = file_in(base, path)
        need(src.is_file() and 0 < src.stat().st_size <= 12_000_000, "Missing or oversized study media")
        sha = v["sha"]
        need(digest(src.read_bytes()) == sha, "Study media changed after review")
        if movie:
            need(
                v["poster"] in assets and assets[v["poster"]]["kind"] != "motion" and vid not in STANDARD,
                "Choose an earlier still as the movie poster",
            )
            check_movie(src)
            key = sha[:24]
            out = pictures.path.parent / "motion" / (key + ".mp4")
            out.parent.mkdir(exist_ok=True)
            data = src.read_bytes()
            need(digest(data) == sha, "Study movie was replaced")
            out.write_bytes(data)
        else:
            key = pictures.add(src, 1152, 86, sha)
        slide = {"id": vid, "kind": kind, "key": key, "caption": caption}
        if movie:
            slide["poster"] = v["poster"]
        if vid == "front":
            need(kind == "capture", "Use an in-game screenshot for the cover")
            angles["small"] = pictures.add(src, 436, 86, sha)
        if vid in STANDARD:
            angles[vid] = key
        assets[vid] = slide
        slides.append(slide)
    need(set(STANDARD) <= angles.keys() and slides[0]["id"] == "front", "Missing standard gallery views")
    return angles, slides


def words(row, field):
    values = row[field]
    need(type(values) is list and 0 < len(values) <= 64, "Invalid " + field)
    return [public(v, 48, field) for v in values]


def resolution(value, parts, moving):
    """Validate public bake guidance independently of private Lua and job state."""

    def fields(obj, keys):
        need(type(obj) is dict and obj.keys() == keys, "Unexpected resolution field")

    def vpm(n):
        # Tiny lettering can be baked separately at up to 16 times the base density.
        need(type(n) is int and n in (32, 64, 128, 256, 512, 1024, 2048), "Invalid voxels per metre")
        return n

    fields(value, {"defaultVpm", "note", "groups", "layouts"})
    base = vpm(value["defaultVpm"])
    note = public(value["note"], 320, "bake guidance")
    groups = value["groups"]
    need(type(groups) is list and 0 < len(groups) <= 24, "Check the number of part groups")
    names = set()
    labels = set()
    densities = set()
    for group in groups:
        fields(group, {"label", "vpm", "parts"})
        label = public(group["label"], 80, "part group").strip().casefold()
        need(label not in labels, "Duplicate resolution group")
        labels.add(label)
        densities.add(vpm(group["vpm"]))
        members = group["parts"]
        need(type(members) is list and 0 < len(members) <= parts, "Missing resolution members")
        for pair in members:
            need(type(pair) is list and len(pair) == 2, "Expected a name and original density")
            name = public(pair[0], 64, "part name").strip().casefold()
            need(name not in names, "Duplicate part in resolution guide")
            names.add(name)
            vpm(pair[1])
    need(len(names) == parts and base in densities, "Resolution guide does not cover this design")
    layouts = value["layouts"]
    need(type(layouts) is list and len(layouts) <= 6, "Invalid articulation options")
    titles = set()
    for i, layout in enumerate(layouts):
        fields(layout, {"label", "detail", "objects", "moving"})
        title = public(layout["label"], 48, "articulation").strip().casefold()
        need(title not in titles, "Duplicate articulation option")
        titles.add(title)
        public(layout["detail"], 200, "articulation description")
        n, m = layout["objects"], layout["moving"]
        need(
            type(n) is int and type(m) is int and 0 < n <= parts and 0 <= m <= min(n, moving),
            "Invalid articulation counts",
        )
        if i == 0:
            need((n, m) == (parts, moving), "First articulation must be the original")
    return {"defaultVpm": base, "note": note, "groups": groups, "layouts": layouts}


def append_studies(data, selection, pictures):
    file = Path(selection).absolute()
    need(file.is_file() and not file.is_symlink(), "Missing study selection")
    package = json.loads(file.read_text())
    need(
        package.keys() == {"version", "items"}
        and package["version"] == 1
        and type(package["items"]) is list,
        "Invalid study selection",
    )
    seen = {e["id"] for e in data["events"]}
    for row in package["items"]:
        need(row.keys() in (FIELDS, FIELDS | {"resolution"}), "Unexpected study field")
        number = row["id"]
        need(
            type(number) is int and 0 < number < 2**53 and number not in seen,
            "Study numbers must be unique across all published records",
        )
        seen.add(number)
        at = iso(row["at"])
        baked = iso(row["baked"])
        need(baked <= at, "Check the bake date")
        need(
            all(type(row[k]) is int for k in ("parts", "moving", "brushes"))
            and 0 <= row["moving"] <= row["parts"] <= row["brushes"]
            and row["parts"] > 0,
            "Invalid construction counts",
        )
        size = row["size"]
        need(
            type(size) is list
            and len(size) == 3
            and all(type(n) in (float, int) and math.isfinite(n) and n > 0 for n in size),
            "Invalid study size",
        )
        guidance = {}
        if "resolution" in row:
            guidance["resolution"] = resolution(row["resolution"], row["parts"], row["moving"])
        angles, slides = media(row, file.resolve().parent, pictures)
        data["designs"][number] = {
            "name": public(row["name"], 110, "name"),
            "description": public(row["description"], 1500, "description"),
            "mode": public(row["mode"], 48, "interaction"),
            "parts": row["parts"],
            "moving": row["moving"],
            "brushes": row["brushes"],
            "size": size,
            "materials": words(row, "materials"),
            "pictures": angles,
        }
        data["events"].append(
            {
                "id": number,
                "design": number,
                "origin": number,
                "parent": None,
                "at": at,
                "author": "codex",
                "model": public(row["model"], 80, "model"),
                "status": "built",
                "brief": public(row["brief"], 1500, "brief"),
                "study": {
                    "baked": baked,
                    "views": slides,
                    **guidance,
                    "keywords": words(row, "keywords"),
                    "proof": public(row["proof"], 500, "checks"),
                    "tuning": public(row["tuning"], 500, "options"),
                },
            }
        )
        data["current"].append(number)
