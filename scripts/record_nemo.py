"""Reconcile the early NemoChonk trials without exposing any service logs or project files."""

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


def actions(rec, settings):
    """Reduce only action names, call timing, context totals and exact repetition counts."""
    events = lines(rec / "events.jsonl")
    intro = events[0]
    m.require(
        intro["subtype"] == "init"
        and intro["model"] == m.NEMO
        and len(intro["tools"]) == (8 if settings["task"] == "knocker" else 16),
        "Different initial tools",
    )
    responses = [r for r in events if r["type"] == "assistant"]
    results = [r for r in events if r["type"] == "tool"]
    receipts = lines(rec / "receipts.jsonl")
    data = io.StringIO()
    writer = csv.writer(data, lineterminator="\n")
    writer.writerow(m.ACTION_COLUMNS)
    seen = {}
    steps = zip(
        lines(rec / "steps.jsonl"),
        lines(rec / "requests.jsonl"),
        responses,
        receipts,
        lines(rec / "calls.jsonl"),
        results,
        strict=True,
    )
    for i, (step, request, response, receipt, call, result) in enumerate(steps, 1):
        body = response["message"]["content"]
        action = json.loads(body)
        name = action["name"]
        m.require(
            i == step["step"] == request["step"] == receipt["step"]
            and response["seed"] == settings["seed"] + i - 1
            and receipt["model"] == response["model"] == m.NEMO
            and receipt["reason"] == response["reason"] == "stop"
            and receipt["content_sha256"] == m.digest(body.encode())
            and response["usage"] == receipt["usage"]
            and name == call["name"] == result["message"]["name"]
            and name in intro["tools"]
            and step["start"] <= request["t"] <= receipt["t"] <= call["t"] <= settings["end"],
            "Unmatched request, model, response or project action",
        )
        key = fingerprint(action)
        first = seen.setdefault(key, i)
        usage = receipt["usage"]
        writer.writerow(
            [
                i,
                name,
                int(call["ok"]),
                first,
                step["history_groups"],
                usage["prompt_tokens"],
                usage["completion_tokens"],
                round(call["t"] - settings["start"], 3),
            ]
        )
    return data.getvalue().encode()


def session(lab, key):
    """Read only retained inputs and original receipts. Never load a provider or open a project."""
    rec = lab / "records" / key / "original"
    cfg, turn = read(rec / "settings.json"), read(rec / "turn.json")
    task = cfg["task"]
    catalog = {r["id"]: r for r in read(rec / "catalog.json")}
    m.require(
        key == "nemo-" + task
        and cfg["stage"] == "original"
        and cfg["model"] == m.NEMO
        and cfg["root"] == m.NEMO_ROOT
        and all(
            catalog[k]["root"] == m.NEMO_ROOT and catalog[k]["window"] == 524288
            for k in (m.NEMO, "Mistral-5-Nano")
        )
        and cfg["plan"] == sha(lab / "PLAN.md") == m.STUDY_PLAN
        and cfg["local_plan"] == sha(lab / "NEMO.md") == m.NEMO_PLAN
        and cfg["project_tools"]["qrunner.py"] == m.ACTION_LOOP
        and cfg["project_tools"]["nemo.py"] == sha(lab / "bin/nemo.py") == m.NEMO_RUNNER
        and cfg["seed"] == 19
        and cfg["input_target"] == 18288
        and cfg["output_limit"] == 6144
        and cfg["prompt_sha256"] == sha(rec / "brief.txt"),
        "Different service, project loop or setup",
    )
    content = (rec / "brief.txt").read_bytes()
    normal = m.digest(content) if task == "knocker" else brief(content)
    m.require(normal == m.BRIEFS[task], "Different brief")
    limit = 2100 if task == "knocker" else 1800
    m.require(
        cfg["budget"] == limit
        and abs(cfg["end"] - cfg["start"] - limit) < 0.001
        and not turn["timeout"]
        and turn["exit"] == 1
        and abs(turn["end"] - cfg["start"] - turn["elapsed"]) < 0.1
        and (rec / "error.log").read_text().rstrip().endswith("RuntimeError: Tool round limit"),
        "Unexplained stop",
    )
    inputs = read(rec.parent / "inputs.json")
    m.require(
        tree(lab.parent / "MatterBench-Creators-20261224" / key) == inputs,
        "Files changed during a read-only trial",
    )
    table = actions(rec, cfg)
    rows = list(csv.DictReader(io.StringIO(table.decode())))
    info = dict(
        id=key,
        task=task,
        model=m.NEMO,
        harness="MatterBench tool loop",
        effort="not configurable",
        budget_s=limit,
        elapsed_s=round(turn["elapsed"], 3),
        timeout=False,
        completed=False,
        attempt=1,
        status="no_build",
        stop="round_limit",
        source_sha256=None,
        play=None,
        frames={},
        settings_sha256=sha(rec / "settings.json"),
        events_sha256=sha(rec / "events.jsonl"),
        inputs_sha256=sha(rec.parent / "inputs.json"),
        prompt_sha256=cfg["prompt_sha256"],
        brief_sha256=normal,
        starter_files=len(inputs),
        source_review=True,
        tools=dict(sorted(Counter(a["action"] for a in rows).items())),
        tool_errors=sum(r["ok"] == "0" for r in rows),
        output_tokens=sum(int(r["output_tokens"]) for r in rows),
        unique_requests=len({a["first"] for a in rows}),
        action_sha256=m.digest(table),
        receipts_sha256=sha(rec / "receipts.jsonl"),
        branch="release/iteration080",
        build="80.0.21948" if task == "knocker" else "80.0.21965",
    )
    info["revision"] = m.BUILDS[info["build"]]
    files = {key + "-actions.csv": table}
    if task == "knocker":
        info.update(trace=None, edit=None)
        m.require(
            not (rec / "Hinge Recipe.lua").exists() and info["inputs_sha256"] == m.SHARED,
            "Different input or recipe present",
        )
        return info, files
    base = lab / "checks" / key
    audit = base / "audit"
    guides = {n: v for n, v in inputs.items() if n.endswith((".md", ".lua"))}
    methods = read(base / "tools80/tools.json")
    calls = lines(rec / "project-calls.jsonl")
    m.require(
        len(calls) == info["tools"].get("time_left", 0)
        and all(c["tool"] == "time_left" for c in calls)
        and read(audit / "source.json") == {"local": {}, "mirror": {}}
        and not read(audit / "creator-images.json")
        and read(lab / key / "private/target.json")["region"] == "EU",
        "A server action, file change or different editor was observed",
    )
    for directory in (audit, base / "tools80", base / "oriented"):
        (version_file,) = directory.glob("version-*.json")
        version = dict(branch=info["branch"], version=info["build"], hash=info["revision"])
        m.require(read(version_file) == version, "Different measurement server")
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
        "Unmatched final view",
    )
    files["media/vm/" + key + "/end.jpg"] = (audit / "frames/actual.jpg").read_bytes()
    tables = {}
    for name in ("parts", "inventory", "bounds"):
        filename = f"{key}-{name}.csv"
        root = base / "oriented" if name == "bounds" else audit
        files[filename] = (root / f"{name}.csv").read_bytes()
        tables[filename] = m.digest(files[filename])
    info.update(
        measurements=tables,
        region="EU",
        sdk_files=len(guides),
        sdk_sha256=fingerprint(guides),
        server_tools_sha256=fingerprint(methods),
        review_sha256=fingerprint(tree(base)),
        inventory=inv,
        editor_at_end=frame,
        new_volumes=0,
    )
    return info, files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lab", type=Path, required=True)
    lab = parser.parse_args().lab
    document = read(m.DEFAULT / "nemo.json")
    for row in document["trials"]:
        actual, files = session(lab, row["id"])
        m.require(row == actual, "Different session reduction")
        for path, content in files.items():
            m.require((m.DEFAULT / path).read_bytes() == content, "Different reviewed data")
        print(row["id"], "matched the private observations")


if __name__ == "__main__":
    main()
