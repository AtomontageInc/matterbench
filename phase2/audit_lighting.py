"""Link day, night and return captures to player inputs and engine readings.

The saved central image brightness is descriptive. Changes in foliage, people,
fog and the position of the camera may also change the measured image.
"""

import json
from pathlib import Path
import math
import runpy

HERE = Path(__file__).resolve().parent
checks = runpy.run_path(str(HERE / "audit_village.py"))
number = checks["number"]


def cycle(steps, samples, layout, metric):
    """Match the two switches and estimate how closely the view returned."""
    selected = [r for r in steps if r["step"].startswith(f"{layout}-light-")]
    labels = ["day", "night", "return"]
    if [r["label"] for r in samples] != labels or len(selected) != len(labels):
        raise ValueError("Incomplete light cycle")
    eyes, powers, pixels, times, taps = [], [], [], [], []
    for i, (row, sample) in enumerate(zip(selected, samples, strict=True)):
        if (
            row["step"] != f"{layout}-light-{labels[i]}"
            or row["reading"] != sample["eye"]
            or row["sha256"] != sample["sha256"]
            or row["frame"] != sample["frame"]
        ):
            raise ValueError("Unmatched input, pose or light frame")
        actions = row["args"]["actions"]
        if [a["op"] for a in actions] != (["tap"] if i else []):
            raise ValueError("Unexpected input during the light cycle")
        if i:
            taps.append(tuple(number(actions[0][k]) for k in ("x", "y")))
        if number(sample["lighting"]["night"]) != int(i == 1):
            raise ValueError("Light mode does not match the recorded step")
        eyes.append([number(row["reading"][k]) for k in ("x", "y", "z", "yaw", "pitch")])
        power = number(sample["lighting"][metric])
        mean = number(sample["mean_8bit"][0])
        times.append(number(row["elapsed"]))
        if (i and times[-1] <= times[-2]) or not 0 <= mean <= 255 or power < 0:
            raise ValueError("Invalid elapsed time, power or pixel mean")
        powers.append(power)
        pixels.append(mean)
    if taps[0] != taps[1]:
        raise ValueError("Unexpected change in the position of the switch")
    off, on, back = powers
    if metric == "sum_intensity":
        changed = on > max(off, back)
    elif metric == "sunlight":
        changed = on < min(off, back)
    else:
        raise ValueError("Unknown source of illumination")
    return dict(
        switched=changed,
        tap=taps[0],
        power=powers,
        central=pixels,
        moved_m=max(math.dist(p[:3], eyes[0][:3]) for p in eyes),
        turned=max(math.dist(p[3:], eyes[0][3:]) for p in eyes),
    )


def night_walk(steps, walk, layout, metric, reading):
    """Match the second cycle to a finger movement, a return to day and a reset."""
    names = ["after-dark", "dark-step", "sunrise", "walk-reset"]
    if [r["step"] for r in walk] != names:
        raise ValueError("Incomplete night walk")
    start = next((i + 1 for i, r in enumerate(steps) if r["step"] == layout + "-light-return"), None)
    if start is None or start + len(walk) > len(steps):
        raise ValueError("Missing controls for the night walk")
    positions, powers = [], []
    elapsed = number(steps[start - 1]["elapsed"])
    for i, sample in enumerate(walk):
        row = steps[start + i]
        args = row["args"]["actions"]
        if (
            row["step"] != layout + "-" + names[i]
            or row["reading"] != sample["reading"]
            or [a["op"] for a in args] != ["swipe" if i == 1 else "tap"]
            or number(row["elapsed"]) <= elapsed
            or number(sample["lighting"]["night"]) != int(i < 2)
        ):
            raise ValueError("Unmatched input, pose or light mode")
        elapsed = number(row["elapsed"])
        if i in (0, 2) and tuple(number(args[0][k]) for k in ("x", "y")) != reading["tap"]:
            raise ValueError("Walk used another switch")
        positions.append([number(sample["reading"][k]) for k in ("x", "z")])
        powers.append(number(sample["lighting"][metric]))
    if min(powers) < 0:
        raise ValueError("Invalid light level")
    if metric == "sum_intensity":
        changed = min(powers[:2]) > max(powers[2:])
    elif metric == "sunlight":
        changed = max(powers[:2]) < min(powers[2:])
    else:
        raise ValueError("Unknown source of illumination")
    return dict(
        switched_during_walk=changed,
        night_m=math.dist(*positions[:2]),
        reset_error_m=math.dist(positions[0], positions[-1]),
    )


def river(programs):
    """Distinguish a missing program, an unlinked surface and a working ripple layer."""
    if set(programs) != {"arrival", "map", "dark", "back"}:
        raise ValueError("Missing view of the river")
    outcomes = {}
    for step, pair in programs.items():
        surface, ripples = pair
        if [r["name"] for r in pair] != [
            "River Alder • flowing surface",
            "River Alder • ripples",
        ] or any(
            r["visible"] is not True
            or r["program_seen"] is not True
            or type(r["linked"]) is not bool
            or number(r["triangles"]) <= 0
            for r in pair
        ):
            raise ValueError("Missing river mesh or program observation")
        outcomes[step] = (surface["linked"], ripples["linked"])
    return outcomes


def report(slot, turn, arm, tag, metric):
    folder = HERE / "results" / slot / f"{turn:02d}" / arm
    load = checks["evidence"](folder, slot, turn)
    steps = load(tag + "/touch.json")["steps"]
    manifest = json.loads((folder / "result.json").read_text(encoding="utf-8"))
    hashes = manifest["review"]["evidence_digest"]
    result = {}
    for layout in ("portrait", "landscape"):
        samples = load(f"{tag}/lighting/{layout}.json")["samples"]
        reading = cycle(steps, samples, layout, metric)
        for sample in samples:
            if hashes.get(f"{tag}/{sample['frame']}") != sample["sha256"]:
                raise ValueError("Light frame is absent from the capture manifest")
        if slot == "e04":
            walk = load(f"{tag}/lighting/{layout}-walk.json")
            reading.update(night_walk(steps, walk, layout, metric, reading))
        result[layout] = reading
        print(
            f"{slot} {turn} {arm} {layout}    {metric} {reading['power']}, "
            f"switch in both directions {reading['switched']}, central mean {reading['central']}, "
            f"maximum eye displacement {reading['moved_m']:.3f} m"
        )
        if "night_m" in reading:
            print(
                f"    night walk {reading['night_m']:.2f} m, "
                f"switch back {reading['switched_during_walk']}, "
                f"reset error {reading['reset_error_m']:.3f} m"
            )
    if slot == "e04" and arm == "three":
        links = river(load("water/gl.json"))
        print("    linked programs (surface, ripples)", links)
    return result


def main():
    for arm, metric in (("vm", "sum_intensity"), ("three", "sunlight")):
        report("e03", 6, arm, "action", metric)
        report("e04", 6, arm, "ride" if arm == "vm" else "phone", metric)
        report("e04", 7, arm, "ride" if arm == "vm" else "phone", metric)
        report("e04", 8, arm, "ride" if arm == "vm" else "phone", metric)
        report("e04", 9, arm, "ride" if arm == "vm" else "phone", metric)
        report("e04", 10, arm, "ride" if arm == "vm" else "phone", metric)


if __name__ == "__main__":
    main()
