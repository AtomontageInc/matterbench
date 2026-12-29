"""A bounded design language. Untrusted maker output is data, never executable code."""

import hashlib
import json
import math
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
SCHEMA = "matterfactory/1"
SITE = "matterfactory/site-1"
TEXTURED = {"bedrock", "stone", "concrete", "sand"}
MATERIALS = {
    *TEXTURED,
    "paint",
    "leather",
    "wood",
    "fabric",
    "rubber",
    "ceramic",
    "plastic",
    "steel",
    "bronze",
    "copper",
    "gold",
    "mortar",
    "aluminium",
    "nickel",
    "chromium",
    "soil",
    "vegetation",
    "fruit",
    "food",
    "snow",
    "ice",
    "brick",
    "cut",
}
SHAPES = {"box": 6, "rod": 7, "bar": 7, "ball": 4}
MODES = {"ride", "toggle", "latch", "spring", "index"}
TRANSLATIONS = {"slide", "reciprocate", "stroke"}
ROCKERS = {"rock", "sweep"}
SOURCES = {
    "fixed",
    "roll",
    "steer",
    "crank",
    "spin",
    "wave",
    "swing",
    "pulse",
    *TRANSLATIONS,
    *ROCKERS,
}
SOUNDS = {"bell", "chime", "clack", "horn", "chirp", "hiss"}
AXES = {"x", "y", "z"}
IDENT = re.compile("[a-z][a-z0-9_]{0,22}")
LIMIT = 384
SITE_LIMIT = 768


class Invalid(ValueError):
    """The design violates the recipe contract."""


def need(test, message):
    if not test:
        raise Invalid(message)


def digest(value):
    return hashlib.sha256(value if isinstance(value, bytes) else value.encode()).hexdigest()


def encode(value):
    return json.dumps(
        value,
        ensure_ascii=False,
        allow_nan=False,
        sort_keys=True,
        separators=(",", ":"),
    )


def decode(raw, *, limit=120_000):
    def pairs(fields):
        data = dict(fields)
        need(len(data) == len(fields), "Duplicate JSON property")
        return data

    need(len(raw) <= limit, "Design too large")
    try:
        return json.loads(raw, object_pairs_hook=pairs)
    except (RecursionError, UnicodeError, json.JSONDecodeError) as e:
        raise Invalid("Invalid JSON design") from e


def number(n, low, high, label):
    need(
        type(n) in (float, int) and low <= n <= high,
        f"{label} must be {low} through {high}",
    )
    return n


def text(s, limit, label):
    need(
        isinstance(s, str) and s.isprintable() and 0 < len(s.strip()) <= limit and len(s) <= limit,
        f"Bad {label}",
    )
    return s


def one_of(s, choices, label):
    need(
        isinstance(s, str) and s in choices,
        f"Unknown {label}. Choose from {', '.join(sorted(choices))}",
    )


def vector(v, label):
    need(type(v) is list and len(v) == 3, "Expected XYZ for " + label)
    for n in v:
        number(n, -3, 3, label)


def bounds(b):
    shape, _, _, *a = b
    if shape == "box":
        return [(a[i] - a[i + 3] / 2, a[i] + a[i + 3] / 2) for i in range(3)]
    if shape == "ball":
        return [(x - a[3], x + a[3]) for x in a[:3]]
    r = a[6]
    length = math.dist(a[:3], a[3:6])
    result = []
    for i in range(3):
        spread = r if shape == "bar" else r * math.sqrt(max(0, 1 - ((a[i] - a[i + 3]) / length) ** 2))
        result.append((min(a[i], a[i + 3]) - spread, max(a[i], a[i + 3]) + spread))
    return result


def check(design):
    """Validate the entire job before writing any executable file or touching Studio."""
    keys = {"schema", "name", "story", "mode", "cue", "rate", "seat", "parts"}
    options = {"alignment", "sorter", "cart", "sight", "footrests"}
    site = type(design) is dict and design.get("schema") == SITE
    if site:
        keys.add("placement_scale")
        options = set()
    need(
        type(design) is dict and set(design) - options == keys,
        "Design fields must be "
        + ", ".join(sorted(keys))
        + ("" if site else " with optional alignment, sorter, sight, cart or footrests"),
    )
    need(
        len(options.intersection(design)) <= 1,
        "Choose one optional interaction",
    )
    need(site or design["schema"] == SCHEMA, "Wrong schema")
    text(design["name"], 54, "name")
    text(design["story"], 320, "story")
    mode = design["mode"]
    if site:
        number(design["placement_scale"], 2, 10, "site placement scale")
        need(mode in ("latch", "toggle", "spring"), "Unsupported site mechanism")
    one_of(mode, MODES, "mode")
    one_of(design["cue"], SOUNDS, "sound cue")
    number(design["rate"], 0.1, 10, "rate")
    if mode == "index":
        number(design["rate"], 0.5, 2, "steps per second")
    vector(design["seat"], "seat")
    if mode == "ride":
        number(design["seat"][1], 0.35, 1.7, "seat height")
    else:
        need(design["seat"] == [0, 0, 0], "Only a ride uses a seat")
    parts = design["parts"]
    need(type(parts) is list and 2 <= len(parts) <= 18, "Expected 2–18 parts")
    names = set()
    moving = set()
    drives = []
    count = 0
    moving_count = 0
    cost = 0
    for p in parts:
        need(
            type(p) is dict
            and set(p) - {"parent", "phase", "window", "dial"} == {"id", "pivot", "drive", "brushes"},
            "Each part needs id, pivot, drive, brushes and optionally parent, phase or window",
        )
        name = text(p["id"], 23, "id")
        need(
            IDENT.fullmatch(name) and name not in names,
            "Invalid or duplicate part " + name,
        )
        need(
            name
            not in {
                "pilot",
                "yard",
                "armr",
                "arml",
                "forearmr",
                "forearml",
                "thighr",
                "thighl",
                "shinr",
                "shinl",
                "bootr",
                "bootl",
                "scene",
                "prefab",
            },
            "Reserved part name " + name,
        )
        names.add(name)
        vector(p["pivot"], "pivot")
        d = p["drive"]
        need(type(d) is list and len(d) == 3, "Drive must be [source, axis, amount]")
        action, axis, amount = d
        one_of(action, SOURCES, "motion")
        need("dial" not in p or "sorter" in design, "Independent dials require a sorting puzzle")
        if "window" in p:
            need(
                (mode in ("latch", "spring") or "sorter" in design or "cart" in design or "sight" in design)
                and action in ("swing", "slide"),
                "A travel window requires a spring, latch, cart, sight or sorter swing or slide",
            )
            span = p["window"]
            need(
                type(span) is list and len(span) == 2,
                "Expected a travel window [start, finish]",
            )
            start, end = (number(t, 0, 1, "travel window fraction") for t in span)
            need(
                end - start >= 0.1 - 1e-12,
                "A travel window must cover at least a tenth of the stroke",
            )
        if "phase" in p:
            need(
                action in ("rock", "sweep", "reciprocate", "stroke"),
                "Phase requires a cyclic follower",
            )
            number(p["phase"], -360, 360, "phase angle")
        if "parent" in p:
            need(
                type(p["parent"]) is str and p["parent"] in moving,
                "Parent must be an earlier moving part",
            )
            need(action != "fixed", "Put rigid attachments on the parent itself")
        if action != "fixed":
            moving.add(name)
        one_of(axis, AXES, "axis")
        number(amount, -720, 720, "amount")
        if mode == "index":
            need(
                action in ("fixed", "spin", "pulse", "swing", "slide"),
                "Unsupported index mechanism",
            )
            if action == "spin":
                need(
                    amount == int(amount),
                    "Index ratios must return to the same angle after four steps",
                )
        if action in ("roll", "steer", "crank"):
            need(mode == "ride", "Wheel and steering drives require ride mode")
        if action == "roll":
            number(amount, 0.08, 1.2, "wheel radius")
            need(axis == "z", "Ride wheels must be Z-axle")
        elif action in TRANSLATIONS:
            number(amount, -1.5, 1.5, "slide distance")
            need(
                action == "slide" or mode == "toggle",
                "Cyclic translation requires a toggle",
            )
        elif action in ROCKERS:
            need(mode == "toggle", "Cyclic rotation requires a toggle")
        elif action == "fixed":
            need(amount == 0, "Fixed amount must be zero")
        elif action in ("spin", "crank"):
            number(amount, -12, 12, "speed ratio")
        need(action == "fixed" or abs(amount) >= 0.01, "Motion is too small")
        drives.append(action)
        ops = p["brushes"]
        need(type(ops) is list and 1 <= len(ops) <= 200, "Bad brush count for " + name)
        if action != "fixed":
            moving_count += len(ops)
            need(not site or moving_count <= 128, "Too many moving site brushes")
        for i, b in enumerate(ops):
            count += 1
            limit = SITE_LIMIT if site else LIMIT
            need(count <= limit, f"More than {limit} brushes")
            key = f"{name} brush {i + 1}"
            need(type(b) is list and len(b) >= 3, "Invalid " + key)
            kind, mat, c, *v = b
            one_of(kind, SHAPES, "shape for " + key)
            one_of(mat, MATERIALS, "material for " + key)
            need(i or mat != "cut", "First brush cannot subtract")
            need(
                isinstance(c, str) and re.fullmatch("[0-9a-fA-F]{6}", c),
                "Use six hex digits for " + key,
            )
            need(len(v) == SHAPES[kind], "Wrong number of coordinates for " + key)
            for x in v:
                number(x, -3, 3, key)
            if kind == "box":
                for x in v[3:]:
                    number(x, 0.016, 3, key + " extent")
            else:
                number(v[-1], 0.008, 1.5, key + " radius")
                if kind in ("rod", "bar"):
                    need(math.dist(v[:3], v[3:6]) >= 0.016 - 1e-10, "Short " + key)
            size = bounds(b)
            need(
                all(a >= -3.1 and b <= 3.1 for a, b in size),
                "Outside bake volume. " + key,
            )
            cost += math.prod(max(0.016, b - a) for a, b in size)
    need(cost <= 8, "Voxel operation volume exceeds budget")
    need(
        "fixed" in drives and any(x != "fixed" for x in drives),
        "Provide a fixed body and a moving part",
    )
    if mode == "ride":
        need(drives.count("roll") >= 2, "Ride needs at least two rolling wheels")
    if "footrests" in design:
        from .fit import driver_feet

        need(mode == "ride" and "steer" in drives, "Fixed footrests require a steerable ride")
        driver_feet(design)
    if mode == "index" and "sight" not in design:
        need(
            any(p["drive"][0] == "spin" and p["drive"][2] % 2 for p in parts),
            "Use an odd spin ratio to show four different positions",
        )
    if mode in ("spring", "latch"):
        need(
            any(d in ("swing", "slide") for d in drives),
            "A spring or latch must visibly travel",
        )
    if mode == "toggle":
        need(
            any(d in ("wave", "spin", "swing", *TRANSLATIONS, *ROCKERS) for d in drives),
            "A toggle needs visible motion",
        )
    if "cart" in design:
        from .handbar import grips

        grips(design)
    if "sorter" in design:
        from .markers import dial_rules

        dial_rules(design)
    if "sight" in design:
        from .optics import rules

        rules(design)
    if "alignment" in design:
        from .markers import feasible

        feasible(design)
    need(len(encode(design).encode()) <= 120_000, "Encoded design too large")
    return design


def summary(d):
    boxes = [bounds(b) for p in d["parts"] for b in p["brushes"] if b[1] != "cut"]
    lo = [min(b[i][0] for b in boxes) for i in range(3)]
    hi = [max(b[i][1] for b in boxes) for i in range(3)]
    return dict(
        name=d["name"],
        story=d["story"],
        mode=d["mode"],
        cue=d["cue"],
        parts=len(d["parts"]),
        moving=sum(p["drive"][0] != "fixed" for p in d["parts"]),
        operations=sum(len(p["brushes"]) for p in d["parts"]),
        bounds=[lo, hi],
        size_m=[round(b - a, 3) for a, b in zip(lo, hi, strict=True)],
        **(
            dict(
                placement_scale=d["placement_scale"],
                installed_size_m=[
                    round((b - a) * d["placement_scale"], 3) for a, b in zip(lo, hi, strict=True)
                ],
            )
            if "placement_scale" in d
            else {}
        ),
        design_sha256=digest(encode(d)),
        **(
            {"interaction": "cart"}
            if "cart" in d
            else {"interaction": "sorter"}
            if "sorter" in d
            else {"interaction": "sight"}
            if "sight" in d
            else {}
        ),
    )
