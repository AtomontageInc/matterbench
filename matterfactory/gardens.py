"""Plant, bank and water modules, with solid sections and simple local actions."""

from math import cos, sin, tau
from .town_kit import BARK, COPPER, GOLD, IRON, IVORY, OAK, PINE, RED, TEAL, Kit, circle, tone, color


def trunk(p, base, end, r):
    # Three nested stamps give cut branches real heartwood and sapwood.
    for c, f in ((BARK, 1), ("ba753b", 0.819), ("824322", 0.554)):
        p.line(c, base, end, r * f)


def oak(*, tint=None):
    k = Kit()
    c = color(tint) if tint else "548847"
    p = k.part("orchard")
    p.post("67533a", 0, -0.394, 0, 1.228, 0.386, "soil")
    p.post("70984e", 0, -0.075, 0, 1.247, 0.118, "vegetation")
    trunk(p, (0, -0.227, 0), (0, 3.636, 0), 0.337)
    for j, (x, z) in enumerate(circle(9, 1.163)):
        p.bar(tone(BARK, 0.063 * (j % 3)), (0, 0.582, 0), (x, 0.058, z), 0.152, "wood")
        p.line(
            tone(OAK, -0.06 * (j % 2)),
            (0.262 * x, 0.16, 0.262 * z),
            (0.24 * x, 2.24 + 0.123 * (j % 3), 0.24 * z),
            0.079,
        )
    # A forked, weight-bearing branch. The ropes are spaced around the seat.
    trunk(p, (0, 2.4, 0), (1.205, 3.362, 0), 0.214)
    trunk(p, (1.098, 3.346, 0), (2.575, 3.346, 0), 0.169)
    for j, (x, z) in enumerate(circle(7, 1.672)):
        y = 3.14 + (j % 3) * 0.417
        if j == 0:
            y = 4.46
        trunk(p, (0, 2.38 + 0.104 * (j % 2), 0), (x * 0.763, y - 0.08, z * 0.718), 0.159)
        for side in (-1, 1):
            p.line(
                OAK,
                (x * 0.693, y - 0.211, z * 0.708),
                (x + 0.195 * side, y + 0.518, z - 0.167 * side),
                0.103,
            )
        for i in range(4):
            a = tau * i / 4 + j
            xx, zz = x + 0.563 * cos(a), z + 0.53 * sin(a)
            col = tone(c, (-0.138, 0.061, 0.123, 0.241)[(j + i) % 4])
            p.ball(col, (xx, y + 0.28 + 0.297 * (i % 2), zz), 0.715 - 0.094 * (j % 2), "vegetation")
            if i < 2:
                p.ball(RED if j % 2 else "cd6831", (xx, y - 0.352 + 0.296 * (i % 2), zz), 0.131, "fruit")
        p.ball(tone(c, 0.295), (x * 0.777, y + 0.917, z * 0.879), 0.639, "vegetation")
    for j, (x, z) in enumerate(circle(6, 0.752)):
        p.ball(tone(c, 0.047 * j), (x, 4.633 + 0.148 * (j % 3), z), 0.877, "vegetation")
    p.ball(tone(c, 0.337), (0, 5.271, 0), 0.714, "vegetation")
    for x in (1.43, 2.336):
        p.line("e2be86", (x - 0.083, 3.347, 0), (x + 0.083, 3.347, 0), 0.217, "fabric")
    swing = k.part("swing", (1.883, 3.346, 0), ("rock", "x", 22))
    for x in (1.43, 2.336):
        swing.line("d2ac70", (x, 0.677, 0), (x, 3.119, 0), 0.044, "fabric")
        swing.ball(BARK, (x, 0.641, 0), 0.096, "wood")
    swing.block("8c4327", 1.883, 0.542, 0, 1.16, 0.144, 0.453)
    swing.block(PINE, 1.883, 0.687, 0, 1.16, 0.079, 0.454)
    return k.finish(
        "oak",
        "nature",
        "Orchard Swing",
        "Start the rope swing. Slice across a fork to see the heartwood under the bark, or look underneath for the spreading roots.",
        dict(color=c),
        ("oak", "tree", "orchard", "park", "swing", "fruit"),
        scale=4,
        mode="toggle",
        rate=0.33,
        cue="chirp",
    )


def pine(p, x, y, z, h, c):
    trunk(p, (x, y - 0.025, z), (x, y + 0.907 * h, z), 0.035 * h)
    for t in range(4):
        base = y + h * (0.218 + t * 0.176)
        r = (0.213 - 0.031 * t) * h
        for j in range(4):
            p.post(
                tone(c, -0.143 + j * 0.049 + t * 0.066),
                x,
                base + 0.231 * j,
                z,
                r * (1 - 0.226 * j),
                0.28,
                "vegetation",
            )
        for j in range(7):
            a = j * tau / 7 + t * 0.74
            p.bar(
                tone(c, 0.068 * ((t + j) % 4) - 0.16),
                (x, base + 0.62, z),
                (x + r * 0.918 * cos(a), base + 0.008, z + r * 0.918 * sin(a)),
                0.141,
                "vegetation",
            )
    p.post(tone(c, 0.279), x, y + h * 0.88, z, 0.109, h * 0.137, "vegetation")


def grove(*, tint=None):
    k = Kit()
    c = color(tint) if tint else "256655"
    p = k.part("forest_floor")
    for j, (x, z) in enumerate(((-2.41, 0.655), (-0.39, -1.384), (1.945, -1.21))):
        p.post("674636", x, -0.436, z, 1.715, 0.435, "soil")
        p.post("85914a", x, -0.119, z, 1.742, 0.155, "vegetation")
        pine(p, x, 0, z, (5.193, 6.192, 4.363)[j], c)
    p.block("615447", 0.412, -0.359, 0.749, 5.684, 0.35, 1.488, "soil")
    p.block("729344", 0.412, -0.07, 0.749, 5.682, 0.119, 1.492, "vegetation")
    for i in range(2):
        h = 0.349 + 0.565 * i
        for side in (-1, 1):
            p.ball("899078", (-1.715 + side * 0.272, 0.017, h - 0.084), 0.29 - i * 0.054, "brick")
    for sign in (-1, 1):
        for j in range(4):
            x = -1.24 + 0.322 * j
            z = 0.608 * sign + 0.731
            p.post(IVORY, x, 0.014, z, 0.066, 0.247, "vegetation")
            p.ball("bf4c29", (x, 0.256, z), 0.159, "vegetation")
    # Hinged teaching cross-section. The pale cut face and rings are modelled.
    trunk(p, (0.116, 0.0, 0.715), (0.116, 0.474, 0.715), 0.278)
    p.post(PINE, 0.116, 0.464, 0.715, 0.254, 0.101)
    p.post("7d431c", 0.116, 0.524, 0.715, 0.137, 0.084)
    for sign in (-1, 1):
        p.block(COPPER, 0.116, 0.35, 0.715 + 0.26 * sign, 0.166, 0.556, 0.091, "copper")
    t = k.part("tilting_pine", (0.116, 0.823, 0.715), ("swing", "z", -76))
    pine(t, 0.116, 0.841, 0.715, 3.266, c)
    t.post(PINE, 0.116, 0.798, 0.715, 0.146, 0.11)
    t.disc(IRON, 0.116, 0.823, 0.715, 0.159, 0.411, "steel")
    return k.finish(
        "grove",
        "nature",
        "Pine Forest Edge",
        "Tip the small demonstration pine to reveal its stump and cut face. Return it upright, then compare the four crowns in section.",
        dict(color=c),
        ("pine", "tree", "forest", "woodland", "stump", "conifer"),
        scale=5,
        cue="clack",
        rate=0.53,
    )


def river():
    k = Kit()
    p = k.part("banks")
    # A solid blue waterline insert lets the host replace water independently.
    p.block("534333", 0, -0.779, 0, 8.48, 0.327, 5.917, "soil")
    p.block("245364", 0, -0.483, 0, 4.34, 0.235, 5.938, "ice")
    for side in (-1, 1):
        p.block("89735a", 3.139 * side, -0.528, 0, 2.314, 0.5, 5.93, "soil")
        p.block("739745", 3.139 * side, -0.104, 0, 2.35, 0.143, 5.937, "vegetation")
        for j in range(14):
            z = -2.727 + j * 0.414
            p.ball(
                ("87928b", "c6b28b", "988b75")[j % 3],
                (side * (1.965 - (j % 2) * 0.103), -0.181, z),
                0.246 + 0.052 * (j % 2),
                "brick",
            )
            if abs(z) > 1.21:
                x = side * 1.666
                p.line(
                    "788530",
                    (x, -0.413, z),
                    (x + 0.146, -0.038 + 0.128 * (j % 3), z + 0.057),
                    0.051,
                    "vegetation",
                )
                p.line("879843", (x, -0.417, z), (x - 0.157, 0.103, z), 0.035, "vegetation")
        for a in (-1, 1):
            z = a * 0.914
            p.post(BARK, 2.358 * side, -0.452, z, 0.137, 2.319)
            p.post(COPPER, 2.358 * side, 1.718, z, 0.173, 0.178, "copper")
            p.post(BARK, 3.781 * side, -0.24, z, 0.121, 1.062)
            p.line(PINE, (3.791 * side, 0.775, z), (2.382 * side, 0.842, z), 0.072)
        p.block("877253", 2.32 * side, -0.329, 0, 0.343, 0.315, 1.721, "brick")
        for j in range(4):
            p.line(
                "abe8ec",
                (side * (0.379 + 0.227 * j), -0.258, -2.565 + 0.237 * j),
                (side * (0.417 + 0.211 * j), -0.258, -1.95 + 0.41 * j),
                0.046,
                "ice",
            )
    p.block("2c899a", 0, -0.349, 0, 4.239, 0.085, 5.926, "ice")
    for side in (-1, 1):
        x = 2.143 * side
        p.cut(x, -0.022, 0, 1.215, 0.452, 1.725)
        p.cut(x, -0.088, 0, 0.331, 0.657, 1.718)
        leaf = k.part(
            "bridge_w" if side < 0 else "bridge_e", (x, 0.122, 0), ("swing", "z", -side * 67), window=(0, 1)
        )
        leaf.disc(IRON, x, 0.115, 0, 0.114, 1.665, "steel")
        for i in range(10):
            leaf.block(
                tone(OAK, 0.047 * (i % 3)), x - side * (0.127 + i * 0.209), 0.092, 0, 0.195, 0.121, 1.528
            )
        for sz in (-1, 1):
            z = sz * 0.628
            leaf.block(BARK, x - 1.071 * side, -0.009, z, 2.091, 0.131, 0.149)
            for i in (0, 1, 2):
                leaf.post(OAK, x - side * (0.164 + i * 0.875), 0.183, z, 0.062, 0.589)
            leaf.block(PINE, x - 1.051 * side, 0.736, z, 1.974, 0.098, 0.118)
    return k.finish(
        "river",
        "nature",
        "Reedbank Drawbridge",
        "Raise both leaves to open the river channel. Look below the planking for the twin stringers, bank stones and reeds. The blue strip is a solid waterline insert.",
        {},
        ("river", "canal", "water", "bridge", "stream", "drawbridge", "bank"),
        scale=4,
        rate=0.46,
        cue="bell",
    )


def island():
    k = Kit()
    p = k.part("sandbar")
    p.post("574535", 0, -0.473, 0, 2.776, 0.423, "soil")
    p.post("d9a955", 0, -0.277, 0, 3.17, 0.238, "sand")
    p.post("f3d09a", -0.57, -0.135, -0.286, 2.463, 0.31, "sand")
    p.post("86984a", -0.841, 0.096, -0.435, 1.654, 0.194, "vegetation")
    for j in range(10):
        a, b = j / 10, (j + 1) / 10
        x = -1.31 + 0.827 * a * a
        u = -1.31 + 0.827 * b * b
        p.line(
            tone(BARK, 0.037 * (j % 4)),
            (x, 0.227 + 3.696 * a, -0.42),
            (u, 0.246 + 3.696 * b, -0.42),
            0.246 - 0.093 * a,
        )
        p.line(PINE, (x, 0.227 + 3.696 * a, -0.42), (x + 0.025, 0.296 + 3.696 * a, -0.42), 0.25 - 0.092 * a)
    x, z = -0.477, -0.42
    for j in range(10):
        a = j * tau / 10
        u, v = cos(a), sin(a)
        end = 1.773 if j % 2 else 1.463
        y = 4.52 if j % 2 else 4.808
        tip = y - 1.119
        p.bar("316430", (x, 3.828, z), (x + u * 0.823, y, z + v * 0.823), 0.108, "vegetation")
        p.bar(
            "426b31",
            (x + u * 0.823, y, z + v * 0.823),
            (x + u * end, tip, z + v * end),
            0.089,
            "vegetation",
        )
        for i in range(5):
            n = i / 5
            px = x + u * (0.798 + (end - 0.806) * n)
            pz = z + v * (0.798 + (end - 0.806) * n)
            for s in (-1, 1):
                p.bar(
                    tone("578a35", 0.047 * ((i + j) % 5)),
                    (px, y - 1.109 * n, pz),
                    (px + u * 0.137 + s * v * 0.299, y - 0.32 - 1.104 * n, pz + v * 0.137 - s * u * 0.299),
                    0.118 - 0.013 * i,
                    "vegetation",
                )
        if j % 3 == 0:
            p.ball("814a25", (x + u * 0.227, 3.821, z + v * 0.235), 0.183, "fruit")
    for j, (xx, zz) in enumerate(circle(7, 1.374, -0.855, -0.445)):
        for t in range(3):
            p.line(
                ("539157", "30755d", "758d42")[t],
                (xx, 0.22, zz),
                (xx + 0.245 * (t - 1), 0.612 + 0.116 * (j % 3), zz + 0.119 * t),
                0.072,
                "vegetation",
            )
    # A hoisted rescue pennant. The sleeve follows the mast's actual axis.
    p.post(BARK, 1.656, -0.185, 0.793, 0.078, 2.992)
    p.ball(GOLD, (1.656, 2.833, 0.793), 0.124, "bronze")
    p.post("807464", 1.656, -0.194, 0.793, 0.377, 0.412, "brick")
    flag = k.part("rescue_flag", (1.656, 0.824, 0.793), ("slide", "y", 1.379))
    flag.ring(IVORY, 1.656, 0.482, 0.793, 0.168, 0.895, 0.07, "fabric")
    flag.block(RED, 2.237, 0.593, 0.793, 0.945, 0.667, 0.107, "fabric")
    flag.block(IVORY, 2.22, 0.672, 0.793, 0.138, 0.502, 0.123, "fabric")
    flag.block(IVORY, 2.22, 0.868, 0.793, 0.51, 0.132, 0.124, "fabric")
    return k.finish(
        "island",
        "nature",
        "Signal Island",
        "Raise the red signal flag. Section the palm to follow its curved trunk, coconuts and fronds into the sand and living topsoil.",
        {},
        ("beach", "island", "oasis", "palm", "coast", "sand"),
        scale=4,
        cue="horn",
        rate=0.6,
    )


def garden():
    k = Kit()
    p = k.part("beds")
    for z in (-0.934, 0.934):
        p.block(BARK, 0, 0.012, z, 2.284, 0.082, 0.141)
    for side in (-1, 1):
        x = side * 0.608
        p.block("6e492f", x, 0, 0, 1.081, 0.559, 2.245, "soil")
        p.block("503b29", x, 0.507, 0, 1.086, 0.072, 2.247, "soil")
        for n in range(3):
            for a in (-1, 1):
                p.block(
                    tone(OAK, 0.055 * (n % 2)), x + a * 0.546, 0.017 + 0.184 * n, 0, 0.072, 0.178, 2.244
                )
                p.block(tone(PINE, -0.056 * (n % 2)), x, 0.017 + 0.184 * n, a * 1.107, 1.154, 0.181, 0.076)
        for i in range(5):
            z = (i - 2) * 0.393
            for sign in (-1, 1):
                u = x + 0.217 * sign
                if side < 0:
                    p.post("f48329", u, 0.239, z, 0.074, 0.369, "food")
                    p.ball("ff913b", (u, 0.585, z), 0.108, "food")
                    p.post("feca63", u, 0.298, z, 0.032, 0.277, "food")
                else:
                    p.ball("9d3852", (u, 0.515, z), 0.147, "food")
                    p.ball("ffded4", (u, 0.505, z), 0.105, "food")
                    p.post("b54a70", u, 0.287, z, 0.035, 0.238, "food")
                for a in (-1, 1):
                    p.bar(
                        "519b3f" if a < 0 else "718e2d",
                        (u, 0.626, z),
                        (u + 0.092 * a, 0.864 + 0.04 * (i % 3), z + a * 0.058),
                        0.044,
                        "vegetation",
                    )
        for i in (-1, 1):
            p.block(BARK, side * 1.145, 0.0, i * 1.096, 0.101, 1.197, 0.12)
            p.block(BARK, side * 0.102, 0.0, i * 1.096, 0.105, 1.197, 0.12)
            p.block(BARK, x, 1.093, i * 1.096, 1.17, 0.087, 0.108)
        lid = k.part(
            "frame_w" if side < 0 else "frame_e", (side * 1.156, 1.255, 0), ("swing", "z", -side * 71)
        )
        for sign in (-1, 1):
            lid.block(TEAL, x + sign * 0.547, 1.207, 0, 0.072, 0.082, 2.292)
            lid.block(TEAL, x, 1.207, sign * 1.111, 1.152, 0.082, 0.08)
        for j in range(9):
            lid.block(PINE, x, 1.213, (j - 4) * 0.222, 1.059, 0.063, 0.078)
        lid.block(COPPER, x * 0.228, 1.275, 0, 0.067, 0.061, 0.291, "copper")
    return k.finish(
        "kitchen-garden",
        "nature",
        "Kitchen Garden",
        "Lift the two slatted frames. Make a vertical cut into the beds for carrot cores, pale radish flesh and the soil below.",
        {},
        ("garden", "farm", "carrot", "radish", "planter", "crops"),
        scale=2,
        cue="clack",
        rate=0.71,
    )


def lane():
    k = Kit()
    p = k.part("paving")
    # Flush ends make straight and staggered runs possible at a pitch of 8 m.
    p.block("724f38", 0, -0.418, 0, 8, 0.266, 6.287, "soil")
    p.block("b4a186", 0, -0.178, 0, 8, 0.115, 6.25, "mortar")
    for band in range(8):
        offset = band % 2
        for j in range(9 if offset else 8):
            left = max(-4, -4 + j - 0.5 * offset)
            right = min(4, -3 + j - 0.5 * offset)
            p.block(
                ("746d65", "857f77", "6c6661", "797369")[(j * 3 + band) % 4],
                (left + right) / 2,
                -0.091,
                (band - 3.5) * 0.505,
                right - left - 0.018,
                0.099,
                0.489,
                "brick",
            )
    for s in (-1, 1):
        p.block("807063", 0, -0.097, 2.573 * s, 8, 0.169, 1.103, "brick")
        for j in range(8):
            p.block(
                "d9c7aa" if j % 2 else "cdbb9c", j - 3.5, 0.036, 2.639 * s, 0.981, 0.095, 0.913, "brick"
            )
            p.block("a99478", j - 3.5, 0.009, 2.091 * s, 0.978, 0.127, 0.169, "brick")
        x, z = 2.517 * s, 2.678 * s
        p.post(IRON, x, 0.102, z, 0.221, 0.282, "steel")
        p.post(IRON, x, 0.331, z, 0.094, 2.973, "steel")
        p.post(COPPER, x, 2.68, z, 0.137, 0.157, "copper")
        p.line(IRON, (x, 3.019, z), (x, 3.019, z - 0.84 * s), 0.089, "steel")
        p.line(IRON, (x, 2.61, z), (x, 3.027, z - 0.47 * s), 0.051, "steel")
        a = k.part("lamp_left" if s < 0 else "lamp_right", (x, 2.95, z - 0.728 * s), ("rock", "z", s * 12))
        a.post(IRON, x, 2.719, z - 0.728 * s, 0.063, 0.17, "steel")
        a.post(COPPER, x, 2.646, z - 0.728 * s, 0.313, 0.119, "copper")
        a.post("ffd479", x, 2.224, z - 0.728 * s, 0.234, 0.444, "ceramic")
        a.post(IRON, x, 2.168, z - 0.728 * s, 0.282, 0.112, "steel")
        a.post(GOLD, x, 2.063, z - 0.728 * s, 0.103, 0.139, "bronze")
        for xx, zz in circle(4, 0.241, x, z - 0.728 * s):
            a.post(IRON, xx, 2.205, zz, 0.049, 0.542, "steel")
    # A bench and two planters leave a clear 4 m carriageway.
    for s in (-1, 1):
        p.block(BARK, 0.756 * s, 0.113, -2.671, 0.183, 0.501, 0.481)
        p.block(BARK, 0.756 * s, 0.126, -2.939, 0.174, 1.108, 0.163)
    for j in range(3):
        p.block(PINE, 0, 0.607, -2.381 - j * 0.174, 2.138, 0.102, 0.164)
    for j in range(2):
        p.block(OAK, 0, 0.848 + j * 0.216, -2.919, 2.136, 0.174, 0.132)
    for x in (-2.818, 0.412):
        p.ring("93462f", x, 0.128, 2.768, 0.315, 0.38, 0.119, "ceramic")
        p.post("4a3830", x, 0.098, 2.768, 0.228, 0.366, "soil")
        for j, (u, v) in enumerate(circle(6, 0.143, x, 2.768)):
            p.line("507442", (x, 0.429, 2.768), (u, 0.741 + 0.152 * (j % 2), v), 0.066, "vegetation")
            p.ball("ea6f49" if j % 2 else "f1b140", (u, 0.741 + 0.152 * (j % 2), v), 0.098, "vegetation")
    return k.finish(
        "lane",
        "buildings",
        "Lantern Lane",
        "Start the two hanging lamps swaying. Lay sections end to end along X at 8 metre spacing. The brick footpaths flank a four metre road.",
        {},
        ("town", "village", "street", "road", "tile", "sidewalk", "paving", "lighting", "bench"),
        scale=4,
        mode="toggle",
        rate=0.37,
        cue="chime",
    )


def market(*, tint=None):
    k = Kit()
    c = color(tint) if tint else "b43c36"
    p = k.part("stall")
    for s in (-1, 1):
        for t in (-1, 1):
            p.block(BARK, 1.424 * s, 0.0, 0.837 * t, 0.153, 2.584, 0.151)
            p.block(COPPER, 1.424 * s, 0.065, 0.837 * t, 0.192, 0.189, 0.19, "copper")
        p.block(OAK, 0, 2.391, s * 0.837, 3.193, 0.197, 0.173)
        p.block(OAK, s * 1.424, 2.395, 0, 0.155, 0.195, 2.123)
        p.line(OAK, (s * 1.424, 1.876, -0.842), (s * 0.781, 2.472, -0.842), 0.076)
    for i in range(11):
        u = (i - 5) * 0.312
        v = c if i % 2 == 0 else IVORY
        p.block(v, u, 2.534, 0, 0.318, 0.106, 2.23, "fabric")
        p.block(v, u, 2.416, 1.189, 0.318, 0.159, 0.248, "fabric")
        p.block(v, u, 2.237, 1.283, 0.318, 0.21, 0.115, "fabric")
        p.disc(v, u, 2.254, 1.283, 0.152, 0.113, "fabric")
    # Joinery, open shelves for the seller and boxes with fruit cores.
    p.block(OAK, 0, 0.0, 0.584, 2.79, 1.015, 0.689)
    p.cut(0, 0.134, 0.377, 2.503, 0.733, 0.873)
    p.block(BARK, 0, 0.463, 0.571, 2.722, 0.073, 0.639)
    p.block(PINE, 0, 0.973, 0.61, 2.94, 0.119, 0.844)
    for j in range(3):
        u = (j - 1) * 0.86
        p.block(BARK, u, 1.078, 0.551, 0.795, 0.239, 0.657)
        p.cut(u, 1.155, 0.551, 0.667, 0.278, 0.519)
        for t in (-1, 1):
            for x in (-1, 0, 1):
                a = (u + 0.212 * x, 1.286 + 0.044 * abs(x), 0.558 + 0.119 * t)
                p.ball((RED, "8fa53f", "f09235")[j], a, 0.132, "fruit")
                p.ball(("f0de98", "f6edd0", "ffa644")[j], a, 0.091, "food")
                p.post("5e7d33", a[0], a[1] + 0.101, a[2], 0.026, 0.111, "vegetation")
        p.block(OAK, u, 0.219, 0.934, 0.771, 0.582, 0.091)
        p.block(IVORY, u, 1.077, 0.957, 0.352, 0.223, 0.058, "fabric")
        p.disc((RED, "8fa53f", "f09235")[j], u, 1.212, 0.984, 0.065, 0.038, "fruit")
    for i in (-1, 1):
        p.block(TEAL, i * 0.921, 0.092, 0.183, 0.387, 0.314, 0.252)
        p.block(tone(TEAL, -0.212), i * 0.921, 0.318, 0.183, 0.394, 0.076, 0.253)
    for s in (-1, 1):
        p.block(COPPER, 1.421 * s, 1.771, 0.998, 0.108, 0.096, 0.337, "copper")
    blind = k.part("awning", (0, 1.808, 1.119), ("swing", "x", -98))
    for j in range(5):
        blind.block(tone(OAK, 0.045 * j), 0, 1.084 + j * 0.15, 1.118, 2.675, 0.152, 0.094)
    for s in (-1, 1):
        blind.block(BARK, s * 1.163, 1.077, 1.175, 0.113, 0.768, 0.091)
    blind.block(COPPER, 0, 1.135, 1.207, 0.543, 0.089, 0.092, "copper")
    return k.finish(
        "market",
        "buildings",
        "Friday Fruit Stall",
        "Raise the front screen to trade. Walk around to the seller’s shelves. Cut through the fruit to see flesh inside the skins.",
        dict(color=c),
        ("market", "stall", "merchant", "village", "town", "shop", "store", "fruit"),
        scale=2,
        cue="bell",
        rate=0.77,
    )
