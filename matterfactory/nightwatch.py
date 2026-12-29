"""An astronomical shooting gallery with an open gimbal and a folding orbital probe."""

from math import cos, sin, pi
from .components import Part, PALETTES, INK, CHROME, BRASS, IVORY
from .design import check, SCHEMA
from .optics import axes

H, Z = 1.34, 0.33
BLACK = "102034"
SKY = "17355b"
MIST = "67d5d3"
FROST = "a5e9f4"
PEACH = "ff945f"
HONEY = "ffdb68"
WHITE = "fff2d6"
TEAK = "91462c"
CUT = "000000"
PEGS = [
    ((-2, 1), (1, 1), (0, 2)),
    ((-1, 1), (2, 2), (0, 1)),
    ((-2, 2), (0, 1), (1, 2)),
    ((-1, 2), (0, 1), (2, 1)),
    ((-2, 0), (0, 2), (2, 1)),
    ((-2, 1), (0, 2), (2, 0)),
]


def nightwatch(edition=0):
    name, coat, trim, accent = PALETTES[edition % len(PALETTES)]
    parts = []
    b = Part(parts, "observatory")
    # Open timber bench on four ferruled legs. A steel cradle takes the launch loads.
    for sign in (-1, 1):
        x = sign * 0.96
        for z in (-0.999, 0.695):
            b.drum(INK, x, 0.025, z, 0.088, 0.05, "rubber")
            b.box(TEAK, (x, 0.202, z), (0.11, 0.35, 0.11), "wood")
            b.drum(BRASS, x, 0.074, z, 0.086, 0.057, "bronze")
            b.box(trim, (x, 0.285, z), (0.129, 0.082, 0.135), "steel")
        b.box(coat, (x, 0.281, -0.15), (0.098, 0.086, 1.733), "wood")
        for zz in [-0.892, 0.58]:
            b.bar(
                TEAK,
                (x, 0.119, zz + 0.102 * (-1 if zz < 0 else 1)),
                (x, 0.285, zz + 0.186 * (1 if zz < 0 else -1)),
                0.029,
                "wood",
            )
        b.box(trim, (x, 0.361, -0.154), (0.165, 0.092, 1.862), "wood")
        for k in range(7):
            b.box(
                "bd7951" if (k + (sign > 0)) % 2 else TEAK,
                (sign * 0.47, 0.384, 0.673 - k * 0.255),
                (0.95, 0.058, 0.259),
                "wood",
            )
    for z in (-1.023, 0.747):
        b.box(trim, (0, 0.327, z), (2.076, 0.152, 0.094), "wood")
        b.box(BRASS, (0, 0.374, z + 0.044 * (1 if z > 0 else -1)), (2.044, 0.035, 0.032), "bronze")
        for i in range(-4, 5):
            b.disc(IVORY, i * 0.234, 0.311, z + 0.05 * (1 if z > 0 else -1), 0.022, 0.025, "ceramic")
    # A constellation stage. Individually supported targets stand proud of a ribbed night sky.
    b.box(SKY, (0, 1.036, -1.02), (2.064, 1.31, 0.062), "wood")
    b.box(SKY, (0, 1.922, -1.02), (1.72, 0.47, 0.062), "wood")
    for s in (-1, 1):
        b.box(TEAK, (s * 0.968, 1.02, -1.052), (0.116, 1.377, 0.119), "wood")
        b.box(trim, (s * 0.967, 1.342, -0.98), (0.151, 0.76, 0.063), "steel")
        b.ball(accent, (s * 0.968, 1.712, -1.018), 0.089, "bronze")
        b.bar(BRASS, (s * 1.01, 1.64, -1.022), (s * 0.793, 2.139, -1.022), 0.05, "bronze")
        b.bar(TEAK, (s * 0.94, 0.82, -1.03), (s * 0.94, 0.39, -0.63), 0.047, "wood")
        b.box(BLACK, (s * 0.879, 1.796, -1.018), (0.126, 0.265, 0.073), "wood")
        b.box(trim, (s * 0.822, 1.221, -1.086), (0.092, 1.84, 0.069), "steel")
    b.box(trim, (0, 2.136, -1.018), (1.653, 0.093, 0.119), "wood")
    b.box(BRASS, (0, 2.17, -0.991), (1.641, 0.042, 0.044), "bronze")
    b.disc(HONEY, 0, 2.133, -0.946, 0.118, 0.074, "bronze")
    b.disc(INK, 0, 2.133, -0.904, 0.09, 0.029, "steel")
    b.disc(FROST, 0, 2.133, -0.882, 0.058, 0.025, "ceramic")
    b.disc(INK, 0.023, 2.153, -0.867, 0.05, 0.019, "steel")
    for i in range(17):
        b.disc(
            IVORY if i % 3 else MIST,
            0.767 * cos(i * 2.39),
            1.455 + 0.549 * sin(i * 1.84),
            -0.987,
            0.014 + 0.005 * (i % 3),
            0.038,
            "ceramic",
        )
    marks = []
    for k, (yaw, pitch) in enumerate(PEGS[edition % len(PEGS)]):
        ray = axes(yaw, pitch)[2]
        x, y, z = [a + b * 1.148 for a, b in zip((0, H, Z), ray, strict=True)]
        colour = (PEACH, MIST, HONEY)[k]
        b.disc(CHROME, x, y, (-1 + z) / 2, 0.035, 1 + z, "steel")
        b.disc(BRASS, x, y, -0.974, 0.086, 0.043, "bronze")
        b.disc(colour, x, y, z - 0.063, 0.089, 0.053, "ceramic")
        for i in range(4):
            t = i * pi / 4
            dx, dy = cos(t) * (0.165 if i % 2 == 0 else 0.121), sin(t) * (0.165 if i % 2 == 0 else 0.121)
            b.bar(BRASS, (x - dx, y - dy, z - 0.052), (x + dx, y + dy, z - 0.052), 0.018, "bronze")
        b.ball(colour, (x, y, z), 0.075, "ceramic")
        marks.append(["observatory", len(b.ops)])

    # A steel counterweight in the cast base below a stout slotted bearing.
    b.drum(INK, 0, 0.446, Z, 0.301, 0.097, "steel")
    b.drum(BRASS, 0, 0.496, Z, 0.264, 0.047, "bronze")
    b.drum(trim, 0, 0.679, Z, 0.104, 0.387, "steel")
    b.drum(CUT, 0, 0.721, Z, 0.067, 0.312, "cut")
    for i in range(6):
        x, z = cos(i * pi / 3), sin(i * pi / 3)
        b.bar(coat, (0.212 * x, 0.491, Z + 0.212 * z), (0.1 * x, 0.816, Z + 0.1 * z), 0.036, "steel")
        b.drum(CHROME, 0.221 * x, 0.544, Z + 0.221 * z, 0.024, 0.047, "chromium")
    b.drum(INK, 0, 0.84, Z, 0.18, 0.087, "steel")
    b.drum(BRASS, 0, 0.898, Z, 0.21, 0.057, "bronze")
    b.drum(CUT, 0, 0.857, Z, 0.067, 0.18, "cut")
    for i in range(-2, 3):
        t = i * pi / 7.5
        b.drum(WHITE, 0.196 * sin(t), 0.904, Z + 0.196 * cos(t), 0.018, 0.048, "ceramic")

    pivot = (0, H, Z)
    mount = Part(parts, "alidade", pivot, ("swing", "y", -48))
    mount.drum(CHROME, 0, 0.823, Z, 0.051, 0.284, "steel")
    mount.drum(INK, 0, 0.968, Z, 0.206, 0.051, "steel")
    mount.bar(PEACH, (0, 0.966, Z + 0.164), (0, 0.966, Z + 0.241), 0.019, "copper")
    for s in (-1, 1):
        x = 0.177 * s
        mount.box(coat, (x, 1.152, Z), (0.061, 0.368, 0.099), "steel")
        mount.box(trim, (x, 1.115, Z), (0.077, 0.204, 0.113), "steel")
        mount.box(CUT, (x, 1.119, Z), (0.14, 0.11, 0.057), "cut")
        mount.rod(BRASS, (x - 0.051, H, Z), (x + 0.051, H, Z), 0.085, "bronze")
        mount.rod(CUT, (x - 0.061, H, Z), (x + 0.061, H, Z), 0.042, "cut")
        for k in (-1, 0, 1):
            t = 0.46 * k
            mount.rod(
                WHITE,
                (x + s * 0.04, H + 0.066 * cos(t), Z - 0.066 * sin(t)),
                (x + s * 0.058, H + 0.066 * cos(t), Z - 0.066 * sin(t)),
                0.011,
                "ceramic",
            )
    lens = Part(parts, "telescope", pivot, ("swing", "x", 36), parent="alidade")
    lens.disc(coat, 0, H, Z - 0.084, 0.086, 0.584, "aluminium")
    lens.disc(trim, 0, H, Z - 0.317, 0.111, 0.169, "aluminium")
    lens.disc(BRASS, 0, H, Z - 0.389, 0.126, 0.041, "bronze")
    lens.disc(BLACK, 0, H, Z - 0.404, 0.097, 0.03, "rubber")
    lens.disc(MIST, 0, H, Z - 0.42, 0.077, 0.022, "ceramic")
    for z in (-0.223, -0.172, -0.055, 0.052, 0.164):
        lens.disc(accent, 0, H, Z + z, 0.096, 0.029, "bronze")
    lens.disc(CHROME, 0, H, Z + 0.226, 0.059, 0.139, "steel")
    lens.disc(INK, 0, H, Z + 0.293, 0.072, 0.077, "rubber")
    for i in range(12):
        c, s = cos(i * pi / 6), sin(i * pi / 6)
        lens.disc(BRASS, 0.089 * c, H + 0.089 * s, Z + 0.113, 0.015, 0.062, "bronze")
    for s in (-1, 1):
        lens.rod(INK, (0.067 * s, H, Z), (0.249 * s, H, Z), 0.027, "steel")
        lens.rod(trim, (0.24 * s, H, Z), (0.286 * s, H, Z), 0.074, "steel")
        lens.rod(BRASS, (0.273 * s, H, Z), (0.308 * s, H, Z), 0.049, "bronze")
        lens.rod(WHITE, (0.293 * s, H, Z), (0.321 * s, H, Z), 0.023, "ceramic")
        lens.bar(PEACH, (0.26 * s, H + 0.051, Z), (0.26 * s, H + 0.095, Z), 0.014, "copper")
    lens.disc(INK, 0, H, Z - 0.043, 0.06, 0.729, "rubber")
    lens.disc(CUT, 0, H, Z, 0.037, 0.917, "cut")

    # A two-leaf hatch runs fore and aft in three-sided grooves. The elevator
    # stays captive in a deep socket, even with the two solar panels extended.
    x = 0.76
    launch = b
    b.drum(CUT, x, 0.379, Z, 0.119, 0.282, "cut")
    launch.box(INK, (x, 0.419, Z), (0.458, 0.043, 0.49), "steel")
    launch.box(trim, (x, 0.641, Z), (0.458, 0.42, 0.49), "steel")
    launch.box(SKY, (x, 0.663, Z), (0.397, 0.406, 0.411), "aluminium")
    launch.box(CUT, (x, 0.704, Z), (0.358, 0.517, 0.377), "cut")
    launch.drum(BLACK, x, 0.261, Z, 0.106, 0.362, "steel")
    launch.drum(BRASS, x, 0.133, Z, 0.118, 0.048, "bronze")
    launch.drum(CUT, x, 0.319, Z, 0.073, 0.362, "cut")
    for s in (-1, 1):
        a = x + s * 0.209
        launch.box(BRASS, (a, 0.89, Z), (0.055, 0.108, 0.911), "bronze")
        launch.box(CUT, (x + s * 0.186, 0.896, Z), (0.069, 0.069, 0.848), "cut")
        for t in (-1, 1):
            launch.box(trim, (a, 0.765, Z + t * 0.258), (0.056, 0.179, 0.053), "steel")
            launch.disc(CHROME, a, 0.798, Z + t * 0.282, 0.015, 0.045, "steel")
        launch.box(coat, (x, 0.641, Z + s * 0.25), (0.306, 0.279, 0.031), "steel")
        launch.disc(BRASS, x, 0.65, Z + s * 0.269, 0.116, 0.039, "bronze")
        launch.disc(BLACK, x, 0.65, Z + s * 0.286, 0.091, 0.031, "steel")
        for k in range(3):
            launch.disc(
                (PEACH, MIST, HONEY)[k], x + (k - 1) * 0.056, 0.648, Z + s * 0.306, 0.022, 0.021, "ceramic"
            )
    for s in (-1, 1):
        door = Part(
            parts,
            "hatch_a" if s < 0 else "hatch_b",
            (x, 0.897, Z + s * 0.103),
            ("slide", "z", s * 0.205),
            window=(0, 0.254),
        )
        door.box(IVORY, (x, 0.896, Z + s * 0.106), (0.403, 0.037, 0.19), "aluminium")
        door.box(coat, (x, 0.919, Z + s * 0.112), (0.304, 0.03, 0.146), "steel")
        for k in range(-2, 3):
            door.bar(
                WHITE if k == 0 else accent,
                (x + k * 0.049 - 0.014, 0.93, Z + s * 0.073),
                (x + k * 0.049 + 0.014, 0.93, Z + s * 0.156),
                0.013,
                "ceramic",
            )
    probe = Part(parts, "firefly", (x, 0.487, Z), ("slide", "y", 0.515), window=(0.267, 0.762))
    probe.drum(CHROME, x, 0.33, Z, 0.057, 0.309, "steel")
    probe.drum(BRASS, x, 0.479, Z, 0.144, 0.038, "bronze")
    probe.drum(INK, x, 0.504, Z, 0.078, 0.02, "rubber")
    probe.drum(coat, x, 0.594, Z, 0.063, 0.17, "aluminium")
    probe.drum(BLACK, x, 0.609, Z, 0.039, 0.127, "steel")
    probe.drum(HONEY, x, 0.548, Z, 0.075, 0.04, "gold")
    probe.drum(HONEY, x, 0.69, Z, 0.073, 0.076, "gold")
    probe.disc(SKY, x, 0.611, Z + 0.049, 0.055, 0.086, "steel")
    probe.disc(FROST, x, 0.611, Z + 0.095, 0.034, 0.035, "ceramic")
    probe.drum(CHROME, x, 0.749, Z, 0.035, 0.064, "steel")
    probe.ball(IVORY, (x, 0.802, Z), 0.088, "aluminium")
    probe.box(CUT, (x, 0.87, Z), (0.224, 0.125, 0.235), "cut")
    probe.ball(CUT, (x, 0.832, Z), 0.073, "cut")
    probe.drum(BRASS, x, 0.789, Z, 0.013, 0.087, "copper")
    probe.ball(PEACH, (x, 0.827, Z), 0.024, "ceramic")
    for s in (-1, 1):
        j = x + s * 0.126

        for t in (-1, 1):
            probe.bar(
                BRASS, (x + s * 0.036, 0.689, Z + t * 0.05), (j, 0.69, Z + t * 0.085), 0.015, "bronze"
            )
            probe.disc(INK, j, 0.69, Z + t * 0.08, 0.031, 0.034, "steel")
        probe.disc(CHROME, j, 0.69, Z, 0.014, 0.19, "steel")
        wing = Part(
            parts,
            "port_array" if s < 0 else "starboard_array",
            (j, 0.69, Z),
            ("swing", "z", s * 90),
            parent="firefly",
            window=(0.784, 1),
        )
        wing.disc(BRASS, j, 0.69, Z, 0.04, 0.063, "bronze")
        wing.box(CHROME, (j, 0.58, Z), (0.035, 0.12, 0.2), "aluminium")
        wing.box(CHROME, (j, 0.646, Z), (0.031, 0.047, 0.048), "steel")
        wing.disc(CUT, j, 0.69, Z, 0.026, 0.181, "cut")
        for k in range(3):
            for m in (-1, 0, 1):
                wing.box(
                    ("305eac", "274086", "236eae")[(m + k) % 3],
                    (j + s * 0.018, 0.541 + k * 0.039, Z + m * 0.064),
                    (0.019, 0.032, 0.05),
                    "ceramic",
                )
        for t in (-1, 1):
            wing.box(HONEY, (j, 0.58, Z + t * 0.103), (0.041, 0.121, 0.02), "copper")
    # Curved lunar relief on the lower chart, with inlaid crater floors.
    for i in range(-2, 3):
        v = 0.699 + 0.074 * cos(2 * i + 1)
        b.disc("406480", i * 0.372, v - 0.138, -0.963, 0.253, 0.061, "aluminium")
        b.disc("7395a6", i * 0.372 + 0.046, v - 0.041, -0.922, 0.079, 0.047, "aluminium")
        b.disc(trim, i * 0.372 + 0.046, v - 0.041, -0.895, 0.049, 0.034, "steel")
    # The watch rabbit's ears have tubular bearings behind two tiny captive caps.
    rabbit = Part(parts, "watchkeeper")
    x, z = -0.704, 0.333
    rabbit.drum(trim, x, 0.444, z, 0.243, 0.062, "steel")
    rabbit.drum(BRASS, x, 0.477, z, 0.229, 0.037, "bronze")
    rabbit.drum(INK, x, 0.503, z, 0.208, 0.027, "rubber")
    for s in (-1, 1):
        rabbit.ball(WHITE, (x + s * 0.083, 0.556, z + 0.064), 0.078, "ceramic")
        rabbit.ball(coat, (x + s * 0.12, 0.676, z), 0.072, "fabric")
        rabbit.bar(
            WHITE, (x + s * 0.141, 0.651, z + 0.013), (x + s * 0.168, 0.734, z + 0.09), 0.043, "ceramic"
        )
        rabbit.ball(CHROME, (x + s * 0.17, 0.74, z + 0.104), 0.05, "aluminium")
    rabbit.ball(coat, (x, 0.659, z), 0.154, "fabric")
    rabbit.ball(TEAK, (x, 0.646, z), 0.108, "wood")
    rabbit.disc(WHITE, x, 0.663, z + 0.125, 0.103, 0.071, "ceramic")
    rabbit.disc(BRASS, x, 0.663, z + 0.164, 0.074, 0.032, "bronze")
    rabbit.disc(SKY, x, 0.663, z + 0.186, 0.05, 0.024, "ceramic")
    rabbit.disc(MIST, x, 0.663, z + 0.205, 0.019, 0.02, "ceramic")
    rabbit.drum(trim, x, 0.773, z, 0.163, 0.051, "steel")
    rabbit.drum(BRASS, x, 0.789, z, 0.152, 0.04, "bronze")
    rabbit.ball(IVORY, (x, 0.902, z), 0.172, "ceramic")
    rabbit.ball(CUT, (x, 0.902, z), 0.132, "cut")
    rabbit.disc(SKY, x, 0.887, z + 0.104, 0.137, 0.109, "steel")
    rabbit.disc(INK, x, 0.888, z + 0.151, 0.115, 0.056, "rubber")
    rabbit.disc(PEACH, x, 0.855, z + 0.182, 0.018, 0.022, "ceramic")
    for s in (-1, 1):
        rabbit.bar(
            MIST, (x + s * 0.047, 0.888, z + 0.184), (x + s * 0.047, 0.935, z + 0.184), 0.015, "ceramic"
        )
        rabbit.rod(BRASS, (x + s * 0.147, 0.9, z), (x + s * 0.194, 0.9, z), 0.072, "bronze")
        rabbit.rod(trim, (x + s * 0.191, 0.9, z), (x + s * 0.215, 0.9, z), 0.046, "steel")
        u = x + s * 0.091
        rabbit.disc(trim, u, 1.091, z + 0.055, 0.057, 0.118, "steel")
        rabbit.disc(CHROME, u, 1.091, z + 0.155, 0.014, 0.132, "steel")
        rabbit.disc(BRASS, u, 1.091, z + 0.216, 0.036, 0.034, "bronze")
        ear = Part(
            parts,
            "ear_l" if s < 0 else "ear_r",
            (u, 1.091, z + 0.159),
            ("swing", "z", s * 78),
            window=(0.39 if s < 0 else 0.525, 0.76 if s < 0 else 0.92),
        )
        ear.disc(WHITE, u, 1.091, z + 0.159, 0.045, 0.059, "ceramic")
        ear.bar(
            WHITE, (u + s * 0.034, 1.091, z + 0.159), (u + s * 0.162, 1.091, z + 0.159), 0.032, "ceramic"
        )
        ear.bar(
            PEACH, (u + s * 0.069, 1.091, z + 0.181), (u + s * 0.156, 1.091, z + 0.181), 0.018, "copper"
        )
        ear.disc(CUT, u, 1.091, z + 0.159, 0.026, 0.097, "cut")
    return check(
        dict(
            schema=SCHEMA,
            name=name + " Nightwatch",
            story="Pan and tilt the open brass telescope. Centre each of the three stars once, in any order. When all three are logged, the bay doors slide apart and a survey satellite rises and unfolds its solar panels.",
            mode="index",
            cue="chime",
            rate=1.84,
            seat=[0, 0, 0],
            parts=parts,
            sight=dict(pan="alidade", tube="telescope", stars=marks),
        )
    )
