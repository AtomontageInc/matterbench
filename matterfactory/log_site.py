"""Build a read-only, portable production log. Only the resulting directory belongs on a web host."""

from datetime import datetime, timezone
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from matterbench import PKG

from .design import digest, need, text
from .factory import verify_delivery
from .library import AVAILABLE

ASSETS = Path(__file__).with_name("log_assets")
STATIC = {
    **{f: ASSETS / f for f in ("index.html", "factory.css", "factory.js", "public-sans.woff2", "OFL.txt")},
    "mark.svg": PKG / "web/library-mark.svg",
    "bench-mark.svg": PKG / "web/mark.svg",
    "site-header.css": PKG / "web/site-header.css",
}
PHOTOS = {
    "front": "source/proof.png",
    "action": "inspection/operated.png",
    "section": "inspection/section.png",
    "back": "source/reverse.png",
    "rider": "inspection/mounted.png",
    "turn": "inspection/turn.png",
}
GUEST = ("arrival", "active", "mounted", "ride", "view")
STATIONS = ("machines", "miniatures", "cabinets", "assembly")
UNSAFE = re.compile(
    r"https?://|/Users/|/home/|(?:^|\s)~/|[a-z]:\\|[\w.+-]+@[\w.-]+\.|"
    r"\b(?:sk-[a-zA-Z0-9_-]{12,}|gh[pousr]_\w+|bearer\s+\S+|(?:password|token|key)\s*[=:]\s*\S+)",
    re.I,
)


def public(value, size, label):
    value = text(value, size, label)
    need(not UNSAFE.search(value), f"Check {label} for private data")
    return value


def file_in(folder, relative):
    file = folder / relative
    need(file.resolve() == file, "Linked files are not allowed in a log export")
    return file


def iso(stamp):
    d = datetime.fromisoformat(stamp)
    need(d.tzinfo, "Log dates need a timezone")
    return d.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def completed(folder, row):
    # A decision changes jobs.updated, even months after the piece was made.
    events = file_in(folder, "events.jsonl")
    if events.exists():
        for line in reversed(events.read_text().splitlines()):
            event = json.loads(line)
            if event.get("status") == row["status"]:
                return iso(event["time"])
    return iso(row["created"])


def credit_for(row, notes):
    """Free text from prompts and private reviews never travels without an explicit editorial selection."""
    credit = notes.get(str(row["id"]))
    values = {}
    if credit is not None:
        allowed = {"sha", "brief", "shared", "station", "model", "change", "guest"}
        need(type(credit) is dict and credit.keys() <= allowed, "Unexpected log credit field")
        need(credit.get("sha") == row["info"]["design_sha256"], f"Check log credit for {row['id']}")
        for key in ("brief", "change"):
            if key in credit:
                values[key] = public(credit[key], 2000, key)
        if "station" in credit:
            need(credit["station"] in STATIONS, "Invalid station")
            values["station"] = credit["station"]
        if "shared" in credit:
            need(credit["shared"] is True and "brief" in values, "Missing shared brief")
            values["shared"] = True
        if "guest" in credit:
            need(credit["guest"] is True, "Invalid capture selection")
    model = (row["maker"] or {}).get("model") if row["author"] == "codex" else (credit or {}).get("model")
    if model:
        need(re.fullmatch(r"[a-zA-Z0-9._-]{1,80}", model), "Invalid model ID")
        values["model"] = model
    return values, bool(credit and credit.get("guest"))


class Pictures:
    """Encode existing views for the web. Keep only pixels and recycle identical views across editions."""

    def __init__(self, path):
        self.path = path
        path.mkdir(exist_ok=True)
        self.encoder = shutil.which("cwebp")
        need(self.encoder, "Install the WebP command-line tools (cwebp) to package a log")

    def add(self, file, width, quality, expected=None):
        data = file.read_bytes()
        need(expected is None or digest(data) == expected, "Recipe preview differs from the original")
        name = digest(f"webp-v2/{width}/{quality}/{digest(data)}")[:24]
        target = self.path / (name + ".webp")
        if not target.exists():
            command = [
                self.encoder,
                "-quiet",
                "-metadata",
                "none",
                "-m",
                "4",
                "-q",
                str(quality),
                "-resize",
                str(width),
                "0",
                "-sharp_yuv",
                "-o",
                str(target),
                "--",
                "-",
            ]
            try:
                subprocess.run(command, input=data, capture_output=True, check=True, timeout=20)
            except subprocess.SubprocessError as exc:
                raise RuntimeError(f"WebP encoding failed for {file.name}") from exc
        return name

    def recipe(self, folder, info):
        views = {}
        for label, src in PHOTOS.items():
            f = file_in(folder, src)
            if not f.exists():
                need(label != "front", "No recipe view for " + info["name"])
                continue
            expected = info.get("files", {}).get(f.name) if src.startswith("source/") else None
            if label == "front":
                views["small"] = self.add(f, 436, 84, expected)
            views[label] = self.add(f, 720 if label == "back" else 820, 81, expected)
        return views

    def guest(self, folder):
        views = {}
        for label in GUEST:
            file = file_in(folder, f"native/desktop/{label}.jpg")
            if file.exists():
                views[label] = self.add(file, 1152, 84)
        need(views, "Reviewed player captures are missing")
        return views


def recipe(folder, info, pictures):
    report = file_in(folder, "inspection/report.json")
    materials = []
    if report.is_file():
        inspection = json.loads(report.read_bytes())
        need(inspection["design_sha256"] == info["design_sha256"], "Stale inspection for " + info["name"])
        materials = [public(key, 36, "material") for key in inspection["materials"]]
    return {
        "name": public(info["name"], 110, "name"),
        "description": public(info["story"], 1500, "description"),
        "mode": public(info.get("interaction") or info["mode"], 32, "action"),
        "parts": int(info["parts"]),
        "moving": int(info["moving"]),
        "brushes": int(info["operations"]),
        "size": [round(float(n), 3) for n in info["size_m"]],
        "materials": materials,
        "pictures": pictures.recipe(folder, info),
    }


def snapshot(lib, pictures, notes, library=False):
    """Reuse the workshop's edition selection. A rebake is an event, never a new design."""
    with lib.exclusive():
        current = lib.editions()
        with lib.transaction() as con:
            rows = [
                lib.fields(row)
                for row in con.execute(
                    "SELECT id, created, parent, author, status, maker, info, NULL AS result FROM jobs "
                    "WHERE info IS NOT NULL ORDER BY id"
                )
                if row["status"] in AVAILABLE
            ]
    designs, events, by_id, by_sha = {}, [], {}, {}
    directions = {}
    need(set(notes) <= {str(row["id"]) for row in rows}, "Unknown job in log credits")
    for row in rows:
        number, info = row["id"], row["info"]
        folder = lib.folder(number)
        # Failed bakes can lack a final delivery manifest. Still verify the indexed drawing.
        if row["status"] != "needs_review" or (folder / "checksums.json").exists():
            verify_delivery(folder)
        key = by_sha.setdefault(info["design_sha256"], number)
        if number == key:
            designs[key] = recipe(folder, info, pictures)
        parent = row["parent"]
        previous = by_id.get(parent)
        need(not parent or previous, f"Missing parent for job {number}")
        origin = previous["origin"] if previous else by_id[key]["origin"] if key != number else number
        details, guest = credit_for(row, notes)
        if details.get("shared"):
            direction = details.pop("brief")
            details["shared"] = directions.setdefault(direction, len(directions))
        if key != number:
            # A compiler update can change the rider pose on an identical design.
            views = pictures.recipe(folder, info)
            if views != designs[key]["pictures"]:
                details["pictures"] = views
        if guest:
            details["guest"] = pictures.guest(folder)
        entry = {
            "id": number,
            "at": completed(folder, row),
            "author": row["author"],
            "status": row["status"],
            "design": key,
            "parent": parent,
            "origin": origin,
            **details,
        }
        events.append(entry)
        by_id[number] = entry
    need(set(current) <= by_id.keys(), "A current recipe is missing")
    return {
        "version": 1,
        "library": bool(library),
        "briefs": list(directions),
        "current": current,
        "designs": designs,
        "events": events,
    }


def build_log(lib, out, *, credits=None, library=False, studies=None, native=None):
    out = Path(out).absolute()
    need(not out.exists() and not out.is_symlink(), "Choose a new directory for the log")
    out.parent.mkdir(parents=True, exist_ok=True)
    notes = json.loads(Path(credits).read_text()) if credits else {}
    need(type(notes) is dict, "Use a JSON object of reviewed log credits")
    with tempfile.TemporaryDirectory(dir=out.parent, prefix=".log-") as temp:
        dest = Path(temp) / "dist"
        dest.mkdir()
        pictures = Pictures(dest / "views")
        data = snapshot(lib, pictures, notes, library)
        if studies is not None:
            from .log_studies import append_studies

            append_studies(data, studies, pictures)
        if native is not None:
            from .log_native import append_native

            append_native(data, native, pictures)
        for filename, source in STATIC.items():
            shutil.copyfile(source, dest / filename)
        payload = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        # Works on file:// as well as over HTTP. Never interpolate supplied copy into markup.
        (dest / "records.js").write_text("const FactoryLog = " + payload.replace("<", "\\u003c") + ";\n")
        dest.rename(out)
    return {
        "out": str(out),
        "props": len(data["current"]),
        "events": len(data["events"]),
        "designs": len(data["designs"]),
        "images": len(list((out / "views").glob("*.webp"))),
    }
