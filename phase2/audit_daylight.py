"""Recheck the player inputs, illumination and street views recorded in E05.

The light values come from the engine after rendering. They use different
units in the two towns. Image means include moving people, shadows and fog.
A brightness difference alone cannot establish that the lighting changed.
"""

import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import runpy

HERE = Path(__file__).resolve().parent
load_evidence = runpy.run_path(str(HERE / "audit_village.py"))["evidence"]
number = runpy.run_path(str(HERE / "audit_people.py"))["number"]
STEPS = ("day", "night", "return", "dusk", "walk", "dawn", "reset")
REGIONS = (
    (0.15, 0.32, 0.85, 0.67),
    (0.31, 0.41, 0.69, 0.65),
    (0.04, 0.40, 0.25, 0.68),
    (0.75, 0.40, 0.96, 0.68),
)


def rectangles(width, height):
    return [
        [round(a * width), round(b * height), round(c * width), round(d * height)] for a, b, c, d in REGIONS
    ]


def check_image(sample, path):
    if hashlib.sha256(path.read_bytes()).hexdigest() != sample["sha256"]:
        raise ValueError("Frame hash mismatch")
    from PIL import Image, ImageStat

    with Image.open(path) as im:
        if list(im.size) != sample["size"]:
            raise ValueError("Frame size mismatch")
        grey = im.convert("L")
        for box, mean in zip(rectangles(*im.size), sample["mean_8bit"], strict=True):
            actual = ImageStat.Stat(grey.crop(box)).mean[0]
            if abs(number(mean) - actual) > 0.001:
                raise ValueError("Frame brightness mismatch")


def gesture(actions, label, keyboard):
    """Distinguish a key press, a key hold, a tap and a stick movement."""
    if label == "day":
        if actions:
            raise ValueError("The opening observation requires a stationary view")
        return None
    if label == "walk":
        if keyboard:
            if (
                [x["op"] for x in actions] != ["down", "wait", "up"]
                or actions[0]["key"] != actions[2]["key"]
                or number(actions[1]["ms"]) <= 0
            ):
                raise ValueError("Expected one held movement key")
            return actions[0]["key"]
        if len(actions) != 1 or actions[0]["op"] != "swipe":
            raise ValueError("Expected one movement gesture")
        a = actions[0]
        if math.hypot(number(a["to_x"]) - number(a["x"]), number(a["to_y"]) - number(a["y"])) <= 0:
            raise ValueError("Stationary gesture")
        return "swipe"
    if len(actions) != 1 or actions[0]["op"] != ("press" if keyboard else "tap"):
        raise ValueError("Expected a single switch or reset input")
    if keyboard:
        return actions[0]["key"]
    return tuple(number(actions[0][k]) for k in ["x", "y"])


def measure(steps, series, layout, hashes, directory=None):
    if layout not in ("desktop", "portrait", "landscape") or series["layout"] != layout:
        raise ValueError("Incorrect device")
    keyboard = layout == "desktop"
    frames = series["samples"]
    complete = series.get("complete", True)
    if type(complete) is not bool:
        raise ValueError("Invalid completion flag")
    expected = STEPS if complete else STEPS[: len(frames)]
    if [r["label"] for r in frames] != list(expected):
        raise ValueError("Missing or reordered lighting observations")
    if not frames:
        return dict(incomplete=True, observations=0, images_checked=False)
    first = layout + "-light-day"
    start = next((i for i, s in enumerate(steps) if s["step"] == first), None)
    if start is None:
        raise ValueError("Missing day frame")
    eyes = []
    commands = []
    readings = []
    luma = []
    modes = []
    previous = -1
    for i, (row, sample) in enumerate(zip(steps[start : start + len(frames)], frames, strict=True)):
        name = layout + "-light-" + sample["label"]
        if row["step"] != name or row["frame"] != name + ".jpg" or row["frame"] != sample["frame"]:
            raise ValueError("Frame does not belong to this input")
        if hashes.get(row["frame"]) != sample["sha256"] or row["sha256"] != sample["sha256"]:
            raise ValueError("Evidence digest mismatch")
        t = number(row["elapsed"])
        if t <= previous or t < 0:
            raise ValueError("Unordered observations")
        previous = t
        commands.append(gesture(row["args"]["actions"], sample["label"], keyboard))
        if row.get("status") or row["reading"] != sample["eye"]:
            raise ValueError("Unmatched position or failed input")
        eyes.append([number(row["reading"][k]) for k in ("x", "y", "z", "yaw", "pitch")])
        light = sample["lighting"]
        mode = number(light["night"])
        if mode not in (0, 1):
            raise ValueError("Unrecognized switch state")
        modes.append(mode)
        readings.append(number(light[series["metric"]]))
        w, h = sample["size"]
        if (
            any(type(x) is not int or x <= 0 for x in (w, h))
            or sample["regions"] != rectangles(w, h)
            or sample["size"] != frames[0]["size"]
        ):
            raise ValueError("Image regions differ")
        levels = list(map(number, sample["mean_8bit"]))
        if len(levels) != 4 or min(levels) < 0 or max(levels) > 255:
            raise ValueError("Invalid image brightness")
        luma.append(levels[0])
        if directory is not None:
            check_image(sample, directory / row["frame"])
    metric = series["metric"]
    if metric not in ("sum_intensity", "sunlight", "hemisphere", "ambient"):
        raise ValueError("Unknown illumination source")
    if min(readings) < 0:
        raise ValueError("Negative illumination")
    if not complete:
        return dict(
            incomplete=True,
            observations=len(frames),
            metric=metric,
            levels=readings,
            night=modes,
            central=luma,
            controls=commands,
            images_checked=directory is not None,
        )
    # Keep a partial or ineffective switch visible, even if a tap did reach the UI.
    x = readings if metric == "sum_intensity" else [-v for v in readings]
    return dict(
        metric=metric,
        levels=readings,
        night=modes,
        central=luma,
        controls=commands,
        switch_targets_match=all(commands[i] == commands[1] for i in [2, 3, 5]),
        mode_responded=modes == [0, 1, 0, 1, 1, 0, 0],
        initial_light_change=x[1] > max(x[0], x[2]),
        second_light_change=min(x[3:5]) > max(x[2], x[5]),
        fixed_camera_shift_m=max(math.dist(a[:3], eyes[0][:3]) for a in eyes[:4]),
        turn_delta=max(math.dist(a[3:], eyes[0][3:]) for a in eyes[:4]),
        walked_m=math.hypot(eyes[4][0] - eyes[3][0], eyes[4][2] - eyes[3][2]),
        reset_error_m=math.dist(eyes[-1][:3], eyes[0][:3]),
        images_checked=directory is not None,
    )


def inspect(root, turn, arm, *, images=False, image_root=None, manifest=None):
    if arm not in ("vm", "three") or turn not in range(6, 11):
        raise ValueError("Unknown observation")
    prefix = Path("e05") / f"{turn:02d}" / arm
    folder = root / prefix
    fetch = load_evidence(folder, "e05", turn)
    files = json.loads((folder / "result.json").read_text())["review"]["evidence_digest"]
    records = {}
    for path in sorted(files):
        if "/illumination/" not in path or not path.endswith(".json"):
            continue
        tag, _, base = path.split("/")
        layout = base.removesuffix(".json")
        if layout not in ["desktop", "portrait", "landscape"] or not re.fullmatch(r"[a-z][a-z0-9-]*", tag):
            raise ValueError("Unknown capture directory")
        data = fetch(path)
        key = f"{tag}/{layout}"
        book = fetch(tag + "/touch.json")
        if (book["slot"], book["turn"], book["arm"]) != ("e05", turn, arm):
            raise ValueError("Unexpected player recording")
        if "complete" not in data:
            raise ValueError("Missing completion flag")
        hashes = {s[len(tag) + 1 :]: v for s, v in files.items() if s.startswith(tag + "/")}
        directory = (image_root or root) / prefix / tag if images else None
        records[key] = measure(book["steps"], data, layout, hashes, directory)
        # Each filename has already been checked against its exact step and layout.
        if manifest is not None:
            manifest.extend((prefix / tag / s["frame"]).as_posix() for s in data["samples"])
    if not records:
        raise ValueError("No lighting measurements found")
    return records


def fixtures(root, arm):
    """Check physical posts and lanterns separately from additive effects."""
    load = load_evidence(root / "e05" / "06" / arm, "e05", 6)
    roads = runpy.run_path(str(HERE / "audit_roads.py"))
    plan = load("lamps/plan.json")
    rows = load("lamps/fixture.csv")
    sites = plan["locations"]
    vm = arm == "vm"
    expected, shaft, glass = (10, 0.706, 1.55) if vm else (19, 1.533, 2.889)
    if len(sites) != expected or len({(x, z) for x, _, z in sites}) != expected:
        raise ValueError("Missing or repeated lamp")
    keys = [
        (f"{part}-{i}", (x - 0.55, h + y, z))
        for i, (x, h, z) in enumerate(sites, 1)
        for part, y in (("shaft", shaft), ("glass", glass))
    ]
    delta = (1.1, 0.0, 0.0)
    found = {}
    for (name, start), ray, row in zip(keys, plan["rays"], rows, strict=True):
        if ray != [name, *start, *delta]:
            raise ValueError("Unmatched lamp segment")
        hit = roads["verify_ray"](row, name, start, delta, arm)
        if vm:
            found[name] = dict(
                first=row["object"],
                physical=bool(hit) and row["object"] == "Vale Lamplight" and row["flag_editable"] == "1",
            )
    if vm:
        if any(h != 2.0 for _, h, _ in sites):
            raise ValueError("Incorrect voxel base height")
    else:
        for x, h, z in sites:
            matches = [p for p in plan["emitters"] if math.dist((x, h + glass, z), p) < 0.001]
            if len(matches) != 1:
                raise ValueError("Lamp centre does not match the recorded light")
        labels = load("lamps/identities.json")["rows"]
        roads["named_hits"](labels, {r["group"]: r for r in rows}, same_time=True)
        for label in labels:
            chain = [hit["parents"] for hit in label["intersections"]]
            found[label["key"]] = dict(
                first=chain[0] if chain else None,
                physical=any("Copper lanterns & festival lights" in c for c in chain),
            )
    for row in rows:
        # Keep the location of the first surface, even if transparent.
        offset = 0.55 - float(row["distance"]) if row["hit_y"] else None
        found[row["group"]]["first_before_centre_m"] = offset
    return dict(
        sites=len(sites),
        segments=len(found),
        physical=sum(r["physical"] for r in found.values()),
        readings=found,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--turn", type=int, choices=range(6, 11), default=6)
    parser.add_argument("--results", type=Path, default=HERE / "results")
    options = parser.add_mutually_exclusive_group()
    options.add_argument(
        "--fixtures", action="store_true", help="Recheck the street lamp geometry added in request six."
    )
    options.add_argument(
        "--list-images",
        action="store_true",
        help="Print the relative paths of the photographs in the measured series.",
    )
    options.add_argument(
        "--images",
        action="store_true",
        help="Recompute brightness with Pillow and the downloaded evidence images",
    )
    parser.add_argument(
        "--image-root",
        type=Path,
        help="Directory with the same layout as the results folder, containing only the JPEGs.",
    )
    args = parser.parse_args()
    if args.image_root and not args.images:
        parser.error("--image-root requires --images")
    if args.fixtures:
        if args.turn != 6:
            parser.error("--fixtures requires --turn 6")
        print(
            json.dumps(
                {arm: fixtures(args.results, arm) for arm in ("vm", "three")}, indent=2, allow_nan=False
            )
        )
        return
    manifest = []
    readings = {
        a: inspect(
            args.results, args.turn, a, images=args.images, image_root=args.image_root, manifest=manifest
        )
        for a in ("vm", "three")
    }
    if args.list_images:
        print("\n".join(manifest))
    else:
        print(json.dumps(readings, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
