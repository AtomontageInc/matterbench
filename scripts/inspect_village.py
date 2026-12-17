"""Post-hoc walking diagnostic. No score changes, inference or submitted code execution.

Search only the four walking keys from spawn. Compare the first four endpoints and
shortest paths to named cabin centers against real keypresses in the locked player.
"""

import argparse
import gzip
import json
import tempfile
from collections import Counter, deque
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

from matterbench.assembly import assemble
from matterbench.browser import BASE, SIZE, Probe
from matterbench.bundles import open_example
from matterbench.core import archive_catalog, digest, encode, read, write
from matterbench.offline import strip_wrapping
from matterbench.study import plan_data, verify_block
from matterbench.world import validate, assets

MOVES = {"w": (0, -0.5), "a": (-0.5, 0), "s": (0, 0.5), "d": (0.5, 0)}
BLOCK = next(b for b in plan_data() if "--task village " in b["command"])


def contains(part, x, z, margin):
    return abs(x - part[1]) <= part[4] / 2 + margin and abs(z - part[3]) <= part[6] / 2 + margin


def heights(parts, x, z):
    return sorted({p[2] + p[5] / 2 for p in parts if p[-1] == "floor" and contains(p, x, z, 0.015)})


def step(parts, position, key):
    """Match the player's endpoint collision test, including its limitations."""
    x0, y0, z0 = position
    dx, dz = MOVES[key]
    x, z = x0 + dx, z0 + dz
    reached = [h for h in heights(parts, x, z) if abs(h - y0) < 0.305]
    if not reached:
        return position
    y = max(reached)
    for p in parts:
        if p[-1] == "water" and contains(p, x, z, 0) and p[2] - 0.5 <= y <= p[2] + p[5] / 2:
            return position
        if (
            p[-1] == "wall"
            and contains(p, x, z, 0.095)
            and y + 0.08 < p[2] + p[5] / 2
            and y + 1.53 > p[2] - p[5] / 2
        ):
            return position
    return (x, y, z)


def walk(world, targets):
    """Enumerate finite states reachable by WASD and remember one shortest witness per target."""
    parts = [p for p in world["parts"] if p[-1] in ("wall", "water", "floor")]
    start = tuple(world["spawn"])
    queue = deque([start])
    parents = {start: None}
    routes = {key: step(parts, start, key) for key in MOVES}
    first = sum(v != start for v in routes.values())
    while queue:
        pos = queue.popleft()
        for key in MOVES:
            following = step(parts, pos, key)
            if following not in parents:
                if len(parents) >= 100_000:
                    raise ValueError("Walking graph exceeds diagnostic budget")
                parents[following] = pos, key
                queue.append(following)

    def witness(center):
        answer = {"center": list(center), "keys": None, "endpoint": None}
        # Ignore a spawn at the center when testing the ability to walk there.
        for point in parents:
            x, y, z = point
            if (
                point == start
                or abs(center[1] - y) > 0.05
                or max(abs(x - center[0]), abs(z - center[2])) > 0.5
            ):
                continue
            keys = []
            node = point
            while parents[node] is not None:
                node, k = parents[node]
                keys.append(k)
            answer.update(keys="".join(reversed(keys)), endpoint=list(point))
            break
        return answer

    return {
        "spawn": list(start),
        "underfoot_heights_m": heights(parts, start[0], start[2]),
        "positions_including_spawn": len(parents),
        "other_positions": [list(q) for q in sorted(parents) if q != start],
        "obstacles": [[p[-1], *p[1:7]] for p in parts],
        "first_moves": first,
        "endpoints": {k: list(v) for k, v in routes.items()},
        "targets": [witness(pos) for pos in sorted(set(map(tuple, targets)))],
    }


def confirm(browser, files, world, estimate):
    local = dict(files)
    local["world.json"] = encode(validate(world)).encode()
    errors = []

    def route(request):
        url = request.request.url
        key = urlparse(url).path[1:]
        if not url.startswith(BASE) or key not in local:
            errors.append("Unexpected request")
            request.abort()
            return
        kind = {
            "js": "text/javascript",
            "html": "text/html",
            "css": "text/css",
            "json": "application/json",
        }[key.split(".")[-1]]
        request.fulfill(
            body=local[key],
            content_type=kind + "; charset=utf-8",
            headers={
                "Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'"
            },
        )

    context = browser.new_context(viewport=SIZE, service_workers="block")
    context.route("**/*", route)
    page = context.new_page()
    page.on("pageerror", lambda _: errors.append("Browser runtime error"))
    page.goto(BASE + "index.html?capture")
    page.locator("#hud[hidden]").wait_for(state="attached")
    observer = Probe(page, None)
    if observer.observe("spawn")["pos"] != estimate["spawn"]:
        raise ValueError("Player spawn differs")
    attempts = list(estimate["endpoints"].items())
    attempts.extend((w["keys"], w["endpoint"]) for w in estimate["targets"] if w["keys"])
    for keys, predicted in attempts:
        if observer.keys("r")["pos"] != estimate["spawn"]:
            raise ValueError("Player failed to reset")
        if observer.keys(keys)["pos"] != predicted:
            raise ValueError("Player and predicted route disagree")
    context.close()
    if errors:
        raise ValueError("Browser diagnostic failed")
    return len(attempts)


def cases(folder):
    with gzip.open("docs/probe-worlds/cases.json.gz") as stream:
        examples = json.loads(stream.read(4_000_000))
    record = read("docs/probe-controls.json")["records"]
    for key, dx in (("intact", 0), ("translated", 1.5)):
        name = "village-" + key
        w = examples[name]
        ref = next(r for r in record if r["task"] == "village" and r["variant"] == key)
        if digest(w) != ref["world_sha256"]:
            raise ValueError("Changed control scene")
        yield (
            {"control": name, "fixed_route": ref["observed"]["interiors"]},
            w,
            [[dx - 4, 0, 0], [dx + 4, 0, 0]],
        )
    meta = read(folder / "experiment.json")
    rows = {r: read(folder / r / "result.json") for r in meta["runs"]}
    verify_block(BLOCK, meta, rows, archive_catalog())
    for rid, row in rows.items():
        c = row["configuration"]
        check = next(t for t in row["grade"]["checks"] if t["id"] == "interiors")
        entry = {
            "run": rid,
            "model": c["model"],
            "seed": c["sample_seed"],
            "status": row["status"],
            "fixed_route": check["status"] if row["grade"]["execution"].get("render") else "unobserved",
        }
        scene = folder / rid / "world.json"
        if not scene.exists():
            if row["grade"]["execution"].get("render"):
                raise ValueError("Missing world from a rendered session")
            yield entry, None, []
            continue
        commands = strip_wrapping((folder / rid / "steps/01/attempt-1/response.txt").read_text())
        assembly, rebuilt = assemble(None, commands)
        w = read(scene)
        if w != rebuilt:
            raise ValueError("Assembly reconstruction changed")
        entry["other_wall_commands"] = sum(cmd[0] == "wall" for cmd in assembly)
        yield entry, w, [cmd[1:4] for cmd in assembly if cmd[0] == "cabin"]


def run(archive):
    files = assets()
    log = {
        "study": "post-hoc village walking diagnostic",
        "archive": archive.name,
        "archive_sha256": digest(archive.read_bytes()),
        "script_sha256": digest(Path(__file__).read_bytes()),
        "assets": {k: digest(v) for k, v in files.items()},
        "scope": "Walking keys only. Target regions exclude the starting point and extend 0.50 m on each horizontal axis and 0.05 m in elevation. No grade changes.",
        "cases": [],
    }
    with tempfile.TemporaryDirectory() as td, sync_playwright() as pw:
        directory = open_example(archive, Path(td) / "case")
        browser = pw.chromium.launch(
            chromium_sandbox=True, args=["--enable-unsafe-swiftshader", "--disable-background-networking"]
        )
        log["browser"] = browser.version
        for row, w, centers in cases(directory):
            if w:
                result = walk(w, centers)
                row.update(
                    result,
                    world_sha256=digest(w),
                    browser_confirmed_routes=confirm(browser, files, w, result),
                )
            print(
                row.get("run", row.get("control")),
                row.get("first_moves"),
                row.get("underfoot_heights_m"),
                row.get("positions_including_spawn"),
                sum(t["keys"] is not None for t in row.get("targets", [])),
                flush=True,
            )
            log["cases"].append(row)
        browser.close()
    model = [r for r in log["cases"] if r.get("run")]
    print("Moving keys", Counter(r.get("first_moves") for r in model))
    return log


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--archive", type=Path, default=Path("examples") / (BLOCK["plan"] + "-001.zip"))
    cli.add_argument("--out", type=Path, required=True)
    opt = cli.parse_args()
    if opt.out.exists() or opt.out.is_symlink():
        cli.error("Choose a new file")
    write(opt.out, run(opt.archive))
