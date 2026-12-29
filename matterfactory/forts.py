"""Parametric, whole-courtyard forts. All dimensions below are installed metres."""

from dataclasses import dataclass
from math import ceil, cos, sin, tau

from .design import need
from .town_kit import (
    BARK,
    COPPER,
    GOLD,
    IRON,
    IVORY,
    OAK,
    PINE,
    TEAL,
    Kit,
    color,
    gable,
    roof_hip,
    stair,
    table,
    thatch,
    tone,
)


@dataclass(frozen=True)
class Style:
    title: str
    shell: str
    trim: str
    roof: str
    crest: str
    material: str
    gate: str
    tower: str
    hall: str
    tags: tuple
    hint: str


STYLES = {
    "medieval": Style(
        "Greywater Keep",
        "969498",
        "d4c7af",
        "49546b",
        "b12932",
        "brick",
        "grille",
        "round",
        "gable",
        ("medieval", "stone", "castle", "portcullis", "great hall"),
        "Hoist the iron portcullis. Follow the stair along the right wall, ring the bell or step into the timber hall.",
    ),
    "colonial": Style(
        "Harbour Battery",
        "f0d7a3",
        "fff2ce",
        "ad412c",
        "176c73",
        "mortar",
        "double",
        "lantern",
        "arcade",
        ("colonial", "coastal", "plaster", "red tile", "bastion", "barracks"),
        "Unbolt the pair of sea-green doors. Walk the embrasures, then look behind the arched loggia for the officer's table.",
    ),
    "tribal": Style(
        "Cedar Hill Fort",
        "97542d",
        "edb360",
        "bf7c36",
        "127d77",
        "wood",
        "palisade",
        "lookout",
        "roundhouse",
        ("tribal", "fictional", "timber", "palisade", "roundhouse", "thatch"),
        "Slide the two bound timber screens apart. Visit the roundhouse hearth and climb up to the watch deck. A fictional hill community.",
    ),
    "adobe": Style(
        "Sunwell Citadel",
        "c7794e",
        "f3c68a",
        "984b30",
        "137d91",
        "brick",
        "double",
        "stepped",
        "canopy",
        ("desert", "adobe", "kasbah", "earth", "courtyard", "terrace"),
        "Draw back the latch and enter the shaded courtyard. Find the fountain, roof terrace and storage jars. Climb the stair to the roof walk.",
    ),
}
WALK = 3.35
WIDTHS = (16, 18, 20, 22)
DEPTHS = (16, 18, 20)
TOWER_SITES = ((-1, 1), (1, 1), (1, -1), (-1, -1))


class Fort(Kit):
    def __init__(self, style, width, depth, towers, tint):
        super().__init__()
        need(isinstance(style, str) and style in STYLES, "Unknown fort style")
        need(type(width) is int and width in WIDTHS, "Choose width 16, 18, 20 or 22 metres")
        need(type(depth) is int and depth in DEPTHS, "Choose depth 16, 18 or 20 metres")
        need(type(towers) is int and 0 <= towers <= 4, "Choose zero to four corner towers")
        self.s = STYLES[style]
        self.tint = self.s.shell if tint is None else color(tint)
        self.w, self.d = width / 2, depth / 2
        self.towers = TOWER_SITES[:towers]
        self.style = style
        self.trim = self.s.trim if tint is None else tone(self.tint, 0.52)
        self.mat = self.s.material
        self.settings = dict(style=style, width=width, depth=depth, towers=towers, color=self.tint)

    def tower(self, i, sx, sz):
        x, z = (self.w - 0.60) * sx, (self.d - 0.60) * sz
        p = self.part("tower_" + str(i + 1), (x, 0, z))
        c, m, t = self.tint, self.mat, self.trim
        typ = self.s.tower
        self.mark("tower_" + str(i + 1), x, 0, z)
        if typ == "round":
            # The plinth and the inclined battlement lip are hollow too.
            p.ring(tone(c, -0.24), x, 0, z, 2.14, 0.42, 0.65)
            p.ring(c, x, 0.39, z, 2.0, 5.55, 0.42)
            for y in (0.63, 2.91, 5.49):
                p.ring(tone(c, 0.18), x, y, z, 2.058, 0.18, 0.51)
            p.ring(t, x, 5.91, z, 2.16, 0.31, 0.52)
            p.post(BARK, x, WALK - 0.22, z, 1.71, 0.22)
            p.post(OAK, x, -0.158, z, 1.71, 0.183)
            p.post(OAK, x, 6.19, z, 2.18, 0.19)
            for k in range(8):
                u, v = x + 1.93 * cos(k * tau / 8), z + 1.93 * sin(k * tau / 8)
                p.block(tone(c, 0.05 * (k % 2)), u, 6.36, v, 0.677, 0.75, 0.66, m)
                p.block(t, u, 7.08, v, 0.745, 0.16, 0.729, m)
            for h in (1.43, 4.52):
                p.cut(x, h - 0.41, z, 0.28, 1.12, 4.52)
                p.cut(x, h + 0.16, z, 0.81, 0.21, 4.54)
                p.cut(x + sx * 1.72, h - 0.4, z, 1.1, 1.18, 0.26)
            for j in range(5):
                p.block(
                    tone(c, -0.16),
                    x + sx * 0.62 * (1 if j % 2 else -1),
                    0.98 + j * 0.91,
                    z + sz * 1.93,
                    0.52,
                    0.217,
                    0.151,
                    m,
                )
        elif typ == "lookout":
            # Lashed diagonal struts below an open thatched lookout.
            for axis in (0, 1):
                for j in range(7):
                    u = j * 0.482 - 1.446
                    xx, zz = (x + u, z + sz * 1.43) if axis else (x + sx * 1.43, z + u)
                    p.post(tone(c, 0.061 * (j % 3)), xx, 0, zz, 0.265, 3.124)
                for y in (0.478, 2.369):
                    p.block(
                        t,
                        x if axis else x + sx * 1.68,
                        y,
                        z + sz * 1.68 if axis else z,
                        3.548 if axis else 0.223,
                        0.184,
                        0.223 if axis else 3.548,
                        "fabric",
                    )
            p.block(c, x - sx * 1.639, 0, z + sz * 0.6, 0.914, 3.246, 0.421)
            p.block(c, x + sx * 0.6, 0, z - sz * 1.639, 0.421, 3.246, 0.914)
            for a in (-1, 1):
                for b in (-1, 1):
                    xx, zz = x + a * 1.43, z + b * 1.43
                    p.post(tone(c, -0.24), xx, 0, zz, 0.21, 5.98)
                    for y in (2.84, 5.42):
                        p.post(t, xx, y, zz, 0.253, 0.22, "fabric")
                p.line(OAK, (x - 1.39, 0.31, z + 1.43 * a), (x + 1.39, 3.04, z + 1.43 * a), 0.114)
                p.line(PINE, (x + 1.39, 0.31, z + 1.43 * a), (x - 1.39, 3.04, z + 1.43 * a), 0.115)
            p.block(OAK, x, 3.054, z, 3.9, 0.296, 3.9)
            p.block(OAK, x, -0.145, z, 3.47, 0.176, 3.47)
            self.anchors["tower_" + str(i + 1)][2] -= sz * 0.75
            p.block(t, x, WALK + 0.64, z + sz * 1.53, 3.35, 0.2, 0.208)
            p.block(t, x + sx * 1.53, WALK + 0.64, z, 0.208, 0.2, 3.35)
            p.block(BARK, x, 5.78, z, 3.44, 0.22, 3.44)
            thatch(p, x, 5.97, z, 2.55, 1.88, 6)
            # Firewood stacked under the deck with open ends.
            for j in range(3):
                p.line(PINE, (x - 0.96, 0.19 + 0.34 * j, z), (x + 0.96, 0.19 + 0.34 * j, z), 0.181)
            return
        else:
            # Square towers with livable lower and upper chambers.
            p.block(tone(c, -0.31), x, 0, z, 4.11, 0.48, 4.11, m)
            p.block(c, x, 0.44, z, 3.84, 5.52, 3.84, m)
            p.block(t, x, 0.64, z, 3.99, 0.22, 3.99, m)
            p.block(t, x, 3.07, z, 3.98, 0.31, 3.98, m)
            p.cut(x, -0.08, z, 3, 6.24, 3)
            p.block(OAK, x, WALK - 0.19, z, 3.16, 0.19, 3.16)
            p.block(OAK, x, -0.154, z, 3.233, 0.178, 3.233)
            p.block(t, x, 5.94, z, 4.15, 0.32, 4.15, m)
            for y in (1.11, 4.31):
                p.cut(x, y, z, 0.71, 0.98, 4.34)
                p.cut(x + sx * 1.79, y, z, 0.84, 1.03, 0.66)
                p.block(t, x, y - 0.15, z + sz * 1.929, 1.12, 0.18, 0.44, m)
                if typ == "lantern":
                    for side in (-1, 1):
                        p.block(self.s.crest, x + 0.61 * side, y, z + sz * 1.977, 0.43, 1.06, 0.144)
                    p.block(BARK, x, y, z + sz * 1.86, 0.165, 0.98, 0.15)
            if typ == "lantern":
                roof_hip(p, x, 6.24, z, 4.72, 4.72, 1.24, self.s.roof, 5)
                p.post(IVORY, x, 7.47, z, 0.45, 0.58, "mortar")
                p.post(TEAL, x, 8.02, z, 0.62, 0.18, "copper")
                p.ball(GOLD, (x, 8.26, z), 0.21, "bronze")
            else:
                p.block(c, x, 6.24, z, 3.79, 0.31, 3.79, m)
                p.cut(x, 6.21, z, 2.91, 0.73, 2.91)
                for side in (-1, 1):
                    for sign in (-1, 1):
                        a, b = x + side * 1.55, z + sign * 1.55
                        p.block(c, a, 6.41, b, 0.698, 0.78, 0.698, m)
                        p.block(t, a, 7.14, b, 0.54, 0.24, 0.54, m)
                    for j in (-1, 0, 1):
                        p.block(BARK, x + j * 0.96, 5.54, z + side * 1.96, 0.21, 0.21, 0.82)
                for j in range(-2, 3):
                    p.block(self.s.crest, x + j * 0.525, 3.448, z + sz * 1.949, 0.25, 0.25, 0.17, "ceramic")
        # Ground doors from the yard, and two upper portals between adjoining walks.
        p.cut(x - sx * 1.59, -0.09, z - sz * 0.861, 1.91, 2.47, 1.284)
        p.cut(x - sx * 1.64, WALK, z - sz * 0.15, 1.76, 2.17, 1.56)
        p.cut(x - sx * 0.15, WALK, z - sz * 1.64, 1.56, 2.17, 1.76)
        p.block(BARK, x - sx * 1.784, 2.315, z - sz * 0.841, 0.55, 0.213, 1.73)
        p.block(PINE, x + sx * 1.05, 0, z + sz * 0.59, 0.54, 0.50, 1.38)
        p.block(BARK, x + sx * 1.05, 0.5, z + sz * 0.59, 0.62, 0.16, 1.44)
        if i < 2 and typ != "lantern":
            p.field(self.s.crest, x - 0.25, 6.18, z + 0.19, 2.48, 4)

    def span(self, p, side, start, end):
        # Local U runs along the wall. Positive V faces outward. The catwalk
        # hangs inside the wall, terminating at the tower's upper portal.
        axis, sign = side
        front = axis == "z"

        def pos(u, v):
            return (u, sign * (self.d + v)) if front else (sign * (self.w + v), u)

        def block(c, u, y, v, w, h, d, m):
            x, z = pos(u, v)
            p.block(c, x, y, z, w if front else d, h, d if front else w, m)

        length = end - start
        mid = start + length / 2
        m, c, t = self.mat, self.tint, self.trim
        tribal = self.s.tower == "lookout"
        # Wall built through its core. Two edge courses step out at the footing.
        if tribal:
            block(tone(c, -0.16), mid, 0, 0, length, 3.37, 0.28, m)
            n = ceil(length / 0.59)
            for j in range(n):
                u = start + length * (j + 0.5) / n
                x, z = pos(u, 0.035)
                p.post(tone(c, (j % 4 - 1.5) * 0.064), x, 0, z, 0.314, 4.07 + 0.13 * (j % 3))
            for y in (0.66, 2.81, 3.83):
                block(t if y != 2.81 else BARK, mid, y, 0.272, length, 0.171, 0.229, "wood")
        else:
            block(c, mid, 0, 0, length, 3.39, 0.656, m)
            block(tone(c, -0.245), mid, 0, 0, length, 0.47, 0.89, m)
            block(t, mid, 3.075, 0, length, 0.303, 0.85, m)
            block(c, mid, 3.35, 0.085, length, 0.483, 0.518, m)
            n = ceil(length / (1.37 if self.style == "medieval" else 1.96))
            for j in range(n):
                u = start + length * (j + 0.5) / n
                block(c, u, 3.76, 0.085, length / n * 0.62, 0.521, 0.518, m)
                block(t, u, 4.26, 0.085, length / n * 0.62 + 0.074, 0.16, 0.585, m)
            if self.style == "medieval":
                for j in range(ceil(length / 2.5)):
                    u = start + length * (j + 0.5) / ceil(length / 2.5)
                    block(tone(c, -0.17), u, 1.04 + (j % 3) * 0.51, 0.319, 0.73, 0.302, 0.146, m)
            elif self.style == "colonial":
                # Broad buttresses and real sight openings above the gun deck.
                for j in range(ceil(length / 4)):
                    u = start + length * (j + 0.5) / ceil(length / 4)
                    block(tone(c, -0.21), u, 0.39, 0.39, 0.84, 2.06, 0.58, m)
                    block(t, u, 2.44, 0.39, 0.955, 0.24, 0.65, m)
            else:
                block(self.s.crest, mid, 2.784, 0.32, length, 0.174, 0.14, "ceramic")
        block(OAK, mid, WALK - 0.222, -0.779, length, 0.222, 1.29, "wood")
        for j in range(ceil(length / 3.46)):
            x, z = pos(start + (j + 0.5) * length / ceil(length / 3.46), -0.28)
            a, b = pos(start + (j + 0.5) * length / ceil(length / 3.46), -1.23)
            p.line(BARK, (x, 2.16, z), (a, 3.08, b), 0.137)

    def walls(self):
        for sz in (-1, 1):
            p = self.part("curtain_n" if sz < 0 else "curtain_s", (0, 0, sz * self.d))
            left = -self.w + (2.25 if (-1, sz) in self.towers else -0.29)
            right = self.w - (2.25 if (1, sz) in self.towers else -0.29)
            if sz < 0:
                self.span(p, ("z", sz), left, right)
            else:
                self.span(p, ("z", sz), left, -2.14)
                p = self.part("curtain_se", (self.w / 2, 0, sz * self.d))
                self.span(p, ("z", sz), 2.14, right)
        for sx in (-1, 1):
            p = self.part("curtain_w" if sx < 0 else "curtain_e", (sx * self.w, 0, 0))
            lo = -self.d + (2.25 if (sx, -1) in self.towers else -0.291)
            hi = self.d - (2.25 if (sx, 1) in self.towers else -0.291)
            self.span(p, ("x", sx), lo, hi)
        p = self.part("stair", (self.w - 2, 0, 0))
        # Rise inside the catwalk edge, then meet it on a wide turn landing.
        z = self.d - 3.64
        x = self.w - 2.25
        stair(p, x, 0, z, WALK, 5.52, 1.39, axis="z", direction=-1, steps=16)
        p.block(OAK, x + 0.187, WALK - 0.22, z - 6.19, 1.91, 0.22, 1.37)
        for sign in (-1, 1):
            p.block(BARK, x + sign * 0.526, 0, z - 6.53, 0.237, WALK - 0.21, 0.237)
        p.line(PINE, (x - 0.63, 0.87, z), (x - 0.63, WALK + 0.77, z - 5.52), 0.097)
        for a in (0, 0.5, 1):
            p.post(BARK, x - 0.63, a * WALK, z - 5.52 * a, 0.108, 0.9)
        self.mark("stairs", x, 0, z + 0.55)
        self.mark("landing", x, WALK, z - 6.19)

    def entry(self):
        z = self.d
        self.mark("gateway", 0, 0, z)
        self.mark("approach", 0, 0, z + 4)
        self.mark("courtyard", 0, 0, 0.4)
        p = self.part("gatehouse", (0, 0, z))
        c, m, t = self.tint, self.mat, self.trim
        grille = self.s.gate == "grille"
        timber = self.s.gate == "palisade"
        for side in (-1, 1):
            x = side * 2.365
            p.block(tone(c, -0.2), x, 0.0, z, 0.79, 4.87, 1.158, m)
            for y in (0.16, 2.77, 4.68):
                p.block(t, x, y, z, 0.911, 0.217, 1.346, m)
            if not timber:
                for i in range(5):
                    p.block(tone(t, -0.072 * (i % 2)), x, 0.384 + 0.47 * i, z + 0.554, 0.75, 0.41, 0.224, m)
            else:
                p.post(tone(c, -0.39), x, 0, z + 0.49, 0.28, 5.25)
            for y in (1.87, 2.312):
                p.block(IRON, x, y, z + 0.772, 0.385, 0.149, 0.38, "steel")
            p.block("ffb443", x, 2.012, z + 0.811, 0.271, 0.317, 0.234, "ceramic")
            p.post(BARK, x, 4.85, z, 0.107, 1.76)
            p.block(self.s.crest, x, 4.59, z + 0.72, 0.64, 1.93, 0.15, "fabric")
            p.block(GOLD, x, 5.21, z + 0.806, 0.642, 0.19, 0.143, "fabric")
            p.line(OAK, (x, 6.45, z), (x, 6.45, z + 0.79), 0.109)
        # Clear passage of 3.8 by 3.05 m, plus a covered through walk.
        p.block(BARK, 0, 3.055, z - 0.405, 4.45, 0.296, 2.065)
        p.block(PINE, 0, WALK, z - 1.42, 4.82, 0.748, 0.17)
        p.block(OAK, 0, 3.184, z - 0.51, 4.66, 0.166, 1.576)
        if grille:
            p.block(tone(c, -0.25), 0, 3.34, z + 0.349, 4.173, 2.822, 0.411, m)
            for i in range(-3, 4):
                p.block(t, i * 0.653, 6.135, z + 0.355, 0.55, 0.56, 0.63, m)
            p.block(t, 0, 5.915, z + 0.373, 4.75, 0.243, 0.655, m)
            # Pulleys and weight channels sit beside the grille, in front of the stone.
            for k in (-1, 1):
                p.block(IRON, k * 1.842, 0.1, z + 0.61, 0.185, 5.81, 0.18, "steel")
                p.disc(GOLD, k * 1.633, 5.666, z + 0.638, 0.247, 0.196, "bronze")
            p.disc(self.s.crest, 0, 5.042, z + 0.617, 0.576, 0.193, "ceramic")
            p.block(GOLD, 0, 4.627, z + 0.714, 0.178, 0.842, 0.151, "bronze")
            p.block(GOLD, 0, 4.962, z + 0.714, 0.791, 0.174, 0.151, "bronze")
            gate = self.part("portcullis", (0, 1.63, z + 0.88), ("slide", "y", 3.17), window=(0.11, 1))
            for j in range(-5, 6):
                gate.block(IRON, 0.322 * j, 0.033, z + 0.879, 0.151, 3.195, 0.172, "steel")
            for y in (0.373, 1.67, 2.674, 3.056):
                gate.block("374653", 0, y, z + 0.913, 3.602, 0.18, 0.21, "steel")
                for a in range(-2, 3):
                    gate.disc(COPPER, a * 0.644, y + 0.09, z + 1.04, 0.082, 0.14, "bronze")
            for a in (-1, 1):
                p.block(IRON, a * 1.949, 0.18, z + 0.97, 0.171, 5.88, 0.39, "steel")
                p.block(t, a * 2.001, 0.07, z + 0.991, 0.176, 0.51, 0.47, m)
                p.block(IRON, a * 1.963, 5.403, z + 1.301, 0.271, 0.583, 0.766, "steel")
                p.line("000000", (a * 1.737, 5.695, z + 1.418), (a * 2.176, 5.695, z + 1.418), 0.226, "cut")
            winch = self.part("windlass", (0, 5.695, z + 1.418), ("swing", "x", 545), window=(0.11, 1))
            winch.line(BARK, (-1.999, 5.695, z + 1.418), (1.999, 5.695, z + 1.418), 0.164)
            for a in (-1, 1):
                winch.line(
                    GOLD, (a * 1.679, 5.351, z + 1.418), (a * 1.679, 6.039, z + 1.418), 0.111, "bronze"
                )
        elif timber:
            for a in (-1, 1):
                p.line(OAK, (0, 6.12, z + 0.31), (a * 2.77, 4.65, z + 0.31), 0.212)
                p.line(BARK, (a * 2.365, 2.966, z + 0.392), (a * 2.365, 3.126, z + 0.924), 0.137)
            p.block(BARK, 0, 4.284, z + 0.36, 5.62, 0.31, 0.33)
            p.block(PINE, 0, 3.006, z + 0.892, 8.17, 0.239, 0.23)
            # A flush sill carries both moving leaves over the full stroke.
            p.block(BARK, 0, -0.153, z + 1.162, 8.18, 0.174, 0.479)
            for side in (-1, 1):
                p.block(BARK, side * 2.293, -0.144, z + 0.671, 0.335, 0.167, 0.841)
            p.block(OAK, 0, 4.385, z + 0.334, 0.246, 1.723, 0.21)
            p.disc(self.s.crest, 0, 4.89, z + 0.447, 0.578, 0.236, "wood")
            p.disc(IVORY, 0, 4.89, z + 0.586, 0.333, 0.167, "wood")
            for a in (-1, 1):
                leaf = self.part(
                    "screen_w" if a < 0 else "screen_e", (a, 1.42, z + 1.18), ("slide", "x", 2.012 * a)
                )
                for j in range(6):
                    leaf.post(
                        tone(c, 0.065 * (j % 3)),
                        a * (0.187 + 0.316 * j),
                        0.051,
                        z + 1.18,
                        0.167,
                        2.7 + 0.135 * (j % 2),
                    )
                for y in (0.42, 1.96, 2.206):
                    leaf.block(t, a * 0.978, y, z + 1.306, 1.88, 0.169, 0.181, "fabric")
                leaf.line(BARK, (a * 0.15, 0.27, z + 1.015), (a * 1.81, 2.55, z + 1.015), 0.095)
        else:
            p.block(t, 0, 3.34, z + 0.311, 4.064, 1.13, 0.636, m)
            if self.style == "adobe":
                for j in range(-3, 4):
                    p.block(tone(c, -0.1), j * 0.602, 4.44, z + 0.168, 0.352, 0.705, 0.806, m)
                    p.block(BARK, j * 0.602, 3.445, z + 0.31, 0.19, 0.198, 1.09)
                p.block(self.s.crest, 0, 3.916, z + 0.612, 4.13, 0.27, 0.15, "ceramic")
            else:
                p.block(t, 0, 4.458, z + 0.238, 4.68, 1.041, 0.658, m)
                roof_hip(p, 0, 5.47, z - 0.21, 4.63, 2.49, 1.18, self.s.roof, 5)
                for side in (-1, 1):
                    p.block(t, side * 1.802, 2.863, z + 0.24, 0.49, 0.21, 0.804, m)
                p.disc(self.s.crest, 0, 3.944, z + 0.659, 0.447, 0.187, "ceramic")
                for a in (-1, 1):
                    p.line(
                        IVORY,
                        (-0.23, 3.94 - a * 0.25, z + 0.746),
                        (0.23, 3.94 + a * 0.25, z + 0.746),
                        0.076,
                        "ceramic",
                    )
            for a in (-1, 1):
                # Each leaf rotates into the court after the bronze latch releases.
                leaf = self.part(
                    "leaf_w" if a == -1 else "leaf_e",
                    (a * 1.764, 1.39, z + 0.179),
                    ("swing", "y", -a * 90),
                    window=(0.24, 1),
                )
                leaf.block(BARK, a * 0.937, 0.061, z + 0.179, 1.813, 2.704, 0.169)
                for i in range(6):
                    leaf.block(
                        tone(self.s.crest, 0.047 * (i % 3)),
                        a * (0.182 + i * 0.297),
                        0.082,
                        z + 0.245,
                        0.274,
                        2.647,
                        0.163,
                    )
                for y in (0.284, 2.402):
                    leaf.block(IRON, a * 0.97, y, z + 0.365, 1.659, 0.179, 0.149, "steel")
                    for j in (0, 1, 2):
                        leaf.disc(GOLD, a * (0.34 + 0.63 * j), y + 0.09, z + 0.464, 0.082, 0.142, "bronze")
                    leaf.post(GOLD, a * 1.764, y, z + 0.175, 0.126, 0.31, "bronze")
                leaf.rim(GOLD, a * 0.474, 1.07, z + 0.415, 0.198, 0.142, 0.08, "bronze")
                leaf.disc(GOLD, a * 0.476, 1.272, z + 0.38, 0.108, 0.161, "bronze")
                leaf.line(PINE, (a * 0.237, 0.41, z + 0.067), (a * 1.623, 2.438, z + 0.067), 0.109)
            latch = self.part(
                "crossbolt",
                (-0.48, 1.61, z + 0.493),
                ("slide", "x", -0.883),
                parent="leaf_w",
                window=(0, 0.21),
            )
            latch.block(COPPER, -0.216, 1.552, z + 0.493, 1.48, 0.168, 0.168, "bronze")
            latch.block(GOLD, -0.755, 1.472, z + 0.568, 0.186, 0.33, 0.23, "bronze")

    def hall(self):
        z = -self.d + 4.38
        p = self.part("hall", (0, 0, z))
        k = self.s.hall
        c, t = self.tint, self.trim
        m = self.mat
        self.mark("hall", 0, 0, z)
        self.mark("hall_threshold", 0, 0, z + 2.18)
        if k == "roundhouse":
            p.post("a87a4b", 0, -0.146, z, 2.396, 0.179, "soil")
            p.ring(tone(c, -0.261), 0, 0, z, 2.53, 0.511, 0.4, "wood")
            p.ring(c, 0, 0.46, z, 2.427, 2.07, 0.325, "wood")
            for y in (0.52, 2.05):
                p.ring(t, 0, y, z, 2.474, 0.167, 0.437, "fabric")
            p.cut(0, -0.17, z + 2.27, 1.57, 2.442, 1.15)
            p.cut(0, 1.135, z, 5.31, 0.703, 0.835)
            for sign in (-1, 1):
                p.post(BARK, sign * 0.877, 0, z + 2.275, 0.153, 2.56)
                p.block(self.s.crest, sign * 1.39, 0.012, z, 0.664, 0.145, 1.797, "fabric")
                p.block(PINE, sign * 1.39, 0.156, z - 0.14, 0.645, 0.152, 0.151, "fabric")
                p.block(t, sign * 1.39, 0.156, z + 0.14, 0.645, 0.152, 0.151, "fabric")
            p.block(BARK, 0, 2.27, z + 2.33, 2.37, 0.238, 0.308)
            thatch(p, 0, 2.494, z, 2.971, 1.896, 8)
            # Ash bed, lining and a charred pair of split logs.
            p.ring("82756c", 0, 0, z - 0.87, 0.649, 0.31, 0.166, "brick")
            p.post("4a3c36", 0, 0.039, z - 0.87, 0.498, 0.14, "soil")
            for sign in (-1, 1):
                p.line(
                    BARK,
                    (-0.34, 0.235, z - 0.87 + sign * 0.17),
                    (0.34, 0.235, z - 0.87 + sign * 0.17),
                    0.09,
                )
            return
        w = 6.4
        d = 3.97
        # A floor, timber fittings and openings cut through the shell.
        p.block(c, 0, 0, z, w, 2.97, d, m)
        p.cut(0, -0.12, z, w - 0.566, 3.3, d - 0.56)
        p.cut(0, -0.18, z + d / 2, 1.61, 2.6, 0.933)
        p.cut(0, 1.13, z, 7.04, 1.18, 1.392)
        p.block("bd8c53", 0, -0.133, z, w, 0.16, d)
        for sx in (-1, 1):
            a = sx * 2.016
            p.cut(a, 1.01, z, 1.139, 1.132, 4.62)
            p.block(t, a, 0.899, z + 2, 1.507, 0.187, 0.551, m)
            p.block(BARK, a, 1.04, z + 1.861, 0.16, 1.09, 0.171)
            p.block(BARK, a, 1.516, z + 1.861, 1.19, 0.154, 0.172)
            p.block(OAK, sx * 1.993, 0.28, z - 0.113, 0.755, 0.22, 1.726)
            for v in (-0.717, 0.492):
                p.block(BARK, sx * 1.993, 0.0, z + v, 0.555, 0.33, 0.167)
        p.block(tone(OAK, -0.19), 0, 2.426, z + 1.986, 2.021, 0.239, 0.454)
        table(p, 0, 0.0, z - 1.02, 1.98, 0.792)
        if k == "gable":
            gable(p, 0, 2.97, z, w, d, 2.18, self.s.roof, t, material=m)
            for a in (-3.095, -0.893, 0.893, 3.095):
                p.block(OAK, a, 0, z + 2, 0.188, 2.99, 0.23)
            p.block(PINE, 0, 2.78, z + 2, w, 0.241, 0.287)
            p.block(BARK, 0, 2.983, z + 2, 0.21, 2.016, 0.226)
            for sx in (-1, 1):
                p.line(BARK, (sx * 2.199, 3, z + 2.06), (0, 4.54, z + 2.06), 0.104)
            p.block("844735", 2.026, 0.0, z - 1.72, 0.792, 4.982, 0.76, "brick")
            p.block(t, 2.026, 4.927, z - 1.72, 0.977, 0.229, 0.911, "brick")
            p.cut(2.026, 3.721, z - 1.72, 0.406, 1.68, 0.367)
        if k == "arcade":
            roof_hip(p, 0, 2.95, z, 7.12, 4.676, 1.609, self.s.roof, 6)
            # Three actual archways cut in a plaster arcade.
            porch = z + 3.01
            p.block(t, 0, 0, porch, 6.47, 2.717, 0.365, m)
            for i in (-1, 0, 1):
                p.cut(i * 2.053, -0.094, porch, 1.66, 1.858, 0.79)
                p.disc("000000", i * 2.053, 1.73, porch, 0.833, 0.89, "cut")
            for j in range(3):
                p.block(
                    tone(self.s.roof, j * 0.068),
                    0,
                    2.98 - 0.205 * j,
                    z + 2.267 + j * 0.483,
                    6.952,
                    0.31,
                    0.71,
                    "ceramic",
                )
        if k == "canopy":
            p.block("cf9659", 0, -0.138, z + 3.26, w, 0.162, 2.636, "brick")
            p.block(t, 0, 2.92, z, 6.861, 0.351, 4.416, m)
            for i in range(10):
                p.block(BARK, i * 0.67 - 3.013, 2.828, z + 2, 0.195, 0.19, 1.12)
            for a in (-2.945, 2.945):
                p.post(BARK, a, 0, z + 4.56, 0.124, 2.724)
            p.block(BARK, 0, 2.409, z + 4.56, 6.21, 0.17, 0.22)
            for j in range(11):
                p.block(
                    self.s.crest if j % 2 else IVORY,
                    (j - 5) * 0.564,
                    2.512,
                    z + 3.208,
                    0.569,
                    0.183,
                    2.931,
                    "fabric",
                )
            for x in (-2.49, -1.80):
                p.post("ad492e", x, 0.015, z + 2.65, 0.299, 0.692, "ceramic")
                p.ring(t, x, 0.685, z + 2.65, 0.245, 0.178, 0.142, "ceramic")
            p = self.part("fountain", (-3.64, 0, 2.01))
            p.post("c49365", -3.64, 0, 2.01, 1.123, 0.162, "brick")
            p.ring("c49365", -3.64, 0, 2.01, 1.345, 0.645, 0.241)
            p.ring(t, -3.64, 0.57, 2.01, 1.416, 0.164, 0.343)
            p.post("39acbb", -3.64, 0.378, 2.01, 1.23, 0.148, "ice")
            p.post(TEAL, -3.64, 0.07, 2.01, 0.231, 1.106, "ceramic")
            p.post(t, -3.64, 1.146, 2.01, 0.498, 0.18, m)

    def court(self):
        """Inset pavement, walkable threshold and a yard furnished for its use."""
        p = self.part("court")
        ground = {
            "medieval": "b9a489",
            "tribal": "b3895c",
            "colonial": "dfbc8d",
            "adobe": "dda967",
        }[self.style]
        # A low compacted bed with flush pavers inset across the centre.
        p.block(ground, 0, -0.157, 0, 2 * self.w, 0.157, 2 * self.d, "soil")
        d = self.d
        for i in range(2):
            x = (-1 if i == 0 else 1) * 1.47
            p.block(tone(ground, -0.21), x, -0.128, 2, 0.208, 0.145, 2 * d - 4, "brick")
        for j in range(12):
            step = (2 * d - 4) / 12
            for sx in (-1, 1):
                p.block(
                    tone(ground, 0.078 * ((j + sx) % 3)),
                    sx * 0.681,
                    -0.131,
                    d - (j + 0.5) * step,
                    1.28,
                    0.153,
                    step - 0.089,
                    "brick" if self.style != "tribal" else "soil",
                )
        # Foundation pads under the corner chambers, including the doorways.
        for sx, sz in self.towers:
            p.block(
                tone(ground, -0.11),
                (self.w - 0.59) * sx,
                -0.164,
                (d - 0.59) * sz,
                3.28,
                0.165,
                3.28,
                "brick",
            )
        if self.style in ("medieval", "colonial"):
            # Well shaft with an uncovered bore. A rope descends into the water.
            x, z = -3.85, 1.58
            p.ring(tone(self.tint, -0.19), x, 0.0, z, 1.051, 0.862, 0.287)
            p.ring(self.trim, x, 0.806, z, 1.144, 0.181, 0.389)
            p.post("3f9fba", x, 0.075, z, 0.769, 0.147, "ice")
            for side in (-1, 1):
                p.block(BARK, x + side * 0.923, 0.926, z, 0.181, 1.572, 0.201)
            p.line(OAK, (x - 1.13, 2.256, z), (x + 1.23, 2.256, z), 0.149)
            p.line(GOLD, (x, 2.263, z), (x, 0.145, z), 0.073, "fabric")
            p.line(COPPER, (x + 1.18, 2.22, z), (x + 1.18, 1.782, z), 0.088, "bronze")
            for j in range(3):
                p.block(self.s.roof, x, 2.43 + 0.195 * j, z, 2.6, 0.234, 1.59 - 0.468 * j, "ceramic")
        if self.style == "tribal":
            # Rack for drying stores, two woven baskets and a bench.
            x, z = -3.73, 1.35
            for a in (-1, 1):
                for b in (-1, 1):
                    p.line(
                        OAK, (x + a * 0.505, 0.0, z + b * 1.06), (x - a * 0.174, 1.87, z + b * 1.06), 0.104
                    )
            p.line(BARK, (x, 1.523, z - 1.35), (x, 1.523, z + 1.35), 0.112)
            for i in range(5):
                p.post(("e5ad4a", "cf5f2a")[i % 2], x, 0.87, z - 0.77 + i * 0.38, 0.126, 0.623, "food")
            for i in (-1, 1):
                p.ring(PINE, x + 1.16, 0.0, z + 0.55 * i, 0.434, 0.595, 0.14, "wood")
                p.ring(BARK, x + 1.16, 0.401, z + 0.55 * i, 0.472, 0.158, 0.17, "wood")
            p.block(BARK, x - 1.247, 0.0, z, 0.463, 0.513, 2.46)
        if self.style == "colonial":
            x, z = 4.64, 1.35
            for j in (-1, 0, 1):
                a = x + j * 1.039
                p.post(OAK, a, 0, z, 0.462, 1.078)
                for h in (0.145, 0.755):
                    p.post(IRON, a, h, z, 0.48, 0.165, "steel")
                p.ring(PINE, a, 1.014, z, 0.47, 0.184, 0.14, "wood")
                p.post(PINE, a, 1.052, z, 0.34, 0.141)
        if self.style == "medieval":
            x, z = 4.32, 0.236
            p.block(OAK, x, 0.0, z, 0.783, 0.264, 1.076)
            p.post(BARK, x, 0.252, z, 0.159, 1.719)
            for a, c in enumerate((PINE, IVORY, "b43832", IVORY, GOLD)):
                p.disc(c, x, 1.574, z + 0.17 + a * 0.044, 0.799 - a * 0.157, 0.212, "wood")
        if self.style == "adobe":
            x, z = 3.82, 1.32
            for j in range(6):
                p.block(
                    self.s.crest if j % 2 else IVORY, x, -0.122, z + 0.46 * j, 2.45, 0.161, 0.465, "fabric"
                )
            for j in (-1, 1):
                p.block("b14130", x + j * 0.84, 0.031, z + 1.43, 0.47, 0.283, 0.94, "fabric")

    def complete(self):
        self.court()
        self.walls()
        self.entry()
        for i, site in enumerate(self.towers):
            self.tower(i, *site)
            tx, _, tz = self.anchors["tower_" + str(i + 1)]
            self.mark("upper_" + str(i + 1), tx, WALK, tz)
        self.mark("bridge", 0, WALK, self.d - 0.844)
        self.mark("north_wall", 0, WALK, -self.d + 0.94)
        self.hall()
        return self.finish(
            "fort-" + self.style,
            "buildings",
            self.s.title,
            self.s.hint,
            self.settings,
            ("fort", "fortress", "gate", "wall", "stairs", *self.s.tags),
            scale=8,
        )


def fort(style="medieval", *, width=20, depth=18, towers=4, tint=None):
    """Build fresh independent geometry for a requested combination."""
    return Fort(style, width, depth, towers, tint).complete()
