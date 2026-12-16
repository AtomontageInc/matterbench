"""Versioned assembly kit. All supplied objects expand to bounded, reviewable scene data."""

import json
import re
from .core import digest
from .edits import COLORS, MARKERS, SOLIDS, geometry
from .world import validate, vector
from . import PKG


def tool_digest(workflow):
    files = ("edits.py", "assembly.py", "world.py") if workflow == "assembly" else ("edits.py",)
    hashes = [digest((PKG / f).read_bytes()) for f in files]
    return digest(hashes) if len(hashes) > 1 else hashes[0]


def prefab(op, args):
    x, y, z, *rest = args
    if not vector([x, y, z]):
        raise ValueError("Invalid origin")
    parts = []

    def add(shape, dx, dy, dz, w, h, d, paint, role="decor"):
        if not isinstance(paint, str) or paint not in COLORS:
            raise ValueError("Unknown paint")
        parts.append([shape, x + dx, y + dy, z + dz, w, h, d, COLORS[paint], 0, 0, 0, role])

    if op == "bank":
        w, d, color = rest
        if not vector([w, d], 2) or min(w, d) <= 0:
            raise ValueError("Expected two positive dimensions")
        add("box", 0, -0.125, 0, w, 0.25, d, color, "floor")
        add("box", 0, -0.65, 0, w * 0.98, 1, d * 0.98, "slate")
        for i in (-1, 1):
            for j in (-1, 1):
                add("rock", i * w * 0.46, -0.44, j * d * 0.46, w * 0.17, 0.9, d * 0.2, "slate")
    elif op == "stairs":
        direction, count, rise, width, color = rest
        if type(count) is not int or not 1 <= count <= 24 or direction not in ("W", "A", "S", "D"):
            raise ValueError("Expected W, A, S or D and 1 to 24 treads")
        if not vector([rise, width], 2) or not 0 < abs(rise) <= 0.3 or width <= 0:
            raise ValueError("Expected a nonzero signed rise up to 0.30 and a positive width")
        dx, dz = {"W": (0, -1), "A": (-1, 0), "S": (0, 1), "D": (1, 0)}[direction]
        for i in range(1, count + 1):
            add(
                "box",
                i * dx * 0.5,
                i * rise - 0.125,
                i * dz * 0.5,
                0.5 if dx else width,
                0.25,
                0.5 if dz else width,
                color,
                "floor",
            )
    elif op == "cabin":
        (paint,) = rest
        add("box", 0, -0.12, 0, 2.8, 0.24, 2.8, "timber", "floor")
        add("box", 0, 1.05, -1.34, 2.8, 2.1, 0.12, paint, "wall")
        for s in (-1, 1):
            add("box", 1.34 * s, 1.05, 0, 0.12, 2.1, 2.8, paint, "wall")
            add("box", 0.96 * s, 1.05, 1.34, 0.88, 2.1, 0.12, paint, "wall")
            add("box", 1.31 * s, 1.05, 1.415, 0.12, 2.16, 0.09, "ivory")
            add("box", 0.55 * s, 0.93, 1.42, 0.09, 1.86, 0.08, "timber")
            add("box", 1.41 * s, 1.16, 0, 0.08, 0.79, 0.83, "ivory")
            add("box", 1.46 * s, 1.16, 0, 0.03, 0.64, 0.66, "teal")
            add("box", 1.48 * s, 1.16, 0, 0.03, 0.64, 0.055, "ivory")
        add("box", 0, 1.99, 1.36, 1.15, 0.22, 0.15, "timber", "wall")
        add("box", 0, 2.13, 0, 3.06, 0.12, 3.1, "timber")
        add("roof", 0, 2.66, 0, 3.22, 0.96, 3.3, "red" if paint != "red" else "slate")
        add("box", 0.74, 2.88, -0.75, 0.34, 1.15, 0.4, "slate")
        add("box", 0.74, 3.48, -0.75, 0.43, 0.13, 0.48, "ivory")
    elif op == "pine":
        (height,) = rest
        if not vector([height], 1) or height <= 0:
            raise ValueError("Expected a positive height")
        add("cylinder", 0, 0.22 * height, 0, 0.084 * height, 0.44 * height, 0.084 * height, "timber")
        for offset, width in ((0.46, 0.56), (0.62, 0.44), (0.78, 0.32)):
            add("cone", 0, offset * height, 0, width * height, 0.44 * height, width * height, "pine")
    elif op == "skiff":
        (paint,) = rest
        add("box", 0, 0.09, 0, 1.04, 0.24, 2.4, paint)
        add("box", 0, 0.23, 0, 0.83, 0.08, 2.11, "timber")
        for s in (-1, 1):
            add("box", 0.47 * s, 0.32, 0, 0.1, 0.26, 2.39, "ivory")
            add("box", 0, 0.34, 0.62 * s, 0.99, 0.1, 0.23, "sand")
        add("cylinder", 0, 1.1, -0.28, 0.074, 2.06, 0.074, "timber")
        add("box", 0.22, 1.98, -0.28, 0.45, 0.25, 0.06, paint)
    else:
        raise ValueError("Unknown assembly operation")
    return parts


def assemble(previous, text):
    """Apply a batch atomically. Keep compact source commands separate from expanded geometry."""
    commands = json.loads(text)
    if not isinstance(commands, list) or not 1 <= len(commands) <= 40:
        raise ValueError("Expected 1–40 assembly commands")
    source = list(previous or [])
    for cmd in commands:
        if not isinstance(cmd, list) or not cmd or not isinstance(cmd[0], str):
            raise ValueError("Malformed command")
        if cmd[0] == "remove":
            (index,) = cmd[1:]
            if type(index) is not int or not 0 <= index < len(source):
                raise ValueError("Missing source index")
            source.pop(index)
        else:
            source.append(cmd)
    if len(source) > 400:
        raise ValueError("More than 400 commands")
    w = {"parts": [], "spawn": [0, 0, 0], "features": []}
    for op, *args in source:
        if op == "spawn" and vector(args):
            w["spawn"] = args
        elif op == "palette":
            (w["palette"],) = args
        elif op == "interior" and vector(args, 6):
            w["views"] = {"interior": args}
        elif op == "goal":
            (goal,) = args
            if not isinstance(goal, str) or not re.fullmatch(r"[a-zA-Z0-9 .,!?'()-]{1,120}", goal):
                raise ValueError("Use 1–120 plain text characters")
            w["goal"] = goal
        elif op == "rail" and vector(args, 4):
            w["rail"] = args
            if "ride" not in w["features"]:
                w["features"].append("ride")
        elif op == "enable":
            (feature,) = args
            if feature not in ("cooperative", "night", "toggle"):
                raise ValueError("Unknown behavior")
            if feature not in w["features"]:
                w["features"].append(feature)
        elif op in SOLIDS or op in MARKERS or op in ("floor", "water", "beam"):
            w["parts"].append(geometry(op, args))
        else:
            w["parts"].extend(prefab(op, args))
    return source, validate(w)
