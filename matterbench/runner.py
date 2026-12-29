"""One sequential writer per experiment. Snapshots are append-only and failures are first-class results."""

import fcntl
import json
import os
import shutil
import tempfile
import traceback

from . import VERSION
from .adapters import GUIDES, IMAGE, SYNTAX_IMAGE, VM, filename, isolated_parse, syntax_check, web
from .budget import Clock, Halt, Ledger
from .core import append, digest, encode, ident, lines, now, provenance, read, write
from .fixtures import generate
from .grading import aggregate, grade
from .privacy import redact
from .providers import KEYS, call
from .offline import strip_wrapping


def records(root):
    return [
        read(root / ident(j["run"]) / "result.json")
        for j in read(root / "manifest.json")["jobs"]
        if (root / j["run"] / "result.json").exists()
    ]


def inputs(p, c):
    return (
        p["tasks"][c["task"]],
        p["instructions"][c.get("guide_key", c["environment"])],
        p["routes"][c["task"]],
    )


def source_for(c, turn, old, correction):
    name = filename(c)
    if name != "world.json":
        if c["task"] != "signal" or c["model"] != "fixture":
            raise Halt("unsupported", "This track has only a Signal Rock syntax control.")
        return (GUIDES / ("control.lua" if name.endswith("lua") else "control.js")).read_text()
    if c["model"] not in ("fixture", "fixture-static"):
        raise Halt("unsupported", "Unknown fixture")
    # Negative control intentionally recovers only when a revision is supplied.
    variant = "fixture" if correction else c["model"]
    return encode(generate(c["task"], turn, json.loads(old) if old else None, variant))


def assess(raw, c, step, folder, clock, vm=None):
    if filename(c) == "World.lua":
        if c.get("vm_source_only"):
            # Archived jobs used the full worker and did not declare a parser image.
            if c.get("parser_image", IMAGE) == IMAGE:
                parsed = isolated_parse(raw, "lua", clock)
            elif c["parser_image"] == SYNTAX_IMAGE:
                parsed = isolated_parse(raw, "lua", clock, parser_only=True)
            else:
                raise Halt("blocked", "Unknown Lua parser image")
            if not parsed["syntax"]:
                return {**parsed, "build": False}
            return {
                **parsed,
                "failure": "blocked",
                "errors": ["Source only. Lua parsed. No hosted execution or player checks attempted."],
            }
        syntax = syntax_check(raw, clock)
        if vm is None:
            return dict(
                failure="blocked",
                syntax=syntax,
                errors=["No isolated VM test editor requested. Hosted execution not attempted."],
            )
        return vm.deploy(raw, folder)
    return web(raw, c, folder, step, clock)


def fail(e):
    if isinstance(e, Halt):
        status = e.status
    elif isinstance(e, KeyboardInterrupt):
        status = "interrupted"
    else:
        status = "infrastructure_error"
    return {
        "failure": status,
        "errors": [redact(f"{type(e).__name__}: {e}")[:1300]],
        "build": False if status == "build_error" else None,
    }


def attempts_usage(root, c):
    if c["model_config"]["provider"] == "llama.cpp":
        data = [v for f in (root / c["run"]).glob("steps/*/attempt-*/calls.jsonl") for v in lines(f)]
        calls = sum(1 for v in data if v["event"] == "request")
        replies = [v for v in data if v["event"] == "response"]
        return {
            "inference_usd": None,
            "cost_kind": "local_unpriced",
            "model_calls": calls,
            **{
                k: sum(v[k] for v in replies)
                if len(replies) == calls and all(v[k] is not None for v in replies)
                else None
                for k in ("input_tokens", "output_tokens", "cached_tokens")
            },
        }
    events = [e for e in lines(root / "ledger.jsonl") if e["run"] == c["run"]]
    settled = [e for e in events if e["kind"] == "settled"]
    count = len(events) - len(settled)
    unknown = len(settled) != count
    stats = {
        k: None if unknown else sum(e[k] for e in settled)
        for k in ("input_tokens", "output_tokens", "cached_tokens")
    }
    stats.update(
        model_calls=count,
        inference_usd=None if unknown else sum(e["usd"] for e in settled),
        cost_kind="no_inference"
        if c["agent"] == "fixture"
        else "unavailable"
        if unknown
        else "api_estimate",
    )
    return stats


def evaluate_attempt(path, c, step, raw, clock, vm):
    started = clock.elapsed()
    folder = path / "screenshots"
    try:
        observation = assess(raw, c, step, folder, clock, vm)
        elapsed = clock.elapsed()
        if elapsed > clock.limit:
            observation.update(failure="timeout")
    except Exception as e:
        observation = fail(e)
        if not isinstance(e, Halt):
            write(path / "diagnostic.txt", redact(traceback.format_exc()))
    source_only = c.get("vm_source_only")
    tool_status = observation.get("failure")
    if source_only and observation.get("syntax") and tool_status == "blocked":
        tool_status = "ok"
    if not tool_status:
        if observation.get("build") is False:
            tool_status = "build_error"
        else:
            tool_status = "ok" if observation.get("runtime") else "runtime_error"
    append(
        path / "tools.jsonl",
        tool="parse_lua" if source_only else "render_and_observe",
        seconds=round(clock.elapsed() - started, 4),
        status=tool_status,
        response=observation.get("errors", []),
    )
    write(path / "observation.json", observation)
    return observation


def run_trial(p, c, root, trial, workspace):
    task, system, routes = inputs(p, c)
    clock = Clock(c["seconds"])
    run = c["run"]
    events = trial / "execution" / "events.jsonl"
    ledger = Ledger(root / "ledger.jsonl", run, c["max_cost"], p["experiment_cost"])
    manifest = {
        "schema": 1,
        "id": run,
        "experiment": p["id"],
        "plan": p["plan_id"],
        "started": now(),
        "command": p["command"],
        "benchmark": VERSION,
        "host": p["host"],
        "experiment_cost": p["experiment_cost"],
    }
    write(trial / "manifest.json", manifest)
    write(trial / "configuration.json", c)
    write(trial / "task.json", task)
    write(
        trial / "environment.json",
        {
            "adapter": c["environment"],
            "track": c["track"],
            "instructions": system,
            "routes": routes,
            "template": "viewer-v1"
            if filename(c) == "world.json"
            else "service default"
            if filename(c) == "World.lua"
            else "blank HTML",
        },
    )
    write(trial / "prompt.md", task["turns"][0]["prompt"])
    append(events, event="start", run=run)
    vm = None
    steps = []
    latest = None
    visible = playable = None
    attempts = 0
    code_bytes = 0
    first = True
    technical_errors = 0
    generated = None
    observed = {}
    history = []
    name = filename(c)
    prev_geometry = None
    editing = c["workflow"] in ("edits", "assembly")
    assembly_source = None
    committed_scene = None
    edit_error = None
    try:
        if (
            name != "world.json"
            and c["agent"] == "fixture"
            and (c["task"] != "signal" or c["model"] != "fixture")
        ):
            raise Halt("unsupported", "This track has only a Signal Rock syntax control.")
        provider = c["model_config"]["provider"]
        if c.get("vm_source_only") and (c["vm_test"] or name != "World.lua" or provider != "llama.cpp"):
            raise Halt("blocked", "Source-only requests must use offline inference without an editor.")
        if c.get("vm_source_only") and "parser_image" in c and not p["host"].get("worker_image_id"):
            raise Halt(
                "infrastructure_error",
                f"No local Lua worker. Run docker build --file Dockerfile.syntax --tag {SYNTAX_IMAGE} . "
                "before starting a new experiment.",
            )
        if c["vm_test"] and provider in KEYS and not os.getenv(KEYS[provider]):
            raise Halt("credentials_missing", f"Set {KEYS[provider]} before creating an editor")
        if c.get("local_device") == "metal" and "MTL0:" not in (p["host"].get("llama_devices") or ""):
            raise Halt(
                "infrastructure_error", "llama-completion did not list the requested Metal device MTL0"
            )
        if c["vm_test"] and provider == "llama.cpp":
            from .offline import checked_weights

            if not shutil.which("llama-completion"):
                raise Halt("infrastructure_error", "llama-completion missing")
            checked_weights(c)
        if c["vm_test"]:
            vm = VM(workspace, clock, run, iteration=c.get("iteration"))
            vm.start(events)
        if (
            name == "World.lua"
            and not c["vm_test"]
            and not c.get("vm_source_only")
            and c["agent"] != "fixture"
        ):
            hint = ""
            if provider == "llama.cpp" and c["workflow"] == "direct" and len(task["turns"]) == 1:
                hint = " Use --vm-source-only for local inference and isolated Lua parsing."
            raise Halt("blocked", "No VM test editor requested. Provider not called." + hint)
        for n, turn in enumerate(task["turns"], 1):
            t0 = clock.elapsed()
            usd0 = attempts_usage(root, c)["inference_usd"]
            snapshot = trial / "steps" / f"{n:02}"
            append(events, event="turn", step=n)
            clock.left()
            history.append(
                turn["prompt"]
                + ("\nTechnical route: " + routes[n - 1] if n <= len(routes) and routes[n - 1] else "")
            )
            write(snapshot / "prompt.md", turn["prompt"])
            correction = ""
            images = []
            for revision in range(1, 3):
                path = snapshot / f"attempt-{revision}"
                attempts += 1
                request = "Requests issued so far, in order:\n" + "\n".join(
                    f"{i}. {s}" for i, s in enumerate(history, 1)
                )
                if editing:
                    source = assembly_source if c["workflow"] == "assembly" else committed_scene
                    request += "\nCurrent source:\n" + (encode(source) if source else "(empty)")
                    if edit_error:
                        request += "\nPrevious batch rejected. No changes applied. " + edit_error
                    request += "\nApply the latest request as one JSON array of commands."
                elif generated is not None:
                    request += "\nCurrent source:\n" + generated
                request += correction
                write(path / "input.md", redact(request))
                append(events, event="attempt", step=n, number=revision)
                if c["agent"] == "fixture":
                    raw = source_for(c, n, latest, correction)
                elif c["model_config"]["provider"] == "llama.cpp":
                    from .offline import infer

                    raw = infer(c, system, request, n, revision, clock, path)
                else:
                    raw, _ = call(c["model_config"], system, request, images, ledger, clock, path)
                    raw = strip_wrapping(raw)
                if len(raw.encode()) > 1_500_000:
                    raise Halt("generation_error", "Source exceeds 1.5 MB")
                code_bytes += len(raw.encode())
                if editing:
                    from .edits import apply_edits

                    before = digest(committed_scene) if committed_scene else None
                    edit_error = None
                    try:
                        if c["workflow"] == "assembly":
                            from .assembly import assemble

                            assembly_source, committed_scene = assemble(assembly_source, raw)
                        else:
                            committed_scene = apply_edits(committed_scene, raw)
                        raw = encode(committed_scene)
                    except (ValueError, TypeError, OverflowError, RecursionError) as error:
                        edit_error = redact(str(error))[:300]
                        # Never pass an uncompiled response through as a playable world.
                        # The raw response stays in response.txt. The rejected source is inert.
                        raw = encode({"rejected_edits": raw})
                    append(
                        path / "tools.jsonl",
                        tool="edit_scene",
                        status="build_error" if edit_error else "ok",
                        response=edit_error,
                        before=before,
                        after=digest(committed_scene) if committed_scene else None,
                        parts=len(committed_scene["parts"]) if committed_scene else 0,
                    )
                generated = raw
                write(path / "source" / name, raw)
                append(
                    path / "tools.jsonl",
                    tool="write_source",
                    status="ok",
                    file=name,
                    sha256=digest(raw.encode()),
                )
                observed = evaluate_attempt(path, c, n, raw, clock, vm)
                g = grade(task, n, observed, steps[-1]["grade"] if steps else None)
                write(path / "grade.json", g)
                technical_errors += len(observed.get("errors", []))
                if revision == 1:
                    first &= g["status"] == "success"
                if observed.get("render") and visible is None:
                    visible = clock.elapsed()
                if (
                    observed.get("runtime")
                    and g["passed"]
                    and playable is None
                    and any(
                        x["status"] == "pass"
                        and x["probe"] in {"walk", "enter", "join", "descend", "interiors"}
                        for x in g["checks"]
                    )
                ):
                    playable = clock.elapsed()
                allowed = g["status"] in (
                    "build_error",
                    "render_error",
                    "runtime_error",
                    "functional_failure",
                )
                visual = c["workflow"] == "visual" and observed.get("render")
                if (
                    revision == 2
                    or c["workflow"] in ("direct", "structured", "edits", "assembly")
                    or not (allowed or visual)
                ):
                    break
                if visual:
                    images = [
                        path / "screenshots" / f"{v}.png"
                        for v in ("overview", "ground")
                        if (path / "screenshots" / f"{v}.png").exists()
                    ]
                correction = "\nRevise once using these diagnostics. Preserve working behavior.\n" + encode(
                    redact(
                        {
                            "errors": g["errors"],
                            "failed": [x["criterion"] for x in g["checks"] if x["status"] == "fail"],
                        }
                    )
                )
            geometry = None
            if name == "world.json" and observed.get("build"):
                from collections import Counter

                geometry = Counter(encode(x) for x in json.loads(generated)["parts"])
            retained = sum((geometry & prev_geometry).values()) if geometry and prev_geometry else None
            previous = sum(prev_geometry.values()) if prev_geometry else None
            prev_geometry = geometry
            latest = generated
            usd = attempts_usage(root, c)["inference_usd"]
            stepdata = {
                "turn": n,
                "attempts": revision,
                "artifact": str(path.relative_to(trial)),
                "grade": g,
                "source_sha256": digest(latest.encode()),
                "editable_source": bool(latest.strip()),
                "geometry": {"unchanged_parts": retained, "previous_parts": previous},
                "seconds": round(clock.elapsed() - t0, 4),
                "cumulative_seconds": clock.elapsed(),
                "usd": None if usd is None or usd0 is None else round(usd - usd0, 10),
                "cumulative_usd": usd,
                "cumulative_errors": technical_errors,
                "telemetry": observed.get("telemetry", {}),
            }
            steps.append(stepdata)
            write(snapshot / "snapshot.json", stepdata)
            append(events, event="snapshot", step=n, status=g["status"], seconds=stepdata["seconds"])
            print(
                f"  step {n}/{len(task['turns'])} · {g['status']} · {g['passed']}/{g['total']} verified",
                flush=True,
            )
            if g["status"] in (
                "blocked",
                "timeout",
                "infrastructure_error",
                "outcome_unknown",
                "usage_unknown",
            ):
                break
        return finish(
            root,
            trial,
            task,
            c,
            manifest,
            steps,
            observed,
            clock.elapsed(),
            visible,
            playable,
            first,
            attempts,
            code_bytes,
        )
    except (Exception, KeyboardInterrupt) as e:
        if not isinstance(e, (Halt, KeyboardInterrupt)):
            write(trial / "diagnostic.txt", redact(traceback.format_exc()))
        result = finish(
            root,
            trial,
            task,
            c,
            manifest,
            steps,
            fail(e),
            clock.elapsed(),
            visible,
            playable,
            False,
            attempts,
            code_bytes,
            aborted=True,
        )
        if isinstance(e, KeyboardInterrupt):
            raise
        return result


def finish(
    root,
    trial,
    task,
    c,
    manifest,
    steps,
    observed,
    elapsed,
    visible,
    playable,
    first,
    attempts,
    code_bytes,
    aborted=False,
):
    if aborted or not steps:
        g = grade(task, len(task["turns"]), observed, steps[-1]["grade"] if steps else None)
    else:
        g = steps[-1]["grade"]
    tools = [v for f in trial.glob("steps/*/attempt-*/tools.jsonl") for v in lines(f)]
    tools += [v for v in lines(trial / "execution/events.jsonl") if "tool" in v]
    if steps:
        last = trial / steps[-1]["artifact"]
        for d in ("source", "screenshots"):
            if (last / d).exists():
                shutil.copytree(last / d, trial / d, dirs_exist_ok=True)
    ledger_rows = [row for row in lines(root / "ledger.jsonl") if row["run"] == c["run"]]
    if ledger_rows:
        write(trial / "execution/usage.json", ledger_rows)
    metrics = {
        **attempts_usage(root, c),
        "wall_seconds": elapsed,
        "first_visible_upper_s": visible,
        "first_playable_upper_s": playable,
        "success_seconds": elapsed if g["status"] == "success" else None,
        "tool_calls": len(tools),
        "failed_tool_calls": sum(t.get("status", "ok") != "ok" or t.get("code", 0) != 0 for t in tools),
        "first_attempt_success": bool(first and g["status"] == "success"),
        "retries": sum(
            1
            for event in lines(trial / "execution/events.jsonl")
            if event.get("event") == "attempt" and event["number"] > 1
        ),
        "attempts": max(
            attempts,
            sum(1 for event in lines(trial / "execution/events.jsonl") if event.get("event") == "attempt"),
        ),
        "generated_bytes": code_bytes,
        "human_interventions": 0,
        "hosting_usd": None,
        "execution_usd": None,
        "telemetry": observed.get("telemetry", {}),
    }
    result = dict(
        schema=1,
        id=c["run"],
        experiment=manifest["experiment"],
        configuration=c,
        started=manifest["started"],
        ended=now(),
        status=g["status"],
        grade=g,
        metrics=metrics,
        steps=steps,
        command=manifest["command"],
    )
    write(trial / "metrics.json", metrics)
    write(trial / "evaluation" / "original.json", g)
    append(trial / "execution/events.jsonl", event="end", status=g["status"], errors=g["errors"])
    write(trial / "result.json", result)
    return result


def execute(root, allow_paid=False, vm_test=False):
    p = read(root / "manifest.json")
    if p["id"] != root.name:
        raise ValueError("Invalid experiment folder")
    if any(c["vm_test"] for c in p["jobs"]) and not vm_test:
        raise ValueError("VM resume requires --vm-test")
    if any(c["model_config"]["provider"] in ("openai", "anthropic") for c in p["jobs"]) and not allow_paid:
        raise ValueError("Paid resume requires --allow-paid")
    current = provenance()
    if any(
        p["host"].get(k) != current.get(k)
        for k in ("runner_sha256", "package_lock_sha256", "python_lock_sha256")
    ):
        raise ValueError("Runner changed. Restore the original checkout or start a new experiment.")
    stored_plan = {k: v for k, v in p.items() if k not in ("id", "host", "started", "plan_id")}
    stored_plan["jobs"] = [{k: v for k, v in j.items() if k != "run"} for j in p["jobs"]]
    if "exp-" + digest(stored_plan)[:12] != p["plan_id"]:
        raise ValueError("Experiment plan fingerprint changed")
    with (root / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for i, c in enumerate(p["jobs"]):
            trial = root / ident(c["run"])
            if (trial / "result.json").exists():
                continue
            print(
                f"[{i + 1}/{len(p['jobs'])}] {trial.name} · {c['environment']} / {c['task']} / {c['model']}",
                flush=True,
            )
            if trial.exists():
                # Never repeat a partially billed or executed trial.
                info = (
                    read(trial / "manifest.json")
                    if (trial / "manifest.json").exists()
                    else {"started": p["started"], "experiment": p["id"], "command": p["command"]}
                )
                task = p["tasks"][c["task"]]
                write(trial / "task.json", task)
                steps = [read(f) for f in sorted(trial.glob("steps/*/snapshot.json"))]
                finish(
                    root,
                    trial,
                    task,
                    c,
                    info,
                    steps,
                    fail(Halt("interrupted", "Partial run retained at resume")),
                    sum(s["seconds"] for s in steps),
                    None,
                    None,
                    False,
                    0,
                    0,
                    True,
                )
                continue
            trial.mkdir(mode=0o700)
            with tempfile.TemporaryDirectory(prefix="mb-editor-") as tmp:
                r = run_trial(p, c, root, trial, tmp)
                if r["grade"]["errors"]:
                    print("  " + str(r["grade"]["errors"][0])[:230])
        rs = records(root)
        write(root / "summary.json", aggregate(rs))
        return rs


def reevaluate(trial, step=None):
    original = read(trial / "result.json")
    task = read(trial / "task.json")
    c = original["configuration"]
    if digest(task) != c["task_sha256"]:
        raise ValueError("Task hash mismatch")
    if not original["steps"]:
        raise ValueError("No completed snapshot to evaluate")
    selected = original["steps"] if step is None else [s for s in original["steps"] if s["turn"] == step]
    if not selected:
        raise ValueError("No such snapshot")
    folder = trial / "evaluation" / ("replay-" + now().replace(":", "").replace("+", "-"))
    previous = None
    grades = []
    for s in selected:
        path = trial / ("steps/%02d/attempt-%d" % (s["turn"], s["attempts"]))
        raw = (path / "source" / filename(c)).read_text()
        if digest(raw.encode()) != s["source_sha256"]:
            raise ValueError("Source hash mismatch. Original evidence retained.")
        output = folder / f"{s['turn']:02}"
        if c["environment"] == "virtualmatter" and not c.get("vm_source_only"):
            # Never launch an editor while regrading. Reapply the rubric to the captured observations.
            obs = read(path / "observation.json")
            write(output / "observation.json", obs)
        else:
            obs = evaluate_attempt(output, c, s["turn"], raw, Clock(max(60, c["seconds"])), None)
        previous = grade(task, s["turn"], obs, previous)
        grades.append(previous)
        write(output / "grade.json", previous)
    write(folder / "result.json", {"original": original["id"], "host": provenance(), "grades": grades})
    return folder, grades


def regression(a, b):
    ca, cb = a["configuration"], b["configuration"]
    if ca["task_sha256"] != cb["task_sha256"] or ca["track"] != cb["track"]:
        raise ValueError("Match task hash and track before assessing regression")
    old = {x["id"]: x["status"] for x in a["grade"]["checks"]}
    new = {x["id"]: x["status"] for x in b["grade"]["checks"]}
    return {
        "baseline": a["id"],
        "candidate": b["id"],
        "outcomes": [a["status"], b["status"]],
        "regressions": [k for k in old if old[k] == "pass" and new.get(k) == "fail"],
        "lost_evidence": [k for k in old if old[k] == "pass" and new.get(k) not in ("pass", "fail")],
        "gains": [k for k in new if old.get(k) != "pass" and new[k] == "pass"],
        "seconds_delta": round(b["metrics"]["wall_seconds"] - a["metrics"]["wall_seconds"], 4),
        "inference_usd": [a["metrics"]["inference_usd"], b["metrics"]["inference_usd"]],
        "changed_factors": sorted(
            k
            for k in (ca.keys() | cb.keys()) - {"run", "repetition"}
            if k not in ca or k not in cb or ca[k] != cb[k]
        ),
    }
