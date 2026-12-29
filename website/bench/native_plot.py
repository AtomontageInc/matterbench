"""Orthographic plots of the first native server scan. One mark per observed hit."""

from collections import defaultdict
from html import escape
from itertools import groupby
import math

from matterbench.virtual_matter import DEPTH


def relief(rows, title):
    """Match the sampling grid. Approximate a local slope only for the shading."""
    points = {
        (x, y): DEPTH.index(c) - 32 for y, row in enumerate(rows) for x, c in enumerate(row) if c != "."
    }

    def shade(x, y):
        if (x, y) not in points:
            return None
        here = points[x, y]

        def slope(dx, dy):
            num = den = 0
            for t in (-3, -2, -1, 1, 2, 3):
                z = points.get((x + t * dx, y + t * dy))
                if z is None or abs(z - here) > 7:
                    continue
                num += t * (z - here)
                den += t * t
            return num / den if den else 0

        u, v = slope(1, 0), slope(0, 1)
        light = (0.65 - 0.45 * u - 0.58 * v) / math.sqrt(1 + u * u + v * v)
        intensity = max(0, min(1, 0.17 + 0.79 * light - 0.004 * here))
        return round(intensity * 31)

    strokes = defaultdict(list)
    for y, row in enumerate(rows):
        x = 0
        for level, pixels in groupby(shade(x, y) for x in range(len(row))):
            run = len(list(pixels))
            if level is not None:
                strokes[level].append(f"M{x} {y}.5h{run}")
            x += run

    def colour(level):
        return "#" + "".join(
            f"{round(lo + (hi - lo) * level / 31):02x}" for lo, hi in ((36, 188), (64, 242), (74, 232))
        )

    lines = "".join(
        f'<path stroke="{colour(level)}" d="{"".join(parts)}"/>' for level, parts in sorted(strokes.items())
    )
    return f'<svg role="img" aria-label="{escape(title)}" width="146" height="138" viewBox="0 0 73 69" fill="none" shape-rendering="crispEdges">{lines}</svg>'
