"""Flat evidence tables for the complete, reviewed examples. No new grades or model calls."""

import csv
import io
import shlex

from .core import digest, read, write
from .study import state


def trial_fields(r):
    c = r["configuration"]
    return dict(
        experiment=r["experiment"],
        run=r["id"],
        kind=r["kind"],
        variant=c["variant"],
        task=c["task"],
        version=c["task_version"],
        track=c["track"],
        environment=c["environment"],
        model=c["model"],
        workflow=c["workflow"],
        guide=c.get("documentation_variant", "base"),
        seed=c.get("sample_seed"),
    )


def check_rows(r, task):
    """Emit the full schedule, even for an attempt that failed before its first test."""
    steps = {step["turn"]: step for step in r["steps"]}
    if list(steps) != list(range(1, len(r["steps"]) + 1)) or len(steps) > len(task["turns"]):
        raise ValueError(f"{r['id']}: steps out of order or outside the task")
    active = {}
    for turn, brief in enumerate(task["turns"], 1):
        for req in brief["requirements"]:
            if req["id"] in active:
                raise ValueError("Repeated requirement")
            active[req["id"]] = (turn, req)
        step = steps.get(turn)
        grade = step["grade"] if step else None
        checks = {x["id"]: x for x in grade["checks"]} if grade else {}
        if grade and (set(checks) != set(active) or len(checks) != len(grade["checks"])):
            raise ValueError(f"{r['id']}: check schedule does not match turn {turn}")
        for key, (introduced, req) in active.items():
            raw = checks.get(key, {})
            if raw and any(req[k] != raw[k] for k in ("probe", "criterion")):
                raise ValueError(f"{r['id']}: changed requirement at turn {turn}")
            yield dict(
                **trial_fields(r),
                turn=turn,
                last_scheduled_turn=turn == len(task["turns"]),
                recorded=step is not None,
                introduced=introduced,
                check=key,
                criterion=req["criterion"],
                probe=req["probe"],
                step_status=grade["status"] if grade else None,
                recorded_status=raw.get("status"),
                observation=state(grade, key),
                source_sha256=step.get("source_sha256") if step else None,
            )


def call_rows(folder, r):
    """Report each dispatched inference request, including those with no completed response."""
    for attempt in r["attempt_log"]:
        if not attempt.get("calls"):
            continue
        path = folder / r["id"] / attempt["path"]
        events = read(path / "calls.json")
        if not events:
            continue
        (request,) = [item for item in events if item["event"] == "request"]
        responses = [item for item in events if item["event"] == "response"]
        if len(responses) > 1:
            raise ValueError("Multiple responses to one request")
        response = responses[0] if responses else {}
        args = shlex.split(request.get("args", ""))

        def limit(key):
            return int(args[args.index(key) + 1]) if key in args else None

        yield dict(
            **trial_fields(r),
            turn=attempt["turn"],
            attempt=attempt["attempt"],
            requested_utc=request["time"],
            call_seed=request.get("seed"),
            context_tokens=limit("-c"),
            output_limit=limit("-n"),
            prompt_sha256=digest(request["prompt"].encode()),
            call_log_sha256=digest((path / "calls.json").read_bytes()),
            response_recorded=bool(responses),
            attempt_status=attempt["status"],
            call_seconds=response.get("seconds"),
            input_tokens=response.get("input_tokens"),
            output_tokens=response.get("output_tokens"),
            cached_tokens=response.get("cached_tokens"),
            accounting=response.get("accounting"),
        )


def write_table(path, rows):
    if not rows:
        raise ValueError(f"No records for {path.name}")
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    write(path, output.getvalue())
