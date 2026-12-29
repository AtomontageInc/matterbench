"""Kinetic sculptures with nested joints and cutaway transmissions."""

from math import cos, sin, tau

from .components import BRASS, CHROME, INK, IVORY, PALETTES, Part, design


def hare(n):
    """A pinned eccentric lifts a carved animal and the articulated limbs it carries."""
    label, coat, trim, gold = PALETTES[(n + 1) % len(PALETTES)]
    maple, fur, pink, brown = ("dc9958", "fff1ce", "f08379", "9a4829")
    if n % 3 == 1:
        maple, fur, pink, brown = "9b827a", "fff2d6", "ffa1a0", "543136"
    if n % 3 == 2:
        maple, fur, pink, brown = "ffdfae", "fff9dd", "e47563", "cd7342"
    parts = []
    lift = 0.060 + 0.002 * (n % 4)
    center = 0.281
    pitch = 0.154
    gap = pitch * 5 / 3
    frame = Part(parts, "theatre")
    for x in (-0.406, 0.406):
        for z in (-0.177, 0.177):
            frame.drum(INK, x, 0.022, z, 0.055, 0.044, "rubber")
            frame.drum(BRASS, x, 0.044, z, 0.057, 0.024, "bronze")
    for y, h, dx, dz, col, mat in (
        (0.066, 0.046, 1.067, 0.49, trim, "wood"),
        (0.091, 0.018, 1.038, 0.485, gold, "bronze"),
        (0.097, 0.021, 1.008, 0.455, coat, "wood"),
        (0.473, 0.031, 1.008, 0.455, coat, "wood"),
        (0.487, 0.018, 1.038, 0.485, gold, "bronze"),
        (0.517, 0.041, 1.067, 0.49, trim, "wood"),
        (0.541, 0.02, 1.012, 0.45, "97b953", "fabric"),
    ):
        frame.box(col, (0, y, 0), (dx, h, dz), mat)
    for side in (-1, 1):
        x = side * 0.45
        frame.box(coat, (x, 0.282, 0), (0.108, 0.36, 0.44), "wood")
        for face in (-1, 1):
            frame.drum(trim, x, 0.288, face * 0.208, 0.049, 0.348, "wood")
            for y in (0.16, 0.416):
                frame.drum(BRASS, x, y, face * 0.208, 0.055, 0.029, "bronze")
            frame.disc(gold, x, center, face * 0.251, 0.035, 0.024, "bronze")
            frame.disc(trim, x, center, face * 0.266, 0.017, 0.021, "steel")
        for j in range(4):
            frame.box("513624", (side * 0.509, 0.21 + 0.046 * j, 0), (0.016, 0.022, 0.241), "wood")
    frame.box("663b2e", (0, 0.282, -0.207), (0.837, 0.362, 0.037), "wood")
    frame.box("000000", (0, 0.509, 0.139), (0.092, 0.161, 0.097), "cut")
    for side in (-1, 1):
        frame.box(BRASS, (0.059 * side, 0.522, 0.139), (0.026, 0.06, 0.12), "bronze")
    # Three fixed spindles in the back plate. Each bearing has its own bore.
    for index, x in enumerate((-gap, 0, gap)):
        frame.disc(BRASS, x, center, -0.16, 0.058, 0.103, "bronze")
        frame.disc(CHROME, x, center, -0.089, 0.014, 0.283, "steel")
        frame.disc(INK, x, center, 0.066, 0.032, 0.024, "steel")
        frame.disc(gold, x, center, 0.078, 0.018, 0.02, "bronze")
        frame.disc(INK, x, center, -0.234, 0.053, 0.025, "steel")
        frame.disc(BRASS, x, center, -0.25, 0.04, 0.021, "bronze")
        for side in (-1, 1):
            frame.box(INK, (x + 0.069 * side, center, -0.207), (0.026, 0.192, 0.075), "cut")
        size = 1 if index == 1 else 2 / 3
        spokes = 6 if index == 1 else 4
        teeth = 3 * spokes
        wheel = Part(
            parts, ("input", "cam", "idle")[index], (x, center, 0), ("spin", "z", 1 if index == 1 else -1.5)
        )
        col = "d58438" if index == 1 else "81a4ac"
        metal = "bronze" if index == 1 else "steel"
        rim = 0.13 if index == 1 else 0.078
        wheel.rim(col, x, center, 0, rim, 0.062, 0.025, metal)
        for j in range(teeth):
            a = tau * (j + (0.5 if index != 1 else 0)) / teeth
            co, si = cos(a), sin(a)
            if j % 3 == 0:
                wheel.bar(
                    col,
                    (x, center, 0),
                    (x + co * (rim - 0.01), center + si * (rim - 0.01), 0),
                    0.018,
                    metal,
                )
            for z in (-0.012, 0.004, 0.018):
                wheel.bar(
                    col,
                    (x + co * (rim - 0.007), center + si * (rim - 0.007), z),
                    (x + co * pitch * size, center + si * pitch * size, z),
                    0.0105,
                    metal,
                )
        wheel.disc(col, x, center, 0, 0.045, 0.086, metal)
        wheel.disc("000000", x, center, 0, 0.024, 0.137, "cut")
        if index == 1:
            wheel.disc("cb5827", lift, center, 0.094, 0.017, 0.203, "steel")
            wheel.disc("d84b26", lift, center, 0.21, 0.03, 0.028, "ceramic")
            wheel.disc(gold, lift, center, 0.229, 0.013, 0.019, "bronze")
    # This one volume contains the slot, vertical fork, wooden body and all
    # bearing pins. Its child limbs and ear pair have independent pivots.
    body = Part(parts, "runner", (0, center, 0.139), ("reciprocate", "y", lift))
    body.box(gold, (0, center, 0.139), (0.248, 0.119, 0.045), "bronze")
    body.box("000000", (0, center, 0.139), (0.19, 0.065, 0.09), "cut")
    body.box(CHROME, (0, 0.498, 0.139), (0.046, 0.363, 0.042), "nickel")
    body.bar(BRASS, (0, 0.671, 0.139), (0, 0.671, 0), 0.023, "bronze")
    body.rod(BRASS, (0, 0.666, 0), (0, 1.04, 0), 0.026, "bronze")
    body.ball(maple, (-0.218, 1.011, 0), 0.191, "wood")
    body.bar(coat, (-0.098, 1.012, 0), (0.109, 1.016, 0), 0.168, "wood")
    body.ball(fur, (-0.017, 0.945, 0), 0.134, "wood")
    body.bar(maple, (0.135, 1.033, 0), (0.27, 1.143, 0), 0.128, "wood")
    body.ball(fur, (-0.414, 1.084, 0), 0.091, "fabric")
    body.ball(maple, (0.302, 1.193, 0), 0.178, "wood")
    body.bar(fur, (0.36, 1.166, 0), (0.45, 1.152, 0), 0.077, "wood")
    body.ball(pink, (0.521, 1.175, 0), 0.027, "ceramic")
    body.box(IVORY, (0.489, 1.085, 0), (0.041, 0.045, 0.052), "ceramic")
    for side in (-1, 1):
        z = side * 0.138
        body.disc(brown, 0.365, 1.231, z, 0.042, 0.045, "wood")
        body.disc(INK, 0.369, 1.234, z + side * 0.025, 0.032, 0.032, "ceramic")
        body.disc("ffffff", 0.38, 1.245, z + side * 0.042, 0.011, 0.019, "ceramic")
        body.disc(pink, 0.34, 1.158, z, 0.028, 0.05, "wood")
        for j in range(2):
            body.bar(
                brown,
                (0.437, 1.14 + 0.02 * j, 0.063 * side),
                (0.493, 1.145 + 0.034 * j, 0.144 * side),
                0.008,
                "wood",
            )
        body.ball(gold, (0.018, 1.043, 0.164 * side), 0.021, "bronze")
        body.disc(trim, 0.22, 1.09, 0.126 * side, 0.048, 0.045, "fabric")
        body.bar(coat, (0.219, 1.091, 0.139 * side), (0.059, 1.22, 0.139 * side), 0.034, "fabric")
    for name, x, y, w in (
        ("haunch", -0.216, 1.014, 0.25),
        ("paw", 0.143, 0.998, 0.25),
        ("ear", 0.246, 1.31, 0.224),
    ):
        body.disc(CHROME, x, y, 0, 0.014, 2 * w + 0.104, "steel")
        for side in (-1, 1):
            suffix = "near" if side == 1 else "far"
            z = side * w
            body.disc(BRASS, x, y, z + side * 0.062, 0.031, 0.023, "bronze")
            body.disc(INK, x, y, z + side * 0.077, 0.012, 0.018, "steel")
            gain = (26 if name == "haunch" else 33 if name == "paw" else -11) + n % 4
            if name == "ear" and side == -1:
                gain = -17
            leg = Part(parts, name + "_" + suffix, (x, y, z), ("rock", "z", gain), parent="runner")
            if name == "haunch":
                leg.disc(maple, x, y, z, 0.097, 0.076, "wood")
                leg.bar(maple, (x, y, z), (-0.121, 0.911, z), 0.043, "wood")
                leg.bar(brown, (-0.121, 0.911, z), (-0.286, 0.825, z), 0.034, "wood")
                leg.bar(fur, (-0.286, 0.825, z), (-0.412, 0.821, z), 0.042, "wood")
                leg.disc(pink, -0.398, 0.807, z + 0.032 * side, 0.017, 0.022, "fabric")
            elif name == "paw":
                leg.bar(maple, (x, y, z), (0.096, 0.858, z), 0.037, "wood")
                leg.bar(maple, (0.096, 0.858, z), (0.256, 0.807, z), 0.031, "wood")
                leg.bar(fur, (0.242, 0.811, z), (0.32, 0.805, z), 0.042, "wood")
                leg.disc(pink, 0.309, 0.795, z + 0.03 * side, 0.017, 0.021, "fabric")
            else:
                end = (0.013, 1.53) if side == 1 else (0.135, 1.609)
                leg.bar(maple, (x, y, z), (end[0], end[1], z), 0.044, "wood")
                leg.bar(
                    pink,
                    (x + (end[0] - x) * 0.28, y + (end[1] - y) * 0.28, z + 0.034 * side),
                    (end[0], end[1], z + 0.034 * side),
                    0.019,
                    "fabric",
                )
            leg.disc(brown, x, y, z, 0.051, 0.08, "wood")
            leg.disc("000000", x, y, z, 0.024, 0.137, "cut")
    return design(
        label + " Jackrabbit",
        "Start the three gears. The bright pin drives a sliding brass yoke, lifting the wooden hare while its legs kick and lined ears flick. Stop it mid-leap to check the rod under its belly, or sound the bell.",
        "toggle",
        "bell",
        0.82 + 0.057 * (n % 5),
        parts,
    )
