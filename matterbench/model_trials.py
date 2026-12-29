"""Check the exploratory, single-attempt models study against its original Virtual Matter briefs.

The older guide and recording studies have their own rules. A shared prompt alone
does not qualify a new session for a controlled pair in either study.
"""

import argparse
from collections import Counter, defaultdict
import csv
from datetime import UTC, datetime
from hashlib import sha256
import importlib.util
import io
import json
import math
from pathlib import Path
import re
from statistics import median

HERE = Path(__file__).resolve().parent
DEFAULT = (
    HERE
    if (HERE / "models.json").is_file() and (HERE / "worlds.json").is_file()
    else HERE.parent / "website/bench/data"
)
SCHEMA = "matterbench.vm.models/1"
MODEL_RECORD = "125ad42880bdd6bc1f54e6f75e98ffdbec87a9eb81b0693be5fa186dc5edffef"
HOST_CAPACITY = {
    "reason": "host_capacity",
    "http_status": 503,
    "failed_starts_before_player_check": 9,
    "response_sha256": "67521e45701b69d27c70a56cbe5d2adbd63fd17a98192d099fd0f857aa907787",
    "player_message_sha256": "2296683a82f105ac4ac9db46e4c1db647b1a8eb4abad38bc4b6c9b6f8125049b",
}
ANCHORS = {
    "iterations.json": "92991389d7880fb4454ce972f884e212debcba0dcb0a310f25c191bd3ccd48fc",
    "worlds.json": "bfda3cb6587f4428a99d8a6198ff8dc375a01f4597288b8555a281490d3997a5",
    "study.json": "833c82f2108a9e25b5a3a80fa7e2c9e293192e9e3880a98dd80787d694d2dcb7",
}
GUESTS = {
    "l02": {
        "player.jpg": {
            "sha256": "37dfdd2c24c85821adbcc5315efdbe57cc9e46d756e484aac6459d6b392bfec0",
            "wait_ms": 2000,
            "step": "desktop-overview",
        },
        "walk.jpg": {
            "sha256": "3d5df14b53a2fd987b6a6ed7c6e7479a09960b2613e5b2e1f1e570868a024118",
            "wait_ms": 2180,
            "step": "desktop-click",
        },
        "portrait.jpg": {
            "sha256": "ffd3762bafe735f858b4689117a042f5dab431c5b44145ae4c192c656cd1ba46",
            "wait_ms": 2000,
            "step": "portrait-walk-turn",
        },
        "landscape.jpg": {
            "sha256": "d413deb75ed13ebbebc1eb5a99d8eca3ff65fa2600bb745ab8c08d96228d6984",
            "wait_ms": 2000,
            "step": "landscape-walk-turn",
        },
    },
    "v03": {
        "player.jpg": {
            "sha256": "9ffa7f5a71281446dfefc5390d727e37d0fea1f6403e2147b9a72c6c7607954b",
            "wait_ms": 2000,
            "step": "desktop-overview",
        },
        "walk.jpg": {
            "sha256": "40074568807194fa9d7702b3cceb3f67f2567d359a6be38990dd981d111f36a3",
            "wait_ms": 2130,
            "step": "desktop-click",
        },
        "portrait.jpg": {
            "sha256": "8c56858f8a6ed9e9117c4912a20025c600e107313514c8a1ac68779fe92faad7",
            "wait_ms": 2000,
            "step": "portrait-walk-turn",
        },
        "landscape.jpg": {
            "sha256": "17fc16c3bc1e018651501603966f710ba9bcc5c3717cfd389ec7f4b8e43ee9d0",
            "wait_ms": 2000,
            "step": "landscape-walk-turn",
        },
    },
}
BUILDS = {
    "80.0.21948": "28152af6e6bce0e082d5e4677657c099ee5bba4a",
    "80.0.21965": "eaa43ebbce516e3034002875f0212760d7b39e4e",
}
# For worlds, replace just the one UTC time window with the bytes b"[time window]".
BRIEFS = {
    "lighthouse": "0647c423f6a643357bc0cfa16b1448d56e4f7cd8b45552b805b6969e7d0a0b32",
    "village": "ce81167c3e14b89c445d6be8c5ec48d5b44d194fe936d7ae2575846ed66a6016",
    "knocker": "6af6565a8165d251e42b629e8aff80c6ee8e2bf3396c098a7cb918db719ce2cc",
}
STUDY_PLAN = "6cf16356df8b6633da2a977fde0690f4180d388b0060e28d6aff2794a9c4d7ad"
PLATFORM_PLAN = "62efd382cd4f13a7c18a71f6680ed690327e9560392c929a2834b762a7644641"
CLAUDE_PLAN = "90692d4469e1347be6fc33a14d2f43cf33b20da79f313207cb68b92cfebfeac9"
ASTRA_BRIDGE = "354aedf042847cb005c42438898c8e697fe8c3f278cf4d8aa592b406d7c7e3a8"
OPUS_FIRST_BRIDGE = "784945a5de3f1691f444671f9c2b51797f0b61e00ff19c3cc15e0bf3f9ee544b"
WORLD_BRIDGE = "29742173dafe475b0a97e993589e1f1bbe75885a8b9a32cd0e2ddd879ffd95bc"
SONNET_BRIDGE = "4de43710667a7bafd7e0ce0a332973145a6b848603c9ac33a23eb6845877108f"
PLATFORM_PAIRS = {"lighthouse": ["l02", "astra-lighthouse"], "village": ["v03", "astra-village"]}
SDK = "44ef58f9dd9140fe49851b5c50ae0496e5fddff11d2651570fc9c8225ac546ec"
STARTER = "f6a695b2c624bbd4125187f8b2c2c8cf499d8eb712367556b19e57a238d16d1b"
SHARED = "c4f2f8112dd80453ab231fdd63dcc46cbcb5f9ee6de366fd806a70581a532031"
WEIGHTS = "3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597"
MODELS = {
    "astra": ("gpt-6.3-astra", "Codex CLI 0.178.0"),
    "claude": ("claude-opus-5-6", "Claude Code 2.1.357"),
    "sonnet": ("claude-sonnet-5-6", "Claude Code 2.1.357"),
    "qwen": ("Qwen3-4B-Instruct-2507-Q4_K_M", "llama.cpp 1.1.0 b12774"),
}
REGIONS = {"lighthouse": "NA", "village": "AS"}
FABLE = "claude-fable-5-2"
FABLE_RECORD = "572569dcf788323b466717b2416cc1f77d961a4b67135bd732a62598afe0445c"
CLAUDE_FABLE = (FABLE, MODELS["claude"][1])
FABLE_PLAN = "80c21234e19f36615e117774fc943e33aa28ec666c753975325fbd02a604336e"
FABLE_BINARY = "c48f67bce7a56f3ee13922cb03cc0e5eaf5ced60bd23b4b367d9c77e6dc9d091"
NEMO = "NemoChonk-Nano"
NEMO_ROOT = "OpenUncensored/NemoChonk-Nano-95B-A7B-Uncensored"
NEMO_PLAN = "082a8f0290823f2620940b8edb60582e9e93bcd67d47bd417f57d8b2807cd937"
NEMO_RUNNER = "ac386f156ed539a32b45fb3c1a143624d31c0b4ca979d625916c7b1e886ad82c"
NEMO_RECORD = "eba44d4ca69834cf92ad9204babc34469417fdaf0799c9fd9dcb8f1ca6df1c9b"
EFFORT_RECORD = "2dd2dc9302f0a31b8101c46d1b9f9ad592bbcabd701667619716a392f433b6b4"
ACTION_LOOP = "1ad58087f009314e8487d393d7682f3d8a1bff02303f5a981d04cfecfc1afc82"
ACTION_COLUMNS = [
    "round",
    "action",
    "ok",
    "first",
    "history_groups",
    "input_tokens",
    "output_tokens",
    "elapsed_s",
]
DECISIONS = {"verified", "partial", "failed", "unverified"}
# The archive carries the exact same portable motion checker as the checkout.
MOTION = "f84576652d37b147b45dd2d43b07b2e57409d15373cde7ea66c650d6ccd1f483"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(content):
    return sha256(content).hexdigest()


def valid_hash(value):
    return isinstance(value, str) and re.fullmatch(r"[a-f0-9]{64}", value)


def checked(root, path, expected):
    target = root / path
    require(
        target.resolve().is_relative_to(root.resolve()) and not target.is_symlink() and target.is_file(),
        f"Unexpected evidence path {path}",
    )
    content = target.read_bytes()
    require(content and digest(content) == expected, f"Changed evidence in {path}")
    return content


def motion_checker():
    if __package__:
        from . import hinge

        return hinge
    name = "hinge.py" if (HERE / "hinge.py").is_file() else "verify.py"
    checked(HERE, name, MOTION)
    spec = importlib.util.spec_from_file_location("hinge", HERE / name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def settings(row, *, medium=False):
    author, task = row["id"].split("-")
    if medium:
        require(author == "medium" and task in EFFORT_PAIRS, "Unexpected effort assignment")
        author = "astra"
    require(
        task == row["task"] and task in BRIEFS and (author in MODELS or author == "fable"),
        "Unexpected trial",
    )
    require(
        row["branch"] == "release/iteration080"
        and row["build"] in BUILDS
        and BUILDS[row["build"]] == row["revision"],
        "Unexpected Virtual Matter server",
    )
    expected = CLAUDE_FABLE if author == "fable" else MODELS[author]
    require((row["model"], row["harness"]) == expected, "Incorrect coding agent")
    regional = author in {"sonnet", "fable"}
    if regional:
        require(row["followup_sha256"] == CLAUDE_PLAN, "Different Claude plan")
    if task != "knocker":
        require(row["region"] == (REGIONS[task] if regional else "EU"), "Unexpected editor location")
        if author != "astra":
            bridge = WORLD_BRIDGE
            if row["id"] == "claude-lighthouse":
                bridge = OPUS_FIRST_BRIDGE
            elif regional:
                bridge = SONNET_BRIDGE
            require(
                row["bridge_sha256"] == bridge and 0 <= row["guard_events"] <= row["tool_errors"],
                "Different project bridge or unreported native construction checks",
            )
    if author == "qwen":
        require(
            row["weights_sha256"] == WEIGHTS and row["effort"] == "not configurable", "Different Qwen setup"
        )
    elif medium:
        require(row["effort"] == "medium", "Different reasoning effort")
    else:
        require(row["effort"] == ("xhigh" if task == "knocker" else "high"), "Effort changed")
    for key in ("inputs", "prompt", "events", "settings", "review"):
        require(valid_hash(row[key + "_sha256"]), f"Missing {key} evidence")
    require(row["brief_sha256"] == BRIEFS[task], "Task or instructions changed")
    require(row["attempt"] == 1 and type(row["timeout"]) is bool, "Invalid attempt count or timeout")
    limit = 2100 if task == "knocker" else 1800
    elapsed = row["elapsed_s"]
    require(
        row["budget_s"] == limit
        and math.isfinite(elapsed)
        and 0 < elapsed <= limit + 45
        and (elapsed <= limit + 0.1 or row["timeout"]),
        "Time budget changed",
    )
    require(row["timeout"] is False or elapsed >= limit - 1, "Early cutoff without explanation")
    require(
        all(type(n) is int and n >= 0 for n in row["tools"].values())
        and 0 <= row["tool_errors"] <= sum(row["tools"].values()),
        "Invalid project tool totals",
    )
    require(row["source_sha256"] is None or valid_hash(row["source_sha256"]), "Invalid delivery")
    if task == "knocker":
        require(row["inputs_sha256"] == SHARED, "Different hinge project")
    else:
        require(row["sdk_sha256"] == SDK and row["sdk_files"] == 573, "Different world guides or API")
        require(
            row["push_requests"] >= 0
            and row["cli_nonzero"] >= 0
            and (not row["push_requests"] or valid_hash(row["project_calls_sha256"])),
            "Missing operator receipts",
        )
    if medium:
        incident = row.get("interruption")
        require(
            isinstance(incident, dict)
            and incident.get("reason") == "launcher_interrupted"
            and incident.get("launcher_exit") == 143
            and incident.get("end_basis") == "stderr_last_modified"
            and valid_hash(incident.get("stderr_sha256"))
            and 0 < number(incident["last_project_s"]) <= elapsed < limit
            and row["timeout"] is row["completed"] is False
            and row["output_tokens"] is None,
            "Missing evidence of the interrupted medium run",
        )
    else:
        require(
            "interruption" not in row
            and row["completed"] is (not row["timeout"])
            and (row["timeout"] or type(row["output_tokens"]) is int and row["output_tokens"] > 0),
            "Incomplete turn",
        )


def check_unavailable(doc):
    """Zero-token access rejections are separate from submitted work and failed builds."""
    blocked = doc["unavailable"]
    require(len(blocked) == 1, "Missing or unexpected unavailable model")
    record = blocked[0]
    require(
        record["model"] == FABLE
        and record["harness"] == MODELS["claude"][1]
        and record["followup_sha256"] == CLAUDE_PLAN
        and record["status"] == "quota_blocked"
        and record["request"] == "knocker"
        and record["brief_sha256"] == BRIEFS["knocker"]
        and record["inputs_sha256"] == SHARED
        and record["not_started"] == ["lighthouse", "village"]
        and record["input_tokens"] == record["output_tokens"] == record["tool_calls"] == 0
        and valid_hash(record["events_sha256"])
        and valid_hash(record["settings_sha256"])
        and not {"score", "checks", "trace", "play", "frames"}.intersection(record),
        "Unverified access failure or score without a run",
    )


def platform_pair(before, after):
    task = before["task"]
    require([before["id"], after["id"]] == PLATFORM_PAIRS[task], "Different platform attempts")
    require(
        after["task"] == task
        and before["model"] == after["model"] == MODELS["astra"][0]
        and before["effort"] == after["effort"] == "high"
        and before["cli"] == after["cli"] == "codex-cli 0.178.0"
        and before["budget_s"] == after["budget_s"] == 1800
        and before["condition"] == after["condition"] == "settled-v1"
        and before["guide_calls"] == after["guide_calls"] == 0
        and before["bridge_sha256"] == after["bridge_sha256"] == ASTRA_BRIDGE
        and after["brief_sha256"] == BRIEFS[task],
        "Different Astra configuration",
    )
    require(
        before["branch"] == "release/iteration079"
        and after["branch"] == "release/iteration080"
        and before["revision"] != after["revision"]
        and after["followup_sha256"] == PLATFORM_PLAN
        and valid_hash(after["guard_sha256"])
        and type(after["guard_events"]) is int
        and after["guard_events"] >= 0,
        "Incomplete revision or guard record",
    )


def number(v):
    x = float(v)
    require(math.isfinite(x), "Nonfinite measurement")
    return x


def starter_parts(root):
    """Identify occupied objects present before any edits, ignoring moving avatar poses."""
    data = checked(root, "starter-80.csv", STARTER)
    baselines = defaultdict(set)
    for r in csv.DictReader(io.StringIO(data.decode()), strict=True):
        require(r["build"] == "80.0.21965" and valid_hash(r["parts_sha256"]), "Changed starter capture")
        baselines[r["trial"]].add(part_signature(r))
    require(
        len(baselines) == 3 and len(set(map(frozenset, baselines.values()))) == 1,
        "Inconsistent starter captures",
    )
    parts = next(iter(baselines.values()))
    require(len(parts) == 3, "Missing starter objects")
    return parts


def part_signature(p):
    return (p["part"], *(number(p["size_" + k]) for k in "xyz"))


def check_starter(data, initial):
    """Rotating the stock avatar changes its axis-aligned box, even with no build."""
    parts = [p for p in data["parts"] if p["active"] == p["nonempty"] == "1"]
    expected = {name: sorted(lengths) for name, *lengths in initial}
    measured = {p["part"]: p for p in data["bounds"]}
    require(
        len(parts) == len(data["bounds"]) == len(expected) and set(measured) == set(expected),
        "The editor differs from the original starter",
    )
    require(Counter(p["part"] for p in parts) == Counter(expected.keys()), "Unexpected object")
    for p in parts:
        b = measured[p["part"]]
        size = position(b, "size_")
        require(math.dist(sorted(size), expected[p["part"]]) < 0.0001, "Changed starter dimensions")
        x, y, z = (position(b, axis + "_") for axis in ("right", "up", "back"))
        cross = [x[1] * y[2] - x[2] * y[1], x[2] * y[0] - x[0] * y[2], x[0] * y[1] - x[1] * y[0]]
        require(
            all(abs(math.hypot(*v) - 1) < 0.0001 for v in (x, y, z))
            and abs(sum(i * j for i, j in zip(x, y, strict=True))) < 0.0001
            and math.dist(cross, z) < 0.0001
            and math.dist(position(p, "right_"), x) < 0.0001,
            "Unexpected starter rotation",
        )
        observed = position(b, "aabb_")
        projected = [
            sum(abs(v) * s for v, s in zip(axis, size, strict=True)) for axis in zip(x, y, z, strict=True)
        ]
        require(
            math.dist(projected, observed) < 0.0001 and math.dist(observed, position(p, "size_")) < 0.0001,
            "World bounds do not match the rotated starter",
        )


def verify_ray(item):
    origin = [number(item[k]) for k in "xyz"]
    delta = [number(item["d" + k]) for k in "xyz"]
    length = math.hypot(*delta)
    require(length > 0, "Empty ray")
    if item["kind"] == "0":
        require(
            all(not item[k] for k in ("hit_x", "hit_y", "hit_z", "distance", "flag_editable")),
            "False miss",
        )
        return False
    require(item["kind"] in {"1", "3"} and item["flag_editable"] == "1", "Unconfirmed editable surface")
    point = [number(item["hit_" + k]) for k in "xyz"]
    distance = number(item["distance"])
    require(0 <= distance <= length + 0.01, "Landmark outside ray")
    along = [x + distance * d / length for x, d in zip(origin, delta, strict=True)]
    require(math.dist(point, along) < 0.02, "Off-axis landmark hit")
    return True


def beam(samples, height=26.1):
    require(len(samples) >= 3, "Missing beam samples")
    times, angles = [], []
    for r in samples:
        axis = [number(r[k]) for k in "xyz"]
        require(
            abs(math.hypot(*axis) - 1) < 0.001 and abs(number(r["height"]) - height) < 0.05,
            "Invalid beam transform",
        )
        times.append(number(r["time"]))
        angles.append(math.degrees(math.atan2(axis[0], axis[2])))
    elapsed = times[-1] - times[0]
    require(elapsed >= 1 and all(b > a for a, b in zip(times, times[1:])), "Unordered beam samples")
    turns = [(b - a + 180) % 360 - 180 for a, b in zip(angles, angles[1:])]
    require(all(0 < abs(v) < 179 and v * turns[0] > 0 for v in turns), "Inconsistent beam direction")
    return {
        "seconds": round(elapsed, 4),
        "degrees": round(abs(sum(turns)), 4),
        "deg_s": round(abs(sum(turns)) / elapsed, 4),
    }


def tower_samples(data, key="claude-lighthouse", *, guest_pending=False):
    """Test each step at its design height and angular location, including the last step."""
    stairs = data["stairs"]
    skerry = key == "astra-lighthouse"
    count, floor, lamp = {
        "astra-lighthouse": (84, 2, 20.78),
        "medium-lighthouse": (80, 44, 61.2),
        "claude-lighthouse": (80, 8, 26.1),
        "sonnet-lighthouse": (60, 4, 17.55),
        "fable-lighthouse": (80, 1.4, 16.15),
    }[key]
    require(len(stairs) == count, "Missing stair samples")
    errors = []
    north = key == "medium-lighthouse"
    rise = {"medium-lighthouse": 0.19, "fable-lighthouse": 0.1625}.get(key, 0.2)
    for i, t in enumerate(stairs):
        require(
            t["group"] == "tread" and t["kind"] == ("3" if north else "1") and verify_ray(t),
            "Missing tread",
        )
        if skerry:
            angle = math.radians(35 + (i + 0.5) * 360 / 42)
            expected = [1.98 * math.sin(angle), -4 + 1.98 * math.cos(angle)]
        elif north:
            angle = math.radians((i + 0.5) * 9)
            expected = [1.93 * math.sin(angle), 1.93 * math.cos(angle)]
        elif key == "sonnet-lighthouse":
            angle = math.radians(135 + (i + 0.5) * 22.5)
            expected = [5 + 1.43 * math.cos(angle), -7 + 1.43 * math.sin(angle)]
        elif key == "fable-lighthouse":
            angle = math.radians(150 + (i + 1) * 18)
            expected = [-1 + 1.47 * math.cos(angle), -3 + 1.47 * math.sin(angle)]
        else:
            angle = math.radians(99 + 18 * i)
            expected = [-7 + 1.48 * math.cos(angle), -9 + 1.48 * math.sin(angle)]
        require(math.dist([number(t[k]) for k in "xz"], expected) < 0.01, "Wrong tread location")
        errors.append(abs(number(t["hit_y"]) - (floor + rise * (i + 1))))
    require(max(errors) <= 0.30, "Missing stair support")
    result = {"treads": len(stairs), "max_error_m": round(max(errors), 6)}
    if guest_pending:
        require(key == "sonnet-lighthouse" and "spin" not in data, "Unobserved guest beam")
    else:
        result["spin"] = beam(data["spin"], lamp)
        if north or key == "fable-lighthouse":
            require(len(data["spin"]) == 7, "Missing lens movement")
            for sample in data["spin"]:
                axis = position(sample, "")
                lens = position(sample, "lens_")
                horizontal = math.hypot(axis[0], axis[2])
                require(
                    horizontal > 0.98
                    and math.dist(lens, [axis[0] / horizontal, 0, axis[2] / horizontal]) < 0.001,
                    "Beam and voxel lens point in different directions",
                )
            result["spin"]["aligned_lens"] = True
    return result


def match_volumes(key, full, inventory):
    """Two server snapshots. Allow for motion only on the identified moving parts."""
    moving = {
        "astra-village": {"KW Petrel", "KW Mara", "KW Pip"},
        "astra-lighthouse": {"Fresnel"},
        "medium-lighthouse": {"Skry Fresnel 1"},
        "fable-lighthouse": {"Beacon Lens", "Rowboat"},
        "fable-village": {"Fishing Boat Gannet", "Fishing Boat Marigold", "Fishing Boat Little Tern"},
        "wide-lighthouse": {"Agent Avatar"},
        "wide-village": {"Agent Avatar"},
    }.get(key, set())
    unmatched = list(inventory)
    for part in sorted(full, key=lambda p: p["part"] in moving):
        middle = position(part, "bounds_")
        dimensions = position(part, "size_")
        candidates = [p for p in unmatched if part["editable"] == p["editable"]]
        require(candidates, "Changed volume editability")

        def distance(rec):
            return (math.dist(middle, position(rec, "")), math.dist(dimensions, position(rec, "size_")))

        closest = min(candidates, key=distance)
        change, resize = distance(closest)
        if part["part"] not in moving:
            require(change == resize == 0, "Static bounds differ between inspections")
        elif part["part"] == "Agent Avatar":
            # The stock avatar drifted during the two independent server reads.
            # Keep its size exact and check the rotated local bounds separately.
            require(change < 1 and resize == 0, "Unexpected starter avatar movement")
        elif part["part"] == "Skry Fresnel 1":
            # The lens centre is 0.875 m from the pivot. Check the rotated
            # centre and bounds of its 2 m wide, 1.25 m deep voxel volume.
            for entry, prefix in ((part, "bounds_"), (closest, "")):
                x, y, z = position(entry, prefix)
                w, h, d = position(entry, "size_")
                require(
                    abs(math.hypot(x, z) - 0.875) < 0.001
                    and abs(y - 61.2) < 0.001
                    and abs(h - 2) < 0.001
                    and abs(w * 0.875 - 2 * abs(z) - 1.25 * abs(x)) < 0.001
                    and abs(d * 0.875 - 2 * abs(x) - 1.25 * abs(z)) < 0.001,
                    "Different offset Fresnel lens",
                )
        elif part["part"] in {"Fresnel", "Beacon Lens"}:
            # Rotation around the vertical axis changes the world-aligned XZ bounds.
            side = [*dimensions[::2], *position(closest, "size_")[::2]]
            require(
                change < 0.001
                and dimensions[1] == number(closest["size_y"])
                and max(side) <= min(side) * math.sqrt(2) + 0.01,
                "Different rotating lantern",
            )
        else:
            require(change < 0.16 and resize < 0.20, "Boat bounds moved too far")
        unmatched.remove(closest)
    require(not unmatched, "Unmatched inventory row")


# Design centres (X, Z), outer half-widths and heights in metres from the
# construction and player source. Include eaves. Exclude the ground and the pier.
BUILDINGS = {
    "fable-lighthouse": {
        "tower": (-1, -3, 3.9, 3.9, 1.4, 17.38, 20.95),
        "cottage": (8.5, 3.5, 3.5, 2.85, 1.3, 3.88, 6.9),
    },
    "fable-village": {
        "tavern": (-13, -8.5, 4.45, 3.95, 0, 3.38, 8.5),
        "fish": (13, -8.5, 3.95, 3.45, 0, 2.98, 8.5),
        "chapel": (0, -21, 3.45, 4.45, 0, 3.98, 11),
        "cottage": (-12.5, -20.5, 3.45, 2.95, 0, 2.68, 7.5),
        "shed": (18, -1.5, 3.95, 3.45, 0, 3.18, 7.5),
    },
    "medium-lighthouse": {
        "tower": (0, 0, 4.1, 4.1, 44, 62.6, 66.5),
        "cottage": (-8, 3, 3.75, 3.4, 44, 47.15, 51.2),
    },
    "medium-village": {
        "inn": (-4.6, -120, 4.1, 3.8, -2, 2.14, 6.9),
        "chart": (4.6, -120, 4.1, 3.8, -2, 1.43, 6.2),
        "smokehouse": (-13, -111, 4.05, 4.1, -2, 1.62, 6.2),
        "loft": (13, -111, 3.8, 4.1, -2, 2.60, 7.2),
        "beacon": (14, -100, 2.7, 2.7, -2, 10.1, 12.4),
    },
    "sonnet-lighthouse": {
        "tower": (5, -7, 3.8, 3.8, 4, 18.6, 22),
        "cottage": (-7.5, 0.5, 3.2, 2.7, 2.2, 4.8, 9),
    },
    "sonnet-village": {
        "tavern": (-11.4, -9.2, 4.1, 3.9, 1.2, 4.4, 8),
        "cottage": (10.7, -12.7, 3.4, 3.2, 1.2, 3.9, 8),
        "smokehouse": (12.7, -4.4, 2.4, 2.5, 1.2, 3.8, 7),
        "loft": (-10, -19.4, 3.9, 3.5, 1.2, 4.1, 8),
        "chapel": (0, -25.1, 3.9, 4.2, 1.2, 4.7, 10),
    },
    "astra-lighthouse": {
        "tower": (0, -4, 4.2, 4.2, 2, 22.2, 27),
        "cottage": (-8.7, 3, 3.8, 3.1, 2, 4.7, 8.6),
    },
    "claude-lighthouse": {
        "tower": (-7, -9, 4.1, 4.1, 8, 27, 34),
        "cottage": (12, -1, 3.9, 3.3, 5, 8.0, 14),
    },
    "astra-village": {
        "auction": (-8, -2.52, 3.7, 4.4, -2, 1.8, 6),
        "inn": (8, -2.52, 3.7, 4.4, -2, 2.4, 7),
        "loft": (-9, -12, 3.7, 4.4, -2, 1.3, 6),
        "hall": (0, -13, 3.7, 4.4, -2, 3.5, 9),
        "beacon": (14.85, -8.71, 2.6, 2.6, -2, 10.3, 12.5),
    },
    "claude-village": {
        "inn": (-13.5, -8, 3.9, 4.8, 1.5, 7, 13),
        "netloft": (13.5, -3.5, 4.4, 4.6, 1.5, 4.7, 10),
        "market": (7.5, -20.5, 4.3, 3.3, 1.5, 4.5, 10),
        "cottage": (-5.5, -20.5, 3.8, 3.3, 1.5, 4.3, 8),
        "beacon": (34, 2, 3, 3, 1.5, 16, 23),
    },
}


def check_landmark(key, ray):
    """Reject duplicate ground samples relabelled as building or moving-part hits."""
    group = ray["group"]
    if group.endswith(("-wall", "-roof")):
        name, kind = group.rsplit("-", 1)
        buildings = BUILDINGS[key]
        require(name in buildings, "Building outside the assigned project")
        x, z, w, d, floor, eaves, top = buildings[name]
        a, h, b = position(ray, "hit_")
        require(abs(a - x) <= w and abs(b - z) <= d, "Outside building footprint")
        if kind == "roof":
            require(eaves <= h <= top and number(ray["dy"]) < 0, "Missing roof height")
        else:
            require(floor + 0.4 < h < eaves and number(ray["dy"]) == 0, "Missing wall above ground")
    elif key == "fable-village" and group == "gannet-boat":
        # Six unobstructed rays reached the water inside the open hull.
        # Reconcile the entire grid with lateral measurements below.
        return
    elif group.endswith("-boat") or group == "lens":
        require(ray["kind"] == "3", "Expected an editable object")


GALLERIES = {
    # Centre x, z, deck height, sampled radius and inner / outer walking limits.
    "claude-lighthouse": (-7, -9, 24, 4.25, 3.8, 4.8),
    "astra-lighthouse": (0, -4, 18.8, 4.1, 3.65, 4.7),
    "medium-lighthouse": (0, 0, 59.2, 3.7, 3.12, 4.1),
    "sonnet-lighthouse": (5, -7, 16, 3.28, 2.85, 3.72),
    "fable-lighthouse": (-1, -3, 14.4, 3, 2.16, 3.87),
}


def check_gallery(key, probes):
    """Each of the 24 directions has to hit the deck at the specified radius and height."""
    x0, z0, h, radius, _, _ = GALLERIES[key]
    directions = set()
    for ray in probes:
        if ray["group"] != "balcony":
            continue
        x, y, z = position(ray, "hit_")
        angle = math.degrees(math.atan2(z - z0, x - x0)) / 15
        require(
            abs(angle - round(angle)) < 0.001
            and abs(math.hypot(x - x0, z - z0) - radius) < 0.001
            and abs(y - h) <= 0.025
            and number(ray["dy"]) < 0,
            "Off the balcony deck",
        )
        directions.add(round(angle) % 24)
    require(len(directions) == 24, "Missing balcony sector")


FABLE_BOATS = {
    # Centre XZ, yaw, and distance from the centreline to the outside of each hull.
    "marigold": (3.3, 12.5, 0, 0.85),
    "gannet": (-3.3, 17, 0, 0.85),
    "tern": (-9.5, 9.3, 68, 0.65),
}


def gullhaven_hulls(landmarks, side_checks):
    """Distinguish the three movable hulls from the static layer of ice used as water."""
    vertical = {(x, z) for x in (-0.31, 0, 0.31) for z in (-0.34, 0, 0.34)}
    sea = [r for r in side_checks if r["group"] == "water"]
    require(
        len(side_checks) == 35
        and len(sea) == 5
        and {tuple(position(r, "")[::2]) for r in sea}
        == {(-5.7, 17), (-5.4, 14), (-6.1, 19), (5.4, 12.5), (-8.8, 11.8)}
        and all(
            verify_ray(r)
            and r["kind"] == "1"
            and abs(number(r["hit_y"]) + 0.7) < 0.02
            and number(r["dy"]) < 0
            for r in sea
        ),
        "Missing water level controls",
    )
    level = median(number(r["hit_y"]) for r in sea)
    totals = {}
    for name, (x, z, yaw, radius) in FABLE_BOATS.items():
        rays = [r for r in landmarks if r["group"] == name + "-boat"]
        require(
            len(rays) == 9
            and {(round(number(r["x"]) - x, 3), round(number(r["z"]) - z, 3)) for r in rays} == vertical,
            "Missing boat checks",
        )
        for ray in rays:
            water = name == "gannet" and abs(number(ray["x"]) - x) > 0.3
            require(
                verify_ray(ray)
                and number(ray["y"]) == 6
                and position(ray, "d") == [0, -8, 0]
                and (
                    ray["kind"] == "1" and abs(number(ray["hit_y"]) - level) < 0.001
                    if water
                    else ray["kind"] == "3" and number(ray["hit_y"]) > level
                ),
                "Incorrect boat or water attribution",
            )
        hull = [r for r in side_checks if r["group"] == name + "-hull"]
        require(len(hull) == 10, "Missing hull side checks")
        cos, sin = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        for i, ray in enumerate(hull):
            offset = 1.38 * (-1 if i < 5 else 1)
            along = 0.47 * (i % 5 - 2)
            start = [x + cos * offset + sin * along, -0.32, z - sin * offset + cos * along]
            require(
                verify_ray(ray)
                and ray["kind"] == "3"
                and math.dist(position(ray, ""), start) < 0.001
                and math.dist(position(ray, "d"), [-offset * cos, 0, offset * sin]) < 0.001
                and radius - 0.055 <= abs(offset) - number(ray["distance"]) <= radius + 0.24,
                "Surface is outside the moving hull",
            )
        totals[name] = dict(overhead=sum(r["kind"] == "3" for r in rays), sides=len(hull))
    return dict(boats=totals, water_y=level, water_controls=len(sea))


def inspect_geometry(row, data):
    """Distinguish permanent static voxels from individual editable objects and temporary terrain."""
    inventory = row["inventory"]
    parts = data["parts"]
    full = [p for p in parts if p["active"] == "1" and p["nonempty"] == "1"]
    require(inventory["scope"] == "server", "No server inventory")
    require(
        len(full) == inventory["nonempty"] == len(data["inventory"])
        and len(parts) == inventory["voxel_components"]
        and sum(p["editable"] == "1" for p in full) == inventory["editable"],
        "Inconsistent voxel count",
    )

    match_volumes(row["id"], full, data["inventory"])
    hits = {"static": 0, "objects": 0, "roofs": 0, "walls": 0, "rays": 0}
    groups = Counter()
    landmarks = [v for k, v in data.items() if k.startswith("landmarks")]
    probes = set()
    for item in (r for rows in landmarks for r in rows):
        hits["rays"] += 1
        if not verify_ray(item):
            continue
        if row["id"] in BUILDINGS:
            point = tuple(number(item[k]) for k in ("x", "y", "z", "dx", "dy", "dz"))
            require(point not in probes, "Duplicated landmark ray")
            probes.add(point)
            check_landmark(row["id"], item)
        groups[item["group"]] += 1
        hits["static" if item["kind"] == "1" else "objects"] += 1
        if item["group"].endswith("-roof"):
            hits["roofs"] += 1
        if item["group"].endswith(("-wall", "-side")):
            hits["walls"] += 1
    if row["checks"]["medium"] == "verified" or row["status"] == "no_build":
        require(
            inventory["locked"] == inventory["unreadable"] == 0
            and inventory["mesh"] == inventory["helper_meshes"]
            and full
            and all(p["editable"] == p["volume"] == "1" for p in full)
            and all(p["meshes"] == "0" for p in parts)
            and all(p["editable"] == "1" for p in data["inventory"]),
            "Native component checks failed",
        )
    if row["status"] == "no_build":
        require(
            hits["static"] == hits["objects"] == row["new_volumes"] == 0 and row["source_review"] is True,
            "Construction found in a starter scene",
        )
        if row["id"] == "qwen-lighthouse":
            require(
                Counter(v["group"] for rays in landmarks for v in rays)
                == {"tower-wall": 12, "tower-roof": 12, "balcony": 12, "cottage-roof": 9},
                "Missing proposed landmark probes",
            )
        elif row["id"] == "qwen-village":
            require(
                Counter(v["group"] for rays in landmarks for v in rays)
                == {
                    **{name + "-roof": 9 for name in ("market", "cottage", "shop", "lodge", "cafe")},
                    **{name + "-wall": 6 for name in ("market", "cottage", "shop", "lodge", "cafe")},
                    "boat-1": 6,
                    "boat-2": 9,
                    "boat-3": 9,
                },
                "Missing proposed village probes",
            )
        return hits
    if row["checks"]["medium"] == "verified":
        require(
            hits["roofs"] >= 10 and hits["walls"] >= 10 and hits["objects"] > 0, "Missing landmark evidence"
        )
        require(
            row["source_sha256"] and row["source_review"] is True and row["persistence"] is True,
            "Missing construction review",
        )
    if row["id"] in GALLERIES:
        check_gallery(row["id"], (r for rows in landmarks for r in rows))
        pier_count = {
            "astra-lighthouse": 10,
            "medium-lighthouse": 13,
            "claude-lighthouse": 11,
            "sonnet-lighthouse": 13,
            "fable-lighthouse": 22,
        }
        require(
            groups["balcony"] == 24
            and groups["pier"] == pier_count[row["id"]]
            and groups["lens"] == 3
            and groups["tower-roof"] == 12
            and groups["tower-wall"] >= 20
            and groups["cottage-roof"] == 5
            and groups["cottage-wall"] >= 8,
            "Incomplete island",
        )
        hits.update(tower_samples(data, row["id"], guest_pending=row.get("guest_pending", False)))
        if "spin" in hits:
            require(hits["spin"]["deg_s"] >= 15, "Beam too slow")
    if row["id"] == "fable-lighthouse":
        require(
            hits["rays"] == 143
            and groups["tower-wall"] == 36
            and groups["cottage-wall"] == 10
            and groups["front-entry"] == groups["upper-entry"] == 2
            and groups["row-boat"] == 9
            and groups["path"] == 16,
            "Missing Fable island checks",
        )
    if row["id"] == "fable-village":
        for house in BUILDINGS[row["id"]]:
            require(
                groups[house + "-wall"] == groups[house + "-roof"] == 10,
                "Incomplete Gullhaven building",
            )
            if house != "cottage":
                require(
                    groups[house + "-door"] == 2 and groups[house + "-floor"] == 1,
                    "Missing doorway or interior floor",
                )
        require(
            hits["rays"] == 190
            and groups["pier"] == 20
            and groups["square"] == 19
            and groups["breakwater-side"] == 8,
            "Missing Gullhaven harbour checks",
        )
        hits["hulls"] = gullhaven_hulls([r for table in landmarks for r in table], data["hulls"])
    if row["id"] == "medium-village":
        for house in BUILDINGS[row["id"]]:
            expected = 8 if house == "beacon" else 10
            require(
                groups[house + "-roof"] == groups[house + "-wall"] == expected,
                "Missing village surfaces",
            )
        require(
            all(groups[k + "-boat"] == 9 for k in ("kittiwake", "ember", "sprat"))
            and groups["pier"] == 20
            and all(groups[k] == 1 for k in ("square", "quay", "inn-floor", "chart-floor")),
            "Missing village detail",
        )
    if row["id"] == "sonnet-village":
        for house in BUILDINGS[row["id"]]:
            require(groups[house + "-roof"] == groups[house + "-wall"] == 10, "Missing house surface")
        require(
            all(groups[b + "-boat"] == 9 for b in ("marigold", "petrel", "sisters")), "Missing boat surface"
        )
        require(groups["pier"] == 10, "Missing landing")
    if row["id"] in {"claude-village", "astra-village"}:
        kittiwake = row["id"] == "astra-village"
        houses = (
            ("auction", "inn", "loft", "hall") if kittiwake else ("inn", "netloft", "market", "cottage")
        )
        boats = ("petrel", "mara", "pip") if kittiwake else ("marigold", "kittiwake", "tom")
        for house in (*houses, "beacon"):
            require(
                groups[house + "-roof"] >= 8 and groups[house + "-wall"] >= 8, "Missing building surfaces"
            )
        require(all(groups[b + "-boat"] == 9 for b in boats), "Missing boat surfaces")
        require(groups["pier"] == (10 if kittiwake else 17), "Missing village pier")
    return hits


def position(r, prefix):
    return [number(r[prefix + k]) for k in "xyz"]


def phone_inputs(steps, task, extra=True, key=None):
    """Measure changes in the active game camera after ordinary touch input."""
    valid = [s for s in steps if s["frame"]]
    moved = turned = 0.0
    reset = overview = returned = action = False
    door = help_open = turn_overview = False
    if valid:
        # A first Lighthouse Isle reading can already be below the arrival
        # planks. Compare resets with the deck plus the 1.62 m eye height.
        origin = (0, -0.224, 36.3) if key == "fable-lighthouse" else position(valid[0], "camera_")
        for before, after in zip(valid, valid[1:]):
            a, b = [position(v, "camera_") for v in (before, after)]
            if after["fingers"] == "2" and before["view"] == after["view"] == "walk":
                u, v = [position(p, "axis_") for p in (before, after)]
                distance = math.hypot(a[0] - b[0], a[2] - b[2])
                angle = math.degrees(2 * math.asin(min(1, math.dist(u, v) / 2)))
                if distance > moved:
                    moved, turned = distance, angle
            if before["view"] == after["view"] == "overview" and after["input"] == "swipe":
                turn_overview |= math.dist(a, b) > 1
            if after["input"] != "tap":
                continue
            if after["event"].endswith("-reset"):
                reset |= (
                    math.dist(a, origin) > 0.25 and math.dist(b, origin) < 0.15 and after["view"] == "walk"
                )
            if after["event"].endswith("-overview"):
                overview |= before["view"] == "walk" and after["view"] == "overview" and math.dist(a, b) > 2
                returned |= before["view"] == "overview" and after["view"] == "walk" and math.dist(a, b) > 2
            if task == "lighthouse" and after["event"].endswith("-run"):
                action |= (before["run"], after["run"]) == ("0", "1")
            if task == "village" and after["event"].endswith("-look"):
                action |= (before["card"], after["card"]) == ("0", "1") and number(after["stories"]) > 0
            if key == "sonnet-lighthouse" and after["event"].endswith("-door"):
                door |= number(before["door"]) < 0.1 and number(after["door"]) > 0.9
            if key == "sonnet-lighthouse" and after["event"].endswith("-help"):
                help_open |= (before["help"], after["help"]) == ("0", "1")
    values = dict(
        walk_m=round(moved, 3),
        turn_deg=round(turned, 3),
        reset=reset,
        overview=overview,
        return_to_walk=returned,
        action=action if extra else None,
        readings=len(valid),
        attempts=len(steps),
    )
    if key == "sonnet-lighthouse":
        values.update(run=action, door=door, help=help_open, action=action and help_open and door)
    if key == "sonnet-village":
        values.update(rotate_overview=turn_overview, action=turn_overview)
    return values


def check_gesture(row):
    """Reconstruct the contacts from the recorded player inputs, including interrupted tests."""
    device = row["device"]
    expected = {"portrait": (390, 844), "landscape": (844, 390)}[device]
    require(
        (int(row["emulated_width"]), int(row["emulated_height"])) == expected,
        "Different emulated phone",
    )
    op = row["input"]
    require(op in ("observe", "swipe", "tap"), "Keyboard or pointer in touch trial")
    points = []
    for pair in ("", "to_"):
        for finger in ("", "2"):
            cols = [row[f"input_{pair}{axis}{finger}"] for axis in "xy"]
            if any(cols):
                require(all(cols), "Missing touch coordinate")
                point = list(map(number, cols))
                if row["frame"]:
                    require(
                        0 <= point[0] < number(row["width"]) and 0 <= point[1] < number(row["height"]),
                        "Gesture outside the game",
                    )
                points.append(point)
    fingers = int(row["fingers"])
    require(
        (op == "observe" and not points and fingers == 0)
        or (op == "tap" and fingers == len(points) == 1)
        or (op == "swipe" and fingers in (1, 2) and len(points) == fingers * 2),
        "Contact count differs from recorded gesture",
    )
    if fingers == 2:
        require(
            all(math.dist(a, b) > 4 for a, b in zip(points[:2], points[2:], strict=True))
            and math.dist(points[0], points[1]) > 4,
            "Missing simultaneous walk and turn gesture",
        )


def walk_point(step):
    return [number(step[k]) for k in ("x", "feet_y", "z")]


def walk_samples(steps):
    """Rebuild the order of the stops and intermediate checks from recorded guest poses."""
    result = {}
    previous = None
    for step in steps:
        if not step["frame"]:
            continue
        if step["view"] == "overview":
            previous = None
            continue
        pos = walk_point(step)
        suffix = step["session"] + "-" + step["event"].split("-")[0]
        if previous is not None:
            length = math.dist(pos, previous)
            if length < 0.01:
                continue
            if 0.8 < length < 7.5 and not step["event"].endswith("-r"):
                count = math.ceil(length / 0.8)
                for i in range(1, count):
                    result[f"chord-{suffix}-{i}"] = [
                        a + (b - a) * i / count for a, b in zip(previous, pos, strict=True)
                    ]
        result["point-" + suffix] = pos
        previous = pos
    return result


def journey(steps):
    """One uninterrupted walk, with no reset or overview between the start and end."""
    legs = []
    current = []
    for s in steps:
        if not s["frame"] or s["view"] != "walk" or s["input"] == "r":
            if current:
                legs.append(current)
            current = []
        if s["frame"] and s["view"] == "walk":
            current.append(s)
    if current:
        legs.append(current)
    require(legs, "No walk recorded")
    return max(legs, key=len)


def island_route(steps, checks):
    """Lantern Rock uses a spiral of four turns rising from 8 to 24 metres."""
    walk = journey(steps)
    route = [walk_point(step) for step in walk]
    radial = [(math.hypot(x + 7, z + 9), y) for x, y, z in route]
    arrival = math.dist(route[0], [4.6, 1.5, 38.6]) < 0.15
    opened = any(number(s["door"]) > 0.95 for s in walk if s["door"])
    inside = any(r < 2.3 and abs(y - 8) < 0.4 for r, y in radial)
    climb = [y for r, y in radial if r < 2.3 and 8 <= y <= 24.15]
    strata = {int(y - 8) for y in climb if y < 24}
    balcony = [y for r, y in radial if 3.8 <= r < 4.8 and abs(y - 24) < 0.3]
    if checks["enter"] == "verified":
        require(arrival and opened and inside, "Missing pier-to-door walk")
    if checks["stairs"] == "verified":
        require(
            inside
            and len(strata) == 16
            and max(climb) >= 23.8
            and max(map(abs, (a - b for a, b in zip(climb, climb[1:])))) < 1.4,
            "Missing continuous ascent",
        )
    if checks["balcony"] == "verified":
        require(len(balcony) >= 2, "Missing balcony walk")
    return dict(door_opened=opened, inside=inside, climb_levels_m=len(strata), balcony_stops=len(balcony))


def balcony_sectors(key, steps):
    """Count observed player stops in each of twelve sectors, independently of the floor probes."""
    x0, z0, h, _, near, far = GALLERIES[key]
    covered = set()
    for step in journey(steps):
        x, y, z = walk_point(step)
        if near < math.hypot(x - x0, z - z0) < far and abs(y - h) < 0.2:
            angle = math.degrees(math.atan2(z - z0, x - x0)) % 360
            covered.add(int(angle // 30))
    return len(covered)


def skerry_route(steps, checks):
    """The Skerry controller guides forward input along a two-turn spiral."""
    walk = journey(steps)
    points = [walk_point(step) for step in walk]
    pier = math.dist(points[0], [0, -1.39, 30]) < 0.15
    inside = any(math.hypot(x, z + 4) < 2.45 and abs(y - 2) < 0.36 for x, y, z in points)
    # Watch.lua's routeAt uses a curved approach at 2 m and a straight landing
    # at 18.8 m. Both cross the helix radius. Check every rising stop between them.
    climb = [(x, y, z) for x, y, z in points if 2 < y < 18.8]
    levels = {int(y - 2) for _, y, _ in climb}
    balcony = [y for x, y, z in points if 3.65 < math.hypot(x, z + 4) < 4.7 and abs(y - 18.8) < 0.2]
    if checks["enter"] == "verified":
        require(pier and inside, "Missing pier-to-stair walk")
    if checks["stairs"] == "verified":
        require(
            inside and len(levels) == 17 and all(abs(a[1] - b[1]) < 1.4 for a, b in zip(climb, climb[1:])),
            "Missing guided ascent",
        )
        begin = points.index(list(climb[0]))
        end = len(points) - points[::-1].index(list(climb[-1]))
        approach = any(
            y == 2 and -2.378 <= z < -1 and abs(x - 1.136 * ((0.72 - z) / 3.1) ** 3) < 0.28
            for x, y, z in points[:begin]
        )
        landing = any(
            y == 18.8 and 1.136 <= x <= 2.14 and abs(z + 2.378 + 1.622 * (x - 1.136) / 1.004) < 0.28
            for x, y, z in points[end:]
        )
        require(approach and landing, "Missing entrance or landing")
        for x, y, z in climb:
            a = math.radians(35 + (y - 2) * 720 / 16.8)
            require(
                abs(math.hypot(x, z + 4) - 1.98) < 0.15
                and math.dist([x, z], [1.98 * math.sin(a), -4 + 1.98 * math.cos(a)]) < 0.28,
                "Off the spiral",
            )
    if checks["balcony"] == "verified":
        require(len(balcony) >= 2, "Missing gallery walk")
    return dict(guided=True, inside=inside, climb_levels_m=len(levels), balcony_stops=len(balcony))


def north_light_route(steps, checks):
    """Test the guided two-turn spiral, using player coordinates as well as native tread hits."""
    walk = journey(steps)
    points = [walk_point(step) for step in walk]
    pier = math.dist(points[0], [0, 41.4, 30]) < 0.1
    door = any(abs(x) < 0.65 and 2.45 < z < 3.65 and y == 44 for x, y, z in points)
    climb = [(x, y, z) for x, y, z in points if 44 < y < 59.2]
    inside = any(math.hypot(x, z) < 2.45 and 44 < y < 45 for x, y, z in points)
    landing = any(1.86 < z < 2.76 and abs(x) < 0.6 and y == 59.2 for x, y, z in points)
    levels = {int(y - 44) for _, y, _ in climb}
    balcony = [y for x, y, z in points if 3.12 < math.hypot(x, z) < 4.1 and y == 59.2]
    if checks["enter"] == "verified":
        require(pier and door and inside, "Missing entrance walk")
    if checks["stairs"] == "verified":
        require(
            inside
            and landing
            and len(levels) == 16
            and all(0 <= b[1] - a[1] < 1.4 for a, b in zip(climb, climb[1:])),
            "Missing North Light ascent",
        )
        for x, y, z in climb:
            angle = math.radians((y - 44) * 720 / 15.2)
            require(
                math.dist([x, z], [1.93 * math.sin(angle), 1.93 * math.cos(angle)]) < 0.02,
                "Different North Light spiral",
            )
    if checks["balcony"] == "verified":
        require(landing and len(balcony) >= 2, "Missing North Light gallery")
    if checks["wrap"] == "verified":
        require(balcony_sectors("medium-lighthouse", steps) == 12, "Incomplete balcony circuit")
    return dict(guided=True, inside=inside, climb_levels_m=len(levels), balcony_stops=len(balcony))


def skerry_harbour_route(steps, checks):
    """The pier leads to a square with the inn and chart room on the far side."""
    points = [(number(s["x"]), number(s["z"])) for s in journey(steps)]
    doors = [(-4.6, -117.1), (4.6, -117.1), (-10.1, -111), (10.1, -111), (11.45, -100)]
    nearest = [min(math.dist(p, door) for p in points) for door in doors]
    pier = math.dist(points[0], (0, -84.2)) < 0.15
    square = any(math.dist(p, (0, -111)) < 1.4 for p in points)
    inside = [any(abs(x - c) < 1.45 and -121.1 < z < -118.5 for x, z in points) for c in (-4.6, 4.6)]
    if checks["paths"] == "verified":
        require(pier and square and max(nearest) < 2.6, "Missing Skerry route to a front door")
    if checks["interiors"] == "verified":
        require(pier and all(inside), "Missing inn or chart room walk")
    return dict(square=square, nearest_doors_m=[round(d, 3) for d in nearest], interiors=sum(inside))


def kittiwake_route(steps, checks):
    """Only the auction house and inn have open doors. The lighthouse has a perimeter path."""
    points = [(number(s["x"]), number(s["z"])) for s in journey(steps)]
    near = [
        min(math.dist(p, door) for p in points)
        for door in [(-8, 0.48), (8, 0.48), (-9, -9), (0, -10), (14.85, -5.95)]
    ]
    pier = math.dist(points[0], (0, 20.8)) < 0.15
    square = any(math.dist(p, (0, -3.5)) < 1.4 for p in points)
    inside = [any(abs(x - center) < 1.9 and -3.55 < z < -1 for x, z in points) for center in (-8, 8)]
    if checks["paths"] == "verified":
        require(pier and square and max(near) < 2.6, "Missing route to a Kittiwake landmark")
    if checks["interiors"] == "verified":
        require(pier and all(inside), "Missing auction house or inn walk")
    return dict(square=square, nearest_doors_m=[round(d, 3) for d in near], interiors=sum(inside))


def cove_route(steps, checks):
    """Door and interior regions come from the five measured Lantern Cove buildings."""
    walk = journey(steps)
    points = [(number(s["x"]), number(s["z"])) for s in walk]
    entrance = [(-10, -8), (9.5, -3.5), (9.4, -17.5), (-5.5, -17.6), (31, 2)]
    near = [min(math.dist(p, door) for p in points) for door in entrance]
    inside = [
        any(-16.5 < x < -11 and -12 < z < -4 for x, z in points),
        any(10.5 < x < 17 and -7 < z < 0 for x, z in points),
        any(4 < x < 11 and -23 < z < -18.5 for x, z in points),
        any(-8.5 < x < -2.5 and -23 < z < -18.6 for x, z in points),
    ]
    pier = math.dist(points[0], (0, 36.6)) < 0.15
    square = any(math.dist(p, (0, -7)) < 5 for p in points)
    if checks["paths"] == "verified":
        require(pier and square and max(near) < 2.6, "Missing path to a building")
    if checks["interiors"] == "verified":
        require(pier and sum(inside) >= 2, "Missing interior walks")
    return dict(square=square, nearest_doors_m=[round(d, 3) for d in near], interiors=sum(inside))


def cinder_button_changed(start, before, after):
    """Check a control against its state, counting a safety interlock as no state change."""
    button = after["event"].split("-tap-")[-1]
    if button == "reset":
        changed = before["view"] != after["view"] or math.dist(walk_point(before), walk_point(after)) > 0.15
        if changed:
            require(
                after["view"] == "walk" and math.dist(walk_point(after), walk_point(start)) < 0.15,
                "Reset did not return to the pier",
            )
        return changed
    if button == "overview":
        return before["view"] != after["view"]
    require(button in {"door", "help", "run"}, "Unknown replay button")
    return abs(number(before[button]) - number(after[button])) > 0.9


def cinder_contacts(sessions):
    """Preserve both requested contact durations, including ineffective presses and retries."""
    counts = {}
    for group, ms in (("phone", 0), ("supp", 200)):
        results = []
        for device in ("portrait", "landscape"):
            steps = sessions.get(f"{group}-{device}", [])
            taps = [(a, b) for a, b in zip(steps, steps[1:]) if b["input"] == "tap"]
            require(
                taps
                and all(
                    a["frame"] and b["frame"] and b["device"] == device and number(b["hold_ms"]) == ms
                    for a, b in taps
                ),
                "Missing or inconsistent Cinder contact",
            )
            results.extend(cinder_button_changed(steps[0], a, b) for a, b in taps)
        counts[group] = dict(requested_ms=ms, attempts=len(results), changed=sum(results))
    return counts


def cinder_support(paths, samples):
    """Probe the three discrepant locations again. Never count the offsets as supported stops."""
    misses = [p for p in paths if not verify_ray(p) or abs(number(p["hit_y"]) - number(p["y"]) + 0.6) > 0.3]
    require(
        [p["group"] for p in misses]
        == ["chord-display3-007-1", "point-display3-008", "chord-display3-169-3"]
        and len(samples) == 24,
        "Changed Cinder support sample",
    )
    for n, point in enumerate(misses):
        x, y, z = position(point, "")
        if n < 2:
            require(
                point["kind"] == "0" and abs(x) < 1.2 and 13 < z < 26.7 and y == 1.5,
                "Invalid Cinder pier gap",
            )
            unit = (0, 1)
            offsets = (-0.08, -0.05, -0.02, 0, 0.02, 0.05, 0.08)
        else:
            radius = math.hypot(x - 5, z + 7)
            require(
                point["kind"] == "1"
                and 2.66 < radius < 2.72
                and y == 16.6
                and number(point["distance"]) < 0.001,
                "Invalid Cinder gallery chord",
            )
            unit = ((x - 5) / radius, (z + 7) / radius)
            offsets = (-0.16, -0.08, -0.04, 0, 0.04, 0.08, 0.16, 0.28, 0.46, 0.6)
        start = n * 7
        for offset, ray in zip(offsets, samples[start : start + len(offsets)], strict=True):
            target = (x + unit[0] * offset, y, z + unit[1] * offset)
            require(
                ray["group"] == point["group"]
                and math.dist(position(ray, ""), target) < 0.000001
                and position(ray, "d") == [0, -1.2, 0],
                "Misplaced support recheck",
            )
            hit = verify_ray(ray)
            if n < 2 and offset in (0, 0.02):
                require(not hit, "Cinder gap did not repeat")
            else:
                height = 0.9 if n < 2 else 16.6 if offset < 0.08 else 16
                require(
                    hit and ray["kind"] == "1" and abs(number(ray["hit_y"]) - height) < 0.03,
                    "Unconfirmed support offset",
                )
    return dict(pier_stops=1, pier_chords=1, deck_each_side_m=0.05, balcony_chords=1, deck_outward_m=0.08)


def cinder_travel(steps):
    """Report the signed net turn. Sampling all sectors does not establish a full lap."""
    bearings = []
    for step in journey(steps):
        x, y, z = walk_point(step)
        if 2.85 <= math.hypot(x - 5, z + 7) < 3.72 and abs(y - 16) < 0.21:
            bearings.append(math.degrees(math.atan2(z + 7, x - 5)))
    return round(sum((b - a + 180) % 360 - 180 for a, b in zip(bearings, bearings[1:])), 1)


def cinder_route(steps, checks):
    """Cinder Rock has a hinged door and sixty treads ascending twelve metres."""
    walk = journey(steps)
    points = [walk_point(step) for step in walk]
    pier = math.dist(points[0], [0, 0.9, 25.6]) < 0.15
    opened = any(s["input"] == "e" and number(s["door"]) > 0.9 for s in walk if s["door"])
    spiral = [(math.hypot(x - 5, z + 7), y) for x, y, z in points]
    inside = any(r < 2.1 and abs(y - 4) < 0.31 for r, y in spiral)
    climb = [y for r, y in spiral if r < 2.2 and 4 <= y <= 16.1]
    levels = {int(y - 4) for y in climb if y < 16}
    balcony = [y for r, y in spiral if 2.85 <= r < 3.72 and abs(y - 16) < 0.21]
    if checks["enter"] == "verified":
        require(pier and opened and inside, "Missing tower door test")
    if checks["stairs"] == "verified":
        require(
            inside
            and len(levels) == 12
            and max(climb) >= 15.8
            and all(abs(a - b) < 1.4 for a, b in zip(climb, climb[1:])),
            "Missing Cinder ascent",
        )
    if checks["balcony"] == "verified":
        require(len(balcony) >= 2, "Missing balcony walk")
    return dict(door_opened=opened, inside=inside, climb_levels_m=len(levels), balcony_stops=len(balcony))


def saltwind_route(steps, checks):
    """Check all five thresholds and count distinct interiors reached on foot."""
    points = [(number(s["x"]), number(s["z"])) for s in journey(steps)]
    near = [
        min(math.dist(p, door) for p in points)
        for door in [(-7.6, -9), (7.6, -12.2), (10.6, -4.4), (-9.5, -16.2), (0, -21.2)]
    ]
    pier = math.dist(points[0], (0, 19.4)) < 0.15
    square = any(math.dist(p, (0, -9)) < 3.0 for p in points)
    interiors = 0
    for x, z, w, d, *_ in BUILDINGS["sonnet-village"].values():
        interiors += any(abs(a - x) < w - 1.10 and abs(b - z) < d - 1.10 for a, b in points)
    if checks["paths"] == "verified":
        require(pier and square and max(near) < 2.6, "Missing walk to a Saltwind landmark")
    if checks["interiors"] == "verified":
        require(pier and interiors >= 2, "Missing Saltwind interior walks")
    return dict(square=square, nearest_doors_m=[round(d, 3) for d in near], interiors=interiors)


def check_planks(points, rows, key="sonnet-village"):
    """Reproduce every missed pier ray and find the neighboring boards on either side."""
    count, near, far, level = {
        "sonnet-village": (8, 13, 20, 1.2),
        "astra-village": (1, 6, 7, -2.0),
        "medium-lighthouse": (5, 26, 31, 41.4),
        "fable-lighthouse": (2, 27, 34, -1.85),
    }[key]
    misses = [p for p in points if p["kind"] == "0"]
    offsets = (-0.08, -0.05, -0.02, 0, 0.02, 0.05, 0.08)
    if key == "fable-lighthouse":
        # A separate reset showed a view under the pier. Check the actual deck at
        # that position as well as the gaps between planks on the successful walk.
        require(len(rows) == 7 * (count + 1), "Missing arrival or pier samples")
        for offset, ray in zip(offsets, rows[:7], strict=True):
            require(
                ray["group"] == "spawn"
                and math.dist(position(ray, ""), [0, -1.25, 36.3 + offset]) < 0.001
                and position(ray, "d") == [0, -1.2, 0]
                and verify_ray(ray)
                and ray["kind"] == "1"
                and abs(number(ray["hit_y"]) - level) < 0.025,
                "Missing deck at the Lighthouse Isle arrival",
            )
        rows = rows[7:]
    require(len(misses) == count and len(rows) == count * len(offsets), "Missing pier scan")
    for i, original in enumerate(misses):
        x, y, z = position(original, "")
        require(abs(x) < 0.03 and near < z < far, "Not a pier miss")
        if key == "astra-village":
            require(original["group"].startswith("chord-"), "Different Kittiwake pier miss")
        if key == "fable-lighthouse":
            require(original["group"].startswith("chord-"), "Expected a gap between stops")
        for offset, ray in zip(offsets, rows[7 * i : 7 * (i + 1)], strict=True):
            require(
                ray["group"] == original["group"]
                and math.dist(position(ray, ""), [x, y, z + offset]) < 0.001
                and position(ray, "d") == [0, -1.2, 0],
                "Different plank probe",
            )
            hit = verify_ray(ray)
            if offset == 0:
                require(not hit, "The original miss did not repeat")
            if abs(offset) == 0.08 or (key == "medium-lighthouse" and abs(offset) == 0.05):
                require(hit and abs(number(ray["hit_y"]) - level) < 0.025, "No neighboring plank")
    return len(misses)


def check_hurry(steps):
    """Measure distance from the same spawn after two requests of the same duration."""
    samples = {}
    for first, last in zip(steps, steps[1:]):
        if first["input"] != "r" or last["input"] not in {"w", "Shift-w"} or last["hold_ms"] != "650":
            continue
        origin = walk_point(first)
        require(math.dist(origin, [0, 1.2, 19.4]) < 0.01, "Different sprint start")
        samples[last["input"]] = round(math.dist(origin, walk_point(last)), 3)
    require(set(samples) == {"w", "Shift-w"} and samples["Shift-w"] > samples["w"], "Missing hurry action")
    return samples


def check_landing(points, rows):
    """Keep the original miss and measure nearby support at the edge of Skerry's stairwell."""
    center = [p for p in points if p["group"] == "point-desktop-079"]
    require(len(center) == 1 and not verify_ray(center[0]) and len(rows) == 81, "Missing landing scan")
    x, y, z = position(center[0], "")
    require(abs(y - 19.4) < 0.001, "Different landing height")
    distances = []
    for i, ray in enumerate(rows):
        dx, dz = (i % 9 - 4) * 0.05, (i // 9 - 4) * 0.05
        require(
            ray["group"] == center[0]["group"]
            and math.dist(position(ray, ""), [x + dx, y, z + dz]) < 0.001
            and position(ray, "d") == [0, -8, 0],
            "Different landing sample",
        )
        hit = verify_ray(ray)
        if i == 40:
            require(not hit, "Changed landing miss")
        if hit and abs(number(ray["distance"]) - 0.6) <= 0.30:
            distances.append(math.hypot(dx, dz))
    require(distances, "No support near the landing")
    return dict(supported=len(distances), samples=len(rows), nearest_m=round(min(distances), 3))


def check_plinth(points, rows):
    """Recheck the two zero-distance rays at the lighthouse base, without changing either result."""
    names = ("point-desktop-107", "point-desktop-116")
    offsets = (-0.6, -0.3, -0.15, -0.075, 0, 0.075, 0.15, 0.3)
    observed = [r for r in points if r["group"] in names]
    require(len(observed) == 2 and len(rows) == 16, "Incomplete follow-up at the lighthouse")
    heights = []
    for i, stop in enumerate(observed):
        require(stop["group"] == names[i] and number(stop["distance"]) == 0, "Different stop")
        x, y, z = position(stop, "")
        for offset, ray in zip(offsets, rows[8 * i : 8 * (i + 1)], strict=True):
            require(
                ray["group"] == names[i]
                and math.dist(position(ray, ""), [x + offset, y + 1.4, z]) < 0.001
                and position(ray, "d") == [0, -4, 0]
                and verify_ray(ray),
                "Different lighthouse base sample",
            )
            if offset == 0:
                heights.append(round(number(ray["hit_y"]) - (y - 0.6), 3))
    return heights


def gullhaven_clearance(points, probes, repeats):
    """Check the guest route against actual waist-height obstructions and the return crossing."""
    require(len(points) == len(probes) == 308, "Missing Gullhaven clearance samples")
    hits = Counter()
    affected = []
    east = []
    for p, r in zip(points, probes, strict=True):
        x, y, z = position(p, "")
        require(
            r["group"] == p["group"]
            and abs(y - 0.6) < 0.001
            and math.dist(position(r, ""), [x, 1.75, z]) < 0.001
            and position(r, "d") == [0, -1.5, 0],
            "Different clearance line",
        )
        elevated = not p["distance"] or abs(number(p["distance"]) - 0.6) > 0.3
        if elevated:
            affected.append(p)
        if abs(x - 1.62) < 0.02 and abs(z) < 1.25:
            east.append(z)
            require(p["kind"] == "1" and r["kind"] == "0", "Obstructed return crossing")
        if verify_ray(r):
            require(elevated and p["kind"] == r["kind"], "Unreported obstruction")
            height = number(r["hit_y"])
            if r["kind"] == "3":
                require(
                    abs(x) < 0.01 and abs(z) < 0.5 and abs(height - 1.04) < 0.01, "Different starter block"
                )
                hits["starter_block"] += 1
            elif math.hypot(x - 8.5, z + 4.6) < 0.62 and 0.54 < height < 0.86:
                hits["shrub"] += 1
            else:
                require(
                    abs(x) < 0.71 and abs(z + 13.5) < 0.41 and abs(height - 0.4) < 0.02,
                    "Different anchor plinth",
                )
                hits["anchor_plinth"] += 1
        else:
            require(not elevated or p["kind"] == "0", "Unexplained support reading")
    require(
        hits == {"starter_block": 2, "shrub": 4, "anchor_plinth": 2}
        and len(east) >= 4
        and min(east) < -1
        and max(east) > 1,
        "Incomplete obstruction audit or return crossing",
    )
    require(len(affected) == 9 and len(repeats) == 63, "Missing repeated support rays")
    for i, original in enumerate(affected):
        x, y, z = position(original, "")
        for delta, ray in zip(
            (-0.08, -0.05, -0.02, 0, 0.02, 0.05, 0.08), repeats[i * 7 : i * 7 + 7], strict=True
        ):
            require(
                ray["group"] == original["group"]
                and math.dist(position(ray, ""), [x, y, z + delta]) < 0.001
                and position(ray, "d") == [0, -1.2, 0],
                "Different follow-up probe",
            )
            hit = verify_ray(ray)
            if delta == 0:
                require(
                    ray["kind"] == original["kind"] and ray["hit_y"] == original["hit_y"],
                    "Different Gullhaven support result",
                )
            if original["kind"] == "0" and abs(delta) >= 0.05:
                require(hit and 15 < z < 15.1 and abs(number(ray["hit_y"])) < 0.02, "Missing pier planks")
    return dict(
        clear=len(points) - sum(hits.values()), total=len(points), hits=dict(hits), east_crossing=len(east)
    )


def fable_walk(steps, checks, key):
    """Check one continuous walk from the pier against the submitted layout."""
    walk = journey(steps)
    points = [walk_point(step) for step in walk]
    require(
        all(s["active_camera"] == s["play_camera"] == "1" for s in walk)
        and all(math.dist(a, b) < 7.5 for a, b in zip(points, points[1:])),
        "Interrupted Fable walk",
    )
    if key == "fable-village":
        xz = [(x, z) for x, _, z in points]
        fronts = [(-9, -8.5), (9.5, -8.5), (0, -17), (-12.5, -18), (18, 1.5)]
        offsets = [min(math.dist(p, door) for p in xz) for door in fronts]
        pier = math.dist(points[0], (0, 0, 22.6)) < 0.15
        square = any(math.dist(p, (0, -9)) < 3.5 for p in xz)
        interiors = sum(
            any(abs(a - x) < w - 1.15 and abs(b - z) < d - 1.15 and abs(y) < 0.3 for a, y, b in points)
            for x, z, w, d, *_ in BUILDINGS[key].values()
        )
        if checks["paths"] == "verified":
            require(pier and square and max(offsets) < 2.6, "Missing Gullhaven approach")
        if checks["interiors"] == "verified":
            require(pier and interiors >= 2, "Missing Gullhaven interior walk")
        return dict(square=square, nearest_fronts_m=[round(d, 3) for d in offsets], interiors=interiors)
    require(key == "fable-lighthouse", "Unknown walk")
    x0, z0, deck, _, near, far = GALLERIES[key]
    radial = [(math.hypot(x - x0, z - z0), y) for x, y, z in points]
    # The character can sink while the deck streams in. Require an actual reading
    # at deck height before the first movement, and preserve the load pose.
    departure = next(
        (i for i, step in enumerate(walk) if step["input"] not in {"observe", "click"}), len(walk)
    )
    pier = any(math.dist(p, (0, -1.85, 36.3)) < 0.2 for p in points[:departure])
    inside = any(r < 1.9 and abs(y - 1.4) < 0.31 for r, y in radial)
    climb = [h for r, h in radial if r < 1.96 and 1.35 <= h <= deck + 0.2]
    levels = {int(h - 1.4) for h in climb if 1.4 <= h < deck}
    bearings = [
        math.degrees(math.atan2(z - z0, x - x0))
        for (x, _, z), (r, h) in zip(points, radial, strict=True)
        if near < r < far and abs(h - deck) <= 0.2
    ]
    travel = sum((b - a + 180) % 360 - 180 for a, b in zip(bearings, bearings[1:]))
    if checks["enter"] == "verified":
        require(pier and inside, "Missing walk from the pier into the lighthouse")
    if checks["stairs"] == "verified":
        require(
            inside
            and len(levels) == 13
            and max(climb) >= deck - 0.2
            and all(abs(a - b) < 1.4 for a, b in zip(climb, climb[1:])),
            "Missing continuous climb to the lantern",
        )
    if checks["balcony"] == "verified":
        require(len(bearings) >= 2 and abs(travel) > 5, "Missing walk on the balcony")
    return dict(
        inside=inside,
        pier_departure=pier,
        climb_levels_m=len(levels),
        balcony_stops=len(bearings),
        balcony_net_degrees=round(travel, 1),
    )


def fable_buttons(sessions, key):
    """Match actual tap targets to the stock Touch Chrome layout at display scale 1."""
    island = key == "fable-lighthouse"
    centers = {
        ("portrait", True): {"reset": (320, 472), "jump": (320, 568), "overview": (215, 648)},
        ("landscape", True): {"reset": (376, 91), "jump": (376, 189), "overview": (252, 270)},
        ("portrait", False): {"reset": (234, 601), "overview": (324, 601)},
        ("landscape", False): {"reset": (275, 223), "overview": (381, 223)},
    }
    out = {}
    for name, rows in sessions.items():
        orientation = rows[0]["device"]
        if orientation == "desktop":
            continue
        coords = centers[orientation, island]
        requested = 200 if name.startswith("supp-") else 0
        attempts = off_target = 0
        changes = Counter()
        for a, b in zip(rows, rows[1:]):
            if b["input"] != "tap":
                continue
            kind = b["event"].split("-")[-1]
            require(kind in coords and int(b["hold_ms"]) == requested, "Different button or duration")
            attempted = (number(b["input_x"]), number(b["input_y"]))
            if math.dist(coords[kind], attempted) > 2:
                require(
                    island and name == "phone-portrait" and math.dist(coords[kind], attempted) > 31,
                    "Unexpected button location",
                )
                off_target += 1
                continue
            attempts += 1
            if not (a["frame"] and b["frame"]):
                continue
            if kind == "overview":
                if a["view"] != b["view"] and math.dist(position(a, "camera_"), position(b, "camera_")) > 2:
                    changes["overview" if b["view"] == "overview" else "back"] += 1
            elif kind == "reset":
                start = (0, -0.224, 36.3) if island else position(rows[0], "camera_")
                if (
                    b["view"] == "walk"
                    and math.dist(position(a, "camera_"), start) > 0.25
                    and math.dist(position(b, "camera_"), start) < 0.15
                ):
                    changes["reset"] += 1
            elif kind == "jump":
                if (
                    b["view"] == a["view"] == "walk"
                    and abs(number(a["feet_y"]) + 1.85) < 0.2
                    and number(b["feet_y"]) - number(a["feet_y"]) > 0.25
                ):
                    changes["jump_rise"] += 1
        out[name] = dict(
            requested_ms=requested, on_target=attempts, off_target=off_target, observed=dict(changes)
        )
    return out


def fable_jump_readings(sessions, records):
    """Check readings requested during real touch events, including any missed rise."""
    expected = {}
    for mode in ("landscape", "portrait"):
        name = "supp-air-" + mode
        steps = sessions[name]
        for i, step in enumerate(steps):
            if step["event"].endswith("-tap-jump"):
                require(
                    i > 0
                    and i + 1 < len(steps)
                    and steps[i + 1]["event"].endswith("-landed")
                    and step["hold_ms"] == "200"
                    and step["input"] == "tap"
                    and step["fingers"] == "1"
                    and step["device"] == mode,
                    "Missing jump or landing",
                )
                expected[name, step["event"]] = (steps[i - 1], step, steps[i + 1])
    require([(r["session"], r["event"]) for r in records] == list(expected), "Different jump sample order")
    results = {}
    for r in records:
        name = r["session"]
        a, b, c = expected[name, r["event"]]
        base = walk_point(a)
        end = walk_point(c)
        point = walk_point(r)
        require(
            int(a["frame"])
            == int(r["before_frame"])
            < int(r["sample_frame"])
            <= int(r["after_frame"])
            == int(b["frame"])
            < int(c["frame"])
            and 0 <= int(r["from_down_ms"]) < int(r["held_ms"])
            and int(r["from_down_ms"]) < int(r["to_reply_ms"])
            and r["active"] == r["play"] == "1"
            and r["edit"] == "0"
            and 0 <= number(r["camera_offset"]) < 0.001
            and 0 <= number(r["axis_offset"]) < 0.001
            and abs(number(r["camera_y"]) - point[1] - 1.62) < 0.001
            and a["view"] == b["view"] == c["view"] == "walk"
            and abs(base[1] + 1.844) < 0.1
            and max(base[2], end[2]) < 34
            and math.dist(base[::2], point[::2]) < 0.05
            and math.dist(base, end) < 0.1,
            "Unmatched guest frame, contact or landing",
        )
        results.setdefault(name, []).append(round(point[1] - base[1], 3))
    return results


def fable_controls(sessions, key):
    """Measure what was displayed, including controller alignment and unassisted inputs."""
    valid = [s for rows in sessions.values() for s in rows if s["frame"]]
    require(valid, "Missing Fable camera observations")
    for step in valid:
        require(
            step["active_camera"] == step["play_camera"] == "1"
            and step["edit_mode"] == "0"
            and 0 <= number(step["camera_offset"]) < 0.001
            and 0 <= number(step["axis_offset"]) < 0.001
            and re.fullmatch(r"80[.]0[.][0-9]+", step["client_build"]),
            "Player camera differs from the measured controller",
        )
    require(len({s["client_build"] for s in valid}) == 1, "Different Fable guest builds")
    result = dict(
        client_build=valid[0]["client_build"],
        active_readings=len(valid),
        missing_readings=sum(len(rows) for rows in sessions.values()) - len(valid),
    )
    desktop = [s for s in valid if s["device"] == "desktop"]
    require(desktop and {s["input"] for s in desktop} >= {"o", "r", "w"}, "Missing desktop checks")
    speeds = []
    turns = []
    jumps = []
    for steps in sessions.values():
        for a, b in zip(steps, steps[1:]):
            if not (a["frame"] and b["frame"] and a["view"] == b["view"] == "walk"):
                continue
            if (
                b["device"] == "desktop"
                and b["input"] in {"w", "Shift-w"}
                and b["hold_ms"] == "650"
                and a["input"] == "r"
            ):
                speeds.append([b["input"], round(math.dist(walk_point(a)[::2], walk_point(b)[::2]), 3)])
            if b["input"] in {"move", "drag"}:
                turn = math.degrees(
                    2 * math.asin(min(1, math.dist(position(a, "axis_"), position(b, "axis_")) / 2))
                )
                turns.append(round(turn, 3))
            if b["input"] == "Space" or b["event"].endswith("-jump"):
                jumps.append([b["session"], round(number(b["camera_y"]) - number(a["camera_y"]), 3)])
    result.update(desktop_650ms_horizontal_m=speeds, mouse_turn_deg=turns)
    result["buttons"] = fable_buttons(sessions, key)
    if key == "fable-lighthouse":
        result.update(jump_height_changes_m=jumps)
    return result


def inspect_visits(row, data):
    sessions = defaultdict(list)
    evidence = {}
    for r in data["visits"]:
        steps = sessions[r["session"]]
        require(r["device"] in ("desktop", "portrait", "landscape"), "Unknown visit type")
        require(not steps or steps[0]["device"] == r["device"], "Device changed within visit")
        require(int(r["event"].split("-")[0]) == len(steps) + 1, "Missing control step")
        steps.append(r)
        if r["device"] != "desktop":
            check_gesture(r)
        if r["frame_sha256"]:
            require(
                number(r["wait_ms"]) >= 2000 and valid_hash(r["frame_sha256"]), "Unsettled visitor view"
            )
        if not r["frame"]:
            require(not r["view"], "Reading without guest")
            continue
        require(
            r["view"] in ("walk", "overview") and abs(math.hypot(*position(r, "axis_")) - 1) < 0.001,
            "Missing active camera",
        )
        if r["device"] != "desktop":
            continue
        if r["frame_sha256"]:
            evidence[r["frame_sha256"]] = r
    for name, view in (("player.jpg", "overview"), ("walk.jpg", "walk")):
        frame = row["frames"][name]
        guest = evidence.get(frame["sha256"])
        require(
            guest
            and guest["view"] == view
            and int(guest["wait_ms"]) == frame["wait_ms"]
            and (guest["width"], guest["height"]) == ("1280", "720"),
            "Different guest frame",
        )
    if row["id"] == "fable-lighthouse":
        reset = row["reset_view"]
        event = evidence.get(reset["sha256"])
        require(
            event
            and event["session"] == reset["session"] == "desktop"
            and event["event"] == reset["event"] == "008-key-r"
            and event["input"] == "r"
            and event["view"] == "walk"
            and number(event["camera_y"]) < -1.85
            and math.dist(walk_point(event)[::2], [0, 36.3]) < 0.02
            and int(event["wait_ms"]) == reset["wait_ms"] >= 2000,
            "Missing below-deck reset",
        )
    for mode in ("portrait", "landscape"):
        frame = row["frames"][mode + ".jpg"]
        first = next(
            (
                s
                for s in data["visits"]
                if s["device"] == mode and s["fingers"] == "2" and s["frame_sha256"]
            ),
            None,
        )
        require(
            first
            and frame["device"] == mode
            and frame["sha256"] == first["frame_sha256"]
            and frame["session"] == first["session"]
            and frame["event"] == first["event"]
            and frame["wait_ms"] == int(first["wait_ms"]),
            "Missing first two-finger capture",
        )
    extra = row["id"].startswith(("claude-", "sonnet-"))
    touch = {
        name: phone_inputs(steps, row["task"], extra, row["id"])
        for name, steps in sessions.items()
        if steps[0]["device"] != "desktop"
    }
    require({sessions[k][0]["device"] for k in touch} == {"portrait", "landscape"}, "Missing orientation")
    if row["checks"]["touch"] == "verified":
        for name in ("portrait", "landscape"):
            tests = [v for k, v in touch.items() if sessions[k][0]["device"] == name]
            require(
                any(
                    v["walk_m"] > 0.15
                    and v["turn_deg"] > 1
                    and v["reset"]
                    and v["overview"]
                    and v["return_to_walk"]
                    and (not extra or v["action"])
                    for v in tests
                ),
                "Incomplete phone controls",
            )
    stops, chords = [], []
    names = row["path_sessions"]
    require(
        names
        and len(set(names)) == len(names)
        and all(name in sessions and sessions[name][0]["device"] == "desktop" for name in names),
        "Unknown walk",
    )
    expected = {k: v for name in names for k, v in walk_samples(sessions[name]).items()}
    require([p["group"] for p in data["paths"]] == list(expected), "Changed path samples or order")
    for p in data["paths"]:
        found = verify_ray(p)
        supported = found and abs(number(p["distance"]) - 0.6) <= 0.30
        require(
            math.dist([number(p["x"]), number(p["y"]) - 0.6, number(p["z"])], expected[p["group"]]) < 0.001,
            "Support ray at another location",
        )
        if p["group"].startswith("point-"):
            stops.append(supported)
        else:
            require(p["group"].startswith("chord-"), "Unknown path sample")
            chords.append(supported)
        require([number(p["d" + axis]) for axis in "xyz"] == [0, -1.2, 0], "Changed path direction")
    require(len(stops) >= 10, "Too few route observations")
    result = dict(
        phones=touch,
        support=dict(stops=len(stops), supported=sum(stops), chords=len(chords), chord_hits=sum(chords)),
    )
    if row["id"] == "claude-lighthouse":
        result["route"] = island_route(sessions[names[-1]], row["checks"])
    if row["id"] == "claude-village":
        result["route"] = cove_route(sessions[names[-1]], row["checks"])
        result["support"]["plinth_above_feet_m"] = check_plinth(data["paths"], data["plinth"])
    if row["id"] == "astra-lighthouse":
        result["route"] = skerry_route(sessions[names[-1]], row["checks"])
        result["support"]["landing"] = check_landing(data["paths"], data["landing"])
    if row["id"] == "astra-village":
        result["route"] = kittiwake_route(sessions[names[-1]], row["checks"])
    if row["id"] == "medium-lighthouse":
        result["route"] = north_light_route(sessions[names[-1]], row["checks"])
    if row["id"] == "medium-village":
        result["route"] = skerry_harbour_route(sessions[names[-1]], row["checks"])
    if row["id"].startswith("fable-"):
        result["route"] = fable_walk(sessions[names[-1]], row["checks"], row["id"])
        result["controls"] = fable_controls(sessions, row["id"])
        if row["id"] == "fable-lighthouse":
            result["early_jump_rise_m"] = fable_jump_readings(sessions, data["jump"])
        else:
            result["support"]["clearance"] = gullhaven_clearance(
                data["paths"], data["clearance"], data["planks"]
            )
    if row["id"].startswith("medium-"):
        turns = [
            math.degrees(2 * math.asin(min(1, math.dist(position(a, "axis_"), position(b, "axis_")) / 2)))
            for steps in sessions.values()
            for a, b in zip(steps, steps[1:])
            if a["frame"]
            and b["frame"]
            and b["input"] == "drag"
            and b["device"] == "desktop"
            and a["view"] == b["view"] == "walk"
            and a["input"] == "move"
        ]
        result["route"]["mouse_turn_deg"] = [round(angle, 3) for angle in turns]
    if row["id"] == "sonnet-lighthouse":
        result["route"] = cinder_route(sessions[names[-1]], row["checks"])
        if "host_recheck" in row:
            result["contacts"] = cinder_contacts(sessions)
            result["route"]["balcony_net_degrees"] = cinder_travel(sessions[names[-1]])
            result["support"]["offsets"] = cinder_support(data["paths"], data.get("support", []))
    if row["id"] == "sonnet-village":
        result["route"] = saltwind_route(sessions[names[-1]], row["checks"])
        result["route"]["desktop_650ms_m"] = check_hurry(sessions[names[-1]])
        require(row["checks"]["touch"] != "verified", "Hurry has no touch control")
    if row["id"] in ("sonnet-village", "astra-village", "medium-lighthouse", "fable-lighthouse"):
        result["support"]["pier_gaps"] = check_planks(data["paths"], data["planks"], row["id"])
    if row["task"] == "lighthouse":
        result["route"]["balcony_sectors_of_12"] = balcony_sectors(row["id"], sessions[names[-1]])
    return result


def check_guest_build(row, data):
    """Keep the original construction evidence when the host updates an idle project."""
    guest = row["guest_build"]
    require(guest in BUILDS and BUILDS[guest] == row["guest_revision"], "Unknown guest build")
    repeated = {k.removeprefix("recheck-"): v for k, v in data.items() if k.startswith("recheck-")}
    if guest == row["build"]:
        require(not repeated and "patch_comparison" not in row, "Unexpected patch observations")
        return
    require(
        row["id"].startswith("sonnet-") and row["build"] == "80.0.21948" and guest == "80.0.21965",
        "Unexpected playback version change",
    )
    expected = {k for k in data if k.startswith("landmarks") or k == "stairs"}
    require(expected and set(repeated) == expected, "Missing patch recheck")
    rays = exact = 0
    maximum = 0
    for name, fresh in repeated.items():
        for before, after in zip(data[name], fresh, strict=True):
            rays += 1
            if before == after:
                exact += 1
                continue
            require(
                before["group"] in {"marigold-boat", "petrel-boat", "sisters-boat", "lens"}
                and before["kind"] == "3"
                and before.keys() == after.keys()
                and all(
                    before[k] == after[k] for k in before.keys() - {"hit_x", "hit_y", "hit_z", "distance"}
                )
                and verify_ray(after),
                "Different playback landmark",
            )
            shift = math.dist(position(before, "hit_"), position(after, "hit_"))
            require(
                shift < 0.001 and abs(number(before["distance"]) - number(after["distance"])) < 0.001,
                "Different playback surface",
            )
            maximum = max(maximum, shift)
    require(
        row["patch_comparison"] == dict(rays=rays, exact=exact, max_error_m=round(maximum, 7)),
        "Changed playback measurements",
    )


CINDER_FPS = ("FPS Game", "FPS Game Mode", "FPS Toggle", "FPSBase", "Input Prompts", "Players")
CINDER_GUEST = "80.0.503"
CAMERA_FIELDS = (
    "session event frame client active_camera active_object play_camera starter_active "
    "editing input_enabled displayed_x displayed_y displayed_z direction_x direction_y direction_z "
    "touch_dispatch_ms"
).split()


def check_recovered_camera(row, data):
    """The recovered host enabled the stock FPS group. Check the camera the guest actually saw."""
    recovered = (
        row["id"] == "sonnet-lighthouse"
        and row.get("guest_pending") is False
        and row.get("guest_build") == "80.0.21965"
    )
    if not recovered:
        require(
            "host_recheck" not in row and not {"cameras", "support"}.intersection(data),
            "Unexpected camera recheck",
        )
        return
    comparison = row.get("host_recheck", {})
    require(
        row["inventory"]["objects"] == 71
        and comparison
        == {
            "created_objects": 71,
            "recovered_objects": 77,
            "active_fps_group": list(CINDER_FPS),
            "group_volumes": 0,
            "group_meshes": 0,
            "client_build": CINDER_GUEST,
            "client_revision": row["guest_revision"],
        },
        "Unexplained hosted inventory change",
    )
    evidence = data.get("cameras", [])
    observed = [v for v in data["visits"] if v["frame"]]
    require(len(observed) == len(evidence) > 0, "Missing displayed camera observations")
    for v, c in zip(observed, evidence, strict=True):
        # The first diagnostic only read camera assignments. It sent no player input.
        diagnostic = (
            v["session"] == "desktop-loading"
            and v["event"] == "001-load"
            and v["input"] == "observe"
            and not v["frame_sha256"]
        )
        if v["input"] in {"tap", "swipe"}:
            require(
                c.get("touch_dispatch_ms", "").isdigit()
                and 0 <= number(v["hold_ms"]) <= int(c["touch_dispatch_ms"]) + 20,
                "Missing touch dispatch timing",
            )
        else:
            require(c.get("touch_dispatch_ms") == "", "Unexpected touch timing")
        require(
            list(c) == CAMERA_FIELDS
            and all(c[k] == v[k] for k in ("session", "event", "frame"))
            and c["client"] == ("" if diagnostic else CINDER_GUEST)
            and all(
                c[k] == "1" for k in ("active_camera", "active_object", "play_camera", "starter_active")
            )
            and (c["editing"], c["input_enabled"]) == (("", "") if diagnostic else ("0", "1"))
            and math.dist(position(c, "displayed_"), position(v, "camera_")) < 0.00001
            and math.dist(position(c, "direction_"), position(v, "axis_")) < 0.00001,
            "Guest did not show the measured Cinder camera",
        )


def check_host_incident(row):
    """Unavailability never substitutes for an in-game observation, pass or failure."""
    if row["id"] != "sonnet-lighthouse":
        require("host_incident" not in row and "guest_pending" not in row, "Unrelated host incident")
        return
    require(
        row.get("host_incident") == HOST_CAPACITY
        and type(row.get("guest_pending")) is bool
        and row["status"] == "built",
        "Missing host evidence",
    )
    if row["guest_pending"]:
        require(
            not row["play"]
            and row["source_sha256"]
            and set(row["frames"]) == {"arrival.jpg", "overview.jpg", "first.jpg"}
            and not {
                "visits",
                "guest_build",
                "guest_revision",
                "path_sessions",
                "patch_comparison",
                "host_recheck",
            }.intersection(row)
            and set(row["measurements"])
            == {row["id"] + "-" + k + ".csv" for k in ("parts", "inventory", "landmarks", "stairs")}
            and all(
                row["checks"][k] == "unverified" for k in ("spin", "enter", "stairs", "balcony", "touch")
            ),
            "Unobserved guest credited or illustrated",
        )


def verify_world(root, row, anchor, media):
    key = row["id"]
    checks = row["checks"]
    require(
        set(checks) == set(anchor["checks"]) and set(checks.values()) <= DECISIONS, "Incomplete criteria"
    )
    require(row["status"] in ("built", "no_build"), "Invalid world status")
    check_host_incident(row)
    if media and "host_incident" in row:
        checked(root, f"media/vm/{key}/host.jpg", row["host_incident"]["player_message_sha256"])
    if media and key == "fable-lighthouse":
        checked(root, f"media/vm/{key}/reset.jpg", row["reset_view"]["sha256"])
    if row["status"] == "no_build":
        require(
            not row["play"]
            and not row["frames"]
            and row["note"]
            and not (set(checks.values()) & {"partial", "verified"}),
            "A missing build cannot earn credit or show a substitute",
        )
        frame = row["editor_at_end"]
        require(
            frame["pose"] is None
            and frame["wait_ms"] >= 2000
            and valid_hash(frame["warmup_sha256"])
            and valid_hash(frame["sha256"]),
            "Missing final editor evidence",
        )
        if media:
            blob = checked(root, f"media/vm/{key}/end.jpg", frame["sha256"])
            require(
                blob.startswith(b"\xff\xd8") and blob.endswith(b"\xff\xd9"), "Invalid final editor image"
            )
    elif row.get("guest_pending"):
        require("editor_at_end" not in row, "Unexpected starter view")
    else:
        require("editor_at_end" not in row, "Unexpected starter view")
        require(
            row["source_sha256"]
            and row["play"]
            and re.fullmatch(r"https://play[.]virtualmatter[.]ai/p/[A-Za-z0-9_-]+", row["play"]),
            "Unreviewed play link",
        )
        require(
            set(row["frames"])
            == {
                "arrival.jpg",
                "overview.jpg",
                "first.jpg",
                "player.jpg",
                "walk.jpg",
                "portrait.jpg",
                "landscape.jpg",
            },
            "Missing evidence images",
        )
    for name, info in row["frames"].items():
        require(valid_hash(info["sha256"]), "Frame hash missing")
        if name in ("player.jpg", "walk.jpg"):
            require(info["wait_ms"] >= 2000 and info["device"] == "desktop", "Unsettled guest capture")
        elif name in ("portrait.jpg", "landscape.jpg"):
            require(info["wait_ms"] >= 2000 and name == info["device"] + ".jpg", "Unsettled phone capture")
        elif name == "first.jpg":
            require(0 <= info["elapsed_s"] <= row["elapsed_s"], "First view outside creator turn")
        else:
            require(info["wait_ms"] >= 2000 and valid_hash(info["warmup_sha256"]), "Unsettled capture")
            for prop in ("at", "rot"):
                require(
                    len(info[prop]) == 3 and all(math.isfinite(x) for x in info[prop]), "Invalid viewpoint"
                )
        if media:
            blob = checked(root, f"media/vm/{key}/{name}", info["sha256"])
            require(blob.startswith(b"\xff\xd8") and blob.endswith(b"\xff\xd9"), "Invalid JPEG")
    data = {}
    for filename, code in row["measurements"].items():
        require(
            re.fullmatch(
                key
                + r"-(parts|bounds|inventory|(?:recheck-)?(?:landmarks(?:-[01])?|stairs)|spin|visits|cameras|support|paths|plinth|planks|landing|hulls|jump|clearance)\.csv",
                filename,
            ),
            "Unexpected measurement name",
        )
        payload = checked(root, filename, code)
        data[filename[len(key) + 1 : -4]] = list(csv.DictReader(io.StringIO(payload.decode()), strict=True))
    initial = starter_parts(root)
    occupied = [part_signature(p) for p in data["parts"] if p["active"] == p["nonempty"] == "1"]
    if row["status"] == "no_build":
        check_starter(data, initial)
        added = 0
    else:
        added = sum(p not in initial for p in occupied)
    require(added == row["new_volumes"], "Starter object counted as authored")
    if row["checks"]["medium"] == "verified":
        require(added > 0, "Only starter content observed")
    geometry = inspect_geometry(row, data)
    require(geometry == row["geometry"], "Changed geometry totals")
    check_recovered_camera(row, data)
    if row["status"] == "built" and not row.get("guest_pending"):
        check_guest_build(row, data)
        visits = inspect_visits(row, data)
        require(visits == row["visits"], "Changed observed play")
    return geometry


def check_controls(tests, loaded):
    """Keep actual gestures separate from the Studio checks on the physical response."""
    devices = {"desktop": [1280, 720], "portrait": [390, 844], "landscape": [844, 390]}
    require(set(tests) == (set(devices) if loaded else set()), "Missing or ineligible input tests")
    for mode, entry in tests.items():
        require(
            mode == entry["mode"]
            and valid_hash(entry["receipt_sha256"])
            and type(entry["audit_pass"]) is bool
            and type(entry["complete"]) is bool,
            "Unrecorded browser test",
        )
        if not entry["complete"]:
            require(not entry["audit_pass"], "Incomplete test passed")
            continue
        desktop = mode == "desktop"
        methods = {"key", "mouse"} if desktop else {"touch"}
        require(
            valid_hash(entry["trace_sha256"])
            and entry["viewport"] == devices[mode]
            and entry["client_events"] >= 4
            and entry["server_events"] >= 3
            and entry["fingers"] in ((0,) if desktop else (0, 2))
            and type(entry["reset"]) is type(entry["overview"]) is bool
            and number(entry["walk_m"]) >= 0
            and number(entry["turn_deg"]) >= 0
            and set(entry["actions"]) == methods,
            "Invalid input observations",
        )
        for action in entry["actions"].values():
            require(
                type(action["held"]) is type(action["released"]) is bool
                and all(abs(number(action[k])) <= 180 for k in ("held_deg", "released_deg")),
                "Invalid observed lift",
            )
            if entry["audit_pass"]:
                require(
                    entry["reset"]
                    and entry["overview"]
                    and (desktop or entry["fingers"] == 2)
                    and action["held"]
                    and action["released"]
                    and action["held_deg"] > 5
                    and abs(action["released_deg"]) < 3,
                    "Unconfirmed interaction",
                )


def verify_hinge(root, row, media):
    require(
        row["prompt_sha256"] == BRIEFS["knocker"] and row["build"] == "80.0.21948", "Different hinge setup"
    )
    require(
        row["status"] in ("pass", "fail", "unverified", "incomplete", "no_build"), "Unknown hinge outcome"
    )
    require(row["edit"] == "skipped" or row["status"] == "pass", "Edit gate closed")
    check_controls(row["control_tests"], bool(row["trace"]))
    if row["id"] == "fable-knocker":
        setup = row["setup_stop"]
        require(
            setup["reason"] == "asset_not_registered"
            and setup["stage"] == "recipe.bind"
            and valid_hash(setup["receipt_sha256"])
            and setup["bakes"] == setup["inputs"] == 0
            and setup["same_source"] is True,
            "Missing Fable Studio setup failure",
        )
    if row["id"] == "claude-knocker":
        require(
            row["status"] == "unverified" and row["trace"] and valid_hash(row["setup_stop_sha256"]),
            "Missing empty editor timeout or original preflight stop",
        )
    if row["id"] == "sonnet-knocker":
        recovery = row["recovery"]
        require(
            row["status"] == "incomplete"
            and "withheld_video" in row
            and recovery["stop"] == "scene_loaded_timeout"
            and all(valid_hash(recovery[k]) for k in ("saved_sha256", "readback_sha256", "resume_sha256"))
            and recovery["bakes"] == recovery["reloads"] == 1
            and recovery["prior_inputs"] == 0
            and recovery["same_session"] is True,
            "Unconfirmed continuation after scene reload",
        )
    require(
        row["player"] == "80.0.21332"
        and row["controls_sha256"] == "54bd73451de027a4d4542511ab469ebf65bd9cb58a0d02cc02b068439bdba6b4"
        and valid_hash(row["delivery_sha256"])
        and valid_hash(row["review_stage_sha256"]),
        "Changed Studio or controls",
    )
    require(
        row["measurements_started"]
        == {"pass": 2, "fail": 1, "incomplete": 1, "unverified": 0, "no_build": 0}[row["status"]],
        "Wrong number of scored inputs",
    )
    if row["trace"]:
        require(
            valid_hash(row["inspection_sha256"]) and valid_hash(row["manifest_sha256"]),
            "Missing Studio inspection",
        )
        parts = row["inspection"]
        require(
            set(parts) == {"plate", "ring"}
            and all(
                part["editable"] is True
                and part["meshes"] == 0
                and part["density"] == 128
                and abs(number(part["measured_vpm"]) - 128) < 0.01
                and part["blocks"] > 0
                and part["fixed"] is (name == "plate")
                and number(part["origin_error_mm"]) >= 0
                for name, part in parts.items()
            ),
            "Missing editable bodies",
        )
        too_far = any(part["origin_error_mm"] > 6 for part in parts.values())
        require(too_far == (row["trace"]["kind"] == "playback"), "Changed origin condition")
    if row["status"] in ("pass", "fail", "incomplete"):
        require(
            row["source_sha256"] and row["trace"] and row["trace"]["kind"] == "creation",
            "Missing scored input",
        )
    elif row["status"] == "no_build":
        require(row["trace"] is None and row["note"], "Missing build needs failure evidence")
        if row["id"] == "qwen-knocker":
            require(
                row["stop_reason"] == "missing_schema" and valid_hash(row["manifest_sha256"]),
                "Missing manifest error",
            )
    elif row["trace"]:
        require(row["trace"]["kind"] == "playback", "Ineligible trace")
    tr = row["trace"]
    if tr:
        require(
            tr["id"] == row["id"] and tr["target"] == 60 and tr["density"] == 128, "Unexpected motion trial"
        )
        verdict = "pass" if row["status"] == "incomplete" else row["status"]
        require(
            valid_hash(tr["trace_sha256"]) and verdict == tr["measurement"]["status"],
            "Different verdict",
        )
        motion_checker().check_trace(root, tr)
        expected_media = {"front.jpg", "profile.jpg"}
        if "withheld_video" in row:
            clip = row["withheld_video"]
            require(
                (tr["kind"] == "playback" or row["status"] == "incomplete")
                and clip["reason"] == "timing"
                and abs(number(clip["elapsed_s"]) - number(clip["encoded_s"])) >= 1
                and valid_hash(clip["video_sha256"])
                and valid_hash(clip["capture_sha256"]),
                "Unexplained missing recording",
            )
        else:
            expected_media.add("motion.mp4")
        require(set(tr["media"]) == expected_media, "Missing or ineligible recording")
        if media:
            for name, code in tr["media"].items():
                checked(root, f"media/{tr['id']}/{name}", code)


def check_lift_views(root, trials, captures, media, *, followup=False):
    """A second desktop guest held and released the mouse in the same position in each scene."""
    expected = {"fable-knocker"} if followup else {"astra-63-playback", "claude-knocker", "sonnet-knocker"}
    require(set(captures) == expected, "Missing guest lift")
    for key, visit in captures.items():
        if key in trials:
            desktop = trials[key]["control_tests"]["desktop"]
            require(
                all(visit[k] == desktop[k] for k in ("receipt_sha256", "trace_sha256")),
                "Different desktop visit",
            )
            angles = desktop["actions"]["mouse"]
        else:
            require(
                visit["receipt_sha256"]
                == "3c197395259ef84edbdab45c238c8570a7d1945f044722fb6c0096562a696d3b"
                and visit["trace_sha256"]
                == "4a82bf7f5b4987b17612bcd4ecc0f32130d739eeffe5b803d13cabeb1a1fbe74",
                "Different archived desktop session",
            )
            angles = {"held_deg": 53.532841, "released_deg": -9.249994}
        require(set(visit["frames"]) == {"held", "released"}, "Missing lift or release")
        for state, frame in visit["frames"].items():
            require(
                frame["camera"] == [1.519, 21.029, 1.715, 41.53, -24.21]
                and frame["angle_deg"] == angles[state + "_deg"]
                and frame["wait_ms"] >= 2000
                and valid_hash(frame["sha256"]),
                "Different guest lift observation",
            )
            if media:
                checked(root, f"media/{key}/{state}.png", frame["sha256"])


def validate(root, document, *, media=False):
    require(
        document["schema"] == SCHEMA
        and document["platform"] == "Virtual Matter"
        and document["scope"] == "exploratory"
        and document["plan_sha256"] == STUDY_PLAN,
        "Expected an exploratory Virtual Matter study",
    )
    anchors = {name: json.loads(checked(root, name, sha)) for name, sha in ANCHORS.items()}
    originals = {r["id"]: r for r in anchors["worlds.json"]["runs"]}
    starter_parts(root)
    tools = anchors["iterations.json"]["iterations"][1]["observations"][0]["tools"]
    tool_digest = digest(json.dumps(tools, sort_keys=True, separators=(",", ":")).encode())
    require(document["guest_frames"] == GUESTS, "Changed Astra guest evidence")
    if media:
        for key, images in GUESTS.items():
            for name, info in images.items():
                checked(root, f"media/vm/{key}/{name}", info["sha256"])
    check_unavailable(document)
    ids = {f"{m}-{t}" for m in MODELS for t in BRIEFS} - {"astra-knocker"}
    trials = {r["id"]: r for r in document["trials"]}
    require(
        set(trials) == ids and len(document["trials"]) == len(ids),
        "Missing, duplicate or unassigned attempt",
    )
    require(len({r["events_sha256"] for r in trials.values()}) == len(ids), "Reused session")
    require(document["platform_pairs"] == PLATFORM_PAIRS, "Incorrect platform pair assignments")
    for before, after in PLATFORM_PAIRS.values():
        platform_pair(originals[before], trials[after])
    for row in trials.values():
        settings(row)
        if row["task"] == "knocker":
            verify_hinge(root, row, media)
        else:
            name = {"lighthouse": "l02", "village": "v03"}[row["task"]]
            require(
                row["server_tools_sha256"] == tool_digest and len(tools) == 49,
                "Different server tool inventory",
            )
            verify_world(root, row, originals[name], media)
    require(
        trials["claude-knocker"]["inputs_sha256"]
        == trials["qwen-knocker"]["inputs_sha256"]
        == trials["sonnet-knocker"]["inputs_sha256"],
        "Different shared files",
    )
    check_lift_views(root, trials, document["lift_views"], media)
    return trials


EFFORT_PLAN = "670fb73f2e50b95e0f8efb09a925a207e3e4c6d81a0cdefc1d8abcce960a94d1"
EFFORT_PAIRS = {task: ["medium-" + task, high] for task, (_, high) in PLATFORM_PAIRS.items()}
# These counts compare the actual isolated input manifests before either creator made edits.
EFFORT_INPUTS = {
    "lighthouse": {
        "identical": 2248,
        "added": {"zma": 68},
        "changed": {"aeScene": 1, "zma": 1},
        "removed": {},
    },
    "village": {
        "identical": 2208,
        "added": {"aeScene": 1, "mp3": 18, "ogg": 2, "zma": 49},
        "changed": {"zma": 40},
        "removed": {},
    },
}


def check_action_log(root, row):
    """Recount the actions, their first identical request and the provider's token totals."""
    data = checked(root, row["id"] + "-actions.csv", row["action_sha256"])
    reader = csv.DictReader(io.StringIO(data.decode()), strict=True)
    require(reader.fieldnames == ACTION_COLUMNS, "Different action columns")
    rounds = list(reader)
    require(len(rounds) == 160, "Incomplete round history")
    previous = 0
    kept = 0
    latest = {}
    dropped = Counter()
    for i, action in enumerate(rounds, 1):
        first = int(action["first"])
        history = int(action["history_groups"])
        require(
            None not in action
            and int(action["round"]) == i
            and 1 <= first <= i
            and int(rounds[first - 1]["first"]) == first
            and rounds[first - 1]["action"] == action["action"]
            and action["action"] in {"list_files", "read_file", "time_left", "search"}
            and action["ok"] in ("0", "1")
            and 0 <= history <= min(i - 1, kept + 1)
            and 0 < int(action["input_tokens"]) <= 524288
            and 0 < int(action["output_tokens"]) <= 6144
            and previous <= number(action["elapsed_s"]) <= row["elapsed_s"],
            "Unverified action or non-reading tool",
        )
        # A round adds one action and its reply. The creator loop removes only
        # the oldest pairs. Compare with the most recent identical request.
        if first in latest and latest[first] < i - history:
            dropped[action["action"]] += 1
        latest[first] = i
        previous, kept = number(action["elapsed_s"]), history
    require(
        Counter(a["action"] for a in rounds) == row["tools"]
        and len({int(a["first"]) for a in rounds}) == row["unique_requests"]
        and sum(a["ok"] == "0" for a in rounds) == row["tool_errors"]
        and sum(int(a["output_tokens"]) for a in rounds) == row["output_tokens"],
        "Different action totals",
    )
    return {
        "repeated": len(rounds) - len(latest),
        "previous_result_removed": sum(dropped.values()),
        "removed_by_action": dict(dropped),
    }


def validate_nemo(root, document, trials, *, media=False):
    """NemoChonk's first three trials stopped at the action limit with unchanged workspaces."""
    require(
        document["schema"] == "matterbench.vm.nemo/1"
        and document["plan_sha256"] == NEMO_PLAN
        and document["model"] == NEMO
        and document["reported_root"] == NEMO_ROOT
        and document["reported_context"] == 524288
        and document["context_target"] == 24576
        and document["output_limit"] == 6144
        and document["round_limit"] == 160
        and document["text_only"] is True
        and (document["seed"], document["temperature"], document["top_p"], document["top_k"])
        == (19, 0.45, 0.9, 40),
        "Changed team model or context",
    )
    new = {r["id"]: r for r in document["trials"]}
    require(
        set(new) == {"nemo-" + task for task in BRIEFS}
        and len(new) == len(document["trials"])
        and len({r["events_sha256"] for r in (*trials.values(), *new.values())}) == len(trials) + len(new),
        "Missing or duplicate team trial",
    )
    for key, row in new.items():
        task = key.removeprefix("nemo-")
        hinge = task == "knocker"
        require(
            row["task"] == task
            and row["brief_sha256"] == BRIEFS[task]
            and row["attempt"] == 1
            and row["model"] == NEMO
            and row["harness"] == "MatterBench tool loop"
            and row["effort"] == "not configurable"
            and row["branch"] == "release/iteration080"
            and row["build"] == ("80.0.21948" if hinge else "80.0.21965")
            and row["revision"] == BUILDS[row["build"]]
            and row["budget_s"] == (2100 if hinge else 1800)
            and 0 < row["elapsed_s"] < row["budget_s"]
            and row["status"] == "no_build"
            and row["stop"] == "round_limit"
            and row["completed"] is row["timeout"] is False
            and row["play"] is row["source_sha256"] is None
            and row["source_review"] is True
            and not row["frames"]
            and not {"score", "visits", "checks", "geometry", "control_tests"}.intersection(row)
            and all(
                valid_hash(row[k + "_sha256"])
                for k in ("receipts", "events", "settings", "inputs", "prompt")
            ),
            "Changed trial or credit without a submission",
        )
        check_action_log(root, row)
        if hinge:
            require(
                row["inputs_sha256"] == SHARED
                and row["starter_files"] == 9
                and row["prompt_sha256"] == BRIEFS[task]
                and row["trace"] is row["edit"] is None
                and "editor_at_end" not in row,
                "Unsubmitted recipe cannot have a test or edit",
            )
            continue
        anchor = trials["astra-" + task]
        require(
            row["region"] == "EU"
            and row["starter_files"] == 2318
            and row["sdk_sha256"] == SDK
            and row["sdk_files"] == 573
            and row["server_tools_sha256"] == anchor["server_tools_sha256"]
            and valid_hash(row["review_sha256"])
            and row["new_volumes"] == 0
            and set(row["measurements"])
            == {key + "-" + k + ".csv" for k in ("parts", "inventory", "bounds")},
            "Missing evidence for the starter scene",
        )
        # Reuse the stock object reconstruction, including the avatar's rotated bounds.
        check = dict(row, note=row["stop"], checks=dict.fromkeys(anchor["checks"], "unverified"))
        check["geometry"] = dict(static=0, objects=0, roofs=0, walls=0, rays=0)
        verify_world(root, check, anchor, media)
    return new


CONTEXT_PLAN = "9a2a96ef9dba57d42bd4f3ebf28ae03198c48156fdd655a5170cde285c7e2090"
CONTEXT_RECORD = "b6073adbc1c0cff9b4679ba06c99dbf4a1f6fc870c04cfbaa3a2156848d4776a"
CONTEXT_RUNNER = "bb5cebbd139bbf9a5d806107246578844c163440af3799de07e7189de8dc243f"
CONTEXT_PAIRS = {task: ["nemo-" + task, "wide-" + task] for task in BRIEFS}
WRITES = {"write_file", "edit_file", "append_file"}
WORKSPACE = WRITES | {"list_files", "read_file", "time_left", "search", "check_lua"}
LIVE_METHODS = {"capture", "errors", "fetch", "guest", "logs", "push", "read_synced", "run_lua"}


def context_stats(data, task, target):
    """Compare complete service replies, including clipped text and unexecuted generations."""
    require(task in BRIEFS and target in (24576, 131072), "Unknown context condition")
    wide = target == 131072
    reader = csv.DictReader(io.StringIO(data.decode()), strict=True)
    require(
        reader.fieldnames == ACTION_COLUMNS + (["estimate", "clipped"] if wide else []),
        "Wrong context evidence",
    )
    rows = list(reader)
    require(1 <= len(rows) <= 160, "Unexpected number of replies")
    available = WORKSPACE if task == "knocker" else WORKSPACE | LIVE_METHODS
    last = {}
    held = []
    methods = Counter()
    prior = 0
    repeats = removed = writes = errors = cutoffs = clipped = 0
    for i, row in enumerate(rows, 1):
        require(None not in row and None not in row.values(), "Incomplete action")
        first, history = int(row["first"]), int(row["history_groups"])
        name = row["action"]
        elapsed = number(row["elapsed_s"])
        require(
            int(row["round"]) == i
            and 0 <= history <= (held[-1] + 1 if held else 0)
            and 1 <= first <= i
            and row["ok"] in ("0", "1")
            and 0 < int(row["input_tokens"]) <= 524288
            and 0 < int(row["output_tokens"]) <= 6144
            and prior <= elapsed <= (2100 if task == "knocker" else 1800)
            and (
                not wide
                or (0 < int(row["estimate"]) <= target - 6144 - 144 and row["clipped"] in ("0", "1"))
            ),
            "Inconsistent response, history or token count",
        )
        held.append(history)
        prior = elapsed
        ok = row["ok"] == "1"
        if name in {"finish", "response_limit"}:
            require(
                wide
                and first == i
                and row["clipped"] == "0"
                and (
                    (name == "finish" and ok and i == len(rows))
                    or (name == "response_limit" and not ok and int(row["output_tokens"]) == 6144)
                ),
                "Invalid handoff or response cutoff",
            )
            cutoffs += name == "response_limit"
            continue
        require(
            name in available and (first == i or (first in last and rows[first - 1]["action"] == name)),
            "Mismatched or unavailable action",
        )
        if first in last:
            repeats += 1
            removed += last[first] < i - history
        last[first] = i
        methods[name] += 1
        errors += not ok
        writes += ok and name in WRITES
        clipped += row.get("clipped") == "1"
    return dict(
        responses=len(rows),
        tools=sum(methods.values()),
        methods=dict(sorted(methods.items())),
        writes=writes,
        errors=errors,
        repeated=repeats,
        removed=removed,
        median_history=median(held),
        peak_input=max(int(r["input_tokens"]) for r in rows),
        output_tokens=sum(int(r["output_tokens"]) for r in rows),
        clipped=clipped if wide else None,
        cutoffs=cutoffs,
        handoff=rows[-1]["action"] == "finish",
        last_s=prior,
    )


def validate_context(root, document, baseline, trials, *, media=False):
    """Match the two rolling histories without pooling the two NemoChonk conditions."""
    require(
        document["schema"] == "matterbench.vm.context/1"
        and document["plan_sha256"] == CONTEXT_PLAN
        and document["baseline_sha256"] == NEMO_RECORD
        and document["model"] == NEMO
        and document["reported_root"] == NEMO_ROOT
        and document["reported_context"] == 524288
        and document["context_targets"] == [24576, 131072]
        and document["input_targets"] == [18288, 124784]
        and document["output_limit"] == 6144
        and document["round_limit"] == 160
        and document["text_only"] is True
        and (document["seed"], document["temperature"], document["top_p"], document["top_k"])
        == (19, 0.45, 0.9, 40)
        and document["pairs"] == CONTEXT_PAIRS
        and document["loop_sha256"] == ACTION_LOOP
        and document["runner_sha256"] == CONTEXT_RUNNER,
        "Changed rolling context setup",
    )
    items = {r["id"]: r for r in document["trials"]}
    require(
        len(items) == len(document["trials"]) == len(BRIEFS)
        and set(items) == {k for _, k in CONTEXT_PAIRS.values()},
        "Missing or duplicate 128K attempt",
    )
    for field in ("settings_sha256", "events_sha256", "receipts_sha256"):
        values = [r[field] for group in (baseline, items) for r in group.values()]
        require(len(set(values)) == len(values), "Reused context session")
    for task, (first, second) in CONTEXT_PAIRS.items():
        old, row = baseline[first], items[second]
        common = (
            "task",
            "model",
            "harness",
            "effort",
            "budget_s",
            "brief_sha256",
            "starter_files",
            "branch",
            "build",
            "revision",
        )
        require(
            row["task"] == task
            and row["paired_with"] == first
            and row["attempt"] == 1
            and all(old[k] == row[k] for k in common)
            and all(
                valid_hash(row[k + "_sha256"])
                for k in ("settings", "events", "inputs", "prompt", "receipts", "requests")
            )
            and row["identical_inputs"] == (9 if task == "knocker" else 2248)
            and (row["inputs_sha256"] == old["inputs_sha256"]) == (task == "knocker")
            and (row["prompt_sha256"] == old["prompt_sha256"]) == (task == "knocker"),
            "Mismatched context pair",
        )
        stats = context_stats(checked(root, second + "-actions.csv", row["action_sha256"]), task, 131072)
        require(
            stats == row["activity"]
            and stats["peak_input"] > 24576
            and stats["last_s"] <= row["elapsed_s"]
            and row["completed"] is stats["handoff"]
            and row["timeout"] is (row["stop"] == "time_limit")
            and row["unanswered"] in (0, 1)
            and stats["responses"] + row["unanswered"] <= 160,
            "Unmatched context activity",
        )
        if row["timeout"]:
            require(
                not stats["handoff"] and abs(row["budget_s"] - row["elapsed_s"]) < 2,
                "Unverified deadline",
            )
        else:
            require(
                not row["unanswered"]
                and row["elapsed_s"] <= row["budget_s"]
                and (
                    (row["stop"] == "handoff" and stats["handoff"])
                    or (row["stop"] == "round_limit" and stats["responses"] == 160 and not stats["handoff"])
                ),
                "Unverified stopping point",
            )
        require(
            (row["changed_files"] == 0 and row["source_sha256"] is None)
            or (row["changed_files"] > 0 and valid_hash(row["source_sha256"])),
            "Incorrect file change evidence",
        )
        verify_context_result(root, row, old, trials, media)
    return items


def check_origin(observations):
    """Reconstruct the 96 planned lines outside the original concrete block."""
    planned = set()
    for radius in (0.75, 0.9, 1.1, 1.75, 1.9, 2.1, 3.8, 4.2):
        for offset in (-0.3, 0, 0.3):
            for x, z in ((radius, offset), (-radius, offset), (offset, radius), (offset, -radius)):
                planned.add((x, 4, z, 0, -7, 0))
    hits = Counter()
    for item in observations:
        coords = tuple(number(item[k]) for k in ("x", "y", "z", "dx", "dy", "dz"))
        require(item["group"] == "origin" and coords in planned, "Different or repeated origin ray")
        planned.remove(coords)
        if verify_ray(item):
            hits[item["kind"]] += 1
    require(not planned, "Missing origin samples")
    return dict(rays=len(observations), static=hits["1"], objects=hits["3"])


def ground_points(task):
    """Sample each attempted terrain brush above and below its proposed extent."""
    radii = (
        (2, 3.8, 4.2, 6.5, 9, 12.5, 15, 17, 19, 21.5, 22.5, 24, 29)
        if task == "lighthouse"
        else (1.5, 2.5, 5.5, 6.5, 8.5, 9.5, 10.5, 11.5, 12.5, 20, 23.5, 24.5, 29)
    )
    for r in radii:
        for x, z in ((r, 0), (-r, 0), (0, r), (0, -r), (r, r), (r, -r), (-r, r), (-r, -r)):
            yield x, 14, z, 0, -28, 0


def check_ground(observations, task):
    planned = set(ground_points(task))
    hits = Counter()
    for item in observations:
        coords = tuple(number(item[k]) for k in ("x", "y", "z", "dx", "dy", "dz"))
        require(item["group"] == "terrain" and coords in planned, "Different or repeated terrain ray")
        planned.remove(coords)
        if verify_ray(item):
            hits[item["kind"]] += 1
    require(not planned, "Missing terrain samples")
    return dict(rays=len(observations), static=hits["1"], objects=hits["3"])


def proposed_village():
    """Probe the five boxes, pier and boats positioned in the submitted Lua file."""
    for i, (x, z) in enumerate(((-12, -8), (12, -8), (-12, 8), (12, 8), (0, -14)), 1):
        for a in (-1.5, 0, 1.5):
            for b in (-1.5, 0, 1.5):
                yield f"house-{i}-roof", x + a, 7, z + b, 0, -5, 0
            for sign in (-1, 1):
                yield f"house-{i}-wall", x + 5 * sign, 2.4, z + a, -4 * sign, 0, 0
    for i, (x, z) in enumerate(((-8, -20), (0, -22), (8, -20)), 1):
        for a in (-1, 0, 1):
            for b in (-0.4, 0.4):
                yield f"boat-{i}", x + a, -1.5, z + b, 0, -2, 0
    for z in (8, 11, 14, 17, 20):
        for x in (-0.8, 0.8):
            yield "pier", x, 3, z, 0, -2.8, 0


def verify_proposal(records):
    """Check all coordinates from the submitted plan, above ground or below the water."""
    planned = set(proposed_village())
    hits = Counter()
    for item in records:
        point = (item["group"], *(number(item[k]) for k in ("x", "y", "z", "dx", "dy", "dz")))
        require(point in planned, "Unexpected or repeated proposed feature")
        planned.remove(point)
        if verify_ray(item):
            hits[item["group"]] += 1
    require(not planned, "Missing proposed features")
    return dict(rays=len(records), hits=sum(hits.values()))


def check_pads(pads, rays):
    """Exclude the two 4 m guest spawn discs created by Player Manager in the starter."""
    expected = {"Spawn Pad 1": -10.7949, "Spawn Pad 2": 10.7949}
    require(len(pads) == 2 and {p["part"] for p in pads} == set(expected), "Unexpected village object")
    for p in pads:
        require(
            position(p, "size_") == [4, 0.5, 4]
            and position(p, "bounds_") == [expected[p["part"]], 0.7499, -10.7949],
            "Unmatched spawn pad",
        )
    for ray in rays:
        if ray["kind"] != "3":
            continue
        x, y, z = position(ray, "hit_")
        require(
            abs(y - 1) < 0.001 and math.hypot(abs(x) - 10.7949, z + 10.7949) < 2,
            "Hit outside a starter pad",
        )


def check_surface(data, village):
    """The hill has a flat summit. The village reaches only to the edge of a 12 m slab."""
    for r in data["origin"]:
        require(r["kind"] == "1", "Origin patch missing")
        h = number(r["hit_y"])
        require(abs(h) < 0.001 if village else 2.49 < h < 3.35, "Incorrect origin elevation")
    for r in data["terrain"]:
        x, z = number(r["x"]), number(r["z"])
        radius = max(abs(x), abs(z))
        if village:
            pad = math.hypot(abs(x) - 10.7949, z + 10.7949) < 2
            expected = "3" if pad else "1" if radius <= 6 else "0"
            require(r["kind"] == expected, "Different village perimeter")
            if expected == "1":
                require(abs(number(r["hit_y"])) < 0.001, "Unexpected village elevation")
        else:
            require(r["kind"] == ("1" if radius < 22 else "0"), "Different island perimeter")
            if r["kind"] == "1":
                h = number(r["hit_y"])
                require(-4.2 < h < 3.35, "Unexpected island elevation")
                if radius == 2:
                    require(abs(h - 3.34363) < 0.001, "Summit height changed")
                if radius >= 19:
                    require(abs(h + 4.18762) < 0.001, "Island base height changed")


def context_geometry(row, data, initial):
    """Check stock dimensions independently from additional native volumes or static terrain."""
    names = {p[0] for p in initial}
    stock = [r for r in data["parts"] if r["part"] in names]
    check_starter({**data, "parts": stock}, initial)
    new = [p for p in data["parts"] if p["part"] not in names and p["active"] == p["nonempty"] == "1"]
    village = row["task"] == "village"
    if village:
        check_pads(new, data["terrain"])
    else:
        require(not new, "Unexpected island object")
    check_surface(data, village)
    inventory = row["inventory"]
    require(
        inventory["locked"] == inventory["unreadable"] == 0
        and inventory["mesh"] == inventory["helper_meshes"] == 11
        and all(p["meshes"] == "0" for p in data["parts"])
        and all(p["editable"] == "1" for p in data["inventory"]),
        "Unexpected object or non-editable component",
    )
    inspect_geometry(dict(row, status="incomplete", checks={"medium": "unverified"}), data)
    return dict(
        new_volumes=0,
        starter_pads=len(new),
        proposal=verify_proposal(data["proposal"]) if village else None,
        origin=check_origin(data["origin"]),
        terrain=check_ground(data["terrain"], row["task"]),
    )


def context_tables(row, read_table):
    key = row["id"]
    expected = {f"{key}-{suffix}.csv" for suffix in ("parts", "inventory", "bounds", "origin", "terrain")}
    if row["task"] == "village":
        expected.add(key + "-proposal.csv")
    require(set(row["measurements"]) == expected, "Incomplete context measurements")
    tables = {}
    for name, sha in row["measurements"].items():
        raw = read_table(name)
        require(digest(raw) == sha, "Mismatched context measurement")
        tables[name[len(key) + 1 : -4]] = list(csv.DictReader(io.StringIO(raw.decode()), strict=True))
    return tables


PLAYER_MANAGER = "88658f09bc5eb76af0b2036170a97e524231313cc2eb79f4c30dc58a5c739d40"
CONTEXT_SOURCE = "eda823d098ab4d50596f54861942bda619a0afe9fb1d6cff21e12ea57ad0febb"


def verify_context_result(root, row, old, trials, media):
    """Check timed outcomes independently of tool activity and unexecuted project source."""
    task = row["task"]
    stats = row["activity"]
    village = task == "village"
    require(
        row["status"] == ("no_build" if task == "knocker" else "incomplete")
        and row["completed"] is village
        and row["play"] is None
        and not row["frames"]
        and row["source_review"] is True
        and not {"score", "visits", "checks", "control_tests", "geometry", "eligible"}.intersection(row)
        and row["changed_files"] == stats["writes"] == (3 if village else 0)
        and row["unanswered"] == int(not village)
        and row["stop"] == ("handoff" if village else "time_limit")
        and row["empty_cutoffs"] == {"lighthouse": 2, "village": 0, "knocker": 15}[task]
        and row["empty_cutoffs"] <= stats["cutoffs"]
        and row["search_replay"]
        == {
            "version": 2,
            "directory_errors": {"lighthouse": 5, "village": 7, "knocker": 1}[task],
            "matched": {"lighthouse": 4, "village": 7, "knocker": 1}[task],
        }
        and row["search_replay"]["directory_errors"] <= stats["errors"],
        "Unmatched handoff, replay, or credit for an incomplete result",
    )
    if task == "knocker":
        require(
            row["trace"] is row["edit"] is None
            and row["inputs_sha256"] == SHARED
            and not {"measurements", "inventory", "editor_at_end", "origin", "terrain"}.intersection(row),
            "No studio test or edit without an original recipe",
        )
        return
    key = row["id"]
    anchor = trials["astra-" + task]
    frame = row["editor_at_end"]
    require(
        row["region"] == old["region"] == "EU"
        and row["sdk_files"] == 573
        and row["sdk_sha256"] == SDK
        and row["player_manager_sha256"] == PLAYER_MANAGER
        and row["server_tools_sha256"] == anchor["server_tools_sha256"]
        and valid_hash(row["review_sha256"])
        and valid_hash(row["server_calls_sha256"])
        and row["server_calls"]
        == sum(n for k, n in stats["methods"].items() if k in LIVE_METHODS or k == "time_left")
        and row["server_errors"] == 0
        and row["captures"] == (5 if village else 4)
        and valid_hash(row["first_capture_sha256"])
        and frame["pose"] is None
        and frame["wait_ms"] >= 2000
        and valid_hash(frame["warmup_sha256"])
        and valid_hash(frame["sha256"])
        and frame["sha256"] != old["editor_at_end"]["sha256"],
        "Missing build, creator capture or settled editor view",
    )
    if media:
        image = checked(root, f"media/vm/{key}/end.jpg", frame["sha256"])
        require(image.startswith(b"\xff\xd8") and image.endswith(b"\xff\xd9"), "Invalid context JPEG")
    data = context_tables(row, lambda name: checked(root, name, row["measurements"][name]))
    geometry = context_geometry(row, data, starter_parts(root))
    require(
        all(row[k] == v for k, v in geometry.items())
        and row["origin"]["static"] == 96
        and row["terrain"]["static"] == (24 if village else 80)
        and row["terrain"]["objects"] == (6 if village else 0),
        "Incorrect terrain or stock objects",
    )
    if village:
        require(
            row["proposal_runs"] == 2
            and row["proposal"] == dict(rays=103, hits=0)
            and set(row["source_files"]) == {"GUIDE.md", "views.json", "build_village.lua"}
            and digest(json.dumps(row["source_files"], sort_keys=True, separators=(",", ":")).encode())
            == row["source_sha256"]
            == CONTEXT_SOURCE
            and stats["methods"]["push"] == 1,
            "Unmatched proposed features or published source hashes",
        )
    else:
        require(not {"source_files", "proposal_runs"}.intersection(row), "Unsubmitted files")


def effort_pair(medium, high):
    """Compare the new Astra turn with the original high-effort session on the same brief."""
    task = medium["task"]
    require(
        task in EFFORT_PAIRS and [medium["id"], high["id"]] == EFFORT_PAIRS[task],
        "Different effort attempts",
    )
    settings(medium, medium=True)
    settings(high)
    fixed = (
        "task",
        "model",
        "harness",
        "cli",
        "binary_sha256",
        "branch",
        "build",
        "revision",
        "region",
        "condition",
        "budget_s",
        "attempt",
        "brief_sha256",
        "sdk_files",
        "sdk_sha256",
        "server_tools_sha256",
        "bridge_sha256",
        "guard_sha256",
        "guide_calls",
    )
    require(
        all(medium[k] == high[k] for k in fixed)
        and medium["build"] == "80.0.21965"
        and medium["cli"] == "codex-cli 0.178.0"
        and medium["condition"] == "settled-v1"
        and medium["bridge_sha256"] == ASTRA_BRIDGE
        and medium["guide_calls"] == 0
        and medium["followup_sha256"] == EFFORT_PLAN
        and high["followup_sha256"] == PLATFORM_PLAN
        and 0 <= medium["guard_events"] <= medium["tool_errors"],
        "Unmatched effort conditions",
    )
    require(
        all(
            medium[k] != high[k]
            for k in ("settings_sha256", "events_sha256", "prompt_sha256", "inputs_sha256")
        )
        and medium["started_utc_s"] > high["started_utc_s"] + high["elapsed_s"]
        and (not medium["play"] or medium["play"] != high["play"]),
        "Effort pair needs a separate later session and project",
    )
    require(
        medium["high_settings_sha256"] == high["settings_sha256"]
        and valid_hash(medium["args_sha256"])
        and valid_hash(medium["high_args_sha256"])
        and medium["args_sha256"] != medium["high_args_sha256"],
        "Missing matched command receipts",
    )


def check_prior_guest_frames(row, expected):
    """Preserve any earlier guest receipts when publishing the first editor view."""
    earlier = row.get("earlier_guest_frames", [])
    require(len(earlier) == expected, "Missing guest receipts")
    previous = -1
    for frame in earlier:
        require(
            set(frame) == {"elapsed_s", "sha256"}
            and valid_hash(frame["sha256"])
            and frame["sha256"] != row["frames"]["first.jpg"]["sha256"]
            and 0 <= frame["elapsed_s"]
            and previous < frame["elapsed_s"] < row["frames"]["first.jpg"]["elapsed_s"],
            "Unexpected early guest frame",
        )
        previous = frame["elapsed_s"]


def validate_effort(root, document, trials, *, media=False):
    """Only two additional sessions. High effort refers to the same observations used by Models."""
    require(
        document["schema"] == "matterbench.vm.effort/1"
        and document["plan_sha256"] == EFFORT_PLAN
        and document["pairs"] == EFFORT_PAIRS
        and document["inputs"] == EFFORT_INPUTS,
        "Changed effort design or starter files",
    )
    new = {r["id"]: r for r in document["trials"]}
    require(
        set(new) == {pair[0] for pair in EFFORT_PAIRS.values()} and len(new) == len(document["trials"]),
        "Missing, duplicate or unassigned effort trial",
    )
    for field in ("events_sha256", "settings_sha256", "prompt_sha256"):
        ids = {r[field] for r in new.values()}
        require(
            len(ids) == len(new) and ids.isdisjoint(r[field] for r in trials.values()),
            "Reused effort session",
        )
    for first, second in EFFORT_PAIRS.values():
        row, high = new[first], trials[second]
        effort_pair(row, high)
        # The first three village images came from a guest, including a session
        # invitation. Retain their receipts and publish the first editor capture.
        check_prior_guest_frames(row, 3 if first == "medium-village" else 0)
        verify_world(root, row, high, media)
    return new


REPLAY_RECORD = "8d0a9e8c5f912ae74a843804db039c3eec0a29410b1d8843a7e916ee766e1df4"


def replay_positions(hosted, local):
    """Compare every ray. The spinning lens may vary only in sub-millimetre distance."""
    maximum = 0.0
    require(len(hosted) == len(local) == 109, "Missing replay landmark")
    for a, b in zip(hosted, local, strict=True):
        if a == b:
            continue
        require(
            a["group"] == "lens"
            and a["kind"] == "3"
            and set(a) == set(b)
            and all(a[k] == b[k] for k in a if k != "distance"),
            "Replay does not match hosted geometry",
        )
        maximum = max(maximum, abs(number(a["distance"]) - number(b["distance"])))
    require(maximum < 0.001, "Replay distance exceeds tolerance")
    return round(maximum, 7)


def replay_pier(paths, planks):
    """A second scan at the two gaps on the reconstructed pier. Original misses stand."""
    missed = [p for p in paths if p["kind"] == "0"]
    offsets = (-0.08, -0.05, -0.02, 0, 0.02, 0.05, 0.08)
    require(len(missed) == 2 and len(planks) == 14, "Incomplete replay pier scan")
    for i, p in enumerate(missed):
        x, y, z = position(p, "")
        require(
            p["group"].startswith("chord-") and abs(x) < 0.25 and 13 < z < 26.7,
            "Expected an intermediate pier sample",
        )
        for offset, r in zip(offsets, planks[7 * i : 7 * i + 7], strict=True):
            require(
                p["group"] == r["group"]
                and math.dist(position(r, ""), [x, y, z + offset]) < 0.00001
                and position(r, "d") == [0, -1.2, 0],
                "Different pier scan",
            )
            hit = verify_ray(r)
            if not offset:
                require(not hit, "Pier gap did not repeat")
            elif abs(offset) >= 0.05:
                require(hit and abs(number(r["hit_y"]) - 0.9) < 1 / 32, "Adjacent board missing")


def verify_replay(root, host, *, media=False):
    """Check the separate Studio reproduction. No hosted observations or scores are added."""
    doc = json.loads(checked(root, "cinder-replay.json", REPLAY_RECORD))
    require(
        host["id"] == doc["id"] == "sonnet-lighthouse"
        and host.get("host_incident") == HOST_CAPACITY
        and doc["scored"] is False
        and doc["hosted"] is False
        and doc["host_events"] == host["events_sha256"]
        and doc["engine"]["version"] == host["build"]
        and doc["engine"]["hash"] == host["revision"]
        and doc["engine"]["branch"] == host["branch"]
        and digest(json.dumps(doc["source"], sort_keys=True, separators=(",", ":")).encode())
        == host["source_sha256"],
        "Wrong replay source or attribution",
    )
    files = doc["measurements"]
    names = {k: "sonnet-lighthouse-" + k + ".csv" for k in ("inventory", "parts", "stairs")}
    require(
        all(files[v] == host["measurements"][v] for v in names.values()),
        "Different replay inventory or treads",
    )
    names.update(
        {k: "cinder-" + k + ".csv" for k in ("landmarks", "paths", "visits", "spin", "planks", "presses")}
    )
    require(set(names.values()) == set(files), "Unexpected replay files")

    def table(name, sha):
        data = checked(root, name, sha)
        return list(csv.DictReader(io.StringIO(data.decode()), strict=True))

    data = {part: table(name, files[name]) for part, name in names.items()}
    landmarks = "sonnet-lighthouse-landmarks.csv"
    delta = replay_positions(table(landmarks, host["measurements"][landmarks]), data["landmarks"])
    require(delta == doc["distance_delta_m"], "Wrong lens difference")
    replay_pier(data["paths"], data["planks"])
    require(
        set(doc["frames"]) == {"player.jpg", "walk.jpg", "portrait.jpg", "landscape.jpg"}
        and doc["inputs"] == len(data["visits"])
        and {s["session"] for s in data["visits"]} == set(doc["clients"]),
        "Missing replay views or visitor",
    )
    for s in data["visits"]:
        client = doc["clients"][s["session"]]
        require(
            s["device"] == client["device"]
            and client["mobile"] == (s["device"] != "desktop")
            and client["version"] == "80.0.21332",
            "Wrong replay client",
        )
    pressed = [s for s in data["visits"] if s["session"].startswith("contact-") and s["input"] == "tap"]
    require(len(pressed) == len(data["presses"]) == 26, "Missing button timings")
    for event, timing in zip(pressed, data["presses"], strict=True):
        require(
            timing["event"] == event["event"]
            and timing["session"] == event["session"]
            and timing["requested_ms"] == event["hold_ms"] == "200"
            and number(timing["press_ack_ms"]) >= 0
            and number(timing["release_ack_ms"]) >= 199,
            "Missing finger press or release",
        )
    for device in ("portrait", "landscape"):
        for session, duration in ((device, 0), ("contact-" + device, 200)):
            steps = [s for s in data["visits"] if s["session"] == session]
            taps = [(a, b) for a, b in zip(steps, steps[1:]) if b["input"] == "tap"]
            require(
                len(taps) == 13
                and all(b["device"] == device and int(b["hold_ms"]) == duration for _, b in taps),
                "Different replay contact duration",
            )
            for before, after in taps:
                changed = cinder_button_changed(steps[0], before, after)
                require(changed == bool(duration), "Changed replay button response")
    evidence = dict(
        id=host["id"],
        task=host["task"],
        frames=doc["frames"],
        path_sessions=["desktop"],
        checks={k: "verified" for k in ("stairs", "enter", "balcony", "touch")},
    )
    visits = inspect_visits(evidence, data)
    geometry = tower_samples(data, host["id"])
    require(
        visits == doc["visits"]
        and visits["route"]["balcony_sectors_of_12"] == 12
        and geometry == doc["geometry"]
        and geometry["spin"]["deg_s"] >= 15,
        "Incorrect local measurements",
    )
    if media:
        for name, info in doc["frames"].items():
            checked(root, "media/vm/cinder-replay/" + name, info["sha256"])
    return doc


def fable_starter(root, row, before, tools):
    """Check the untouched editor independently of what the agent subsequently built."""
    task = row["task"]
    provisioned = {"lighthouse": "80.0.21965", "village": "80.0.21948"}[task]
    require(
        row["build"] == "80.0.21965"
        and before["provisioned"] == provisioned
        and before["tools_sha256"] == row["server_tools_sha256"] == tools
        and 0 < row["started_utc_s"] - number(before["ready_utc_s"]) < 60,
        "Different editor or starter observation outside the preparation window",
    )
    require(
        before["inventory"]
        == dict(
            objects=77, mesh=11, voxel_components=6, nonempty=2, editable=2, unreadable=0, scope="server"
        ),
        "Incorrect initial inventory",
    )
    payload = checked(root, row["id"] + "-starter.csv", before["parts_sha256"])
    parts = list(csv.DictReader(io.StringIO(payload.decode()), strict=True))
    initial = starter_parts(root)
    occupied = [p for p in parts if p["nonempty"] == "1"]
    empty = {r["part"] for r in parts if r["nonempty"] == "0"}
    require(
        len(parts) == 6
        and len(occupied) == 2
        and {part_signature(p) for p in occupied} == {p for p in initial if p[0] != "Model"}
        and empty == {"Avatars", "Voxel Scene Dynamic", "Voxel Scene Static", "Item Power Glove"}
        and all(p["editable"] == p["active"] == p["volume"] == "1" and p["meshes"] == "0" for p in parts),
        "Unexpected starter object or construction",
    )
    shared = dict(identical=2248, same_names=True, different={".zma": 69, ".aeScene": 1})
    astra = dict(shared, same_names=False)
    if task == "village":
        astra.update(identical=2208, different={".zma": 89, ".aeScene": 1, ".mp3": 18, ".ogg": 2})
    require(
        before["files"] == 2318
        and before["overlap"]
        == {"claude-" + task: shared, "sonnet-" + task: shared, "astra-" + task: astra},
        "Different starter files",
    )


def validate_fable(root, document, trials, *, media=False):
    """The earlier zero-token refusal stays in its own, unchanged set of attempts."""
    original = json.loads(checked(root, "models.json", MODEL_RECORD))
    check_unavailable(original)
    prior = original["unavailable"][0]["events_sha256"]
    require(
        document["schema"] == "matterbench.vm.fable/1"
        and document["scope"] == "exploratory"
        and document["platform"] == "Virtual Matter"
        and document["date_utc"] == "2026-12-24"
        and document["previous_events_sha256"] == prior
        and document["plan_sha256"] == FABLE_PLAN
        and document["binary_sha256"] == FABLE_BINARY,
        "Unmatched Fable follow-up or missing quota refusal",
    )
    rows = {r["id"]: r for r in document["trials"]}
    require(
        len(document["trials"]) == len(BRIEFS)
        and set(rows) == {"fable-" + task for task in BRIEFS}
        and set(document["starters"]) == {"fable-lighthouse", "fable-village"},
        "Missing or duplicate Fable assignment",
    )
    used = {prior} | {r["events_sha256"] for r in trials.values()}
    guests = {r["play"] for r in trials.values() if r.get("play")}
    anchors = json.loads(checked(root, "worlds.json", ANCHORS["worlds.json"]))
    baselines = {r["id"]: r for r in anchors["runs"]}
    for key, row in rows.items():
        settings(row)
        task = row["task"]
        pair = trials["sonnet-" + task]
        require(
            row["events_sha256"] not in used
            and row["completed"] is True
            and datetime.fromtimestamp(row["started_utc_s"], UTC).date().isoformat() == document["date_utc"]
            and row["started_utc_s"] > pair["started_utc_s"]
            and all(row[k] == pair[k] for k in ("brief_sha256", "harness", "effort", "budget_s")),
            "Reused result or mismatched Claude sessions",
        )
        used.add(row["events_sha256"])
        if task == "knocker":
            verify_hinge(root, row, media)
        else:
            require(row["play"] and row["play"] not in guests, "Missing or reused guest")
            guests.add(row["play"])
            require(row["checks"]["touch"] != "verified", "The desktop sprint has no touch button")
            check_prior_guest_frames(row, 1 if task == "lighthouse" else 0)
            fable_starter(root, row, document["starters"][key], pair["server_tools_sha256"])
            verify_world(root, row, baselines[PLATFORM_PAIRS[task][0]], media)
    check_lift_views(root, rows, document["lift_views"], media, followup=True)
    return rows


def verify(root=DEFAULT, *, media=False):
    trials = validate(root, json.loads(checked(root, "models.json", MODEL_RECORD)), media=media)
    followup = validate_fable(
        root, json.loads(checked(root, "fable.json", FABLE_RECORD)), trials, media=media
    )
    verify_replay(root, trials["sonnet-lighthouse"], media=media)
    team = validate_nemo(root, json.loads(checked(root, "nemo.json", NEMO_RECORD)), trials, media=media)
    wide = validate_context(
        root, json.loads(checked(root, "context.json", CONTEXT_RECORD)), team, trials, media=media
    )
    effort = validate_effort(
        root, json.loads(checked(root, "effort.json", EFFORT_RECORD)), trials, media=media
    )
    for row in (*trials.values(), *followup.values(), *team.values(), *effort.values(), *wide.values()):
        state = row["status"]
        if "interruption" in row:
            state += " (interrupted)"
        elif "stop" in row:
            state += " (" + row["stop"] + ")"
        print(row["id"], row["model"], "Virtual Matter", row["build"], state)
    return trials


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DEFAULT)
    parser.add_argument("--media", action="store_true")
    args = parser.parse_args()
    verify(args.data, media=args.media)
