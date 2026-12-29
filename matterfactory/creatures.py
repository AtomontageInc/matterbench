"""Town and pasture animals. Paws, tails, collars and wings share a rest frame."""

from math import cos, sin, tau

from .design import need
from .town_kit import CHARCOAL, GOLD, IVORY, RED, TEAL, Kit, color, tone

EYE = "1b2531"
PINK = "dc8478"
SNOW = "fff3d4"
COATS = {
    "dog": (
        "Harbour Hound",
        "b96c31",
        "Start the wag and watch the head cock to one side. Turn to see the brass name tag and the white tail tip.",
        ("dog", "hound", "puppy", "pet", "companion"),
    ),
    "cat": (
        "Ginger on Watch",
        "d67530",
        "Start the tail swishing. The tabby looks left and right. Check the stripes, ear linings, whiskers and sock paws.",
        ("cat", "tabby", "kitten", "pet", "companion"),
    ),
    "sheep": (
        "Meadow Sheep",
        "e8d6ad",
        "Lower the head to graze and raise it again. Slice through the wool to see the dark fleece lining and the bell clapper.",
        ("sheep", "lamb", "farm", "flock", "livestock", "wool"),
    ),
    "dragon": (
        "Bramble Hatchling",
        "278878",
        "Start a wing beat and watch the curled tail. Try a cut along the ridged back to find the golden breast plates and folded wing ribs.",
        ("monster", "dragon", "fantasy", "hatchling", "wings", "creature"),
    ),
}


def paw(p, x, z, c, foot, *, front=False):
    a = 1 if x > 0 else -1
    p.bar(c, (x, 0.107, z), (x * 0.95, 0.415, z), 0.082 if front else 0.104, "fabric")
    if not front:
        p.ball(c, (x, 0.316, z - 0.034), 0.125, "fabric")
    p.post(foot, x, 0.047, z, 0.08, 0.134, "fabric")
    p.block(foot, x, 0.0, z + 0.022, 0.166, 0.087, 0.199, "fabric")
    for j in (-1, 0, 1):
        p.ball(tone(foot, -0.09 if j else 0), (x + j * 0.055 * a, 0.05, z + 0.108), 0.049, "fabric")


def eyes(p, c, x, y, z, cat=False):
    for sign in (-1, 1):
        xx = sign * x
        p.disc(EYE, xx, y, z, 0.05, 0.031, "ceramic")
        if cat:
            p.disc("a9c34b", xx, y, z + 0.016, 0.041, 0.023, "ceramic")
            p.block(EYE, xx, y - 0.043, z + 0.031, 0.018, 0.088, 0.022, "ceramic")
        else:
            p.disc(c, xx, y - 0.007, z + 0.017, 0.04, 0.021, "ceramic")
            p.disc(EYE, xx, y + 0.006, z + 0.024, 0.032, 0.024, "ceramic")
        p.ball("ffffff", (xx - 0.014, y + 0.019, z + 0.037), 0.013, "ceramic")


def pet(k, c, cat):
    p = k.part("coat")
    # Rounded outer coat and continuous inner flannel. The bib wraps the chest.
    p.bar(c, (0, 0.398, -0.264), (0, 0.398, 0.224), 0.218, "fabric")
    p.bar(tone(c, -0.38), (0, 0.401, -0.264), (0, 0.401, 0.224), 0.172, "fabric")
    p.bar(SNOW, (0, 0.318, -0.121), (0, 0.315, 0.249), 0.155, "fabric")
    for sign in (-1, 1):
        paw(p, sign * 0.134, -0.283, c, SNOW)
        paw(p, sign * 0.132, 0.221, c, SNOW, front=True)
        for j in range(3):
            z = -0.24 + j * 0.119
            if cat:
                p.bar(
                    tone(c, -0.39),
                    (sign * 0.113, 0.573, z),
                    (sign * 0.206, 0.382, z - 0.031),
                    0.033,
                    "fabric",
                )
            elif j != 1:
                p.ball(tone(c, -0.31), (sign * 0.137, 0.454, z - 0.03), 0.108 - 0.018 * j, "fabric")
    p.post(c, 0, 0.387, 0.255, 0.177, 0.224, "fabric")
    p.post(RED if cat else TEAL, 0, 0.558, 0.255, 0.193, 0.067, "leather")
    p.disc(GOLD, 0, 0.519, 0.45, 0.064, 0.033, "bronze")
    p.ball("ffe988", (0, 0.531, 0.471), 0.023, "gold")
    h = k.part("snout", (0, 0.66, 0.273), ("rock", "y" if cat else "z", 27 if cat else 9))
    h.post(c, 0, 0.644, 0.279, 0.082, 0.045, "fabric")
    h.block(c, 0, 0.691, 0.282, 0.426, 0.338, 0.348, "fabric")
    h.block(c, 0, 0.659, 0.284, 0.319, 0.404, 0.292, "fabric")
    for sign in (-1, 1):
        h.ball(c, (sign * 0.155, 0.811, 0.27), 0.108, "fabric")
        if cat:
            # Stepped triangular ears with a second layer of rose felt.
            for j in range(6):
                h.block(
                    tone(c, -0.135),
                    sign * (0.148 + 0.009 * j),
                    0.996 + 0.033 * j,
                    0.254,
                    0.177 - 0.027 * j,
                    0.037,
                    0.119 - 0.011 * j,
                    "fabric",
                )
                if j < 4:
                    h.block(
                        PINK,
                        sign * (0.148 + 0.009 * j),
                        1.019 + 0.031 * j,
                        0.316 - 0.006 * j,
                        0.123 - 0.03 * j,
                        0.034,
                        0.033,
                        "fabric",
                    )
                if j < 3:
                    h.block(
                        tone(c, -0.41),
                        sign * (0.029 + 0.053 * j),
                        0.949 + 0.027 * j,
                        0.451,
                        0.026,
                        0.097 - 0.025 * j,
                        0.031,
                        "fabric",
                    )
            for j in range(3):
                h.line(
                    IVORY,
                    (sign * 0.061, 0.766, 0.471),
                    (sign * 0.325, 0.712 + 0.061 * j, 0.5),
                    0.011,
                    "fabric",
                )
        else:
            h.bar(tone(c, -0.43), (sign * 0.19, 0.972, 0.226), (sign * 0.265, 0.79, 0.153), 0.09, "fabric")
            h.ball(tone(c, -0.41), (sign * 0.227, 0.797, 0.162), 0.101, "fabric")
            h.block(SNOW, sign * 0.102, 0.96, 0.449, 0.076, 0.033, 0.026, "fabric")
        h.ball(SNOW, (sign * 0.046, 0.757, 0.443), 0.061 if cat else 0.081, "fabric")
    if not cat:
        h.block(SNOW, 0, 0.762, 0.454, 0.072, 0.264, 0.04, "fabric")
        h.block(PINK, 0, 0.677, 0.501, 0.073, 0.064, 0.051, "fabric")
    eyes(h, "815339", 0.112, 0.873, 0.457, cat)
    h.block(
        PINK if cat else EYE,
        0,
        0.779,
        0.502 if cat else 0.536,
        0.062 if cat else 0.109,
        0.042 if cat else 0.063,
        0.063,
        "rubber",
    )
    tail = k.part("tail", (0, 0.448, -0.438), ("rock", "y", 29 if cat else 42))
    p.ball(c, (0, 0.464, -0.428), 0.071, "fabric")
    if cat:
        for i in range(10):

            def tip(j):
                return (0.022 * j, 0.523 + 0.071 * j, -0.57 - 0.124 * sin(j * 0.39))

            tail.bar(SNOW if i > 7 else tone(c, -0.34 * (i % 2)), tip(i), tip(i + 1), 0.053, "fabric")
    else:
        tail.bar(c, (0, 0.511, -0.568), (0, 0.852, -0.814), 0.064, "fabric")
        tail.bar(SNOW, (0, 0.806, -0.781), (0, 0.919, -0.932), 0.067, "fabric")


def sheep(k, c):
    p = k.part("fleece")
    dark = "503e40"
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, z = 0.211 * sx, 0.324 * sz
            p.post(dark, x, 0.028, z, 0.067, 0.436, "fabric")
            p.block(CHARCOAL, x, 0, z + 0.024, 0.136, 0.116, 0.176, "rubber")
            p.bar(c, (x, 0.259, z), (x, 0.547, z), 0.099, "fabric")
    p.bar("694932", (0, 0.533, -0.334), (0, 0.533, 0.272), 0.289, "fabric")
    for i in range(5):
        for j in range(9):
            a = tau * (j + 0.41 * (i % 2)) / 9
            p.ball(
                tone(c, 0.061 * ((i + j) % 5)),
                (0.248 * cos(a), 0.578 + 0.198 * sin(a), -0.417 + i * 0.176),
                0.163,
                "fabric",
            )
    p.ball(IVORY, (0, 0.638, -0.564), 0.135, "fabric")
    p.bar(dark, (0, 0.622, 0.257), (0, 0.755, 0.457), 0.147, "fabric")
    p.disc(RED, 0, 0.749, 0.479, 0.186, 0.06, "leather")
    p.line("b77b35", (0.151, 0.674, 0.417), (0.252, 0.518, 0.413), 0.029, "bronze")
    p.ring(GOLD, 0.252, 0.366, 0.413, 0.099, 0.165, 0.032, "bronze")
    p.post(GOLD, 0.252, 0.512, 0.413, 0.075, 0.051, "bronze")
    p.post(CHARCOAL, 0.252, 0.369, 0.413, 0.017, 0.153)
    p.ball("985029", (0.252, 0.367, 0.413), 0.043, "bronze")
    h = k.part("graze", (0, 0.70, 0.612), ("swing", "x", 62))
    h.bar(dark, (0, 0.801, 0.781), (0, 0.668, 0.95), 0.174, "fabric")
    h.block("66504a", 0, 0.648, 0.761, 0.365, 0.261, 0.25, "fabric")
    for s in (-1, 1):
        h.bar("4c3831", (s * 0.152, 0.855, 0.763), (s * 0.342, 0.777, 0.679), 0.063, "fabric")
        h.bar("cb8274", (s * 0.172, 0.853, 0.797), (s * 0.326, 0.784, 0.708), 0.043, "fabric")
        h.ball("2b2427", (s * 0.067, 0.651, 1.11), 0.027, "rubber")
        h.ball(c, (s * 0.117, 0.96, 0.758), 0.137, "fabric")
    h.ball(SNOW, (0, 0.978, 0.836), 0.132, "fabric")
    eyes(h, "936343", 0.128, 0.814, 0.94)


def dragon(k, c):
    p = k.part("scales")
    jade = tone(c, -0.38)
    p.bar(c, (0, 0.47, -0.367), (0, 0.566, 0.239), 0.314, "leather")
    p.bar(jade, (0, 0.477, -0.336), (0, 0.58, 0.235), 0.251, "leather")
    for s in (-1, 1):
        for j in (-1, 1):
            x, z = s * 0.243, j * 0.329
            p.bar(c, (x, 0.164, z), (x * 0.945, 0.475, z), 0.133, "leather")
            p.block(jade, x, 0.004, z + 0.072, 0.237, 0.194, 0.323, "leather")
            for i in (-1, 0, 1):
                p.bar(
                    SNOW,
                    (x + 0.075 * i, 0.086, z + 0.2),
                    (x + 0.078 * i, 0.063, z + 0.291),
                    0.039,
                    "ceramic",
                )
            p.ball(tone(c, -0.137), (x, 0.39, z), 0.164, "leather")
    p.bar(c, (0, 0.494, 0.174), (0, 0.926, 0.454), 0.256, "leather")
    for j in range(6):
        p.block(
            tone(GOLD, 0.065 * (j % 3)),
            0,
            0.235 + 0.104 * j,
            0.526 + 0.032 * j,
            0.277 + 0.028 * (j % 2),
            0.114,
            0.145,
            "leather",
        )
        p.ball(IVORY, (0, 0.71 + 0.055 * j, -0.466 + j * 0.151), 0.091, "ceramic")
    p.block(c, 0, 0.849, 0.472, 0.618, 0.453, 0.548, "leather")
    p.block(tone(c, 0.202), 0, 0.831, 0.773, 0.528, 0.204, 0.381, "leather")
    p.block(CHARCOAL, 0, 0.791, 0.768, 0.497, 0.053, 0.359, "leather")
    p.block("e1ac59", 0, 0.726, 0.763, 0.482, 0.075, 0.319, "leather")
    for s in (-1, 1):
        x = 0.208 * s
        p.ball(c, (x, 1.12, 0.587), 0.161, "leather")
        p.bar(GOLD, (s * 0.221, 1.241, 0.425), (s * 0.316, 1.467, 0.098), 0.079, "ceramic")
        p.bar(IVORY, (s * 0.293, 1.413, 0.152), (s * 0.346, 1.542, -0.058), 0.047, "ceramic")
        p.ball(EYE, (0.166 * s, 0.997, 0.944), 0.044, "ceramic")
        for j in range(3):
            p.post(SNOW, s * (0.184 - j * 0.051), 0.785, 0.949, 0.021, 0.072, "ceramic")
            p.bar(
                jade,
                (0.28 * s, 1.124 - 0.084 * j, 0.493),
                (0.487 * s, 1.263 - j * 0.116, 0.292),
                0.054,
                "leather",
            )
        p.bar(jade, (s * 0.186, 0.615, -0.19), (s * 0.302, 0.681, -0.164), 0.067, "leather")
        w = k.part("wing_l" if s < 0 else "wing_r", (s * 0.291, 0.687, -0.195), ("rock", "z", s * 26))
        # A scalloped membrane lies between the spars. Each rib is solid.
        prev = None
        for j in range(21):
            t = j / 20
            x = s * (0.43 + 0.965 * t)
            y = 0.696 + 0.504 * t + 0.098 * sin(t * 3.142)
            z = -0.159 - 0.183 * t
            depth = 0.127 + 0.58 * sin(t * 3.142) + 0.084 * cos(t * tau * 3)
            w.block(
                "db773b" if j % 7 else jade, x, y - 0.038, z - depth / 2, 0.067, 0.067, depth, "leather"
            )
            if j in (4, 10, 16):
                w.line(GOLD, (x, y + 0.003, z), (x, y + 0.002, z - depth - 0.042), 0.028, "ceramic")
            if prev is not None:
                w.bar(jade, prev, (x, y, z), 0.047, "leather")
            prev = x, y, z
        w.bar(IVORY, prev, (s * 1.478, 1.276, -0.456), 0.037, "ceramic")
    eyes(p, "d88027", 0.204, 1.139, 0.736, True)
    u = k.part("tail", (0, 0.467, -0.628), ("rock", "y", 22))
    for j in range(8):

        def tip(i):
            return (0.005 * i * i, 0.466 - 0.068 * i + 0.013 * i * i, -0.836 - 0.129 * i)

        u.bar(tone(c, -0.125 * (j % 2)), tip(j), tip(j + 1), 0.124 - 0.009 * j, "leather")
        x, y, z = tip(j)
        u.ball(GOLD, (x, y + 0.118 - 0.009 * j, z), 0.047, "ceramic")
    u.ball("f8ac3f", tip(8), 0.079, "ceramic")


def creature(kind="dog", *, tint=None):
    need(isinstance(kind, str) and kind in COATS, "Choose a known creature")
    name, c, story, tags = COATS[kind]
    if tint is not None:
        c = color(tint)
    k = Kit()
    if kind == "sheep":
        sheep(k, c)
    elif kind == "dragon":
        dragon(k, c)
    else:
        pet(k, c, kind == "cat")
    return k.finish(
        kind,
        "animals",
        name,
        story,
        dict(color=c),
        tags + ("animal", "creature"),
        mode="latch" if kind == "sheep" else "toggle",
        rate={"dog": 1.27, "cat": 0.49, "dragon": 0.69, "sheep": 0.52}[kind],
        cue={"dog": "chirp", "cat": "chime", "dragon": "hiss", "sheep": "bell"}[kind],
    )
