"""Allowlisted native assemblies and their content-addressed, reviewed captures."""

import json
import math
from pathlib import Path
import re

from .design import digest, need
from .log_site import file_in, public, iso
from .log_studies import MEDIA_ID


def check_native(entry, design):
    """Match a reviewed, photographed native assembly and its suggested bake sizes."""
    fields = {
        "collection",
        "category",
        "keywords",
        "views",
        "sha256",
        "resolution",
        "proof",
        "tuning",
        "order",
        "files",
        "bytes",
        "scripts",
        "models",
        "sounds",
        "related",
    }
    if entry.keys() != fields or not re.fullmatch(r"[a-f0-9]{64}", entry["sha256"]):
        raise ValueError("Unexpected native entry")

    for field in ("order", "files", "bytes", "scripts", "models", "sounds"):
        if type(entry[field]) is not int or entry[field] < 0:
            raise ValueError("Invalid native count")
    for field, limit in (("category", 48), ("collection", 90), ("proof", 1000), ("tuning", 1500)):
        public(entry[field], limit, field)
    for word in entry["keywords"]:
        public(word, 90, "keyword")
    names = set()
    for v in entry["views"]:
        if (
            v.keys() != {"key", "kind", "id", "caption"}
            or v["kind"] != "capture"
            or not MEDIA_ID.fullmatch(v["id"])
            or v["id"] in names
            or v["id"] == "small"
            or not re.fullmatch("[a-f0-9]{24}", v["key"])
        ):
            raise ValueError("Unexpected native view")
        names.add(v["id"])
        public(v["caption"], 90, "caption")
    if not any(v["id"] == "front" and v["key"] == design["pictures"]["front"] for v in entry["views"]):
        raise ValueError("Missing native cover")
    guide = entry["resolution"]
    if guide.keys() != {"defaultVpm", "note", "groups", "layouts"} or guide["layouts"] != []:
        raise ValueError("Unexpected native scale guide")
    public(guide["note"], 320, "scale guide")
    seen = set()
    for g in guide["groups"]:
        if (
            g.keys() != {"label", "vpm", "parts"}
            or type(g["vpm"]) is not int
            or g["vpm"] not in (32, 64, 128, 256, 512, 1024)
        ):
            raise ValueError("Invalid native grid")
        public(g["label"], 80, "part group")
        for part, vpm in g["parts"]:
            public(part, 80, "part")
            if part in seen or type(vpm) is not int or not 1 <= vpm <= 100000:
                raise ValueError("Invalid native part")
            seen.add(part)
    if len(seen) != design["parts"] or guide["defaultVpm"] not in {g["vpm"] for g in guide["groups"]}:
        raise ValueError("Missing native grid or part")


def append_native(data, selection, pictures):
    """Import only selected records and image bytes. Source kits are released separately."""
    path = Path(selection).expanduser().absolute()
    manifest = json.loads(file_in(path.parent, path.name).read_bytes())
    need(
        manifest.keys() == {"schema", "items"} and manifest["schema"] == "matterlibrary-native/v1",
        "Bad native manifest",
    )
    need(type(manifest["items"]) is list and manifest["items"], "No native items")
    known = {e["id"] for e in data["events"]}
    for item in manifest["items"]:
        need(item.keys() == {"id", "at", "model", "brief", "design", "native"}, "Bad native record")
        i = item["id"]
        need(
            type(i) is int
            and 0 < i <= 1_000_000
            and i not in known
            and str(i) not in data["designs"]
            and i not in data["designs"],
            "Duplicate or invalid native ID",
        )
        known.add(i)
        d = item["design"]
        need(
            d.keys()
            == {
                "name",
                "description",
                "mode",
                "parts",
                "moving",
                "brushes",
                "size",
                "materials",
                "pictures",
            },
            "Unexpected native design",
        )
        for field, n in (("name", 110), ("description", 1500), ("mode", 48)):
            public(d[field], n, field)
        need(type(d["materials"]) is list and len(d["materials"]) <= 128, "Bad material names")
        for material in d["materials"]:
            public(material, 90, "material")
        need(
            all(type(d[q]) is int and d[q] >= 0 for q in ["parts", "brushes", "moving"])
            and 0 < d["parts"] <= 10000
            and d["moving"] <= d["parts"],
            "Bad native part counts",
        )
        need(
            len(d["size"]) == 3
            and all(type(x) in (float, int) and math.isfinite(x) and x > 0 for x in d["size"]),
            "Bad native dimensions",
        )
        plate = item["native"]
        need(d["pictures"].keys() == {"front", "small"}, "Bad cover images")
        check_native(plate, d)
        for key in set(d["pictures"].values()) | {v["key"] for v in plate["views"]}:
            need(re.fullmatch("[a-f0-9]{24}", key), "Bad native image name")
            image = file_in(path.parent, "views/" + key + ".webp")
            need(image.is_file() and 0 < image.stat().st_size <= 5_000_000, "Missing native image")
            raw = image.read_bytes()
            need(
                raw.startswith(b"RIFF") and raw[8:12] == b"WEBP" and digest(raw)[:24] == key,
                "Changed native image",
            )
            destination = pictures.path / image.name
            need(not destination.exists() or destination.read_bytes() == raw, "Image name conflict")
            destination.write_bytes(raw)
        data["designs"][i] = d
        data["events"].append(
            dict(
                id=i,
                design=i,
                origin=i,
                parent=None,
                at=iso(item["at"]),
                author="import",
                model=public(item["model"], 110, "native model"),
                brief=public(item["brief"], 1500, "native brief"),
                status="built",
                native=plate,
            )
        )
        data["current"].append(i)
    for item in manifest["items"]:
        related = item["native"]["related"]
        need(
            type(related) is list and all(type(j) is int and j in data["current"] for j in related),
            "Unknown related native recipe",
        )
