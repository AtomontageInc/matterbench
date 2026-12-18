"""Reconcile both players' inputs, received positions and drawn characters on E03 and E04.

The saved viewpoints establish visibility. Agreement at sampled stops does not
measure network latency or guarantee continuous motion between those samples.
"""

from pathlib import Path
import math
import runpy

HERE = Path(__file__).resolve().parent
hunt = runpy.run_path(str(HERE / "audit_hunt.py"))
number = hunt["number"]


def pose(row, x="x", z="z"):
    return number(row[x]), number(row[z])


def movement(load, hosted, tag):
    """Check that the moving player alone used a stick between each pair of views."""
    records = load(tag + "/pair.json")["readings"]
    labels = [a["stage"] for a in records]
    start = "linked" if "linked" in labels else "start"
    i = labels.index(start)
    if labels[i + 1 : i + 5] != [f"peer-{n}" for n in range(1, 5)] or len(labels) != len(set(labels)):
        raise ValueError("Incomplete movement sequence")
    stops = records[i : i + 5]
    if any(number(a["wall_s"]) >= number(b["wall_s"]) for a, b in zip(stops, stops[1:])):
        raise ValueError("Non-increasing stop time")
    controls = []
    if hosted:
        steps = load(tag + "/guest.json")["steps"]
        marks = hunt["screen_map"](steps, "name")
        for stage in labels[i : i + 5]:
            first, last = marks[stage + "-1"], marks[stage + "-2"]
            if first >= last or any(s["request"]["actions"] for s in steps[first : last + 1]):
                raise ValueError("Input between paired captures")
            if [steps[k]["result"]["player"] for k in (first, last)] != [1, 2]:
                raise ValueError("Incorrect observer views")
    else:
        streams = [load(f"{tag}/player-{n}/events.json") for n in (1, 2)]
        if [events[0]["player"] for events in streams] != [1, 2]:
            raise ValueError("Unexpected player logs")
    for j in range(4):
        who = 1 if j < 2 else 2
        a, b = labels[i + j], labels[i + j + 1]
        if hosted:
            begin, end = marks[a + "-2"], marks[b + "-1"]
            if begin >= end:
                raise ValueError("Out of order captures")
            moves = [
                (s["request"]["player"], op)
                for s in steps[begin + 1 : end]
                for op in s["request"]["actions"]
            ]
            for _, move in moves:
                if (
                    move["op"] != "swipe"
                    or number(move["ms"]) <= 0
                    or math.dist(pose(move, "x", "y"), pose(move, "to_x", "to_y")) < 1
                ):
                    raise ValueError("Missing drag")
        else:
            moves = []
            for n, events in enumerate(streams, 1):
                marks = hunt["screen_map"](events, "tag")
                begin, end = marks[a], marks[b]
                if begin >= end:
                    raise ValueError("Out of order views")
                for event in events[begin + 1 : end]:
                    if "touch" in event or "control" in event:
                        raise ValueError("Unexpected action")
                    if "stick" in event:
                        x, y, u, v = map(number, event["stick"])
                        if (
                            number(event["held_ms"]) <= 0
                            or math.hypot(u - x, v - y) < 1
                            or not events[begin]["frame"] <= event["after"] < events[end]["frame"]
                        ):
                            raise ValueError("Mistimed or missing drag")
                        moves.append((n, event))
        if not moves or any(k != who for k, _ in moves):
            raise ValueError("Unexpected moving player")
        controls.append(len(moves))
    return stops, controls


def compare(samples, hosted):
    if len(samples) != 5:
        raise ValueError("Missing starting location or stop")
    roles = [number(samples[0][k]["role"]) for k in ("one", "two")]
    if sorted(roles) != [1, 2]:
        raise ValueError("Roles must differ")
    moved = []
    for j in range(4):
        mover, other = ("one", "two") if j < 2 else ("two", "one")
        before, now = samples[j : j + 2]
        if not hosted and now["relay"]["clients"] != 2:
            raise ValueError("Two connections required")
        if [number(now[k]["role"]) for k in ("one", "two")] != roles:
            raise ValueError("Role changed")
        actor = now[mover]
        observer = now[other]
        if not all(v == 1 for v in (actor["paired"], observer["paired"], observer["shared"])):
            raise ValueError("Unpaired")
        if math.dist(pose(observer), pose(before[other])) > 0.01:
            raise ValueError("Observer also moved")
        if observer["visible"] != 1 or number(observer["active"]) < 1:
            raise ValueError("No visible parts")
        if hosted:
            if (
                not 0 <= number(observer["native"]) <= number(observer["parts"])
                or not number(observer["active"]) <= number(observer["parts"])
                or number(observer["meshes"]) != 0
            ):
                raise ValueError("Unexpected visitor construction")
        elif (
            observer["in_frame"] != 1
            or number(observer["meshes"]) < number(observer["active"])
            or max(abs(number(observer[k])) for k in ("screen_x", "screen_y", "screen_z")) > 1
        ):
            raise ValueError("Other player outside camera")
        actual = pose(actor)
        received = pose(observer, "rx", "rz")
        drawn = pose(observer, "x_peer", "z_peer")
        moved.append(
            dict(
                native=number(observer["native"]) if hosted else None,
                actor=actual,
                received=received,
                drawn=drawn,
                active=number(observer["active"]),
                received_error=math.dist(actual, received),
                drawn_error=math.dist(actual, drawn),
            )
        )
    return moved


def spans(steps):
    return [
        dict(player=n + 1, **{k: math.dist(pair[0][k], pair[1][k]) for k in ("actor", "received", "drawn")})
        for n, pair in enumerate([steps[:2], steps[2:]])
    ]


def walker_bodies(load, tag, samples):
    """Match both named sets of moving body parts to independent server observations."""
    expected = {"Face", "Jacket"} | {
        limb + side for limb in ("Sleeve", "Thigh", "Shin", "Boot") for side in "LR"
    }
    result = []
    for step in samples[1:]:
        rows = load(f"{tag}/{step['stage']}-bodies.csv")
        index = {row["part"]: row for row in rows}
        if len(index) != len(rows) or len(index) != 2 * len(expected):
            raise ValueError("Missing or repeated walker part")
        current = {}
        for i, name in enumerate(("Sun", "Moon"), 1):
            prefix = f"Vale {name} Walker "
            parts = [index[prefix + part + " V4x1"] for part in sorted(expected)]
            jacket = index[prefix + "Jacket V4x1"]
            (other,) = [step[k] for k in ("one", "two") if step[k]["role"] != i]
            visible = other["visible"] == 1
            if len(parts) != number(other["parts"]):
                raise ValueError("Different client and server part counts")
            current[name] = dict(
                active=sum(number(p["active"]) == 1 for p in parts),
                editable=sum(
                    all(number(p[f]) == 1 for f in ("volume", "nonempty", "editable")) for p in parts
                ),
                meshes=sum(number(p["meshes"]) for p in parts),
                position=pose(jacket),
                difference_m=math.dist(pose(jacket), pose(other, "x_peer", "z_peer")) if visible else None,
            )
        result.append(current)
    return result


def crest_hits(load, tag="crest-check"):
    """Match the 18 token casts to the initial queries, then identify the bodies on repeat."""
    first = [r for r in load("tokens/relics.csv") if r["group"].endswith("-token")]
    plan = load(tag + "/plan.json")["rays"]
    rows = load(tag + "/replay.csv")
    if len(first) != 18 or len(plan) != 18 or len(rows) != 180:
        raise ValueError("Unexpected token probe count")
    for j, (r, p) in enumerate(zip(first, plan, strict=True)):
        kind = "sun-token" if j < 9 else "moon-token"
        if r["group"] != kind or p[:2] != ["tokens", kind + "-" + str(j % 9)]:
            raise ValueError("Wrong pickup or sequence")
        expected = [number(r[key]) for key in ("x", "y", "z", "dx", "dy", "dz")]
        if len(p) != 8 or math.dist(expected, list(map(number, p[2:]))) > 1e-5:
            raise ValueError("Token sample moved")
    summary = {"Sun": [], "Moon": []}
    clock = -math.inf
    for i in range(10):
        group = rows[i * 18 : (i + 1) * 18]
        t = number(group[0]["time"])
        if t <= clock:
            raise ValueError("Repeated sample time")
        clock = t
        for name in summary:
            summary[name].append(0)
        for j, r in enumerate(group):
            name = "Sun" if j < 9 else "Moon"
            if number(r["time"]) != t or int(r["sample"]) != i or [r["route"], r["group"]] != plan[j][:2]:
                raise ValueError("Mismatched cast")
            if r["object"]:
                if (
                    r["object"] != f"Vale {name} Crest V4x1"
                    or number(r["editable"]) != 1
                    or number(r["kind"]) != 3
                ):
                    raise ValueError("Unexpected token surface")
                if not 0 <= number(r["distance"]) <= abs(number(plan[j][-1])):
                    raise ValueError("Outside ray")
                summary[name][-1] += 1
            elif r["kind"] != "0" or r["hit_y"]:
                raise ValueError("Unidentified hit")
    return summary


def single_press(log, start, end, control, label):
    marks = hunt["screen_map"](log, "tag")
    i, j = marks[start], marks[end]
    gestures = [k for k in range(i + 1, j) if "stick" in log[k] or "touch" in log[k]]
    if len(gestures) != 1:
        raise ValueError("Expected one touch")
    t = gestures[0]
    event = log[t]
    area = log[t - 1]
    if not (
        event.get("control") == area.get("name") == control
        and label in event["label"]
        and area["unobscured"] is True
        and area["after"] == event["after"]
        and log[i]["frame"] <= event["after"] < log[j]["frame"]
    ):
        raise ValueError("Unexpected action or timing")
    x, y = map(number, event["touch"])
    for v, name, extent in [(x, "x", "width"), (y, "y", "height")]:
        lower = number(area["box"][name])
        if not lower < v < lower + number(area["box"][extent]):
            raise ValueError("Touch outside control")


def wave(load, tag="wave"):
    """Read both shoulder angles after taps in a separate, unscored session."""
    rows = load(tag + "/pair.json")["readings"]
    steps = {r["stage"]: r for r in rows}
    if len(rows) != len(steps) or any(row["relay"]["clients"] != 2 for row in rows):
        raise ValueError("Unexpected wave session")
    result = []
    for i, watcher in enumerate(["two", "one"], 1):
        actor = "one" if i == 1 else "two"
        events = load(f"{tag}/player-{i}/events.json")
        if events[0]["player"] != i:
            raise ValueError("Wrong player")
        labels = [f"{label}-{i}" for label in ("before", "wave", "after")]
        single_press(events, labels[0], labels[1], "#wave", "Wave")
        a, b, c = [steps[k] for k in labels]
        if not number(a["wall_s"]) < number(b["wall_s"]) < number(c["wall_s"]):
            raise ValueError("Wave order")
        if not all(r[actor]["paired"] and r[watcher]["paired"] for r in [a, b, c]):
            raise ValueError("Lost connection")
        states = [step[watcher] for step in (a, b, c)]
        result.append(
            dict(
                player=i,
                control=bool(a[actor]["wave_control"]),
                sent=bool(b[actor]["wave_sent"]),
                waving=[r["waving"] for r in states],
                elbow=[number(r["elbow"]) for r in states],
                shoulder=[number(r["hand"]) for r in states],
                on_screen=[r["in_frame"] and r["visible"] and number(r["active"]) > 0 for r in states],
            )
        )
    return result


def shared_train(load, tag="wave"):
    rows = load(tag + "/pair.json")["readings"]
    by_id = {s["stage"]: s for s in rows}
    journeys = []
    for i in [1, 2]:
        log = load(f"{tag}/player-{i}/events.json")
        single_press(log, f"platform-{i}", f"board-{i}", "#action", "Board train")
        previous = "board-2" if i == 1 else "arrive-1"
        single_press(log, previous, f"start-{i}", "#action", "Start train")
        single_press(log, "arrive-2" if i == 1 else "left-1", f"left-{i}", "#leave", "Leave train")
        journey = []
        for stage in ("start", "ride", "arrive"):
            row = by_id[f"{stage}-{i}"]
            both = [row[side] for side in ("one", "two")]
            if row["relay"]["clients"] != 2 or not all(r["riding"] for r in both):
                raise ValueError("Expected both riders")
            journey.append(
                dict(
                    moving=[r["moving"] for r in both],
                    trip=[number(r["trip"]) for r in both],
                    x=[number(r["train_x"]) for r in both],
                    time=[number(r["trip_time"]) for r in both],
                )
            )
        journeys.append(journey)
    return journeys


def separate_trains(load, tag="trains"):
    """Match the two Start taps to each guest's train and view of the other player."""
    rows = load(tag + "/pair.json")["readings"]
    by_id = {s["stage"]: s for s in rows}
    steps = load(tag + "/guest.json")["steps"]
    marks = hunt["screen_map"](steps, "name")
    if len(rows) != len(by_id):
        raise ValueError("Repeated train observation")
    if not {"board-2", "settled", "caught-up", "leave-2"}.issubset(by_id):
        raise ValueError("Incomplete train observations")
    for player, key, previous in [(1, "one", "board-2"), (2, "two", "settled")]:
        for before, action, after, service in [
            (f"platform-{player}", "board", f"board-{player}", 1),
            (previous, "start-rail", f"start-rail-{player}", 2),
            ("caught-up" if player == 1 else "leave-1", "leave", f"leave-{player}", 3),
        ]:
            k = marks[f"press-{action}-{player}"]
            req = steps[k]["request"]
            source = by_id[before][key]
            if not (
                marks[before + "-2"] < k < marks[after + "-1"]
                and req["player"] == player
                and source["service"] == service
                and source["service_visible"] == 1
            ):
                raise ValueError("Unexpected action")
            if [r["op"] for r in req["actions"]] != ["tap"]:
                raise ValueError("Missing train tap")
            w, h = steps[k]["result"]["canvas"]
            target = (
                number(source["ax"]) * w / number(source["width"]),
                number(source["ay"]) * h / number(source["height"]),
            )
            x, y = pose(req["actions"][0], "x", "y")
            if not 0 < x < w or not 0 < y < h or math.dist((x, y), target) > 1:
                raise ValueError("Tap missed the train control")
    result = {}
    for label in ["board-2", "settled", "caught-up", "leave-2"]:
        r = by_id[label]
        if not all(r[k]["paired"] == 1 and r[k]["shared"] == 1 for k in ("one", "two")):
            raise ValueError("Unpaired")
        result[label] = [
            [number(r[k][field]) for k in ("one", "two")] for field in ("train_x", "x", "rx", "ride")
        ]
    return result


def report(slot, turn, arm, tag="hunt"):
    directory = HERE / "results" / slot / f"{turn:02d}" / arm
    hosted = arm == "vm"
    load = hunt["checks"]["evidence"](directory, slot, turn)
    samples, drags = movement(load, hosted, tag)
    steps = compare(samples, hosted)
    delta = spans(steps)
    print(f"{slot.upper()} request {turn} {arm} with {drags} movement gestures at four stops.")
    for s in delta:
        print(
            f"  Player {s['player']} moved {s['actor']:.3f} m. Other client received {s['received']:.3f} m and drew {s['drawn']:.3f} m."
        )
    print("  Largest horizontal difference from the player, in metres")
    print(
        "    Received",
        max(s["received_error"] for s in steps),
        "drawn",
        max(s["drawn_error"] for s in steps),
    )
    if hosted:
        print("  Parts with a client volume handle", [int(s["native"]) for s in steps])
        if slot == "e04":
            print("  Identified hits per nine rays, ten later samples", crest_hits(load))
            bodies = walker_bodies(load, tag, samples)
            print("  Server volumes, Sun and Moon jacket differences from the guest observations", bodies)
    if slot == "e04" and turn in (9, 10):
        if hosted:
            if turn == 10:
                first = load("trains/pair.json")["readings"]
                steps = load("trains/guest.json")["steps"]
                print(
                    "  First supplementary ride stopped before boarding.",
                    len(steps),
                    "actions. Recorded stages",
                    [s["stage"] for s in first],
                )
            print(
                "  Supplementary ride. Train X, player X, received partner X and local ride state",
                separate_trains(load, "trains-b" if turn == 10 else "trains"),
            )
        else:
            print("  Supplementary arm gestures", wave(load))
            print("  Two passengers on the local relay", shared_train(load))
    return steps, delta


if __name__ == "__main__":
    for turn in (9, 10):
        report("e03", turn, "vm", "visitors-b" if turn == 10 else "hunt")
        report("e03", turn, "three")
    report("e04", 9, "vm")
    report("e04", 9, "three")
    report("e04", 10, "vm", "hunt")
    report("e04", 10, "three", "hunt")
