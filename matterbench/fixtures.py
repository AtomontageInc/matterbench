"""Authored controls. These generate editable data, never evidence or grades."""

import math
import random

IVORY = "#fff1cd"
RED = "#de4735"
INK = "#243a48"
OAK = "#ad663e"
GOLD = "#ffbd51"
TEAL = "#197b79"
LEAF = "#417748"


class Island:
    def __init__(self, seed=1):
        self.r = random.Random(seed)
        self.w = {"spawn": [0, 0, 5], "parts": [], "features": [], "views": {}}
        self.p = self.w["parts"]

    def add(self, shape, x, y, z, a, b, c, color, role="decor", yaw=0, pitch=0, roll=0):
        self.p.append(
            [
                round(v, 4) if isinstance(v, float) else v
                for v in [shape, x, y, z, a, b, c, color, yaw, pitch, roll, role]
            ]
        )

    def box(self, *args, **kwargs):
        self.add("box", *args, **kwargs)

    def floor(self, x, y, z, w, d, color="#a4bd76", h=0.15):
        self.box(x, y - h / 2, z, w, h, d, color, "floor")

    def cyl(self, x, y, z, d, h, color, role="decor"):
        self.add("cylinder", x, y, z, d, h, d, color, role)

    def tree(self, x, z, s=1, y=0, palm=False):
        self.cyl(x, y + 0.67 * s, z, 0.17 * s, 1.35 * s, OAK)
        if palm:
            for j in range(7):
                a = j * 0.898
                self.add(
                    "rock",
                    x + 0.5 * s * math.cos(a),
                    y + 1.35 * s,
                    z + 0.5 * s * math.sin(a),
                    1.68 * s,
                    0.25 * s,
                    0.48 * s,
                    ["#569649", "#8bbd51", "#318362"][j % 3],
                    yaw=-a,
                    roll=self.r.uniform(-0.25, 0.25),
                )
        else:
            for j, color in enumerate(["#235c4a", "#347950", "#58974d"]):
                d = (1.34 - j * 0.26) * s
                self.add("cone", x, y + (0.86 + j * 0.45) * s, z, d, 1.4 * s, d, color)

    def coast(self, r=8, forest=True, cutaway=False, harbor=False):
        if not cutaway:
            self.add("cylinder", 0, -1.15, 0, 2 * r, 2.25, 2 * r, "#d4b37a")
            self.add("cylinder", 0, -0.17, 0, r * 1.94, 0.322, r * 1.94, "#97b964")
        for i in range(74):
            a = i * 0.085
            x, z = math.sin(a) * r, math.cos(a) * r
            if z > 0 and abs(x) < (8.15 if harbor else 2.52):
                continue
            h = self.r.uniform(0.5, 2.4)
            self.add(
                "rock",
                x,
                -0.65,
                z,
                h + 1,
                h,
                h + 1,
                self.r.choice(["#495361", "#707978", "#545e69", "#7c8179"]),
                yaw=a,
                roll=0.1,
            )
            if forest and abs(x) > r * 0.54 and i % 3 == 0:
                self.tree(x * 0.85, z * 0.85, self.r.uniform(0.5, 1.35))
            if i % 2 == 0:
                self.add(
                    "rock",
                    x * 0.89,
                    0.14,
                    z * 0.89,
                    1,
                    0.62,
                    0.85,
                    self.r.choice([LEAF, "#a7c44e", "#658744"]),
                    yaw=a,
                )
        for i in range(60):
            a = self.r.random() * math.tau
            d = self.r.uniform(r + 0.7, r + 9)
            self.box(
                d * math.cos(a), -0.77, d * math.sin(a), self.r.uniform(0.16, 1.42), 0.023, 0.095, "#b5ecda"
            )
        for i in range(10):
            a, d = i * 0.85, self.r.uniform(34, 56)
            self.add(
                "rock",
                math.cos(a) * d,
                -2,
                math.sin(a) * d,
                16,
                self.r.uniform(6, 14),
                13,
                "#649798",
                yaw=a,
            )

    def pier(self, x, z, count=18):
        for j in range(count):
            at = z + j * 0.38
            self.floor(x, 0, at, 2.3, 0.355, self.r.choice(["#b4784c", "#c9905d", "#98643e"]))
            if j % 4 == 0:
                for s in (-1, 1):
                    self.cyl(x + s, -0.46, at, 0.21, 1.84, "#624139")
                    for y in (0.22, 0.34):
                        self.cyl(x + s, y, at, 0.23, 0.06, IVORY)

    def house(self, x, z, col=IVORY, roof=RED, w=3, d=3, h=2):
        for sign in (-1, 1):
            self.box(x + sign * (w / 2 - 0.08), h / 2, z, 0.16, h, d, col, "wall")
            self.box(x + sign * (w / 4 + 0.28), h / 2, z + d / 2, (w - 1.12) / 2, h, 0.16, col, "wall")
            self.box(x + sign * 0.59, 0.8, z + d / 2 + 0.1, 0.1, 1.6, 0.16, OAK)
            for s in (-1, 1):
                self.box(x + sign * w / 2, h / 2, z + s * d / 2, 0.22, h, 0.24, IVORY)
            for height, depth, c in [(1.07, 0.6, TEAL), (0.72, 0.09, IVORY), (1.43, 0.09, IVORY)]:
                self.box(x + sign * w * 0.355, height, z + d / 2 + 0.1, 0.57, depth, 0.07, c)
            self.box(x + sign * w * 0.355, 1.07, z + d / 2 + 0.15, 0.06, 0.65, 0.06, IVORY)
            self.box(x + sign * w * 0.355, 1.07, z + d / 2 + 0.16, 0.56, 0.05, 0.06, IVORY)
        self.box(x, h / 2, z - d / 2, w, h, 0.14, col, "wall")
        self.box(x, (h + 1.6) / 2, z + d / 2, 1.16, h - 1.59, 0.16, col)
        self.box(x, 1.61, z + d / 2 + 0.12, 1.34, 0.14, 0.18, OAK)
        self.box(x, -0.005, z, w, 0.018, d, "#d4a266")
        self.add("roof", x, h + 0.62, z, w + 0.6, 1.35, d + 0.54, roof)
        self.box(x + w * 0.29, h + 0.8, z - 0.7, 0.45, 1.48, 0.46, OAK)
        self.box(x + w * 0.29, h + 1.56, z - 0.7, 0.56, 0.12, 0.58, INK)
        self.box(x + 0.68, 0.43, z - 0.72, 0.7, 0.12, 0.63, OAK)
        self.cyl(x + 0.68, 0.21, z - 0.72, 0.12, 0.43, INK)
        self.cyl(x + 0.65, 0.6, z - 0.72, 0.18, 0.28, GOLD)

    def beacon(self, y, large=False):
        radius = 1.38 if large else 0.91
        self.cyl(0, y - 0.83, 0, radius * 2, 0.24, INK)
        self.cyl(0, y, 0, 1.14, 1.48, "#ffcf76", "glass")
        for j in range(8):
            self.cyl(0.72 * math.sin(j * 0.7854), y, 0.72 * math.cos(j * 0.7854), 0.072, 1.63, INK)
        self.cyl(0, y + 0.77, 0, 1.84, 0.12, INK)
        self.add("cone", 0, y + 1.24, 0, 2.12, 0.86, 2.12, RED)
        self.cyl(0, y + 1.82, 0, 0.065, 0.72, INK)
        self.add("orb", 0, y + 2.17, 0, 0.21, 0.23, 0.21, GOLD)
        self.cyl(0, y, 0, 0.79, 1.13, "#ffca4b", "lamp")
        self.box(0, y, 0, 6.6, 0.52, 0.52, "#ffb438", "beam")

    def signal(self):
        self.w.update(
            views={
                "overview": [9, 6.3, 12, 0, 2, 0],
                "ground": [-4, 1.6, 6, 0, 2, 0],
                "detail": [3, 4.7, 3, 0, 4, 0],
            },
            features=["toggle"],
            goal="Walk to the lantern. Press E to switch the beacon.",
            palette="dusk",
        )
        self.coast(5)
        self.floor(0, 0, 0, 7.2, 7)
        self.pier(0, 3, 12)
        for y, d, h, c in [
            (0.21, 2.6, 0.42, INK),
            (0.94, 1.96, 1.18, IVORY),
            (1.96, 1.96, 0.89, RED),
            (2.84, 1.96, 0.9, IVORY),
        ]:
            self.cyl(0, y, 0, d, h, c)
        self.box(0, 1, 0, 1.27, 2, 1.27, INK, "wall")
        self.box(0, 0.82, 0.98, 0.79, 1.6, 0.13, TEAL)
        self.box(0, 1.68, 1, 0.93, 0.12, 0.31, INK)
        self.cyl(0, 3.32, 0, 2.7, 0.16, INK)
        self.beacon(4.22)
        for j in range(6):
            self.box(-2, 0.35, -0.3 + j * 0.43, 0.14, 1, 0.12, OAK)
        for h in (0.28, 0.66):
            self.box(-2, h, 0.81, 0.1, 0.11, 2.47, OAK)
        self.tree(-2.16, -1.48, 1.38)
        self.tree(2.4, 0.4, 0.87)

    def lighthouse(self):
        self.coast(9.4)
        self.floor(0, 0, 0, 13.2, 13)
        self.pier(0, 6, 20)
        self.box(0, 0.008, 4.6, 1.68, 0.016, 4.2, "#d8b27f")
        self.house(-4.69, 0.55, "#ffd381", RED, 3.36, 3.02)
        self.tree(-4, -2.14, 1.64)
        self.tree(4.6, 2.5, 1.68)
        self.tree(5.8, 1, 1.16)
        self.tree(3, -3.9, 1.32)
        for j in range(32):
            a = math.tau * j / 32
            s, c = math.sin(a), math.cos(a)
            x, z = 2.48 * s, 2.48 * c
            door = c > 0.9 and abs(x) < 0.68
            for y, h, color in [
                (0.94, 1.88, IVORY),
                (2.31, 0.91, RED),
                (3.68, 1.85, IVORY),
                (5.07, 0.94, RED),
                (5.75, 0.45, IVORY),
            ]:
                if door and y < 1:
                    continue
                self.box(x, y, z, 0.54, h, 0.2, color, yaw=a)
            self.box(x, 3.9 if door else 2.98, z, 0.19, 4.04 if door else 5.96, 0.18, IVORY, "wall")
            if j % 8 == 4:
                for y in (1, 3.85):
                    self.box(2.61 * s, y, 2.61 * c, 0.52, 0.91, 0.08, INK, yaw=a)
                    self.box(2.66 * s, y, 2.66 * c, 0.045, 0.85, 0.07, IVORY, yaw=a)
                    self.box(2.66 * s, y, 2.66 * c, 0.56, 0.052, 0.07, IVORY, yaw=a)
            self.cyl(3.47 * s, 6.42, 3.47 * c, 0.052, 0.86, INK)
            for y in (6.34, 6.86):
                self.box(3.47 * s, y, 3.47 * c, 0.74, 0.07, 0.07, INK, yaw=a)
        for s in (-1, 1):
            self.box(s * 0.75, 0.95, 2.48, 0.13, 1.94, 0.3, TEAL)
        self.box(0, 1.94, 2.51, 1.64, 0.18, 0.36, TEAL)
        self.cyl(0, 3, 0, 0.49, 6, TEAL)
        x, z = -1.5, 1.5
        i = 0
        for dx, dz in ((0, -0.5), (0.5, 0), (0, 0.5), (-0.5, 0)):
            for _ in range(6):
                x += dx
                z += dz
                i += 1
                self.floor(x, i * 0.25, z, 0.49 if dx else 0.82, 0.49 if dz else 0.82, OAK, 0.14)
        # Leave a staircase opening through the upper deck.
        self.floor(0, 6, -1.44, 5.25, 2.37, INK)
        self.floor(-0.82, 6, 0.37, 3.54, 1.24, INK)
        self.floor(0, 6, 2.22, 5.25, 0.84, INK)
        self.floor(-1.97, 6, 1.4, 1.28, 0.84, INK)
        self.floor(2.26, 6, 0.78, 0.73, 2.06, INK)
        for j in range(32):
            a = math.tau * j / 32
            self.box(3.13 * math.sin(a), 5.88, 3.13 * math.cos(a), 0.71, 0.21, 1.03, INK, yaw=a)
        for a in (-1, 1):
            self.floor(0, 6, a * 3.03, 3, 0.94, INK)
            self.floor(a * 3.03, 6, 0, 0.94, 3, INK)
        self.beacon(7.63, True)
        self.w.update(
            goal="Enter the tower and follow the wooden stairs to the balcony.",
            views={
                "overview": [12, 10.5, 19, 0, 3, 0],
                "ground": [-2.8, 1.58, 6, 0, 2, 0],
                "detail": [4.1, 8.35, 5, 0, 7.52, 0],
                "interior": [0, 1.43, 1.89, -1.51, 1.15, -0.59],
            },
        )

    def village(self):
        self.coast(11, harbor=True)
        self.floor(0, 0, 0, 16, 15)
        self.pier(0, 7, 21)
        for j, (x, z) in enumerate([(-4, 0), (4, 0), (-5, -5), (0, -5), (5, -5)]):
            self.house(
                x,
                z,
                [IVORY, "#eea53d", "#d57951", "#a6cbc3", "#fecc80"][j],
                [RED, INK, TEAL, RED, RED][j],
                3 + j * 0.18,
                3,
                2 + j * 0.23,
            )
        for x, z, w, d in [
            (0, 3, 10, 1.22),
            (0, 2, 1.38, 11),
            (0, -2.5, 11, 1.1),
            (-4, 0, 1, 6),
            (4, 0, 1, 6),
            (-5, -3, 1, 1),
            (5, -3, 1, 1),
        ]:
            self.box(x, 0.01, z, w, 0.016, d, "#d8ae7c")
        self.cyl(0, 0.16, 1, 2.3, 0.32, "#b89665")
        self.cyl(0, 0.32, 1, 1.9, 0.05, TEAL)
        self.cyl(0, 0.8, 1, 0.31, 1.15, IVORY)
        for x, z in [(-7, 1), (-2.5, -4), (6, 3), (-5, 5), (3, -6), (7, -2)]:
            self.tree(x, z, 1.35)
        for x, z, c in [(-3, 12, RED), (3, 12, TEAL), (6, 10, GOLD)]:
            self.add("rock", x, -0.55, z, 2.02, 1.51, 4.18, c)
            self.box(x, 0.05, z, 1.35, 0.2, 2.54, IVORY)
            self.box(x, 0.44, z + 0.55, 0.99, 0.73, 1.16, INK)
            self.box(x, 0.88, z + 0.55, 1.22, 0.14, 1.29, IVORY)
            self.cyl(x, 1.13, z - 0.53, 0.092, 3.15, OAK)
            self.box(x + 0.39, 2.34, z - 0.53, 0.82, 0.46, 0.05, c)
            for k in range(4):
                self.add("orb", x - 0.69, 0.06, z + k * 0.38 - 0.54, 0.32, 0.32, 0.32, GOLD)
        for j in range(7):
            self.cyl(1.7 + j * 0.57, 0.32, 5 + 0.61 * (j % 2), 0.49, 0.64, OAK)
            self.cyl(1.7 + j * 0.57, 0.48, 5 + 0.61 * (j % 2), 0.51, 0.1, INK)
        self.w.update(
            spawn=[0, 0, 3],
            goal="Visit the square, walk indoors and head down the pier.",
            views={
                "overview": [13, 14, 23, 0, 0, 3],
                "ground": [0, 1.56, 7, 0, 1.6, 0],
                "detail": [-5, 2, 14, -3, 0, 11],
                "interior": [-4, 1.5, 1, -3.45, 0.76, -1],
            },
        )

    def railway(self):
        self.coast(12, cutaway=True)
        self.floor(0, 0, -5.64, 17, 7.3)
        self.floor(0, 0, 5.9, 17, 2.3)
        self.floor(0, 0, 1.38, 10, 6.75)
        for x in (-7.81, 7.81):
            self.floor(x, 0, 1.4, 1.55, 6.82)
        for x in (-6, 6):
            for i in range(1, 13):
                self.floor(x, -i * 0.25, 5 - i * 0.5, 2.05, 0.5, "#c79a69")
            for dx in (-1, 1):
                self.cyl(x + dx, 1, 4.62, 0.16, 2.1, TEAL)
                self.box(x + dx, -1.67, 1.5, 0.15, 3.24, 6.8, "#845640")
            self.box(x, 2, 4.62, 2.55, 0.61, 0.23, RED)
            self.box(x, 2, 4.75, 1.84, 0.15, 0.05, IVORY)
            self.floor(x, -3, -1.13, 3, 2.48, "#a0a297")
        self.floor(0, -3, -1, 15, 2.34, "#545769")
        self.box(0, -1.45, -2.22, 15.2, 3.1, 0.14, INK)
        self.box(0, -1.45, 0.13, 10, 3.1, 0.14, INK)
        for x in range(-7, 8):
            self.box(x, -2.95, -1, 0.19, 0.08, 1.47, OAK)
            self.box(x, -0.72, -2.09, 0.47, 0.12, 0.24, GOLD, "lamp")
        for z in (-0.41, 0.41):
            self.box(0, -2.89, -1 + z, 14.7, 0.06, 0.09, "#8a9499")
        for i in (-6, -2, 2, 6):
            self.house(i, -5, IVORY if i < 0 else "#e89f53", RED if abs(i) > 3 else TEAL)
        self.w.update(
            spawn=[-6, 0, 5],
            features=["ride"],
            goal="W to descend. E to board, E to start, E to leave. S to climb.",
            rail=[-6, -3, -1, 6],
            views={
                "overview": [12, 11, 16, 0, 0, 0],
                "ground": [-6, 1.9, 4.2, -6, -1.7, 1],
                "interior": [-1, -1.84, -0.31, -6, -1.85, -1],
                "detail": [6, 2, 7, 6, 1, 3],
            },
        )
        self.car()

    def car(self):
        for y, w, h, d, c in [
            (0.34, 3, 0.54, 1.47, RED),
            (1, 2.84, 0.84, 1.26, "#70c8d1"),
            (1.57, 3.15, 0.22, 1.48, IVORY),
        ]:
            self.box(0, y, 0, w, h, d, c, "train")
        for x in (-1.32, -0.47, 0.47, 1.32):
            self.box(x, 1, 0, 0.09, 1, 1.31, INK, "train")
        for x in (-1.49, 1.49):
            self.box(x, 0.55, 0, 0.08, 0.23, 0.49, GOLD, "train")

    def hunt(self, n=5):
        for x in (-2, 2):
            self.box(x, 0.055, 3, 1.12, 0.1, 1.12, RED if x < 0 else TEAL, "pad")
            for j in range(n):
                self.add("prism", x, 0.48, 2 - j, 0.52, 0.64, 0.52, GOLD, "gold")
        self.w["features"].append("cooperative")
        self.w["goal"] = (
            "Open a second tab. Stand on both colored pads together. Walk through all gems to win. R restarts."
        )

    def treasure(self):
        self.coast(8, False)
        self.floor(0, 0, 0, 10.5, 10.5, "#f1cb85")
        for x, z in [(-5, -3.8), (4, -4.4), (4.6, 1), (-4, 3.5), (-6, 0.3), (6, 3.2)]:
            self.tree(x, z, 1.86, palm=True)
        for x in (-0.84, 0.84):
            self.box(x, 1, -3, 0.39, 2, 0.48, "#846447")
            self.box(x, 2, -3, 0.52, 0.25, 0.6, GOLD)
        self.box(0, 2.41, -3, 2.51, 0.38, 0.76, RED)
        self.box(0, 0.44, -3, 1.27, 0.85, 0.75, OAK)
        for x in (-0.54, 0.54, 0):
            self.box(x, 0.44, -3, 0.12, 0.89, 0.79, GOLD)
        self.hunt()
        self.w.update(
            spawn=[0, 0, 3],
            palette="tropical",
            views={
                "overview": [8.5, 10.5, 13, 0, 0.7, 0],
                "ground": [0, 1.6, 4.6, 0, 0.72, -2],
                "detail": [2.47, 1.42, -0.8, 0, 0.8, -3],
            },
        )

    def evolve(self, turn):
        # Apply only the current instruction to the previous artifact.
        if turn == 1:
            self.coast(13, cutaway=True)
            self.add("cylinder", 0, -2.94, 0, 26, 0.42, 26, "#d4b37a")
            self.add("cylinder", 0, -0.17, 0, 25.22, 0.322, 25.22, "#97b964")
            self.floor(0, 0, 0, 16, 14)
            self.box(0, 0.011, 0, 15, 0.018, 1.34, "#d8bd95")
            self.box(0, 0.011, 1, 1.42, 0.02, 11, "#d8bd95")
            for j, x in enumerate((-6, -3, 0, 3, 6)):
                self.house(x, -3.3, IVORY, [RED, TEAL, INK, RED, TEAL][j], 2.42, 2.55)
                self.box(x, 0.01, -1.31, 1, 0.022, 2.7, "#d8bd95")
            self.w.update(
                spawn=[0, 0, 3],
                goal="Walk the lane to five cottages.",
                views={"overview": [13, 13, 20, 0, 1, 0], "ground": [1, 1.7, 5, 0, 1, -3]},
            )
        if turn == 2:
            self.box(0, 0.016, 5, 19, 0.028, 2.6, "#339cb5", "water")
            for x in (-4, 4):
                for i in range(9):
                    self.floor(x, 0.12, 3.52 + i * 0.37, 2, 0.365, OAK, 0.10)
                for s in (-1, 1):
                    self.box(x + s, 0.42, 5, 0.11, 0.08, 3.42, INK)
        if turn == 3:
            self.floor(0, -2.5, -3.2, 8, 1.4, INK)
            self.box(0, -1.3, -4, 0.16 + 8, 2.6, 0.18, OAK)
            for x in (-3, 0, 3):
                for y in (0, -2.5):
                    self.cyl(x, y + 0.04, -3, 0.88, 0.06, INK, "hatch")
                    for z in (-3.17, -3, -2.83):
                        self.box(x, y + 0.08, z, 0.64, 0.035, 0.07, GOLD)
                self.box(x, -1.7, -3.86, 0.11, 1.56, 0.07, TEAL)
                self.box(x, -1, -3.81, 0.44, 0.28, 0.16, GOLD, "lamp")
            self.box(0, -1.3, -2.43, 8, 2.52, 0.11, "#705243", "wall")
            self.box(0, -1.3, -3.99, 8, 2.52, 0.11, "#705243", "wall")
            for x in (-3.8, 3.8):
                self.box(x, -1.3, -3.2, 0.11, 2.52, 1.65, "#705243", "wall")
            for x in range(-3, 4):
                self.box(x, -0.25, -3.2, 0.08, 0.14, 1.53, TEAL)
                self.box(x, -2.48, -3.2, 0.18, 0.04, 1.4, OAK)
            self.w["goal"] += " F on a hatch takes you between floors."
            self.w["views"]["interior"] = [-3.5, -1.26, -2.81, 3, -1.6, -3.3]
        if turn == 4:
            self.box(0, 0.03, 1, 13, 0.08, 0.92, INK)
            self.w["rail"] = [-5, 0, 1, 5]
            self.w["features"].append("ride")
            self.car()
            self.box(-5, 2.45, 1, 4, 0.28, 2.3, TEAL)
            for x in (-6.5, -3.5):
                self.cyl(x, 1.2, 0.12, 0.15, 2.4, INK)
            self.w["goal"] = "F on hatches changes floors. E by train to board, start and leave."
        if turn == 5:
            for x, z, c in ((1.34, -0.6, RED), (-2, 2.4, TEAL), (4, -0.63, GOLD)):
                self.add("cylinder", x, 0.51, z, 0.44, 1, 0.44, c, "npc")
        if turn == 6:
            self.w["features"].append("night")
            self.w["goal"] += " N switches the street lights."
            for x in (-6, -3, 0, 3, 6):
                self.cyl(x, 1, -1, 0.09, 2, INK)
                self.add("orb", x, 2, -1, 0.34, 0.43, 0.34, GOLD, "lamp")
        if turn == 7:
            self.hunt(2)
        if turn == 8:
            self.floor(0, 0, -8, 13, 4)
            for x in (-4, 0, 4):
                self.house(x, -8, "#ffc065", INK, 3, 3, 3)
            self.box(0, 0.02, -6, 9, 0.03, 1, "#d8bd95")
        if turn == 9:
            self.box(0, 0.35, 2.5, 0.1, 0.7, 0.1, OAK)
            self.box(0, 0.85, 2.5, 1.26, 0.42, 0.12, TEAL)
            self.w["goal"] += " Split the pickups. N for night, E for the train, F for hatches."
        if turn == 10:
            for x in (-7.5, -5.2, 1.8, 5.52, 7.6):
                self.tree(x, -5.5, 1.3)
                for j in range(4):
                    self.add("rock", x + j * 0.25, 0.23, 3.6, 0.6, 0.62, 0.61, "#709346")
                    self.add("orb", x + j * 0.25, 0.5, 3.65, 0.18, 0.16, 0.18, RED if j % 2 else IVORY)
            self.w["palette"] = "dusk"


def generate(tid, turn, previous, variant):
    scene = Island()
    if tid == "evolving":
        if turn > 1:
            scene.w = previous
            scene.p = scene.w["parts"]
        scene.evolve(turn)
    elif tid in {"signal", "lighthouse", "village", "railway", "treasure"}:
        getattr(scene, tid)()
    else:
        scene.signal()
    if variant == "fixture-static":
        scene.w["parts"] = [p for p in scene.p if p[-1] != "beam"]
        scene.w["palette"] = "day"
    return scene.w
