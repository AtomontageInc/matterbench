"""Town transport. Reuse the Fort Yard pilot vehicles and their driver interfaces."""

from math import cos, sin, tau

from . import outpost
from .components import design
from .design import check
from .town_kit import (
    BARK,
    CHARCOAL,
    COPPER,
    IRON,
    IVORY,
    OAK,
    PINE,
    RED,
    Kit,
    Plan,
    color,
    tone,
)

STEEL = "899ba3"
TIRE = "20282e"


def livery(key, recipe, base, dark, tint, tags):
    c = color(tint) if tint is not None else base
    if tint is not None:
        paint = {base: c, dark: tone(c, -0.37)}
        for part in recipe["parts"]:
            for b in part["brushes"]:
                if b[1] != "cut":
                    b[2] = paint.get(b[2], b[2])
    return Plan(key, "vehicles", 1, check(recipe), dict(color=c), tags + ("drive", "vehicle", "ride"), {})


def jeep(*, tint=None):
    return livery(
        "jeep", outpost.trail_jeep(), "ee9d21", "a84721", tint, ("jeep", "car", "SUV", "4x4", "off road")
    )


def tank(*, tint=None):
    return livery(
        "tank",
        outpost.scout_tank(),
        "79934a",
        "3e5537",
        tint,
        ("scout", "tank", "tracks", "army", "turret"),
    )


def ride(k, foot, key, name, c, story, tags, rate):
    recipe = design(name, story, "ride", "horn", rate, k.parts, seat=(-0.23, 0.99, 0))
    return Plan(
        key,
        "vehicles",
        1,
        check(dict(recipe, footrests=foot)),
        dict(color=c),
        tags + ("drive", "vehicle", "ride"),
        {},
    )


def truck(*, tint=None):
    k = Kit()
    c = color(tint) if tint is not None else "c63f32"
    trim = tone(c, -0.35)
    p = k.part("body")
    # Independent ladder rails with cross braces and a prop shaft.
    for s in (-1, 1):
        p.block(IRON, -0.129, 0.257, s * 0.287, 2.911, 0.111, 0.072, "steel")
        p.block(c, -0.201, 0.33, s * 0.434, 1.116, 0.073, 0.193, "steel")
        p.block(CHARCOAL, -0.196, 0.39, s * 0.491, 1.031, 0.035, 0.13, "rubber")
        p.block(IRON, -1.147, 0.359, s * 0.305, 0.947, 0.05, 0.18, "steel")
        p.line(IRON, (-0.707, 0.367, s * 0.285), (-0.662, 0.711, s * 0.291), 0.045, "steel")
        p.block(STEEL, -1.371, 0.583, s * 0.266, 0.492, 0.107, 0.081, "steel")
        p.line(IRON, (-1.424, 0.347, s * 0.275), (-1.412, 0.63, s * 0.271), 0.052, "steel")
    for x in (-1.133, 0.994):
        p.disc(IRON, x, 0.33, 0, 0.065, 1.074)
        p.ball(STEEL, (x, 0.302, 0), 0.122)
        for s in (-1, 1):
            p.block(c, x, 0.692, s * 0.566, 0.878, 0.03, 0.461, "steel")
            p.block(trim, x, 0.673, s * 0.784, 0.857, 0.093, 0.041, "steel")
        p.block(IRON, x, 0.38, 0, 0.344, 0.053, 0.689, "steel")
    p.line(STEEL, (-1.192, 0.299, 0), (1.044, 0.299, 0), 0.061, "steel")
    p.block("384748", -0.075, 0.333, 0, 1.796, 0.052, 0.788, "steel")
    p.block("40444a", 0.09, 0.357, 0, 0.881, 0.034, 0.669, "rubber")
    foot = outpost.cockpit(p, k.parts, trim)
    outpost.motor(p, 0.881)
    p.block(STEEL, 0.893, 0.405, 0, 0.381, 0.097, 0.123, "aluminium")
    p.block(IRON, 0.563, 0.361, 0, 0.068, 0.603, 0.799, "steel")
    p.block(c, 0.958, 0.985, 0, 0.854, 0.044, 0.933, "steel")
    p.block(IVORY, 0.963, 1.015, 0, 0.837, 0.026, 0.153, "steel")
    p.block(trim, 1.309, 0.344, 0, 0.094, 0.711, 0.796, "steel")
    p.block(IRON, 1.36, 0.453, 0, 0.071, 0.502, 0.507, "steel")
    for j in range(7):
        p.block(STEEL, 1.401, 0.482 + j * 0.068, 0, 0.036, 0.027, 0.461, "chromium")
    p.block(IRON, 1.479, 0.293, 0, 0.102, 0.127, 1.36, "steel")
    p.block(STEEL, -1.588, 0.255, 0, 0.121, 0.133, 1.276, "steel")
    p.block(trim, -0.592, 0.353, 0, 0.044, 0.783, 1.052, "steel")
    p.block(IRON, -0.553, 0.846, 0, 0.081, 0.167, 0.381, "steel")
    for s in (-1, 1):
        p.block(c, 0.939, 0.712, s * 0.439, 0.827, 0.306, 0.05, "steel")
        p.block(IVORY, 0.937, 0.819, s * 0.465, 0.831, 0.096, 0.029, "steel")
        p.block(IRON, 1.328, 0.728, s * 0.381, 0.119, 0.201, 0.215, "steel")
        p.line("d1d5cd", (1.362, 0.84, s * 0.374), (1.416, 0.84, s * 0.374), 0.091, "chromium")
        p.line("fff3a2", (1.413, 0.84, s * 0.374), (1.435, 0.84, s * 0.374), 0.075, "ceramic")
        p.block(RED, -1.642, 0.317, s * 0.48, 0.049, 0.112, 0.187, "plastic")
        p.line(STEEL, (1.356, 0.339, s * 0.252), (1.456, 0.339, s * 0.253), 0.043, "steel")
        p.block(IRON, 0.541, 0.876, s * 0.453, 0.094, 0.871, 0.084, "steel")
        p.block(c, -0.594, 0.965, s * 0.474, 0.101, 0.81, 0.079, "steel")
        p.bar(IRON, (0.561, 1.371, s * 0.478), (0.586, 1.441, s * 0.647), 0.022, "steel")
        p.block(IRON, 0.586, 1.359, s * 0.671, 0.055, 0.186, 0.141, "steel")
        p.block("a3d8e1", 0.552, 1.376, s * 0.671, 0.023, 0.153, 0.127, "ceramic")
        for i in range(3):
            p.block(IRON, 0.719 + 0.066 * i, 0.831, s * 0.484, 0.034, 0.148, 0.029, "steel")
        # A visible ribbed cooling line under the hood.
        p.line(COPPER, (0.81, 0.76, s * 0.231), (1.279, 0.778, s * 0.283), 0.037, "copper")
    p.block(c, -0.589, 1.703, 0, 0.125, 0.106, 1.085, "steel")
    p.block(IVORY, 0.543, 1.677, 0, 0.183, 0.076, 1.037, "steel")
    p.block(IRON, 0.549, 1.108, 0, 0.051, 0.611, 0.041, "steel")
    # Open, double-skinned cargo body. It tilts around the rear trunnion.
    p.disc(STEEL, -1.527, 0.681, 0, 0.079, 0.704)
    p.block(IRON, -1.501, 0.387, 0, 0.062, 0.28, 0.479, "steel")
    tilt = k.part("tipper", (-1.527, 0.809, 0), ("pulse", "z", 35))
    tilt.block(trim, -1.161, 0.798, 0, 0.984, 0.033, 1.462, "steel")
    for j in range(7):
        tilt.block(tone(OAK, 0.084 * (j % 2)), -1.161, 0.828, (j - 3) * 0.196, 0.911, 0.032, 0.195)
    for s in (-1, 1):
        tilt.block(c, -1.147, 0.823, s * 0.71, 0.991, 0.448, 0.032, "steel")
        tilt.block(IVORY, -1.144, 1.144, s * 0.735, 0.975, 0.052, 0.027, "steel")
        tilt.block(IVORY, -1.144, 1.256, s * 0.71, 1.036, 0.051, 0.08, "steel")
        tilt.block(c, -1.161 + s * 0.454, 0.835, 0, 0.036, 0.451, 1.403, "steel")
        for j in range(4):
            tilt.block(trim, -1.556 + 0.269 * j, 0.844, s * 0.741, 0.061, 0.419, 0.042, "steel")
        tilt.block(IVORY, -1.621, 1.042, s * 0.512, 0.057, 0.154, 0.074, "steel")
    for x in (-1.133, 0.994):
        for s in (-1, 1):
            outpost.tire(k.parts, x, s, "f0ca82")
    return ride(
        k,
        foot,
        "truck",
        "Orchard Tipper",
        c,
        "Steer the work truck to the garden. Tap Horn to tip the empty bed. Look underneath for the prop shaft and section the hood for the motor.",
        ("truck", "tipper", "pickup", "dump truck", "work", "car", "farm"),
        5.8,
    )


def scooter(*, tint=None):
    k = Kit()
    c = color(tint) if tint is not None else "259995"
    trim = tone(c, -0.41)
    p = k.part("body")
    p.block(trim, -0.027, 0.276, 0, 0.986, 0.103, 0.293, "steel")
    p.block(c, -0.019, 0.356, 0, 0.777, 0.032, 0.483, "steel")
    foot = ["body"]
    for s in (-1, 1):
        p.block(TIRE, 0.157, 0.3855, s * 0.148, 0.251, 0.039, 0.135, "rubber")
        foot.append(len(p.ops))
        p.line(IRON, (-0.712, 0.285, s * 0.128), (-0.247, 0.326, s * 0.128), 0.038, "steel")
        p.line(STEEL, (-0.714, 0.283, s * 0.133), (-0.357, 0.659, s * 0.139), 0.027, "steel")
        p.line(IRON, (-0.645, 0.357, s * 0.131), (-0.402, 0.602, s * 0.131), 0.046, "steel")
        for j in range(6):
            a = -0.634 + 0.039 * j
            p.line(
                IVORY,
                (a, 0.366 + 0.039 * j, s * 0.131),
                (a + 0.017, 0.382 + 0.039 * j, s * 0.131),
                0.055,
                "steel",
            )
    p.bar(c, (-0.352, 0.426, 0), (-0.275, 0.751, 0), 0.141, "steel")
    p.bar(IRON, (-0.303, 0.449, 0), (-0.275, 0.771, 0), 0.115, "steel")
    for i in range(5):
        p.post("a8d7b4", -0.271, 0.413 + i * 0.056, 0, 0.094, 0.042, "plastic")
        p.post(COPPER, -0.271, 0.452 + i * 0.056, 0, 0.081, 0.017, "copper")
    p.block("402c25", -0.361, 0.786, 0, 0.452, 0.103, 0.339, "leather")
    p.block("bd6137", -0.357, 0.869, 0, 0.412, 0.054, 0.312, "leather")
    p.line(c, (0.286, 0.319, 0), (0.508, 0.747, 0), 0.085, "steel")
    p.post(trim, 0.511, 0.667, 0, 0.059, 0.168, "steel")
    for s in (-1, 1):
        p.line(IVORY, (-0.821, 0.637, s * 0.091), (-0.432, 0.636, s * 0.091), 0.034, "steel")
        p.line(c, (-0.384, 0.546, s * 0.094), (-0.567, 0.638, s * 0.091), 0.048, "steel")
    p.block(trim, -0.746, 0.639, 0, 0.411, 0.06, 0.346, "steel")
    # Lockable rear carrier, with hollow sides and a contrasting interior.
    p.block(c, -0.786, 0.685, 0, 0.344, 0.283, 0.389, "plastic")
    p.cut(-0.786, 0.728, 0, 0.277, 0.263, 0.333)
    p.block(IVORY, -0.786, 0.94, 0, 0.358, 0.046, 0.404, "plastic")
    p.block(IRON, -0.947, 0.865, 0, 0.063, 0.078, 0.073, "steel")
    p.block(RED, -0.966, 0.717, 0, 0.037, 0.089, 0.203, "plastic")
    p.disc("000000", -0.712, 0.275, 0, 0.293, 0.206, "cut")
    fork = k.part("front_fork", (0.758, 0.275, 0), ("steer", "y", 24))
    for s in (-1, 1):
        fork.line(STEEL, (0.758, 0.275, s * 0.134), (0.739, 0.694, s * 0.134), 0.033, "steel")
        fork.line(trim, (0.744, 0.611, s * 0.134), (0.64, 0.863, s * 0.05), 0.042, "steel")
        fork.line(IRON, (0.619, 0.993, s * 0.067), (0.368, 1.081, s * 0.182), 0.025, "steel")
        fork.line(BARK, (0.361, 1.082, s * 0.14), (0.361, 1.082, s * 0.279), 0.029, "leather")
        fork.line(IRON, (0.406, 1.055, s * 0.157), (0.438, 1.267, s * 0.324), 0.014, "steel")
        fork.line("a7cdd6", (0.425, 1.285, s * 0.326), (0.459, 1.285, s * 0.326), 0.062, "ceramic")
    fork.line(c, (0.694, 0.73, 0), (0.594, 1.007, 0), 0.066, "steel")
    fork.line(IRON, (0.606, 0.989, -0.124), (0.606, 0.989, 0.124), 0.047, "steel")
    fork.line(c, (0.646, 0.902, 0), (0.819, 0.902, 0), 0.121, "steel")
    fork.line(IVORY, (0.811, 0.902, 0), (0.846, 0.902, 0), 0.097, "ceramic")
    for x in (-0.712, 0.758):
        wheel = k.part("wheel_front" if x > 0 else "wheel_back", (x, 0.275, 0), ("roll", "z", 0.275))
        wheel.rim(TIRE, x, 0.275, 0, 0.275, 0.149, 0.061, "rubber")
        wheel.rim(IVORY, x, 0.275, 0, 0.229, 0.157, 0.029, "aluminium")
        wheel.disc(STEEL, x, 0.275, 0, 0.08, 0.189)
        wheel.disc(IRON, x, 0.275, 0, 0.043, 0.194)
        for j in range(12):
            a = j * tau / 12
            wheel.line(c, (x, 0.275, 0), (x + 0.213 * cos(a), 0.275 + 0.213 * sin(a), 0), 0.019, "steel")
    return ride(
        k,
        foot,
        "scooter",
        "Post Office Scooter",
        c,
        "Ride between the houses and steer with the front fork. Tap Horn at the gate. Slice through the saddle to see the battery stack above the footboard.",
        ("motorcycle", "motorbike", "bike", "scooter", "moped", "courier"),
        6.1,
    )


def skiff(*, tint=None):
    k = Kit()
    c = color(tint) if tint else "22656a"
    p = k.part("hull")
    p.block(BARK, 0, 0, 0, 3.319, 0.148, 0.154)
    p.block(OAK, -0.112, 0.079, 0, 3.139, 0.094, 0.92)
    for j in range(7):
        p.block(PINE, -0.122, 0.158, (j - 3) * 0.131, 3.041, 0.046, 0.128)
    p.block(OAK, -1.648, 0.107, 0, 0.097, 0.682, 1.016)
    p.block(IVORY, -1.678, 0.704, 0, 0.137, 0.106, 1.11)
    p.bar(BARK, (1.412, 0.104, 0), (2.028, 0.867, 0), 0.078, "wood")
    for s in (-1, 1):
        for j in range(6):
            z = s * (0.451 + 0.031 * j)
            y = 0.172 + 0.104 * j
            paint = IVORY if j in (0, 5) else tone(c, 0.05 * (j % 2))
            p.line(paint, (-1.691, y, 0.481 * s), (-1.068, y, z), 0.075)
            p.line(paint, (-1.099, y, z), (0.844, y, z), 0.075)
            p.line(paint, (0.824, y, z), (1.282 + 0.047 * j, y, z * 0.654), 0.079)
            p.line(paint, (1.248 + 0.047 * j, y, z * 0.693), (1.493 + 0.092 * j, y, 0), 0.075)
        for x in (-1.132, -0.613, 0.0, 0.613, 0.957):
            p.line(BARK, (x, 0.135, s * 0.358), (x, 0.739, s * 0.563), 0.048)
        p.line(IVORY, (-1.087, 0.731, 0.605 * s), (0.832, 0.731, 0.605 * s), 0.079)
        p.line(COPPER, (-0.13, 0.669, s * 0.603), (-0.13, 0.849, s * 0.603), 0.057, "bronze")
        # A pivot in the rowlock and a perpendicular lift give the blade
        # a two-axis recovery path. Both oars move together.
        name = "rowlock_l" if s < 0 else "rowlock_r"
        pin = (-0.13, 0.981, s * 0.603)
        swivel = k.part(name, pin, ("rock", "y", s * 26))
        swivel.post(IRON, -0.13, 0.873, s * 0.603, 0.067, 0.048, "steel")
        oar = k.part("port" if s < 0 else "starboard", pin, ("sweep", "x", -s * 15), parent=name)
        oar.bar(PINE, (-0.13, 1.119, s * 0.214), (-0.13, 0.626, s * 1.795), 0.042, "wood")
        oar.bar(BARK, (-0.13, 1.123, s * 0.194), (-0.13, 1.075, s * 0.365), 0.053, "leather")
        for j in range(7):
            oar.block(
                tone(c, j / 27),
                -0.13,
                0.577 - j * 0.03,
                s * (1.723 + j * 0.091),
                0.162 + 0.026 * min(j, 6 - j),
                0.079,
                0.115,
            )
        oar.block(IVORY, -0.13, 0.426, s * 2.186, 0.215, 0.081, 0.114)
    for x in (-1.016, 0.543):
        p.block(PINE, x, 0.557, 0, 0.347, 0.071, 1.134)
        for s in (-1, 1):
            p.block(OAK, x, 0.217, s * 0.489, 0.13, 0.348, 0.112)
    p.block(c, -1.403, 0.274, 0, 0.413, 0.225, 0.613)
    p.block(IVORY, -1.403, 0.478, 0, 0.419, 0.072, 0.647)
    p.block(COPPER, -1.184, 0.394, 0, 0.052, 0.11, 0.136, "bronze")
    p.line(BARK, (1.333, 0.486, -0.274), (1.333, 0.486, 0.274), 0.069)
    p.post(IRON, 1.33, 0.429, 0, 0.066, 0.329, "steel")
    p.post(COPPER, 1.33, 0.689, 0, 0.116, 0.08, "copper")
    return k.finish(
        "skiff",
        "vehicles",
        "Reedbank Skiff",
        "Start both oars. Watch each blade sweep and lift for the return. The boat stays at its mooring. Look below the benches for ribs, floorboards and the keel.",
        dict(color=c),
        ("boat", "rowboat", "ship", "water", "river", "transport", "vehicle", "oars", "skiff"),
        scale=2,
        mode="toggle",
        rate=0.47,
        cue="bell",
    )
