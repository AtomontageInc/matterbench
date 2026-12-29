"""Orthographic shop drawings from the same CSG as the Lua recipe. No engine claims."""

from math import ceil, floor, cos, sin, radians
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFilter

from .design import check, bounds, need


def voxels(d, density=76, *, visit=None):
    check(d)
    return raster(d["parts"], density, visit=visit)


def raster(parts, density, *, visit=None):
    """Draw validated parts or the built-in demonstration mannequin."""
    need(type(density) is int and 32 <= density <= 128, "Bad proof density")
    out = {}
    work = 0
    for part in parts:
        grid = {}
        for op in part["brushes"]:
            shape, m, c, *a = op
            ranges = [range(floor(low * density), ceil(high * density)) for low, high in bounds(op)]
            work += len(ranges[0]) * len(ranges[1]) * len(ranges[2])
            need(work < 5500000, "Drawing too expensive. Reduce the volume or brush count")
            ax, ay, az = a[:3]
            if shape in ("rod", "bar"):
                dx, dy, dz = a[3] - ax, a[4] - ay, a[5] - az
                ll = 1 / (dx * dx + dy * dy + dz * dz)
            rr = a[-1] ** 2
            color = tuple(bytes.fromhex(c))
            if visit is not None:
                color = (*color, m)
            for ix in ranges[0]:
                x = (ix + 0.5) / density - ax
                for iy in ranges[1]:
                    y = (iy + 0.5) / density - ay
                    for iz in ranges[2]:
                        z = (iz + 0.5) / density - az
                        if shape == "box":
                            if abs(x) * 2 > a[3] or abs(y) * 2 > a[4] or abs(z) * 2 > a[5]:
                                continue
                        elif shape == "ball":
                            if x * x + y * y + z * z > rr:
                                continue
                        else:
                            t = (x * dx + y * dy + z * dz) * ll
                            if shape == "rod" and not 0 <= t <= 1:
                                continue
                            t = min(1, max(0, t))
                            u, v, w = x - dx * t, y - dy * t, z - dz * t
                            if u * u + v * v + w * w > rr:
                                continue
                        if m == "cut":
                            grid.pop((ix, iy, iz), None)
                        else:
                            grid[ix, iy, iz] = color
            need(len(out) + len(grid) <= 520000, "Drawing exceeds the voxel budget")
        need(grid, "Empty drawing for " + part["id"])
        if visit is not None:
            visit(part, grid, out)
        out.update(grid)
    return out


@lru_cache(maxsize=16384)
def shade(color, f):
    return tuple(min(255, round(value * f / 100)) for value in color)


def view(cloud, az=27, el=17, size=(1000, 700), bg=(240, 237, 228)):
    """Painter's algorithm over exposed voxel faces. Preview only, no hidden substitution."""
    w, h = (s * 2 for s in size)
    a, e = radians(az), radians(el)
    ca, sa, ce, se = cos(a), sin(a), cos(e), sin(e)
    ux, uz = abs(ca), -abs(sa)
    vx, vy, vz = abs(sa) * se, -ce, abs(ca) * se
    sx, sz = (1 if sa >= 0 else -1), (1 if ca >= 0 else -1)
    if sx * sz < 0:
        ux, uz = -ux, -uz

    def proj(x, y, z):
        return x * ux + z * uz, x * vx + y * vy + z * vz

    data = {(x * sx, y, z * sz): c for (x, y, z), c in cloud.items()}
    uv = [proj(*p) for p in data]
    left, right = min(v[0] for v in uv), max(v[0] for v in uv)
    top, bottom = min(v[1] for v in uv), max(v[1] for v in uv)
    scale = min(w * 0.82 / (right - left + 2), h * 0.80 / (bottom - top + 2))
    ox = w * 0.5 - scale * (right + left) / 2
    oy = h * 0.48 - scale * (bottom + top) / 2

    def xy(x, y, z):
        u, v = proj(x, y, z)
        return (round(u * scale + ox), round(v * scale + oy))

    base = min(y for x, y, z in data)
    shadow = Image.new("L", (w, h))
    draw = ImageDraw.Draw(shadow)
    for x, y, z in data:
        if y - base > 24:
            continue
        u, v = xy(x + (y - base) * 0.35, base, z)
        r = scale * 0.9
        draw.ellipse((u - r, v - r, u + r, v + r), fill=max(10, 82 - 3 * (y - base)))
    img = Image.new("RGB", (w, h), bg)
    img.paste((58, 45, 36), (0, 0, w, h), shadow.filter(ImageFilter.GaussianBlur(radius=w * 0.008)))
    draw = ImageDraw.Draw(img)
    # order is a topological sort for each of the three visible directions
    for x, y, z in sorted(data, key=lambda p: p[0] + p[1] + p[2]):
        c = data[x, y, z]
        fx = (x + 1, y, z) not in data and abs(sa) > 0.01
        fy = (x, y + 1, z) not in data and se > 0.01
        fz = (x, y, z + 1) not in data and abs(ca) > 0.01
        if not (fx or fy or fz):
            continue
        s = xy(x + 0.5, y + 0.5, z + 0.5)
        left_vertex = xy(x - 0.5, y + 0.5, z + 0.5)
        b = xy(x + 0.5, y - 0.5, z + 0.5)
        r = xy(x + 0.5, y + 0.5, z - 0.5)
        amb = int((x - 1, y + 1, z + 1) in data) + int((x - 2, y + 2, z + 2) in data)
        if fx:
            draw.polygon([s, b, xy(x + 0.5, y - 0.5, z - 0.5), r], fill=shade(c, 67 - 5 * amb))
        if fz:
            draw.polygon([s, left_vertex, xy(x - 0.5, y - 0.5, z + 0.5), b], fill=shade(c, 96 - 12 * amb))
        if fy:
            draw.polygon([s, r, xy(x - 0.5, y + 0.5, z - 0.5), left_vertex], fill=shade(c, 117 - 9 * amb))
    return img.resize(size, Image.Resampling.LANCZOS)


def indexed_drawing(canvas):
    """Choose a palette for a new drawing without affecting the sampled stock."""
    from PIL import ImageChops, ImageStat

    # Reserve half the table for rare edges and small highlights. The other
    # half captures common swatches and antialiasing on broad areas.
    palette = canvas.quantize(colors=128, method=Image.Quantize.FASTOCTREE)
    fine = canvas.quantize(colors=128, method=Image.Quantize.MAXCOVERAGE)
    palette.putpalette(palette.getpalette()[:384] + fine.getpalette()[:384])
    indexed = canvas.quantize(palette=palette, dither=Image.Dither.NONE)
    table = indexed.getpalette()
    slot = 3 * indexed.getpixel((0, 0))
    table[slot : slot + 3] = canvas.getpixel((0, 0))
    indexed.putpalette(table)
    errors = ImageStat.Stat(ImageChops.difference(canvas, indexed.convert("RGB")))
    if max(errors.rms) > 2.25 or max(top for _, top in errors.extrema) > 32:
        return canvas
    return indexed


def save_drawing(image, path, indexed):
    (indexed_drawing(image) if indexed else image).save(path)


def proof(design, folder, *, indexed=False):
    cloud = voxels(design)
    save_drawing(view(cloud), folder / "proof.png", indexed)
    save_drawing(view(cloud, -37, 24, (720, 504)), folder / "reverse.png", indexed)
    return len(cloud)
