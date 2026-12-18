"""Recheck the two E04 scavenger hunt clients from the archived input and state traces.

A shared progress display and agreement on the collected pieces are separate
observations. Inspect the paired screenshots and the two inputs as well.
"""

import json
import math
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
checks = runpy.run_path(str(HERE / "audit_village.py"))
number = checks["number"]
SIDES = ("one", "two")


def progress(readings, *, hosted, pickup_panel=False):
    """Match two roles to their own pickups, preserving any transient disagreement."""
    by_stage = {}
    last = -1
    for i, row in enumerate(readings):
        elapsed = number(row["wall_s"])
        label = row["stage"]
        if label in by_stage or elapsed <= last:
            raise ValueError("Duplicate or unordered hunt sample")
        by_stage[label] = i
        last = elapsed
    required = {"start", "reach-1", "collect-1", "reach-2", "collect-2"}
    if not required.issubset(by_stage):
        raise ValueError("Missing pickup checkpoint")
    start = readings[by_stage.get("linked", by_stage["start"])]
    roles = tuple(number(start[k]["role"]) for k in SIDES)
    if sorted(roles) != [1, 2]:
        raise ValueError("Missing or repeated role")
    round_id = number(start["one"]["round"])
    expected = 0
    steps = []
    previous = by_stage[start["stage"]]
    for i, key in enumerate(SIDES, 1):
        reach = by_stage[f"reach-{i}"]
        take = by_stage[f"collect-{i}"]
        settled = by_stage.get(f"collect-{i}-settled", take)
        if not previous < reach < take <= settled:
            raise ValueError("Pickup inputs are out of sequence")
        before, first, after = (readings[j] for j in (reach, take, settled))
        for row in (start, before, first, after):
            if tuple(number(row[k]["role"]) for k in SIDES) != roles:
                raise ValueError("Changed role during the round")
            if any(row[k]["paired"] != 1 or number(row[k]["round"]) != round_id for k in SIDES):
                raise ValueError("Lost a player or changed the round")
            if not hosted and number(row["relay"]["clients"]) != 2:
                raise ValueError("Missing second relay connection")
        for row in (start, before, after):
            mask = 0 if row is start else (expected if row is before else expected + roles[i - 1])
            count = int(mask > 0) + int(mask == 3)
            for side in SIDES:
                r = row[side]
                if number(r["mask"]) != mask or number(r["count"]) != count:
                    raise ValueError("The two clients did not agree on the finds")
                # The E05 guest temporarily replaces its score with a named action at the pickup.
                # Still require the score on both screens at the start and after each collection.
                action_only = (
                    pickup_panel
                    and hosted
                    and row is before
                    and side == key
                    and r.get("panel_visible") == 0
                    and r.get("visible_count") == -1
                    and r.get("named_action") == 1
                    and r.get("label_count") == count
                )
                if number(r["visible_count"]) != count and not action_only:
                    raise ValueError("The displayed tally disagreed with the inventory")
        if before[key]["button"] != 1 or start[key]["objective"] != 1:
            raise ValueError("Missing objective or action")

        def position(row):
            return tuple(number(row[key][axis]) for axis in ("x", "z"))

        steps.append(
            dict(
                role=int(roles[i - 1]),
                distance=math.dist(position(start), position(before)),
                pickup=position(before),
                scores=[number(first[side]["visible_count"]) for side in SIDES],
                settled=take != settled,
            )
        )
        expected += roles[i - 1]
        previous = settled
    return steps


def screen_map(log, name):
    """Reject duplicate timestamp labels before matching a touch to two screenshots."""
    frames = [(i, s) for i, s in enumerate(log) if name in s]
    result = {s[name]: i for i, s in frames}
    if len(result) != len(frames):
        raise ValueError("Repeated capture label")
    return result


def tap_web(events, player, role, *, button="#collect"):
    marks = screen_map(events, "tag")
    a = marks[f"reach-{player}"]
    b = marks[f"collect-{player}"]
    choices = [(i, e) for i, e in enumerate(events) if e.get("control") == button]
    if len(choices) != 1:
        raise ValueError("Missing or repeated collection gesture")
    i, tap = choices[0]
    label = "Collect Sun" if role == 1 else "Collect Moon"
    if (
        not a < i < b
        or not events[a]["frame"] <= tap["after"] < events[b]["frame"]
        or label not in tap["label"]
        or not any("stick" in e and number(e["held_ms"]) > 0 for e in events[:a])
    ):
        raise ValueError("Incorrect touch or control order")
    x, y = map(number, tap["touch"])
    rect = events[i - 1]
    if rect.get("name") != button or rect.get("unobscured") is not True or rect["after"] != tap["after"]:
        raise ValueError("Missing or covered collection button")
    box = rect["box"]
    for axis, value, dim in (("x", x, "width"), ("y", y, "height")):
        edge = number(box[axis])
        if not edge < value < edge + number(box[dim]):
            raise ValueError("Outside the action button")
    return x, y


def tap_vm(steps, player, pose):
    marks = screen_map(steps, "name")
    a = marks[f"reach-{player}-{player}"]
    b = marks[f"collect-{player}-{player}"]
    index = marks[f"take-{player}"]
    request = steps[index]["request"]
    if (
        not a < index < b
        or request["player"] != player
        or [u["op"] for u in request["actions"]] != ["tap"]
        or not any(
            s["request"]["player"] == player
            and any(move["op"] == "swipe" for move in s["request"]["actions"])
            for s in steps[:a]
        )
    ):
        raise ValueError("Missing or mistimed guest tap")
    tap = request["actions"][0]
    w, h = steps[index]["result"]["canvas"]
    x, y = number(tap["x"]), number(tap["y"])
    target = number(pose["ax"]) * w / number(pose["width"]), number(pose["ay"]) * h / number(pose["height"])
    if not (0 < x < w and 0 < y < h) or math.dist((x, y), target) > 1:
        raise ValueError("Tap missed the visible control")
    return x, y


def reset(readings, *, hosted):
    """Report a later reset separately from the two required pickups."""
    samples = {r["stage"]: r for r in readings}
    end = samples.get("next-round" if hosted else "vote-2")
    if end is None:
        return None
    start = samples.get("linked", samples["start"])
    last = samples["collect-2"]
    if not hosted:
        wait = samples["vote-1"]
        if not last["wall_s"] < wait["wall_s"] < end["wall_s"]:
            return False
        for key in SIDES:
            r = wait[key]
            if not (r["vote"] and r["count"] == r["visible_count"] == 2 and r["mask"] == 3):
                return False
    if end["wall_s"] <= last["wall_s"] or sorted(end[k]["role"] for k in SIDES) != [1, 2]:
        return False
    return all(
        end[k]["paired"]
        and end[k]["round"] > start[k]["round"]
        and end[k]["count"] == end[k]["mask"] == end[k]["visible_count"] == 0
        for k in SIDES
    )


def measure(load, hosted, tag):
    """Use only the named attempt. Do not combine actions across retries."""
    readings = load(tag + "/pair.json")["readings"]
    steps = progress(readings, hosted=hosted)
    states = {point["stage"]: point for point in readings}
    initial = states.get("linked", states["start"])
    guest = load(tag + "/guest.json")["steps"] if hosted else None
    for i, (side, step) in enumerate(zip(SIDES, steps, strict=True), 1):
        pose = states[f"reach-{i}"][side]
        if hosted:
            step["tap"] = tap_vm(guest, i, pose)
        else:
            events = load(f"{tag}/player-{i}/events.json")
            if events[0]["player"] != i:
                raise ValueError("Unexpected player log")
            step["tap"] = tap_web(events, i, step["role"])
        token = {1: "sun", 2: "moon"}[step["role"]]
        step["token"] = token
        settled = states.get(f"collect-{i}-settled", states[f"collect-{i}"])

        def offsets(row, who):
            return tuple(number(row[who][f"{token}_{axis}"]) for axis in ("x", "z"))

        start = offsets(initial, side)
        step["range"] = math.dist(step["pickup"], start)
        step["shift"] = [math.dist(offsets(initial, k), offsets(settled, k)) for k in SIDES]
        if step["distance"] <= 0 or step["range"] >= math.dist(
            start, tuple(number(initial[side][axis]) for axis in ("x", "z"))
        ):
            raise ValueError("No measured approach to the assigned find")
    return steps, reset(readings, hosted=hosted)


def frame_links(load, hosted, tag, hashes):
    """Match both views of each reading to the trial's archived image list."""
    labels = [r["stage"] for r in load(tag + "/pair.json")["readings"]]
    linked = 0
    for i, layout in enumerate(("portrait", "landscape"), 1):
        if hosted:
            log = load(tag + "/guest.json")["steps"]
            by_label = screen_map(log, "name")
        else:
            log = load(f"{tag}/player-{i}/events.json")
            by_label = screen_map(log, "tag")
            if log[0]["device"] != layout or log[0]["player"] != i:
                raise ValueError("Unexpected device or player")
        last = -1
        for label in labels:
            name = f"{label}-{i}" if hosted else label
            j = by_label[name]
            if j <= last:
                raise ValueError("Hunt capture order differs between clients")
            last = j
            event = log[j]
            if hosted:
                path = f"{tag}/{name}.jpg"
                recorded = event["image_sha256"]
                if event["result"]["device"] != layout or event["result"]["player"] != i:
                    raise ValueError("Unexpected guest display")
                if event["result"]["post_input_wait_ms"] < 2000:
                    raise ValueError("Guest frame did not settle")
            else:
                path = f"{tag}/player-{i}/{name}.jpg"
                if event["file"] != name + ".jpg":
                    raise ValueError("Mislabeled capture")
                recorded = event["sha256"]
            if not recorded or hashes.get(path) != recorded:
                raise ValueError("Missing or substituted hunt image")
            linked += 1
    return linked


def report(turn, arm, tag):
    folder = HERE / "results/e04" / f"{turn:02d}" / arm
    load = checks["evidence"](folder, "e04", turn)
    hashes = json.loads((folder / "result.json").read_text(encoding="utf-8"))["review"]["evidence_digest"]
    images = frame_links(load, arm == "vm", tag, hashes)
    steps, replayed = measure(load, arm == "vm", tag)
    print(
        f"E04 {turn} {arm} ({tag}). Two controls, both displayed counts and {images} image references verified."
    )
    for i, step in enumerate(steps, 1):
        print(
            f"  Player {i}, {step['token']}. Displacement {step['distance']:.2f} m, "
            f"{step['range']:.2f} m from the original location. "
            f"First score readings {step['scores']}, extra wait {step['settled']}. "
            f"Horizontal object displacement in metres {[round(d, 3) for d in step['shift']]}."
        )
    print("  Later round with empty inventories on both clients", replayed)
    return steps, replayed


if __name__ == "__main__":
    report(7, "vm", "hunt-b")
    report(7, "three", "hunt-c")
    report(8, "vm", "hunt")
    report(8, "three", "hunt")
    report(9, "vm", "hunt")
    report(9, "three", "hunt")
    # The second set of guests stopped before either pickup, so it has no new score.
    vm = HERE / "results/e04/09/vm"
    extra = checks["evidence"](vm, "e04", 9)
    hashes = json.loads((vm / "result.json").read_bytes())["review"]["evidence_digest"]
    print("  Saved views of the interrupted replay check", frame_links(extra, True, "replay", hashes))
    report(10, "vm", "hunt")
    report(10, "three", "hunt")
