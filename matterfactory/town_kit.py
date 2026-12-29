"""Meter-based construction helpers for the MatterLibrary town collection.

Model-space units stay explicit. A child always uses the same scale as its parent.
The usual MatterFactory compiler validates, inspects and archives each result.
"""

from dataclasses import dataclass
from functools import lru_cache
from math import ceil, cos, sin, tau
import re

from .components import Part, design
from .design import SITE, TRANSLATIONS, check, need

IRON = "293440"
COPPER = "c47838"
GOLD = "f2b445"
IVORY = "fff0c8"
OAK = "925331"
BARK = "593622"
PINE = "cf8951"
TEAL = "147675"
RED = "be4330"
GLASS = "7abcd1"
CHARCOAL = "26252b"
TINTS = {
    "red": "b64036",
    "blue": "3869ac",
    "pink": "e883a0",
    "green": "487f62",
    "black": "424150",
    "white": "f0e2c7",
    "gold": "d89227",
    "purple": "794c95",
}


class PaintSample(str):
    """Trace a controllable finish into derived swatches when exporting a configurator."""

    def __new__(cls, value, ramp=bytes(range(256))):
        sample = super().__new__(cls, value)
        sample.ramp = ramp
        return sample


def color(value):
    need(isinstance(value, str), "Use a color name or six hex digits")
    s = value.lower().removeprefix("#")
    s = TINTS.get(s, s)
    need(re.fullmatch(r"[a-f0-9]{6}", s), "Use a color name or six hex digits")
    return value if isinstance(value, PaintSample) and s == value else s


@lru_cache(maxsize=256)
def shade_ramp(values, lightness):
    return bytes(round(a + lightness * (255 - a if lightness > 0 else a)) for a in values)


def tone(c, lightness):
    # Positive lightness blends with white. Negative values blend with black.
    value = shade_ramp(bytes.fromhex(c), lightness).hex()
    if isinstance(c, PaintSample):
        return PaintSample(value, shade_ramp(c.ramp, lightness))
    return value


@dataclass(frozen=True)
class Plan:
    key: str
    family: str
    scale: float
    recipe: dict
    settings: dict
    tags: tuple
    # In metres at installed scale. Positive Z faces the visitor at the entrance.
    anchors: dict

    def metadata(self):
        return dict(
            id=self.key,
            family=self.family,
            scale=self.scale,
            settings=self.settings,
            name=self.recipe["name"],
            tags=self.tags,
            anchors_m=self.anchors,
        )


class Section(Part):
    def block(self, c, x, y, z, w, h, d, m="wood"):
        self.box(c, (x, y + h / 2, z), (w, h, d), m)

    def post(self, c, x, y, z, r, h, m="wood"):
        self.drum(c, x, y + h / 2, z, r, h, m)

    def ring(self, c, x, y, z, r, h, wall, m="brick"):
        self.post(c, x, y, z, r, h, m)
        self.post("000000", x, y - 0.025, z, r - wall, h + 0.05, "cut")

    def cut(self, x, y, z, w, h, d):
        self.block("000000", x, y, z, w, h, d, "cut")

    def line(self, c, a, b, r, m="wood"):
        self.rod(c, a, b, r, m)

    def field(self, c, x, y, z, r, n=5):
        """A notched textile pennant with an inset chevron on a mounted mast."""
        self.post(BARK, x, y, z, 0.082, r + 0.18)
        self.ball(GOLD, (x, y + r + 0.18, z), 0.13, "bronze")
        self.block(c, x + 0.54, y + r - 0.48, z, 1.08, 0.64, 0.14, "fabric")
        self.block(IVORY, x + 0.23, y + r - 0.48, z, 0.148, 0.64, 0.164, "fabric")
        if n > 4:
            for a in (0, 0.42):
                self.block(c, x + 1.23, y + r - 0.48 + a, z, 0.32, 0.22, 0.14, "fabric")


class Kit:
    def __init__(self):
        self.parts = []
        self.anchors = {}

    def part(self, name, *args, **kwargs):
        return Section(self.parts, name, *args, **kwargs)

    def mark(self, name, x, y, z):
        need(name not in self.anchors, "Duplicate landmark")
        self.anchors[name] = [round(v, 5) for v in (x, y, z)]

    def finish(
        self, key, family, name, story, settings, tags, *, scale=1, mode="latch", cue="bell", rate=0.52
    ):
        # Normalize only at the boundary. All subtractive brushes and travel
        # distances use the same factor. No clipping, independent axis scaling
        # or changes to the untrusted design limits.
        need(scale == 1 or 2 <= scale <= 10, "Invalid placement scale")

        def shrink(v):
            return round(v / scale, 6)

        for part in self.parts:
            part["pivot"] = [shrink(v) for v in part["pivot"]]
            if part["drive"][0] in TRANSLATIONS:
                part["drive"][2] = shrink(part["drive"][2])
            for b in part["brushes"]:
                b[3:] = [shrink(v) for v in b[3:]]
        prefix = f"Install at {scale:g}x. " if scale != 1 else ""
        if scale == 1:
            d = design(name, story, mode, cue, rate, self.parts)
        else:
            d = check(
                dict(
                    schema=SITE,
                    placement_scale=scale,
                    name=name,
                    story=prefix + story,
                    mode=mode,
                    cue=cue,
                    rate=rate,
                    seat=[0, 0, 0],
                    parts=self.parts,
                )
            )
        return Plan(key, family, scale, d, settings, tuple(tags), self.anchors)


def gable(p, x, y, z, w, d, rise, roof, wall, *, courses=6, material="mortar", overhang=0.34):
    """Open rafters under a stepped roof, bearing gables only at each end."""
    step = rise / courses
    for i in range(courses):
        width = w * (1 - (i + 0.55) / courses)
        if width > 0.15:
            for side in (-1, 1):
                p.block(
                    wall, x, y + i * step, z + side * (d / 2 - 0.116), width, step + 0.03, 0.225, material
                )
        for side in (-1, 1):
            p.block(
                tone(roof, 0.085 * (i % 2)),
                x + side * (width / 2 + 0.088),
                y + i * step,
                z,
                w / (2 * courses) + (0.31 if i else overhang * 2),
                step + 0.14,
                d + 2 * overhang,
                "ceramic",
            )
    p.block(tone(roof, -0.23), x, y + rise + 0.02, z, 0.49, 0.21, d + 2 * overhang + 0.2, "ceramic")
    for side in (-1, 1):
        p.block(BARK, x + side * w / 2, y - 0.14, z, 0.27, 0.25, d + overhang * 2 + 0.08)


def thatch(p, x, y, z, radius, rise, n=7):
    """Overlapping courses with an open, hollow underside."""
    for i in range(n):
        y0 = y + rise * i / n
        r = radius * (1 - i / (n + 0.5))
        c = ("b16c29", "db9d40", "c58834", "e1ad51")[i % 4]
        if r > radius / n + 0.36:
            p.ring(c, x, y0, z, r, rise / n + 0.07, radius / n + 0.21, "vegetation")
        else:
            p.post(c, x, y0, z, r, rise / n + 0.07, "vegetation")
    p.post(BARK, x, y + rise - 0.08, z, 0.155, 0.38)


def table(p, x, y, z, w=1.95, d=0.84):
    for sx in (-1, 1):
        p.block(BARK, x + sx * (w / 2 - 0.208), y, z, 0.21, 0.76, d - 0.19)
    p.block(PINE, x, y + 0.74, z, w, 0.16, d)
    p.post(TEAL, x - 0.44, y + 0.9, z, 0.14, 0.29, "ceramic")
    p.post(IVORY, x + 0.27, y + 0.9, z, 0.223, 0.14, "ceramic")
    p.ball(RED, (x + 0.27, y + 1.106, z), 0.132, "fruit")


def roof_hip(p, x, y, z, w, d, h, c, n=5):
    for j in range(n):
        f = 1 - 0.86 * j / n
        p.block(tone(c, 0.09 * (j % 2)), x, y + h * j / n, z, w * f, h / n + 0.04, d * f, "ceramic")
    p.block(tone(c, -0.2), x, y + h, z, w * 0.23, 0.17, d * 0.23, "ceramic")


def stair(p, x, y, z, height, run, width, *, axis="x", direction=1, shade=OAK, material="wood", steps=None):
    """The supplied point is the lower threshold. Treads meet an upper landing."""
    n = steps or ceil(height / 0.22)
    for i in range(n):
        t = direction * (i + 0.5) * run / n
        along = run / n + 0.008
        a, b = (along, width) if axis == "x" else (width, along)
        p.block(
            tone(shade, 0.085 * (i % 2)),
            x + (t if axis == "x" else 0),
            y + height * i / n,
            z + (t if axis == "z" else 0),
            a,
            height / n,
            b,
            material,
        )
    for side in (-1, 1):
        u = side * (width / 2 - 0.125)
        x0, z0 = (x, z + u) if axis == "x" else (x + u, z)
        p.line(
            tone(shade, -0.29),
            (x0, y + 0.016, z0),
            (
                x0 + (direction * run if axis == "x" else 0),
                y + height - 0.14,
                z0 + (direction * run if axis == "z" else 0),
            ),
            0.143,
            material,
        )


def circle(n, r, x=0, z=0):
    for j in range(n):
        yield x + r * cos(tau * j / n), z + r * sin(tau * j / n)
