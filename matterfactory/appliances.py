"""Small machines with visible workings, made from the same brushes as their cutaways."""

from math import cos, sin

from .components import BRASS, CHROME, INK, IVORY, PALETTES, Part, design


def toaster(n):
    """Two slices ride a common fork through separate ceramic-lined heater cages."""
    label, red, shade, gold = PALETTES[n % len(PALETTES)]
    frame, dark, wire = "f1ead6", "243847", "f37b38"
    parts = []
    hood = Part(parts, "shell")
    for x in (-0.356, 0.356):
        for z in (-0.224, 0.224):
            hood.drum(INK, x, 0.027, z, 0.057, 0.054, "rubber")
            hood.drum(BRASS, x, 0.048, z, 0.058, 0.021, "bronze")
    # Two intersecting plates with radiused corners. Open underside of the crumb slot.
    for y, h, colour, material in ((0.068, 0.044, shade, "steel"), (0.556, 0.038, CHROME, "chromium")):
        hood.box(colour, (0, y, 0), (0.93, h, 0.47), material)
        hood.box(colour, (0, y, 0), (0.813, h, 0.587), material)
        for side in (-1, 1):
            for face in (-1, 1):
                hood.drum(colour, side * 0.406, y, 0.235 * face, 0.059, h, material)
    for side in (-1, 1):
        for face in (-1, 1):
            hood.drum(red, 0.406 * side, 0.313, 0.235 * face, 0.058, 0.474)
            hood.drum(gold, 0.406 * side, 0.512, 0.235 * face, 0.061, 0.024, "bronze")
        hood.box(red, (0, 0.314, 0.273 * side), (0.825, 0.473, 0.043))
        hood.box(gold, (0, 0.512, 0.295 * side), (0.835, 0.024, 0.021), "bronze")
        hood.box(red, (0.442 * side, 0.314, 0), (0.046, 0.473, 0.482))
        hood.box(gold, (0.462 * side, 0.512, 0), (0.02, 0.024, 0.487), "bronze")
        z = side * 0.128
        # The folded chrome lips are bored through into the real slots.
        hood.box(dark, (-0.033, 0.578, z), (0.698, 0.024, 0.202), "nickel")
        hood.box("000000", (-0.033, 0.567, z), (0.646, 0.109, 0.16), "cut")
        for i in (-1, 1):
            hood.rod(CHROME, (-0.36, 0.588, z + 0.089 * i), (0.29, 0.588, z + 0.089 * i), 0.011, "chromium")
    hood.box("000000", (0.453, 0.262, 0), (0.135, 0.297, 0.072), "cut")
    hood.box("000000", (-0.093, 0.326, 0.277), (0.541, 0.281, 0.12), "cut")
    hood.box("000000", (-0.08, 0.124, 0.274), (0.615, 0.07, 0.111), "cut")
    # Trims, insulated rails, two banks of heater coils and return leads.
    for i in (-1, 1):
        hood.box(frame, (-0.093 + i * 0.277, 0.326, 0.292), (0.026, 0.307, 0.029), "ceramic")
        hood.box(frame, (-0.093, 0.326 + i * 0.15, 0.292), (0.572, 0.024, 0.03), "ceramic")
        hood.box(dark, (0.464, 0.26, i * 0.045), (0.023, 0.314, 0.019), "rubber")
        hood.rod(CHROME, (0.39, 0.082, i * 0.097), (0.39, 0.548, i * 0.097), 0.016, "nickel")
    for i in range(7 + n % 3):
        x = -0.31 + i * 0.053
        hood.box(dark, (x, 0.236, -0.295), (0.027, 0.121, 0.023), "nickel")
        hood.box("000000", (x, 0.236, -0.28), (0.017, 0.102, 0.107), "cut")
    hood.box("c3ab85", (-0.07, 0.354, 0), (0.57, 0.403, 0.037), "ceramic")
    for side in (-1, 1):
        hood.box(frame, (-0.349, 0.353, 0.222 * side), (0.036, 0.405, 0.047), "ceramic")
        hood.box(frame, (0.149, 0.353, 0.222 * side), (0.036, 0.405, 0.047), "ceramic")
        hood.box(frame, (-0.376, 0.343, side * 0.13), (0.029, 0.428, 0.21), "ceramic")
        hood.box("bb4f28", (0.215, 0.38, 0.225 * side), (0.022, 0.352, 0.035), "copper")
        hood.box(frame, (0.209, 0.208, 0.226 * side), (0.172, 0.027, 0.039), "ceramic")
        for j in range(4):
            y = 0.206 + 0.069 * j
            # One continuous zigzag of copper between the two insulators.
            x0, x1 = (-0.35, 0.15) if j % 2 == 0 else (0.15, -0.35)
            hood.bar(wire, (x0, y, 0.226 * side), (x1, y + 0.062, 0.226 * side), 0.012, "copper")
            for x in (x0, x1):
                hood.disc(BRASS, x, y + (0 if x == x0 else 0.062), 0.245 * side, 0.021, 0.029, "bronze")
            hood.box(wire, (-0.076, y + 0.078, 0.021 * side), (0.504, 0.021, 0.02), "copper")
    # Unplugged flexible cord, crimped ferrule and solid two-pin plug.
    cord = [
        (-0.446, 0.15, -0.061),
        (-0.555, 0.148, -0.059),
        (-0.63, 0.045, -0.032),
        (-0.714, 0.022, 0.059),
        (-0.71, 0.022, 0.172),
        (-0.63, 0.022, 0.227),
        (-0.552, 0.026, 0.29),
    ]
    for a, b in zip(cord, cord[1:]):
        hood.bar(INK, a, b, 0.018, "rubber")
    hood.rod(CHROME, (-0.481, 0.15, -0.06), (-0.51, 0.15, -0.06), 0.033, "nickel")
    hood.box(shade, (-0.551, 0.037, 0.339), (0.127, 0.074, 0.112), "plastic")
    for i in (-1, 1):
        hood.box(BRASS, (-0.551 + i * 0.036, 0.037, 0.429), (0.021, 0.036, 0.088), "bronze")
    # The control scale is stationary. Only the pointer and knob rotate.
    x, y = 0.309, 0.33
    hood.disc(shade, x, y, 0.301, 0.104, 0.035)
    hood.disc(BRASS, x, y, 0.321, 0.094, 0.018, "bronze")
    for j in range(7):
        a = (j - 3) * 0.51
        hood.disc(IVORY, x + sin(a) * 0.116, y + cos(a) * 0.116, 0.306, 0.01, 0.027, "ceramic")
    hood.disc("642e22", x, 0.168, 0.298, 0.038, 0.026, "rubber")
    hood.disc("f99334", x, 0.168, 0.319, 0.025, 0.02, "ceramic")
    pointer = Part(parts, "timer", (x, y, 0.364), ("swing", "z", -(140 + 7 * (n % 5))))
    pointer.disc(INK, x, y, 0.367, 0.074, 0.051, "rubber")
    pointer.disc(frame, x, y, 0.394, 0.055, 0.022, "ceramic")
    pointer.bar(red, (x, y, 0.408), (x - 0.061, y + 0.02, 0.408), 0.012)
    pointer.disc(BRASS, x, y, 0.408, 0.017, 0.024, "bronze")
    # A sliding, shallow pan. The bread fork stops just above its rim.
    pan = Part(parts, "crumb_drawer", (-0.08, 0.12, 0.28), ("slide", "z", 0.127))
    pan.box("778a91", (-0.08, 0.11, 0.082), (0.529, 0.019, 0.43), "aluminium")
    for side in (-1, 1):
        pan.box(CHROME, (-0.08 + side * 0.258, 0.118, 0.082), (0.019, 0.024, 0.425), "aluminium")
    pan.box(shade, (-0.08, 0.124, 0.294), (0.57, 0.046, 0.026))
    pan.box(gold, (-0.08, 0.125, 0.32), (0.161, 0.03, 0.046), "bronze")
    for j in range(6):
        pan.ball("ae6126", (-0.22 + 0.055 * j, 0.121, 0.214 + 0.027 * sin(j * 4)), 0.009, "food")
    rack = Part(parts, "toast_carriage", (0.45, 0.37, 0), ("slide", "y", -0.215))
    rack.box(CHROME, (0.318, 0.375, 0), (0.042, 0.034, 0.298), "nickel")
    rack.box(CHROME, (0.455, 0.375, 0), (0.283, 0.039, 0.037), "nickel")
    rack.box(shade, (0.588, 0.375, 0), (0.115, 0.073, 0.174), "plastic")
    rack.box(red, (0.593, 0.411, 0), (0.114, 0.032, 0.17), "plastic")
    for z in (-0.041, 0, 0.041):
        rack.box(frame, (0.59, 0.43, z), (0.082, 0.017, 0.017), "ceramic")
    for side in (-1, 1):
        z = 0.128 * side
        rack.box(CHROME, (-0.003, 0.375, z), (0.646, 0.03, 0.086), "nickel")
        for x in (-0.246, -0.102, 0.043, 0.19):
            rack.box(dark, (x, 0.389, z), (0.042, 0.022, 0.106), "steel")
        # Bread has a dark crust, pale crumb and embedded seeds on both faces.
        crust, crumb = (("a74923", "ffdb8d"), ("823f20", "eda751"), ("743621", "de9152"))[
            (n + (side < 0)) % 3
        ]
        cx = -0.043
        top = 0.63 + 0.013 * (n % 3) + 0.008 * side
        for pad, colour, thick in ((0, crust, 0.101), (0.028, crumb, 0.108)):
            rack.box(
                colour, (cx, (0.39 + top) / 2, z), (0.453 - 2 * pad, top - 0.39 - 2 * pad, thick), "food"
            )
            for j in (-1, 0, 1):
                rack.disc(
                    colour, cx + j * 0.127, top + (0.019 if j == 0 else 0), z, 0.115 - pad, thick, "food"
                )
        for face in (-1, 1):
            for j in range(11 + n % 4):
                xx = cx - 0.154 + (j % 5) * 0.074 + 0.014 * cos(5 * j)
                yy = 0.46 + (j // 5) * 0.066 + 0.023 * sin(j * 7 + side)
                rack.disc(
                    "ca782e" if j % 3 else "fff1b7",
                    xx,
                    yy,
                    z + face * 0.05,
                    0.01 + 0.003 * (j % 3),
                    0.019,
                    "food",
                )
    return design(
        label + " Morning Bell",
        "Hold the lever to lower both slices between the heater wires. The timer turns and the crumb tray comes out. Release to lift the toast. Ring the bell whenever you like. This is a mechanical cutaway, with no heat.",
        "spring",
        "chime",
        1.77 + 0.09 * (n % 6),
        parts,
    )
