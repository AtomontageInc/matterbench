"""A hand-directed, private pilot for a playable fort yard. No model calls."""

from math import cos, pi, sin, tau

from .components import Part, design
from .design import check

IRON = "253340"
GOLD = "ecaa45"
BONE = "ffe6af"
TIRE = "1b242a"
STEEL = "74838b"
RUST = "9c4430"
RED = "e85032"
TEAL = "157675"
RIM = "cbd3ca"


def gatehouse():
    """Two hollow towers and independently pinned leaves. The bolt retracts first."""
    parts = []
    walls = Part(parts, "bastions")
    for side in (-1, 1):
        x = side * 1.912
        box = walls.box
        # The parapets and joists bridge a hollow core. The dark slit penetrates both skins.
        box("a8785c", (x, 0.084, 0), (0.99, 0.168, 1.016), "brick")
        for a in (-1, 1):
            box("8b5a42", (x + a * 0.431, 1.31, 0), (0.072, 2.38, 0.853), "brick")
            box("aa785b", (x, 1.31, 0.429 * a), (0.93, 2.38, 0.06), "mortar")
            for j in range(7):
                seamed = (j + int(a > 0)) % 2
                y = 0.345 + j * 0.33
                seam = (0.078 if seamed else -0.119) * side
                for n, (lo, hi) in enumerate([(-0.471, seam - 0.01), (seam + 0.01, 0.471)]):
                    col = ("dfaf78", "edbe8e", "edb87c", "d99f67")[(j * 3 + n + side) % 4]
                    box(col, (x + (lo + hi) * 0.5, y, a * 0.476), (hi - lo, 0.308, 0.085), "brick")
            for j in range(7):
                box(
                    ("dea76b", "f0b976", "deb180")[j % 3],
                    (x + a * 0.457, 0.345 + j * 0.33, 0),
                    (0.071, 0.306, 0.873),
                    "brick",
                )
        box("000000", (x, 1.61, 0), (0.125, 0.693, 1.12), "cut")
        box("000000", (x, 1.65, 0), (0.394, 0.135, 1.12), "cut")
        for a in (-1, 1):
            box("845338", (x, 1.21, 0.5 * a), (0.53, 0.082, 0.177), "wood")
            box("facb8b", (x, 2.03, 0.493 * a), (0.454, 0.089, 0.147), "stone")
        # A ladder and two landings inside each tower are visible in section.
        for u in (-0.159, 0.159):
            box("9a5329", (x + u, 1.204, -0.252), (0.054, 2.24, 0.058), "wood")
        for j in range(8):
            box("bf7439", (x, 0.306 + 0.264 * j, -0.246), (0.392, 0.048, 0.077), "wood")
        box("72432c", (x, 0.907, 0.123), (0.79, 0.072, 0.571), "wood")
        box("805134", (x, 2.36, 0.108), (0.79, 0.072, 0.584), "wood")
        box("c48652", (x, 2.501, 0), (1.046, 0.125, 1.087), "brick")
        box(BONE, (x, 2.614, 0), (1.118, 0.113, 1.157), "stone")
        box(TEAL, (x, 2.531, 0.556), (0.846, 0.071, 0.047), "ceramic")
        for a in (-1, 1):
            for b in (-1, 1):
                box("e3b57f", (x + 0.361 * a, 2.797, 0.384 * b), (0.326, 0.296, 0.341), "brick")
                box(BONE, (x + 0.361 * a, 2.961, 0.384 * b), (0.365, 0.068, 0.37), "stone")
        walls.drum("83532e", x + 0.47 * side, 2.72, 0.389, 0.038, 0.534, "wood")
        box(RED, (x + 0.687 * side, 2.844, 0.388), (0.467, 0.24, 0.055), "fabric")
        box(BONE, (x + 0.602 * side, 2.844, 0.425), (0.085, 0.237, 0.035), "fabric")
    box("8a4826", (0, 2.261, 0), (2.928, 0.171, 0.633), "wood")
    box("d8a775", (0, 2.435, 0), (2.93, 0.196, 0.658), "brick")
    box(BONE, (0, 2.575, 0), (2.924, 0.106, 0.723), "stone")
    for j in range(-3, 4):
        box("dea46c", (j * 0.389, 2.739, 0), (0.206, 0.251, 0.551), "brick")
        box(BONE, (j * 0.389, 2.88, 0), (0.234, 0.052, 0.59), "stone")
        box(TEAL, (j * 0.389, 2.428, 0.333), (0.335, 0.142, 0.043), "ceramic")
    walls.disc(IRON, 0, 2.435, 0.369, 0.223, 0.095)
    walls.disc(GOLD, 0, 2.435, 0.415, 0.194, 0.052, "bronze")
    walls.disc(TEAL, 0, 2.435, 0.449, 0.145, 0.041, "ceramic")
    box(BONE, (0, 2.432, 0.475), (0.055, 0.218, 0.042), "ceramic")
    box(BONE, (0, 2.432, 0.475), (0.216, 0.056, 0.042), "ceramic")

    for side, label in [(-1, "west"), (1, "east")]:
        p = Part(parts, label, (side * 1.224, 1.06, 0), ("swing", "y", -side * 90), window=(0.22, 1))
        p.box("6a402b", (0.698 * side, 1.078, 0), (1.346, 2.056, 0.08), "wood")
        for n in range(8):
            c = ("bb7139", "a95c2c", "c98443", "b66936")[(n + side) % 4]
            p.box(c, ((0.109 + n * 0.168) * side, 1.078, 0.035), (0.154, 2.056, 0.066), "wood")
        p.box("000000", (0.656 * side, 1.559, 0), (0.488, 0.402, 0.335), "cut")
        for n in range(4):
            p.box(IRON, ((0.47 + 0.124 * n) * side, 1.558, 0.024), (0.046, 0.481, 0.049))
        for y in [1.341, 1.776]:
            p.box("683f28", (0.656 * side, y, 0.07), (0.637, 0.084, 0.093), "wood")
        for x in [0.388, 0.927]:
            p.box("683f28", (x * side, 1.562, 0.07), (0.073, 0.407, 0.092), "wood")
        for y in [0.265, 1.965]:
            p.box(IRON, (0.728 * side, y, 0.084), (1.269, 0.107, 0.041))
            p.box(IRON, (0.728 * side, y, -0.062), (1.269, 0.105, 0.05))
            for x in [0.173, 0.465, 0.816, 1.184]:
                p.disc(GOLD, x * side, y, 0.113, 0.035, 0.038, "bronze")
            p.drum(IRON, 1.224 * side, y, 0, 0.077, 0.226)
            p.drum(GOLD, 1.224 * side, y + 0.125, 0, 0.073, 0.053, "bronze")
        p.bar("91512b", (0.154 * side, 0.353, -0.084), (1.241 * side, 1.294, -0.084), 0.067, "wood")
        p.box(IRON, (1.223 * side, 1.101, -0.027), (0.096, 1.677, 0.11))
        for x in [0.112, 0.417, 0.64] if side < 0 else [0.114]:
            for dy in [-0.081, 0.081]:
                p.box(IRON, (x * side, 1.055 + dy, 0.141), (0.083, 0.039, 0.18))
            p.box(IRON, (x * side, 1.055, 0.217), (0.081, 0.164, 0.035))
        p.disc(GOLD, 0.221 * side, 0.828, 0.087, 0.074, 0.061, "bronze")
        p.rim(GOLD, 0.221 * side, 0.737, 0.136, 0.107, 0.056, 0.038, "bronze")
        p.box(GOLD, (0.221 * side, 0.839, 0.133), (0.068, 0.086, 0.055), "bronze")
    bolt = Part(
        parts, "bolt", (-0.261, 1.055, 0.143), ("slide", "x", -0.287), parent="west", window=(0, 0.19)
    )
    bolt.box("b67539", (-0.255, 1.055, 0.141), (0.938, 0.074, 0.068), "bronze")
    bolt.box(GOLD, (-0.788, 1.055, 0.141), (0.136, 0.102, 0.093), "bronze")
    bolt.box(IRON, (-0.808, 0.956, 0.156), (0.057, 0.183, 0.072))
    bolt.ball(GOLD, (-0.808, 0.859, 0.16), 0.062, "bronze")
    # The prefab is a half-scale kit. In the yard a uniform x2 instance puts the
    # entrance at driving height without sacrificing the solid cores of the walls.
    for p in parts:
        p["pivot"] = [v * 0.5 for v in p["pivot"]]
        if p["drive"][0] == "slide":
            p["drive"][2] *= 0.5
        for b in p["brushes"]:
            b[3:] = [round(v * 0.5, 6) for v in b[3:]]
            if b[0] == "box":
                b[6:] = [max(v, 0.018) for v in b[6:]]
    return design(
        "Fort Gatehouse",
        "Place at double scale for vehicles. Slide the bronze bolt out of its keepers and swing the two oak doors inward. Close them to lock up. The arrow slits pass through both towers. Look inside for the ladders and timber floors.",
        "latch",
        "clack",
        0.47,
        parts,
    )


def cockpit(p, parts, trim):
    """Fixed foot pads, a sprung seat, instruments and a live steering wheel."""
    foot = ["body"]
    for side in (-1, 1):
        p.box(TIRE, (0.157, 0.405, 0.148 * side), (0.252, 0.039, 0.135), "rubber")
        foot.append(len(p.ops))
        p.box(IRON, (-0.241, 0.619, side * 0.179), (0.208, 0.465, 0.05))
        p.box(STEEL, (-0.241, 0.764, side * 0.179), (0.259, 0.076, 0.094))
    p.box(IRON, (-0.243, 0.818, 0), (0.394, 0.082, 0.493))
    p.box("6b3122", (-0.263, 0.877, 0), (0.336, 0.075, 0.488), "leather")
    p.box("b66839", (-0.262, 0.904, 0), (0.328, 0.026, 0.478), "leather")
    p.box("803e24", (-0.493, 1.08, 0), (0.086, 0.482, 0.49), "leather")
    p.box("ca8048", (-0.456, 1.102, 0), (0.04, 0.375, 0.435), "leather")
    p.box(trim, (0.526, 1.055, 0), (0.104, 0.244, 0.759))
    for side in (-1, 1):
        z = 0.245 * side
        p.rod(IRON, (0.447, 1.098, z), (0.505, 1.098, z), 0.068)
        p.rod(BONE, (0.43, 1.098, z), (0.455, 1.098, z), 0.052, "ceramic")
        p.bar(RED, (0.421, 1.097, z), (0.421, 1.124, z + side * 0.025), 0.01)
        p.box("b14330", (0.458, 0.997, z - 0.112 * side), (0.047, 0.046, 0.048), "plastic")
    p.rod(IRON, (0.436, 1.139, 0), (0.505, 1.139, 0), 0.043)
    wheel = Part(parts, "steering", (0.361, 1.139, 0), ("steer", "x", -26))
    wheel.rod(STEEL, (0.32, 1.139, 0), (0.418, 1.139, 0), 0.052)
    wheel.rod(GOLD, (0.301, 1.139, 0), (0.332, 1.139, 0), 0.038, "bronze")

    def rim(t):
        return (0.361, 1.139 + 0.21 * sin(t), 0.21 * cos(t))

    for i in range(16):
        wheel.bar(TIRE, rim(i * tau / 16), rim((i + 1) * tau / 16), 0.024, "rubber")
    for t in (0, -pi / 2, pi):
        wheel.bar(STEEL, (0.375, 1.139, 0), rim(t), 0.017)
    for side in (-1, 1):
        wheel.bar("773521", (0.361, 1.092, 0.208 * side), (0.361, 1.186, 0.208 * side), 0.029, "leather")
    return foot


def motor(p, x, z=0):
    """A cut shows the crankcase, opposed cylinder banks, pipes and cooling fins."""
    p.box(IRON, (x, 0.568, z), (0.431, 0.233, 0.346))
    p.rod(STEEL, (x - 0.244, 0.639, z), (x + 0.245, 0.639, z), 0.059)
    for side in (-1, 1):
        for j in [-1, 0, 1]:
            a = x + j * 0.134
            p.rod("82969e", (a, 0.584, z + side * 0.074), (a, 0.798, z + side * 0.169), 0.062, "aluminium")
            p.bar("be6532", (a, 0.778, z + side * 0.133), (a, 0.704, z + side * 0.234), 0.025, "copper")
        p.box("a5482d", (x, 0.809, side * 0.167 + z), (0.416, 0.064, 0.143))
        p.rod(STEEL, (x - 0.241, 0.716, z + 0.234 * side), (x + 0.195, 0.716, z + 0.234 * side), 0.038)
    p.drum(IRON, x - 0.052, 0.761, z, 0.081, 0.187)
    p.drum("b3bab5", x - 0.052, 0.857, z, 0.121, 0.072, "aluminium")


def tire(parts, x, side, c):
    name = ("front" if x > 0 else "back") + ("_l" if side < 0 else "_r")
    y, z = 0.33, 0.687 * side
    w = Part(parts, name, (x, y, z), ("roll", "z", 0.33))
    w.disc(TIRE, x, y, z, 0.312, 0.221, "rubber")
    w.disc("000000", x, y, z, 0.271, 0.141, "cut")
    w.disc("000000", x, y, z, 0.181, 0.254, "cut")

    def lug(t, f):
        return (x + cos(t) * 0.306, y + sin(t) * 0.306, z + f * side)

    for j in range(17):
        t = tau * j / 17
        w.bar("2e373c", lug(t, -0.088), lug(t + 0.11, 0.088), 0.024, "rubber")
    w.rim("39434b", x, y, z + 0.098 * side, 0.268, 0.038, 0.019, "rubber")
    w.rim(c, x, y, z, 0.205, 0.207, 0.04)
    w.disc("38474a", x, y, z, 0.17, 0.051)
    w.disc(c, x, y, z + 0.046 * side, 0.142, 0.056)
    w.disc(IRON, x, y, z + 0.1 * side, 0.076, 0.082)
    w.disc(STEEL, x, y, z + 0.144 * side, 0.049, 0.04, "chromium")
    for j in range(5):
        a = tau * j / 5
        w.disc(BONE, x + 0.107 * cos(a), y + 0.107 * sin(a), z + 0.083 * side, 0.017, 0.041, "nickel")


def trail_jeep():
    parts = []
    p = Part(parts, "body")
    coat = "ee9d21"
    dark = "a84721"
    trim = "285053"
    # Ladder chassis, skid plate and live-axle housings.
    p.box(trim, (-0.026, 0.359, 0), (2.498, 0.047, 0.739))
    for side in (-1, 1):
        p.box(IRON, (0, 0.273, side * 0.283), (2.671, 0.101, 0.058))
        p.box("4e6665", (-0.04, 0.355, side * 0.46), (0.95, 0.06, 0.24))
        p.box(TIRE, (-0.058, 0.389, side * 0.548), (0.905, 0.035, 0.075), "rubber")
    for x in [-0.94, 0.94]:
        p.disc(IRON, x, 0.33, 0, 0.059, 1.092)
        p.ball(STEEL, (x, 0.312, 0), 0.121)
    p.rod(STEEL, (-0.941, 0.283, 0), (0.941, 0.283, 0), 0.051)
    p.box(IRON, (0.1, 0.382, 0), (0.816, 0.022, 0.625))
    foot = cockpit(p, parts, trim)
    motor(p, 0.861)
    for side in (-1, 1):
        p.box(STEEL, (0.849, 0.42, side * 0.119), (0.323, 0.122, 0.069))
        p.bar(IRON, (1.012, 0.749, side * 0.168), (1.256, 0.873, side * 0.21), 0.029, "rubber")
        p.box(trim, (1.221, 0.424, side * 0.266), (0.161, 0.122, 0.067))
        p.box(BONE, (-0.576, 1.41, side * 0.408), (0.091, 0.123, 0.093))
        p.box(RED, (-0.576, 1.301, side * 0.408), (0.091, 0.064, 0.093))
    # A boxed radiator ahead of the engine, spaced behind the actual grille slots.
    p.box(coat, (0.539, 0.704, 0), (0.039, 0.627, 0.834))
    p.box("384447", (1.236, 0.695, 0), (0.051, 0.531, 0.704))
    for j in range(-4, 5):
        p.box("65777a", (1.261, 0.684, 0.073 * j), (0.022, 0.423, 0.031), "aluminium")
    p.box(coat, (0.938, 1.028, 0), (0.856, 0.039, 0.944))
    p.box(coat, (1.344, 0.711, 0), (0.051, 0.617, 1.154))
    for j in range(-3, 4):
        z = 0.083 * j
        p.box("000000", (1.345, 0.735, z), (0.102, 0.431, 0.046), "cut")
    for side in (-1, 1):
        # Recessed lamps and amber indicators.
        z = 0.426 * side
        for c, x0, x1, r, m in [
            (IRON, 1.353, 1.404, 0.125, "steel"),
            (RIM, 1.397, 1.426, 0.103, "chromium"),
            ("ffe6a1", 1.419, 1.452, 0.085, "ceramic"),
        ]:
            p.rod(c, (x0, 0.845, z), (x1, 0.845, z), r, m)
        p.rod(RED, (1.347, 0.611, z), (1.423, 0.611, z), 0.052, "plastic")
        p.box(coat, (0.913, 0.851, side * 0.422), (0.802, 0.336, 0.035))
        p.box(dark, (0.877, 0.835, side * 0.448), (0.386, 0.158, 0.033))
        for j in range(5):
            p.box(coat, (0.719 + j * 0.081, 0.827, side * 0.481), (0.04, 0.171, 0.035))
        p.box(BONE, (0.887, 1.051, side * 0.29), (0.757, 0.027, 0.093))
        # Flat mudguards with a downturned edge. An open step remains between axles.
        p.box(coat, (0.937, 0.702, side * 0.597), (0.852, 0.037, 0.434))
        p.box(dark, (0.938, 0.691, side * 0.807), (0.862, 0.077, 0.034))
        p.box(coat, (-0.957, 0.705, side * 0.572), (0.859, 0.042, 0.469))
        p.box(trim, (-0.946, 0.834, side * 0.638), (0.805, 0.241, 0.179))
        p.box("000000", (-0.946, 0.834, side * 0.638), (0.726, 0.184, 0.11), "cut")
        p.box(coat, (-0.947, 0.965, side * 0.646), (0.85, 0.041, 0.224))
        p.box(coat, (-0.931, 0.603, side * 0.397), (0.754, 0.568, 0.038))
        p.box("374846", (-0.902, 0.925, side * 0.736), (0.247, 0.074, 0.052))
        p.box(RED, (-1.346, 0.824, 0.556 * side), (0.069, 0.143, 0.143), "plastic")
        # A roll hoop, rear struts and a split open windscreen with mirrors.
        p.bar(trim, (-0.582, 0.933, side * 0.409), (-0.582, 1.768, side * 0.409), 0.043)
        p.bar(trim, (-1.26, 0.942, side * 0.594), (-0.582, 1.536, side * 0.409), 0.039)
        p.bar(trim, (0.557, 1.045, side * 0.477), (0.481, 1.584, side * 0.477), 0.033)
        p.bar(IRON, (0.521, 1.235, side * 0.475), (0.507, 1.372, side * 0.667), 0.018)
        p.box(IRON, (0.501, 1.407, side * 0.706), (0.079, 0.159, 0.129))
        p.box("a5c7c9", (0.459, 1.406, side * 0.704), (0.022, 0.13, 0.107), "chromium")
        p.box(IRON, (1.438, 0.409, side * 0.467), (0.193, 0.227, 0.076))
        # Shock bodies on the inboard side of each hub.
        for x in [-0.94, 0.94]:
            p.drum(RED, x, 0.486, 0.361 * side, 0.041, 0.307)
            p.drum(STEEL, x, 0.634, 0.361 * side, 0.052, 0.164)
    p.bar(trim, (-0.582, 1.768, -0.409), (-0.582, 1.768, 0.409), 0.045)
    p.bar(trim, (0.481, 1.584, -0.477), (0.481, 1.584, 0.477), 0.032)
    p.bar(trim, (0.555, 1.101, -0.477), (0.555, 1.101, 0.477), 0.055)
    p.bar(trim, (0.555, 1.108, 0), (0.481, 1.584, 0), 0.019)
    p.box(IRON, (1.413, 0.414, 0), (0.139, 0.134, 1.447))
    p.box(RIM, (1.491, 0.417, 0), (0.047, 0.095, 0.52), "aluminium")
    p.box(trim, (-1.337, 0.383, 0), (0.121, 0.112, 1.406))
    p.box(coat, (-1.296, 0.721, 0), (0.05, 0.604, 1.274))
    p.box(coat, (-0.551, 0.643, 0), (0.055, 0.688, 0.82))
    p.box(trim, (-0.926, 0.729, 0), (0.76, 0.035, 0.805))
    p.box("a96234", (-0.872, 0.838, 0), (0.424, 0.206, 0.615), "wood")
    for side in [-1, 1]:
        p.box(IRON, (-0.872, 0.85, side * 0.187), (0.451, 0.232, 0.047))
    p.box("000000", (-0.872, 0.838, 0), (0.364, 0.15, 0.555), "cut")
    # Bored rear spare and a clamped, capped canister.
    p.rod(TIRE, (-1.57, 0.96, 0.167), (-1.329, 0.96, 0.167), 0.311, "rubber")
    p.rod("000000", (-1.531, 0.96, 0.167), (-1.371, 0.96, 0.167), 0.269, "cut")
    p.rod("000000", (-1.59, 0.96, 0.167), (-1.34, 0.96, 0.167), 0.189, "cut")
    p.rod(coat, (-1.518, 0.96, 0.167), (-1.367, 0.96, 0.167), 0.2)
    p.rod(IRON, (-1.593, 0.96, 0.167), (-1.284, 0.96, 0.167), 0.072)
    p.box(RED, (-1.424, 0.956, -0.338), (0.177, 0.399, 0.238))
    p.box(TIRE, (-1.498, 0.956, -0.338), (0.059, 0.062, 0.27), "rubber")
    p.box("000000", (-1.424, 0.956, -0.338), (0.116, 0.336, 0.18), "cut")
    p.box(IRON, (-1.403, 0.74, -0.336), (0.216, 0.048, 0.273))
    p.drum(IRON, -1.421, 1.17, -0.385, 0.047, 0.061)
    # Wiper pair sweeps with the horn cue.
    for side in (-1, 1):
        w = Part(
            parts, "wiper_l" if side < 0 else "wiper_r", (0.641, 1.136, 0.23 * side), ("pulse", "x", -54)
        )
        w.rod(IRON, (0.612, 1.136, 0.23 * side), (0.651, 1.136, 0.23 * side), 0.027)
        w.bar(IRON, (0.641, 1.136, side * 0.23), (0.601, 1.416, side * 0.23 + 0.153), 0.016)
        w.bar(
            TIRE, (0.616, 1.288, side * 0.23 + 0.083), (0.587, 1.507, side * 0.23 + 0.197), 0.024, "rubber"
        )
    for x in [-0.94, 0.94]:
        for side in (-1, 1):
            tire(parts, x, side, coat)
    d = design(
        "Trail 4x4",
        "Hop into the open jeep and take it through the fort. Turn the front wheels, brake and tap Horn to sweep the wipers. Section the bonnet to find the cylinder banks, copper pipes and radiator.",
        "ride",
        "horn",
        6.4,
        parts,
        seat=(-0.23, 0.99, 0),
    )
    return check(dict(d, footrests=foot))


def treads(p, parts, side, coat):
    z = 0.657 * side
    # Cut the belt's running surface before adding its side frame and hub bosses.
    for x in [-0.94, 1.06]:
        p.rim(TIRE, x, 0.258, z, 0.25, 0.168, 0.034, "rubber")
    p.box("000000", (0.06, 0.262, z), (2.004, 0.556, 0.267), "cut")
    for y in [0.034, 0.484]:
        p.box(TIRE, (0.06, y, z), (2.02, 0.034, 0.167), "rubber")
    for j in range(13):
        x = -0.925 + j * 0.164
        p.box("404743", (x, 0.019, z), (0.095, 0.036, 0.204))
        p.box("404743", (x, 0.496, z), (0.095, 0.042, 0.206))
    for sign in (-1, 1):
        for j in [-1, 0, 1]:
            a = j * 0.759
            x = 0.06 + sign * (1 + 0.247 * cos(a))
            y = 0.258 + 0.247 * sin(a)
            p.disc("404743", x, y, z, 0.027, 0.221)
    p.box(IRON, (0.064, 0.259, side * 0.447), (2.269, 0.217, 0.032))
    for j in range(5):
        x = round(-0.94 + 0.5 * j, 3)
        p.disc("515b4c", x, 0.258, 0.476 * side, 0.057, 0.169)
        name = ("port_" if side < 0 else "starboard_") + str(j)
        # A tracked vehicle's front idlers never yaw. Tie them to travel without
        # the automatic steering that a positive-X roll pivot would acquire.
        drive = ("roll", "z", 0.189) if x < 0 else ("crank", "z", round(0.84 / 0.189, 6))
        w = Part(parts, name, (x, 0.258, z), drive)
        w.rim("383f39", x, 0.258, z, 0.189, 0.138, 0.027, "rubber")
        w.rim(coat, x, 0.258, z, 0.17, 0.084, 0.034)
        w.disc("385344", x, 0.258, z, 0.14, 0.032)
        w.disc(coat, x, 0.258, z + 0.041 * side, 0.103, 0.059)
        w.disc(IRON, x, 0.258, z + 0.083 * side, 0.049, 0.043)
        for k in range(4):
            t = tau * k / 4
            w.disc(
                "c8c69b",
                x + 0.076 * cos(t),
                0.258 + 0.076 * sin(t),
                z + 0.073 * side,
                0.014,
                0.032,
                "steel",
            )
    # Narrow axle box and mudguards bear on the upper tread covers.
    p.box(coat, (0.06, 0.536, side * 0.574), (2.5, 0.034, 0.427))
    p.box("394c39", (0.06, 0.533, side * 0.784), (2.5, 0.063, 0.029))
    p.box(coat, (0.06, 0.455, side * 0.424), (2.334, 0.211, 0.041))


def scout_tank():
    parts = []
    p = Part(parts, "body")
    coat = "79934a"
    dark = "3e5537"
    stripe = "f4c241"
    for side in (-1, 1):
        treads(p, parts, side, coat)
    p.box(dark, (0.04, 0.37, 0), (2.405, 0.03, 0.844))
    p.box(IRON, (0.04, 0.309, 0), (2.321, 0.117, 0.124))
    foot = cockpit(p, parts, dark)
    # A rear motor compartment, louvred top, service lids and paired exhausts.
    motor(p, -0.911)
    p.box(IRON, (-0.911, 0.419, 0), (0.264, 0.12, 0.1))
    p.box(STEEL, (-0.714, 0.739, 0), (0.28, 0.071, 0.097))
    p.box(coat, (-0.862, 0.956, 0), (0.751, 0.031, 1.12))
    p.box(coat, (-0.559, 0.681, 0), (0.037, 0.609, 0.95))
    p.box(dark, (-1.203, 0.691, 0), (0.036, 0.58, 1.024))
    p.box(IRON, (-0.883, 0.979, 0), (0.437, 0.027, 0.583))
    for j in range(6):
        p.box("60743e", (-1.061 + j * 0.072, 1.003, 0), (0.035, 0.037, 0.524))
    # Forward hull has a real ring opening and a crew space under the turret.
    p.box(coat, (0.959, 0.977, 0), (0.873, 0.034, 1.18))
    p.drum("000000", 1.111, 0.98, 0, 0.305, 0.149, "cut")
    p.box(coat, (1.356, 0.727, 0), (0.04, 0.517, 1.12))
    p.box(IRON, (1.307, 0.46, 0), (0.189, 0.079, 0.886))
    p.box(dark, (0.554, 0.697, 0), (0.038, 0.641, 0.946))
    p.box(dark, (0.953, 0.537, 0), (0.877, 0.029, 1.075))
    p.box("704328", (0.804, 0.616, 0), (0.261, 0.138, 0.382), "leather")
    p.box(IRON, (1.225, 0.71, 0), (0.043, 0.354, 0.45))
    for side in (-1, 1):
        z = 0.483 * side
        p.box(coat, (0.937, 0.743, z), (0.873, 0.468, 0.034))
        p.box(coat, (-0.881, 0.759, z), (0.679, 0.424, 0.032))
        p.box(coat, (0.968, 0.629, side * 0.618), (0.735, 0.151, 0.249))
        p.box("000000", (0.971, 0.629, side * 0.618), (0.643, 0.086, 0.165), "cut")
        p.box(stripe, (1.098, 0.637, side * 0.744), (0.092, 0.17, 0.047))
        p.box(dark, (-0.914, 0.645, side * 0.612), (0.572, 0.153, 0.226))
        p.box("000000", (-0.914, 0.645, side * 0.612), (0.492, 0.095, 0.15), "cut")
        p.box(RUST, (-1.214, 0.634, side * 0.646), (0.068, 0.102, 0.136), "plastic")
        p.rod(IRON, (-0.641, 0.826, 0.578 * side), (-1.298, 0.826, 0.578 * side), 0.068)
        p.rod(STEEL, (-1.317, 0.826, 0.578 * side), (-1.218, 0.826, 0.578 * side), 0.073)
        p.rod("000000", (-1.339, 0.826, 0.578 * side), (-0.713, 0.826, 0.578 * side), 0.043, "cut")
        p.box(dark, (-0.75, 0.826, 0.524 * side), (0.12, 0.154, 0.118))
        p.rod(IRON, (1.35, 0.839, 0.392 * side), (1.428, 0.839, 0.392 * side), 0.088)
        p.rod("ffdf8d", (1.424, 0.839, 0.392 * side), (1.451, 0.839, 0.392 * side), 0.062, "ceramic")
        p.box(stripe, (1.387, 0.631, 0.373 * side), (0.06, 0.068, 0.328))
    p.drum(IRON, 1.111, 1.016, 0, 0.397, 0.083)
    p.drum("000000", 1.111, 1.014, 0, 0.289, 0.148, "cut")
    head = Part(parts, "turret", (0.992, 1.074, 0), ("pulse", "y", -49))
    head.drum(dark, 0.992, 1.126, 0, 0.403, 0.108)
    head.drum("000000", 0.992, 1.121, 0, 0.349, 0.16, "cut")
    head.drum(coat, 0.992, 1.328, 0, 0.507, 0.348)
    head.drum(stripe, 0.992, 1.309, 0, 0.514, 0.064)
    head.drum("000000", 0.992, 1.337, 0, 0.455, 0.337, "cut")
    head.drum(dark, 0.992, 1.498, 0, 0.483, 0.04)
    head.drum("000000", 0.952, 1.487, 0, 0.184, 0.198, "cut")
    head.drum(IRON, 0.952, 1.531, 0, 0.213, 0.034)
    head.drum(coat, 0.952, 1.582, 0, 0.177, 0.086)
    head.box(IRON, (1.145, 1.614, 0), (0.09, 0.083, 0.194))
    head.box("87c9c4", (1.191, 1.613, 0), (0.027, 0.043, 0.152), "ceramic")
    head.bar(IRON, (0.753, 1.469, -0.279), (0.705, 1.98, -0.317), 0.017)
    head.ball(stripe, (0.705, 1.98, -0.317), 0.032)
    for side in (-1, 1):
        head.box(BONE, (0.994, 1.329, side * 0.503), (0.063, 0.213, 0.048))
        head.box(BONE, (0.994, 1.329, side * 0.501), (0.212, 0.063, 0.051))
        head.box(STEEL, (1.202, 1.385, side * 0.143), (0.201, 0.143, 0.061))
    head.disc(dark, 1.454, 1.332, 0, 0.148, 0.388)
    head.rod(IRON, (1.259, 1.34, 0), (2.589, 1.34, 0), 0.078)
    head.rod(coat, (1.517, 1.34, 0), (1.93, 1.34, 0), 0.115)
    head.rod(dark, (2.395, 1.34, 0), (2.658, 1.34, 0), 0.106)
    head.rod("000000", (1.366, 1.34, 0), (2.623, 1.34, 0), 0.044, "cut")
    head.rod(stripe, (2.401, 1.34, 0), (2.477, 1.34, 0), 0.115)
    head.rod(RED, (2.646, 1.34, 0), (2.709, 1.34, 0), 0.104, "rubber")
    # Leave room between the rotating ring and the driver's instruments.
    parts[-1]["pivot"][0] = 1.111
    for b in head.ops:
        b[3] = round(b[3] + 0.119, 5)
        if b[0] in ("bar", "rod"):
            b[6] = round(b[6] + 0.119, 5)
    # Resolve the thick, bored casting before the smaller running gear. The
    # intermediate solid blank is larger than the finished hollow part.
    parts.insert(1, parts.pop())
    d = design(
        "Scout Tank",
        "Drive the scout through the fort. Ten road wheels turn inside fixed track covers. Tap Horn to swing the turret. The orange cap seals the display barrel. Look through the deck to find the engine and crew seat.",
        "ride",
        "horn",
        3.9,
        parts,
        seat=(-0.23, 0.99, 0),
    )
    return check(dict(d, footrests=foot))


def course(volumes):
    """Use only the three inspected designs for this yard's measured clearances."""
    from .design import digest, encode, need

    gate, jeep, tank = [digest(encode(f())) for f in (gatehouse, trail_jeep, scout_tank)]
    need(set(volumes) == {gate, jeep, tank}, "Select the gatehouse, Trail 4x4 and Scout Tank only")
    # Rear reach, front reach and half width in metres, including the jeep's mirrors.
    return {"gate": gate, "rides": {jeep: [1.60, 1.54, 0.86], tank: [1.34, 2.83, 0.824]}}
