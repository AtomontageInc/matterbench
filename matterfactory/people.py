"""Town characters. Jointed, non-autonomous figures with costume and prop variants."""

from math import cos, sin, tau

from .design import need
from .town_kit import BARK, CHARCOAL, COPPER, GOLD, IRON, IVORY, OAK, PINE, RED, TEAL, Kit, color, tone

TIN = "98b1c2"
BOOT = "58342c"
ROLES = {
    "baker": (
        "Mara the Baker",
        "b04432",
        "be754b",
        "452c2d",
        "Start a wave and a turn of the head. Look in the basket for crusty rolls, a croissant and the baker’s check cloth.",
        ("baker", "merchant", "market", "vendor", "shopkeeper", "basket"),
    ),
    "knight": (
        "West Gate Knight",
        "365992",
        "854c34",
        "29282b",
        "Raise the striped watch shield and lift the visor. Close to stand at ease. Cut through the shield for its planks and bronze boss.",
        ("knight", "guard", "soldier", "armour", "armor", "shield", "medieval", "helmet"),
    ),
    "scout": (
        "Fern the Ranger",
        "34705a",
        "da9268",
        "7c3921",
        "Raise the brass spyglass and look up. Check the trail pack for bedroll straps, a canteen and a folded map. The glass is a prop.",
        ("ranger", "adventurer", "scout", "explorer", "pack", "binoculars"),
    ),
    "wizard": (
        "Orchard Wizard",
        "7051a0",
        "9f623f",
        "e3d3b8",
        "Set the little sun inside the staff turning. The wizard nods and waves. Look for the stitched stars, hat band and silver braid.",
        ("wizard", "mage", "magic", "fantasy", "sorcerer", "staff"),
    ),
}


def clothes(p, role, c, skin):
    # The legs are separate inside the coat, down to the heels and soles.
    for sign in (-1, 1):
        x = sign * 0.113
        p.bar("3d3842", (x, 0.165, 0), (x, 0.823, 0), 0.09, "fabric")
        p.block("28212a", x, 0.0, 0.042, 0.201, 0.058, 0.325, "rubber")
        p.block(BOOT, x, 0.048, 0.045, 0.194, 0.134, 0.294, "leather")
        p.post(BOOT, x, 0.112, 0, 0.104, 0.28, "leather")
        p.post(tone(BOOT, 0.18), x, 0.324, 0, 0.115, 0.066, "leather")
        p.block(COPPER, x, 0.298, 0.101, 0.078, 0.057, 0.024, "bronze")
        p.block("824533", x, 0.092, 0.164, 0.174, 0.058, 0.065, "leather")
        if role == "knight":
            p.post(TIN, x, 0.101, 0, 0.109, 0.266, "steel")
            p.ball(TIN, (x, 0.431, 0.064), 0.099)
            p.block(IRON, x, 0.102, 0.164, 0.194, 0.089, 0.073)
    p.block(tone(c, -0.18), 0, 0.682, 0, 0.475, 0.234, 0.353, "fabric")
    p.block(c, 0, 0.791, 0, 0.435, 0.436, 0.315, "fabric")
    p.block(c, 0, 1.175, 0, 0.492, 0.119, 0.342, "fabric")
    p.post(skin, 0, 1.198, 0.011, 0.086, 0.158, "fabric")
    p.post(tone(c, -0.2), 0, 1.261, 0, 0.169, 0.089, "fabric")
    p.block(BOOT, 0, 0.839, 0, 0.49, 0.108, 0.381, "leather")
    p.block(GOLD, 0, 0.847, 0.197, 0.11, 0.092, 0.03, "bronze")
    p.block(BOOT, 0, 0.868, 0.214, 0.066, 0.048, 0.017, "leather")
    if role == "knight":
        p.block("6e7989", 0, 0.956, 0, 0.463, 0.309, 0.349)
        p.block(TIN, 0, 1.084, 0, 0.51, 0.188, 0.384)
        p.block(c, 0, 0.613, 0.194, 0.262, 0.652, 0.032, "fabric")
        p.block(tone(c, -0.33), 0, 0.599, -0.224, 0.525, 0.652, 0.07, "fabric")
        for i in (-1, 1):
            p.block(GOLD, 0.118 * i, 0.619, 0.208, 0.023, 0.642, 0.023, "fabric")
            p.ball(GOLD, (0.113 * i, 1.221, 0.218), 0.026, "bronze")
        p.block(IVORY, 0, 1.021, 0.214, 0.048, 0.167, 0.033, "fabric")
        p.block(IVORY, 0, 1.099, 0.214, 0.153, 0.046, 0.032, "fabric")
        p.post(IRON, 0, 1.28, 0, 0.19, 0.076)
    elif role == "baker":
        p.block("f2e7c7", 0, 0.584, 0.213, 0.447, 0.365, 0.037, "fabric")
        p.block("ffefcc", 0, 0.915, 0.159, 0.326, 0.299, 0.058, "fabric")
        p.block("decc9b", -0.021, 0.663, 0.237, 0.256, 0.139, 0.028, "fabric")
        for j in (-1, 1):
            p.block(c, 0.045 * j, 0.688, 0.247, 0.037, 0.113, 0.021, "fabric")
            p.line(IVORY, (0.168 * j, 1.162, 0.154), (0.147 * j, 1.299, 0.054), 0.027, "fabric")
        p.post(c, 0, 1.25, 0, 0.193, 0.085, "fabric")
        p.ball(c, (0.121, 1.262, 0.18), 0.055, "fabric")
    elif role == "wizard":
        for i in range(5):
            p.block(
                tone(c, -0.12 + i * 0.031),
                0,
                0.204 + 0.116 * i,
                0,
                0.597 - 0.031 * i,
                0.161,
                0.466 - 0.026 * i,
                "fabric",
            )
        p.block(GOLD, 0, 0.251, 0, 0.603, 0.049, 0.468, "fabric")
        p.block("342557", 0, 0.38, 0.236, 0.153, 0.422, 0.024, "fabric")
        for y in (0.434, 0.568, 0.702):
            p.ball(GOLD, (0, y, 0.247), 0.029, "gold")
        p.post(GOLD, 0, 1.298, 0, 0.181, 0.04, "fabric")
    else:
        p.block(tone(c, -0.244), 0, 0.823, -0.26, 0.439, 0.454, 0.276, "leather")
        p.block("895533", 0, 1.127, -0.338, 0.456, 0.136, 0.181, "leather")
        p.bar("b98045", (-0.261, 1.306, -0.317), (0.261, 1.306, -0.317), 0.087, "fabric")
        for i in (-1, 1):
            p.line(BOOT, (0.163 * i, 1.306, -0.317), (0.104 * i, 1.306, -0.317), 0.096, "leather")
            p.block(BOOT, 0.165 * i, 0.95, 0.165, 0.057, 0.347, 0.053, "leather")
            p.ball(GOLD, (0.165 * i, 1.146, 0.193), 0.026, "bronze")
        p.line(IVORY, (-0.207, 0.86, -0.392), (-0.207, 1.278, -0.392), 0.062, "fabric")
        p.post(TEAL, 0.256, 0.812, -0.224, 0.102, 0.198, "aluminium")
        p.post(IRON, 0.256, 1.00, -0.224, 0.055, 0.069, "steel")
        p.post(RED, 0, 1.25, 0, 0.192, 0.086, "fabric")


def face(p, role, c, skin, hair):
    # A toy face, with inset irises, nose, cheeks and a shaped fringe.
    p.block(skin, 0, 1.393, 0.014, 0.407, 0.332, 0.343, "fabric")
    p.block(skin, 0, 1.369, 0.024, 0.313, 0.046, 0.295, "fabric")
    p.block(hair, 0, 1.505, -0.103, 0.43, 0.237, 0.181, "fabric")
    for sign in (-1, 1):
        x = sign * 0.091
        p.ball(skin, (sign * 0.205, 1.526, 0.018), 0.046, "fabric")
        p.block(hair, sign * 0.192, 1.564, -0.018, 0.054, 0.167, 0.216, "fabric")
        p.block(IVORY, x, 1.526, 0.191, 0.076, 0.082, 0.021, "ceramic")
        p.block(CHARCOAL, x - 0.009 * sign, 1.527, 0.203, 0.044, 0.077, 0.022, "ceramic")
        p.block("ffffff", x - 0.014, 1.573, 0.221, 0.018, 0.024, 0.018, "ceramic")
        p.block(hair, x, 1.627, 0.188, 0.098, 0.03, 0.021, "fabric")
        p.block(tone(skin, -0.109), x * 1.467, 1.483, 0.189, 0.067, 0.028, 0.017, "fabric")
    p.block(tone(skin, -0.08), 0, 1.488, 0.195, 0.054, 0.054, 0.064, "fabric")
    p.block("592b28", 0, 1.436, 0.184, 0.078, 0.023, 0.023, "fabric")
    for sign in (-1, 1):
        p.block("592b28", 0.043 * sign, 1.449, 0.185, 0.021, 0.022, 0.021, "fabric")
    p.block(hair, 0, 1.677, 0.022, 0.448, 0.115, 0.358, "fabric")
    if role == "baker":
        for j in range(7):
            p.ball(hair, ((j - 3) * 0.06, 1.696 + 0.016 * (j % 3), 0.15), 0.055, "fabric")
        p.ball(hair, (0, 1.702, -0.215), 0.143, "fabric")
        p.post(IVORY, 0, 1.732, 0, 0.247, 0.129, "fabric")
        for j in range(7):
            a = j * tau / 7
            p.ball("fff4db", (0.173 * cos(a), 1.904, 0.171 * sin(a)), 0.135, "fabric")
        p.ball("fff8e7", (0, 1.985, 0), 0.158, "fabric")
        p.post(c, 0, 1.749, 0, 0.252, 0.038, "fabric")
    elif role == "knight":
        p.post(TIN, 0, 1.667, 0, 0.286, 0.121)
        p.post("c0d0da", 0, 1.774, 0, 0.254, 0.078)
        p.post(IRON, 0, 1.835, 0, 0.188, 0.049)
        p.post(GOLD, 0, 1.858, 0, 0.071, 0.104, "bronze")
        for sign in (-1, 1):
            p.block(IRON, 0.239 * sign, 1.423, 0.013, 0.069, 0.29, 0.253)
            p.ball(GOLD, (0.262 * sign, 1.621, 0.074), 0.036, "bronze")
        p.bar(c, (0, 1.926, 0), (0, 2.025, -0.203), 0.073, "fabric")
        p.bar(c, (0, 2.022, -0.202), (0, 1.868, -0.363), 0.064, "fabric")
    elif role == "scout":
        p.post("976138", 0, 1.711, 0.014, 0.358, 0.048, "leather")
        p.post("bd8643", 0, 1.739, 0, 0.236, 0.177, "leather")
        p.post(c, 0, 1.763, 0, 0.244, 0.064, "fabric")
        p.block(GOLD, 0, 1.771, 0.245, 0.08, 0.048, 0.024, "bronze")
        p.bar("fff1b1", (-0.225, 1.774, 0), (-0.308, 2.014, -0.163), 0.037, "fabric")
        p.bar(hair, (0, 1.633, -0.153), (0, 1.489, -0.215), 0.078, "fabric")
    else:
        for i in (-1, 1):
            p.bar(hair, (i * 0.166, 1.493, 0.114), (i * 0.057, 1.431, 0.187), 0.062, "fabric")
            p.bar(hair, (i * 0.124, 1.447, 0.163), (0, 1.298, 0.347), 0.071, "fabric")
            p.bar(hair, (0, 1.48, 0.214), (0.1 * i, 1.454, 0.204), 0.032, "fabric")
        p.bar(hair, (0, 1.338, 0.32), (0, 1.178, 0.356), 0.068, "fabric")
        p.post(GOLD, 0, 1.215, 0.356, 0.072, 0.036, "bronze")
        p.post(tone(c, -0.229), 0, 1.704, 0, 0.374, 0.066, "fabric")
        for j in range(8):
            p.post(
                tone(c, j / 48),
                0.0027 * j * j,
                1.747 + 0.075 * j,
                -0.003 * j * j,
                0.25 - 0.027 * j,
                0.101,
                "fabric",
            )
        p.post(GOLD, 0, 1.757, 0, 0.254, 0.049, "fabric")
        p.ball(GOLD, (0.145, 2.364, -0.161), 0.064, "gold")


def arm(p, sign, c, skin, *, raised=False, metal=False):
    a = sign
    m = "steel" if metal else "fabric"
    sleeve = TIN if metal else c
    p.bar(sleeve, (a * 0.256, 1.203, 0), (a * 0.372, 1.03, 0.115), 0.086, m)
    p.ball(sleeve, (a * 0.27, 1.2, 0), 0.111, m)
    if raised:
        p.line(tone(sleeve, -0.219), (a * 0.351, 1.065, 0.078), (a * 0.385, 1.013, 0.142), 0.094, m)
        return
    p.bar(sleeve, (a * 0.371, 1.041, 0.103), (a * 0.369, 0.959, 0.24), 0.076, m)
    p.line(GOLD, (a * 0.37, 0.989, 0.187), (a * 0.37, 0.963, 0.246), 0.081, "bronze")
    p.ball(skin, (a * 0.369, 0.934, 0.284), 0.078, "leather")
    p.ball(skin, (a * 0.316, 0.958, 0.302), 0.041, "leather")


def wave(k, p, c, skin):
    p.bar(c, (0.364, 1.036, 0.099), (0.486, 1.092, 0.218), 0.085, "fabric")
    n = k.part("wave", (0.487, 1.09, 0.216), ("rock", "z", 16))
    n.bar(c, (0.486, 1.260, 0.22), (0.486, 1.369, 0.22), 0.073, "fabric")
    n.post(IVORY, 0.486, 1.336, 0.22, 0.081, 0.056, "fabric")
    n.block(skin, 0.486, 1.384, 0.22, 0.131, 0.171, 0.087, "fabric")
    n.ball(skin, (0.417, 1.416, 0.221), 0.041, "fabric")
    for j in range(3):
        n.post(skin, 0.44 + j * 0.046, 1.53, 0.22, 0.021, 0.065 + 0.019 * (1 - abs(j - 1)), "fabric")


def basket(p):
    x, z = -0.369, 0.284
    p.post(OAK, x, 0.421, z, 0.284, 0.266)
    p.post("000000", x, 0.493, z, 0.244, 0.261, "cut")
    for i in range(4):
        p.ring(PINE, x, 0.453 + 0.066 * i, z, 0.3, 0.034, 0.054, "wood")
    for j in range(14):
        a, b = j * tau / 28, (j + 1) * tau / 28
        p.bar(
            BARK,
            (x, 0.678 + 0.281 * sin(a), z + 0.267 * cos(a)),
            (x, 0.678 + 0.281 * sin(b), z + 0.267 * cos(b)),
            0.02,
            "wood",
        )
    for i in range(5):
        p.block(
            IVORY if i % 2 else RED,
            x,
            0.518 + 0.006 * i,
            z + (i - 2) * 0.082,
            0.434,
            0.051,
            0.098,
            "fabric",
        )
    for i in (-1, 0, 1):
        p.ball("d98b36", (x - 0.043, 0.663, z + 0.134 * i), 0.111, "food")
        p.ball("ffdf97", (x - 0.043, 0.654, z + 0.134 * i), 0.086, "food")
        p.block("ffcb79", x - 0.036, 0.758, z + 0.134 * i, 0.102, 0.026, 0.032, "food")
    for i in range(5):
        a = tau * (i - 2) / 11
        p.ball(
            "d58c35",
            (x + 0.054 + 0.108 * cos(a), 0.743, z + 0.145 * sin(a)),
            0.073 - 0.009 * abs(i - 2),
            "food",
        )


def shield(p, x, y, z, c):
    for j in range(7):
        h = 0.734 - 0.025 * (j - 3) ** 2
        p.block(OAK, x + 0.079 * (j - 3), y + 0.343 - h, z, 0.078, h, 0.068)
        p.block(
            c if j % 2 == 0 else tone(c, 0.211),
            x + 0.079 * (j - 3),
            y + 0.343 - h,
            z + 0.042,
            0.078,
            h,
            0.037,
            "wood",
        )
        p.block(GOLD, x + 0.079 * (j - 3), y + 0.344 - h, z + 0.018, 0.081, 0.037, 0.102, "bronze")
    for i in (-1, 1):
        p.block(IRON, x + i * 0.27, y - 0.196, z, 0.03, 0.551, 0.117)
        p.block(IVORY, x + i * 0.104, y - 0.194, z + 0.067, 0.043, 0.461, 0.031, "wood")
        p.block(IRON, x, y + 0.202 * i, z - 0.036, 0.52, 0.056, 0.043)
    p.block(GOLD, x, y + 0.321, z, 0.562, 0.045, 0.117, "bronze")
    p.disc(IRON, x, y, z + 0.055, 0.125, 0.095)
    p.disc(GOLD, x, y, z + 0.133, 0.088, 0.088, "bronze")
    p.ball(COPPER, (x, y, z + 0.161), 0.054, "bronze")


def person(role="baker", *, tint=None):
    need(isinstance(role, str) and role in ROLES, "Choose a town role")
    name, c, skin, hair, hint, tags = ROLES[role]
    if tint is not None:
        c = color(tint)
    k = Kit()
    p = k.part("costume")
    clothes(p, role, c, skin)
    metal = role == "knight"
    idle = role in ("baker", "wizard")
    arm(p, -1, c, skin, metal=metal)
    arm(p, 1, c, skin, raised=not metal, metal=metal)
    if idle:
        wave(k, p, c, skin)
        h = k.part(
            "portrait",
            (0, 1.394, 0),
            ("rock", "y" if role == "baker" else "x", 13 if role == "baker" else 4),
        )
        face(h, role, c, skin, hair)
        if role == "baker":
            basket(p)
        else:
            p.post(BARK, -0.369, 0.0, 0.297, 0.044, 1.148)
            for i in (0.055, 0.729, 1.084):
                p.post(COPPER, -0.369, i, 0.297, 0.057, 0.081, "copper")
            p.bar(BARK, (-0.369, 1.125, 0.297), (-0.555, 1.479, 0.297), 0.044, "wood")
            p.post(COPPER, -0.555, 1.45, 0.297, 0.057, 0.112, "copper")
            x, y, z = -0.555, 1.785, 0.297
            p.post(GOLD, x, 1.538, z, 0.089, 0.078, "bronze")
            p.rim(TEAL, x, y, z, 0.198, 0.064, 0.034, "bronze")
            star = k.part("sun", (x, y, z), ("spin", "z", 0.5))
            star.disc(GOLD, x, y, z, 0.09, 0.079, "gold")
            star.ball("fff493", (x, y, z), 0.068, "ceramic")
            for j in range(8):
                a = tau * j / 8
                star.line(
                    GOLD,
                    (x + 0.06 * cos(a), y + 0.06 * sin(a), z),
                    (x + 0.135 * cos(a), y + 0.135 * sin(a), z),
                    0.017,
                    "gold",
                )
    elif metal:
        p.post(IRON, 0, 1.311, 0.018, 0.106, 0.112)
        for side in (-1, 1):
            p.line(COPPER, (side * 0.254, 1.728, 0.044), (side * 0.299, 1.728, 0.044), 0.037, "bronze")
        face(p, role, c, skin, hair)
        m = k.part("faceplate", (0, 1.728, 0.044), ("swing", "x", -76), window=(0.41, 1))
        m.block("586b81", 0, 1.47, 0.338, 0.518, 0.241, 0.052)
        for i in range(5):
            m.cut((i - 2) * 0.084, 1.507, 0.338, 0.041, 0.134, 0.141)
        m.block(GOLD, 0, 1.675, 0.345, 0.682, 0.052, 0.082, "bronze")
        for i in (-1, 1):
            m.block(TIN, i * 0.336, 1.674, 0.195, 0.037, 0.054, 0.319)
        n = k.part("guard", (-0.369, 0.883, 0.42), ("slide", "y", 0.27), window=(0, 0.61))
        shield(n, -0.369, 0.83, 0.472, c)
        n.post(BOOT, -0.369, 0.657, 0.399, 0.025, 0.594, "leather")
        n.block(IRON, -0.369, 0.531, 0.448, 0.111, 0.149, 0.092)
        n.block(IRON, -0.369, 1.145, 0.448, 0.111, 0.129, 0.102)
    else:
        h = k.part("portrait", (0, 1.398, 0), ("swing", "x", -6), window=(0.58, 1))
        face(h, role, c, skin, hair)
        p.bar(c, (0.386, 1.04, 0.113), (0.403, 1.088, 0.198), 0.083, "fabric")
        # Build at eye level and rotate the complete forearm down as one unit.
        hand = k.part("telescope", (0.403, 1.088, 0.198), ("swing", "x", -90))
        hand.bar(c, (0.377, 1.219, 0.287), (0.138, 1.521, 0.444), 0.065, "fabric")
        hand.ball(skin, (0.129, 1.532, 0.441), 0.081, "leather")
        hand.disc(BOOT, 0.109, 1.565, 0.588, 0.074, 0.539, "leather")
        hand.disc(GOLD, 0.109, 1.565, 0.557, 0.081, 0.069, "bronze")
        hand.disc(GOLD, 0.109, 1.565, 0.793, 0.094, 0.155, "bronze")
        hand.disc("30576a", 0.109, 1.565, 0.87, 0.072, 0.022, "ceramic")
        hand.disc("91cbce", 0.127, 1.589, 0.884, 0.033, 0.016, "ceramic")
        for b in hand.ops:
            for i in (4, 7) if b[0] != "ball" else (4,):
                b[i], b[i + 1] = 1.088 - (b[i + 1] - 0.198), 0.198 + (b[i] - 1.088)
    return k.finish(
        role,
        "people",
        name,
        hint,
        dict(color=c),
        tags + ("person", "character", "npc", "avatar"),
        mode="toggle" if idle else "latch",
        rate=0.52 if idle else 0.78,
        cue="chime" if role == "wizard" else "clack" if metal else "bell",
    )
