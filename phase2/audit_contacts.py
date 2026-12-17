"""Recalculate phone movement and report which frame received each touch.

Only reads saved observations. Trusted browser events can come from the test
driver. They supply no evidence that a person used a physical device.
"""

import argparse
import json
import math
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
evidence = runpy.run_path(str(HERE / "audit_village.py"))["evidence"]
location = runpy.run_path(str(HERE / "routes.py"))["location"]


def count(value):
    if type(value) is not int or value < 0:
        raise ValueError("Invalid event count")
    return value


def events(record):
    """Report a gap separately from a listening window that observed zero events."""
    if record is None or "unavailable" in record:
        return None
    moves = count(record["moves"])
    dual = count(record["two_moves"])
    peak = count(record["max_points"])
    starts = record["starts"]
    if dual > moves or (dual and peak < 2):
        raise ValueError("Inconsistent two-contact movement count")
    if len(starts) > 16 or any(count(n) > peak or count(t) < 0 for n, t in starts):
        raise ValueError("Invalid start observations")
    if starts != sorted(starts, key=lambda x: x[1]):
        raise ValueError("Out-of-order start observations")
    shift = record["max_shift"]
    last = math.dist(record["before"], record["after"])
    if not math.isfinite(shift) or shift < 0 or not math.isfinite(last):
        raise ValueError("Invalid scroll distance")
    return {
        "starts": [n for n, _ in starts],
        "max_contacts": peak,
        "moves": moves,
        "two_contact_moves": dual,
        "ends": count(record["ends"]),
        "cancels": count(record["cancels"]),
        "untrusted": count(record["untrusted"]),
        "scroll_events": count(record["scroll_events"]),
        "max_scroll_px": max(shift, last),
    }


def summary(book, readings, layout):
    steps = [s for s in book["steps"] if s["step"].startswith(layout + "-")]
    by_name = {s["step"]: s for s in steps}
    if len(by_name) != len(steps):
        raise ValueError("Duplicate gesture")
    result = {}
    seen = {}
    for recording in readings:
        name = recording["step"]
        if not name.startswith(layout + "-"):
            continue
        if name in seen or name not in by_name:
            raise ValueError("Unmatched input observation")
        actions = by_name[name]["args"]["actions"]
        if not any(a["op"] in ("swipe", "tap") for a in actions):
            raise ValueError("No matching gesture")
        windows = recording["windows"]
        if set(windows) - {"player", "host"}:
            raise ValueError("Unknown observation frame")
        seen[name] = {key: events(windows.get(key)) for key in ("player", "host")}
    result["observations"] = seen
    measured = book.get(layout, {})
    if not measured or "error" in measured:
        result["unavailable"] = measured.get("error", "Missing layout")
        return result

    def pose(suffix):
        return by_name.get(layout + "-" + suffix, {}).get("reading")

    start = next(
        (
            s["reading"]
            for s in reversed(steps)
            if s["step"].startswith((layout + "-load", layout + "-focus")) and s.get("reading")
        ),
        None,
    )
    move, stop, reset = pose("walk-turn"), pose("release"), pose("reset")
    view = pose("overview")
    for key, a, b in (
        ("net_change_m", start, move),
        ("post_release_m", move, stop),
        ("reset_error_m", start, reset),
    ):
        result[key] = round(math.dist(location(a), location(b)), 4) if a and b else None
    heading = None
    if start and move and "yaw" in start and "yaw" in move:
        diff = move["yaw"] - start["yaw"]
        if book["arm"] == "three":
            diff = math.degrees(diff)
        if not math.isfinite(diff):
            raise ValueError("Invalid heading")
        heading = round(abs(math.remainder(diff, 360)), 3)
    result["turn_degrees"] = heading
    result["overview_elevation_delta_m"] = (
        round(location(view)[1] - location(start)[1], 3) if view and start else None
    )
    for key, value in result.items():
        if key != "observations" and value != measured[key]:
            raise ValueError(f"{layout} {key} disagrees with saved summary")
    return result


def reset_overlay(book, layout, annotation):
    """Compare the original requested stick location with a later, manually marked area.

    The rectangle is a conservative interior of an obstruction in the reset image.
    This does not claim that a touch was tried after reset or that the obstruction
    was already present when the initial contacts began.
    """
    (swipe,) = [s for s in book["steps"] if s["step"] == layout + "-walk-turn"]
    (reset,) = [s for s in book["steps"] if s["step"] == layout + "-reset"]
    (action,) = swipe["args"]["actions"]
    if (
        action["op"] != "swipe"
        or annotation["frame"] != reset["frame"]
        or annotation["sha256"] != reset["sha256"]
    ):
        raise ValueError("Wrong movement or annotated frame")
    left, top, right, bottom = annotation["interior_px"]
    view = book[layout]
    if not (0 <= left < right <= view["width"] and 0 <= top < bottom <= view["height"]):
        raise ValueError("Marked region outside the player")
    x, y = action["x"], action["y"]
    if not (0 <= x < view["width"] and 0 <= y < view["height"]):
        raise ValueError("Requested stick point outside the player")
    return dict(
        stick_xy=[x, y],
        frame=annotation["frame"],
        manual_interior_px=annotation["interior_px"],
        inside_after_reset=left < x < right and top < y < bottom,
    )


def inspect(folder, turn, tag="phone"):
    load = evidence(folder, "e05", turn)
    book = load(tag + "/touch.json")
    if (book["slot"], book["arm"], book["turn"]) != ("e05", folder.name, turn):
        raise ValueError("Wrong touch trace")
    readings = load(tag + "/touch-observed.json")
    if any(not item["step"].startswith(("portrait-", "landscape-")) for item in readings):
        raise ValueError("Unexpected layout")
    report = {layout: summary(book, readings, layout) for layout in ("portrait", "landscape")}
    if tag == "phone" and folder.name == "vm" and turn == 2:
        annotations = load("phone/covered.json")["annotations"]
        for layout in report:
            report[layout]["reset_notice"] = reset_overlay(book, layout, annotations[layout])
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--turn", type=int, choices=range(1, 11), default=1)
    parser.add_argument("--json", action="store_true")
    parser.add_argument(
        "--accelerated", action="store_true", help="Inspect the separate graphics-accelerated replay."
    )
    args = parser.parse_args()
    base = HERE / "results/e05" / f"{args.turn:02d}"
    tag = "accelerated" if args.accelerated else "phone"
    report = {arm: inspect(base / arm, args.turn, tag) for arm in ("vm", "three")}
    if args.json:
        print(json.dumps(report, indent=2, allow_nan=False))
        return
    print("Chromium phone emulation.", tag, "Positions in metres. View change in degrees.")
    for arm, layouts in report.items():
        for layout, info in layouts.items():
            print(arm, layout, {k: v for k, v in info.items() if k != "observations"})
            for name, frames in info["observations"].items():
                print(" ", name, end="")
                for frame, observed in frames.items():
                    if observed is None:
                        print(f"  {frame} unavailable", end="")
                    else:
                        print(
                            f"  {frame} starts {observed['starts']}  dual moves {observed['two_contact_moves']}  scroll {observed['max_scroll_px']}px",
                            end="",
                        )
                print()


if __name__ == "__main__":
    main()
