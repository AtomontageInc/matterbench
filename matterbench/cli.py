"""Small command-line surface. All external writes are opt-in."""

import argparse
import json
import os
import runpy
import shutil
import sys
from pathlib import Path
from . import VERSION
from .virtual_matter import REVISIONS
from .adapters import TRACKS, WORKFLOWS, IMAGE, SYNTAX_IMAGE, vm_environment
from .budget import Halt
from .core import RUNS, catalog, command, ident, provenance, read, suite, trial, write
from .plan import allocate, plan
from .providers import KEYS
from .runner import execute, records, reevaluate, regression


def parser():
    return _parser(archived=False)


def historical_parser():
    """Interpret old allocation manifests for archive audits only. No CLI switch enables this."""
    return _parser(archived=True)


def _parser(*, archived):
    p = argparse.ArgumentParser(prog="matterbench")
    p.add_argument("--version", action="version", version=VERSION)
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("doctor").add_argument("--auth", action="store_true")
    sub.add_parser("list").add_argument(
        "what", choices=["tasks", "suites", "environments", "models", "workflows", "platforms"]
    )
    sub.add_parser("validate").add_argument(
        "--catalog-only",
        action="store_true",
        help="Check tasks and suites in an isolated worker without published trial data",
    )
    for mode, help_text in (
        ("model-trials", "Verify saved model attempts offline without starting inference"),
        ("hinge", "Verify the native ring, motion and touch controls offline"),
        ("iterations", "Compare the available native voxel tools across Virtual Matter releases"),
        ("comparisons", "Verify the inspected Virtual Matter builds and matched settings"),
    ):
        q = sub.add_parser(mode, help=help_text)
        q.add_argument("--data", type=Path, default=Path("website/bench/data"))
        q.add_argument("--media", action="store_true", help="Verify full-size media as well")
    for mode in ("run", "compare"):
        q = sub.add_parser(mode)
        pick = q.add_mutually_exclusive_group(required=True)
        pick.add_argument("--task")
        pick.add_argument("--suite")
        q.add_argument(
            "--environment",
            "--environments",
            default=("threejs" if mode == "run" else "virtualmatter,threejs")
            if archived
            else "virtualmatter",
            choices=None if archived else ("virtualmatter",),
        )
        q.add_argument("--model", "--models", default="fixture")
        q.add_argument("--models-file", default="models.json")
        q.add_argument("--workflow", "--workflows", default="direct")
        if not archived:
            q.add_argument(
                "--iteration",
                type=int,
                default=80,
                choices=(79, 80),
                help="Require this Virtual Matter release and the pinned server revision",
            )
        q.add_argument(
            "--track",
            choices=TRACKS if archived else ("practical",),
            default="controlled" if archived else "practical",
        )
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
        if not archived:
            q.add_argument(
                "--local-device",
                choices=("cpu", "metal"),
                help="Run pinned llama.cpp models on CPU (default) or Apple Metal (MTL0).",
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
    q = sub.add_parser("site", help="Export a verified, native-only site into a new directory")
    q.add_argument("--out", type=Path, default=Path("site"))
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
        "environments": ["virtualmatter"],
        "platforms": [
            f"Virtual Matter {number} · release/iteration{number:03} · {revision}"
            for number, revision in REVISIONS.items()
        ],
        "models": list(read("models.json")),
        "workflows": [w for w in WORKFLOWS if w in ("direct", "repair", "visual")],
    }


def doctor(auth=False):
    from playwright.sync_api import sync_playwright
    from .offline import weight_status

    result = provenance()
    result.pop("three", None)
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
    result["docker_syntax_worker"] = bool(
        command(["docker", "image", "inspect", "--format", "{{.Id}}", SYNTAX_IMAGE])
    )
    result["llama_completion"] = bool(shutil.which("llama-completion"))
    result["local_weights"] = weight_status()
    result["luac"] = bool(shutil.which("luac"))
    result["platforms"] = describe()["platforms"]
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
    if op == "model-trials":
        from .model_trials import verify

        verify(a.data, media=a.media)
        return
    if op == "hinge":
        from .hinge import verify

        verify(a.data, media=a.media)
        return
    if op in ("comparisons", "iterations"):
        from . import virtual_matter as vm

        if op == "comparisons":
            vm.verify(a.data, media=a.media)
        else:
            tools = read(a.data / "iterations.json")
            vm.validate_iterations(tools)
            left, right = tools["iterations"]
            a_calls, b_calls = (set(d["functions"]) for d in (left, right))
            print(
                json.dumps(
                    {
                        "platform": vm.NAME,
                        "branches": [left["branch"], right["branch"]],
                        "shared": sorted(a_calls & b_calls),
                        "added": sorted(b_calls - a_calls),
                        "removed": sorted(a_calls - b_calls),
                    },
                    indent=2,
                )
            )
        return
    if op == "site":
        preview = runpy.run_path(str(Path(__file__).resolve().parents[1] / "website/preview.py"))
        pages = preview["build_current"]()
        preview["export"](a.out, pages)
        print(f"{json.loads(pages['release.json'])['release']} · {a.out}")
        return
    if op == "list":
        print(*describe()[a.what], sep="\n")
        return
    if op == "validate":
        for name in describe()["suites"]:
            suite(name)
        if a.catalog_only:
            print(f"{len(catalog())} tasks and all suites valid. No publication evidence checked.")
            return
        from . import virtual_matter, hinge, model_trials

        virtual_matter.verify()
        model_trials.verify()
        hinge.validate_study(hinge.DEFAULT, read(hinge.DEFAULT / "study.json"))
        print(f"{len(catalog())} tasks, all suites and native evidence valid")
        return
    if op in ("run", "compare", "resume", "report"):
        if op in ("run", "compare"):
            if a.environment != "virtualmatter" or not hasattr(a, "iteration"):
                raise ValueError("Current runs require a pinned Virtual Matter iteration")
            p = plan(a)
            if a.dry_run:
                print(json.dumps(p, indent=2))
                return
            root = allocate(p)
        else:
            root = RUNS / ident(a.experiment)
        if op != "report":
            for job in read(root / "manifest.json")["jobs"]:
                v = job.get("iteration")
                if (
                    job["environment"] != "virtualmatter"
                    or v not in REVISIONS
                    or job.get("engine_revision") != REVISIONS[v]
                ):
                    raise ValueError("Cannot resume outside the selected native Virtual Matter build")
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
