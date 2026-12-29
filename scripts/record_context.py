"""Reconcile the 128K context follow-up with the original 24K NemoChonk sessions.

Read only the assigned private receipts. No provider, editor, course correction
or execution of submitted project files is involved.
"""

import argparse
from collections import Counter
import csv
import io
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from matterbench import model_trials as m  # noqa: E402
from record_model_trials import brief, fingerprint, lines, read, sha, tree  # noqa: E402


def action_data(rec, cfg, baseline):
    """Match service responses to tool calls. Keep provider cutoffs distinct from tool errors."""
    events = lines(rec / "events.jsonl")
    init = events[0]
    task = cfg["task"]
    expected = m.WORKSPACE if task == "knocker" else m.WORKSPACE | m.LIVE_METHODS
    m.require(
        init == lines(baseline / "events.jsonl")[0]
        and init["subtype"] == "init"
        and init["model"] == m.NEMO
        and set(init["tools"]) == expected,
        "Different initial tools or schema",
    )
    steps = lines(rec / "steps.jsonl")
    requests = lines(rec / "requests.jsonl")
    replies = lines(rec / "receipts.jsonl")
    calls = lines(rec / "calls.jsonl")
    m.require(
        len(steps) == len(requests)
        and len(steps) in (len(replies), len(replies) + 1)
        and len(steps) <= 160,
        "Incomplete context request record",
    )
    index, executed = 1, 0
    data = io.StringIO()
    writer = csv.writer(data, lineterminator="\n")
    writer.writerow([*m.ACTION_COLUMNS, "estimate", "clipped"])
    seen = {}
    for i, (step, request) in enumerate(zip(steps, requests, strict=True), 1):
        m.require(
            step["step"] == request["step"] == i
            and cfg["start"] <= step["start"] <= request["t"] <= cfg["end"]
            and step["input_tokens"] == request["estimate"] <= cfg["input_target"]
            and all(m.valid_hash(r["request_sha256"]) for r in (step, request)),
            "Mismatched or excessive request",
        )
        if i > len(replies):
            break
        m.require(index < len(events), "Missing recorded response")
        answer = events[index]
        index += 1
        receipt = replies[i - 1]
        text = answer["message"]["content"]
        usage = receipt["usage"]
        m.require(
            answer["type"] == "assistant"
            and answer["seed"] == cfg["seed"] + i - 1
            and receipt["step"] == i
            and receipt["model"] == answer["model"] == m.NEMO
            and request["t"] <= receipt["t"] <= cfg["end"]
            and receipt["reason"] == answer["reason"]
            and receipt["reason"] in ("stop", "length")
            and receipt["content_sha256"] == m.digest(text.encode())
            and usage == answer["usage"],
            "Mismatched provider response",
        )
        when = receipt["t"]
        clipped = False
        first = i
        if receipt["reason"] == "length":
            name, ok = "response_limit", False
        else:
            action = json.loads(text)
            name = action["name"]
            if name == "finish":
                final = events[index]
                index += 1
                m.require(
                    final["type"] == "result"
                    and final["subtype"] == "success"
                    and final["model"] == m.NEMO
                    and final["result"] == action["arguments"]["handoff"]
                    and i == len(steps),
                    "Unmatched handoff",
                )
                ok = True
            else:
                first = seen.setdefault(fingerprint(action), i)
                m.require(executed < len(calls) and index < len(events), "Missing tool result")
                call, result = calls[executed], events[index]
                executed += 1
                index += 1
                m.require(
                    name in expected
                    and result["type"] == "tool"
                    and name == call["name"] == result["message"]["name"]
                    and receipt["t"] <= call["t"] <= cfg["end"],
                    "Unmatched project method",
                )
                when, ok = call["t"], call["ok"]
                clipped = result["message"]["content"].endswith("\n[Clipped. Read smaller sections.]")
        writer.writerow(
            [
                i,
                name,
                int(ok),
                first,
                step["history_groups"],
                usage["prompt_tokens"],
                usage["completion_tokens"],
                round(when - cfg["start"], 3),
                request["estimate"],
                int(clipped),
            ]
        )
    m.require(index == len(events) and executed == len(calls), "Extra responses or tool calls")
    return data.getvalue().encode()


def setup(lab, narrow, task):
    key = "nemo-" + task
    before = narrow / "records" / key / "original"
    current = lab / "records" / key / "original"
    cfg, old = read(current / "settings.json"), read(before / "settings.json")
    (baseline,) = [r for r in read(m.DEFAULT / "nemo.json")["trials"] if r["id"] == key]
    m.require(
        sha(before / "settings.json") == baseline["settings_sha256"]
        and sha(before / "events.jsonl") == baseline["events_sha256"]
        and sha(before.parent / "inputs.json") == baseline["inputs_sha256"]
        and old["input_target"] == 18288
        and cfg["input_target"] == 124784
        and cfg["output_limit"] == 6144
        and cfg["wide_plan"] == sha(lab / "CONTEXT.md") == m.CONTEXT_PLAN
        and cfg["local_plan"] == sha(lab / "NEMO.md") == m.NEMO_PLAN
        and cfg["project_tools"]["nemo.py"] == sha(lab / "bin/nemo.py") == m.CONTEXT_RUNNER
        and cfg["project_tools"]["qrunner.py"] == m.ACTION_LOOP
        and cfg["session_id"] != old["session_id"]
        and cfg["model"] == m.NEMO
        and cfg["root"] == m.NEMO_ROOT
        and cfg["start"] > old["end"]
        and cfg["end"] - cfg["start"] == cfg["budget"]
        and read(current / "catalog.json") == read(before / "catalog.json"),
        "Unexpected service, loop, start, tools or context",
    )
    changed = {"session_id", "start", "end", "prompt_sha256", "project_tools", "input_target", "wide_plan"}
    m.require(
        {k: v for k, v in cfg.items() if k not in changed}
        == {k: v for k, v in old.items() if k not in changed}
        and all(
            cfg["project_tools"][k] == old["project_tools"][k] == sha(lab / "bin" / k)
            for k in ("qrunner.py", "bridge.py", "files.py", "team_model_list.py", "team_ping.py")
        ),
        "Unmatched context conditions",
    )
    prompt = (current / "brief.txt").read_bytes()
    m.require(
        m.digest(prompt) == cfg["prompt_sha256"]
        and (m.digest(prompt) if task == "knocker" else brief(prompt)) == m.BRIEFS[task],
        "Different creator brief",
    )
    old_files, files = (read(p.parent / "inputs.json") for p in (before, current))
    changed_files = Counter(Path(k).suffix for k in files if old_files.get(k) != files[k])
    m.require(
        set(old_files) == set(files)
        and len(files) == baseline["starter_files"]
        and changed_files == ({} if task == "knocker" else {".zma": 69, ".aeScene": 1}),
        "Unmatched starting files",
    )
    if task != "knocker":
        guides = {k: v for k, v in files.items() if k.endswith((".lua", ".md"))}
        a, b = (read(folder / key / "private/target.json") for folder in (narrow, lab))
        version = read(lab / key / "private/version.txt")
        m.require(
            a["id"] != b["id"]
            and a["framing_id"] != b["framing_id"]
            and a["region"] == b["region"] == "EU"
            and fingerprint(guides) == m.SDK
            and len(guides) == 573
            and version["hash"] == baseline["revision"]
            and version["version"] == baseline["build"]
            and version["branch"] == baseline["branch"],
            "Different engine, project or SDK",
        )
    return current, cfg, before, baseline


def attempt(lab, narrow, task):
    rec, cfg, earlier, old = setup(lab, narrow, task)
    raw = action_data(rec, cfg, earlier)
    metrics = m.context_stats(raw, task, 131072)
    turn = read(rec / "turn.json")
    elapsed = round(turn["elapsed"], 3)
    steps = lines(rec / "steps.jsonl")
    pending = len(steps) - metrics["responses"]
    if turn["timeout"]:
        m.require(turn["exit"] == 124 and not metrics["handoff"], "Unexpected timeout")
        stop = "time_limit"
    elif metrics["handoff"]:
        m.require(turn["exit"] == 0 and not pending, "Incomplete delivery")
        stop = "handoff"
    else:
        m.require(
            turn["exit"] == 1
            and metrics["responses"] == 160
            and not pending
            and (rec / "error.log").read_text().rstrip().endswith("RuntimeError: Tool round limit"),
            "Unexpected stop",
        )
        stop = "round_limit"
    m.require(
        abs(turn["end"] - cfg["start"] - elapsed) < 0.1 and metrics["last_s"] <= elapsed,
        "Incorrect trial clock",
    )
    name = "wide-" + task
    projects = lab.parent / "MatterBench-Creators-Wide-20261224"
    work = projects / old["id"]
    inputs = read(rec.parent / "inputs.json")
    saved = tree(work)
    altered = {k: v for k, v in saved.items() if inputs.get(k) != v}
    m.require(not inputs.keys() - saved.keys(), "Removed starting files")
    matching = (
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
    info = {k: old[k] for k in matching}
    info.update(
        id=name,
        paired_with=old["id"],
        attempt=1,
        elapsed_s=elapsed,
        timeout=turn["timeout"],
        completed=metrics["handoff"],
        stop=stop,
        unanswered=pending,
        settings_sha256=sha(rec / "settings.json"),
        events_sha256=sha(rec / "events.jsonl"),
        inputs_sha256=sha(rec.parent / "inputs.json"),
        prompt_sha256=sha(rec / "brief.txt"),
        receipts_sha256=sha(rec / "receipts.jsonl"),
        action_sha256=m.digest(raw),
        requests_sha256=sha(rec / "requests.jsonl"),
        activity=metrics,
        identical_inputs=len(inputs) - (0 if task == "knocker" else 70),
        changed_files=len(altered),
        source_sha256=fingerprint(altered) if altered else None,
        play=None,
        frames={},
    )
    files = {name + "-actions.csv": raw}
    return info, files


def add_world(lab, row, files):
    name = row["id"]
    slot = row["paired_with"]
    base = lab / "checks" / slot
    audit = base / "audit"
    rec = lab / "records" / slot / "original"
    inputs = read(rec.parent / "inputs.json")
    guides = {k: v for k, v in inputs.items() if k.endswith((".lua", ".md"))}
    methods = read(base / "tools80/tools.json")
    cmd = lines(rec / "project-calls.jsonl")
    activity = row["activity"]
    m.require(
        Counter(c["tool"] for c in cmd)
        == {k: n for k, n in activity["methods"].items() if k in m.LIVE_METHODS or k == "time_left"},
        "Unexpected project calls",
    )
    measured = [audit, base / "tools80", base / "oriented", base / "brush", base / "ground"]
    if row["task"] == "village":
        measured.append(base / "proof")
    for folder in measured:
        (version_file,) = folder.glob("version-*.json")
        m.require(
            read(version_file) == dict(branch=row["branch"], version=row["build"], hash=row["revision"]),
            "Unexpected server identity during measurement",
        )
    source = read(audit / "source.json")
    m.require(
        source["mirror"] == source["local"]
        and (fingerprint(source["local"]) if source["local"] else None) == row["source_sha256"]
        and inputs["FPS Game/Player Manager.lua"] == m.PLAYER_MANAGER,
        "Mismatched creator files",
    )
    inv = read(audit / "inventory.json")
    helpers = read(audit / "mesh-names.json")
    m.require(
        helpers
        == {
            "Line Drawer": 5,
            "Line Drawer Invisible": 2,
            "Triangle Drawer": 2,
            "Triangle Drawer Hidden": 2,
        },
        "Unexpected mesh",
    )
    inv.update(
        helper_meshes=sum(helpers.values()), locked=len(read(audit / "private/state.json")["locked"])
    )
    frame = read(audit / "frames/actual.json")
    m.require(
        sha(audit / "frames/warmup/actual.jpg") == frame["warmup_sha256"]
        and sha(audit / "frames/actual.jpg") == frame["sha256"],
        "Mismatched editor evidence",
    )
    files["media/vm/" + name + "/end.jpg"] = (audit / "frames/actual.jpg").read_bytes()
    measurements = {}
    for folder, table in [
        (audit, "parts"),
        (audit, "inventory"),
        (base / "oriented", "bounds"),
        (base / "brush", "origin"),
        (base / "ground", "terrain"),
    ]:
        key = name + "-" + table + ".csv"
        files[key] = (folder / (table + ".csv")).read_bytes()
        measurements[key] = m.digest(files[key])
    if row["task"] == "village":
        proof = base / "proof"
        first = base / "planned"
        probe = "probes/proposal.lua"
        m.require(sha(proof / probe) == sha(first / probe), "Mismatched landmark recovery")
        for folder in (first, proof):
            (out,) = (folder / "private").glob("*-proposal-*.stdout")
            response = read(out)["result"]
            if isinstance(response, str):
                response = json.loads(response)
            observed = list(csv.reader(io.StringIO(response["result"][0]), strict=True))
            submitted = list(csv.reader(io.StringIO((proof / "proposal.csv").read_text()), strict=True))[1:]
            m.require(
                not response.get("error") and observed == [r[7:] for r in submitted],
                "Different proposal response",
            )
        key = name + "-proposal.csv"
        files[key] = (proof / "proposal.csv").read_bytes()
        measurements[key] = m.digest(files[key])
        row["proposal_runs"] = 2
        row["source_files"] = source["local"]
        views = read(lab / slot / "work/views.json")
        for view in ("arrival", "overview"):
            record = read(proof / "frames" / (view + ".json"))
            m.require(
                record["pose"] == views[view]
                and record["wait_ms"] >= 2000
                and sha(proof / "frames" / (view + ".jpg")) == record["sha256"]
                and sha(proof / "frames/warmup" / (view + ".jpg")) == record["warmup_sha256"],
                "Mismatched submitted pose",
            )
    captures = read(audit / "creator-images.json")
    first = None
    if captures:
        c = captures[0]
        m.require(
            c["sha"] == sha(lab / slot / "telemetry" / c["file"])
            and c["start"] == min(x["start"] for x in captures),
            "Missing first creator frame",
        )
        first = c["sha"]
    row.update(
        region="EU",
        inventory=inv,
        editor_at_end=frame,
        measurements=measurements,
        sdk_files=len(guides),
        sdk_sha256=fingerprint(guides),
        server_tools_sha256=fingerprint(methods),
        server_calls_sha256=sha(rec / "project-calls.jsonl"),
        review_sha256=fingerprint({d.name: fingerprint(tree(d)) for d in measured}),
        player_manager_sha256=inputs["FPS Game/Player Manager.lua"],
        server_calls=len(cmd),
        server_errors=sum(c["failed"] for c in cmd),
        captures=len(captures),
        first_capture_sha256=first,
    )
    row.update(
        m.context_geometry(row, m.context_tables(row, files.__getitem__), m.starter_parts(m.DEFAULT))
    )
    return row


def search_replay(work, events):
    """Repeat failed directory searches offline. No answer goes back to a creator."""
    from matterbench.project_search import VERSION, search

    errors = matches = 0
    for i, entry in enumerate(events):
        if entry["type"] != "tool" or entry["message"]["name"] != "search":
            continue
        result = entry["message"]["content"]
        if result.startswith("Tool error:") and "Is a directory" in result:
            action = json.loads(events[i - 1]["message"]["content"])
            m.require(action["name"] == "search" and VERSION == 2, "Unexpected search replay")
            errors += 1
            replay = search(work, **action["arguments"])
            late = ("GUIDE.md:", "build_village.lua:", "views.json:")
            original = [line for line in replay.splitlines() if not line.startswith(late)]
            m.require(replay == "No matches" or original, "Match only present in a later file")
            matches += replay != "No matches"
    return dict(version=VERSION, directory_errors=errors, matched=matches)


def context_session(lab, narrow, task):
    row, files = attempt(lab, narrow, task)
    slot = row["paired_with"]
    rec = lab / "records" / slot / "original"
    work = lab.parent / "MatterBench-Creators-Wide-20261224" / slot
    events = lines(rec / "events.jsonl")
    limits = [e for e in events if e["type"] == "assistant" and e["reason"] == "length"]
    m.require(
        len(limits) == row["activity"]["cutoffs"]
        and all(e["usage"]["completion_tokens"] == 6144 for e in limits),
        "Inconsistent response cutoffs",
    )
    row["empty_cutoffs"] = sum(not e["message"]["content"] for e in limits)
    row["search_replay"] = search_replay(work, events)
    if task == "village":
        starter = read(rec.parent / "inputs.json")
        m.require(
            row["source_sha256"] == m.CONTEXT_SOURCE
            and not set(starter).intersection(("GUIDE.md", "build_village.lua", "views.json")),
            "Different delivered source",
        )
        executed = [c["args"]["code"] for c in lines(rec / "project-calls.jsonl") if c["tool"] == "run_lua"]
        m.require(
            len(executed) == 53
            and not any(
                "build_village" in call or "Coastal village reconstruction queued" in call
                for call in executed
            ),
            "Unreviewed construction command",
        )
    else:
        m.require(
            not row["completed"] and row["changed_files"] == 0, "Review the delivered source separately"
        )
    row.update(status="no_build", source_review=True)
    if task == "knocker":
        m.require(
            not (rec / "Hinge Recipe.lua").exists()
            and not (work / "Hinge Recipe.lua").exists()
            and not (rec.parent / "edit").exists(),
            "Unexpected recipe or edit",
        )
        row.update(trace=None, edit=None)
    else:
        add_world(lab, row, files)
        if row["new_volumes"] or any(
            row[k][s] for k in ("origin", "terrain") for s in ("static", "objects")
        ):
            row["status"] = "incomplete"
    return row, files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lab", type=Path, required=True)
    parser.add_argument("--narrow", type=Path, required=True)
    args = parser.parse_args()
    doc = json.loads(m.checked(m.DEFAULT, "context.json", m.CONTEXT_RECORD))
    for row in doc["trials"]:
        actual, files = context_session(args.lab, args.narrow, row["task"])
        m.require(actual == row, "Different session reduction")
        for path, blob in files.items():
            m.require((m.DEFAULT / path).read_bytes() == blob, "Different reviewed data")
        print(row["id"], "matched the private observations")


if __name__ == "__main__":
    main()
