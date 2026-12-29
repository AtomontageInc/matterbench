"""Optional demonstration scenery and articulated voxel rider. Excluded from the prefab."""

from .editions import Part, INK, CHROME, IVORY


def stage():
    parts = []
    pad = Part(parts, "yard")
    parts[-1]["scale"] = 10
    pad.box("e1dbce", (0, -0.013, 0), (2.62, 0.026, 2.62), "mortar")
    for r, c in (
        (1.205, "344958"),
        (1.151, "d28b44"),
        (1.126, "536672"),
        (0.87, "344958"),
        (0.834, "e1dbce"),
    ):
        pad.drum(c, 0, -0.009, 0, r, 0.022, "paint")
    for s in (-1, 1):
        for i in range(-4, 5):
            if i == 0:
                continue
            pad.box("bdb7aa", (i * 0.205, -0.01, s * 0.54), (0.023, 0.026, 0.087), "paint")
            pad.box("bdb7aa", (s * 0.54, -0.01, i * 0.205), (0.087, 0.026, 0.023), "paint")
        for t in (-1, 1):
            pad.box("da6536", (s * 0.723, 0.036, t * 0.741), (0.039, 0.108, 0.041), "paint")
            pad.box(IVORY, (s * 0.723, 0.064, t * 0.741), (0.046, 0.025, 0.048), "paint")
    body = Part(parts, "pilot")
    navy = "20354b"
    coat = "2496a0"
    skin = "c57c56"
    body.box(navy, (0, 0.055, 0), (0.222, 0.122, 0.30), "fabric")
    body.bar(navy, (0, 0, -0.078), (0, 0, 0.078), 0.073, "fabric")
    body.box(coat, (0, 0.273, 0), (0.231, 0.418, 0.34), "fabric")
    body.box("156073", (-0.121, 0.308, 0), (0.078, 0.291, 0.302), "fabric")
    body.box("f5a733", (-0.162, 0.317, 0), (0.078, 0.252, 0.263), "fabric")
    body.box(IVORY, (-0.206, 0.36, 0), (0.024, 0.043, 0.253), "fabric")
    body.box(IVORY, (0, 0.188, 0), (0.242, 0.044, 0.357), "fabric")
    body.drum(skin, 0, 0.531, 0, 0.083, 0.177, "paint")
    body.ball(skin, (0.013, 0.655, 0), 0.141, "paint")
    body.box(INK, (0.107, 0.674, 0), (0.099, 0.073, 0.261), "plastic")
    body.box("9fcede", (0.16, 0.684, 0), (0.02, 0.032, 0.168), "ceramic")
    body.ball("ed693b", (-0.024, 0.741, 0), 0.166, "plastic")
    body.box(IVORY, (0.008, 0.774, 0), (0.29, 0.089, 0.057), "plastic")
    body.box("db4c2b", (0.106, 0.729, 0), (0.195, 0.033, 0.265), "plastic")
    for side in ("l", "r"):
        thigh = Part(parts, "thigh" + side)
        thigh.bar(navy, (0, -0.023, 0), (0, -0.348, 0), 0.065, "fabric")
        shin = Part(parts, "shin" + side)
        shin.bar("314962", (0, 0, 0), (0, -0.323, 0), 0.049, "fabric")
        shin.drum(IVORY, 0, -0.323, 0, 0.050, 0.118, "fabric")
        boot = Part(parts, "boot" + side)
        boot.box(INK, (0.035, -0.028, 0), (0.217, 0.117, 0.099), "leather")
        boot.box(CHROME, (0.038, -0.078, 0), (0.224, 0.028, 0.102), "rubber")
        arm = Part(parts, "arm" + side)
        arm.bar(coat, (0, 0, 0), (0, -0.262, 0), 0.069, "fabric")
        arm.drum(IVORY, 0, -0.253, 0, 0.071, 0.036, "fabric")
        forearm = Part(parts, "forearm" + side)
        forearm.bar("156073", (0, 0, 0), (0, -0.257, 0), 0.042, "fabric")
        forearm.drum("d97529", 0, -0.247, 0, 0.043, 0.044, "leather")
        forearm.ball(INK, (0, -0.325, 0), 0.052, "leather")
    for p in parts:
        p["test"] = True
    return parts
