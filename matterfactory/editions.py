"""Original, parametric workshop designs. No inference and no benchmark submissions."""

from math import cos, sin, tau
from .appliances import toaster
from .articulated import hare
from .carousel import carousel
from .beacon import beacon
from .postbox import postbox
from .bookcart import bookcart
from .tidal import tidal
from .nightwatch import nightwatch

from .components import INK, BLACK, IVORY, CHROME, BRASS, SEAT, RED, PALETTES, Part, design


def roadster(n, *, reach=0):
    palette, enamel, deep, accent = PALETTES[n % len(PALETTES)]
    style = n % 3
    r = round((0.344, 0.365, 0.32)[style] + 0.004 * ((n // 3) % 4), 3)
    rear = -0.603 - 0.023 * (n % 4)
    front = round(0.61 + 0.018 * (n % 5) + reach, 5)
    head = (front, 2 * r + 0.168, 0)
    low = (front - r - 0.083, 0.54, 0)
    deck = 2 * r + 0.081
    crank = (-0.095, 0.318, 0)
    saddle = (-0.242, 0.91, 0)
    parts = []
    spokes = 12 + 2 * (n % 5)
    for side, x in (("rear", rear), ("front", front)):
        wheel = Part(parts, side + "_wheel", (x, r, 0), ("roll", "z", r))
        wheel.rim(BLACK, x, r, 0, r, 0.059, 0.046, "rubber")
        wheel.rim(IVORY, x, r, 0, r - 0.021, 0.063, 0.022, "rubber")
        wheel.rim(CHROME, x, r, 0, r - 0.044, 0.037, 0.019, "steel")
        for i in range(spokes):
            a = tau * i / spokes
            wheel.rod(
                CHROME,
                (x + 0.015 * cos(a + 0.8), r + 0.015 * sin(a + 0.8), 0),
                (x + (r - 0.053) * cos(a), r + (r - 0.053) * sin(a), 0),
                0.0085,
                "steel",
            )
            if i in (0, spokes // 2):
                wheel.disc(accent, x + 0.22 * cos(a), r + 0.22 * sin(a), 0, 0.022, 0.035, "plastic")
        wheel.disc(CHROME, x, r, 0, 0.048, 0.08, "aluminium")
        wheel.disc(deep, x, r, 0, 0.038, 0.087)
        wheel.disc(BRASS, x, r, 0, 0.032, 0.089, "bronze")
        wheel.disc("000000", x, r, 0, 0.021, 0.132, "cut")

    body = Part(parts, "frame")
    # Twin stays straddle the tyre even where the rack takes the load.
    for s in (-1, 1):
        p = (rear, r, s * 0.073)
        body.bar(enamel, p, (rear + 0.28, r + 0.305, s * 0.072), 0.018)
        body.bar(enamel, (rear + 0.28, r + 0.305, s * 0.072), (-0.222, 0.809, s * 0.014), 0.018)
        body.bar(deep, p, (-0.095, 0.318, s * 0.051), 0.015)
        for dx in (-0.127, 0.131):
            body.bar(deep, p, (rear + dx, deck, s * 0.088), 0.013)
    body.disc(CHROME, rear, r, 0, 0.012, 0.203, "nickel")
    body.disc(deep, -0.095, 0.318, 0, 0.043, 0.125)
    body.bar(enamel, crank, low, 0.034)
    bend = (front - 0.27, 2 * r + 0.079, 0)
    body.bar(IVORY, low, bend, 0.034)
    body.bar(enamel, bend, (front, 2 * r + 0.128, 0), 0.032)
    body.bar(enamel, crank, (-0.222, 0.827, 0), 0.029)
    body.bar(CHROME, (-0.222, 0.81, 0), saddle, 0.021, "nickel")
    if style == 1:
        body.bar(enamel, (-0.17, 0.61, 0), bend, 0.022)
        body.bar(IVORY, (-0.194, 0.671, 0), (bend[0], bend[1] + 0.014, 0), 0.011)
    else:
        body.bar(enamel, (-0.215, 0.805, 0), head, 0.026)
        body.bar(IVORY, (-0.196, 0.776, 0), (front, head[1] - 0.023, 0), 0.011)
        body.bar(
            deep,
            (0.111, 0.805 + (head[1] - 0.805) * 0.42, 0),
            (0.211, 0.805 + (head[1] - 0.805) * 0.54, 0),
            0.03,
        )
    body.drum(enamel, front, 2 * r + 0.145, 0, 0.046, 0.09)
    for dy in (0.108, 0.19):
        body.drum(BRASS, front, 2 * r + dy, 0, 0.049, 0.017, "bronze")
    body.drum("000000", front, 2 * r + 0.14, 0, 0.031, 0.2, "cut")
    body.disc("000000", *crank, 0.024, 0.18, "cut")
    body.bar(SEAT, (-0.332, 0.938, 0), (-0.213, 0.938, 0), 0.053, "leather")
    body.bar("ad5733", (-0.337, 0.96, 0), (-0.14, 0.954, 0), 0.033, "leather")
    body.box(SEAT, (-0.298, 0.944, 0), (0.145, 0.055, 0.161), "leather")
    body.disc(INK, -0.29, 0.892, 0, 0.023, 0.146, "steel")
    for s in (-1, 1):
        body.bar(INK, (-0.34, 0.916, s * 0.055), (-0.228, 0.873, s * 0.02), 0.012, "steel")
    # The outer drive belt wraps around a separate, turning crank.
    body.disc(INK, rear, r, 0.09, 0.052, 0.022)

    def belt(a):
        return (-0.095 + 0.115 * cos(a), 0.318 + 0.115 * sin(a), 0.09)

    for s in (-1, 1):
        body.bar(INK, (rear, r + s * 0.048, 0.09), belt(s * tau / 4), 0.009, "rubber")
    for j in range(12):
        body.bar(INK, belt(tau * (j - 6) / 24), belt(tau * (j - 5) / 24), 0.009, "rubber")
    body.box(deep, (rear, deck, 0), (0.355, 0.034, 0.211))
    body.box(RED, (rear - 0.186, deck - 0.012, 0), (0.045, 0.054, 0.088), "plastic")
    if style != 2:
        for i in range(5):
            body.box("b96d39", (rear - 0.14 + i * 0.07, deck + 0.022, 0), (0.061, 0.026, 0.239), "wood")
    if style == 1:
        for s in (-1, 1):
            body.box(SEAT, (rear, deck - 0.104, s * 0.155), (0.272, 0.265, 0.111), "leather")
            body.box("000000", (rear, deck - 0.063, s * 0.155), (0.222, 0.294, 0.065), "cut")
            for j in range(3):
                body.box(
                    (IVORY, "83c2ba", "ebb571")[j],
                    (rear - 0.067 + j * 0.067, deck - 0.111, s * 0.154),
                    (0.054, 0.211, 0.047),
                    "fabric",
                )
            body.box("c47942", (rear, deck + 0.018, s * 0.167), (0.281, 0.037, 0.13), "leather")
            body.box("c47942", (rear, deck - 0.023, s * 0.214), (0.284, 0.096, 0.033), "leather")
            body.box(BRASS, (rear, deck - 0.065, s * 0.231), (0.044, 0.055, 0.022), "bronze")
    elif style == 2:
        body.box("bb713f", (rear, deck + 0.028, 0), (0.34, 0.053, 0.29), "wood")
        for h in range(3):
            for s in (-1, 1):
                body.box("e1a15e", (rear, deck + 0.082 + h * 0.06, s * 0.14), (0.35, 0.051, 0.023), "wood")
                body.box(
                    "96552f", (rear + s * 0.16, deck + 0.082 + h * 0.06, 0), (0.025, 0.051, 0.279), "wood"
                )
        for s in (-1, 1):
            for t in (-1, 1):
                body.box(BRASS, (rear + s * 0.16, deck + 0.125, t * 0.131), (0.036, 0.235, 0.034), "bronze")
        for j in range(3):
            body.drum(
                ("934224", "247970", "b64332")[j],
                rear + j * 0.078 - 0.08,
                deck + 0.122,
                0,
                0.036,
                0.16,
                "ceramic",
            )
            body.drum(IVORY, rear + j * 0.078 - 0.08, deck + 0.217, 0, 0.022, 0.045, "wood")
    # The fork, crown, lamp, grips and front wheel turn about the same kingpin.
    bar = Part(parts, "handlebars", (front, r, 0), ("steer", "y", 24))
    bar.disc(CHROME, front, r, 0, 0.012, 0.191, "nickel")
    for s in (-1, 1):
        p = (front, r, s * 0.073)
        bar.disc(BRASS, front, r, s * 0.08, 0.029, 0.026, "bronze")
        bar.bar(enamel, p, (front, 2 * r + 0.048, s * 0.073), 0.02)
        bar.bar(CHROME, p, (front, r + 0.168, s * 0.073), 0.022, "nickel")
        bar.bar(INK, (front, 2 * r + 0.047, s * 0.074), (front, 2 * r + 0.047, 0), 0.02)
    bar.drum(CHROME, front, (2 * r + 0.043 + 1.04) / 2, 0, 0.019, 1.04 - 2 * r - 0.043, "nickel")
    bar.bar(deep, (front, 1.039, 0), (0.378, 1.039, 0), 0.022)
    for s in (-1, 1):
        bar.bar(CHROME, (0.378, 1.039, 0), (0.346, 1.076, s * 0.206), 0.018, "nickel")
        bar.bar(SEAT, (0.351, 1.076, s * 0.205), (0.234, 1.086, s * 0.227), 0.028, "leather")
        bar.bar(INK, (0.357, 1.065, s * 0.182), (0.321, 1.027, s * 0.253), 0.011)
    bar.drum(BRASS, 0.348, 1.098, 0.177, 0.04, 0.038, "bronze")
    bar.ball(BRASS, (0.348, 1.112, 0.177), 0.037, "bronze")
    bar.bar(INK, (front, 1.031, 0), (front + 0.088, 1.031, 0), 0.023)
    bar.rod(deep, (front + 0.031, 1.031, 0), (front + 0.14, 1.031, 0), 0.057)
    bar.rod("000000", (front + 0.068, 1.031, 0), (front + 0.156, 1.031, 0), 0.041, "cut")
    bar.ball("f6b84a", (front + 0.086, 1.031, 0), 0.023, "ceramic")
    bar.rod(IVORY, (front + 0.133, 1.031, 0), (front + 0.159, 1.031, 0), 0.046, "plastic")
    bar.bar(INK, (0.351, 1.071, -0.182), (front + 0.078, 0.947, -0.138), 0.011, "rubber")
    bar.bar(INK, (front + 0.078, 0.947, -0.138), (front, 2 * r + 0.049, -0.074), 0.011, "rubber")

    sprocket = Part(parts, "pedals", crank, ("crank", "z", 1))
    sprocket.rim(deep, *crank[:2], 0.09, 0.092, 0.026, 0.022)
    for i in range(6):
        a = tau * i / 6
        sprocket.bar(
            BRASS,
            (-0.095, 0.318, 0.09),
            (-0.095 + 0.079 * cos(a), 0.318 + 0.079 * sin(a), 0.09),
            0.012,
            "bronze",
        )
    sprocket.disc(CHROME, *crank, 0.014, 0.262, "nickel")
    for s in (-1, 1):
        x, y = -0.095 + s * 0.117, 0.318 + s * 0.106
        sprocket.bar(CHROME, (-0.095, 0.318, s * 0.128), (x, y, s * 0.128), 0.016, "steel")
        sprocket.box(INK, (x, y, s * 0.163), (0.084, 0.035, 0.086), "rubber")
        sprocket.box(accent, (x, y, s * 0.211), (0.056, 0.023, 0.019), "plastic")
    title = ("Post Road", "Pannier", "Porter")[style]
    return design(
        f"{palette} {title}",
        "Mount the saddle, take a tight lap and ring the brass bell. The crank and striped wheels turn with travel. Brake before stepping off.",
        "ride",
        "bell",
        5.2 + 0.22 * (n % 6),
        parts,
        (-0.23, 0.99, 0),
    )


def timebird(n):
    _, plume, indigo, crest = PALETTES[(n + 1) % 7]
    parts = []
    size = 0.146 + 0.008 * (n % 5)
    body = Part(parts, "housing")
    body.drum(INK, 0, 0.032, 0, 0.36, 0.064, "rubber")
    body.drum("774029", 0, 0.081, 0, 0.34, 0.071, "wood")
    body.drum(BRASS, 0, 0.124, 0, 0.305, 0.034, "bronze")
    body.drum(indigo, 0, 0.182, 0, 0.24, 0.093)
    body.drum("bc7430", 0, 0.227, 0, 0.205, 0.048, "bronze")
    body.drum(INK, 0, 0.413, 0, 0.117, 0.354)
    for i in range(10):
        a = tau * i / 10
        x, z = 0.125 * cos(a), 0.125 * sin(a)
        body.rod(BRASS, (x, 0.254, z), (x, 0.602, z), 0.017, "bronze")
    body.disc(indigo, 0, 0.431, 0.11, 0.182, 0.123)
    body.disc(BRASS, 0, 0.431, 0.181, 0.164, 0.035, "bronze")
    body.disc(IVORY, 0, 0.431, 0.204, 0.149, 0.023, "ceramic")
    for i in range(12):
        a = tau * i / 12
        body.bar(
            INK,
            (0.111 * cos(a), 0.431 + 0.111 * sin(a), 0.221),
            (0.132 * cos(a), 0.431 + 0.132 * sin(a), 0.221),
            0.01,
        )
    body.drum(BRASS, 0, 0.604, 0, 0.181, 0.05, "bronze")
    body.drum(indigo, 0, 0.646, 0, 0.211, 0.048)
    body.bar("874629", (-0.124, 0.704, -0.247), (0.106, 0.747, 0.232), 0.046, "wood")
    for side in (-1, 1):
        for i in range(3):
            z = side * (0.06 + i * 0.022)
            body.bar(BRASS, (-0.062, 0.762, z), (0.066, 0.739, z), 0.014, "bronze")
        body.bar(BRASS, (-0.047, 0.762, side * 0.084), (-0.084, 0.859, side * 0.084), 0.024, "bronze")
    body.bar(plume, (-0.228, 0.947, 0), (0.082, 1.012, 0), 0.159, "wood")
    body.bar(crest, (-0.186, 0.891, 0), (0.085, 0.954, 0), 0.131, "wood")
    body.ball(indigo, (0.146, 1.146, 0), size, "wood")
    body.ball(plume, (0.171, 1.167, 0), size - 0.018, "wood")
    body.bar(IVORY, (0.19, 1.025, 0), (0.244, 1.106, 0), 0.067, "ceramic")
    for side in (-1, 1):
        z = side * (size - 0.008)
        body.ball(IVORY, (0.212, 1.184, z), 0.046, "ceramic")
        body.ball(INK, (0.225, 1.189, z + side * 0.029), 0.031, "ceramic")
        body.ball("fcf6dc", (0.24, 1.2, z + side * 0.05), 0.012, "ceramic")
        body.bar(crest, (0.169, 1.135, z), (0.034, 1.094, z), 0.018, "wood")
    for i in range(3 + n % 3):
        body.bar(
            plume, (0.163 - i * 0.038, 1.257, 0), (0.049 - i * 0.054, 1.325 - i * 0.006, 0), 0.028, "wood"
        )
    body.bar("e88123", (0.265, 1.164, 0), (0.392, 1.16, 0), 0.036, "wood")
    body.bar(crest, (0.371, 1.161, 0), (0.495, 1.144, 0), 0.021, "wood")
    body.box("000000", (0.398, 1.074, 0), (0.24, 0.096, 0.083), "cut")
    for side in (-1, 1):
        body.bar("be7130", (0.24, 1.09, 0.06 * side), (0.318, 1.087, 0.06 * side), 0.019, "bronze")
    body.disc(CHROME, 0.318, 1.087, 0, 0.009, 0.165, "nickel")
    jaw = Part(parts, "beak", (0.318, 1.087, 0), ("wave", "z", 7))
    jaw.disc(BRASS, 0.318, 1.087, 0, 0.033, 0.047, "bronze")
    jaw.bar("ae4025", (0.32, 1.087, 0), (0.456, 1.083, 0), 0.017, "wood")
    jaw.disc("000000", 0.318, 1.087, 0, 0.017, 0.067, "cut")
    for side in (-1, 1):
        z0 = side * 0.236
        body.bar(indigo, (0.082, 1.05, side * 0.08), (0.082, 1.05, z0), 0.022, "wood")
        body.rod(CHROME, (-0.192, 1.05, z0), (0.106, 1.05, z0), 0.011, "nickel")
        wing = Part(
            parts,
            "near_wing" if side == 1 else "far_wing",
            (-0.075, 1.05, z0),
            ("wave", "x", -side * (23 + n % 5)),
        )
        wing.bar(indigo, (-0.15, 1.05, z0), (0.003, 1.05, z0), 0.044, "wood")
        for i in range(6 + n % 3):
            z = side * (0.258 + i * 0.043)
            wing.bar(
                crest if i == 0 else (plume if i % 2 else indigo),
                (-0.156 + i * 0.019, 1.048, z0),
                (-0.458 + i * 0.057, 0.933 + i * 0.032, z),
                0.036,
                "wood",
            )
            wing.bar(
                "81cfd4" if i % 2 else IVORY,
                (-0.403 + i * 0.057, 0.962 + i * 0.032, z),
                (-0.458 + i * 0.057, 0.933 + i * 0.032, z),
                0.022,
                "wood",
            )
        wing.rod("000000", (-0.216, 1.05, z0), (0.064, 1.05, z0), 0.022, "cut")
    body.box("000000", (-0.44, 0.947, 0), (0.296, 0.158, 0.17), "cut")
    for side in (-1, 1):
        body.bar(BRASS, (-0.37, 0.947, side * 0.107), (-0.255, 0.95, side * 0.107), 0.018, "bronze")
    body.disc(CHROME, -0.37, 0.947, 0, 0.012, 0.233, "nickel")
    tail = Part(parts, "tail", (-0.37, 0.947, 0), ("wave", "z", 15))
    tail.disc(BRASS, -0.37, 0.947, 0, 0.047, 0.124, "bronze")
    for j in range(-2, 3):
        tail.bar(
            indigo if j % 2 else plume,
            (-0.38, 0.95, j * 0.018),
            (-0.665 + 0.047 * abs(j), 0.863, j * 0.035),
            0.029,
            "wood",
        )
    tail.disc("000000", -0.37, 0.947, 0, 0.022, 0.17, "cut")
    # Open the back to show the bronze crown wheel turning with the pointer.
    body.disc(indigo, 0, 0.431, -0.016, 0.172, 0.177, "wood")
    body.disc("000000", 0, 0.431, -0.008, 0.134, 0.336, "cut")
    for angle in range(3):
        a = tau * angle / 3
        body.bar(indigo, (0, 0.431, -0.112), (0.168 * cos(a), 0.431 + 0.168 * sin(a), -0.061), 0.018)
    body.disc(BRASS, 0, 0.431, -0.116, 0.036, 0.048, "bronze")
    body.disc("000000", 0, 0.431, 0.031, 0.023, 0.383, "cut")
    hand = Part(parts, "hand", (0, 0.431, 0.247), ("spin", "z", -0.18))
    hand.disc(BRASS, 0, 0.431, 0.25, 0.029, 0.045, "bronze")
    hand.bar(RED, (0, 0.398, 0.25), (0.078, 0.514, 0.25), 0.013, "aluminium")
    hand.rim("c07732", 0, 0.431, 0.012, 0.096, 0.045, 0.02, "copper")
    hand.disc(CHROME, 0, 0.431, 0.053, 0.012, 0.397, "nickel")
    for j in range(16):
        a = tau * j / 16

        def pt(radius, angle=a):
            return (radius * cos(angle), 0.431 + radius * sin(angle), 0.012)

        hand.rod(BRASS, pt(0.085), pt(0.115), 0.012, "bronze")
        if j % 4 == 0:
            hand.bar(BRASS, pt(0), pt(0.087), 0.014, "bronze")
    return design(
        ("Tideglass", "Reed", "Sunrise", "Rookery")[n % 4] + " Kingfisher",
        "Switch on the escapement. Watch the wings, tail, beak and brass dial move together. Try the whistle and let the movement wind down.",
        "toggle",
        "chirp",
        1.14 + 0.09 * (n % 7),
        parts,
    )


def coffer(n):
    _, shell, dark, trim = PALETTES[(n + 4) % 7]
    parts = []
    w = 0.97 + 0.06 * (n % 4)
    h = 0.406 + 0.021 * (n % 3)
    depth = 0.31 + 0.025 * (n % 5)
    case = Part(parts, "case")
    case.box(dark, (0, 0.067, 0), (w, 0.085, depth * 2), "wood")
    case.box("553725", (0, 0.123, 0), (w - 0.06, 0.049, depth * 2 - 0.059), "wood")
    for s in (-1, 1):
        x = s * (w / 2 - 0.022)
        case.box(shell, (x, h / 2 + 0.03, 0), (0.047, h - 0.046, depth * 2), "wood")
        case.box(shell, (0, h / 2 + 0.03, s * (depth - 0.021)), (w - 0.04, h - 0.046, 0.043), "wood")
        case.box(BRASS, (0, h - 0.006, s * (depth - 0.019)), (w, 0.033, 0.039), "bronze")
        for t in (-1, 1):
            z = t * (depth - 0.02)
            case.box(INK, (x, 0.034, z), (0.066, 0.068, 0.07), "rubber")
            case.box(BRASS, (x, h / 2 + 0.013, z), (0.055, h - 0.029, 0.059), "bronze")
            case.box("a65a25", (x, 0.09, z), (0.097, 0.107, 0.099), "leather")
            case.box(
                "924323",
                (s * w * 0.302, h * 0.535, t * (depth + 0.009)),
                (0.064, h - 0.021, 0.028),
                "leather",
            )
        case.box(BRASS, (s * w * 0.302, h - 0.047, depth + 0.019), (0.092, 0.112, 0.037), "bronze")
        case.box(INK, (s * w * 0.302, h - 0.045, depth + 0.045), (0.053, 0.046, 0.023))
        case.disc(BRASS, s * w * 0.302, h - 0.044, depth + 0.061, 0.012, 0.02, "bronze")
        case.bar(
            "744632", (0.166 * s, 0.27, depth - 0.006), (0.166 * s, 0.27, depth + 0.097), 0.021, "leather"
        )
    case.bar("673522", (-0.166, 0.27, depth + 0.097), (0.166, 0.27, depth + 0.097), 0.029, "leather")
    case.box("aa5b27", (-0.09, (h * 0.9 + 0.115) / 2, 0), (0.042, h * 0.9 - 0.115, depth * 1.78), "wood")
    for i in range(4):
        x = -0.17 - 0.072 * i
        c = (IVORY, "e67d4a", "73b5ad", "cfe5db")[i]
        case.box(c, (x, 0.244, -0.044), (0.058, 0.213, depth * 1.01), "fabric")
        case.box(IVORY, (x, 0.348, -0.052), (0.043, 0.017, depth * 0.94), "fabric")
    case.drum("74462b", 0.177, 0.212, 0, 0.17, 0.138, "wood")
    case.drum(BRASS, 0.177, 0.284, 0, 0.137, 0.035, "bronze")
    case.drum(IVORY, 0.177, 0.302, 0, 0.124, 0.021, "ceramic")
    case.drum(INK, 0.177, 0.317, 0, 0.02, 0.022)
    for i in range(8):
        a = tau * i / 8
        case.rod(
            INK,
            (0.177 + 0.087 * cos(a), 0.313, 0.087 * sin(a)),
            (0.177 + 0.112 * cos(a), 0.313, 0.112 * sin(a)),
            0.009,
        )
    needle = Part(parts, "needle", (0.177, 0.346, 0), ("swing", "y", 136))
    needle.bar(INK, (0.11, 0.345, 0), (0.173, 0.345, 0), 0.012)
    needle.bar(RED, (0.173, 0.345, 0), (0.26, 0.345, 0), 0.012)
    needle.drum(BRASS, 0.177, 0.35, 0, 0.023, 0.031, "bronze")
    # Pivot through a pair of pierced hinge barrels, behind the rear wall.
    axis = h + 0.035
    zpin = -depth - 0.064
    lid = Part(parts, "lid", (0, axis, zpin), ("swing", "x", -103))
    lid.box(dark, (0, h + 0.077, 0), (w, 0.108, depth * 2), "wood")
    lid.box("b78559", (0, h + 0.087, 0), (w - 0.073, 0.075, depth * 2 - 0.074), "wood")
    lid.box(shell, (0, h + 0.124, 0), (w - 0.038, 0.041, depth * 2 - 0.048), "leather")
    lid.box("277a74", (0, h + 0.024, 0), (w - 0.112, 0.025, depth * 2 - 0.112), "fabric")
    for s in (-1, 1):
        lid.box("914228", (s * w * 0.302, h + 0.147, 0), (0.061, 0.021, depth * 2), "leather")
        cx = s * w * 0.302
        lid.box(BRASS, (cx, h + 0.088, depth + 0.006), (0.063, 0.13, 0.032), "bronze")
        case.box(BRASS, (cx, h - 0.072, -depth - 0.038), (0.18, 0.087, 0.107), "bronze")
        for side in (-1, 1):
            case.box(BRASS, (cx + 0.082 * side, h - 0.013, zpin), (0.037, 0.103, 0.051), "bronze")
            case.rod(
                BRASS,
                (cx + 0.082 * side - 0.018, axis, zpin),
                (cx + 0.082 * side + 0.018, axis, zpin),
                0.026,
                "bronze",
            )
        case.rod(CHROME, (cx - 0.117, axis, zpin), (cx + 0.117, axis, zpin), 0.009, "nickel")
        lid.box(BRASS, (cx, h + 0.091, -depth - 0.032), (0.087, 0.07, 0.092), "bronze")
        lid.rod(BRASS, (cx - 0.049, axis, zpin), (cx + 0.049, axis, zpin), 0.039, "bronze")
        lid.rod("000000", (cx - 0.054, axis, zpin), (cx + 0.054, axis, zpin), 0.020, "cut")
    for i in range(5):
        lid.box(IVORY, (-0.255 + i * 0.074, h + 0.008, -0.052), (0.048, 0.024, 0.195), "fabric")
        lid.box(RED, (-0.255 + i * 0.074, h - 0.009, i % 2 * 0.05 - 0.09), (0.046, 0.016, 0.026))
    lid.drum(BRASS, 0.212, h + 0.005, 0, 0.105, 0.032, "bronze")
    lid.drum(trim, 0.212, h - 0.015, 0, 0.08, 0.024, "ceramic")
    return design(
        ("Compass", "Saltwind", "Northbound")[n % 3] + " Field Case",
        "Open the strapped lid to reveal a working compass, notebooks and map pockets. The needle swings around as the brass hinges open. Close it and try again.",
        "latch",
        "chime",
        1.38 + 0.08 * (n % 5),
        parts,
    )


def pump(n):
    _, shell, dark, trim = PALETTES[(n + 6) % 7]
    h = 0.681 + 0.032 * (n % 5)
    parts = []
    base = Part(parts, "reservoir")
    for s in (-1, 1):
        base.box(INK, (s * 0.226, 0.027, 0), (0.28, 0.054, 0.308), "rubber")
        base.box(dark, (s * 0.189, 0.069, 0), (0.369, 0.051, 0.244))
        for i in range(5):
            base.box(CHROME, (s * (0.12 + i * 0.048), 0.096, 0), (0.021, 0.017, 0.19), "steel")
        base.drum(BRASS, s * 0.306, 0.105, 0, 0.019, 0.02, "bronze")
    base.drum(INK, 0, 0.065, 0, 0.126, 0.118)
    base.drum(BRASS, 0, 0.143, 0, 0.114, 0.064, "bronze")
    base.drum(shell, 0, (h + 0.126) * 0.5, 0, 0.094, h - 0.126)
    for i in range(3):
        base.drum(trim, 0, 0.208 + 0.031 * i, 0, 0.099, 0.017)
    base.drum(dark, 0, h - 0.049, 0, 0.1, 0.077)
    base.drum(BRASS, 0, h + 0.016, 0, 0.112, 0.057, "bronze")
    base.drum(INK, 0, h + 0.061, 0, 0.076, 0.044, "rubber")
    # Working gauge with a marked red zone.
    y = h - 0.205
    base.disc(INK, 0, y, 0.098, 0.091, 0.108)
    base.disc(BRASS, 0, y, 0.183, 0.165, 0.09, "bronze")
    base.disc(IVORY, 0, y, 0.24, 0.14, 0.026, "ceramic")
    for i in range(13):
        a = tau * (0.611 - i * 0.06)
        base.bar(
            RED if i >= 10 else INK,
            (0.097 * cos(a), y + 0.097 * sin(a), 0.258),
            (0.123 * cos(a), y + 0.123 * sin(a), 0.258),
            0.009,
        )
    base.disc(INK, 0, y, 0.260, 0.016, 0.026)
    needle = Part(parts, "pointer", (0, y, 0.295), ("swing", "z", -219))
    needle.bar(RED, (0.024, y + 0.014, 0.295), (-0.084, y - 0.045, 0.295), 0.011, "aluminium")
    needle.disc(BRASS, 0, y, 0.295, 0.025, 0.031, "bronze")
    # A bent rubber hose, ferrules and a clip-down head.
    points = [
        (0.086, 0.145, 0),
        (0.194, 0.157, -0.03),
        (0.306, 0.23, -0.062),
        (0.389, 0.35, -0.054),
        (0.419, 0.474, -0.021),
        (0.39, 0.593, 0.018),
        (0.309, 0.649, 0.025),
        (0.23, 0.625, 0.04),
        (0.195, 0.553, 0.036),
    ]
    for i, (a, b) in enumerate(zip(points, points[1:])):
        base.bar(INK if i else BRASS, a, b, 0.027 if i else 0.035, "rubber" if i else "bronze")
    base.bar(CHROME, points[-1], (0.195, 0.467, 0.036), 0.032, "steel")
    base.bar(INK, (0.169, 0.467, 0.036), (0.244, 0.467, 0.036), 0.034)
    base.bar(BRASS, (0.227, 0.48, 0.036), (0.266, 0.53, 0.036), 0.014, "bronze")
    base.box(dark, (0.122, 0.49, 0.032), (0.088, 0.064, 0.043))
    # Bore the brass outlet, flexible hose and chuck all the way through.
    airpath = [(0, 0.162, 0), *points, (0.195, 0.467, 0.036), (0.289, 0.467, 0.036)]
    for a, b in zip(airpath, airpath[1:]):
        base.bar("000000", a, b, 0.012, "cut")
    base.drum("000000", 0, (h + 0.15) / 2, 0, 0.065, h - 0.15, "cut")
    base.drum("000000", 0, h + 0.037, 0, 0.044, 0.126, "cut")
    base.disc("000000", 0, y, 0.099, 0.012, 0.159, "cut")
    plunger = Part(parts, "plunger", (0, h, 0), ("slide", "y", -0.334))
    plunger.drum(CHROME, 0, h + 0.183, 0, 0.032, 0.55, "nickel")
    plunger.drum(BRASS, 0, h - 0.089, 0, 0.051, 0.056, "bronze")
    for p in (0.075, 0.106):
        plunger.drum(INK, 0, h - p, 0, 0.057, 0.017, "rubber")
    plunger.drum(RED, 0, h + 0.451, 0, 0.054, 0.05)
    plunger.bar(BRASS, (-0.29, h + 0.47, 0), (0.29, h + 0.47, 0), 0.035, "bronze")
    for s in (-1, 1):
        plunger.bar("874129", (s * 0.109, h + 0.47, 0), (s * 0.307, h + 0.47, 0), 0.049, "leather")
        for i in range(3):
            plunger.rod(
                dark,
                (s * (0.133 + i * 0.064), h + 0.47, 0),
                (s * (0.153 + i * 0.064), h + 0.47, 0),
                0.052,
                "rubber",
            )
        plunger.ball(trim, (s * 0.331, h + 0.47, 0), 0.034)
    return design(
        ("Rally", "Pit Lane", "Seabreeze", "High Pass")[n % 4] + " Floor Pump",
        "Hold the handle down to send the gauge needle through the red sector. Release to let the piston rise. Try the air bleed while the gauge is high.",
        "spring",
        "hiss",
        1.77 + 0.08 * (n % 7),
        parts,
    )


def fan(n):
    _, shell, dark, trim = PALETTES[(n + 1) % 7]
    parts = []
    y = 0.827 + 0.028 * (n % 5)
    radius = 0.514 + 0.014 * (n % 4)
    case = Part(parts, "housing")
    case.drum(INK, 0, 0.026, 0, 0.346, 0.052, "rubber")
    case.drum(dark, 0, 0.076, 0, 0.337, 0.064)
    case.drum(BRASS, 0, 0.118, 0, 0.297, 0.029, "bronze")
    case.drum(shell, 0, 0.163, 0, 0.239, 0.074)
    case.drum(dark, 0, 0.211, -0.074, 0.136, 0.062)
    case.rod(shell, (0, 0.211, -0.074), (0, y, -0.177), 0.081)
    for s in (-1, 1):
        case.bar(BRASS, (s * 0.061, 0.205, -0.089), (s * 0.061, y - 0.104, -0.172), 0.014, "bronze")
        case.bar(dark, (0, 0.244, -0.10), (s * 0.198, y - 0.144, -0.16), 0.026)
    case.disc(dark, 0, y, -0.208, 0.249, 0.308)
    case.disc(shell, 0, y, -0.338, 0.226, 0.083)
    case.disc(BRASS, 0, y, -0.397, 0.185, 0.049, "bronze")
    for i in range(10):
        a = i * tau / 10
        case.bar(
            INK,
            (0.06 * cos(a), y + 0.06 * sin(a), -0.417),
            (0.143 * cos(a), y + 0.143 * sin(a), -0.417),
            0.018,
        )
    # A thin concentric guard on both sides, with the rotor free inside.
    for s in (-1, 1):
        z = 0.045 + s * 0.121
        for i in range(3):
            case.rim(
                BRASS if i == 0 else dark,
                0,
                y,
                z,
                radius - i * 0.107,
                0.023,
                0.019,
                "bronze" if i == 0 else "steel",
            )
        for i in range(8):
            a = tau * i / 8
            x, v = cos(a), sin(a)
            case.bar(dark, (0, y, z + s * 0.038), (radius * x, y + radius * v, z), 0.0105)
            if s == 1:
                case.bar(
                    shell, (radius * x, y + radius * v, -0.076), (radius * x, y + radius * v, 0.166), 0.018
                )
    case.disc(dark, 0, y, 0.203, 0.096, 0.043)
    case.disc(BRASS, 0, y, 0.231, 0.073, 0.028, "bronze")
    case.disc(trim, 0, y, 0.246, 0.038, 0.02)
    # A vented motor case. Make all guard cuts before installing the front bearing.
    case.disc(BRASS, 0, y, -0.101, 0.086, 0.091, "bronze")
    case.disc("000000", 0, y, -0.214, 0.19, 0.207, "cut")
    for i in range(10):
        a = i * tau / 10
        x, v = cos(a), sin(a)
        case.disc("000000", 0.124 * x, y + 0.124 * v, -0.369, 0.019, 0.168, "cut")
        case.disc(INK, 0.162 * x, y + 0.162 * v, -0.215, 0.041, 0.197)
        for z in (-0.272, -0.211, -0.15):
            case.disc("c96b32", 0.16 * x, y + 0.16 * v, z, 0.044, 0.038, "copper")
    case.disc("000000", 0, y, -0.159, 0.042, 0.289, "cut")
    rotor = Part(parts, "rotor", (0, y, 0.045), ("spin", "z", -1))
    rotor.disc(CHROME, 0, y, -0.133, 0.029, 0.357, "nickel")
    rotor.disc(INK, 0, y, -0.213, 0.093, 0.162)
    for j in range(4):
        rotor.disc("9aaab0", 0, y, -0.282 + j * 0.045, 0.1, 0.022, "aluminium")
    for j in range(7):
        a = j * tau / 7
        rotor.disc("cc6d39", 0.089 * cos(a), y + 0.089 * sin(a), -0.212, 0.014, 0.15, "copper")
    count = 3 + n % 3
    for i in range(count):
        for j in range(6):
            a = tau * (i / count + 0.041 * j / 6)
            a2 = a + 0.13
            r0 = 0.091 + j * 0.047
            r1 = r0 + 0.083
            c = trim if j == 5 else shell
            rotor.bar(
                c,
                (r0 * cos(a), y + r0 * sin(a), 0.045),
                (r1 * cos(a2), y + r1 * sin(a2), 0.045),
                0.039 + 0.0065 * j,
                "aluminium",
            )
    rotor.disc(shell, 0, y, 0.046, 0.125, 0.129, "aluminium")
    rotor.disc(trim, 0, y, 0.107, 0.114, 0.032, "bronze")
    case.drum(BRASS, 0, 0.201, 0.166, 0.069, 0.034, "bronze")
    case.drum("000000", 0, 0.215, 0.166, 0.048, 0.125, "cut")
    switch = Part(parts, "button", (0, 0.215, 0.166), ("slide", "y", -0.035))
    switch.drum(RED, 0, 0.24, 0.166, 0.038, 0.064, "plastic")
    switch.drum(IVORY, 0, 0.274, 0.166, 0.018, 0.018, "plastic")
    return design(
        ("Trades", "Harbour", "Biscay", "Crosswind")[n % 4] + " Desk Fan",
        f"Start the {count}-blade rotor and listen as it spins up inside the twin brass guards. Switch it off and watch it coast to a stop.",
        "toggle",
        "clack",
        0.92 + 0.113 * (n % 7),
        parts,
    )


def orrery(n):
    _, shell, dark, trim = PALETTES[(n + 2) % 7]
    parts = []
    casing = Part(parts, "clockwork")
    for s in (-1, 1):
        for t in (-1, 1):
            casing.ball(SEAT, (s * 0.249, 0.059, t * 0.249), 0.059, "wood")
    casing.drum("844423", 0, 0.112, 0, 0.463, 0.088, "wood")
    casing.drum(BRASS, 0, 0.171, 0, 0.443, 0.042, "bronze")
    casing.drum(dark, 0, 0.211, 0, 0.431, 0.073)
    casing.drum(INK, 0, 0.257, 0, 0.374, 0.043)
    for i in range(24):
        a = i * tau / 24
        c = BRASS if i % 6 else trim
        casing.bar(c, (0.316 * cos(a), 0.281, 0.316 * sin(a)), (0.35 * cos(a), 0.281, 0.35 * sin(a)), 0.01)
    casing.drum(dark, 0, 0.307, 0, 0.188, 0.064)
    casing.drum(BRASS, 0, 0.352, 0, 0.169, 0.039, "bronze")
    casing.drum(INK, 0, 0.56, 0, 0.058, 0.413)
    casing.drum(BRASS, 0, 0.884, 0, 0.041, 0.354, "bronze")
    casing.ball("ffac34", (0, 0.939, 0), 0.174, "ceramic")
    casing.drum("ffd660", 0, 0.936, 0, 0.179, 0.048, "ceramic")
    casing.drum("f77a35", 0, 1.02, 0, 0.159, 0.023, "ceramic")
    casing.ball(IVORY, (0, 1.115, 0), 0.034, "ceramic")
    # A rotating spoked flywheel behind two windows in the plinth.
    casing.drum("000000", 0, 0.198, 0, 0.344, 0.089, "cut")
    for z in (-0.371, 0.371):
        casing.box("000000", (0, 0.197, z), (0.439, 0.087, 0.341), "cut")
    casing.drum(CHROME, 0, 0.194, 0, 0.038, 0.16, "nickel")
    dial = Part(parts, "flywheel", (0, 0.198, 0), ("spin", "y", -0.646))
    dial.drum("b6643e", 0, 0.198, 0, 0.293, 0.051, "copper")
    dial.drum("000000", 0, 0.198, 0, 0.256, 0.068, "cut")
    for i in range(24):
        a = i * tau / 24
        x, z = cos(a), sin(a)
        dial.rod(BRASS, (0.28 * x, 0.198, 0.28 * z), (0.314 * x, 0.198, 0.314 * z), 0.019, "bronze")
        if i % 4 == 0:
            dial.bar(BRASS, (0.073 * x, 0.198, 0.073 * z), (0.268 * x, 0.198, 0.268 * z), 0.019, "bronze")
    dial.drum(BRASS, 0, 0.198, 0, 0.086, 0.055, "bronze")
    dial.drum("000000", 0, 0.198, 0, 0.052, 0.095, "cut")
    for i, (r, h, speed, color, size) in enumerate(
        [
            (0.346, 0.968, 0.323, "d65436", 0.072),
            (0.554, 0.858, 0.216, shell, 0.102),
            (0.884, 0.721, 0.119, trim, 0.124),
        ]
    ):
        a = tau * (0.081 * i + 0.11 * (n % 9) + (0, 0.333, 0.666)[i])
        x, z = r * cos(a), r * sin(a)
        y = 0.683 - i * 0.123
        wheel = Part(parts, ("ember", "tide", "ringed")[i], (0, y, 0), ("spin", "y", speed))
        wheel.drum(BRASS, 0, y, 0, 0.106, 0.064, "bronze")
        wheel.rod(BRASS, (0, y, 0), (x, y, z), 0.019, "bronze")
        wheel.rod("855826", (x, y - 0.025, z), (x, h, z), 0.016, "bronze")
        wheel.drum(dark, x, y, z, 0.043, 0.059)
        wheel.ball(color, (x, h, z), size, "ceramic")
        if i == 1:
            for j in range(5):
                b = j * tau / 5
                wheel.ball(
                    "82d9aa",
                    (x + cos(b) * 0.075, h + 0.031 * sin(2 * b), z + sin(b) * 0.075),
                    0.043,
                    "ceramic",
                )
            wheel.drum(IVORY, x, h + 0.095, z, 0.044, 0.024, "ceramic")
        if i == 2:
            wheel.drum("ab6732", x, h, z, 0.129, 0.054, "ceramic")
            wheel.drum(IVORY, x, h - 0.035, z, 0.126, 0.021, "ceramic")
            wheel.drum(BRASS, x, h + 0.015, z, 0.205, 0.019, "bronze")
            wheel.drum("000000", x, h + 0.015, z, 0.165, 0.027, "cut")
            wheel.drum("ab6732", x, h + 0.015, z, 0.124, 0.031, "ceramic")
            for direction in (-1, 1):
                wheel.rod(
                    BRASS,
                    (x + direction * 0.109, h + 0.015, z),
                    (x + direction * 0.177, h + 0.015, z),
                    0.01,
                    "bronze",
                )
        wheel.bar(BRASS, (0, y, 0), (-x * 0.31, y, -z * 0.31), 0.019, "bronze")
        wheel.ball(dark, (-x * 0.31, y, -z * 0.31), 0.047)
        wheel.drum("000000", 0, y, 0, 0.073, 0.117, "cut")
    return design(
        ("Lantern", "Mariner", "Ephemeris", "Nocturne")[n % 4] + " Orrery",
        "Set three brass arms in motion. A striped sun stays fixed while a rock, a little ocean world and a ringed planet follow different orbits. Pause for a closer look.",
        "toggle",
        "chime",
        0.78 + 0.053 * (n % 6),
        parts,
    )


FAMILIES = {
    "roadster": roadster,
    "timebird": timebird,
    "coffer": coffer,
    "pump": pump,
    "fan": fan,
    "orrery": orrery,
    "toaster": toaster,
    "hare": hare,
    "carousel": carousel,
    "beacon": beacon,
    "postbox": postbox,
    "bookcart": bookcart,
    "tidal": tidal,
    "nightwatch": nightwatch,
}
