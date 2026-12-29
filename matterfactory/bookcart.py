"""The travelling reading room. A standing operator pushes a three-wheel book barrow."""

from math import cos, sin, pi
from .components import Part, PALETTES, BRASS, CHROME, IVORY, INK, RED, BLACK
from .design import check, SCHEMA

CUT = "000000"
OAK = "d49354"
PEAR = "aa563d"
WALNUT = "653427"
CREAM = "fff5cc"
COPPER = "ce6e47"


def wheels(parts, body, coat, trim, accent):
    # The rear wheels spin independently on a single steel cross shaft.
    body.disc(INK, 0, 0.291, 0, 0.027, 1.106)
    for sign in (-1, 1):
        body.box(trim, (0, 0.416, sign * 0.276), (0.106, 0.262, 0.064))
        body.bar(BRASS, (0.196, 0.51, sign * 0.276), (0, 0.291, sign * 0.276), 0.023, "bronze")
        body.disc(CHROME, 0, 0.291, sign * 0.281, 0.064, 0.125, "chromium")
        body.disc(BRASS, 0, 0.291, sign * 0.358, 0.049, 0.043, "bronze")
        body.disc(BRASS, 0, 0.291, sign * 0.533, 0.059, 0.034, "bronze")
        body.disc(coat, 0, 0.291, sign * 0.551, 0.034, 0.02)
        z = sign * 0.449
        hub = Part(parts, "off_wheel" if sign < 0 else "near_wheel", (0, 0.291, z), ("roll", "z", 0.291))
        hub.rim(BLACK, 0, 0.291, z, 0.291, 0.081, 0.047, "rubber")
        hub.rim(accent, 0, 0.291, z, 0.253, 0.061, 0.029, "aluminium")
        hub.rim(trim, 0, 0.291, z, 0.236, 0.05, 0.024)
        for n in range(10):
            a = n * pi / 5 + sign * 0.13
            spoke = cos(a), sin(a)

            def point(r):
                return r * spoke[0], 0.291 + r * spoke[1], z

            hub.bar(OAK, point(0.064), point(0.22), 0.018, "wood")
            if n % 2 == 0:
                hub.bar(BRASS, point(0.162), point(0.188), 0.021, "bronze")
        hub.disc(coat, 0, 0.291, z, 0.092, 0.084)
        hub.disc(BRASS, 0, 0.291, z, 0.071, 0.104, "bronze")
        hub.disc(CUT, 0, 0.291, z, 0.043, 0.15, "cut")

    # A two-cheek fork and kingpin around the smaller leading wheel.
    x = 0.927
    body.drum(trim, x, 0.497, 0, 0.083, 0.101)
    body.drum(BRASS, x, 0.458, 0, 0.094, 0.035, "bronze")
    body.drum(CUT, x, 0.482, 0, 0.047, 0.165, "cut")
    fork = Part(parts, "caster", (x, 0.416, 0), ("steer", "y", 24))
    fork.drum(CHROME, x, 0.472, 0, 0.029, 0.119, "chromium")
    fork.box(coat, (x, 0.405, 0), (0.128, 0.043, 0.249))
    fork.disc(INK, x, 0.174, 0, 0.022, 0.283)
    for sign in (-1, 1):
        fork.box(coat, (x, 0.299, sign * 0.103), (0.068, 0.237, 0.039))
        fork.disc(BRASS, x, 0.174, sign * 0.111, 0.049, 0.061, "bronze")
        fork.disc(trim, x, 0.174, sign * 0.14, 0.028, 0.022)
    wheel = Part(parts, "lead_wheel", (x, 0.174, 0), ("roll", "z", 0.174))
    wheel.rim(BLACK, x, 0.174, 0, 0.174, 0.072, 0.038, "rubber")
    wheel.rim(BRASS, x, 0.174, 0, 0.145, 0.054, 0.03, "bronze")
    for i in range(7):
        a = 2 * pi * i / 7
        wheel.bar(coat, (x, 0.174, 0), (x + 0.124 * cos(a), 0.174 + 0.124 * sin(a), 0), 0.017)
    wheel.disc(CHROME, x, 0.174, 0, 0.062, 0.105, "chromium")
    wheel.disc(CUT, x, 0.174, 0, 0.038, 0.155, "cut")


def carriage(parts, body, coat, trim, accent):
    # A mortised bed above two rails, with an open bay for the book tray.
    for sign in (-1, 1):
        z = 0.257 * sign
        body.box(trim, (0.392, 0.515, z), (1.344, 0.072, 0.077))
        body.bar(BRASS, (-0.262, 0.505, z), (0.25, 0.505, z), 0.02, "bronze")
        body.bar(coat, (-0.639, 1.024, z * 1.24), (-0.192, 0.507, z), 0.034)
        body.bar(trim, (-0.454, 0.816, z * 1.143), (-0.255, 0.83, z * 1.15), 0.023)
        body.disc(BRASS, -0.64, 1.025, sign * 0.339, 0.049, 0.061, "bronze")
    body.box(WALNUT, (0.398, 0.552, 0), (1.366, 0.067, 0.71), "wood")
    body.box(OAK, (0.398, 0.577, 0), (1.316, 0.023, 0.671), "wood")
    wheels(parts, body, coat, trim, accent)
    body.disc(INK, -0.64, 1.025, 0, 0.033, 0.718)
    handle = len(body.ops)
    for sign in (-1, 1):
        body.disc(PEAR, -0.64, 1.025, sign * 0.212, 0.037, 0.173, "leather")
        for z in (0.134, 0.289):
            body.disc(BRASS, -0.64, 1.025, sign * z, 0.044, 0.022, "bronze")
    # Re-establish the continuous rigid shaft beneath the leather wraps.
    body.disc(INK, -0.64, 1.025, 0, 0.023, 0.718)
    for x in (-0.248, 1.044):
        body.box(coat, (x, 0.805, 0), (0.066, 0.504, 0.692), "wood")
        for z in (-0.174, 0.174):
            body.box(trim, (x, 0.793, z), (0.074, 0.332, 0.267), "wood")
            body.box(OAK, (x, 0.793, z), (0.082, 0.286, 0.232), "wood")
            body.box("146454", (x, 0.793, z), (0.089, 0.246, 0.186), "fabric")
            outer = x + (0.049 if x > 0 else -0.049)
            body.ball(BRASS, (outer, 0.792, z), 0.073, "bronze")
            body.box(WALNUT, (outer, 0.792, z), (0.15, 0.029, 0.139), "wood")
        body.box(BRASS, (x, 1.044, 0), (0.081, 0.037, 0.747), "bronze")
    for s in (-1, 1):
        z = s * 0.327
        # The grille protects a low display window through which the books remain visible.
        body.box(coat, (0.398, 0.766, z), (1.274, 0.388, 0.048), "wood")
        body.box(CUT, (0.398, 0.782, z), (0.839, 0.288, 0.14), "cut")
        for x in (-0.089, 0.885):
            body.box(trim, (x, 0.783, z), (0.1, 0.356, 0.072), "wood")
            for y in (0.63, 0.929):
                body.disc(BRASS, x, y, z * 1.126, 0.028, 0.03, "bronze")
            for a in (-1, 1):
                body.bar(accent, (x, 0.711, z * 1.12), (x + a * 0.034, 0.777, z * 1.12), 0.013, "ceramic")
                body.bar(accent, (x, 0.845, z * 1.12), (x + a * 0.034, 0.777, z * 1.12), 0.013, "ceramic")
        for n in range(6):
            x = 0.076 + 0.129 * n
            body.drum(BRASS, x, 0.781, z, 0.012, 0.314, "bronze")
            body.drum(trim, x, 0.68, z, 0.019, 0.082)
            body.drum(BRASS, x, 0.895, z, 0.023, 0.028, "bronze")
        for y in (0.614, 0.948):
            body.box(accent, (0.398, y, z), (1.278, 0.036, 0.079), "wood")
        for x in (-0.25, 1.045):
            body.box(BRASS, (x, 0.791, z), (0.075, 0.421, 0.084), "bronze")
            body.box(trim, (x, 0.817, z * 1.114), (0.05, 0.301, 0.029), "leather")
        # A continuous hinge pin sits in two end blocks outside the rising platform.
        h = s * 0.376
        for x in (-0.249, 1.045):
            body.box(coat, (x, 0.998, h), (0.069, 0.129, 0.072))
        body.rod(CHROME, (-0.302, 1.024, h), (1.094, 1.024, h), 0.014, "chromium")
        for x in (-0.299, 1.096):
            body.ball(BRASS, (x, 1.024, h), 0.027, "bronze")
    for x in (-0.098, 0.894):
        body.drum(CHROME, x, 0.736, 0, 0.043, 0.388, "chromium")
        body.drum(BRASS, x, 0.912, 0, 0.047, 0.041, "bronze")
    return handle


def roof(parts, coat, trim, accent):
    for sign in (-1, 1):
        z = sign * 0.376
        top = Part(
            parts,
            "back_leaf" if sign < 0 else "front_leaf",
            (0.398, 1.024, z),
            ("swing", "x", sign * 220),
            window=(0, 0.53),
        )
        top.box(OAK, (0.398, 1.024, sign * 0.19), (1.196, 0.046, 0.342), "wood")
        top.box(PEAR, (0.398, 1.047, sign * 0.19), (1.166, 0.021, 0.328), "leather")
        top.box(coat, (0.398, 1.058, sign * 0.19), (1.133, 0.018, 0.281), "leather")
        for x in (-0.085, 0.885):
            top.box(trim, (x, 1.046, sign * 0.19), (0.072, 0.048, 0.347), "leather")
            for u in (0.079, 0.28):
                top.drum(BRASS, x, 1.072, sign * u, 0.018, 0.019, "bronze")
        for x in (-0.133, 0.405, 0.927):
            top.rod(BRASS, (x - 0.061, 1.024, z), (x + 0.061, 1.024, z), 0.046, "bronze")
        top.rod(CUT, (-0.24, 1.024, z), (1.03, 1.024, z), 0.03, "cut")
        # A reading ledge and twin leather straps on each inner face.
        top.box(trim, (0.398, 0.992, sign * 0.064), (1.095, 0.035, 0.041), "wood")
        for x in (-0.085, 0.885):
            top.box(PEAR, (x, 1.001, sign * 0.17), (0.069, 0.025, 0.278), "leather")
            top.drum(BRASS, x, 0.986, sign * 0.243, 0.022, 0.023, "bronze")
        # A gilt open book with an inset linen page on either side.
        top.box(BRASS, (0.398, 1.066, sign * 0.15), (0.371, 0.024, 0.274), "bronze")
        top.box(CREAM, (0.398, 1.076, sign * 0.153), (0.336, 0.024, 0.245), "fabric")
        for n in range(3):
            top.box(
                trim,
                (0.39 + 0.02 * (n == 2), 1.09, sign * (0.09 + 0.057 * n)),
                (0.239 - 0.04 * n, 0.016, 0.018),
                "leather",
            )
        for x in (0.094, 0.702):
            top.drum(accent, x, 1.068, sign * 0.181, 0.044, 0.018, "ceramic")
            top.drum(BRASS, x, 1.083, sign * 0.181, 0.021, 0.027, "bronze")


def volumes(parts, coat, trim, accent):
    tray = Part(parts, "circulating_shelf", (0.398, 0.627, 0), ("slide", "y", 0.246), window=(0.54, 1))
    tray.box(WALNUT, (0.398, 0.626, 0), (1.173, 0.042, 0.538), "wood")
    tray.box("3c6670", (0.398, 0.645, 0), (1.162, 0.018, 0.534), "fabric")
    for x in (-0.098, 0.894):
        tray.drum(coat, x, 0.756, 0, 0.085, 0.275)
        for y in (0.682, 0.878):
            tray.drum(BRASS, x, y, 0, 0.089, 0.056, "bronze")
        tray.drum(CUT, x, 0.756, 0, 0.064, 0.412, "cut")
    for sign in (-1, 1):
        for x in (-0.124, 0.92):
            tray.box(BRASS, (x, 0.701, 0.183 * sign), (0.027, 0.124, 0.106), "bronze")
            tray.box(trim, (x, 0.741, 0.183 * sign), (0.045, 0.093, 0.13), "leather")
        tray.box(BRASS, (0.398, 0.663, sign * 0.257), (1.168, 0.024, 0.021), "bronze")
    tray.box(OAK, (0.398, 0.747, 0), (0.77, 0.222, 0.037), "wood")
    shades = [trim, "375e5a", RED, "c87424", "274365", PEAR, "81678a", coat]
    for row in (-1, 1):
        for i in range(6):
            x = 0.073 + 0.13 * i
            spine = shades[(i + 2 * row) % len(shades)]
            h = (0.276, 0.24, 0.307, 0.264, 0.296, 0.233, 0.272)[(i + row) % 7]
            y = 0.648 + h / 2
            # Closed books have a solid page block between two covers and a leather spine.
            tray.box(IVORY, (x, y, row * 0.127), (0.096, h - 0.016, 0.179), "fabric")
            for s in (-1, 1):
                tray.box(spine, (x + s * 0.05, y, row * 0.128), (0.019, h, 0.213), "leather")
            tray.box(spine, (x, y, row * 0.227), (0.116, h, 0.028), "leather")
            for k in (-1, 1):
                tray.box(BRASS, (x, y + k * (h / 2 - 0.039), row * 0.237), (0.118, 0.019, 0.018), "bronze")
            tray.box(CREAM, (x, y + 0.018, row * 0.239), (0.063, 0.054, 0.017), "fabric")


def bookcart(edition=0, reach=0):
    name, coat, trim, accent = PALETTES[edition % len(PALETTES)]
    parts = []
    bed = Part(parts, "bookcase")
    handle = carriage(parts, bed, coat, trim, accent)
    roof(parts, coat, trim, accent)
    volumes(parts, coat, trim, accent)
    return check(
        dict(
            schema=SCHEMA,
            mode="ride",
            cue="chime",
            name=name + " Library on Wheels",
            story="Approach the leather handle. Tap Push to take it, then walk and steer. Stop and use Display to unfold both covers and raise the shelf. Let go to browse. Close the stall before moving again.",
            parts=parts,
            seat=[round(-1.09 + reach, 5), 0.852, 0],
            cart=handle,
            rate=2.04,
        )
    )
