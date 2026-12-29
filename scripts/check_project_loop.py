"""Diagnose the saved Qwen and NemoChonk trials without contacting a model.

With --lab, also replay the three archived 24K lookup streams. Only the text
returned by the discovery tools changes in this simulation. Hold the original
actions, fixed prompt size, per-round byte/token estimates and eviction rule
constant. The same calls may read fewer lines under pagination. These counts
measure retained exchanges, not model behaviour or construction.
"""

import argparse
from dataclasses import dataclass
import json
from math import ceil
from pathlib import Path
from statistics import median
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

from matterbench.project_loop import LOOKUPS, VERSION, lookup  # noqa: E402
from record_model_trials import fingerprint, lines, m, read  # noqa: E402
from record_nemo import session  # noqa: E402


@dataclass(frozen=True)
class Exchange:
    key: str
    method: str
    size: int
    ratio: float


def windows(exchanges, fixed, limit):
    """Oldest complete pair leaves first. Ratio is the one used before each original call."""
    start = used = 0
    history = []
    previous = {}
    repeats = retained = reads = retained_reads = 0
    for i, exchange in enumerate(exchanges):
        m.require(
            exchange.ratio > 0 and ceil(fixed / exchange.ratio) <= limit, "Fixed prompt exceeds limit"
        )
        while start < i and ceil((fixed + used) / exchange.ratio) > limit:
            used -= exchanges[start].size
            start += 1
        history.append(i - start)
        if exchange.key in previous:
            kept = previous[exchange.key] >= start
            repeats += 1
            retained += kept
            if exchange.method == "read_file":
                reads += 1
                retained_reads += kept
        previous[exchange.key] = i
        used += exchange.size
    return history, dict(
        median_pairs=median(history),
        repeats=repeats,
        retained=retained,
        repeated_reads=reads,
        retained_reads=retained_reads,
    )


def replay(lab, row):
    key = row["id"]
    actual, _ = session(lab, key)
    m.require(row == actual, "Archived session does not match the reviewed record")
    project = lab.parent / "MatterBench-Creators-20261224" / key
    rec = lab / "records" / key / "original"
    events = lines(rec / "events.jsonl")
    replies = [e for e in events if e["type"] == "assistant"]
    results = [e for e in events if e["type"] == "tool"]
    requests = lines(rec / "requests.jsonl")
    steps = lines(rec / "steps.jsonl")
    target = read(rec / "settings.json")["input_target"]
    # The second request's ratio is the exact byte count of the first request
    # divided by its observed prompt tokens, unless the original estimator clamped it.
    ratio = requests[1]["ratio"]
    m.require(2.4 < ratio < 4.5, "Cannot recover the fixed prompt size")
    fixed = round(ratio * replies[0]["usage"]["prompt_tokens"])
    original, paged = [], []
    for req, reply, result in zip(requests, replies, results, strict=True):
        body = reply["message"]["content"]
        action = json.loads(body)
        name = action["name"]
        text = result["message"]["content"]
        m.require(name in LOOKUPS | {"time_left"}, "Unexpected action in read-only session")
        # Count two message overheads and the team's label on the user-role tool result.
        overhead = 48 + len(body.encode()) + len(f"Project tool result ({name}):\n".encode())
        identity = fingerprint(action)
        original.append(Exchange(identity, name, overhead + len(text.encode()), req["ratio"]))
        if name in LOOKUPS:
            try:
                text = lookup(project, name, action["arguments"])
            except ValueError as exc:
                text = "Tool error: " + str(exc)
        paged.append(Exchange(identity, name, overhead + len(text.encode()), req["ratio"]))
    groups, before = windows(original, fixed, target)
    m.require(groups == [s["history_groups"] for s in steps], "Original eviction decisions differ")
    public = m.check_action_log(m.DEFAULT, row)
    m.require(
        before["repeats"] == public["repeated"]
        and before["repeats"] - before["retained"] == public["previous_result_removed"],
        "Different repetition counts",
    )
    _, after = windows(paged, fixed, target)
    return dict(id=key, rounds=len(original), input_target=target, original=before, paged=after)


def diagnostics():
    """Recount the public evidence without needing private traces or the original workspaces."""
    models = json.loads(m.checked(m.DEFAULT, "models.json", m.MODEL_RECORD))
    narrow = json.loads(m.checked(m.DEFAULT, "nemo.json", m.NEMO_RECORD))
    wide = json.loads(m.checked(m.DEFAULT, "context.json", m.CONTEXT_RECORD))
    trials = {}
    for row in models["trials"]:
        if row["id"].startswith("qwen-"):
            trials[row["id"]] = dict(
                model=row["model"],
                status=row["status"],
                stop=row.get("stop_reason") or ("time_limit" if row["timeout"] else "handoff"),
                tool_calls=sum(row["tools"].values()),
                write_calls=sum(row["tools"].get(name, 0) for name in m.WRITES),
                tool_errors=row["tool_errors"],
            )
    for target, doc in ((narrow["context_target"], narrow), (wide["context_targets"][-1], wide)):
        for row in doc["trials"]:
            raw = m.checked(m.DEFAULT, row["id"] + "-actions.csv", row["action_sha256"])
            stats = m.context_stats(raw, row["task"], target)
            if doc is wide:
                m.require(stats == row["activity"], "Different wide-context activity")
            trials[row["id"]] = dict(
                model=row["model"],
                status=row["status"],
                stop=row["stop"],
                context=target,
                replies=stats["responses"],
                successful_writes=stats["writes"],
                repeated_actions=stats["repeated"],
                previous_result_removed=stats["removed"],
                output_cutoffs=stats["cutoffs"],
                empty_cutoffs=row.get("empty_cutoffs", 0),
            )
    return trials, narrow["trials"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--lab", type=Path, help="Optional original 24K operator directory for local replay"
    )
    lab = parser.parse_args().lab
    trials, narrow = diagnostics()
    result = {"saved_trials": trials}
    if lab:
        result.update(loop_version=VERSION, fixed_action_replay=[replay(lab, row) for row in narrow])
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
