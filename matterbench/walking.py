"""Tie the retrospective walking observations to their original release evidence."""

from pathlib import Path

from .core import ARCHIVE_PATH, digest, ident, read, write
from .world import assets


def validate_report(log, living, archives):
    if (
        archives.get(Path(log["archive"]).stem) != log["archive_sha256"]
        or log["script_sha256"]
        not in {
            digest((ARCHIVE_PATH / "scripts/inspect_village.py.txt").read_bytes()),
            digest(Path("scripts/inspect_village.py").read_bytes()),
        }
        or log["assets"] != {k: digest(v) for k, v in assets().items()}
    ):
        raise ValueError("Walking evidence needs its original archive, script and player.")
    seen = set()
    for r in log["cases"]:
        key = ident(r.get("run") or r["control"])
        if key in seen or key not in living:
            raise ValueError("Unexpected walking case")
        seen.add(key)
        world, expected = living[key]
        if r["fixed_route"] != expected:
            raise ValueError("Recorded village result differs")
        if not world:
            if "spawn" in r or "world_sha256" in r:
                raise ValueError("No map for a rejected scene")
            continue
        boxes = [[p[-1], *p[1:7]] for p in world["parts"] if p[-1] in ("wall", "water", "floor")]
        if (
            r["world_sha256"] != digest(world)
            or r["spawn"] != world["spawn"]
            or r["obstacles"] != boxes
            or set(r["endpoints"]) != set("wasd")
            or r["first_moves"] != sum(v != world["spawn"] for v in r["endpoints"].values())
            or len(r["other_positions"]) + 1 != r["positions_including_spawn"]
            or r["browser_confirmed_routes"] != 4 + sum(bool(t["keys"]) for t in r["targets"])
        ):
            raise ValueError(f"Walking case mismatch {key}")
    if seen != set(living):
        raise ValueError("Incomplete walking coverage")


def publish(path, data, archives):
    source = Path("docs/village-walking.json")
    if not source.is_file():
        return
    log = read(source)
    controls = {
        "village-" + r["variant"]: r["observed"]["interiors"]
        for r in data["validation"]
        if r["task"] == "village" and r["variant"] in ("intact", "translated")
    }
    living = {
        key: (read(path / "validation" / ident(key) / "world.json"), outcome)
        for key, outcome in controls.items()
    }
    for record in data["field"]["sessions"]:
        if record["task"] != "village":
            continue
        key = ident(record["id"])
        target = path / "data" / key / "world.json"
        living[key] = (read(target) if target.is_file() else None, record["checks"]["interiors"])
    validate_report(log, living, archives)
    write(path / "field" / "village-walking.json", log)
    data["village_walking"] = log["cases"]
