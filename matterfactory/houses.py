"""Adaptable homes and shops for the walkable street. +Z is the front."""

from dataclasses import dataclass

from .design import need
from .town_kit import (
    BARK,
    COPPER,
    GLASS,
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
    tone,
)


@dataclass(frozen=True)
class HouseStyle:
    title: str
    wall: str
    frame: str
    roof: str
    trim: str
    floors: int
    rooms: int
    width: int
    depth: int
    tags: tuple
    hint: str


HOMES = {
    "cottage": HouseStyle(
        "Hearthside Cottage",
        "f0d7a2",
        "543628",
        "ac412e",
        "286561",
        2,
        4,
        10,
        8,
        ("house", "cottage", "half timber", "medieval", "country", "gable", "attic"),
        "Lift the latch and push the plank door inward. Find the hearth, pantry and beds. Inspect a section through the roof trusses.",
    ),
    "garden": HouseStyle(
        "Tile Garden House",
        "f4e3bf",
        "5a362b",
        "39445a",
        "ab4f33",
        1,
        3,
        12,
        6,
        ("house", "Japanese inspired", "tile roof", "sliding door", "veranda", "garden", "home"),
        "Part the paired screens. Walk across the veranda into the tea room, then find the low bed and reading table.",
    ),
    "apartments": HouseStyle(
        "Canal Row Apartments",
        "9e5746",
        "63392b",
        "355565",
        "f5dbad",
        3,
        6,
        10,
        8,
        ("townhouse", "apartment", "city", "brick", "balcony", "housing", "flats"),
        "Open the lobby door. Follow the stair to each furnished floor. Look for the copper gutters and dressing tables.",
    ),
    "bakery": HouseStyle(
        "Corner Bakery",
        "efcd8e",
        "734229",
        "593637",
        "ac352b",
        1,
        2,
        10,
        8,
        ("bakery", "shop", "store", "bread", "stall", "merchant", "market", "oven"),
        "Open the shop door and lift the serving shutter. Step behind the striped awning to find the working counter and brick oven.",
    ),
}
LEVEL = 3.12


def bed(p, x, y, z, c, low=False):
    height = 0.121 if low else 0.416
    if not low:
        for i in (-1, 1):
            for j in (-1, 1):
                p.block(BARK, x + i * 0.553, y, z + j * 0.843, 0.149, 0.346, 0.149)
        p.block(OAK, x, y + 0.287, z, 1.35, 0.169, 2.117)
        p.block(BARK, x, y + 0.321, z + 0.982, 1.39, 0.602, 0.149)
    else:
        p.block("dec17c", x, y, z, 1.417, 0.124, 2.162, "fabric")
    p.block(IVORY, x, y + height, z, 1.274, 0.216, 1.986, "fabric")
    p.block(c, x, y + height + 0.18, z - 0.29, 1.324, 0.202, 1.359, "fabric")
    p.block(tone(c, 0.4), x, y + height + 0.362, z - 0.646, 1.359, 0.114, 0.139, "fabric")
    p.block("ffefcc", x, y + height + 0.191, z + 0.658, 0.93, 0.235, 0.407, "fabric")


def dresser(p, x, y, z):
    p.block(BARK, x, y, z, 1.428, 1.132, 0.59)
    for i in range(3):
        p.block(tone(PINE, -0.083 * i), x, y + 0.12 + i * 0.312, z - 0.311, 1.257, 0.254, 0.116)
        for side in (-1, 1):
            p.disc(GOLD, x + side * 0.399, y + 0.261 + i * 0.312, z - 0.417, 0.061, 0.116, "bronze")
    p.block(OAK, x, y + 1.092, z, 1.547, 0.123, 0.703)
    p.post(TEAL, x + 0.34, y + 1.212, z, 0.146, 0.36, "ceramic")
    p.post(IVORY, x + 0.34, y + 1.566, z, 0.112, 0.128, "ceramic")


def oven(p, x, y, z):
    start = len(p.ops)
    p.block("ae5741", x, y, z, 1.56, 1.825, 1.157, "brick")
    p.block("804534", x, y + 1.751, z, 1.218, 0.352, 0.973, "brick")
    p.block(IRON, x, y + 0.543, z + 0.111, 1.11, 1.064, 1.012, "steel")
    p.cut(x, y + 0.67, z + 0.329, 0.831, 0.431, 1.14)
    p.disc("000000", x, y + 1.078, z + 0.32, 0.42, 1.141, "cut")
    p.block("747780", x, y + 0.467, z + 0.411, 1.656, 0.189, 1.078, "brick")
    for i in range(3):
        p.line(
            BARK,
            (x + (i - 1) * 0.239, y + 0.75, z - 0.051),
            (x + (i - 1) * 0.239, y + 0.75, z + 0.422),
            0.115,
        )
    p.block("8e412d", x, y + 1.98, z, 0.707, 1.146, 0.681, "brick")
    for i in (-1, 1):
        p.block("e36b2c", x + i * 0.121, y + 0.751, z + 0.313, 0.211, 0.157, 0.16, "ceramic")

    # The hearth faces into the room from the street-facing wall.
    for b in p.ops[start:]:
        b[5] = round(2 * z - b[5], 5)
        if b[0] in ("bar", "rod"):
            b[8] = round(2 * z - b[8], 5)


def pot(p, x, y, z, c):
    p.post("ab542d", x, y, z, 0.266, 0.402, "ceramic")
    p.ring("dd8045", x, y + 0.341, z, 0.302, 0.173, 0.108, "ceramic")
    p.post("634538", x, y + 0.373, z, 0.211, 0.121, "soil")
    for i in (-1, 0, 1):
        p.line(
            "527745",
            (x, y + 0.415, z),
            (x + i * 0.165, y + 0.807 - (abs(i) * 0.146), z + 0.083 * i),
            0.063,
            "vegetation",
        )
        p.ball(c, (x + i * 0.165, y + 0.813 - abs(i) * 0.135, z + 0.083 * i), 0.115, "vegetation")


class House(Kit):
    def __init__(self, style, width, depth, floors, rooms, tint):
        super().__init__()
        need(isinstance(style, str) and style in HOMES, "Unknown house style")
        self.s = HOMES[style]
        self.style = style
        w = self.s.width if width is None else width
        d = self.s.depth if depth is None else depth
        n = self.s.floors if floors is None else floors
        need(type(w) is int and w in (8, 10, 12), "Choose an 8, 10 or 12 metre house width")
        need(type(d) is int and d in (6, 8), "Choose a 6 or 8 metre house depth")
        need(type(n) is int and 1 <= n <= 3, "Choose 1, 2 or 3 floors")
        count = (self.s.rooms if n == self.s.floors and w >= 10 else 2 * n) if rooms is None else rooms
        need(type(count) is int and 2 * n <= count <= 3 * n, "Choose two or three rooms per floor")
        need(count == 2 * n or w >= 10, "Three-room floors need a width of 10 or 12 metres")
        need(
            style != "bakery" or (count == 2 * n and d == 8 and w >= 10),
            "The bakery counter needs a 10 or 12 by 8 footprint and two rooms per floor",
        )
        self.room_counts = [2 + (i < count - 2 * n) for i in range(n)]
        self.w, self.d = w / 2, d / 2
        self.floors = n
        self.c = self.s.wall if tint is None else color(tint)
        self.t, self.m = self.s.frame, "brick" if style == "apartments" else "mortar"
        self.settings = dict(style=style, width=w, depth=d, floors=n, rooms=count, color=self.c)

    def shell(self, i):
        w, d, x, y, z = self.w, self.d, 0, i * LEVEL, 0
        p = self.part("floor_" + str(i + 1), (0, y, 0))
        c, t, m = self.c, self.t, self.m
        # The slab meets the stair at exactly one level. Wide landings
        # leave room to turn toward the next flight or the front rooms.
        p.block("c38a56", x, y - 0.189, z, w * 2, 0.213, d * 2)
        if i:
            p.cut(0, y - 0.346, -d + 1.021, 4.421, 0.62, 1.421)
        for side in (-1, 1):
            p.block(c, 0, y, side * (d - 0.145), 2 * w, LEVEL, 0.29, m)
            p.block(c, side * (w - 0.144), y, 0, 0.29, LEVEL, 2 * d - 0.51, m)
            p.block(t, 0, y + LEVEL - 0.236, side * (d - 0.067), 2 * w + 0.115, 0.241, 0.316)
            p.block(t, side * (w - 0.071), y + LEVEL - 0.236, 0, 0.318, 0.24, d * 2)
            for sz in (-1, 1):
                p.block(t, w * side, y, sz * d, 0.289, LEVEL, 0.296)
        p.block(t, 0, y + 0.031, d, 2 * w, 0.176, 0.162)
        # Two front window openings face a matching set on the back elevation.
        for side in (-1, 1):
            u = side * w * 0.605
            p.cut(u, y + 0.985, 0, 1.38, 1.335, 2 * d + 0.8)
            p.cut(side * (w - 0.137), y + 1.048, 0.36, 0.723, 1.262, 1.391)
            # Recessed side sills, lintels and timber mullions.
            for dy in (0.93, 2.284):
                p.block(self.s.trim, side * (w - 0.019), y + dy, 0.36, 0.443, 0.139, 1.596)
            p.block(t, side * (w - 0.115), y + 1.031, 0.36, 0.143, 1.297, 0.113)
            for sz in (-1, 1):
                b = sz * d
                p.block(self.s.trim, u, y + 0.879, b, 1.655, 0.148, 0.441)
                p.block(self.s.trim, u, y + 2.291, b, 1.628, 0.153, 0.329)
                serving = self.style == "bakery" and i == 0 and side == 1 and sz == 1
                if not serving:
                    p.block(t, u, y + 1.014, b - 0.172 * sz, 0.119, 1.315, 0.138)
                    p.block(t, u, y + 1.621, b - 0.172 * sz, 1.429, 0.119, 0.14)
                if self.style == "apartments":
                    for sx in (-1, 1):
                        p.block(self.s.trim, u + sx * 0.718, y + 1.011, b, 0.135, 1.301, 0.165)
                elif sz == 1 and not serving:
                    if self.style == "garden":
                        for sx in (-1, 1):
                            p.block(t, u + sx * 0.363, y + 0.952, b, 0.115, 1.392, 0.128)
                    else:
                        for sx in (-1, 1):
                            p.block(self.s.trim, u + sx * 0.957, y + 0.94, b + 0.077, 0.45, 1.46, 0.163)
                            for dy in (1.133, 2.04):
                                p.block(t, u + sx * 0.957, y + dy, b + 0.148, 0.452, 0.136, 0.115)
            # Window boxes with the soil visible between the flowers.
            if (
                self.style != "garden"
                and (i == 0 or self.style == "apartments")
                and not (self.style == "bakery" and side == 1)
            ):
                p.block(OAK, u, y + 0.528, d + 0.26, 1.47, 0.31, 0.395)
                p.block("4f3d37", u, y + 0.809, d + 0.26, 1.282, 0.137, 0.292, "soil")
                for a in range(5):
                    p.ball(
                        ("58803e", "c84543", "819449", "eeb453", "4b8449")[a],
                        (u + (a - 2) * 0.253, y + 0.974, d + 0.261),
                        0.153,
                        "vegetation",
                    )
        if not i:
            p.cut(0, -0.074, d, 1.642, 2.477, 0.943)
            p.block(t, 0, 2.39, d, 2.041, 0.235, 0.528)
            if self.style == "garden":
                p.block(t, 0, 2.431, d + 0.207, 3.713, 0.167, 0.467)
            for side in (-1, 1):
                p.block(t, 0.909 * side, 0, d, 0.187, 2.41, 0.481)
        elif self.style == "apartments":
            p.cut(0, y + 0.942, d, 1.555, 1.477, 0.813)
            p.block(self.s.trim, 0, y + 0.893, d, 1.74, 0.159, 0.404)
            p.block(IRON, 0, y + 0.736, d + 0.327, 2.071, 0.153, 0.951, "steel")
            for j in range(-4, 5):
                p.block(IRON, j * 0.238, y + 0.769, d + 0.724, 0.115, 0.817, 0.115, "steel")
            p.block(IRON, 0, y + 1.5, d + 0.724, 2.099, 0.151, 0.117, "steel")
        else:
            p.block(t, 0, y, d, 0.191, LEVEL, 0.192)
            for sx in (-1, 1):
                p.line(t, (sx * 0.15, y + 0.18, d + 0.043), (sx * 1.52, y + 2.828, d + 0.043), 0.115)
        if self.style == "cottage":
            for sx in (-1, 1):
                p.block(t, sx * 1.385, y, d, 0.234, LEVEL, 0.202)
                for sz in (-1, 1):
                    p.line(t, (w * sx, y + 0.221, sz * 1.25), (w * sx, y + 2.826, sz * (d - 0.264)), 0.115)
        # Doors through partitions. Extra passage at the back is for the stair.
        triple = self.room_counts[i] == 3
        passage = self.d - 1.812 if self.floors > 1 else self.d - 0.238
        for a in (-1.67, 1.67) if triple else (-1.133,):
            start = -passage
            end = d - 0.249
            p.block(tone(c, 0.149), a, y, (start + end) / 2, 0.179, LEVEL, end - start, "mortar")
            p.cut(a, y - 0.024, 0.47, 0.401, 2.315, 1.307)
            p.block(t, a, y + 2.233, 0.47, 0.229, 0.179, 1.516)
            for sz in (-1, 1):
                p.block(t, a, y, 0.47 + 0.699 * sz, 0.219, 2.304, 0.141)
        self.mark("inside" if i == 0 else f"level_{i + 1}", 0, y, 0.493)
        for side in (-1, 1):
            self.mark(f"room_{i + 1}_{'w' if side < 0 else 'e'}", side * (w * 0.61), y, 0.441)
        if i < self.floors - 1:
            stair(p, -2.16, y, -d + 1.02, LEVEL, 4.32, 1.197, steps=15, shade=self.t)
            p.line(
                self.s.trim, (-2.16, y + 0.831, -d + 1.578), (2.16, y + LEVEL + 0.771, -d + 1.578), 0.074
            )
            for j in range(0, 16, 3):
                p.post(t, -2.16 + 4.32 * j / 15, y + LEVEL * j / 15, -d + 1.578, 0.063, 0.862)
            self.mark("stair_" + str(i + 1), -2.645, y, -d + 1.02)
            self.mark("landing_" + str(i + 2), 2.621, y + LEVEL, -d + 1.02)
        # Ceiling joist carrying the hanging lamp over the central passage.
        p.block(t, 0, y + 2.826, 0, w * 2 - 0.45, 0.172, 0.181)
        return p

    def doorway(self):
        z = self.d
        self.mark("approach", 0, 0, z + 2.491)
        self.mark("gateway", 0, 0, z)
        if self.style == "garden":
            for a in (-1, 1):
                p = self.part(
                    "screen_w" if a < 0 else "screen_e",
                    (a * 0.42, 1.156, z + 0.408),
                    ("slide", "x", a * 0.911),
                    window=(0, 1),
                )
                p.block(IVORY, a * 0.414, 0.087, z + 0.408, 0.796, 2.29, 0.128, "fabric")
                for j in (0, 1, 2):
                    p.block(self.t, a * (0.074 + 0.341 * j), 0.083, z + 0.496, 0.115, 2.287, 0.138)
                for j in range(7):
                    p.block(self.t, a * 0.418, 0.115 + 0.355 * j, z + 0.502, 0.791, 0.115, 0.138)
                p.block(self.t, a * 0.418, 0.084, z + 0.398, 0.788, 0.373, 0.172)
            return
        leaf = self.part("front_door", (-0.728, 1.122, z - 0.179), ("swing", "y", 94), window=(0.21, 1))
        leaf.block(self.t, 0, 0.064, z - 0.179, 1.57, 2.266, 0.128)
        for i in range(7):
            leaf.block(
                tone(self.s.trim, -0.064 * (i % 2)), (i - 3) * 0.214, 0.073, z - 0.115, 0.2, 2.233, 0.126
            )
        for y in (0.31, 2.068):
            leaf.block(IRON, -0.086, y, z - 0.048, 1.307, 0.115, 0.126, "steel")
            leaf.post(COPPER, -0.719, y, z - 0.178, 0.065, 0.199, "bronze")
        leaf.cut(0, 1.302, z - 0.13, 0.723, 0.542, 0.582)
        for i in (-1, 0, 1):
            leaf.block(IRON, i * 0.21, 1.247, z - 0.144, 0.115, 0.681, 0.118, "steel")
        leaf.block(self.t, 0, 1.837, z - 0.061, 0.968, 0.147, 0.206)
        leaf.disc(GOLD, 0.511, 1.045, z + 0.048, 0.123, 0.183, "bronze")
        lever = self.part(
            "handle", (0.516, 1.046, z + 0.276), ("swing", "z", 38), parent="front_door", window=(0, 0.2)
        )
        lever.disc(GOLD, 0.502, 1.039, z + 0.289, 0.104, 0.196, "bronze")
        lever.block(GOLD, 0.371, 0.974, z + 0.322, 0.362, 0.146, 0.151, "bronze")

    def interior(self, i, p):
        w, d, y = self.w, self.d, i * LEVEL
        c = self.s.trim
        bedx = -(w - 1.383)
        low = self.style == "garden"
        if i == 0 and self.style == "bakery":
            oven(p, -w + 1.49, y, d - 1.01)
            self.store(p)
            return
        bed(p, bedx, y + 0.014, d - 1.558, c, low)
        if w > 4:
            dresser(p, -w + 1.14, y + 0.014, -d + 2.142)
        else:
            # Keep the approach clear on the short landing. A wall-mounted
            # shelf replaces the deep dresser in the narrowest rooms.
            p.block(OAK, -w + 0.462, y + 1.157, -0.765, 0.429, 0.169, 0.742)
            p.post(TEAL, -w + 0.472, y + 1.288, -0.765, 0.132, 0.276, "ceramic")
        if i == 0 and self.style == "cottage":
            # The flue sits against the right flank, clear of the stairway.
            oven(p, w - 1.36, y, d - 1.026)
        else:
            pot(p, w - 1.03, y + 0.019, d - 1, "efc450")
        x0 = w - 1.998
        if low:
            # Straw sleeping and reading mats, red edge binding and a tea tray.
            p.block("bf9d61", x0, y + 0.016, d - 1.67, 2.44, 0.115, 2.341, "fabric")
            for side in (-1, 1):
                p.block(self.t, x0 + side * 1.117, y + 0.031, d - 1.67, 0.14, 0.132, 2.336)
            p.block(OAK, x0, y + 0.12, d - 1.83, 1.015, 0.247, 0.614)
            p.block(PINE, x0, y + 0.324, d - 1.83, 1.221, 0.159, 0.729)
            for sx in (-1, 1):
                p.post(TEAL, x0 + sx * 0.29, y + 0.475, d - 1.83, 0.115, 0.157, "ceramic")
            p.ball("362f31", (x0, y + 0.612, d - 1.83), 0.157, "ceramic")
        else:
            table(p, x0, y + 0.021, -d + 2.29, w=1.77, d=0.756)
            for sx in (-1, 1):
                p.block(tone(c, -0.195), x0 + sx * 0.461, y + 0.021, -d + 3.038, 0.386, 0.406, 0.372)
                p.block(PINE, x0 + sx * 0.461, y + 0.422, -d + 3.038, 0.479, 0.115, 0.461)
        # Hanging brass lantern and a warm ceramic shade.
        p.post(IRON, 0, y + 2.48, 0, 0.057, 0.546, "steel")
        p.post(COPPER, 0, y + 2.387, 0, 0.142, 0.19, "copper")
        p.ball("ffd484", (0, y + 2.298, 0), 0.202, "ceramic")
        p.post(COPPER, 0, y + 2.095, 0, 0.167, 0.124, "copper")

    def store(self, p):
        w, d = self.w, self.d
        # The pastry counter is open from the shopkeeper's side.
        p.block(self.t, w - 2.27, 0, 1.67, 3.226, 0.712, 0.943)
        p.block("e8bb7e", w - 2.27, 0.693, 1.67, 3.42, 0.156, 1.17)
        for side in (-1, 1):
            p.block(COPPER, w - 2.27 + side * 1.5, 0.834, 2.08, 0.115, 0.536, 0.125, "copper")
        p.block("f3d9aa", w - 2.27, 1.352, 2.059, 3.15, 0.122, 0.28)
        for i in range(5):
            x = w - 3.46 + 0.594 * i
            for j in range(2):
                z = 1.369 + 0.464 * j
                p.bar("d58b39", (x - 0.095, 0.967, z), (x + 0.095, 0.967, z), 0.157, "food")
                p.line("f8d497", (x - 0.094, 1.08, z - 0.07), (x - 0.036, 1.08, z + 0.096), 0.058, "food")
        # A two-bay flour rack and ceramic crocks.
        for j in range(3):
            y = 0.247 + j * 0.731
            p.block(PINE, -w + 0.674, y, -0.204, 0.668, 0.149, 2.145)
            for s in (-1, 1):
                p.post(
                    "e3cb98" if s < 0 else TEAL,
                    -w + 0.695,
                    y + 0.132,
                    -0.204 + s * 0.448,
                    0.203,
                    0.401,
                    "ceramic",
                )
                p.post(self.t, -w + 0.695, y + 0.524, -0.204 + s * 0.448, 0.172, 0.118)
        for sign in (-1, 1):
            p.block(self.t, -w + 0.638, 0, -0.204 + sign * 1.014, 0.622, 2.402, 0.128)
        # Separate, hinged shop sign suspended under the canopy.
        sign = self.part("bakers_sign", (1.256, 2.506, d + 1.167), ("pulse", "x", 23))
        sign.block(BARK, 1.256, 1.789, d + 1.167, 1.133, 0.627, 0.126)
        sign.bar(GOLD, (0.992, 2.068, d + 1.245), (1.524, 2.068, d + 1.245), 0.134, "food")
        for a in (-1, 1):
            sign.post(IRON, 1.256 + a * 0.371, 2.396, d + 1.167, 0.058, 0.19, "steel")
        # Awning poles and a top-hinged shutter in the serving bay.
        for side in (-1, 1):
            p.post(OAK, side * (w - 0.642), 0, d + 1.638, 0.136, 2.794)
        p.block(BARK, 0, 2.529, d + 1.637, w * 2 - 0.994, 0.203, 0.234)
        for j in range(15):
            band = (2 * w - 0.456) / 15
            x = (j - 7) * band
            c = self.s.trim if j % 2 == 0 else IVORY
            p.block(c, x, 2.744, d + 0.581, band + 0.012, 0.147, 1.221, "fabric")
            p.block(c, x, 2.619, d + 1.506, band + 0.012, 0.176, 0.682, "fabric")
            p.block(c, x, 2.388, d + 1.792, band + 0.012, 0.273, 0.142, "fabric")
        cover = self.part(
            "serving_shutter", (w * 0.605, 2.292, d - 0.493), ("swing", "x", 93), window=(0.18, 1)
        )
        cover.block(self.s.trim, w * 0.605, 0.953, d - 0.416, 1.378, 1.341, 0.124)
        for i in range(6):
            cover.block(PINE, w * 0.605, 1.032 + 0.21 * i, d - 0.351, 1.33, 0.142, 0.126)
        cover.block(COPPER, w * 0.605, 0.973, d - 0.46, 0.481, 0.141, 0.196, "copper")

    def roof(self):
        y = self.floors * LEVEL
        w, d = self.w, self.d
        p = self.part("roof", (0, y, 0))
        p.block(self.t, 0, y - 0.154, 0, w * 2 + 0.167, 0.211, d * 2 + 0.211)
        if self.style == "garden":
            # Deep roof with independently laid hip courses and a raised ridge.
            roof_hip(p, 0, y, 0, 2 * w + 1.625, 2 * d + 1.864, 1.934, self.s.roof, 9)
            p.block(self.t, 0, y + 1.924, 0, w * 0.811, 0.244, 0.381, "ceramic")
            for side in (-1, 1):
                p.block(
                    tone(self.s.roof, 0.23), side * w * 0.387, y + 2.111, 0, 0.363, 0.262, 0.376, "ceramic"
                )
                for j in range(-5, 6):
                    p.block(PINE, j * w / 5, y - 0.23, (d + 0.291) * side, 0.195, 0.133, 0.756)
        elif self.style == "apartments":
            p.block(self.s.trim, 0, y - 0.115, 0, 2 * w + 0.472, 0.41, 2 * d + 0.461, "brick")
            p.block(self.s.roof, 0, y + 0.292, 0, 2 * w - 0.297, 0.173, 2 * d - 0.343, "brick")
            for sz in (-1, 1):
                p.block(self.c, 0, y + 0.29, sz * (d - 0.113), w * 2, 0.514, 0.237, "brick")
                p.block(self.c, w * sz, y + 0.29, 0, 0.235, 0.514, d * 2, "brick")
            for i in range(4):
                p.block(self.c, 0, y + 0.782 + i * 0.349, d - 0.123, 4.27 - i * 0.96, 0.37, 0.31, "brick")
                p.block(
                    self.s.trim,
                    0,
                    y + 1.066 + i * 0.349,
                    d - 0.113,
                    4.381 - i * 0.96,
                    0.149,
                    0.408,
                    "brick",
                )
            p.disc(IRON, 0, y + 1.451, d + 0.066, 0.366, 0.166, "steel")
            p.disc(IVORY, 0, y + 1.451, d + 0.133, 0.279, 0.124, "ceramic")
            for a in (-1, 1):
                p.post(COPPER, (w - 0.416) * a, 0.0, d + 0.273, 0.115, y + 0.254, "copper")
                for j in range(self.floors):
                    p.post(IRON, (w - 0.416) * a, 0.644 + LEVEL * j, d + 0.273, 0.143, 0.117, "steel")
        else:
            gable(p, 0, y, 0, w * 2, d * 2, 2.584, self.s.roof, self.c, courses=9)
            # A walk-in loft would need its own opening. These are visible trusses.
            for j in range(3):
                z = (d - 0.205) * (j - 1)
                for side in (-1, 1):
                    p.line(self.t, (side * (w - 0.133), y + 0.128, z), (0, y + 2.382, z), 0.137)
            p.block(self.t, 0, y, d, 0.223, 2.488, 0.201)
            p.disc(self.t, 0, y + 1.201, d + 0.128, 0.512, 0.17, "wood")
            p.disc(GLASS, 0, y + 1.201, d + 0.173, 0.391, 0.196, "ceramic")
            p.block(PINE, 0, y + 0.781, d + 0.28, 0.119, 0.833, 0.115)
            p.block(PINE, 0, y + 1.15, d + 0.28, 0.832, 0.117, 0.115)
            u = -(w - 1.16) if self.style == "bakery" else w - 1.36
            p.block("904735", u, y, d - 1.005, 0.741, 2.791, 0.742, "brick")
            p.block("c76b55", u, y + 2.716, d - 1.005, 0.917, 0.212, 0.929, "brick")
            p.cut(u, y + 0.632, d - 1.005, 0.476, 2.465, 0.474)
            for i in range(4):
                p.block("d29c83", u, y + 1.382 + i * 0.36, d - 0.633, 0.766, 0.115, 0.112, "mortar")

    def porch(self):
        p = self.part("veranda", (0, 0, self.d))
        w, d = self.w, self.d
        if self.style == "garden":
            p.block(tone(self.t, -0.27), 0, -0.177, d + 0.766, 2 * w, 0.198, 1.662)
            for i in range(6):
                p.block(tone(OAK, 0.074 * (i % 2)), 0, -0.079, d + 0.157 + i * 0.253, 2 * w, 0.16, 0.227)
            p.block(self.t, 0, 2.729, d + 1.393, 2 * w + 0.19, 0.201, 0.217)
            p.block(self.s.roof, 0, 2.914, d + 0.812, w * 2 + 0.476, 0.173, 1.711, "ceramic")
            for j in (-1, 1):
                for a in (2.024, w - 0.21):
                    p.post(self.t, j * a, 0, d + 1.411, 0.125, 2.787)
                p.block(self.t, j * (w - 1.123), 0.72, d + 1.412, 2.337, 0.143, 0.126)
                pot(p, j * 2.868, 0.054, d + 1.03, "cf4964")
            # Open stone basin and an inlet spout.
            p.ring("767a7f", w - 1.04, -0.05, d + 2.184, 0.655, 0.587, 0.166, "brick")
            p.post("599eab", w - 1.04, 0.214, d + 2.184, 0.538, 0.117, "ice")
            p.post("85a147", w - 1.766, 0, d + 2.18, 0.091, 0.922, "vegetation")
            p.line(
                "85a147", (w - 1.815, 0.808, d + 2.18), (w - 1.164, 0.643, d + 2.18), 0.081, "vegetation"
            )
        else:
            p.block("908c7b", 0, -0.148, d + 0.269, 2.22, 0.209, 0.896, "brick")
            for sx in (-1, 1):
                pot(p, 1.365 * sx, 0, d + 0.396, "ea6659")
        if self.style == "cottage":
            for side in (-1, 1):
                p.block(self.t, side * 0.964, 0, d + 0.179, 0.149, 2.52, 0.199)
            for j in range(3):
                p.block(
                    self.s.roof, 0, 2.478 + 0.158 * j, d + 1.061 - 0.416 * j, 2.49, 0.195, 0.53, "ceramic"
                )
            for side in (-1, 1):
                p.line(self.t, (side * 0.97, 1.938, d + 0.115), (side * 0.97, 2.502, d + 1.048), 0.083)

    def complete(self):
        for i in range(self.floors):
            floor = self.shell(i)
            self.interior(i, floor)
        self.roof()
        self.porch()
        self.doorway()
        settings = self.settings
        hint = f"{settings['width']} x {settings['depth']} m, {self.floors} {'floor' if self.floors == 1 else 'floors'}, {settings['rooms']} rooms. "
        scale = 7 if self.floors >= 3 or (self.floors == 2 and self.w == 6 and self.d == 4) else 6
        return self.finish(
            self.style,
            "buildings",
            self.s.title,
            hint + self.s.hint,
            settings,
            self.s.tags,
            scale=scale,
            cue="bell",
            rate=0.8,
        )


def house(style="cottage", *, width=None, depth=None, floors=None, rooms=None, tint=None):
    return House(style, width, depth, floors, rooms, tint).complete()
