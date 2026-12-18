"""Recheck train travel in Brindle Vale and Alderbeck, including the control events.

These are longitudinal measurements for the two straight tracks. Values are
relative to the first seated observation. Check the station and in-game views
separately. A missing measurement gives zero confirmed travel, not a finding
that the vehicle was stationary.
"""

from pathlib import Path
import math
import runpy

HERE = Path(__file__).resolve().parent
checks = runpy.run_path(str(HERE / "audit_village.py"))
number = checks["number"]


def journey(rows, hosted):
    """Measure one continuous ride, keeping train and player positions separate."""
    seated = []
    previous = -1.0
    running = 0
    rendered = True
    in_car_view = True
    for p in rows:
        t = number(p["elapsed" if hosted else "seconds"])
        if t <= previous:
            raise ValueError("Non-increasing train times")
        previous = t
        aboard = number(p["ride"]) in (2, 3, 4) if hosted else p["boarded"] == "True"
        if not aboard:
            if seated:
                break
            continue
        if hosted:
            x, z = number(p["actor_x"]), number(p["actor_z"])
            camera = number(p["x"]), number(p["z"])
            rendered &= number(p["voxel"]) == 1 and number(p["mesh_count"]) == 0
            running += int(number(p["ride"]) == 3)
        else:
            x, z = number(p["x"]), number(p["z"])
            camera = number(p["camera_x"]), number(p["camera_z"])
            rendered &= (
                p["visible"] == "True" and number(p["triangles"]) > 0 and number(p["mesh_count"]) > 0
            )
            running += int(p["running"] == "True")
        if hosted or p["outside"] == "False":
            in_car_view &= math.dist((x, z), camera) < 0.1
        car, line = number(p["train_x"]), number(p["train_z"])
        seated.append((x, car, math.hypot(x - car, z - line)))
    passenger = train = gap = common = 0.0
    if seated:
        gap = max(row[2] for row in seated)
        passenger = abs(seated[-1][0] - seated[0][0])
        train = abs(seated[-1][1] - seated[0][1])
        if running and gap < 0.5 and in_car_view and rendered:
            common = min(passenger, train)
    return dict(
        samples=len(seated),
        running=running,
        passenger_m=passenger,
        train_m=train,
        largest_gap_m=gap,
        common_m=common,
    )


def guest(load, layout):
    tag = "keyboard" if layout == "desktop" else "ride"
    events = load(tag + "/touch.json")["steps"]
    rows = [r for r in load(tag + "/travel.csv") if r["step"].startswith(layout + "-")]
    reads = {s["step"]: s for s in events if s.get("reading")}
    for r in rows:
        seen = reads[r["step"]]["reading"]
        for key in ("actor_x", "actor_z", "x", "z", "train_x", "train_z", "ride", "voxel", "mesh_count"):
            if number(r[key]) != number(seen[key]):
                raise ValueError("Journey and guest reading differ")
    actions = []
    for key in ("board", "start-train", "get-off"):
        event = reads.get(layout + "-" + key, {})
        for a in event.get("args", {}).get("actions", []):
            if (layout == "desktop" and a.get("op") == "press" and a.get("key") == "e") or (
                layout != "desktop" and a.get("op") == "tap"
            ):
                actions.append(key)
    return actions, journey(rows, True)


def browser(load, layout, tag):
    folder = tag + "-" + layout + "/"
    rows = load(folder + "travel.csv")
    events = load(folder + "events.json")
    for p, q in zip(rows, load(folder + "route.csv"), strict=True):
        if p["frame"] != q["frame"] or any(
            number(p["camera_" + k]) != number(q[k]) for k in ("x", "y", "z")
        ):
            raise ValueError("Journey and drawn camera differ")
    actions = []
    for e in events:
        if e.get("press"):
            actions.append(e["press"])
        elif e.get("touch"):
            actions.append(e["control"])
    return actions, journey(rows, False)


def report(turn):
    root = HERE / "results/e04" / f"{turn:02d}"
    print(f"Request {turn}")
    for arm in ("vm", "three"):
        load = checks["evidence"](root / arm, "e04", turn)
        for layout in ("portrait", "landscape", "desktop"):
            if arm == "vm":
                actions, result = guest(load, layout)
            else:
                actions, result = browser(load, layout, "ride" if layout == "desktop" else "controls")
            print(
                f"{arm} {layout}    {result['samples']} onboard samples. "
                f"Passenger {result['passenger_m']:.2f} m, train {result['train_m']:.2f} m. "
                f"Maximum horizontal separation {result['largest_gap_m']:.2f} m. "
                f"Inputs {', '.join(actions)}."
            )


def main():
    for turn in (4, 5, 6, 7, 8, 9, 10):
        report(turn)


if __name__ == "__main__":
    main()
