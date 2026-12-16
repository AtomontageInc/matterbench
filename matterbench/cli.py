"""Small command-line surface. All external writes are opt-in."""

import argparse
import json
import os
import shutil
import sys
from pathlib import Path
from . import VERSION
from .adapters import ENVS, TRACKS, WORKFLOWS, IMAGE, vm_environment
from .budget import Halt
from .core import RUNS, catalog, command, ident, provenance, read, suite, trial, write
from .plan import allocate, plan
from .providers import KEYS
from .runner import execute, records, reevaluate, regression


def parser():
    p = argparse.ArgumentParser(prog="matterbench")
    p.add_argument("--version", action="version", version=VERSION)
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("doctor").add_argument("--auth", action="store_true")
    sub.add_parser("list").add_argument(
        "what", choices=["tasks", "suites", "environments", "models", "workflows"]
    )
    sub.add_parser("validate")
    for mode in ("run", "compare"):
        q = sub.add_parser(mode)
        pick = q.add_mutually_exclusive_group(required=True)
        pick.add_argument("--task")
        pick.add_argument("--suite")
        q.add_argument(
            "--environment",
            "--environments",
            default="threejs" if mode == "run" else "virtualmatter,threejs",
        )
        q.add_argument("--model", "--models", default="fixture")
        q.add_argument("--models-file", default="models.json")
        q.add_argument("--workflow", "--workflows", default="direct")
        q.add_argument("--track", choices=TRACKS, default="controlled")
        q.add_argument("--variant", default="base")
        q.add_argument(
            "--documentation", default="base", help="Comma-separated registered technical guide variants"
        )
        q.add_argument("--trials", type=int, default=1)
        q.add_argument(
            "--seed",
            type=int,
            default=read("benchmark.json")["default_seed"] if Path("benchmark.json").exists() else 17,
        )
        q.add_argument("--max-time", type=float)
        q.add_argument(
            "--local-context", type=int, choices=(8192, 16384), help="Shared llama.cpp window in tokens"
        )
        q.add_argument("--max-cost", type=float)
        q.add_argument("--experiment-cost", type=float)
        q.add_argument("--dry-run", action="store_true")
        q.add_argument("--allow-paid", action="store_true")
        vm = q.add_mutually_exclusive_group()
        vm.add_argument(
            "--vm-test", action="store_true", help="Create new editors on configured isolated test service"
        )
        vm.add_argument(
            "--vm-source-only",
            action="store_true",
            help="Generate practical Lua with a pinned local model and parse it offline. No editor or execution.",
        )
    q = sub.add_parser("resume")
    q.add_argument("experiment")
    q.add_argument("--allow-paid", action="store_true")
    q.add_argument("--vm-test", action="store_true")
    q = sub.add_parser("evaluate")
    q.add_argument("run")
    q.add_argument("--step", type=int)
    q = sub.add_parser("regression")
    q.add_argument("--baseline", required=True)
    q.add_argument("--candidate")
    q = sub.add_parser("report")
    q.add_argument("experiment")
    q = sub.add_parser("site")
    q.add_argument("--experiment", action="append")
    q.add_argument("--reviewed", action="append", default=[], metavar="EXPERIMENT")
    q.add_argument("--out", type=Path, default=Path("site"))
    q.add_argument("--examples", action="store_true")
    q = sub.add_parser("replay")
    q.add_argument("run")
    q.add_argument("--step", type=int)
    q.add_argument("--port", type=int, default=8041)
    q.add_argument("--archive", type=Path, help="Read a controlled world from an experiment ZIP")
    q.add_argument("--shared", action="store_true", help="Allow two browser profiles on loopback")
    q = sub.add_parser("export")
    q.add_argument("experiment")
    q.add_argument("--reviewed", action="store_true")
    sub.add_parser("verify").add_argument("folder", type=Path)
    q = sub.add_parser("audit", help="Independently regrade controlled snapshots in a ZIP")
    q.add_argument("archive", type=Path)
    q.add_argument("--run")
    q.add_argument("--step", type=int)
    q.add_argument(
        "--transitions",
        action="store_true",
        help="Test each incoming request on both the previous and edited scene",
    )
    q.add_argument("--task-revision", help="Read only the task definition from this full local commit ID")
    from .reviews import commands

    commands(sub)
    return p


def describe():
    return {
        "tasks": [f"{t['number']} {k} v{t['version']} · {t['title']}" for k, t in catalog().items()],
        "suites": [s.stem for s in Path("suites").glob("*.json")],
        "environments": ENVS,
        "models": list(read("models.json")),
        "workflows": WORKFLOWS,
    }


def doctor(auth=False):
    from .world import assets
    from playwright.sync_api import sync_playwright

    result = provenance()
    result["credentials_present"] = {k: bool(os.environ.get(v)) for k, v in KEYS.items()}
    result["vm_auth"] = "not checked"
    if auth:
        profile = {
            k: v
            for k, v in os.environ.items()
            if k.startswith("VIRTUALMATTER_") or k in ("HOME", "PATH", "LANG", "TMPDIR")
        }
        profile["VIRTUALMATTER_NO_AUTO_LOGIN"] = "1"
        result["vm_auth"] = (
            "authenticated" if command(["virtualmatter", "whoami"], env=profile) else "unavailable"
        )
    try:
        vm_environment()
        result["vm_test_profile"] = "configured"
    except Halt:
        result["vm_test_profile"] = "not configured"
    result["docker_worker"] = bool(command(["docker", "image", "inspect", "--format", "{{.Id}}", IMAGE]))
    result["luac"] = bool(shutil.which("luac"))
    assets()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            chromium_sandbox=os.getenv("MB_CONTAINER") != "1", args=["--enable-unsafe-swiftshader"]
        )
        result["chromium"] = browser.version
        result["webgl2"] = browser.new_page().evaluate(
            "!!document.createElement('canvas').getContext('webgl2')"
        )
        browser.close()
    print(json.dumps(result, indent=2))
    return int(not result["webgl2"])


def dispatch(a):
    op = a.command
    if op in ("blind", "votes", "calibration", "judge", "rate"):
        from .reviews import dispatch as review_dispatch

        return review_dispatch(a)
    if op == "doctor":
        return doctor(a.auth)
    if op == "list":
        print(*describe()[a.what], sep="\n")
        return
    if op == "validate":
        for name in describe()["suites"]:
            suite(name)
        print(f"{len(catalog())} tasks and all suites valid")
        return
    if op in ("run", "compare", "resume", "report"):
        if op in ("run", "compare"):
            p = plan(a)
            if a.dry_run:
                print(json.dumps(p, indent=2))
                return
            root = allocate(p)
        else:
            root = RUNS / ident(a.experiment)
        if op != "report":
            execute(root, a.allow_paid, a.vm_test)
        from .publish import report

        print(report(root))
        return
    if op == "evaluate":
        folder, grades = reevaluate(trial(a.run), a.step)
        print(folder, grades[-1]["status"])
        return
    if op == "audit":
        from .audit import audit

        path, result = audit(a.archive, a.run, a.step, a.task_revision, a.transitions)
        print(
            path,
            f"· {len(result['snapshots'])} re-evaluated · {result['differences']} changed"
            f" · {len(result['skipped'])} skipped",
        )
        if a.transitions:
            from collections import Counter

            counts = Counter(r["change"] for t in result["transitions"] for r in t["requirements"])
            print("Incoming criteria", dict(counts))
        return int(bool(result["differences"]) or not result["snapshots"])
    if op == "regression":
        base = read(trial(a.baseline) / "result.json")
        if a.candidate:
            candidate = read(trial(a.candidate) / "result.json")
        else:
            matches = [
                r
                for f in RUNS.glob("*/manifest.json")
                for r in records(f.parent)
                if r["configuration"]["task_sha256"] == base["configuration"]["task_sha256"]
                and r["configuration"]["track"] == base["configuration"]["track"]
                and r["started"] > base["started"]
            ]
            if not matches:
                raise ValueError("No later compatible run. Specify --candidate.")
            candidate = max(matches, key=lambda r: r["started"])
        result = regression(base, candidate)
        write(trial(candidate["id"]) / "evaluation" / ("vs-" + base["id"] + ".json"), result)
        print(json.dumps(result, indent=2))
        return
    from .publish import dispatch_public

    return dispatch_public(a)


def main():
    os.umask(0o077)
    try:
        return dispatch(parser().parse_args())
    except KeyboardInterrupt:
        return 130
    except Exception as e:
        if os.getenv("MB_DEBUG"):
            raise
        print(f"matterbench: {type(e).__name__}: {e}", file=sys.stderr)
        return 2
