"""An offline, self-contained configurator for the 372 building layouts.

The programmatic compiler expands every layout here. The browser only picks
known assemblies and substitutes six-digit swatches in two serialized texts.
It never evaluates recipe content or turns a user's string into Lua.
"""

from base64 import b64encode
from copy import deepcopy
from functools import lru_cache
import gzip
from pathlib import Path
from tempfile import TemporaryDirectory

from . import compiler
from .design import HERE, digest, encode, need
from .frames import framing
from .sfx import palette, sounds
from .town import deliver, layouts, make
from .town_kit import PaintSample, TINTS


LABELS = {
    "fort-medieval": "Medieval",
    "fort-colonial": "Colonial",
    "fort-tribal": "Tribal hill fort",
    "fort-adobe": "Adobe",
    "cottage": "Cottage",
    "garden": "Tile garden",
    "apartments": "Apartments",
    "bakery": "Bakery",
}
TEMPLATE = "@@KEY@@"
WEB = HERE / "web"


def base64(data):
    return b64encode(data).decode("ascii")


def compressed(data):
    return base64(gzip.compress(encode(data).encode(), compresslevel=5, mtime=0))


def template(plan):
    """Keep paint distinct from equally coloured wood, clothing and fixed accents."""
    need(plan.key in LABELS, "Choose a building")
    settings = {k: v for k, v in plan.settings.items() if k not in ("style", "color")}
    probe = make(plan.key, **settings, color=PaintSample("5d77ab")).recipe
    d = plan.recipe
    recipe = deepcopy(d)
    swatches = {}
    for part, comp in zip(recipe["parts"], probe["parts"], strict=True):
        need(part["id"] == comp["id"], "Paint cannot rearrange parts")
        for a, b in zip(part["brushes"], comp["brushes"], strict=True):
            need(a[:2] == b[:2] and a[3:] == b[3:], "Paint cannot change construction")
            if isinstance(b[2], PaintSample):
                key = (a[2], b[2].ramp)
                i = swatches.setdefault(key, len(swatches))
                a[2] = f"@{i}@"
            else:
                need(a[2] == b[2], "Untracked tint")
    need(swatches, "A building needs a wall finish")
    frame = framing(d)
    spec = compiler.controller_spec(recipe)
    return dict(
        params=settings,
        scale=plan.scale,
        swatches=[(c, base64(r)) for c, r in swatches],
        recipe=encode(recipe),
        suffix=compiler.key_suffix(d, frame),
        lua=compiler.recipe_script(spec, TEMPLATE, frame),
    )


@lru_cache(maxsize=3)
def effects(names):
    # Share a deterministic example set across colourways using the same cue.
    d = make(names).recipe
    with TemporaryDirectory(prefix="town-sound-") as tmp:
        folder = Path(tmp)
        sounds(d, folder, int(digest(encode(palette(d)))[:6], 16))
        return {p.name: base64(p.read_bytes()) for p in sorted(folder.glob("*.ogg"))}


def sheet(key):
    base = make(key)
    d = base.recipe
    code = compiler.source(d)
    label = compiler.key(d)
    shared = {
        name: source.replace(label, TEMPLATE) for name, source in code.items() if name != "MF Recipe.lua"
    }
    # Both the cue and the mechanism must agree before styles can share effects.
    model = next(k for k in LABELS if palette(make(k).recipe) == palette(d))
    variants = []
    for plan in layouts(key):
        need(
            palette(plan.recipe) == palette(d)
            and all(plan.recipe[n] == d[n] for n in ("mode", "cue", "rate")),
            "Unexpected control variation",
        )
        variants.append(template(plan))
    return dict(
        label=LABELS[key],
        name=d["name"],
        defaults=base.settings,
        n=len(variants),
        pack=compressed(dict(variants=variants, shared=shared, audio=effects(model))),
    )


def page(keys=None):
    records = {k: sheet(k) for k in keys or LABELS}
    data = encode(dict(styles=records, order=list(records), tints=TINTS)).replace("<", "\\u003c")
    source = (WEB / "town.html").read_text()
    files = {
        "MARK": base64((HERE.parent / "matterbench/web/library-mark.svg").read_bytes()),
        "WORDMARK": base64((HERE / "log_assets/virtual-matter.webp").read_bytes()),
        "STYLE": (WEB / "town.css").read_text(),
        "SELECTION": data,
        "VOLUME": (WEB / "volume.js").read_text(),
        "TOWN": (WEB / "town.js").read_text(),
    }
    for key, value in files.items():
        marker = "@@" + key + "@@"
        need(source.count(marker) == 1, "Missing editor field " + key)
        source = source.replace(marker, value)
    return source


def write_editor(dest):
    dest = Path(dest).expanduser().absolute()
    need(dest.suffix == ".html" and dest.parent.is_dir() and not dest.exists(), "Choose a new .html file")
    html = page()
    with deliver(dest) as staged:
        staged.write_text(html, encoding="utf-8")
        need(digest(staged.read_bytes()) == digest(html), "Incomplete editor")
    return {"editor": dest.as_uri(), "sha256": digest(html), "styles": list(LABELS)}
