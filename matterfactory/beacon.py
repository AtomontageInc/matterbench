"""A portable distress beacon with an actual cross bolt and two nested hydraulic stages."""

from math import cos, sin, tau
from .components import PALETTES, Part, design, BRASS, CHROME, INK, RED, IVORY

CUT = "000000"
RUBBER = "242530"
BLUE = "189aa3"
COPPER = "c16a42"


def cabinet(parts, main, dark, trim):
    b = Part(parts, "hull")
    # Open wet well down the centre. Two dry service bays have their own backs,
    # floors, shelves and lids. The big discs cut in the doors are true ports.
    b.box(dark, (0, 0.096, 0), (1.376, 0.064, 0.796))
    b.box(INK, (0, 0.136, 0), (1.34, 0.026, 0.754), "rubber")
    for x in (-0.565, 0.565):
        for z in (-0.293, 0.293):
            b.drum(RUBBER, x, 0.042, z, 0.077, 0.084, "rubber")
            b.drum(BRASS, x, 0.067, z, 0.079, 0.024, "bronze")
    for z in (-0.365, 0.365):
        b.box(main, (0, 0.515, z), (0.68, 0.788, 0.056), "aluminium")
        b.box(IVORY, (0, 0.677, z), (0.683, 0.09, 0.062), "aluminium")
        b.box(dark, (0, 0.227, z), (0.684, 0.086, 0.061), "steel")
        for x in (-0.229, 0.229):
            b.disc(BRASS, x, 0.677, 1.08 * z, 0.031, 0.023, "bronze")
        # Six acoustic slots and a louvred rain cover.
        for n in range(6):
            x = (n - 2.5) * 0.064
            b.box(CUT, (x, 0.405, z), (0.032, 0.118, 0.098), "cut")
        b.box(dark, (0, 0.49, 1.067 * z), (0.43, 0.035, 0.07))
        b.box(dark, (0, 0.913, z), (1.412, 0.041, 0.067))
        b.box(CHROME, (0, 0.959, z), (1.412, 0.066, 0.029), "steel")
    for sign in (-1, 1):
        cx = sign * 0.494
        b.box(dark, (sign * 0.325, 0.518, 0), (0.04, 0.794, 0.737))
        b.box(main, (sign * 0.655, 0.513, 0), (0.048, 0.782, 0.752), "aluminium")
        b.box(main, (cx, 0.514, -0.358), (0.336, 0.794, 0.045), "aluminium")
        for y in (0.16, 0.858):
            b.box(BRASS, (cx, y, -0.379), (0.31, 0.038, 0.023), "bronze")
        b.box(main, (cx, 0.896, 0), (0.34, 0.057, 0.726), "aluminium")
        b.box(INK, (cx, 0.55, 0), (0.313, 0.036, 0.706))
        b.box(dark, (cx, 0.514, 0.356), (0.341, 0.791, 0.043))
        b.box(main, (cx, 0.521, 0.38), (0.311, 0.697, 0.022), "aluminium")
        b.disc(BRASS, cx, 0.364, 0.396, 0.143, 0.05, "bronze")
        b.disc(CUT, cx, 0.364, 0.375, 0.104, 0.184, "cut")
        b.disc(INK, cx, 0.364, 0.406, 0.12, 0.028, "rubber")
        b.disc(CUT, cx, 0.364, 0.406, 0.09, 0.088, "cut")
        for i in range(8):
            x = cx + 0.131 * cos(i * tau / 8)
            y = 0.364 + 0.131 * sin(i * tau / 8)
            b.disc(CHROME, x, y, 0.423, 0.013, 0.024, "nickel")
        # Copper supply coils with insulated cores behind the inspection port.
        b.disc(INK, cx, 0.364, 0.148, 0.098, 0.341, "steel")
        for i in range(8):
            b.rim(COPPER, cx, 0.364, 0.045 + i * 0.032, 0.118, 0.023, 0.032, "copper")
        b.disc(dark, cx, 0.364, 0.178, 0.08, 0.28, "steel")
        b.disc(BRASS, cx, 0.364, 0.323, 0.064, 0.026, "bronze")
        b.disc(IVORY, cx, 0.364, 0.34, 0.033, 0.02, "ceramic")
        b.bar(CHROME, (cx, 0.365, -0.344), (cx, 0.365, 0.346), 0.018)
        # Exposed battery cutaway above the coil. Separate cells with electrolyte
        # substitutes, insulating caps and a folded copper busbar.
        b.box(CUT, (cx, 0.718, 0.361), (0.202, 0.186, 0.12), "cut")
        b.box(CHROME, (cx, 0.59, 0.133), (0.269, 0.06, 0.394))
        for s in (-1, 1):
            x = cx + s * 0.059
            b.drum(BLUE if s > 0 else RED, x, 0.705, 0.244, 0.056, 0.177, "plastic")
            b.drum(INK, x, 0.711, 0.244, 0.037, 0.14, "ceramic")
            b.drum(CHROME, x, 0.695, 0.244, 0.018, 0.193, "nickel")
            b.drum(IVORY, x, 0.78, 0.244, 0.05, 0.034, "rubber")
            b.drum(COPPER, x, 0.796, 0.244, 0.022, 0.043, "copper")
        b.bar(
            COPPER,
            (cx - 0.059, 0.807, 0.244),
            (cx + 0.059, 0.807, 0.244),
            0.015,
            "copper",
        )
        b.box(BRASS, (cx, 0.716, 0.4), (0.247, 0.237, 0.039), "bronze")
        b.box(CUT, (cx, 0.716, 0.394), (0.205, 0.194, 0.075), "cut")
        # Guards at both ends, with wrapped grips and separate rubber runners.
        for z in (-0.207, 0.207):
            b.bar(INK, (sign * 0.66, 0.69, z), (sign * 0.77, 0.69, z), 0.031)
        b.bar(INK, (sign * 0.77, 0.69, -0.207), (sign * 0.77, 0.69, 0.207), 0.031)
        b.bar(
            trim,
            (sign * 0.77, 0.69, -0.159),
            (sign * 0.77, 0.69, 0.159),
            0.042,
            "rubber",
        )
        for z in (-0.35, 0.35):
            b.box(dark, (sign * 0.672, 0.523, z), (0.052, 0.79, 0.085))
        for j in range(3):
            b.box(
                IVORY,
                (sign * 0.674, 0.276 + j * 0.081, 0),
                (0.025, 0.037, 0.47),
                "aluminium",
            )
    # Pressure cylinder. Continuous annular wall and a sealed bottom.
    b.drum(INK, 0, 0.25, 0, 0.156, 0.232)
    b.drum(CHROME, 0, 0.35, 0, 0.16, 0.031, "steel")
    b.drum(CUT, 0, 0.30, 0, 0.132, 0.31, "cut")
    # Instrument and guard on the forward face. The needle housing is a
    # sealed cartridge within the hull.
    b.disc(INK, 0, 0.688, 0.391, 0.163, 0.065)
    b.disc(BRASS, 0, 0.688, 0.416, 0.147, 0.05, "bronze")
    b.disc(IVORY, 0, 0.688, 0.44, 0.121, 0.023, "ceramic")
    for i in range(11):
        a = (i - 5) * 0.413
        b.disc(INK, 0.1 * sin(a), 0.688 + 0.1 * cos(a), 0.455, 0.01, 0.018)
    b.disc(CUT, 0, 0.688, 0.419, 0.03, 0.184, "cut")
    return b


def lid(parts, main, dark, trim):
    # Twin shutters pass over the tops of the dry bays. The bolt retracts into
    # the left shutter before both leaves begin to travel.
    for sign, label in [(-1, "port"), (1, "starboard")]:
        x = 0.164 * sign
        side = Part(parts, label, (x, 0.96, 0), ("slide", "x", sign * 0.35), window=(0.17, 0.43))
        side.box(dark, (x, 0.961, 0), (0.312, 0.044, 0.66))
        side.box(main, (x, 0.981, 0), (0.294, 0.029, 0.626), "aluminium")
        for t in range(4):
            side.bar(
                trim,
                (x - 0.057, 1, 0.05 - 0.092 * t),
                (x + 0.057, 1, 0.124 - 0.092 * t),
                0.017,
                "rubber",
            )
        side.box(INK, (sign * 0.062, 1.008, 0.253), (0.097, 0.066, 0.094))
        side.rod(
            BRASS,
            (sign * 0.013, 1.037, 0.253),
            (sign * 0.111, 1.037, 0.253),
            0.05,
            "bronze",
        )
        side.rod(CUT, (-0.165, 1.037, 0.253), (0.165, 1.037, 0.253), 0.03, "cut")
    bolt = Part(
        parts,
        "cross_pin",
        (-0.068, 1.037, 0.253),
        ("slide", "x", -0.132),
        parent="port",
        window=(0, 0.16),
    )
    bolt.bar(CHROME, (-0.207, 1.037, 0.253), (0.095, 1.037, 0.253), 0.017, "nickel")
    bolt.bar(RED, (-0.189, 1.037, 0.253), (-0.189, 1.125, 0.253), 0.023)
    bolt.ball(trim, (-0.189, 1.127, 0.253), 0.041, "rubber")
    gauge = Part(parts, "dial", (0, 0.688, 0.473), ("swing", "z", -148), window=(0.16, 0.85))
    gauge.disc(INK, 0, 0.688, 0.428, 0.02, 0.131)
    gauge.disc(COPPER, 0, 0.688, 0.476, 0.031, 0.029, "copper")
    gauge.bar(RED, (0, 0.688, 0.478), (-0.085, 0.729, 0.478), 0.012, "aluminium")


def mast(parts, main, dark, trim, n):
    # Three nested stages give 560 mm lift while retaining over 24 mm engagement.
    for i, (r, y, top) in enumerate(((0.120, 0.16, 0.375), (0.082, 0.161, 0.395))):
        q = Part(
            parts,
            ("ram_outer", "ram_inner")[i],
            (0, y, 0),
            ("slide", "y", (0.18, 0.365)[i]),
            window=(0.44, 0.78),
        )
        q.drum(CHROME, 0, (y + top) / 2, 0, r, top - y, "steel")
        q.drum(BRASS, 0, top - 0.017, 0, r + 0.002, 0.034, "bronze")
        q.drum(CUT, 0, (y + top) / 2, 0, r - 0.026, top - y + 0.09, "cut")
    cage = Part(parts, "lantern", (0, 0.428, 0), ("slide", "y", 0.56), window=(0.44, 0.78))
    cage.drum(INK, 0, 0.298, 0, 0.043, 0.268)
    cage.drum(BRASS, 0, 0.436, 0, 0.19, 0.05, "bronze")
    cage.drum(dark, 0, 0.474, 0, 0.181, 0.04, "steel")
    cage.drum(CHROME, 0, 0.487, 0, 0.144, 0.032, "aluminium")
    cage.drum(INK, 0, 0.521, 0, 0.068, 0.052)
    # Copper lead and a bulb socket inside a ribbed, hollow amber sleeve.
    cage.drum("ec6b24", 0, 0.648, 0, 0.129, 0.312, "ceramic")
    cage.drum(CUT, 0, 0.652, 0, 0.099, 0.311, "cut")
    cage.drum(COPPER, 0, 0.58, 0, 0.028, 0.182, "copper")
    cage.ball("fff6d8", (0, 0.649, 0), 0.071, "ceramic")
    for j in range(6):
        # A fluted lens. Each arc overlaps its neighbours without filling the centre.
        for i in range(14):
            a = i * tau / 14
            end = (i + 1) * tau / 14
            r = 0.125 if j in (0, 5) else 0.131
            y = 0.526 + 0.048 * j
            cage.bar(
                ("ff9931", "ffd766", "ffe680")[j % 3],
                (r * cos(a), y, r * sin(a)),
                (r * cos(end), y, r * sin(end)),
                0.019,
                "ceramic",
            )
    for j in range(4):
        t = (j + 0.5) * tau / 4
        x, z = 0.167 * cos(t), 0.167 * sin(t)
        cage.bar(dark, (x, 0.476, z), (x, 0.823, z), 0.015)
        for y in (0.502, 0.796):
            cage.drum(BRASS, x, y, z, 0.023, 0.033, "bronze")
    cage.drum(BRASS, 0, 0.807, 0, 0.185, 0.039, "bronze")
    cage.drum(main, 0, 0.838, 0, 0.174, 0.046, "aluminium")
    cage.drum(IVORY, 0, 0.868, 0, 0.134, 0.026, "ceramic")
    cage.drum(main, 0, 0.885, 0, 0.082, 0.026, "aluminium")
    cage.drum(INK, 0, 0.902, 0, 0.038, 0.019)
    for sign in (-1, 1):
        x = sign * 0.244
        for z in (-0.074, 0.074):
            cage.box(dark, (sign * 0.181, 0.823, z), (0.149, 0.067, 0.041))
            cage.disc(BRASS, x, 0.823, z, 0.05, 0.043, "bronze")
        cage.disc(CHROME, x, 0.823, 0, 0.022, 0.208, "nickel")
        cage.disc(BRASS, x, 0.823, 0.109, 0.032, 0.027, "bronze")
        # Marine day marks stow pointing down. Each unfolds on its own pin.
        label = "pennant" if sign > 0 else "ensign"
        arm = Part(
            parts,
            label,
            (x, 0.823, 0),
            ("swing", "z", sign * (118 if sign > 0 else 106 + n % 3 * 9)),
            parent="lantern",
            window=(0.79, 1),
        )
        arm.box(dark, (x, 0.674, 0), (0.049, 0.305, 0.069))
        arm.disc(INK, x, 0.823, 0, 0.047, 0.075)
        arm.disc(CUT, x, 0.823, 0, 0.032, 0.149, "cut")
        arm.disc(BRASS, x, 0.519, 0, 0.054, 0.072, "bronze")
        arm.disc(RED if sign > 0 else BLUE, x, 0.519, 0, 0.039, 0.083, "ceramic")
        for i in range(4):
            y = 0.586 + i * 0.048
            arm.box(
                IVORY if i % 2 else (RED if sign > 0 else main),
                (x, y, 0),
                (0.073, 0.05, 0.08),
                "aluminium",
            )
        # A continuous steel spar inside the striped aluminium sleeves.
        # End below the axle bore and above the ceramic lens at the tip.
        arm.box(dark, (x, 0.673, 0), (0.036, 0.222, 0.04), "steel")


def beacon(n):
    name, main, dark, trim = PALETTES[n % len(PALETTES)]
    parts = []
    cabinet(parts, main, dark, trim)
    lid(parts, main, dark, trim)
    mast(parts, main, dark, trim, n)
    return design(
        name + " coastguard beacon",
        "Pull the bolt, slide the covers apart and raise the signal. The arms swing out once the lantern clears the deck. Close to stow it. Sound the horn to call the ferry. The lens is colored ceramic and does not cast light.",
        "latch",
        "horn",
        0.45,
        parts,
    )
