"""Recheck the Twin Bells and Twin Lights hunt in one recorded E05 request.

Run the activity and result checks first. A visible score, the positions of two
collectibles, and the inputs that preceded each change are separate evidence.
"""

import argparse
import hashlib
import json
import math
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
hunt = runpy.run_path(str(HERE / "audit_hunt.py"))
number = hunt["number"]
SIDES = hunt["SIDES"]
ATTEMPTS = {7: {"vm": "hunt-b", "three": "hunt"}}


def horizontal(row, prefix=""):
    return tuple(number(row[prefix + axis]) for axis in ("x", "z"))


def replay(states, hosted):
    """Report any return to an empty round separately from the required pickups."""
    end = states.get("replay")
    if end is None:
        return None
    final = states.get("collect-2-settled", states["collect-2"])
    offered = states["fountain" if hosted else "crown"]
    if not final["wall_s"] < offered["wall_s"] < end["wall_s"] or offered["one"]["again"] != 1:
        return False
    return all(
        end[k]["paired"] == 1
        and end[k]["round"] > final[k]["round"]
        and end[k]["mask"] == end[k]["count"] == end[k]["visible_count"] == 0
        and end[k]["role"] == final[other if hosted else k]["role"]
        for k, other in [("one", "two"), ("two", "one")]
    )


def agree(row, role, hosted, at_goal):
    """The controller bobs the objects vertically. Check their horizontal location on each screen."""
    name = {1: "sun", 2: "moon"}[role]
    x, z = (
        ((1.24, -0.34) if hosted else (1.14, 0)) if at_goal else ((4.5, 9.43) if hosted else (4.16, 13.4))
    )
    target = (-x if role == 1 else x, z)
    points = []
    for side in SIDES:
        observed = row[side]
        actual = horizontal(observed, name + "_")
        if math.dist(actual, target) > 0.02:
            raise ValueError(f"{name} away from expected location")
        if not hosted and (
            number(observed[name + "_mesh"]) < 1 or number(observed[name + "_triangles"]) < 1
        ):
            raise ValueError("Missing pickup geometry")
        points.append(actual)
    return points


def measure(load, hosted, tag):
    readings = load(tag + "/pair.json")["readings"]
    steps = hunt["progress"](readings, hosted=hosted, pickup_panel=hosted)
    states = {row["stage"]: row for row in readings}
    start = states.get("linked", states["start"])
    guest = load(tag + "/guest.json")["steps"] if hosted else None
    final = states.get("collect-2-settled", states["collect-2"])
    if any(final[k]["complete"] != 1 for k in SIDES):
        raise ValueError("No visible completion message")
    for i, (side, step) in enumerate(zip(SIDES, steps, strict=True), 1):
        reached = states[f"reach-{i}"]
        pose = reached[side]
        role = step["role"]
        if pose["named_action"] != 1 or step["distance"] <= 0:
            raise ValueError("Missing approach or role-specific pickup control")
        if hosted:
            step["tap"] = hunt["tap_vm"](guest, i, pose)
        else:
            events = load(f"{tag}/player-{i}/events.json")
            if events[0]["player"] != i:
                raise ValueError("Wrong player trace")
            step["tap"] = hunt["tap_web"](events, i, role, button="#gather")
        step["token"] = {1: "sun", 2: "moon"}[role]
        step["score_hidden_at_action"] = pose["visible_count"] == -1
        after = states.get(f"collect-{i}-settled", states[f"collect-{i}"])
        before = agree(start, role, hosted, False)
        agree(reached, role, hosted, False)
        reward = agree(after, role, hosted, True)
        agree(after, 3 - role, hosted, i == 2)
        step["shift"] = [math.dist(a, b) for a, b in zip(before, reward, strict=True)]
        step["range"] = math.dist(step["pickup"], before[i - 1])
        if step["range"] > (2.25 if hosted else 2.48):
            raise ValueError("Outside the submitted pickup radius")
    return dict(pickups=steps, replay=replay(states, hosted))


def bells(load):
    """Preserve first hits on the bank, even when a later side view reaches a stand."""
    roads = runpy.run_path(str(HERE / "audit_roads.py"))
    summary = {}
    for tag in ("bells", "stands"):
        side = tag == "stands"
        expected = []
        for name, sign in (("Sun", -1), ("Moon", 1)):
            for kind, y in (("Stand", 2.58), ("Bell", 3.74)):
                if side and kind == "Bell":
                    continue
                for u in (-0.12, 0, 0.12):
                    for v in (-0.08, 0, 0.08):
                        x = sign * 4.5
                        start = (x - sign * 0.6, y + v, 9.43 + u) if side else (x + u, y + v, 10.03)
                        delta = (sign * 1.2, 0, 0) if side else (0, 0, -1.2)
                        expected.append((f"{name}-{kind}", start, delta))
        plan = load(f"{tag}/plan.json")["queries"]
        values = load(f"{tag}/fixture.csv")
        found = {}
        for (name, start, delta), ray, row in zip(expected, plan, values, strict=True):
            if ray != [name, *start, *delta]:
                raise ValueError("Wrong bell geometry plan")
            hit = roads["verify_ray"](row, name, start, delta, "vm")
            surface = row["object"] if hit else "miss"
            if hit and row["flag_editable"] != "1":
                raise ValueError("Surface does not carry an editable flag")
            tally = found.setdefault(name, {})
            tally[surface] = tally.get(surface, 0) + 1
        summary[tag] = found
    return summary


def charms(load, tag):
    """Match both geometric surveys to the first player's rendered charm positions."""
    roads = runpy.run_path(str(HERE / "audit_roads.py"))
    samples = {r["stage"]: r["one"] for r in load(tag + "/pair.json")["readings"]}
    prefix = f"{tag}/player-1/"
    out = {}
    for series, stage in [("finds", "start"), ("returns", "collect-2")]:
        if stage == "start" and "linked" in samples:
            stage = "linked"
        frame = samples.get(stage + "-settled", samples[stage])
        rows = load(prefix + series + ".csv")
        names = load(prefix + series + "-names/owners.json")["rows"]
        plan = []
        for key in ("sun", "moon"):
            x, y, z = (number(frame[f"{key}_{axis}"]) for axis in "xyz")
            for u in (-0.17, 0, 0.17):
                for v in (-0.1, 0, 0.1):
                    plan.append((key, (x + u, y + v, z + 0.69), (0, 0, -1.38)))
        counters = {key: dict(charm=0, miss=0, other=0) for key in ["sun", "moon"]}
        for (key, p, v), row, trace in zip(plan, rows, names, strict=True):
            group = key + "-charm"
            hit = roads["verify_ray"](row, group, p, v, "three")
            contacts = trace["intersections"]
            if (
                trace["key"] != group
                or math.dist(trace["origin"], p) > 1e-5
                or math.dist(trace["direction"], v) > 1e-5
                or bool(contacts) != (hit is not None)
            ):
                raise ValueError("Unmatched charm measurement")
            if hit is None:
                counters[key]["miss"] += 1
                continue
            first = contacts[0]
            if (
                abs(number(first["distance"]) - number(row["distance"])) > 1e-5
                or first["face"] != int(row["face"])
                or math.dist(first["point"], tuple(number(row["hit_" + k]) for k in "xyz")) > 1e-5
            ):
                raise ValueError("Mismatched first surface")
            name = key.title() + " • enamel charm"
            counters[key]["charm" if name in first["parents"] else "other"] += 1
        out[series] = counters
    return out


def supplemental_frames(folder, hashes):
    """Match the omitted E05-07 photos to their original, separately hashed input logs."""
    if folder.parts[-3:] != ("e05", "07", "three"):
        raise ValueError("Wrong set of player photographs")
    base = folder.parents[3] / "supplements/e05-07"
    if base.is_symlink() or base.resolve() != base.absolute():
        raise ValueError("Invalid image supplement")
    single = ("start", "reach-1", "take-1", "pass", "reset", "reach-2", "take-2", "again")
    required = {
        "hunt/player-1": ("collect-1", "reach-2", "crown"),
        "hunt/player-2": ("reach-1", "crown"),
        "pass-portrait-b/player-1": single,
        "pass-landscape-b/player-1": single,
    }
    references = dict(hashes)
    for player, labels in required.items():
        name = f"{player}/events.json"
        log = (folder / name).read_bytes()
        if hashlib.sha256(log).hexdigest() != hashes[name]:
            raise ValueError("Changed original player log")
        frames = json.loads(log)
        events = hunt["screen_map"](frames, "tag")
        for label in labels:
            frame = frames[events[label]]
            path = f"{player}/{label}.jpg"
            image = base / path
            if (
                path in hashes
                or frame["file"] != label + ".jpg"
                or not image.is_file()
                or image.resolve() != image.absolute()
                or hashlib.sha256(image.read_bytes()).hexdigest() != frame["sha256"]
            ):
                raise ValueError(f"Missing or changed supplemental image {path}")
            references[path] = frame["sha256"]
    return references


def handoff(load, hashes, layout):
    """Check a local handoff on one browser separately from the two-client trial."""
    tag = f"pass-{layout}-b"
    rows = load(f"{tag}/actions.json")["readings"]
    events = load(f"{tag}/player-1/events.json")
    marks = hunt["screen_map"](events, "tag")
    stages = ("start", "reach-1", "take-1", "pass", "reset", "reach-2", "take-2", "again")
    if (
        events[0]["player"] != 1
        or events[0]["device"] != layout
        or tuple(marks) != stages
        or tuple(row["stage"] for row in rows) != stages
    ):
        raise ValueError("Unexpected local handoff sequence")
    scores = []
    elapsed = -1
    for i, row in enumerate(rows):
        frame = events[marks[row["stage"]]]
        image = row["stage"] + ".jpg"
        if (
            frame["file"] != image
            or not frame["sha256"]
            or hashes.get(f"{tag}/player-1/{image}") != frame["sha256"]
            or number(frame["frame"]) <= elapsed
        ):
            raise ValueError("Inconsistent local handoff image")
        elapsed = frame["frame"]
        data = row["data"]
        if row["clients"] != 1 or data["paired"] is not False:
            raise ValueError("Unexpected second player during local handoff")
        score = (0, 0, 1, 1, 1, 1, 2, 0)[i]
        if (
            data["role"] != (1 if i < 3 else 2)
            or data["round"] != int(i == 7)
            or data["mask"] != (0, 1, 3)[score]
            or not data["count"] == data["visible_count"] == score
            or data["pass"] != (i == 2)
            or data["complete"] != (i == 6)
            or data["again"] != (i == 6)
        ):
            raise ValueError("Role or score differs during local handoff")
        scores.append(score)
    taps = (
        ("reach-1", "take-1", "#gather", "Collect Sun"),
        ("take-1", "pass", "#handoff", "Pass"),
        ("pass", "reset", "#reset", "Reset"),
        ("reach-2", "take-2", "#gather", "Collect Moon"),
        ("take-2", "again", "#handoff", "Replay"),
    )
    if sum("touch" in e for e in events) != len(taps):
        raise ValueError("Unexpected local tap count")
    for before, after, selector, text in taps:
        a, b = marks[before], marks[after]
        if b != a + 3:
            raise ValueError("Missing or repeated local action")
        box, tap = events[a + 1 : b]
        if (
            box["name"] != selector
            or box["layout"] != layout
            or box["unobscured"] is not True
            or tap["control"] != selector
            or tap["label"] != text
            or not events[a]["frame"] <= tap["after"] == box["after"] < events[b]["frame"]
        ):
            raise ValueError("Wrong or covered local action")
        x, y = map(number, tap["touch"])
        for axis, pos, size in (("x", x, "width"), ("y", y, "height")):
            edge = number(box["box"][axis])
            if not edge < pos < edge + number(box["box"][size]):
                raise ValueError("Local tap missed button")
    poses = {r["stage"]: r["data"] for r in rows}
    initial = horizontal(poses["start"])
    if math.dist(initial, horizontal(poses["reset"])) > 0.02:
        raise ValueError("Local reset missed spawn")
    for start, reach, token in [("start", "reach-1", "sun"), ("reset", "reach-2", "moon")]:
        pose = poses[reach]
        move = events[marks[start] + 1 : marks[reach]]
        if (
            not any("stick" in e and number(e["held_ms"]) > 0 for e in move)
            or not pose["named_action"]
            or not pose["button"]
            or math.dist(horizontal(pose), initial) < 1
            or math.dist(horizontal(pose), horizontal(pose, token + "_")) > 2.48
        ):
            raise ValueError("Missing local approach or pickup control")
    return dict(scores=scores, taps=len(taps), references=len(rows))


def inspect(root, turn, arm):
    tag = ATTEMPTS[turn][arm]
    folder = root / "e05" / f"{turn:02d}" / arm
    load = hunt["checks"]["evidence"](folder, "e05", turn)
    hashes = json.loads((folder / "result.json").read_bytes())["review"]["evidence_digest"]
    supplemental = 0
    if turn == 7 and arm == "three":
        complete = supplemental_frames(folder, hashes)
        supplemental = len(complete) - len(hashes)
        hashes = complete
    images = hunt["frame_links"](load, arm == "vm", tag, hashes)
    report = dict(attempt=tag, references=images, **measure(load, arm == "vm", tag))
    if arm == "vm" and turn == 7:
        report["surfaces"] = bells(load)
    if arm == "three" and turn == 7:
        report["surfaces"] = charms(load, tag)
        report["supplemental_images"] = supplemental
        report["one_phone"] = {
            layout: handoff(load, hashes, layout) for layout in ("portrait", "landscape")
        }
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--turn", type=int, choices=sorted(ATTEMPTS), default=7)
    args = parser.parse_args()
    report = {arm: inspect(HERE / "results", args.turn, arm) for arm in ("vm", "three")}
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
