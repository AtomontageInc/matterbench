"""Fixed additional inputs for the fresh slots of the registration 03 study."""

import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "registration-voxel"
CAPTURE = HERE.parents[1] / "matterbench" / "vm_capture.py"
INPUTS = (
    HERE / "condition.py",
    HERE / "project.py",
    HERE / "launch.py",
    HERE / "library.py",
    CAPTURE,
    HERE / "DESIGN.md",
)
PROTOCOL = "653d110e4a30af263a8453c12560e26de016d72e01977545984a438ce8fc5d3a"
MANIFEST = "a44ea9408f88f41a33142b499913d20dc91082ad3ab32bf9908e770b486b50a3"
SLOTS = {
    "v02": "indexed-v1",
    "l02": "settled-v1",
    "e05": "indexed-v1",
    "l03": "indexed-v1",
    "v03": "settled-v1",
}
SETTLE = """Release movement after a turn, reset, change of camera or edit. Inspect both
nearby edges and distant rooflines. The guest tool waits at least two seconds after
input for images. The editor capture tool renders twice at the same pose with a
two-second pause. Allow more loading time for a guest if detail still looks coarse."""
LOOKUP = """Use project.skill with topic="index" to open the indexed Virtual Matter
guides. On the first request read topic="lua-authoring/05" before editing voxels.
Consult the other listed topics as needed. These are draft technical references.
Verify calls against your local SDK and running project. CLI examples describe the
underlying service. Use only the scoped project tools and this project's files."""


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def lock():
    return {
        "protocol_sha256": PROTOCOL,
        "inputs": {f.name: digest(f) for f in INPUTS},
        "library_sha256": MANIFEST,
        "comparisons": SLOTS,
    }


def verify():
    if digest(BASE / "protocol.json") != PROTOCOL or json.loads((HERE / "lock.json").read_text()) != lock():
        raise ValueError("The registered condition has changed")
    for name, h in json.loads((BASE / "protocol.json").read_text())["checksums"].items():
        if digest(BASE / name) != h:
            raise ValueError(f"Original registration file changed: {name}")
    return digest(HERE / "lock.json")


def assigned(slot, kind):
    if slot not in SLOTS or kind not in ("vm", "three"):
        raise ValueError("This project is outside the amendment")
    return kind == "vm" and SLOTS[slot] == "indexed-v1"
