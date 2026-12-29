"""Town and fort encounters, using the existing server-side motion and scoring rules."""

from dataclasses import replace
from math import cos, sin, tau

from .design import check, need
from .people import TIN
from .town_kit import BARK, CHARCOAL, COPPER, GOLD, IRON, IVORY, OAK, PINE, RED, TEAL, Kit, color, tone


def company(*, tint=None, count=3):
    need(type(count) is int and 2 <= count <= 5, "Choose 2 to 5 guards")
    c = color(tint) if tint is not None else "146773"
    k = Kit()
    for i in range(count):
        x = (i - (count - 1) / 2) * 1.107
        skin = ("bd8058", "81472f", "e3a571", "a76947", "c98658")[i]
        p = k.part("sentry_" + str(i + 1), (x, 0, 0))
        for s in (-1, 1):
            u = x + s * 0.109
            p.block(BARK, u, 0, 0.038, 0.193, 0.152, 0.298, "leather")
            p.post(IRON, u, 0.112, 0, 0.087, 0.733, "fabric")
            p.post(TIN, u, 0.163, 0, 0.095, 0.242, "steel")
            p.post(COPPER, u, 0.404, 0, 0.109, 0.067, "bronze")
            p.block(IRON, u, 0.019, 0.157, 0.194, 0.069, 0.083, "rubber")
            p.bar(c, (x + s * 0.201, 1.151, 0), (x + s * 0.324, 0.926, 0.194), 0.101, "fabric")
            p.ball(TIN, (x + s * 0.222, 1.141, 0), 0.122, "steel")
            p.ball(skin, (x + s * 0.324, 0.942, 0.286), 0.083, "leather")
        p.block(c, x, 0.606, 0, 0.492, 0.629, 0.395, "fabric")
        p.block(TIN, x, 0.902, 0, 0.494, 0.258, 0.416, "steel")
        p.block(tone(c, -0.22), x, 0.379, -0.215, 0.549, 0.816, 0.094, "fabric")
        p.block(IRON, x, 0.785, 0, 0.514, 0.116, 0.42, "leather")
        p.block(GOLD, x, 0.798, 0.227, 0.111, 0.084, 0.051, "bronze")
        p.post(IRON, x, 1.212, 0, 0.148, 0.165)
        p.block(skin, x, 1.323, 0.012, 0.401, 0.381, 0.353, "fabric")
        p.block(CHARCOAL, x, 1.385, 0.191, 0.152, 0.04, 0.043, "fabric")
        p.post(IRON, x, 1.584, 0, 0.285, 0.108, "steel")
        p.post(TIN, x, 1.654, 0, 0.229, 0.114, "steel")
        p.post(TIN, x, 1.748, 0, 0.167, 0.063, "steel")
        p.post(GOLD, x, 1.8, 0, 0.085, 0.081, "bronze")
        p.bar(c if i != count // 2 else GOLD, (x, 1.862, 0), (x, 1.939, -0.194), 0.069, "fabric")
        for s in (-1, 1):
            p.block(IRON, x + s * 0.189, 1.346, 0, 0.064, 0.276, 0.281, "steel")
            p.block(IVORY, x + s * 0.093, 1.482, 0.196, 0.087, 0.079, 0.043, "ceramic")
            p.block(CHARCOAL, x + s * 0.086, 1.484, 0.224, 0.042, 0.076, 0.035, "ceramic")
        # A painted signal pole and pennant for each section of the gate.
        u = x + 0.345
        p.post(OAK, u, 0.011, 0.294, 0.037, 2.184)
        p.ball(GOLD, (u, 2.207, 0.294), 0.059, "bronze")
        p.block(c, u - 0.185, 1.998, 0.294, 0.377, 0.171, 0.044, "fabric")
        p.block(IVORY, u - 0.285, 1.996, 0.294, 0.058, 0.176, 0.051, "fabric")
        p.block(c, u - 0.384, 2.077, 0.294, 0.096, 0.092, 0.044, "fabric")
        offset = i * 0.11
        a = k.part(
            "shield_" + str(i + 1),
            (x - 0.209, 0.956, 0.459),
            ("slide", "y", 0.37),
            window=(offset, offset + 0.54),
        )
        u = x - 0.21
        a.block(OAK, u, 0.393, 0.481, 0.675, 0.843, 0.089)
        a.block(IRON, u, 0.445, 0.425, 0.653, 0.103, 0.069, "steel")
        a.block(IRON, u, 1.137, 0.425, 0.653, 0.066, 0.059, "steel")
        for j in range(7):
            a.block(
                tone(c, 0.061 * (j % 3)), u + 0.096 * (j - 3), 0.409, 0.549, 0.094, 0.788, 0.056, "wood"
            )
        for s in (-1, 1):
            a.block(GOLD, u + s * 0.331, 0.406, 0.509, 0.054, 0.807, 0.168, "bronze")
            a.block(GOLD, u, 0.787 + s * 0.413, 0.509, 0.712, 0.06, 0.168, "bronze")
            a.line(IVORY, (u, 0.879, 0.581), (u + s * 0.242, 0.694, 0.581), 0.044, "wood")
        a.disc(IRON, u, 0.824, 0.598, 0.147, 0.058)
        a.disc(GOLD, u, 0.824, 0.634, 0.112, 0.057, "bronze")
        a.ball(COPPER, (u, 0.823, 0.66), 0.063, "bronze")
        a.post(BARK, u - 0.114, 0.485, 0.41, 0.035, 0.683)
    return k.finish(
        "company",
        "strategy",
        "Gate Watch",
        f"Raise the shields from left to right across a line of {count} sentries. Lower them for inspection. The gold plume identifies the captain.",
        dict(count=count, color=c),
        ("army", "soldiers", "tactical", "formation", "units", "guards", "shield wall", "team"),
        scale=2,
        rate=0.66,
        cue="horn",
    )


def bridge_game():
    k = Kit()
    base = k.part("river_board")
    # Two bearing wells, four corner feet and a rimmed river channel.
    for s in (-1, 1):
        for a in (-1, 1):
            base.post(BARK, s * 0.902, 0.0, a * 0.495, 0.091, 0.613)
            base.post(GOLD, s * 0.902, 0.047, a * 0.495, 0.096, 0.061, "bronze")
        base.block(OAK, 0, 0.204, s * 0.498, 1.841, 0.092, 0.06)
        base.block(BARK, 0.902 * s, 0.207, 0, 0.055, 0.091, 1.04)
    base.block(OAK, 0, 0.569, 0, 2.125, 0.081, 1.224)
    base.block("367e4a", 0, 0.648, 0, 2.121, 0.072, 1.212, "vegetation")
    base.block("236a96", 0, 0.68, 0, 0.293, 0.059, 1.218, "ice")
    for j in range(5):
        base.block(PINE, 0, 0.728, (j - 2) * 0.059, 0.417, 0.057, 0.055)
    targets = []
    for s, c, n in [(-1, TEAL, "west"), (1, RED, "east")]:
        x = s * 0.581
        base.post("000000", x, 0.625, 0, 0.403, 0.148, "cut")
        base.post(IRON, x, 0.583, 0, 0.048, 0.095)
        for t in (-1, 1):
            base.block(BARK, s * 0.125, 0.694, t * 0.143, 0.047, 0.165, 0.053)
            base.post(GOLD, s * 0.166, 0.74, t * 0.061, 0.029, 0.105, "bronze")
        for j in range(3):
            u = x + s * (0.162 + j * 0.117)
            base.post(BARK, u, 0.682, -0.497, 0.023, 0.132)
            base.post("356547", u, 0.779, -0.497, 0.071, 0.089, "vegetation")
            base.post("4a804c", u, 0.845, -0.497, 0.054, 0.078, "vegetation")
        base.block(c, x, 0.71, -0.489, 0.174, 0.198, 0.176, "brick")
        base.block(IVORY, x, 0.907, -0.489, 0.209, 0.057, 0.207, "brick")
        base.block(IRON, x, 0.753, -0.401, 0.062, 0.105, 0.034)
        rot = k.part(n, (x, 0.673, 0), ("spin", "y", 1))
        rot.post("ab7845", x, 0.685, 0, 0.377, 0.077)
        rot.post("d7b674", x, 0.753, 0, 0.365, 0.039)
        rot.post(c, x, 0.784, 0, 0.174, 0.023, "fabric")
        rot.post(BARK, x, 0.785, 0, 0.021, 0.312)
        rot.block(c, x, 0.996, 0, 0.048, 0.115, 0.211, "fabric")
        for i in range(4):
            angle = tau * i / 4
            xx = x + 0.248 * sin(angle)
            z = s * 0.248 * cos(angle)
            rot.post(c, xx, 0.785, z, 0.087, 0.048)
            for a in (-1, 1):
                rot.post(BARK, xx + a * 0.03, 0.828, z, 0.022, 0.092)
            rot.block(c, xx, 0.897, z, 0.115, 0.134, 0.107, "fabric")
            rot.ball("dc9c68", (xx, 1.061, z), 0.067, "wood")
            rot.post(IRON, xx, 1.094, z, 0.084, 0.048, "steel")
            rot.post(TIN, xx, 1.12, z, 0.057, 0.049, "steel")
            rot.block(IRON, xx, 1.044, z + 0.049, 0.066, 0.029, 0.028)
            rot.disc(GOLD if i == 0 else IVORY, xx, 0.956, z + 0.071, 0.059, 0.034, "bronze")
        rot.ball(GOLD, (x, 1.194, s * 0.248), 0.061, "gold")
        targets.append([n, len(rot.ops), "x" if s < 0 else "-x"])
    plan = k.finish(
        "bridge-command",
        "strategy",
        "Bridge Command",
        "Tap Next to rotate both patrols. Stop with both gold helmets at the bridge, one on each bank. Watch the score, then reset for another round.",
        {},
        ("board game", "tabletop", "tactical", "army", "strategy", "battle", "soldiers", "puzzle", "teams"),
        mode="index",
        rate=1.36,
        cue="chime",
    )
    return replace(plan, recipe=check(dict(plan.recipe, alignment=dict(tolerance=14, marks=targets))))


def armory(*, tint=None):
    k = Kit()
    c = color(tint) if tint is not None else "3b598d"
    p = k.part("oak_case")
    # Open case, lined base, recessed steel corners. The working catch is separate.
    for s in (-1, 1):
        for t in (-1, 1):
            p.block(BARK, 0.726 * s, 0.00, 0.292 * t, 0.154, 0.167, 0.122)
            p.block(COPPER, 0.726 * s, 0.061, 0.292 * t, 0.159, 0.059, 0.127, "copper")
    p.block(OAK, 0, 0.115, 0, 1.739, 0.418, 0.756)
    p.cut(0, 0.176, 0, 1.615, 0.422, 0.647)
    p.block(tone(c, -0.3), 0, 0.168, 0, 1.628, 0.053, 0.661, "fabric")
    for s in (-1, 1):
        p.block(BARK, 0.836 * s, 0.142, 0, 0.068, 0.361, 0.768)
        p.block(IRON, 0, 0.163, 0.383 * s, 1.718, 0.042, 0.024)
        for t in (-1, 1):
            p.block(IRON, 0.664 * s, 0.11, 0.383 * t, 0.078, 0.426, 0.033, "steel")
            for y in (0.16, 0.365, 0.492):
                p.disc(COPPER, 0.664 * s, y, 0.402 * t, 0.016, 0.028, "copper")
        p.disc(IRON, 0.535 * s, 0.462, -0.386, 0.055, 0.039, "steel")
        p.block(IRON, 0.706 * s, 0.429, -0.374, 0.107, 0.099, 0.111, "steel")
    p.block(IRON, 0, 0.309, 0.39, 0.256, 0.218, 0.048, "steel")
    p.disc(GOLD, 0, 0.419, 0.429, 0.083, 0.061, "bronze")
    p.block(CHARCOAL, 0, 0.386, 0.455, 0.027, 0.067, 0.017, "steel")
    lock = k.part("catch", (0, 0.423, 0.498), ("swing", "z", 90), window=(0, 0.19))
    lock.block(COPPER, 0, 0.389, 0.483, 0.088, 0.251, 0.032, "copper")
    lock.disc(GOLD, 0, 0.425, 0.506, 0.053, 0.044, "bronze")
    lock.disc(CHARCOAL, 0, 0.425, 0.534, 0.019, 0.02, "steel")
    cap = k.part("lid", (0, 0.558, -0.397), ("swing", "x", -108), window=(0.204, 0.674))
    cap.block(OAK, 0, 0.552, 0, 1.739, 0.188, 0.77)
    cap.cut(0, 0.517, 0, 1.613, 0.157, 0.648)
    cap.block(c, 0, 0.634, 0, 1.615, 0.07, 0.655, "fabric")
    cap.block(tone(c, -0.34), 0, 0.728, 0, 1.746, 0.05, 0.787)
    for s in (-1, 1):
        cap.block(IRON, 0.664 * s, 0.548, 0, 0.078, 0.246, 0.798, "steel")
        cap.block(IRON, 0.664 * s, 0.539, 0, 0.083, 0.128, 0.369, "cut")
        cap.block(IRON, 0.664 * s, 0.738, 0, 0.071, 0.074, 0.806, "steel")
        for t in (-1, 1):
            cap.block(COPPER, 0.679 * s, 0.579, 0.38 * t, 0.141, 0.161, 0.053, "copper")
            cap.ball(GOLD, (0.666 * s, 0.696, 0.41 * t), 0.021, "bronze")
    cap.post(GOLD, 0, 0.758, 0, 0.21, 0.067, "bronze")
    cap.post(c, 0, 0.813, 0, 0.174, 0.031, "fabric")
    for i in range(6):
        a = i * tau / 6
        cap.line(IVORY, (0, 0.847, 0), (0.149 * cos(a), 0.847, 0.149 * sin(a)), 0.021, "fabric")
    cap.post(GOLD, 0, 0.845, 0, 0.054, 0.03, "bronze")
    # Captive platform rides on two guide pins. The pivots clear the lower rim.
    for s in (-1, 1):
        x = s * 0.511
        p.post(IRON, x, 0.183, 0.181, 0.021, 0.34)
        sleeve = k.part(
            "guide_l" if s < 0 else "guide_r", (x, 0.297, 0.181), ("slide", "y", 0.214), window=(0.658, 1)
        )
        sleeve.ring(COPPER, x, 0.237, 0.181, 0.058, 0.276, 0.025, "copper")
    sword = k.part("sword_tray", (0, 0.296, 0), ("slide", "y", 0.431), window=(0.658, 1))
    sword.block(BARK, 0, 0.237, 0, 1.552, 0.043, 0.561)
    sword.block(c, 0, 0.275, 0, 1.552, 0.028, 0.561, "fabric")
    for s in (-1, 1):
        sword.post("000000", s * 0.511, 0.214, 0.181, 0.069, 0.112, "cut")
        sword.block(tone(c, -0.319), s * 0.323, 0.301, 0, 0.11, 0.088, 0.221, "fabric")
    sword.line(BARK, (-0.654, 0.393, 0), (-0.32, 0.393, 0), 0.044, "leather")
    for i in range(5):
        a = -0.654 + 0.057 * i
        sword.line(GOLD, (a, 0.393, 0), (a + 0.022, 0.393, 0), 0.049, "bronze")
    sword.ball(GOLD, (-0.693, 0.393, 0), 0.068, "bronze")
    sword.block(TIN, 0.129, 0.367, 0, 0.909, 0.063, 0.149, "steel")
    sword.block("e9eef3", 0.136, 0.376, 0, 0.885, 0.046, 0.183, "aluminium")
    for i in range(6):
        sword.block("d2dee4", 0.602 + i * 0.024, 0.37, 0, 0.033, 0.062, 0.167 - 0.026 * i, "steel")
    sword.block(IRON, 0.184, 0.422, 0, 0.819, 0.021, 0.026, "steel")
    sword.disc(GOLD, -0.324, 0.395, 0, 0.062, 0.383, "bronze")
    sword.ball(c, (-0.324, 0.431, 0), 0.064, "ceramic")
    return k.finish(
        "armory",
        "equipment",
        "Quartermaster’s Chest",
        "Turn the catch, lift the lid and bring out the ceremonial sword on its lined tray. Close to stow it. The blade stays on its supports.",
        dict(color=c),
        ("weapon", "sword", "treasure", "chest", "equipment", "armoury", "armory", "loot", "gear"),
        rate=0.45,
        cue="clack",
    )


def target(*, tint=None):
    k = Kit()
    c = color(tint) if tint is not None else "ad392c"
    p = k.part("training_post")
    for s in (-1, 1):
        p.block(BARK, s * 0.328, 0, -0.116, 0.152, 0.108, 0.744)
        p.line(OAK, (s * 0.324, 0.055, 0.093), (s * 0.302, 1.431, -0.175), 0.057)
        p.line(BARK, (s * 0.326, 0.058, -0.428), (s * 0.309, 1.448, -0.142), 0.057)
        p.block(IRON, s * 0.322, 1.259, -0.149, 0.139, 0.086, 0.165, "steel")
    p.block(OAK, 0, 0.248, -0.297, 0.697, 0.116, 0.094)
    p.block(OAK, 0, 0.51, 0.045, 0.749, 0.092, 0.128)
    p.block(OAK, 0, 1.115, -0.137, 0.733, 0.196, 0.112)
    p.disc(IRON, 0, 1.209, -0.07, 0.116, 0.162, "steel")
    p.block(BARK, 0, 1.164, -0.138, 0.114, 0.711, 0.123)
    p.block(GOLD, 0, 1.858, -0.118, 0.218, 0.088, 0.174, "bronze")
    p.block(GOLD, 0, 1.809, 0.054, 0.074, 0.148, 0.348, "bronze")
    w = k.part("ring", (0, 1.212, 0.1), ("spin", "z", 1))
    w.disc("ae7944", 0, 1.212, 0.106, 0.542, 0.15, "wood")
    w.disc(BARK, 0, 1.212, 0.062, 0.49, 0.058, "wood")
    for j in range(20):
        a = j * tau / 20
        w.disc("d8b576", 0.494 * cos(a), 1.212 + 0.494 * sin(a), 0.137, 0.029, 0.105, "vegetation")
    for i, shade in enumerate((IVORY, CHARCOAL, "4788b7", c, GOLD)):
        w.disc(shade, 0, 1.212, 0.184 + i * 0.021, 0.449 - 0.087 * i, 0.051, "fabric")
    for i in (-1, 1):
        w.disc(IRON, 0, 1.212 + i * 0.495, 0.185, 0.032, 0.049, "steel")
    w.disc(GOLD, 0.483, 1.212, 0.192, 0.053, 0.039, "bronze")
    n = len(w.ops)
    frame = k.finish(
        "target",
        "equipment",
        "Training Yard Target",
        "Start the target. Stop it with the gold dot at the top below the brass sight. Allow for the wheel to coast. The dial scores each stop.",
        dict(color=c),
        ("archery", "target", "trainer", "weapon", "aim", "equipment", "puzzle", "practice"),
        mode="toggle",
        rate=0.217,
        cue="bell",
    )
    return replace(
        frame, recipe=check(dict(frame.recipe, alignment=dict(tolerance=18, marks=[["ring", n, "y"]])))
    )
