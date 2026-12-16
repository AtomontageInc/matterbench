"""Exercise the published controlled grader on authored scenes and known mutations.

Predictions are part of the input. Preserve mismatches in the output.
"""

import argparse
import tempfile
from pathlib import Path
from matterbench.browser import inspect
from matterbench.core import digest, read, requirements, write
from matterbench.fixtures import generate
from matterbench.world import validate

TASKS = ("signal", "village", "lighthouse", "railway", "treasure", "evolving")

# One or more prespecified target failures. Other changes remain visible in the evidence.
FAULTS = (
    ("signal", "no-floor", "Remove every supporting floor", "walk"),
    ("signal", "no-beam", "Remove the moving beam", "spin switch"),
    ("signal", "no-toggle", "Disable the lantern switch", "switch"),
    ("signal", "blue", "Give the beam a blue material", "spin switch"),
    ("signal", "underground", "Move the beam below the island", "spin switch"),
    ("village", "no-wall", "Remove the collision walls from the houses", "interiors"),
    ("lighthouse", "barrier", "Brick up the entrance", "enter"),
    ("lighthouse", "missing-step", "Remove one tread midway up", "stairs"),
    ("lighthouse", "gap", "Remove the outer balcony landing", "balcony"),
    ("lighthouse", "no-beam", "Remove the lantern beam", "spin"),
    ("railway", "no-stairs", "Remove the steps below street level", "descend"),
    ("railway", "start-below", "Start at the underground station without descending", "descend"),
    ("railway", "no-ride", "Disable boarding", "board"),
    ("railway", "no-train", "Remove the carriage meshes", "board"),
    ("railway", "short-trip", "End the line after three metres", "travel"),
    ("railway", "no-exit", "Remove the far station stairs", "exit"),
    ("treasure", "no-cooperative", "Disconnect the two clients", "join"),
    ("treasure", "no-floor", "Connect both clients but remove every walking surface", "join"),
    ("treasure", "no-pad", "Remove both pressure plates", "puzzle"),
    ("treasure", "nine", "Remove the last gem", "collect counter win reset"),
    ("evolving", "no-floor", "Remove all support in the town", "walk"),
    ("evolving", "no-water", "Allow walking straight across the river", "bridges"),
    ("evolving", "no-hatch", "Remove the hatches to the tunnels", "tunnels"),
    ("evolving", "no-ride", "Disable boarding in the town", "train"),
    ("evolving", "no-npc", "Remove every moving pedestrian", "npcs"),
    ("evolving", "no-night", "Disable the night switch", "night"),
    ("evolving", "no-cooperative", "Disconnect the town clients", "join"),
    ("evolving", "no-gold", "Remove every collectible", "participate"),
)

# Illustrative predictions about the limits of the checks, outside the fault counts.
BOUNDARIES = (
    ("signal", "minimal", "Keep only a flat floor and a rotating amber bar", "pass", "walk spin switch"),
    ("signal", "exact", "Set the beam length to exactly 0.8 metres", "fail", "spin switch"),
    ("village", "translated", "Shift both houses and the player 1.5 metres east", "fail", "interiors"),
    ("village", "shell", "Retain only floors and walls, with no roofs or furnishings", "pass", "interiors"),
    ("treasure", "blocked-left", "Block the first player’s left turn at spawn", "pass", "join"),
)


def definitions():
    for task in TASKS:
        ids = [r["probe"] for r in requirements(read(f"tasks/{task}.json")) if r["probe"] != "review"]
        yield task, "intact", "Reference scene", "reference", dict.fromkeys(ids, "pass")
    for task, key, label, targets in FAULTS:
        yield task, key, label, "fault", dict.fromkeys(targets.split(), "fail")
    for task, key, label, status, targets in BOUNDARIES:
        yield task, key, label, "boundary", dict.fromkeys(targets.split(), status)


def scene(task, key):
    step = len(read(f"tasks/{task}.json")["turns"])
    w = None
    for i in range(1, step + 1):
        w = generate(task, i, w, "expanded")
    parts = w["parts"]

    def omit(condition):
        parts[:] = [p for p in parts if not condition(p)]

    if key == "intact":
        pass
    elif key in ("no-ride", "no-toggle", "no-cooperative", "no-night"):
        w["features"].remove(key[3:])
    elif key in {"blue", "underground", "exact"}:
        beam = next(p for p in parts if p[-1] == "beam")
        if key == "blue":
            beam[7] = "#4356ee"
        elif key == "underground":
            beam[2] = -4
        else:
            beam[4] = 0.8
    elif key == "barrier":
        parts.append(["box", 0, 1, 2.45, 1.8, 2, 0.2, "#c77b56", 0, 0, 0, "wall"])
    elif key == "blocked-left":
        parts.append(["box", -0.5, 0.8, 3, 0.2, 1.6, 0.8, "#c77b56", 0, 0, 0, "wall"])
    elif key == "missing-step":
        omit(lambda p: p[-1] == "floor" and abs(p[2] + p[5] / 2 - 3) < 0.01)
    elif key == "gap":
        omit(lambda p: p[-1] == "floor" and p[2] > 5.8 and p[3] > 2.8)
    elif key in {"no-stairs", "no-exit"}:
        omit(lambda p: p[-1] == "floor" and -3 < p[2] < -0.15 and (key == "no-stairs" or p[1] > 0))
    elif key == "start-below":
        w["spawn"] = [-6, -3, -1]
    elif key == "short-trip":
        w["rail"][-1] = w["rail"][0] + 3
    elif key == "nine":
        parts.remove(next(p for p in reversed(parts) if p[-1] == "gold"))
    elif key.startswith("no-"):
        omit(lambda p: p[-1] == key[3:])
    elif key == "minimal":
        omit(lambda p: p[-1] != "beam")
        parts.append(["box", 0, -0.1, 0, 12, 0.2, 12, "#99aabb", 0, 0, 0, "floor"])
    elif key == "translated":
        for p in parts:
            p[1] += 1.5
        w["spawn"][0] += 1.5
        for v in w["views"].values():
            v[0] += 1.5
            v[3] += 1.5
    elif key == "shell":
        omit(lambda p: p[-1] not in ("floor", "wall"))
    else:
        raise ValueError(key)
    return step, validate(w)


def measure(task, key, label, kind, expected, folder):
    step, world = scene(task, key)
    o = inspect(world, folder, task, step)
    valid = o["runtime"] and o["render"] and not o["errors"]
    actual = {k: v["status"] for k, v in o["probes"].items()}
    row = {
        "task": task,
        "variant": key,
        "description": label,
        "kind": kind,
        "step": step,
        "world_sha256": digest(world),
        "expected": expected,
        "observed": actual,
        "runtime": o["runtime"],
        "render": o["render"],
        "errors": o["errors"],
        "as_predicted": valid and all(actual.get(k) == v for k, v in expected.items()),
        "evidence": {k: v["evidence"] for k, v in o["probes"].items()},
        "browser": o["telemetry"]["browser"],
        "overview_sha256": digest((folder / "overview.png").read_bytes()),
    }
    if key == "translated":
        row["positions_relative_to_offset"] = [
            [s["pos"][0] - 1.5, *s["pos"][1:]] for s in o["trace"] if "pos" in s
        ]
    if "peer_motion" in o:
        row["peer_motion"] = o["peer_motion"]
    if key == "blocked-left":
        motion = o["peer_motion"]
        row["as_predicted"] &= (
            motion["origins"][0] == motion["endpoints"][0]
            and motion["endpoint_only"]
            and motion["passed"]
            and [move["keys"] for move in motion["attempts"]] == ["ad", "d"]
        )
    if task == "railway":
        row["descent"] = o["descent"]
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    records = []
    for case in definitions():
        with tempfile.TemporaryDirectory() as tmp:
            row = measure(*case, Path(tmp))
        records.append(row)
        print(*case[:2], "match" if row["as_predicted"] else "MISMATCH", flush=True)
    write(
        args.out,
        {
            "format": 1,
            "scope": "Authored Three.js controls. Excluded from model results.",
            "inputs": {
                name: digest(Path(name).read_bytes())
                for name in [
                    "scripts/probe_controls.py",
                    "matterbench/browser.py",
                    "matterbench/fixtures.py",
                    "matterbench/viewer/player.js",
                    "matterbench/viewer/scene.js",
                    "matterbench/viewer/link.js",
                    *[f"tasks/{k}.json" for k in TASKS],
                ]
            },
            "records": records,
        },
    )


if __name__ == "__main__":
    main()
