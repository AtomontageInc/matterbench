"""An arcade crane. Two opposed sleeves engage a mushroom stud over a soft prize."""

from itertools import permutations
from math import cos, sin, tau

from .components import Part, PALETTES, BRASS, CHROME, IVORY, INK, RED
from .design import check, SCHEMA

CUT = "000000"
TEAK = "8f4932"
BOARD = "c57e50"
GOLD = "ffbe41"
SEA = "1f5a78"
FOAM = "64cace"
PEARL = "fff4d3"
FELT = "446673"
X = 0.366
LIFT = 0.25


def tidal(edition=0):
    name, coat, trim, accent = PALETTES[edition % len(PALETTES)]
    code = list(permutations((1, 2, 3)))[(edition + 4) % 6]
    parts = []
    b = Part(parts, "breakwater")
    # Open timber cabinet with through posts and bored shaft bearings.
    for sign in (-1, 1):
        x = sign * 0.752
        for z in (-0.307, 0.307):
            b.drum(INK, x, 0.038, z, 0.066, 0.076, "rubber")
            b.drum(BRASS, x, 0.084, z, 0.074, 0.047, "bronze")
            b.box(TEAK, (x, 1.083, z), (0.096, 1.982, 0.096), "wood")
            for y in (0.238, 0.693, 1.852):
                b.box(trim, (x, y, z), (0.127, 0.096, 0.127), "steel")
                b.box(accent, (x, y + 0.031, z), (0.138, 0.025, 0.138), "bronze")
            b.box(coat, (x, 1.292, z), (0.102, 1.072, 0.107), "wood")
            b.box(IVORY, (x, 1.29, z * 1.17), (0.051, 1.041, 0.025), "ceramic")
            b.drum(GOLD, x, 2.1, z, 0.078, 0.115, "bronze")
            b.ball(accent, (x, 2.16, z), 0.065, "ceramic")
        for y in (0.152, 0.678, 1.927, 2.038):
            b.box(coat, (x, y, 0), (0.106, 0.092, 0.654), "wood")
        # A braced foot on either end. The back is open for access to all three shafts.
        for s in (-1, 1):
            b.bar(TEAK, (x, 0.163, 0.244 * s), (x, 0.595, -0.244 * s), 0.029, "wood")
        b.disc(BRASS, x, 1.151, 0.37, 0.042, 0.041, "bronze")
        b.disc(BRASS, x, 1.431, 0.37, 0.042, 0.041, "bronze")
    for z in (-0.307, 0.307):
        b.box(TEAK, (0, 0.15, z), (1.54, 0.122, 0.091), "wood")
        b.box(trim, (0, 1.994, z), (1.545, 0.151, 0.093), "wood")
    b.box(BOARD, (0, 0.196, 0), (1.55, 0.059, 0.663), "wood")
    b.box(BOARD, (0, 0.691, 0.1), (1.534, 0.06, 0.528), "wood")
    b.box(SEA, (0, 0.702, 0.358), (1.53, 0.048, 0.045), "wood")
    b.box(trim, (0, 0.456, 0.289), (1.472, 0.459, 0.093), "wood")
    b.box(SEA, (0, 0.454, -0.301), (1.503, 0.138, 0.074), "wood")
    b.box(coat, (0, 0.453, 0.337), (1.39, 0.428, 0.035), "wood")
    b.box(BRASS, (0, 0.66, 0.359), (1.394, 0.027, 0.028), "bronze")
    b.box(SEA, (0, 0.195, 0.346), (1.442, 0.151, 0.058), "wood")
    # Fixed bearings for the individually keyed shafts.
    for x in (-0.438, 0, 0.438):
        for z in (-0.317, 0.342):
            b.disc(BRASS, x, 0.454, z, 0.081, 0.087, "bronze")
        b.disc(CUT, x, 0.454, 0.004, 0.046, 0.928, "cut")
        for s in (-1, 1):
            b.bar(PEARL, (x + s * 0.042, 0.681, 0.391), (x, 0.638, 0.391), 0.015, "ceramic")
        b.box(GOLD, (x, 0.682, 0.378), (0.121, 0.024, 0.04), "bronze")
    b.rod(CHROME, (-0.646, 0.194, 0.45), (0.646, 0.194, 0.45), 0.021, "steel")
    for s in (-1, 1):
        b.box(BRASS, (0.621 * s, 0.194, 0.405), (0.065, 0.077, 0.113), "bronze")
    # Two parallel bridge rails through bored saddles. Each is seated at both ends.
    for z in (-0.193, 0.193):
        b.rod(CHROME, (-0.771, 1.985, z), (0.771, 1.985, z), 0.021, "steel")
        for s in (-1, 1):
            b.rod(BRASS, (0.666 * s, 1.985, z), (0.736 * s, 1.985, z), 0.055, "bronze")
    # An upper and a lower journal constrain the delivery platen at the back.
    b.box(SEA, (0, 1.345, -0.316), (1.519, 0.075, 0.078), "wood")
    for y in (0.334, 1.345):
        b.box(BRASS, (X, y, -0.294), (0.114, 0.077, 0.115), "bronze")
    b.box(TEAK, (X, 0.303, -0.312), (0.107, 0.231, 0.068), "wood")
    b.drum(CHROME, X, 0.845, -0.26, 0.022, 1.011, "steel")
    # Fixed landing on the left. The pad has a soft top and a solid threaded boss.
    b.drum(trim, -X, 0.746, 0, 0.138, 0.071, "steel")
    b.drum(GOLD, -X, 0.763, 0, 0.216, 0.047, "bronze")
    b.drum(FELT, -X, 0.79, 0, 0.202, 0.04, "fabric")
    # A scalloped valance with a fan-shell crest over the play window.
    for i in range(-5, 6):
        x = 0.124 * i
        c = coat if i % 2 else IVORY
        b.box(c, (x, 1.977, 0.364), (0.125, 0.22, 0.053), "fabric")
        b.disc(c, x, 1.868, 0.364, 0.062, 0.053, "fabric")
        b.disc(BRASS, x, 1.858, 0.394, 0.021, 0.029, "bronze")
    for i in range(-4, 5):
        a = i * 0.22
        end = (0.347 * sin(a), 2.002 + 0.347 * cos(a), 0.395)
        b.bar(SEA, (0, 1.998, 0.397), end, 0.057, "wood")
        b.bar(FOAM if i % 2 else IVORY, (0, 2.014, 0.444), (end[0], end[1], 0.444), 0.023, "ceramic")
    b.disc(BRASS, 0, 2.036, 0.441, 0.111, 0.056, "bronze")
    b.ball(PEARL, (0, 2.038, 0.47), 0.083, "ceramic")
    marks = []
    for j, (x, turns) in enumerate(zip((-0.438, 0, 0.438), code, strict=True), start=1):
        dial = Part(parts, ("port", "keel", "starboard")[j - 1], (x, 0.454, 0), ("spin", "z", 1))
        parts[-1]["dial"] = j

        def rot(u, v, z):
            a, c = [(u, v), (v, -u), (-u, -v), (-v, u)][turns]
            return x + a, 0.454 + c, z

        dial.disc(CHROME, x, 0.454, 0.013, 0.031, 0.913, "steel")
        dial.disc(BRASS, x, 0.454, -0.405, 0.098, 0.054, "bronze")
        dial.disc(INK, x, 0.454, -0.44, 0.076, 0.042, "steel")
        dial.bar(GOLD, rot(0, 0, -0.469), rot(0, 0.077, -0.469), 0.018, "bronze")
        dial.disc(BRASS, x, 0.454, 0.435, 0.169, 0.065, "bronze")
        dial.disc(SEA, x, 0.454, 0.472, 0.141, 0.04, "wood")
        for k in range(8):
            a = k * tau / 8
            dial.disc(IVORY, x + 0.145 * cos(a), 0.454 + 0.145 * sin(a), 0.471, 0.014, 0.026, "ceramic")
        dial.bar(FOAM, rot(0, -0.098, 0.494), rot(0, 0.087, 0.494), 0.036, "steel")
        for s in (-1, 1):
            dial.bar(PEARL, rot(0.069 * s, 0.048, 0.515), rot(0, 0.121, 0.515), 0.02, "ceramic")
        dial.disc(INK, x, 0.454, 0.521, 0.048, 0.056, "steel")
        dial.disc(BRASS, x, 0.454, 0.553, 0.027, 0.026, "bronze")
        dial.ball(GOLD, rot(0, 0.121, 0.526), 0.033, "bronze")
        marks.append(len(dial.ops))
    pointer = Part(parts, "selector", (-0.438, 0.194, 0.45), ("slide", "x", 0.876))
    parts[-1]["dial"] = 0
    pointer.rod(RED, (-0.508, 0.194, 0.45), (-0.368, 0.194, 0.45), 0.057, "steel")
    pointer.rod(CUT, (-0.54, 0.194, 0.45), (-0.34, 0.194, 0.45), 0.035, "cut")
    pointer.box(RED, (-0.438, 0.194, 0.522), (0.176, 0.081, 0.052), "steel")
    for s in (-1, 1):
        pointer.bar(PEARL, (-0.438 + s * 0.047, 0.186, 0.555), (-0.438, 0.23, 0.555), 0.018, "ceramic")

    # Each stage has its own moving volume. The shared travel of the sweep and
    # hoist carries the prize only while both shoes are underneath its stud.
    x = -X
    shuttle = Part(parts, "trolley", (x, 1.985, 0), ("slide", "x", 2 * X), window=(0.423, 0.639))
    for z in (-0.193, 0.193):
        shuttle.rod(BRASS, (x - 0.184, 1.985, z), (x + 0.184, 1.985, z), 0.059, "bronze")
        shuttle.rod(CUT, (x - 0.204, 1.985, z), (x + 0.204, 1.985, z), 0.033, "cut")
    for s in (-1, 1):
        shuttle.box(coat, (x + 0.125 * s, 1.985, 0), (0.068, 0.086, 0.319), "steel")
        shuttle.box(INK, (x + 0.097 * s, 1.985, 0), (0.09, 0.086, 0.109), "steel")
    shuttle.drum(trim, x, 2.003, 0, 0.097, 0.238, "steel")
    shuttle.drum(BRASS, x, 2.096, 0, 0.114, 0.048, "bronze")
    shuttle.drum(BRASS, x, 1.9, 0, 0.114, 0.041, "bronze")
    shuttle.drum(CUT, x, 2.001, 0, 0.073, 0.345, "cut")
    lift = Part(parts, "hoist", (x, 1.985, 0), ("slide", "y", LIFT), parent="trolley", window=(0.26, 0.408))
    lift.drum(SEA, x, 1.92, 0, 0.061, 0.5, "steel")
    lift.drum(BRASS, x, 1.69, 0, 0.067, 0.042, "bronze")
    lift.drum(CUT, x, 1.921, 0, 0.043, 0.547, "cut")
    lift.drum(coat, x, 2.188, 0, 0.079, 0.075, "steel")
    lift.ball(BRASS, (x, 2.231, 0), 0.039, "bronze")
    ram = Part(parts, "ram", (x, 1.328 + LIFT, 0), ("slide", "y", -LIFT), parent="hoist", window=(0, 0.137))
    y = 1.328 + LIFT
    ram.rod(CHROME, (x, y, 0), (x, 1.991, 0), 0.03, "steel")
    ram.rod(INK, (x - 0.349, y, 0), (x + 0.349, y, 0), 0.021, "steel")
    ram.box(trim, (x, y, 0), (0.094, 0.082, 0.089), "steel")
    for s in (-1, 1):
        ram.rod(GOLD, (x + 0.346 * s, y, 0), (x + 0.366 * s, y, 0), 0.037, "bronze")
        label = "left" if s < 0 else "right"
        jaw = Part(
            parts,
            label + "_rack",
            (x + 0.244 * s, y, 0),
            ("slide", "x", -0.088 * s),
            parent="ram",
            window=(0.146, 0.254),
        )
        jaw.rod(BRASS, (x + 0.152 * s, y, 0), (x + 0.336 * s, y, 0), 0.062, "bronze")
        jaw.rod(CUT, (x + 0.14 * s, y, 0), (x + 0.356 * s, y, 0), 0.031, "cut")
        finger = Part(
            parts,
            label + "_hook",
            (x + 0.199 * s, y, 0),
            ("slide", "x", 0.088 * s),
            parent=label + "_rack",
            window=(0.651, 0.762),
        )
        u = x + 0.199 * s
        finger.box(coat, (u, y - 0.103, 0), (0.05, 0.178, 0.099), "steel")
        finger.box(trim, (x + 0.172 * s, y - 0.197, 0), (0.098, 0.048, 0.095), "steel")
        finger.box(INK, (x + 0.169 * s, y - 0.166, 0), (0.084, 0.023, 0.086), "rubber")
        finger.rod(SEA, (u - 0.038, y, 0), (u + 0.038, y, 0), 0.102, "steel")
        finger.rod(CUT, (u - 0.058, y, 0), (u + 0.058, y, 0), 0.073, "cut")
        finger.disc(BRASS, u, y - 0.116, 0.057, 0.022, 0.03, "bronze")
    # Two coaxial sleeves let the tray meet the toy at height, then descend with it.
    rise = Part(parts, "lift_rail", (X, 0.703, -0.26), ("slide", "y", LIFT), window=(0.058, 0.389))
    rise.drum(BRASS, X, 0.703, -0.26, 0.054, 0.308, "bronze")
    rise.drum(CUT, X, 0.703, -0.26, 0.033, 0.365, "cut")
    tray = Part(
        parts, "landing", (X, 0.786, -0.26), ("slide", "y", -LIFT), parent="lift_rail", window=(0.777, 1)
    )
    tray.box(trim, (X, 0.787, -0.181), (0.111, 0.048, 0.076), "steel")
    tray.drum(SEA, X, 0.802, -0.26, 0.081, 0.061, "steel")
    tray.drum(GOLD, X, 0.763, 0, 0.208, 0.047, "bronze")
    tray.drum(FELT, X, 0.79, 0, 0.198, 0.04, "fabric")
    tray.drum(CUT, X, 0.79, -0.26, 0.066, 0.162, "cut")
    prize = Part(parts, "octopod", (x, 0.948, 0), ("slide", "y", -LIFT), parent="hoist", window=(0.777, 1))
    plum, light = (
        ("7853ac", "eb86ba"),
        ("f35342", "ffab44"),
        ("15b6b5", "65e8c5"),
        ("db4679", "ff9d9b"),
        ("f89334", "ffdc69"),
    )[edition % 5]
    prize.drum(INK, x, 0.834, 0, 0.109, 0.04, "rubber")
    for i in range(8):
        a = tau * (i + 0.5) / 8
        u, w = cos(a), sin(a)
        prize.bar(
            plum, (x + 0.058 * u, 0.893, 0.058 * w), (x + 0.147 * u, 0.852, 0.147 * w), 0.035, "fabric"
        )
        prize.ball(light, (x + 0.156 * u, 0.87, 0.156 * w), 0.04, "fabric")
        prize.drum(PEARL, x + 0.161 * u, 0.833, 0.161 * w, 0.022, 0.035, "rubber")
    prize.ball(plum, (x, 0.969, 0), 0.123, "fabric")
    # A resilient inner body sits under the fabric. Flexible cores in the arms
    # run into it, while the central tie bears the lifting load through a washer.
    prize.ball("f3bc61", (x, 0.958, 0.008), 0.093, "rubber")
    for i in range(8):
        a = tau * (i + 0.5) / 8
        u, w = cos(a), sin(a)
        prize.bar(
            "e59358", (x + 0.038 * u, 0.912, 0.038 * w), (x + 0.142 * u, 0.857, 0.142 * w), 0.015, "rubber"
        )
    for s in (-1, 1):
        prize.ball(PEARL, (x + s * 0.056, 0.982, 0.097), 0.043, "ceramic")
        prize.ball(INK, (x + s * 0.051, 0.986, 0.127), 0.024, "steel")
        prize.ball(PEARL, (x + s * 0.043, 0.997, 0.145), 0.011, "ceramic")
        prize.box(light, (x + s * 0.067, 0.927, 0.092), (0.041, 0.02, 0.025), "fabric")
        prize.bar(INK, (x + s * 0.022, 0.939, 0.121), (x, 0.926, 0.121), 0.01, "leather")
    prize.drum(INK, x, 1.068, 0, 0.087, 0.031, "leather")
    prize.drum(GOLD, x, 1.089, 0, 0.062, 0.032, "bronze")
    prize.drum(BRASS, x, 1.147, 0, 0.023, 0.153, "bronze")
    prize.drum(CHROME, x, 1.2, 0, 0.076, 0.046, "steel")
    prize.drum(RED, x, 1.23, 0, 0.057, 0.02, "rubber")
    prize.drum(BRASS, x, 0.841, 0, 0.071, 0.023, "bronze")
    prize.drum("99603b", x, 0.871, 0, 0.042, 0.04, "leather")
    prize.drum("99603b", x, 1.046, 0, 0.042, 0.045, "leather")
    prize.drum(CHROME, x, 1.023, 0, 0.013, 0.39, "steel")
    prize.drum(INK, x, 0.834, 0, 0.029, 0.02, "steel")
    prize.box(CUT, (x, 0.825, 0), (0.016, 0.017, 0.041), "cut")
    return check(
        dict(
            schema=SCHEMA,
            mode="index",
            name=name + " Tidal Claw",
            story="Win the toy octopus. Pick a wheel with Dial or J and turn it with Turn or E. Point all three arrows up. Watch the two hooks catch the stud and carry the toy onto the rising tray. Reset to play again.",
            cue="chime",
            seat=[0, 0, 0],
            parts=parts,
            rate=1.65,
            sorter=marks,
        )
    )
