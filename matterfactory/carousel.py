"""Quarter-turn serving carousels with a cutaway reduction drive."""

from math import cos, sin, tau

from .components import BRASS, CHROME, INK, IVORY, PALETTES, Part, design

CUT = "000000"
BERRY = "e63836"
CREAM = "fff2cb"
MINT = "519744"


def wheel(p, x, r, teeth, phase, enamel):
    """Turned rim, open spoke train, integral shaft and exposed pin teeth."""
    y = 0.211
    p.drum(BRASS, x, y, 0, r - 0.012, 0.048, "bronze")
    p.drum(CUT, x, y, 0, r - 0.042, 0.078, "cut")
    for j in range(3):
        a = tau * j / 6
        dx, dz = (r - 0.026) * cos(a), (r - 0.026) * sin(a)
        p.bar(enamel, (x - dx, y, -dz), (x + dx, y, dz), 0.015)
    for i in range(teeth):
        a = tau * (i + phase) / teeth
        p.drum("f5c46e", x + (r - 0.006) * cos(a), y, (r - 0.006) * sin(a), 0.011, 0.043, "bronze")
    p.drum("c98445", x, y, 0, 0.048, 0.075, "bronze")
    p.drum(CHROME, x, y, 0, 0.029, 0.16, "nickel")


def meal(tray, x, z, k, n):
    """Each plate is seated on a ceramic foot. Build fillings before garnishing."""
    blue = "2e6289"
    tray.drum(blue, x, 0.43, z, 0.088, 0.028, "ceramic")
    tray.drum(CREAM, x, 0.446, z, 0.132, 0.029, "ceramic")
    tray.drum(blue, x, 0.454, z, 0.133, 0.016, "ceramic")
    tray.drum("fffdee", x, 0.458, z, 0.119, 0.019, "ceramic")
    if k == 0:
        # Burger. The top bun is hollowed on its underside to fit the stack.
        tray.ball("e28b38", (x, 0.578, z), 0.106, "food")
        tray.box(CUT, (x, 0.535, z), (0.235, 0.116, 0.235), "cut")
        for y, r, h, c in (
            (0.485, 0.098, 0.045, "d8893f"),
            (0.503, 0.1, 0.02, MINT),
            (0.528, 0.097, 0.038, "6c311c"),
            (0.559, 0.095, 0.026, "ef3f29"),
            (0.58, 0.1, 0.024, "ffd461"),
            (0.596, 0.098, 0.024, "e89338"),
        ):
            tray.drum(c, x, y, z, r, h, "vegetation" if c == MINT else "fruit" if c == "ef3f29" else "food")
        for i in range(8):
            a = tau * i / 8
            tray.ball("8dbf39", (x + 0.092 * cos(a), 0.509, z + 0.092 * sin(a)), 0.021, "vegetation")
            tray.ball(CREAM, (x + 0.063 * cos(a + 0.3), 0.661, z + 0.063 * sin(a + 0.3)), 0.01, "food")
        tray.ball(IVORY, (x, 0.681, z), 0.012, "food")
    elif k == 1:
        # A strawberry gateau reveals chocolate, sponge and cream in section.
        for j in range(6):
            cake = ("733321", "ce8046", "762d25")[(j // 2 + n) % 3]
            tray.drum(CREAM if j % 2 else cake, x, 0.476 + j * 0.025, z, 0.104 - j * 0.002, 0.03, "food")
        for i in range(7):
            a = tau * i / 7
            X, Z = x + 0.07 * cos(a), z + 0.07 * sin(a)
            tray.ball("fff5d5", (X, 0.63, Z), 0.028, "food")
            tray.ball(BERRY, (X, 0.657, Z), 0.024, "fruit")
            tray.ball(MINT, (X + 0.006, 0.679, Z), 0.011, "vegetation")
        tray.drum("55241b", x, 0.641, z, 0.032, 0.064, "food")
    elif k == 2:
        # A baked lattice pie with a recessed fruit centre.
        tray.drum("b05e25", x, 0.502, z, 0.109, 0.082, "food")
        tray.drum("d7344d" if n % 2 == 0 else "872d5f", x, 0.514, z, 0.091, 0.068, "fruit")
        for j in range(-2, 3):
            off = j * 0.035
            reach = (0.097**2 - off**2) ** 0.5
            tray.bar("f3bb64", (x - reach, 0.551, z + off), (x + reach, 0.551, z + off), 0.012, "food")
            tray.bar("e19b46", (x + off, 0.564, z - reach), (x + off, 0.564, z + reach), 0.012, "food")
        for i in range(14):
            a = tau * i / 14
            tray.ball("df903d", (x + 0.097 * cos(a), 0.545, z + 0.097 * sin(a)), 0.023, "food")
    else:
        # Copper sundae cup, a real cavity with vanilla and two fruit scoops.
        tray.drum("c97142", x, 0.475, z, 0.075, 0.026, "copper")
        tray.drum(BRASS, x, 0.516, z, 0.03, 0.088, "bronze")
        tray.drum("ff9565", x, 0.568, z, 0.099, 0.085, "copper")
        tray.drum(CUT, x, 0.59, z, 0.079, 0.09, "cut")
        tray.drum(IVORY, x, 0.576, z, 0.076, 0.067, "food")
        for i, c in enumerate(("ff9c93", "abcf73", "fff3d4")):
            a = tau * i / 3
            tray.ball(c, (x + 0.052 * cos(a), 0.634, z + 0.052 * sin(a)), 0.055, "food")
        tray.ball("f5e1b5", (x, 0.675, z), 0.039, "food")
        tray.ball("dc243d", (x, 0.711, z), 0.024, "fruit")
        tray.bar(MINT, (x, 0.72, z), (x + 0.018, 0.744, z), 0.01, "vegetation")


def carousel(n):
    label, coat, trim, accent = PALETTES[(n + 6) % len(PALETTES)]
    parts = []
    cabinet = Part(parts, "counter")
    for i in range(4):
        a = tau * (i + 0.5) / 4
        x, z = 0.346 * cos(a), 0.346 * sin(a)
        cabinet.drum(INK, x, 0.026, z, 0.061, 0.052, "rubber")
        cabinet.drum(BRASS, x, 0.056, z, 0.057, 0.032, "bronze")
    for y, r, h, c, m in (
        (0.082, 0.469, 0.056, trim, "wood"),
        (0.111, 0.475, 0.024, BRASS, "bronze"),
        (0.12, 0.45, 0.023, coat, "steel"),
        (0.302, 0.479, 0.03, BRASS, "bronze"),
        (0.332, 0.477, 0.047, coat, "steel"),
        (0.357, 0.47, 0.02, CHROME, "nickel"),
        (0.795, 0.489, 0.037, trim, "wood"),
        (0.823, 0.5, 0.031, BRASS, "bronze"),
        (0.85, 0.472, 0.031, coat, "steel"),
        (0.877, 0.401, 0.034, coat, "steel"),
        (0.903, 0.323, 0.032, accent, "steel"),
        (0.929, 0.236, 0.028, coat, "steel"),
    ):
        cabinet.drum(c, 0, y, 0, r, h, m)
    # The visible engine bay has front and rear cutaways. Four turned columns
    # brace the canopy. The front opening clears four different dishes.
    for i in range(4):
        a = tau * (i + 0.5) / 4
        x, z = 0.455 * cos(a), 0.455 * sin(a)
        cabinet.drum(trim, x, 0.457, z, 0.034, 0.738, "steel")
        for y in (0.145, 0.274, 0.388, 0.761):
            cabinet.drum(BRASS, x, y, z, 0.049, 0.043, "bronze")
        cabinet.drum(IVORY, x, 0.57, z, 0.028, 0.4, "ceramic")
    # Scalloped awning and enamel bands, clear of the tallest sundae.
    stripes = 20 + 2 * (n % 3)
    for i in range(stripes):
        a = tau * i / stripes
        c = coat if i % 2 else CREAM
        cabinet.bar(
            c,
            (0.316 * cos(a), 0.896, 0.316 * sin(a)),
            (0.468 * cos(a), 0.816, 0.468 * sin(a)),
            0.061,
            "fabric",
        )
        cabinet.ball(c, (0.467 * cos(a), 0.801, 0.467 * sin(a)), 0.061, "fabric")
    cabinet.drum("a6542a", 0, 0.96, 0, 0.089, 0.059, "copper")
    cabinet.ball(BRASS, (0, 1.016, 0), 0.067, "bronze")
    # Clearance through both bearing races.
    for x in (0, 0.288):
        cabinet.drum(CHROME, x, 0.146, 0, 0.054, 0.041, "nickel")
        cabinet.drum(CHROME, x, 0.273, 0, 0.054, 0.034, "nickel")
        cabinet.drum(CUT, x, 0.23, 0, 0.035, 0.205 if x else 0.35, "cut")
    cabinet.drum(CHROME, 0, 0.767, 0, 0.066, 0.047, "nickel")
    cabinet.drum(CUT, 0, 0.76, 0, 0.037, 0.083, "cut")
    # Under the counter lip a rubber push pad operates a sprung brass sleeve.
    cabinet.drum(trim, 0, 0.266, 0.426, 0.068, 0.106, "steel")
    cabinet.drum(BRASS, 0, 0.212, 0.426, 0.071, 0.032, "bronze")
    cabinet.drum(CUT, 0, 0.209, 0.426, 0.053, 0.064, "cut")
    cabinet.drum(CUT, 0, 0.239, 0.426, 0.035, 0.105, "cut")
    cabinet.box(accent, (0, 0.327, 0.472), (0.146, 0.048, 0.032), "bronze")
    for x in (-0.051, 0.051):
        cabinet.disc(CHROME, x, 0.327, 0.49, 0.012, 0.02, "nickel")
    tray = Part(parts, "service_tray", (0, 0.395, 0), ("spin", "y", 1))
    wheel(tray, 0, 0.192, 24, 0, trim)
    tray.drum(CHROME, 0, 0.499, 0, 0.028, 0.573, "steel")
    tray.drum(BRASS, 0, 0.394, 0, 0.393, 0.038, "bronze")
    tray.drum("c6884b", 0, 0.405, 0, 0.385, 0.034, "wood")
    tray.drum(coat, 0, 0.57, 0, 0.047, 0.315, "steel")
    tray.drum(CHROME, 0, 0.582, 0, 0.025, 0.35, "nickel")
    for y in (0.439, 0.719):
        tray.drum(BRASS, 0, y, 0, 0.065, 0.037, "bronze")
    for i in range(4):
        a = tau * i / 4
        meal(tray, 0.245 * sin(a), 0.245 * cos(a), (i + n) % 4, n)
    pinion = Part(parts, "drive_pinion", (0.288, 0.211, 0), ("spin", "y", -2))
    wheel(pinion, 0.288, 0.096, 12, 0.5, coat)
    button = Part(parts, "push_button", (0, 0.205, 0.426), ("slide", "y", 0.047))
    button.drum(CHROME, 0, 0.203, 0.426, 0.027, 0.073, "steel")
    button.drum("ec5135", 0, 0.164, 0.426, 0.045, 0.033, "rubber")
    button.drum(BRASS, 0, 0.159, 0.426, 0.025, 0.025, "bronze")
    return design(
        label + " Blue Plate",
        "Tap Next to turn the lunch counter one place. A geared tray presents a burger, a layered cake, a lattice pie and a sundae. Ring for service. The dishes stay on the tray.",
        "index",
        "bell",
        0.9 + 0.08 * (n % 5),
        parts,
    )
