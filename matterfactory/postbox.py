"""A hand-cranked mail puzzle with notched dials and a pop-up messenger."""

from itertools import permutations

from .components import Part, PALETTES, BRASS, CHROME, IVORY, INK, RED
from .design import check, SCHEMA

CUT = "000000"
WALNUT = "704132"
OAK = "bb7850"
CUIVRE = "bc6137"
GOLD = "ffca48"
BLUE = "1d3d5a"


def postbox(edition=0):
    name, coat, trim, accent = PALETTES[edition % len(PALETTES)]
    code = list(permutations((1, 2, 3)))[(edition + 2) % 6]
    plumage = ("294879", "128785", "536ac1", "be5444", "567b49", "653876", "356584")[edition % 7]
    parts = []
    house = Part(parts, "post_office")
    # Feet and through-tenoned frame. The rear remains open below the ledge.
    for sign in (-1, 1):
        for z in (-0.264, 0.264):
            x = 0.685 * sign
            house.drum(INK, x, 0.028, z, 0.056, 0.056, "rubber")
            house.drum(BRASS, x, 0.065, z, 0.061, 0.04, "bronze")
            house.box(WALNUT, (x, 0.680, z), (0.078, 1.192, 0.078), "wood")
            house.box(coat, (x, 0.505, z), (0.089, 0.53, 0.089), "wood")
            house.box(BRASS, (x, 0.269, z), (0.092, 0.066, 0.094), "bronze")
            house.box(BRASS, (x, 1.226, z), (0.092, 0.074, 0.094), "bronze")
        house.box(trim, (sign * 0.69, 0.687, 0), (0.068, 1.16, 0.51), "wood")
        for y in (0.378, 0.66, 0.947):
            house.box(CUT, (sign * 0.69, y, 0), (0.145, 0.141, 0.231), "cut")
            house.box(BRASS, (sign * 0.690, y - 0.075, 0), (0.092, 0.033, 0.284), "bronze")
        house.bar(OAK, (sign * 0.695, 1.241, -0.269), (sign * 0.695, 1.241, 0.269), 0.038, "wood")
        # Lift columns, each bored through the lid of the lower case.
        house.drum(BLUE, sign * 0.256, 0.545, 0.020, 0.071, 0.717, "steel")
        for y in (0.246, 0.781):
            house.drum(BRASS, sign * 0.256, y, 0.020, 0.081, 0.063, "bronze")
    for y, h, shade in ((0.126, 0.093, trim), (0.188, 0.047, OAK), (0.875, 0.059, WALNUT)):
        house.box(shade, (0, y, 0), (1.485, h, 0.642), "wood")
        house.box(BRASS, (0, y, 0.32), (1.412, 0.025, 0.023), "bronze")
    for x in (-0.256, 0.256):
        house.drum(CUT, x, 0.549, 0.020, 0.048, 0.795, "cut")
    # Two bearing panels. Each spindle carries a coloured face and a separate rear cam.
    house.box(coat, (0, 0.524, 0.245), (1.36, 0.666, 0.068), "wood")
    house.box(WALNUT, (0, 0.516, -0.109), (1.36, 0.674, 0.056), "wood")
    for x in (-0.47, 0, 0.47):
        house.box(CUT, (x, 0.298, -0.109), (0.232, 0.111, 0.115), "cut")
    for x in (-0.229, 0.229):
        house.box(CUT, (x, 0.561, -0.109), (0.18, 0.348, 0.12), "cut")
    for y in (0.304, 0.786):
        house.box(trim, (0, y, 0.28), (1.312, 0.077, 0.034), "wood")
    for x in (-0.44, 0, 0.44):
        for z in (0.245, -0.109):
            house.disc(BRASS, x, 0.54, z, 0.087, 0.094, "bronze")
        house.disc(CUT, x, 0.54, 0, 0.047, 0.775, "cut")
        # An inverted ivory chevron on the case is the fixed target.
        for s in (-1, 1):
            house.bar(IVORY, (x + s * 0.053, 0.813, 0.317), (x, 0.766, 0.317), 0.017, "ceramic")
            house.bar(BRASS, (x + s * 0.055, 0.815, 0.289), (x + s * 0.055, 0.815, 0.316), 0.019, "bronze")
        house.box(BLUE, (x, 0.258, 0.28), (0.128, 0.065, 0.037), "steel")
    for x in (-0.606, 0.606):
        house.box(BRASS, (x, 0.253, 0.313), (0.074, 0.064, 0.107), "bronze")
    house.rod(CHROME, (-0.624, 0.252, 0.352), (0.624, 0.252, 0.352), 0.016, "chromium")
    # Upper well with raised panels and brass hinges. The split roof seals the reveal.
    for z in (-0.27, 0.27):
        house.box(trim, (0, 1.083, z), (1.359, 0.383, 0.059), "wood")
        for x in (-0.44, 0, 0.44):
            house.box(coat, (x, 1.08, z * 1.077), (0.414, 0.304, 0.049), "wood")
            house.box(OAK, (x, 1.08, z * 1.134), (0.327, 0.215, 0.033), "wood")
            house.box(IVORY, (x, 1.08, z * 1.197), (0.264, 0.164, 0.028), "ceramic")
            for s in (-1, 1):
                house.bar(BLUE, (x + s * 0.115, 1.143, z * 1.25), (x, 1.064, z * 1.25), 0.014, "ceramic")
            house.disc(RED, x, 1.069, z * 1.259, 0.032, 0.029, "ceramic")
    for s in (-1, 1):
        x = s * 0.698
        house.rod(CHROME, (x, 1.346, -0.36), (x, 1.346, 0.36), 0.021, "chromium")
        for z in (-0.288, 0.288):
            house.box(BRASS, (x, 1.308, z), (0.077, 0.141, 0.064), "bronze")
            house.disc(INK, x, 1.346, z * 1.18, 0.042, 0.044, "steel")
    marks = []
    for j, (x, turns) in enumerate(zip((-0.44, 0, 0.44), code, strict=True), start=1):
        d = Part(parts, ("west", "central", "east")[j - 1], (x, 0.54, 0), ("spin", "z", 1))
        parts[-1]["dial"] = j

        def rot(u, v, z):
            a, b = [(u, v), (v, -u), (-u, -v), (-v, u)][turns]
            return x + a, 0.54 + b, z

        d.disc(CHROME, x, 0.54, 0.045, 0.028, 0.629, "chromium")
        d.disc(BRASS, x, 0.54, -0.216, 0.164, 0.077, "bronze")
        d.box(
            CUT, rot(0, 0.162, -0.216), (0.142, 0.088, 0.131) if turns % 2 else (0.088, 0.142, 0.131), "cut"
        )
        d.disc(INK, x, 0.54, -0.268, 0.065, 0.046, "steel")
        d.disc(CHROME, x, 0.54, -0.294, 0.037, 0.036, "chromium")
        d.disc(BRASS, x, 0.54, 0.339, 0.187, 0.063, "bronze")
        d.disc(trim, x, 0.54, 0.376, 0.162, 0.042, "wood")
        for s in (-1, 1):
            for t in (-1, 1):
                d.disc(IVORY, x + s * 0.108, 0.54 + t * 0.108, 0.375, 0.017, 0.041, "ceramic")
        d.bar(RED, rot(0, -0.119, 0.41), rot(0, 0.111, 0.41), 0.029, "ceramic")
        d.bar(IVORY, rot(0, -0.109, 0.433), rot(0, 0.108, 0.433), 0.014, "ceramic")
        for s in (-1, 1):
            d.bar(GOLD, rot(s * 0.072, 0.056, 0.418), rot(0, 0.134, 0.418), 0.024, "bronze")
        d.disc(CHROME, x, 0.54, 0.426, 0.049, 0.061, "steel")
        d.disc(CUIVRE, x, 0.54, 0.458, 0.024, 0.021, "copper")
        d.ball(GOLD, rot(0, 0.135, 0.43), 0.031, "bronze")
        marks.append(len(d.ops))
    pointer = Part(parts, "pointer", (-0.44, 0.252, 0.352), ("slide", "x", 0.88))
    parts[-1]["dial"] = 0
    pointer.rod(RED, (-0.515, 0.252, 0.352), (-0.365, 0.252, 0.352), 0.048, "steel")
    pointer.rod(CUT, (-0.54, 0.252, 0.352), (-0.34, 0.252, 0.352), 0.03, "cut")
    pointer.box(RED, (-0.44, 0.259, 0.412), (0.188, 0.083, 0.045), "steel")
    for s in (-1, 1):
        pointer.bar(IVORY, (-0.44 + s * 0.042, 0.254, 0.446), (-0.44, 0.302, 0.446), 0.017, "ceramic")
    # The fork stops against an uncut rim unless all three gates face straight up.
    fence = Part(parts, "drop_fork", (0, 0.808, -0.216), ("slide", "y", -0.078), window=(0, 0.21))
    fence.box(BLUE, (0, 0.806, -0.216), (1.207, 0.052, 0.082), "steel")
    # Twin captive bushings run on guides anchored to the deck and bearing panel.
    for sign in (-1, 1):
        rail = 0.596 * sign
        house.box(BRASS, (rail, 0.664, -0.175), (0.034, 0.028, 0.163), "bronze")
        house.drum(CHROME, rail, 0.758, -0.216, 0.014, 0.207, "chromium")
        fence.drum(BRASS, rail, 0.806, -0.216, 0.046, 0.054, "bronze")
        fence.drum(CUT, rail, 0.806, -0.216, 0.031, 0.128, "cut")
    for x in (-0.44, 0, 0.44):
        fence.box(CUIVRE, (x, 0.768, -0.216), (0.05, 0.084, 0.066), "copper")
        fence.disc(BRASS, x, 0.802, -0.264, 0.029, 0.035, "bronze")
    for sign in (-1, 1):
        x = sign * 0.698
        lid = Part(
            parts,
            "roof_w" if sign < 0 else "roof_e",
            (x, 1.346, 0),
            ("swing", "z", -sign * 104),
            window=(0.21, 0.53),
        )
        lid.box(trim, (x * 0.472, 1.346, 0), (0.633, 0.063, 0.657), "wood")
        lid.box(coat, (x * 0.472, 1.386, 0), (0.630, 0.041, 0.641), "wood")
        for z in (-0.16, 0.16):
            lid.box(CUIVRE, (x * 0.5, 1.407, z), (0.59, 0.032, 0.06), "copper")
            lid.box(BRASS, (x * 0.9, 1.35, z), (0.11, 0.061, 0.082), "bronze")
            lid.rim(BRASS, x, 1.346, z, 0.061, 0.092, 0.024, "bronze")
        for u in (0.1, 0.83):
            for z in (-0.16, 0.16):
                lid.ball(BRASS, (x * u, 1.426, z), 0.02, "bronze")
    # A messenger in a hidden lift carries a sealed letter.
    lift = Part(parts, "messenger", (0, 0.949, 0), ("slide", "y", 0.508), window=(0.53, 0.81))
    for s in (-1, 1):
        lift.drum(CHROME, s * 0.256, 0.620, 0.02, 0.031, 0.674, "chromium")
        lift.drum(BRASS, s * 0.256, 0.963, 0.02, 0.073, 0.06, "bronze")
    lift.box(OAK, (0, 0.954, 0), (1.086, 0.059, 0.399), "wood")
    lift.box("476257", (0, 0.984, 0), (1.047, 0.023, 0.386), "fabric")
    for x in (-0.452, 0.452):
        lift.box(BRASS, (x, 1.046, 0), (0.16, 0.114, 0.137), "bronze")
        lift.box(RED, (x, 1.046, 0), (0.034, 0.12, 0.143), "fabric")
        lift.box(RED, (x, 1.046, 0), (0.164, 0.12, 0.032), "fabric")
        for sign in (-1, 1):
            lift.bar(RED, (x, 1.105, 0), (x + sign * 0.046, 1.131, 0), 0.014, "fabric")
    for sign in (-1, 1):
        lift.bar(BRASS, (sign * 0.04, 1.037, 0), (sign * 0.044, 0.991, 0.031), 0.018, "bronze")
    lift.ball(plumage, (0, 1.097, -0.022), 0.102, "wood")
    lift.ball(IVORY, (0, 1.079, 0.023), 0.083, "wood")
    lift.ball(plumage, (0, 1.191, 0.019), 0.095, "wood")
    lift.ball(IVORY, (0, 1.172, 0.074), 0.065, "ceramic")
    for sign in (-1, 1):
        lift.disc(IVORY, sign * 0.048, 1.211, 0.098, 0.032, 0.029, "ceramic")
        lift.disc(INK, sign * 0.048, 1.211, 0.114, 0.019, 0.02, "steel")
        lift.ball(IVORY, (sign * 0.043, 1.219, 0.125), 0.009, "ceramic")
        lift.bar(plumage, (0, 1.061, -0.076), (sign * 0.039, 1.051, -0.172), 0.026, "wood")
        lift.bar(BRASS, (sign * 0.05, 1.102, -0.082), (sign * 0.09, 1.102, -0.144), 0.022, "bronze")
        lift.bar(BRASS, (sign * 0.09, 1.102, -0.144), (sign * 0.175, 1.102, -0.144), 0.022, "bronze")
        lift.rod(CHROME, (sign * 0.175, 1.102, -0.154), (sign * 0.175, 1.102, 0.089), 0.014, "chromium")
        lift.disc(BRASS, sign * 0.175, 1.102, 0.091, 0.034, 0.027, "bronze")
    lift.bar(GOLD, (0, 1.174, 0.116), (0, 1.148, 0.163), 0.024, "bronze")
    lift.box(IVORY, (0, 1.092, 0.166), (0.191, 0.116, 0.032), "ceramic")
    for s in (-1, 1):
        lift.bar(BLUE, (s * 0.086, 1.139, 0.189), (0, 1.08, 0.189), 0.01, "ceramic")
    lift.disc(RED, 0, 1.082, 0.193, 0.022, 0.018, "ceramic")
    for s in (-1, 1):
        wing = Part(
            parts,
            "wing_w" if s < 0 else "wing_e",
            (s * 0.175, 1.102, -0.022),
            ("swing", "z", s * 84),
            parent="messenger",
            window=(0.81, 1),
        )
        wing.rim(BRASS, s * 0.175, 1.102, -0.022, 0.055, 0.107, 0.026, "bronze")
        for i, z in enumerate((-0.072, -0.021, 0.03)):
            wing.bar(plumage, (s * 0.231, 1.099, z), (s * (0.270 + 0.022 * i), 1.061, z), 0.028, "wood")
            wing.bar(
                IVORY,
                (s * (0.270 + 0.022 * i), 1.061, z),
                (s * (0.289 + 0.022 * i), 1.054, z),
                0.018,
                "ceramic",
            )
    return check(
        dict(
            schema=SCHEMA,
            mode="index",
            name=name + " Sky Post",
            story="Point the three arrows up. Dial or J selects a wheel. Turn or E advances it a quarter turn. Watch the notches from behind. When the fork drops, the courier rises with your letter. Reset to play again.",
            cue="chirp",
            seat=[0, 0, 0],
            parts=parts,
            rate=1.56,
            sorter=marks,
        )
    )
