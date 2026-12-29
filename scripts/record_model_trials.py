"""Reconcile the published model sample with original Astra observations and optional local creator records.

This command is read-only. It never imports creator code, launches an editor or sends
a prompt. The public check needs the repository. --lab adds the operator's private
event streams, checks, receipts and workspace manifests without printing their content.
"""

import argparse
from collections import Counter
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from matterbench import model_trials as m  # noqa: E402


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def lines(path):
    with path.open("rb") as f:
        return [json.loads(v) for v in f if v.strip()]


def fingerprint(files):
    return m.digest(json.dumps(files, sort_keys=True, separators=(",", ":")).encode())


def tree(root):
    records = {}
    m.require(root.is_dir(), "Missing observations")
    for f in root.rglob("*"):
        m.require(not f.is_symlink(), "Unexpected evidence link")
        if f.is_file():
            records[f.relative_to(root).as_posix()] = sha(f)
    return records


def brief(content):
    result, count = re.subn(
        rb"beginning at \d{4}-\d\d-\d\d [0-9:]+ UTC and ending at \d{4}-\d\d-\d\d [0-9:]+ UTC",
        b"[time window]",
        content,
    )
    m.require(count == 1, "Expected exactly one time window")
    return m.digest(result)


def anchor(key, row):
    base = ROOT / "phase2/results" / key / "01/vm"
    m.require(
        sha(base / "prompt.txt") == row["prompt_sha256"] == read(base / "session.json")["prompt_sha256"],
        "Astra prompt changed",
    )
    m.require(
        brief((base / "prompt.txt").read_bytes()) == m.BRIEFS[row["task"]], "Different shared request"
    )
    screens = {"desktop": [1280, 720], "portrait": [390, 714], "landscape": [459, 338]}
    for name, image in m.GUESTS[key].items():
        device = image["step"].split("-")[0]
        location = "guest/touch.json" if device == "desktop" else "phone/touch.json"
        source = base / location
        m.require(
            sha(source) + "  " + location in (base / "sha256.txt").read_text().splitlines(),
            "Guest record changed",
        )
        guest = read(source)
        m.require(guest["arm"] == "vm" and guest["slot"] == key and guest["turn"] == 1, "Wrong guest")
        (step,) = [v for v in guest["steps"] if v["step"] == image["step"]]
        m.require(
            step["sha256"] == image["sha256"]
            and step["args"]["wait_ms"] == image["wait_ms"] >= 2000
            and step["device"] == device
            and step["canvas"] == screens[device]
            and (device == "desktop" or any("x2" in action for action in step["args"]["actions"])),
            "Changed viewpoint",
        )
        m.checked(m.DEFAULT, f"media/vm/{key}/{name}", image["sha256"])


def check_input(step, observed):
    """Rebuild the public gesture and hold time from the signed-out guest request."""
    gestures = [
        a for a in step["request"].get("actions", []) if a["op"] in {"tap", "click", "swipe", "move"}
    ]
    actions = step["request"].get("actions", [])
    keys = [a["key"] for a in actions if a["op"] == "down"]
    m.require(len(gestures) <= 1 and (not keys or not gestures), "Ambiguous control event")
    gesture = gestures[0] if gestures else {}
    op = "-".join(keys) or gesture.get("op", "observe")
    if any(a["op"] in ("mouseDown", "mouseUp") for a in actions):
        sequence = [a["op"] for a in actions]
        click = sequence == ["move", "mouseDown", "wait", "mouseUp"] and actions[2]["ms"] == 310
        drag = (
            sequence == ["mouseDown", "wait", "move", "wait", "mouseUp"]
            and [actions[1]["ms"], actions[3]["ms"]] == [160, 190]
            and actions[2]["steps"] == 19
        )
        m.require(observed["device"] == "desktop" and (click or drag), "Different desktop pointer gesture")
        op = "drag" if drag else "click"
    duration = sum(a.get("ms", 0) + a.get("hold_ms", 0) for a in actions)
    fingers = 2 if "x2" in gesture else int(op in {"tap", "swipe"})
    m.require(
        observed["input"] == op
        and observed["fingers"] == str(fingers)
        and observed["hold_ms"] == str(duration)
        and observed["input_error"] == str(int(bool(step.get("error"))))
        and all(
            observed["input_" + k] == str(gesture.get(k, ""))
            for k in ("x", "y", "to_x", "to_y", "x2", "y2", "to_x2", "to_y2")
        ),
        "Different player input",
    )


def compare_server_objects(checks, row, comparison, directory):
    """Treat the recovered FPS hierarchy as a measured change, separate from the voxel inventory."""
    before = read(checks / "audit/inventory.json")
    after = read(directory / "inventory.json")
    if row["id"] != "sonnet-lighthouse":
        return before == after
    extra = comparison["object_change"]
    tree = checks / extra["evidence"]
    m.require(
        tree.parent == checks
        and re.fullmatch(r"tree-\d+", tree.name)
        and sha(tree / "active.json") == extra["sha256"]
        and read(tree / "version-1.json") == comparison["to"]
        and comparison["scope"] == "hosted geometry only",
        "Missing recovery inventory",
    )
    active = read(tree / "active.json")
    group = [o for o in active if o["n"] == "FPS Game" or "FPS Game" in o["parents"]]
    report = row["host_recheck"]
    return (
        after == {**before, "objects": 77}
        and before["objects"] == extra["creation"] == report["created_objects"] == 71
        and len(active) == extra["playback"] == report["recovered_objects"] == 77
        and sum(o["m"] for o in active) == before["mesh"]
        and sum(o["v"] for o in active) == before["voxel_components"]
        and sorted(o["n"] for o in group) == report["active_fps_group"] == extra["hierarchy"]
        and sum(o["m"] for o in group) == report["group_meshes"] == extra["hierarchy_meshes"] == 0
        and sum(o["v"] for o in group) == report["group_volumes"] == extra["hierarchy_volumes"] == 0
        and all(not read(f / "private/state.json")["locked"] for f in (checks / "audit", directory))
    )


def check_guest_receipts(directory, readings):
    # Compare the per-input records with the same project's native tool responses.
    receipts = {}
    for entry in sorted((directory / "readouts").glob("*.json")):
        request = read(entry)
        params = request["request"]["params"]
        if params.get("name") != "run_lua" or params["arguments"].get("target") != "client":
            continue
        m.require(
            params["arguments"]["code"] == (directory / "probes/observer.lua").read_text(),
            "Changed observer",
        )
        answer = request["result"]["result"]["content"][0]["text"]
        body = json.loads(answer)["result"]
        if isinstance(body, str):
            body = json.loads(body)
        if body.get("error"):
            continue
        sample = json.loads(body["result"][0])
        receipts.setdefault(sample["frame"], []).append(sample)
    m.require(all(r in receipts.get(r["frame"], []) for r in readings), "Missing guest receipt")


def camera_table(checks):
    """Only guest pose numbers, public build labels and camera checks leave the lab."""
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(m.CAMERA_FIELDS)
    records = sorted(checks.glob("*/visitor.jsonl"), key=lambda f: lines(f)[0]["start"])
    for f in records:
        sequence = lines(f)
        readings = []
        transport = {}
        trace = f.parent / "control.jsonl"
        if trace.is_file():
            for entry in lines(trace):
                transport.setdefault(entry["seq"], {})[entry["where"]] = entry
        for record in sequence:
            if not record.get("reading"):
                continue
            data = json.loads(record["reading"])
            if "clientVersion" in data:
                m.require(
                    data["clientVersion"] == m.CINDER_GUEST
                    and data["clientHash"] == m.BUILDS["80.0.21965"],
                    "Changed client patch",
                )
                readings.append(data)
            elapsed = ""
            if record["request"]["device"] != "desktop" and record["request"]["actions"]:
                segment = transport[int(record["tag"].split("-")[0])]
                m.require(
                    segment["request"]["actions"] == record["request"]["actions"],
                    "Inconsistent gesture trace",
                )
                elapsed = segment["release"]["t"] - segment["request"]["t"]
            writer.writerow(
                [
                    f.parent.name,
                    record["tag"],
                    data["frame"],
                    data.get("clientVersion", ""),
                    *(
                        int(data[key]) if key in data else ""
                        for key in (
                            "activeCinder",
                            "activeCinderObject",
                            "playCinder",
                            "starter",
                            "edit",
                            "inputAllowed",
                        )
                    ),
                    *(round(v, 6) for v in data["displayPos"] + data["displayAxis"]),
                    elapsed,
                ]
            )
        if readings:
            check_guest_receipts(f.parent, readings)
    return stream.getvalue().encode()


def jump_table(checks):
    """Match the read started during each press to the guest and its browser timestamps."""
    s = io.StringIO()
    w = csv.writer(s, lineterminator="\n")
    w.writerow(
        "session event from_down_ms to_reply_ms held_ms before_frame sample_frame after_frame x feet_y z camera_y camera_offset axis_offset active play edit".split()
    )
    for directory in sorted(checks.glob("supp-air-*")):
        visits = lines(directory / "visitor.jsonl")
        trace = lines(directory / "control.jsonl")
        early = lines(directory / "midair.jsonl") if (directory / "midair.jsonl").exists() else []
        check_guest_receipts(directory, [v["camera"] for v in early if "camera" in v])
        labels = [i + 1 for i, r in enumerate(visits) if r["tag"].endswith("-tap-jump")]
        m.require([r["seq"] for r in early] == labels, "Missing in-flight observation")
        for sample in early:
            i = sample["seq"]
            event = visits[i - 1]
            times = {r["where"]: r["t"] for r in trace if r["seq"] == i}
            a = json.loads(visits[i - 2]["reading"])
            b = json.loads(event["reading"])
            down = times["touchStart"]
            if "camera" not in sample:
                m.require("start" not in sample, "Lost midair camera")
                continue
            c = sample["camera"]
            m.require(
                sample["down"] == down
                and sample["before"] == a["frame"]
                and c["clientHash"] == m.BUILDS["80.0.21965"]
                and c["clientVersion"] == m.CINDER_GUEST
                and c["touch"]
                and not c["overview"]
                and event["start"] <= sample["start"] <= sample["end"] <= event["end"],
                "Different phone jump observation",
            )
            w.writerow(
                [
                    directory.name,
                    event["tag"],
                    round(sample["start"] * 1000 - down),
                    round(sample["end"] * 1000 - down),
                    times["touchEnd"] - down,
                    a["frame"],
                    c["frame"],
                    b["frame"],
                    *[
                        round(v, 6)
                        for v in (
                            c["x"],
                            c["y"],
                            c["z"],
                            c["camera"][1],
                            math.dist(c["camera"], c["own"]),
                            math.dist(c["axis"], c["ownAxis"]),
                        )
                    ],
                    int(c["active"]),
                    int(c["play"]),
                    int(c["edit"]),
                ]
            )
    return s.getvalue().encode()


def check_tables(checks, row):
    """Relate published measurements to the retained operator files, not just their manifest."""
    for name, recorded in row["measurements"].items():
        file = name.removeprefix(row["id"] + "-")
        if file == "jump.csv":
            m.require(
                row["id"] == "fable-lighthouse" and m.digest(jump_table(checks)) == recorded,
                "Different phone jump readings",
            )
            continue
        if file == "cameras.csv":
            m.require(
                row["id"] == "sonnet-lighthouse" and m.digest(camera_table(checks)) == recorded,
                "Changed active camera observations",
            )
            continue
        if file == "visits.csv":
            with (m.DEFAULT / name).open() as f:
                public = {(s["session"], s["event"]): s for s in csv.DictReader(f, strict=True)}
            for record in checks.glob("*/visitor.jsonl"):
                if row["id"].startswith("fable-"):
                    check_guest_receipts(
                        record.parent, [json.loads(e["reading"]) for e in lines(record) if e.get("reading")]
                    )
                for step in lines(record):
                    observed = public.pop((record.parent.name, step["tag"]))
                    check_input(step, observed)
                    m.require(
                        step["request"]["device"] == observed["device"]
                        and step["request"]["wait_ms"] == int(observed["wait_ms"])
                        and step.get("frame_sha256", "") == observed["frame_sha256"],
                        "Different device, settling time or guest frame",
                    )
                    if observed["frame_sha256"]:
                        m.require(
                            sha(record.parent / (step["tag"] + ".jpg")) == observed["frame_sha256"],
                            "Different visitor image",
                        )
                    if step.get("reading"):
                        reading = json.loads(step["reading"])
                        mode = reading.get("mode", "overview" if reading.get("overview") else "walk")
                        m.require(
                            observed["view"] == mode
                            and int(observed["frame"]) == reading["frame"]
                            and all(
                                abs(float(observed[col]) - float(reading[key])) <= 0.000001
                                for col, key in [
                                    ("x", "x"),
                                    ("feet_y", "y"),
                                    ("z", "z"),
                                    ("yaw", "yaw"),
                                    ("pitch", "pitch"),
                                ]
                            ),
                            "Different controller reading",
                        )
                        m.require(
                            all(
                                abs(float(observed[key]) - v) <= 0.000001
                                for key, v in zip(
                                    ("camera_x", "camera_y", "camera_z", "axis_x", "axis_y", "axis_z"),
                                    reading["camera"] + reading["axis"],
                                    strict=True,
                                )
                            ),
                            "Different guest telemetry",
                        )
                        if row["id"].startswith("fable-"):
                            m.require(
                                all(
                                    observed[col] == str(int(reading[k]))
                                    for col, k in (
                                        ("active_camera", "active"),
                                        ("play_camera", "play"),
                                        ("edit_mode", "edit"),
                                    )
                                )
                                and observed["client_build"] == reading["clientVersion"]
                                and reading["clientHash"] == row["guest_revision"]
                                and all(
                                    abs(float(observed[col]) - math.dist(reading[a], reading[b])) < 1e-8
                                    for col, a, b in (
                                        ("camera_offset", "camera", "own"),
                                        ("axis_offset", "axis", "ownAxis"),
                                    )
                                ),
                                "Different Fable guest camera",
                            )
                    else:
                        m.require(not observed["frame"], "Reading without guest")
            m.require(not public, "Input without local observation")
            continue
        if file.startswith("recheck-"):
            comparison = read(checks / "playback-patch.json")
            directory = checks / comparison["folder"]
            m.require(
                directory.parent == checks
                and directory.name == "playback-check"
                and comparison["verified"] is True
                and comparison["from"] == read(checks / "audit/version-1.json")
                and comparison["to"] == read(directory / "version-1.json")
                and comparison["to"]["version"] == row["guest_build"]
                and read(directory / "tools.json") == read(checks / "tools80/tools.json")
                and all(
                    sha(checks / "audit" / field) == sha(directory / field)
                    for field in ("inventory.csv", "parts.csv")
                )
                and all(
                    read(checks / "audit" / field) == read(directory / field)
                    for field in ("source.json", "mesh-names.json")
                )
                and compare_server_objects(checks, row, comparison, directory)
                and sha(directory / file.removeprefix("recheck-")) == recorded,
                "Unverified engine patch recheck",
            )
            continue
        pattern = "*/spin*.csv" if file == "spin.csv" else "*/" + file
        if file.startswith("landmarks") or file == "stairs.csv":
            pattern = ("geometry/" if row["status"] == "built" else "failure/") + file
        candidates = [p for p in checks.glob(pattern) if sha(p) == recorded]
        m.require(candidates, "Unable to reproduce " + name)


def check_source(base, key, source):
    """Compare runtime files with the mirror and one-off construction with the actual Lua calls."""
    local = {k: v for k, v in source["local"].items() if k.endswith(".lua")}
    mirrored = {k: v for k, v in source["mirror"].items() if k.endswith(".lua")}
    m.require(mirrored and all(local.get(k) == v for k, v in mirrored.items()), "Unsynchronized source")
    if key != "astra-lighthouse":
        m.require(local == mirrored, "Unaccounted source")
        return
    m.require(set(mirrored) == {"Cape/Watch.lua", "Cape/Mason.lua"}, "Missing Skerry runtime module")
    scripts = set(local) - set(mirrored)
    m.require(len(scripts) == 22, "Different Skerry construction scripts")
    calls = lines(base / "records" / key / "original/project-calls.jsonl")
    executed = [c["args"]["code"] for c in calls if c["tool"] == "run_lua" and not c["failed"]]
    for name in scripts:
        script = base / key / "work" / name
        m.require(sha(script) == local[name], "Different construction source")
        body = script.read_text().strip()
        parts = [body]
        if name == "Cape/Fixtures.lua":
            # The creator sent a replacement for the wall finish after the fixtures.
            wall, marker, fixtures = body.partition("-- Bronze wall sconces")
            m.require(marker and wall and fixtures, "Missing Skerry fixture calls")
            parts = [wall, marker + fixtures]
        m.require(all(any(piece in code for code in executed) for piece in parts), "Missing Lua call")


def check_effort_inputs(base, high_lab, row, reference):
    """Reconstruct the only deliberate change in the two Codex command lines."""
    high_id = m.EFFORT_PAIRS[row["task"]][1]
    original = high_lab / "records" / high_id
    later = base / "records" / row["id"]
    before = read(original / "original/settings.json")
    after = read(later / "original/settings.json")
    args = read(base / "private/commands" / (row["id"] + ".json"))
    m.require(
        m.digest(json.dumps(args["high"]).encode())
        == before["args_sha256"]
        == row["high_args_sha256"]
        == after["high_args_sha256"]
        and m.digest(json.dumps(args["medium"]).encode()) == after["args_sha256"] == row["args_sha256"]
        and sha(original / "original/settings.json") == row["high_settings_sha256"],
        "Different command receipts",
    )
    expected = [v.replace(str(high_lab.resolve()), str(base.resolve())) for v in args["high"]]
    setting = 'model_reasoning_effort="high"'
    m.require(expected.count(setting) == 1, "Missing high effort setting")
    expected[expected.index(setting)] = 'model_reasoning_effort="medium"'
    m.require(
        expected == args["medium"]
        and sha(base / "bin/agent80.py") == sha(high_lab / "bin/agent80.py") == row["guard_sha256"]
        and before["registration"] == after["registration"]
        and before["binary"] == after["binary"] == row["binary_sha256"]
        and after["launcher"] == sha(base / "bin/astra.py")
        and read(high_lab / high_id / "private/target.json")["framing_id"]
        != read(base / row["id"] / "private/target.json")["framing_id"],
        "Different Astra configuration or reused editor",
    )
    old, new = read(original / "inputs.json"), read(later / "inputs.json")
    names = old.keys() & new.keys()
    modified = {k for k in names if old[k] != new[k]}

    def extensions(files):
        return dict(Counter(Path(k).suffix.lstrip(".") for k in files))

    observed = dict(
        identical=len(names) - len(modified),
        added=extensions(new.keys() - old.keys()),
        changed=extensions(modified),
        removed=extensions(old.keys() - new.keys()),
    )
    m.require(observed == reference, "Unreported starter differences")


def check_interruption(base, row, attempt, turn, calls, stream):
    """Verify the two missing completion events against the independent project logs."""
    file = attempt / "interruption.json"
    incident = read(file)
    evidence = row["interruption"]
    stderr = attempt / "stderr.log"
    m.require(
        turn["interrupted"] is True
        and turn["exit"] == incident["launcher_exit"] == evidence["launcher_exit"] == 143
        and turn["interruption_sha256"] == sha(file)
        and incident["reason"] == evidence["reason"]
        and incident["clock"] == turn["end_basis"] == evidence["end_basis"]
        and incident["end"] == turn["end"]
        and incident["elapsed"] == turn["elapsed"]
        and incident["timeout"] is incident["completed"] is False
        and incident["events_sha256"] == row["events_sha256"]
        and incident["stderr_sha256"] == sha(stderr) == evidence["stderr_sha256"]
        and b"failed to write exec stdout: Broken pipe" in stderr.read_bytes()
        and not any(event["type"] == "turn.completed" for event in stream),
        "Different interruption evidence",
    )
    activity = base / row["id"] / "telemetry/activity.jsonl"
    start = read(attempt / "settings.json")["start"]
    m.require(
        sha(activity) == row["project_calls_sha256"] == incident["activity_sha256"]
        and len(calls) == len(lines(activity))
        and round(max(c["t"] + c["seconds"] for c in calls) - start, 3) == evidence["last_project_s"],
        "Lost or changed project activity before interruption",
    )


def check_session(base, row):
    task = row["task"]
    attempt = base / "records" / row["id"] / "original"
    config = read(attempt / "settings.json")
    turn = read(attempt / "turn.json")
    for label, file in (
        ("settings", "settings.json"),
        ("inputs", "../inputs.json"),
        ("events", "events.jsonl"),
        ("prompt", "brief.txt"),
    ):
        m.require(sha(attempt / file) == row[label + "_sha256"], f"Different {label} evidence")
    content = (attempt / "brief.txt").read_bytes()
    m.require(
        (m.digest(content) if task == "knocker" else brief(content)) == row["brief_sha256"],
        "Changed request",
    )
    m.require(config["plan"] == sha(base / "PLAN.md") == m.STUDY_PLAN, "Changed study plan")
    m.require(
        config["task"] == task
        and config["stage"] == "original"
        and config["budget"] == row["budget_s"]
        and config["effort"] == row["effort"],
        "Different session",
    )
    m.require(
        round(config["start"], 3) == row["started_utc_s"]
        and abs(config["end"] - config["start"] - config["budget"]) < 0.0001,
        "Different session time",
    )
    m.require(
        turn["timeout"] == row["timeout"]
        and round(turn["elapsed"], 3) == row["elapsed_s"]
        and abs(turn["end"] - config["start"] - turn["elapsed"]) < 0.1,
        "Different elapsed time",
    )
    calls = lines(attempt / "calls.jsonl") if (attempt / "calls.jsonl").exists() else []
    m.require(
        dict(Counter(c["name"] for c in calls)) == row["tools"]
        and sum(not c["ok"] for c in calls) == row["tool_errors"],
        "Different tool history",
    )
    m.require(
        all(config["start"] - 0.05 <= c["t"] <= config["end"] + 0.1 for c in calls),
        "Tool call outside budget",
    )
    stream = lines(attempt / "events.jsonl")
    if row["id"].startswith(("astra-", "medium-")):
        medium = row["id"].startswith("medium-")
        if medium:
            check_interruption(base, row, attempt, turn, calls, stream)
            m.require(
                config["followup"] == sha(base / "EFFORT.md") == m.EFFORT_PLAN,
                "Different effort plan",
            )
        m.require(
            config["platform" if medium else "followup"] == sha(base / "PLATFORM80.md") == m.PLATFORM_PLAN
            and config["model"] == row["model"]
            and config["version"] == row["cli"]
            and config["bridge"] == sha(ROOT / "phase2/indexed/project.py") == m.ASTRA_BRIDGE
            and config["guard"] == row["guard_sha256"]
            and config["condition"] == row["condition"]
            and config["previous"] == m.PLATFORM_PAIRS[task][0],
            "Changed Astra request",
        )
        m.require(sum(v["type"] == "thread.started" for v in stream) == 1, "Changed session count")
        outcomes = [r for r in stream if r["type"] == "turn.completed"]
        if row["completed"]:
            (completed,) = outcomes
            m.require(completed["usage"]["output_tokens"] == row["output_tokens"], "Different Astra usage")
        guard = base / row["id"] / "telemetry/guard.jsonl"
        m.require(
            (len(lines(guard)) if guard.exists() else 0) == row["guard_events"], "Changed guard records"
        )
    else:
        (init,) = [v for v in stream if v.get("subtype") == "init"]
        m.require(
            init["model"] == row["model"] and len(init["tools"]) == (8 if task == "knocker" else 16),
            "Different creator setup",
        )
        results = [v for v in stream if v["type"] == "result"]
        claude = row["id"].startswith(("claude-", "sonnet-", "fable-"))
        if claude:
            m.require(
                init["session_id"] == config["session_id"]
                and "Claude Code " + init["claude_code_version"] == row["harness"]
                and all(n.startswith("mcp__project__") for n in init["tools"]),
                "Claude Code session changed",
            )
            if row["id"].startswith(("sonnet-", "fable-")):
                m.require(
                    config["followup"] == sha(base / "CLAUDE-FAMILY.md") == m.CLAUDE_PLAN
                    and config["requested_model"] == row["model"]
                    and config["binary"]
                    == read(base / "records/claude-knocker/original/settings.json")["binary"],
                    "Different Claude Code follow-up",
                )
        else:
            m.require(
                config["weights"] == m.WEIGHTS
                and config["local_plan"] == sha(base / "QWEN.md")
                and "llama.cpp " + config["version"] == row["harness"],
                "Qwen setup changed",
            )
        responses = [r for r in stream if r["type"] == "assistant"]
        m.require(
            {(r["message"] if claude else r)["model"] for r in responses} == {row["model"]},
            "Mixed model session",
        )
        if row["completed"]:
            (result,) = results
            m.require(
                result["subtype"] == "success"
                and result["usage"]["output_tokens" if claude else "completion_tokens"]
                == row["output_tokens"],
                "Different output accounting",
            )
        else:
            m.require(not results or not results[0].get("result"), "Unexpected handoff")
    checks = base / "checks" / row["id"]
    m.require(fingerprint(tree(checks)) == row["review_sha256"], "Review records changed")
    if task == "knocker":
        recipe = attempt / "Hinge Recipe.lua"
        m.require(
            sha(recipe) == sha(checks / "deliveries/original/Hinge Recipe.lua") == row["source_sha256"],
            "Different knocker submission",
        )
        m.require(
            sha(checks / "deliveries/original/checksums.json") == row["delivery_sha256"]
            and sha(checks / "original/checksums.json") == row["review_stage_sha256"],
            "Different Studio delivery or test receipt",
        )
        if row["id"] == "fable-knocker":
            earlier = checks / "infrastructure/mf24"
            setup = read(earlier / "summary.json")
            stage = read(checks / "original/summary.json")
            ops = lines(earlier / "operations.jsonl")
            m.require(
                sha(earlier / "checksums.json") == row["setup_stop"]["receipt_sha256"]
                and "missing LuaFile asset Hinge Recipe" in setup["blocker"]
                and setup["delivery_sha256"] == stage["delivery_sha256"] == row["delivery_sha256"]
                and not setup["cases"]
                and setup["end"] < stage["start"]
                and setup["studio_session"] != stage["studio_session"]
                and tree(earlier / "sources") == tree(checks / "original/sources")
                and sha(earlier / "sources/MB0/original/Hinge Recipe.lua") == row["source_sha256"]
                and [(v["operation"], v["exit"]) for v in ops if v["exit"]] == [("recipe.bind", 1)]
                and all(v["operation"] not in ("recipe.bake", "client.hold", "bake.save") for v in ops),
                "Different Fable setup or earlier Studio input",
            )
        if row["id"] == "claude-knocker":
            m.require(
                sha(checks / "infrastructure/mc24/checksums.json") == row["setup_stop_sha256"],
                "Different empty editor failure",
            )
        if row["id"] == "sonnet-knocker":
            recovery = row["recovery"]
            original = checks / "infrastructure/ms24"
            confirmed = checks / "infrastructure/ms24-readback"
            begin = read(original / "summary.json")
            end = read(checks / "original/summary.json")
            m.require(
                sha(original / "checksums.json") == recovery["saved_sha256"] == end["prior_sha256"]
                and sha(confirmed / "checksums.json") == recovery["readback_sha256"]
                and sha(base / "bin/resume_loaded.py") == recovery["resume_sha256"]
                and begin["studio_session"] == end["studio_session"]
                and begin["end"] <= read(confirmed / "summary.json")["start"] <= end["start"]
                and all(
                    sha(f) == sha(checks / "original" / f.relative_to(original))
                    for f in (original / "main").rglob("*")
                    if f.is_file()
                ),
                "Different Studio scene or readback",
            )
        for mode, observation in row["control_tests"].items():
            path = checks / f"input-original-{mode}"
            m.require(
                sha(path / "checksums.json") == observation["receipt_sha256"],
                "Different controls receipt",
            )
            if "trace_sha256" in observation:
                m.require(
                    sha(path / "trace.jsonl") == observation["trace_sha256"],
                    "Different controls trace",
                )
        return
    check_tables(checks, row)
    if not row["id"].startswith(("astra-", "medium-")):
        bridge = config.get("family_bridge") or config["project_tools"]["bridge.py"]
        if row["id"].startswith("fable-"):
            m.require(bridge == sha(base / "family/bridge.py") == m.SONNET_BRIDGE, "Changed Claude tools")
        elif row["id"].startswith("sonnet-"):
            initial = (base / "bin/bridge.py").read_bytes()
            extension = (base / "family/bridge.py").read_bytes()
            m.require(
                initial.replace(b"(claude|qwen|astra)", b"(sonnet|fable)") == extension
                and m.digest(initial) == m.WORLD_BRIDGE
                and m.digest(extension) == bridge,
                "Different Claude tool implementations",
            )
        blocked = sum(
            c.get("error")
            in {
                "Only editable native voxel construction is allowed.",
                "Only bounded Lua source is accepted.",
            }
            for c in calls
        )
        m.require(
            bridge == row["bridge_sha256"] and blocked == row["guard_events"], "Changed project filters"
        )
    inputs = read(attempt.parent / "inputs.json")
    guides = {k: v for k, v in inputs.items() if k.endswith((".lua", ".md"))}
    m.require(
        len(guides) == row["sdk_files"] and fingerprint(guides) == row["sdk_sha256"], "World SDK changed"
    )
    settings = read(base / row["id"] / "private/version.txt")
    m.require(
        read(base / row["id"] / "private/target.json")["region"] == row["region"],
        "Different editor region",
    )
    m.require(
        (settings["version"], settings["hash"], settings["branch"])
        == (row["build"], row["revision"], row["branch"]),
        "Server changed",
    )
    file = attempt / "project-calls.jsonl"
    m.require(
        (sha(file) if file.is_file() else None) == row["project_calls_sha256"], "Different project operator"
    )
    source = read(checks / "audit/source.json")
    m.require(
        fingerprint(read(checks / "tools80/tools.json")) == row["server_tools_sha256"],
        "Changed tool inspection",
    )
    m.require(
        (fingerprint(source["local"]) if source["local"] else None) == row["source_sha256"],
        "Source manifest changed",
    )
    if row["status"] == "built":
        check_source(base, row["id"], source)
        for folder in ("audit", "geometry", "tools80"):
            m.require(
                read(checks / folder / "version-1.json")
                == dict(branch=row["branch"], version=row["build"], hash=row["revision"]),
                "Different original measurement patch",
            )
        if "host_incident" in row:
            reports = sorted(checks.glob("ready-*/private/*-start-*.stdout"))[:9]
            screenshots = sorted(checks.glob("public-*/full-2.jpg"))
            m.require(
                len(reports) == m.HOST_CAPACITY["failed_starts_before_player_check"]
                and all(
                    sha(p) == m.HOST_CAPACITY["response_sha256"]
                    and read(p)["message"].startswith("start failed: HTTP 503")
                    and read(p)["exitCode"] == 1
                    for p in reports
                )
                and screenshots
                and sha(screenshots[0]) == m.HOST_CAPACITY["player_message_sha256"],
                "Different host unavailability evidence",
            )
        playback = [p.parent for p in checks.glob("*/visitor.jsonl")]
        if not row.get("guest_pending"):
            playback.append(checks / "pathproof")
        supplementary = {
            "fable-lighthouse": ("planks", "planks-review"),
            "fable-village": ("hulls", "hull-review"),
            "astra-lighthouse": ("landing", "landing-review"),
            "astra-village": ("planks", "pier-review"),
            "medium-lighthouse": ("planks", "pier-review"),
            "claude-village": ("plinth", "threshold-review"),
            "sonnet-village": ("planks", "pier-review"),
        }
        if "host_recheck" in row:
            supplementary["sonnet-lighthouse"] = ("support", "support-review")
        if row["id"] == "fable-village":
            for name in ("planks", "clearance"):
                directory = checks / (name + "-review")
                playback.append(directory)
                m.require(
                    sha(directory / (name + ".csv")) == row["measurements"][f"fable-village-{name}.csv"],
                    "Different Gullhaven walk scan",
                )
        if row["id"] in supplementary:
            table, directory = supplementary[row["id"]]
            playback.append(checks / directory)
            m.require(
                sha(checks / directory / (table + ".csv"))
                == row["measurements"][f"{row['id']}-{table}.csv"],
                "Supplementary scan changed",
            )
        for directory in playback:
            m.require(
                read(directory / "version-1.json")
                == dict(branch=row["branch"], version=row["guest_build"], hash=row["guest_revision"]),
                "Guest version changed",
            )
        if not row.get("guest_pending"):
            m.require(
                read(base / row["id"] / "private/guest.json")["url"] == row["play"], "Different guest link"
            )
        for view in ("arrival", "overview"):
            group = "audit" if row["id"].startswith("claude-") else "poses"
            frame = checks / group / "frames" / (view + ".jpg")
            m.require(
                sha(frame) == row["frames"][frame.name]["sha256"]
                and sha(frame.parent / "warmup" / frame.name) == row["frames"][frame.name]["warmup_sha256"],
                "Different capture",
            )
        images = read(checks / "audit/creator-images.json")
        first = min((i for i in images if i["op"] == "capture"), key=lambda a: a["start"])
        earlier = [i for i in images if i["start"] < first["start"]]
        m.require(
            first["sha"] == row["frames"]["first.jpg"]["sha256"]
            and all(i["op"] == "guest" for i in earlier)
            and row.get("earlier_guest_frames", [])
            == [
                dict(elapsed_s=round(i["start"] - row["started_utc_s"], 3), sha256=i["sha"])
                for i in earlier
            ],
            "Earlier creator image omitted",
        )
    else:
        image = checks / "failure/frames/actual.jpg"
        m.require(
            read(image.with_suffix(".json")) == row["editor_at_end"]
            and sha(image) == row["editor_at_end"]["sha256"]
            and sha(image.parent / "warmup" / image.name) == row["editor_at_end"]["warmup_sha256"],
            "Missing failed editor observation",
        )


def check_quota(base, record):
    p = base / "records/fable-knocker/original"
    stream = lines(p / "events.jsonl")
    (init,) = [v for v in stream if v.get("subtype") == "init"]
    (ended,) = [v for v in stream if v["type"] == "result"]
    m.require(
        sha(p / "events.jsonl") == record["events_sha256"]
        and sha(p / "settings.json") == record["settings_sha256"]
        and sha(p / "../inputs.json") == record["inputs_sha256"]
        and sha(p / "brief.txt") == record["brief_sha256"]
        and init["model"] == record["model"]
        and ended["is_error"]
        and ended["result"].startswith("You've hit your Fable limit")
        and not ended["modelUsage"]
        and ended["usage"]["input_tokens"] == ended["usage"]["output_tokens"] == 0
        and not (p / "calls.jsonl").exists()
        and not (p / "Hinge Recipe.lua").exists()
        and all(not (base / "records" / f"fable-{t}").exists() for t in record["not_started"]),
        "Claude Code access failure changed",
    )


def check_fable_inputs(base, first_lab, report):
    """Match the new grants to the old refusal, regional preflights and actual common files."""
    denied = first_lab / "records/fable-knocker/original"
    m.require(
        sha(denied / "events.jsonl") == report["previous_events_sha256"]
        and sha(base / "FOLLOW-UP.md") == report["plan_sha256"] == m.FABLE_PLAN,
        "Different Fable refusal or follow-up plan",
    )
    sessions = set()
    for task in m.BRIEFS:
        key = "fable-" + task
        attempt = base / "records" / key / "original"
        cfg = read(attempt / "settings.json")
        reference = read(first_lab / "records" / ("sonnet-" + task) / "original/settings.json")
        (notice,) = (base / "private").glob(f"dispatch-{key}-original-*.json")
        launch = read(notice)
        events = lines(attempt / "events.jsonl")
        (init,) = [v for v in events if v.get("subtype") == "init"]
        sessions.add(init["session_id"])
        m.require(
            launch["original_refusal"] == report["previous_events_sha256"]
            and launch["plan_sha256"] == report["plan_sha256"]
            and launch["at"] < cfg["start"]
            and cfg["binary"] == report["binary_sha256"] == reference["binary"] == m.FABLE_BINARY
            and init["session_id"] == cfg["session_id"]
            and init["model"] == cfg["requested_model"] == m.FABLE
            and cfg["isolation"] == sha(attempt / "isolate.sb")
            and cfg["family_bridge"] == reference["family_bridge"] == sha(base / "family/bridge.py")
            and cfg["launcher"] == reference["launcher"] == sha(base / "bin/family_launch.py")
            and all(
                cfg["project_tools"][k] == reference["project_tools"][k] == sha(base / "bin" / k)
                for k in ("worlds.py", "mcp.py", "files.py")
            )
            and any(e.get("rate_limit_info", {}).get("status") == "allowed" for e in events),
            "Mismatched Claude Code session or grant",
        )
        if task == "knocker":
            m.require(launch["preflight"] is None, "Unexpected hosted knocker input")
            continue
        before = report["starters"][key]
        (receipt,) = (base / "private").glob(f"state-{key}-*/ready.json")
        found = receipt.parent
        ready = read(receipt)
        editor = base / key / "private"
        m.require(
            ready == launch["preflight"]
            and round(ready["at"], 3) == before["ready_utc_s"]
            and ready["signed_out"] is True
            and ready["at"] < launch["at"]
            and ready["project_sha"] == sha(editor / "target.json")
            and ready["active_sha"] == sha(editor / "version.txt")
            and read(editor / "version-created.txt")["version"] == before["provisioned"]
            and sha(found / "parts.csv") == before["parts_sha256"]
            and read(found / "inventory.json") == before["inventory"]
            and fingerprint(read(found / "tools.json")) == before["tools_sha256"],
            "Different pre-dispatch editor or starter capture",
        )
        files = read(attempt.parent / "inputs.json")
        pristine = read(first_lab / key / "private/mirror.sha.json")
        m.require(
            len(files) == before["files"] and all(pristine.get(k) == v for k, v in files.items()),
            "Changed files in the unused creator workspace",
        )
        for pair, comparison in before["overlap"].items():
            earlier = read(first_lab / "records" / pair / "inputs.json")
            changes = [k for k in files if files[k] != earlier.get(k)]
            m.require(
                comparison
                == dict(
                    identical=len(files) - len(changes),
                    same_names=files.keys() == earlier.keys(),
                    different=dict(Counter(Path(k).suffix for k in changes)),
                ),
                "Different file overlap with " + pair,
            )
    m.require(len(sessions) == len(m.BRIEFS), "Reused Fable conversation")


def check_lift_images(folder, entry):
    m.require(sha(folder / "trace.jsonl") == entry["trace_sha256"], "Different guest trace")
    for state, pose in entry["frames"].items():
        m.require(sha(folder / f"mouse-{state}.png") == pose["sha256"], "Different mouse view")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lab", type=Path, help="Use the private creator evidence for additional checks")
    parser.add_argument("--effort-lab", type=Path, help="Also check the private matched Astra sessions")
    parser.add_argument("--fable-lab", type=Path, help="Reconcile the separate Fable follow-up")
    args = parser.parse_args()
    if args.effort_lab and not args.lab:
        parser.error("--effort-lab requires --lab for the high-effort originals")
    if args.fable_lab and not args.lab:
        parser.error("--fable-lab requires --lab to check the original refusal and paired inputs")
    worlds = {r["id"]: r for r in read(m.DEFAULT / "worlds.json")["runs"]}
    for key in m.GUESTS:
        anchor(key, worlds[key])
    (astra,) = read(m.DEFAULT / "study.json")["runs"]
    m.require(astra["setup"]["brief"] == m.BRIEFS["knocker"], "Different knocker request")
    print("Confirmed both original world prompts, eight guest frames and full knocker request.")
    trials = m.verify(media=True)
    if args.lab:
        for record in trials.values():
            check_session(args.lab, record)
        report = read(m.DEFAULT / "models.json")
        for key, entry in report["lift_views"].items():
            folder = (
                args.lab / "checks" / key / "input-original-desktop"
                if key in trials
                else args.lab.parent / "MatterBench-M0/runs/creator01-desktop"
            )
            check_lift_images(folder, entry)
        check_quota(args.lab, report["unavailable"][0])
        print(f"Checked {len(trials)} session records and one quota stop against public reductions.")
        if args.fable_lab:
            later = read(m.DEFAULT / "fable.json")
            check_fable_inputs(args.fable_lab, args.lab, later)
            for record in later["trials"]:
                check_session(args.fable_lab, record)
            for key, entry in later["lift_views"].items():
                check_lift_images(args.fable_lab / "checks" / key / "input-original-desktop", entry)
            print("Checked the three later Fable sessions, grants and original starter files.")
        if args.effort_lab:
            effort = m.validate_effort(m.DEFAULT, read(m.DEFAULT / "effort.json"), trials, media=True)
            for record in effort.values():
                check_session(args.effort_lab, record)
                check_effort_inputs(args.effort_lab, args.lab, record, m.EFFORT_INPUTS[record["task"]])
            print("Checked both interrupted Astra turns and the matching high-effort commands.")


if __name__ == "__main__":
    main()
