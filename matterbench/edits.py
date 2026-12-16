"""A transactional, task-agnostic interface for small local models. No access to grades."""

import json
from copy import deepcopy
from .world import validate, vector

COLORS = dict(
    red="#c34a33",
    amber="#ffac32",
    pine="#196355",
    moss="#83a551",
    blue="#397fa9",
    teal="#26a89c",
    sand="#e5c27c",
    ivory="#f7edd1",
    slate="#64717b",
    timber="#956242",
    black="#263139",
)
# shape, offset above floor, full dimensions, color
MARKERS = {
    "lamp": ("orb", 0.3, (0.44, 0.44, 0.44), "amber"),
    "npc": ("box", 0.54, (0.52, 1.08, 0.52), "blue"),
    "pad": ("cylinder", 0.025, (1.3, 0.05, 1.3), "teal"),
    "gold": ("prism", 0.46, (0.43, 0.62, 0.43), "amber"),
    "hatch": ("box", 0.04, (0.85, 0.08, 0.85), "timber"),
}
SOLIDS = {
    "box": "box",
    "post": "cylinder",
    "wall": "box",
    "roof": "roof",
    "rock": "rock",
    "glass": "box",
    "train": "box",
}


def geometry(op, args):
    x, y, z, *other = args
    if not vector([x, y, z]):
        raise ValueError("Invalid position")
    role = op
    if op in ("floor", "water"):
        width, depth, color = other
        shape, size = "box", (width, 0.25, depth)
        y -= 0.125
    elif op in SOLIDS:
        width, height, depth, color = other
        shape, size = SOLIDS[op], (width, height, depth)
        y += height / 2
        if op not in ("wall", "glass", "train"):
            role = "decor"
    elif op == "beam":
        (length,) = other
        shape, size, color = "box", (length, 0.22, 0.35), "amber"
    elif op in MARKERS and not other:
        shape, offset, size, color = MARKERS[op]
        y += offset
    else:
        raise ValueError("Unknown geometry or arguments")
    if not isinstance(color, str) or color not in COLORS:
        raise ValueError("Unknown paint")
    return [shape, x, y, z, *size, COLORS[color], 0, 0, 0, role]


def apply_edits(previous, text):
    edits = json.loads(text)
    if not isinstance(edits, list) or not 1 <= len(edits) <= 12:
        raise ValueError("Expected 1–12 edit commands")
    world = (
        deepcopy(previous) if previous is not None else {"parts": [], "spawn": [0, 0, 0], "features": []}
    )
    features = world["features"]
    for entry in edits:
        if not isinstance(entry, list) or not entry or not isinstance(entry[0], str):
            raise ValueError("Expected a command array")
        op, *args = entry
        if op == "remove":
            (index,) = args
            if type(index) is not int or not 0 <= index < len(world["parts"]):
                raise ValueError("Cannot remove an absent part")
            world["parts"].pop(index)
        elif op == "spawn" and vector(args):
            world["spawn"] = args
        elif op == "rail" and vector(args, 4):
            world["rail"] = args
            if "ride" not in features:
                features.append("ride")
        elif op == "enable":
            (feature,) = args
            if feature not in ("night", "cooperative", "toggle"):
                raise ValueError("Unknown behavior")
            if feature not in features:
                features.append(feature)
        elif op == "palette":
            (world["palette"],) = args
        else:
            world["parts"].append(geometry(op, args))
    return validate(world)
