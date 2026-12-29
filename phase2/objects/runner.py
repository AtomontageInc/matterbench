"""One user-requested, subscription-only controlled trial. Never run as a unit test."""

import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import briefs

HERE = briefs.HERE
FLAGS = [
    "claude",
    "--print",
    "--safe-mode",
    "--restricted",
    "--strict-mcp-config",
    "--tools",
    "",
    "--disable-slash-commands",
    "--no-session-persistence",
    "--no-chrome",
    "--permission-mode",
    "dontAsk",
    "--model",
    "sonnet",
    "--effort",
    "medium",
    "--input-format",
    "stream-json",
    "--output-format",
    "stream-json",
    "--verbose",
]
BUDGET = 180


def digest(b):
    return hashlib.sha256(b).hexdigest()


def read(p):
    return json.loads(p.read_bytes())


def save(p, data):
    with p.open("x", encoding="utf-8") as f:
        f.write(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def validate(parts):
    if not isinstance(parts, list) or not 1 <= len(parts) <= 64:
        raise ValueError("Missing or excessive parts")
    names = set()
    for part in parts:
        if not isinstance(part, list) or len(part) not in (7, 8, 9):
            raise ValueError("Invalid construction array")
        name, kind, color, *numbers = part
        if (
            not isinstance(name, str)
            or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_ .-]{0,62}", name)
            or name in names
        ):
            raise ValueError("Invalid or repeated name")
        names.add(name)
        if not isinstance(kind, str) or len(numbers) != {
            "box": 6,
            "sphere": 4,
            "cylinder": 6,
            "ring": 5,
        }.get(kind):
            raise ValueError("Invalid primitive")
        if not isinstance(color, str) or not re.fullmatch(r"#[a-fA-F0-9]{6}", color):
            raise ValueError("Invalid color")
        if not all(
            type(v) in (float, int) and (-3 <= v <= 3 if k < 3 else 0 < v <= 4)
            for k, v in enumerate(numbers)
        ):
            raise ValueError("Out-of-range part")
    return parts


def resolve(text):
    if len(text.encode()) > 32768:
        raise ValueError("Oversized construction")
    return validate(json.loads(text))


def message(prompt, photo=False):
    items = []
    if photo:
        data = (HERE / "reference.jpg").read_bytes()
        if digest(data) != "f11d7a26866cbb9ef7e2bd00808087aa04287285d20aea3299a6ad6a7eefe859":
            raise ValueError("Wrong reference")
        items.append(
            {
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": "image/jpeg",
                    "data": base64.b64encode(data).decode(),
                },
            }
        )
    items.append({"type": "text", "text": prompt})
    return (json.dumps({"type": "user", "message": {"role": "user", "content": items}}) + "\n").encode()


def status(env, cwd):
    def command(cmd):
        return subprocess.check_output(cmd, cwd=cwd, env=env, stderr=subprocess.DEVNULL, timeout=25)

    version = command(["claude", "--version"]).decode().strip()
    if version != "2.1.282 (Claude Code)":
        raise RuntimeError("Harness version changed")
    result = json.loads(command(["claude", "auth", "status", "--json"]))
    if (
        result.get("loggedIn"),
        result.get("authMethod"),
        result.get("apiProvider"),
        result.get("subscriptionType"),
    ) != (True, "claude.ai", "firstParty", "max"):
        raise RuntimeError("Requires the authorized Max subscription")
    return version


def invoke(path, payload, env, cwd):
    timed_out = False
    with (path / "activity.jsonl").open("xb") as activity, (path / "error.log").open("xb") as err:
        start = time.time()
        process = subprocess.Popen(
            FLAGS,
            cwd=cwd,
            env=env,
            stdin=subprocess.PIPE,
            stdout=activity,
            stderr=err,
            start_new_session=True,
        )
        try:
            process.communicate(payload, timeout=BUDGET)
        except subprocess.TimeoutExpired:
            timed_out = True
            os.killpg(process.pid, signal.SIGTERM)
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()
        elapsed = time.time() - start
    return dict(
        started_utc_s=start, duration_s=round(elapsed, 3), timeout=timed_out, exit=process.returncode
    )


def inspect(path):
    events = [
        json.loads(line) for line in (path / "activity.jsonl").read_text().splitlines() if line.strip()
    ]
    initial = next((x for x in events if x.get("type") == "system" and x.get("subtype") == "init"), {})
    end = next((x for x in reversed(events) if x.get("type") == "result"), {})
    model = initial.get("model")
    details = end.get("modelUsage", {})
    if len(details) == 1:
        model = next(iter(details))
    limits = details.get(model, {})
    calls = [
        b
        for x in events
        if x.get("type") == "assistant"
        for b in x["message"]["content"]
        if b.get("type") == "tool_use"
    ]
    obj = dict(
        model_id=model,
        model_versions=sorted(details),
        tools_used=len(calls),
        max_context_tokens=limits.get("contextWindow") or None,
        max_output_tokens=limits.get("maxOutputTokens") or None,
        output_tokens=limits.get("outputTokens"),
        input_tokens=limits.get("inputTokens"),
        external_tools=len(initial.get("mcp_servers", [])),
        turns=end.get("num_turns"),
        result_type=end.get("subtype"),
        completed=bool(end and not end.get("is_error")),
    )
    if not obj["completed"] or calls or obj["external_tools"] or not model:
        return obj, None
    return obj, end.get("result", "")


def verify():
    lock = read(HERE / "inputs.json")
    for name, h in lock["sha256"].items():
        if digest((HERE / name).read_bytes()) != h:
            raise ValueError(f"Changed input {name}")
    return digest((HERE / "inputs.json").read_bytes())


def run(root, trial, turn):
    locked = verify()
    key, mode = next((k, m) for t, k, m in briefs.assignments() if t == trial)
    if not 1 <= turn <= len(briefs.TASKS[key][1]):
        raise ValueError("Unknown request")
    previous = None
    if turn > 1:
        prior = root / trial / str(turn - 1)
        if (
            not (prior / "checked.json").is_file()
            or read(prior / "receipt.json")["inputs_sha256"] != locked
        ):
            raise ValueError("Measure and seal the previous attempt first")
        previous = (prior / "source.json").read_text()
        if digest(previous.encode()) != read(prior / "receipt.json")["source_sha256"]:
            raise ValueError("Changed prior source")
    prompt = briefs.prompt(key, mode, turn, previous)
    payload = message(prompt, key == "photo")
    env = {k: os.environ[k] for k in ("PATH", "LANG", "HOME", "TMPDIR", "USER") if k in os.environ}
    dest = root / trial / str(turn)
    with tempfile.TemporaryDirectory(dir=root) as work:
        version = status(env, work)
        dest.mkdir(exist_ok=False, parents=True)
        (dest / "prompt.txt").write_text(prompt)
        info = dict(
            trial=trial,
            family=key,
            scaffold_mode=mode,
            turn=turn,
            inputs_sha256=locked,
            harness_id="claude-code",
            harness_version=version,
            object_count=1,
            max_seconds=BUDGET,
            prompt_sha256=digest(prompt.encode()),
            request_sha256=digest(payload),
        )
        save(dest / "allocation.json", info)
        info.update(invoke(dest, payload, env, work))
        info["workspace_empty"] = not list(Path(work).iterdir())
        info["valid"] = False
        info["source_bytes"] = None
        try:
            metadata, text = inspect(dest)
            info.update(metadata)
            if text is not None:
                (dest / "source.json").write_bytes(text.encode())
                info.update(source_sha256=digest(text.encode()), source_bytes=len(text.encode()))
                resolve(text)
                info["valid"] = True
        except (ValueError, TypeError, KeyError) as e:
            info["invalid"] = type(e).__name__
        save(dest / "receipt.json", info)
        print(
            {
                k: info.get(k)
                for k in (
                    "trial",
                    "turn",
                    "model_id",
                    "result_type",
                    "valid",
                    "source_bytes",
                    "turns",
                    "tools_used",
                    "duration_s",
                    "timeout",
                    "max_context_tokens",
                    "max_output_tokens",
                )
            },
            flush=True,
        )
        return bool(
            info.get("completed")
            and info["workspace_empty"]
            and not info["timeout"]
            and not info["tools_used"]
        )


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("trial", choices=[t for t, _, _ in briefs.assignments()])
    parser.add_argument("turn", type=int)
    args = parser.parse_args()
    root = args.root.expanduser().resolve(strict=True)
    if root.is_relative_to(HERE.parents[1]):
        parser.error("Use a new private workspace outside this checkout")
    if not run(root, args.trial, args.turn):
        raise SystemExit(2)
