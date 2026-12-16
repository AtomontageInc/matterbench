"""Separate two clients ending apart from each seeing the other move."""

from pathlib import Path

from . import study
from .browser import peer_move
from .core import digest, ident, read, write


def verify_motion(trace):
    """Check both local inputs and peer coordinates in an independently replayed snapshot."""
    starts = trace["origins"]
    ends = trace["endpoints"]
    seen = trace["replicas"]
    spawn = trace["spawn"]
    tests = trace["attempts"]
    if (
        trace["rule"] != "reciprocal-v2"
        or starts != [spawn, spawn]
        or len(ends) != 2
        or len(seen) != 2
        or trace["endpoint_only"] != (ends[0] != ends[1] and ends == seen)
        or len(tests) != (2 if trace["synchronized"] else 0)
    ):
        raise ValueError("Check original client positions and synchronized reset")
    offsets = {"a": (-0.5, 0), "d": (0.5, 0), "w": (0, -0.5), "s": (0, 0.5)}
    for trial, order in zip(tests, ("adws", "daws")):
        keys = trial["keys"]
        end = trial["to"]
        if trial["from"] != spawn or not keys or not order.startswith(keys):
            raise ValueError("Check input order and starting point")
        dx, dz = offsets[keys[-1]]
        if end == spawn:
            if keys != order:
                raise ValueError("Missing direction after a blocked move")
        elif end[0] != spawn[0] + dx or end[2] != spawn[2] + dz or abs(end[1] - spawn[1]) >= 0.305:
            raise ValueError("Replayed client position disagrees with input")
    if trace["passed"] != (len(tests) == 2 and all(peer_move(row) for row in tests)):
        raise ValueError("Reciprocal movement verdict disagrees with the two clients")
    return trace["endpoint_only"] and spawn in ends


def indexed(rows, key, label):
    result = {}
    for item in rows:
        k = item["run"], item["turn"]
        if k in result:
            raise ValueError("Duplicate " + label)
        result[k] = item.get(key)
    return result


def review(runs, audits, transitions):
    by_turn = indexed((row for a in audits for row in a["snapshots"]), "peer_motion", "replay")
    before = indexed(transitions, "before_peer_motion", "edit")
    cases = []
    for r in sorted(runs, key=lambda r: r["id"]):
        c = r["configuration"]
        if (
            c["task"] not in ("evolving", "treasure")
            or c["environment"] != "threejs"
            or c["track"] != "controlled"
        ):
            continue
        key = ident(r["id"])
        group = "control" if r["kind"] == "fixture" else "field" if c["variant"] == "field-v1" else "pilot"
        for n in (8, 9, 10) if c["task"] == "evolving" else (1,):
            prior = n == 8
            step = r["steps"][n - 1] if n <= len(r["steps"]) else None
            if step and step["turn"] != n:
                raise ValueError("Wrong saved turn for " + key)
            raw = None if prior else study.state(step["grade"] if step else None, "join")
            motion = before.get((key, 9)) if prior else by_turn.get((key, n))
            if motion is None:
                if raw in ("pass", "fail") or (
                    prior
                    and step
                    and all(
                        step["grade"]["execution"].get(k) is True
                        for k in ("build", "runtime", "render", "connection")
                    )
                    and (key, 9) in before
                ):
                    raise ValueError(f"Missing peer recheck for {key} turn {n}")
                stationary = None
                status = "unobserved"
            else:
                stationary = verify_motion(motion)
                status = "pass" if motion["passed"] else "fail"
                if raw is not None and (raw != status or (raw == "pass") != motion["endpoint_only"]):
                    raise ValueError(f"Review a changed multiplayer verdict for {key} turn {n}")
            cases.append(
                {
                    "run": key,
                    "turn": n,
                    "task": c["task"],
                    "group": group,
                    "model": c["model"],
                    "seed": c.get("sample_seed"),
                    "prior": prior,
                    "source_sha256": step["source_sha256"] if step else None,
                    "recorded": raw,
                    "replayed": status,
                    "stationary_at_endpoint_pass": stationary,
                    "motion": motion,
                }
            )
    return cases


def csv_rows(cases):
    for case in cases:
        t = case["motion"]
        for i in range(2):
            move = t["attempts"][i] if t and t["attempts"] else None
            yield {
                **{k: v for k, v in case.items() if k != "motion"},
                "client": i + 1,
                "original_keys": ("AAAA", "DDDD")[i],
                "original_start": t["origins"][i] if t else None,
                "original_end": t["endpoints"][i] if t else None,
                "original_replica": t["replicas"][i] if t else None,
                "synchronized": t["synchronized"] if t else None,
                "replay_keys": move["keys"].upper() if move else None,
                "from": move["from"] if move else None,
                "to": move["to"] if move else None,
                "seen_before": move["seen_before"] if move else None,
                "seen_after": move["seen_after"] if move else None,
                "observed_movement": peer_move(move) if move else None,
            }


def publish(path, data):
    reports = read(Path("docs/independent-audits.json"))
    cases = review(data["runs"], reports, data["transitions"])
    groups = []
    for cohort in ("field", "pilot", "control"):
        for task in ("treasure", "evolving"):
            turns = [1] if task == "treasure" else [8, 9, 10]
            for turn in turns:
                group = [
                    r for r in cases if r["group"] == cohort and r["task"] == task and r["turn"] == turn
                ]
                if not group:
                    continue
                groups.append(
                    {
                        "group": cohort,
                        "task": task,
                        "turn": turn,
                        "n": len(group),
                        "original": sum(r["recorded"] == "pass" for r in group) if turn != 8 else None,
                        "stationary": sum(r["stationary_at_endpoint_pass"] is True for r in group),
                        "replayed": study.counts((r["replayed"] for r in group), study.STATES),
                    }
                )
    sample = next(
        r
        for r in cases
        if r["group"] == "field" and r["turn"] == 9 and r["model"] == "qwen3-4b" and r["seed"] == 754
    )
    key = sample["run"]
    cohort = [r for r in cases if r["run"] == key]
    if (
        len(cohort) != 3
        or any(r["replayed"] != "pass" or not r["stationary_at_endpoint_pass"] for r in cohort)
        or sample["motion"]["endpoints"] != [[0, 0, 3], [1.5, 0, 3]]
        or [a["keys"] for a in sample["motion"]["attempts"]] != ["ad", "d"]
        or any(a["to"] != [0.5, 0, 3] for a in sample["motion"]["attempts"])
    ):
        raise ValueError("Check the two-client example before publishing")
    for r in cohort:
        folder = path / "data" / key / "steps" / f"{r['turn']:02}" / "attempt-1"
        if digest((folder / "world.json").read_bytes()) != r["source_sha256"]:
            raise ValueError("Wrong saved town for the peer example")
        if r["prior"]:
            continue
        trace = read(folder / "observation.json")["trace"]
        start = next(
            i
            for i, row in enumerate(trace)
            if row["action"] == "aaaa" and trace[i + 1]["action"] == "replica"
        )
        a, b, c, d = trace[start : start + 4]
        if (
            [c["action"], d["action"]] != ["dddd", "replica"]
            or [a["pos"], c["pos"]] != r["motion"]["endpoints"]
            or [b["peer"], d["peer"]] != r["motion"]["replicas"]
        ):
            raise ValueError("Original and repeated two-client paths disagree")
    result = {"groups": groups, "sample": sample}
    data["peer_review"] = result
    write(path / "field/peer-motion.json", {**result, "cases": cases})
    write(path / "field/peer-motion.csv", study.csv_text(list(csv_rows(cases))))


def report(data):
    from .articles import article
    from .field_article import table, links

    review_data = data["peer_review"]
    example = review_data["sample"]
    run = ident(example["run"])
    root = "../data/" + run + "/steps/09/attempt-1/"
    trace = example["motion"]
    names = {"field": "Field study", "control": "Authored", "pilot": "Pilot models"}
    titles = {"treasure": "Treasure", "evolving": "Town"}
    rows = []
    for group in review_data["groups"]:
        previous = group["turn"] == 8
        after = group["replayed"]
        rows.append(
            (
                names[group["group"]],
                titles[group["task"]],
                f"{group['turn']} (prior)" if previous else group["turn"],
                group["n"],
                "—" if previous else group["original"],
                "—" if previous else group["stationary"],
                after["pass"],
                after["fail"],
                after["unobserved"],
            )
        )

    def coordinates(value):
        return "(" + ", ".join(str(x) for x in value) + ")"

    comparison = []
    for i, move in enumerate(trace["attempts"]):
        comparison.append(
            (
                "Original",
                i + 1,
                ("A × 4", "D × 4")[i],
                coordinates(trace["origins"][i]),
                coordinates(trace["endpoints"][i]),
                coordinates(trace["replicas"][i]),
            )
        )
    for i, move in enumerate(trace["attempts"]):
        comparison.append(
            (
                "Recheck",
                i + 1,
                " then ".join(move["keys"].upper()),
                coordinates(move["from"]),
                coordinates(move["to"]),
                coordinates(move["seen_after"]),
            )
        )
    body = f"""<figure><img src="{root}overview.png" width="960" height="600" alt="Overhead view of the ninth town build">
    <figcaption>Evolving World · Qwen3 4B · Seed 754 · Turn 9</figcaption></figure>
    {links((root + "play.html", "Play turn nine"), ("../index.html#history/" + run + "/9-join", "Read the original evidence"), (root + "observation.json", "Input trace"))}
    <h2>What happened on the first step?</h2>
    <p>The first player stayed at the starting point after four taps to the left. The second player moved 1.5 metres right. Both pages showed the correct positions. The original rule accepted that result because the two final positions differed.</p>
    <p>After resetting, we tested each client in turn. On the first page A was blocked, so we tried D. On the second page we started with D. Each client moved half a metre right. The other page recorded the change each time. The two players ended at the same location.</p>
    {table("Positions in metres · X, Y, Z", ("Test", "Player", "Keys", "Start", "End", "End seen by other page"), comparison)}
    <p>The town also passed this test on turns eight and ten. Players could already see one another move before the ninth request. That counts as an existing capability. Both players collecting an item is a separate requirement.</p>
    <h2>Did any scores change?</h2>
    <p>The movement replay confirmed the recorded join decisions. “One stationary” counts original passes where one player ended at the starting point. Each town has a row for turn nine and turn ten. We also tested turn eight with turn nine’s requirements to measure prior behavior. Those prior checks have no original grade.</p>
    {table("Scheduled opportunities, including missing observations", ("Group", "Task", "Turn", "Total", "Original passes", "One stationary", "Retest passes", "Fails", "Unobserved"), rows)}
    <p>We ran both pages in a single browser profile. The shared player provides local messaging when a model enables cooperation. We read the reciprocal positions on the avatar objects. The test does not show whether a person can see the other avatar from the camera, whether Internet guests can join or how well a real network would behave.</p>
    <h2>Try a blocked first step</h2>
    <p>In the authored control, a wall stops the first player moving left. Open a second player from the same world and try moving right on each page. The second check allows another direction only when the earlier key failed to move the avatar.</p>
    {links(("../index.html#validation/treasure-blocked-left", "Play the control"), ("../PEER_REVIEW.md", "Recheck procedure"), ("peer-motion.csv", "Two rows per scene"), ("peer-motion.json", "All observations"), ("index.html#edits", "Town results"))}
    """
    return article(
        "Did both players move?",
        "Multiplayer recheck · Controlled worlds",
        "Two players can end up in different places even if only one moved. We checked what each page actually received when the other player took a step.",
        body,
        data,
    )
