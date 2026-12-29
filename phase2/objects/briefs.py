"""Creative inputs for the separate one-object study. No evaluation code."""

import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
REGISTRATION = HERE.parent / "registration-voxel"
sys.path.insert(0, str(REGISTRATION))
BASE = runpy.run_path(str(REGISTRATION / "brief.py"))
TASKS = {
    "object": (
        "Harbor bollard",
        [
            """Make one polished harbor bollard. Put a round, dark steel foot 0.60 m in diameter on the ground, with four small silver bolts on top of it. Add a vertical yellow shaft of diameter 0.24 m, a single white reflective band around its middle and a wider dark round cap. The finished bollard should be 1.00 m tall. Keep it centered at the origin on a level promenade."""
        ],
    ),
    "iteration": (
        "Quayside bench",
        [
            """Build one handsome backless bench for a fishing pier. Its warm brown wooden seat must run 1.8 m along X and 0.5 m along Z, with the sitting surface 0.5 m above the ground. Use three separated planks along X, with open gaps between them. Place dark metal legs at all four corners. Center the seat over the origin. A person would face +Z.""",
            """Add a wooden backrest running along the rear edge, with the top 1.00 m above the ground. Support it at both ends. Retain the three separated seat planks, seat dimensions, four legs and materials.""",
            """Add a dark horizontal armrest along Z at each end of the bench, about 0.70 m above ground. Keep the existing backrest, supports, seat, gaps, legs and materials.""",
        ],
    ),
    "photo": (
        "Object from a photo",
        [
            """Recreate the single foreground object in the attached reference photo. Match its shape, proportions, surface colors, base and top detail. Place it upright at the origin on the supplied gray ground with the same orientation as the photo. The object should be 1.00 m tall. Recreate just this object. The renderer supplies the ground, sunlight and shadows."""
        ],
    ),
    "changes": (
        "Harbor gate edit",
        [
            """Modify the supplied harbor gate. Move the two vertical steel posts outward to x = -1.50 and +1.50 m. Extend the horizontal timber bar to 3.20 m so it reaches across both posts, without changing its height or thickness. Change the timber bar from yellow to red. Mount one amber warning sphere of radius 0.10 m on top of the bar at its center. Keep the post sizes, materials, ground contact and all other coordinates unchanged."""
        ],
    ),
}
EXAMPLE = [["foot", "box", "#38546b", 0, 0.06, 0, 0.30, 0.12, 0.30]]
GATE = [
    ["west", "box", "#38404a", -1, 0.5, 0, 0.14, 1, 0.14],
    ["east", "box", "#38404a", 1, 0.5, 0, 0.14, 1, 0.14],
    ["bar", "box", "#ffcb32", 0, 0.83, 0.13, 2.2, 0.18, 0.12],
]
FORMAT = """Deliver the complete editable Three.js construction as one JSON array of 1 to 64 part arrays. The scene loader creates colored MeshStandardMaterial meshes in metres. Use one of these part formats, with a unique short ASCII name for each part.
["name","box","#rrggbb",x,y,z,width,height,depth]
["name","cylinder","#rrggbb",x,y,z,topRadius,bottomRadius,height]
["name","sphere","#rrggbb",x,y,z,radius]
["name","ring","#rrggbb",x,y,z,majorRadius,tubeRadius]
Coordinates are part centers. Y is up. Ground y=0. Rings lie flat in XZ. Cylinders stand upright. All positions must be between -3 and 3, dimensions above 0 and at most 4. Hex colors are sRGB. Use only these solid primitives. The JSON array is the construction entry point. Submit no other text, markdown or script. Do not copy the photo onto a surface.

The shared player already supplies walk, drag-to-look, simultaneous touch, overview and reset, plus WASD, O and R on desktop. Keep the object clear of the starting camera at (0,1.35,3.8). There is no custom input or animation layer. This is a one-response project. The project runner will load your answer and perform a fresh geometry preview and phone tests after submission. Do not claim to have performed a test yourself."""


def assignments():
    for key in ("object", "photo", "changes", "iteration"):
        modes = (
            ("scaffold", "scaffold")
            if key == "changes"
            else (("scaffold", "coldstart") if key == "photo" else ("coldstart", "scaffold"))
        )
        for index, mode in enumerate(modes, 1):
            yield f"{key}-{index}", key, mode


def prompt(key, mode, turn, previous=None):
    brief = TASKS[key][1][turn - 1]
    chunks = [brief, BASE["MOBILE"], BASE["PHYSICAL"], BASE["THREE_PHYSICAL"], FORMAT]
    if turn > 1:
        if previous is None:
            raise ValueError("Missing prior source")
        chunks.append("Current construction to revise\n" + previous)
    elif mode == "scaffold":
        parts = GATE if key == "changes" else EXAMPLE
        chunks.append("Current construction to revise\n" + json.dumps(parts, separators=(",", ":")))
    return "\n\n".join(chunks) + "\n"
