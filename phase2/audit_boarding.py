"""Measure E05 passengers and the trains they rode from saved input observations.

Displacement can understate travel along a bend. Chords between samples can
also cross obstacles or skip an unobserved interruption. Inspect controls,
source, the sampled carriage, and guest images before interpreting a ride.
"""

import argparse
import json
import math
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
load_evidence = runpy.run_path(str(HERE / "audit_village.py"))["evidence"]
finite = runpy.run_path(str(HERE / "routes.py"))["finite"]


verify_ray = runpy.run_path(str(HERE / "audit_roads.py"))["verify_ray"]


def flag(value):
    if type(value) not in (int, float, bool) or value not in (0, 1):
        raise ValueError("Invalid train state")
    return bool(value)


def position(reading, prefix):
    vals = [reading[prefix + axis] for axis in "xyz"]
    if any(type(x) not in (int, float) for x in vals):
        raise ValueError("Missing or non-numeric world coordinate")
    return tuple(map(finite, vals))


def ground(a, b):
    return math.hypot(a[0] - b[0], a[2] - b[2])


def span(samples):
    """Report one uninterrupted sequence of observations made on board."""
    best = None
    powered = False
    for end, right in enumerate(samples):
        if end == 0:
            continue
        running = right["running"]
        for start in range(end - 1, -1, -1):
            left = samples[start]
            running |= left["running"]
            if not running:
                continue
            powered = True
            rider = ground(left["rider"], right["rider"])
            car = ground(left["car"], right["car"])
            # Compare motion along the car's chord. Opposite or perpendicular
            # travel contributes no shared displacement, even at equal speeds.
            along = 0.0
            if car:
                along = math.fsum(
                    (right["rider"][i] - left["rider"][i]) * (right["car"][i] - left["car"][i]) / car
                    for i in (0, 2)
                )
            common = max(0.0, min(along, car))
            if best is None or best["common_m"] < common:
                best = dict(
                    start=left["name"],
                    end=right["name"],
                    passenger_m=rider,
                    car_m=car,
                    common_m=common,
                    passenger_along_car_m=along,
                    seconds=right["time"] - left["time"],
                )
    offsets = [ground(s["rider"], s["car"]) for s in samples]
    return dict(
        first=samples[0]["name"],
        last=samples[-1]["name"],
        samples=len(samples),
        running_samples=sum(s["running"] for s in samples),
        first_running=next((s["name"] for s in samples if s["running"]), None),
        powered_interval=powered,
        passenger_chords_m=math.fsum(ground(x["rider"], y["rider"]) for x, y in zip(samples, samples[1:])),
        car_chords_m=math.fsum(ground(x["car"], y["car"]) for x, y in zip(samples, samples[1:])),
        car_distance_range_m=[min(offsets), max(offsets)],
        greatest_camera_offset_m=max(ground(s["rider"], s["camera"]) for s in samples),
        simultaneous_displacement=best,
    )


def wheel_motion(steps):
    """Compare the leading driving wheel and rod with their recorded train body.

    In Marigold the leading axle is 5.67 m behind the body's X origin. The
    connecting rod travels on a 29.2 cm crank relative to that origin. Keep
    these residuals separate from the distance ridden.
    """
    readings = []
    for step in steps:
        v = step.get("reading") or {}
        if "wheel_x" not in v or not flag(v.get("aboard", 0)):
            continue
        car = position(v, "car_")
        link = position(v, "linkage_")
        u, w = finite(v["wheel_right_x"]), finite(v["wheel_right_y"])
        if abs(math.hypot(u, w) - 1) > 0.01:
            raise ValueError("Invalid wheel direction")
        pivot = car[0] + 0.292 * u, car[1] + 0.292 * w, car[2]
        readings.append((u, w, abs(finite(v["wheel_x"]) - car[0] + 5.67), math.dist(link, pivot)))
    if not readings:
        return None
    directions = {(round(u, 3), round(w, 3)) for u, w, *_ in readings}
    return dict(
        observed=len(readings),
        distinct_directions=len(directions),
        max_axle_error_m=max(r[2] for r in readings),
        max_rod_error_m=max(r[3] for r in readings),
    )


def summarize(steps):
    """Keep inputs and missing measurements, splitting at every loss of contact."""
    visits = []
    unavailable = []
    controls = []
    changes = []
    last = None
    previous = -1.0
    aboard = []
    names = set()
    for step in steps:
        name = step["step"]
        t = finite(step["elapsed"])
        if t < 0 or t <= previous or name in names:
            raise ValueError("Duplicate or unordered ride observation")
        names.add(name)
        previous = t
        commands = [c["op"] for c in step["args"]["actions"] if c["op"] != "wait"]
        if commands:
            controls.append(dict(step=name, commands=commands))
        value = step.get("reading")
        if not value or step.get("error") or step.get("status") or "aboard" not in value:
            unavailable.append(name)
            last = None
        else:
            riding = flag(value["aboard"])
            moving = flag(value["running"])
            if last:
                before, seated, underway = last
                change = []
                if seated != riding:
                    change.append("board" if riding else "leave")
                if underway != moving and seated and riding:
                    change.append("start" if moving else "stop")
                if change:
                    changes.append(dict(before=before, step=name, changes=change, commands=commands))
            last = (name, riding, moving)
        if last and last[1]:
            aboard.append(
                dict(
                    name=name,
                    time=t,
                    rider=position(value, "actor_"),
                    car=position(value, "car_"),
                    camera=position(value, ""),
                    running=flag(value["running"]),
                )
            )
            continue
        if aboard:
            visits.append(span(aboard))
            aboard = []
    if aboard:
        visits.append(span(aboard))
    return dict(
        inputs=controls, changes=changes, unavailable=unavailable, rides=visits, wheel=wheel_motion(steps)
    )


def transects(lines):
    """Expand first and last positions into evenly spaced world-space probes."""
    output = []
    names = set()
    for line in lines:
        label = line["name"]
        if not isinstance(label, str) or not label or label in names:
            raise ValueError("Missing or repeated station transect")
        names.add(label)
        a, b, ray = [list(map(finite, line[k])) for k in ("begin", "end", "delta")]
        number = line["count"]
        if type(number) is not int or not 2 <= number <= 96 or any(len(v) != 3 for v in (a, b, ray)):
            raise ValueError("Invalid transect")
        if math.dist(a, b) < 1e-5 or math.hypot(*ray) < 1e-5 or len(output) + number > 96:
            raise ValueError("Empty or excessive station probe set")
        for i in range(number):
            start = [x + (y - x) * i / (number - 1) for x, y in zip(a, b, strict=True)]
            output.append([f"{label}-{i}", *start, *ray])
    if not output:
        raise ValueError("No station transects")
    return output


def surfaces(lines, readings, arm):
    """Reconcile positions before grouping native hits or mesh intersections."""
    report = {}
    for expected, row in zip(transects(lines), readings, strict=True):
        name = expected[0].rsplit("-", 1)[0]
        hit = verify_ray(row, expected[0], expected[1:4], expected[4:], arm)
        entry = report.setdefault(name, dict(queries=0, hits=0, objects={}, height_m=[]))
        entry["queries"] += 1
        if hit is None:
            continue
        entry["hits"] += 1
        entry["height_m"].append(hit[0])
        key = row["object"] if arm == "vm" else str(int(row["ordinal"]))
        if arm == "vm" and row["flag_editable"] == "1":
            entry["editable_hits"] = entry.get("editable_hits", 0) + 1
        entry["objects"][key] = entry["objects"].get(key, 0) + 1
    return report


def station(root, turn, arm):
    path = root / "e05" / f"{turn:02d}" / arm
    files = json.loads((path / "result.json").read_bytes())["review"]["evidence_digest"]
    if "station/lines.json" not in files:
        return {}
    fetch = load_evidence(path, "e05", turn)
    report = surfaces(fetch("station/lines.json")["lines"], fetch("station/initial.csv"), arm)
    if "axles/lines.json" in files or "axles/initial.csv" in files:
        near = surfaces(fetch("axles/lines.json")["lines"], fetch("axles/initial.csv"), arm)
        for label, rows in near.items():
            name = "near-" + label
            if name in report:
                raise ValueError("Repeated near-side observation")
            report[name] = rows
    return report


def inspect(root, turn, arm):
    path = root / "e05" / f"{turn:02d}" / arm
    fetch = load_evidence(path, "e05", turn)
    report = {}
    for name in sorted(json.loads((path / "result.json").read_bytes())["review"]["evidence_digest"]):
        if not name.endswith("/touch.json"):
            continue
        book = fetch(name)
        if (book["slot"], book["arm"], book["turn"]) != ("e05", arm, turn):
            raise ValueError("Wrong town recording")
        tag = name.split("/")[0]
        for device in ("desktop", "portrait", "landscape"):
            steps = [s for s in book["steps"] if s["step"].startswith(device + "-")]
            if not steps:
                continue
            if tag.startswith("ride") or any("aboard" in (s.get("reading") or {}) for s in steps):
                report[tag + "/" + device] = summarize(steps)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--turn", type=int, choices=range(4, 11), default=4)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    readings = {a: inspect(HERE / "results", args.turn, a) for a in ("vm", "three")}
    platforms = {a: station(HERE / "results", args.turn, a) for a in readings}
    if args.json:
        print(json.dumps({"journeys": readings, "station": platforms}, indent=2, allow_nan=False))
        return
    print("Horizontal displacement between two observations taken aboard, in metres.")
    for arm, by_method in readings.items():
        for label, values in platforms[arm].items():
            print(arm, label, values["hits"], "hits of", values["queries"], "at", dict(values["objects"]))
        if not by_method:
            print(arm, "No recorded rides available")
        for key, row in by_method.items():
            print(
                arm, key, "·", len(row["rides"]), "sequences ·", len(row["unavailable"]), "missing readings"
            )
            for event in row["changes"]:
                print(" ", event["step"], event["changes"], "after", event["commands"] or "no input")
            if row["wheel"]:
                print("  Observed wheel and rod", row["wheel"])
            for ride in row["rides"]:
                interval = ride["simultaneous_displacement"]
                if not interval:
                    print("  No measured interval with the train switched on")
                else:
                    print(
                        f"  {interval['start']} to {interval['end']} · passenger {interval['passenger_m']:.2f} · car {interval['car_m']:.2f} · shared component {interval['common_m']:.2f} · {ride['samples']} samples aboard"
                    )
    print("Check inputs, vehicle geometry and the passenger’s seat in the source and images separately.")


if __name__ == "__main__":
    main()
