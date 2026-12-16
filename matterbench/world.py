"""Finite, data-only input for the controlled Three.js starter."""

import math
import re
from pathlib import Path
from . import PKG
from .core import read

SHAPES = {"box", "rock", "cylinder", "cone", "orb", "roof", "prism"}
ROLES = {"decor", "wall", "floor", "beam", "lamp", "gold", "pad", "train", "npc", "water", "glass", "hatch"}


def vector(v, n=3):
    return (
        isinstance(v, list)
        and len(v) == n
        and all(type(x) in (float, int) and math.isfinite(x) and abs(x) <= 150 for x in v)
    )


def validate(w):
    if isinstance(w, dict) and set(w) == {"rejected_edits"}:
        raise ValueError("Rejected edit batch. See edit_scene in the tool log.")
    if not isinstance(w, dict) or set(w) - {
        "parts",
        "spawn",
        "views",
        "features",
        "goal",
        "rail",
        "palette",
    }:
        raise ValueError("Expected a world with known fields")
    if not vector(w.get("spawn")):
        raise ValueError("spawn must be [x,y,z]")
    if not isinstance(w.get("parts"), list) or not 1 <= len(w["parts"]) <= 4000:
        raise ValueError("Provide 1–4000 parts")
    if sum(1 for p in w["parts"] if isinstance(p, list) and p and p[-1] == "beam") > 8:
        raise ValueError("Too many dynamic lights")
    for i, p in enumerate(w["parts"]):
        if not (
            isinstance(p, list)
            and len(p) == 12
            and isinstance(p[0], str)
            and p[0] in SHAPES
            and vector(p[1:7], 6)
            and min(p[4:7]) > 0
            and isinstance(p[7], str)
            and re.fullmatch("#[0-9a-fA-F]{6}", p[7])
            and vector(p[8:11])
            and isinstance(p[11], str)
            and p[11] in ROLES
        ):
            raise ValueError(
                f"Invalid part {i}. Expected [shape,x,y,z,width,height,depth,#rrggbb,yaw,pitch,roll,role]"
            )
        if p[-1] in ("wall", "floor", "water") and (p[0] != "box" or any(p[8:11])):
            raise ValueError(f"Use axis-aligned boxes for collisions (part {i})")
    views = w.get("views", {})
    if (
        not isinstance(views, dict)
        or set(views) - {"overview", "ground", "detail", "interior"}
        or not all(vector(v, 6) for v in views.values())
    ):
        raise ValueError("Invalid six-number camera pose")
    if not isinstance(w.get("features", []), list) or any(
        x not in ("toggle", "night", "cooperative", "ride") for x in w.get("features", [])
    ):
        raise ValueError("Unknown feature")
    if not isinstance(w.get("goal", ""), str) or len(w.get("goal", "")) > 260:
        raise ValueError("Expected a short goal")
    if "rail" in w and not vector(w["rail"], 4):
        raise ValueError("rail must be [startX,y,z,endX]")
    if w.get("palette", "day") not in ("day", "dusk", "tropical"):
        raise ValueError("Invalid palette")
    return w


def assets():
    root = Path("node_modules/three")
    if (
        not (root / "package.json").is_file()
        or read(root / "package.json")["version"] != read("package.json")["dependencies"]["three"]
    ):
        raise FileNotFoundError("Run npm ci --ignore-scripts in the checkout to install pinned Three.js.")
    files = {}
    for name in ("index.html", "link.js", "player.js", "scene.js", "viewer.css"):
        src = PKG / "viewer" / name
        if src.is_symlink():
            raise ValueError("Player assets must be regular files")
        files[name] = src.read_bytes()
    for name in ("three.module.js", "three.core.js"):
        files[name] = (root / "build" / name).read_bytes()
    files["THREE-LICENSE.txt"] = (root / "LICENSE").read_bytes()
    return files
