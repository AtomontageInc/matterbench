"""Solid primitives and shared material swatches for the workshop."""

from .design import check, SCHEMA

INK = "192631"
BLACK = "19232a"
IVORY = "ffe4b2"
CHROME = "b7cbd0"
BRASS = "e6a14c"
SEAT = "833e27"
RED = "ef492c"
PALETTES = [
    ("Vermilion", "e64a29", "852d22", "ffc858"),
    ("Lagoon", "159d97", "23545c", "ffad3f"),
    ("Bilberry", "5363c7", "222948", "f8b65b"),
    ("Moss", "719749", "243f3d", "f6c875"),
    ("Ochre", "efa42a", "863c21", "fff6d2"),
    ("Plum", "a34e77", "3c2747", "ffd284"),
    ("Fjord", "3173af", "173552", "bce3d8"),
]


class Part:
    def __init__(
        self,
        parts,
        name,
        pivot=(0, 0, 0),
        drive=("fixed", "z", 0),
        *,
        parent=None,
        phase=None,
        window=None,
    ):
        self.ops = []
        parts.append(
            {
                "id": name,
                "pivot": list(pivot),
                "drive": list(drive),
                "brushes": self.ops,
            }
        )
        if parent is not None:
            parts[-1]["parent"] = parent
        if phase is not None:
            parts[-1]["phase"] = phase
        if window is not None:
            parts[-1]["window"] = list(window)

    def brush(self, kind, mat, c, *v):
        self.ops.append([kind, mat, c, *[round(x, 5) for x in v]])

    def box(self, c, pos, size, m="steel"):
        self.brush("box", m, c, *pos, *size)

    def rod(self, c, a, b, r, m="steel"):
        self.brush("rod", m, c, *a, *b, r)

    def bar(self, c, a, b, r, m="steel"):
        self.brush("bar", m, c, *a, *b, r)

    def ball(self, c, pos, r, m="steel"):
        self.brush("ball", m, c, *pos, r)

    def disc(self, c, x, y, z, r, w, m="steel"):
        self.rod(c, (x, y, z - w / 2), (x, y, z + w / 2), r, m)

    def rim(self, c, x, y, z, r, w, t, m="steel"):
        self.disc(c, x, y, z, r, w, m)
        self.disc("000000", x, y, z, r - t, w + 0.025, "cut")

    def drum(self, c, x, y, z, r, h, m="steel"):
        self.rod(c, (x, y - h / 2, z), (x, y + h / 2, z), r, m)


def design(title, story, mode, cue, rate, parts, seat=(0, 0, 0)):
    return check(
        dict(
            schema=SCHEMA,
            name=title,
            story=story,
            mode=mode,
            cue=cue,
            rate=rate,
            parts=parts,
            seat=list(seat),
        )
    )
