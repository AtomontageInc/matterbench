"""Operator entry point. Run from a MatterBench checkout with its Python environment."""

import argparse
import json
from pathlib import Path
import shutil
import signal
import sys

from . import studio, workflow
from .design import check, decode, need
from .director import FAMILIES, PALETTES, SOUNDS
from .factory import Factory, Plan, verify_delivery
from .library import Library, DEFAULT


def parser():
    p = argparse.ArgumentParser(
        prog="matterfactory", description="Make private, playable Virtual Matter assets"
    )
    p.add_argument(
        "--home", type=Path, default=DEFAULT, help="Owner-only library (default ~/MatterFactory)"
    )
    sub = p.add_subparsers(dest="action", required=True)
    from . import town

    town.cli(sub)
    serve = sub.add_parser("serve", help="Open the loopback review room")
    serve.add_argument("--port", default=0, type=int)
    serve.add_argument("--open", action="store_true", help="Open the review room in your browser")
    sub.add_parser("gallery", help="Refresh the read-only, offline gallery")
    log = sub.add_parser("log", help="Build a read-only MatterLibrary snapshot in a fresh directory")
    log.add_argument("out", type=Path)
    log.add_argument("--native", type=Path, help="Reviewed native assembly manifest and photographs")
    log.add_argument("--studies", type=Path, help="Reviewed selection of independent builds and media")
    log.add_argument("--credits", type=Path, help="Reviewed public briefs, credits and capture selections")
    log.add_argument(
        "--library",
        action="store_true",
        help="Copy links using library.virtualmatter.ai and the exact edition",
    )
    portable = sub.add_parser("export", help="Save an offline ZIP of unique completed designs")
    portable.add_argument("out", type=Path)
    layout = portable.add_mutually_exclusive_group()
    layout.add_argument(
        "--compact",
        action="store_true",
        help="Save recipes, audio and 3D previews without the native bundles or large captures",
    )
    layout.add_argument(
        "--prefabs",
        action="store_true",
        help="Pack the checked native objects in one Montage folder with a picture index",
    )
    portable.add_argument("--kept-only", action="store_true", help="Select designs with a Keep decision")
    portable.add_argument(
        "--latest-only",
        action="store_true",
        help="Exclude superseded editions, retaining successful branches",
    )
    play = sub.add_parser("playground", help="Save a self-contained HTML file of rides and scored puzzles")
    play.add_argument("out", type=Path)
    play.add_argument(
        "--fort-yard",
        action="store_true",
        help="Drive the two Outpost vehicles through the gatehouse in this offline selection",
    )
    play.add_argument("ids", type=int, nargs="*", help="Choose these specific editions instead")
    choices = sub.add_parser("picks", help="Preview a shortlist from a playground file")
    choices.add_argument("file", type=Path)
    choices.add_argument(
        "--apply",
        action="store_true",
        help="Keep pending designs and protect existing reviews",
    )
    flow = sub.add_parser("workflow", help="Inspect the latest MatterBench evidence and exact pins")
    flow.add_argument("--json", action="store_true")
    status = sub.add_parser("list", help="Show jobs and decisions")
    status.add_argument("--limit", type=int, default=25)
    audit = sub.add_parser(
        "check-library", help="Verify current deliveries and summarise inspection evidence"
    )
    audit.add_argument(
        "--replay", action="store_true", help="Exercise the trusted Lua controllers again without Studio"
    )
    audit.add_argument(
        "--sections",
        action="store_true",
        help="Compare analytic layer profiles and voxel samples at 128 per metre",
    )
    audit.add_argument(
        "--extended",
        action="store_true",
        help="Sample additional motion phases, steering angles and clearance from the floor",
    )
    audit.add_argument(
        "--support",
        action="store_true",
        help="Find moving bodies that lose their nearby path to the floor. Includes intentional releases.",
    )
    run = sub.add_parser("run", help="Run a foreground batch. Default is one model-free recipe")
    group = run.add_mutually_exclusive_group()
    group.add_argument("--count", type=int, default=1, help="Number of workshop attempts")
    group.add_argument("--continuous", action="store_true", help="Stay on until stopped. Pause for reviews")
    group.add_argument(
        "--hosted-sessions", type=int, help="Authorize this many hosted Codex subscription sessions, 1–25"
    )
    run.add_argument("--policy", help="Workflow digest required with --hosted-sessions")
    run.add_argument("--family", choices=list(FAMILIES), help="Commission one particular workshop design")
    run.add_argument("--native", action="store_true", help="Bake, reload and test in the private Studio")
    run.add_argument(
        "--review-limit",
        type=int,
        help="Total unreviewed designs allowed. Default adds 8 to the current queue",
    )
    run.add_argument("--interval", type=float, default=12, help="Minimum seconds between items")
    run.add_argument(
        "--workers", type=int, default=1, help="Up to 3 parallel hosted creators in recipe-only mode"
    )
    q = sub.add_parser("brief", help="Queue a hosted brief. This alone never starts a creator")
    q.add_argument("text")
    imp = sub.add_parser("import", help="Compile a reviewed design.json")
    for command in (run, imp):
        command.add_argument(
            "--indexed-drawings",
            action="store_true",
            help="Save space with a checked 256-colour PNG palette for new diagnostic drawings",
        )
    imp.add_argument("file", type=Path)
    imp.add_argument("--native", action="store_true")
    imp.add_argument("--parent", type=int, help="Link a revised design to its earlier edition")
    batch = sub.add_parser("bake-library", help="Bake current recipes one at a time, kept designs first")
    batch.add_argument("--limit", type=int, default=8, help="Maximum number of recipes to bake (1–1000)")
    batch.add_argument("--kept-only", action="store_true", help="Only recipes marked Keep")
    batch.add_argument("--players", action="store_true", help="Also run the full player checks")
    batch.add_argument("--dry-run", action="store_true", help="Print the selection without starting Studio")
    for action, help_ in (
        ("bake", "Rebuild a recipe as a separate attempt"),
        ("play", "Open a native delivery in an isolated player"),
        ("verify", "Check local delivery hashes and integrity"),
        ("cancel", "Cancel an unstarted request"),
        ("show", "Read an item and its review history"),
        ("review", "Keep, pass or commission a revision"),
    ):
        s = sub.add_parser(action, help=help_)
        s.add_argument("id", type=int)
        if action == "bake":
            s.add_argument(
                "--prefab-only",
                action="store_true",
                help="Native build, reload and second instance without a player",
            )
        if action == "play":
            s.add_argument(
                "--check", action="store_true", help="Replay and test desktop controls headlessly"
            )
        if action == "review":
            s.add_argument("decision", choices=["keep", "pass", "revise", "clear"])
            s.add_argument("--note", default="", help="Private note, never sent to the creator")
            s.add_argument(
                "--change", default="", help="Queue this written direction for a hosted revision"
            )
            s.add_argument("--palette", choices=[p[0] for p in PALETTES])
            s.add_argument("--cue", choices=sorted(SOUNDS))
            s.add_argument("--rate", type=float)
    return p


def report(state):
    job = state["job"]
    if state["running"]:
        label = f"#{job:06d}" if job else "Factory"
        print(label, state["stage"], state["error"], flush=True)


def print_workflow(as_json):
    current = workflow.policy()
    if as_json:
        print(json.dumps(current, indent=2))
        return
    top = current["recommendation"]
    print(
        f"{top['model']} · {top['harness']} · {top['effort']} · {top['verified']}/{top['total']} verified checks"
    )
    print(f"Benchmark server {top['build']} at {top['revision']}")
    run = current["runtime"]
    print(f"Installed target {run['branch']} · {run['server']} · WASM {run['client']} at {run['revision']}")
    print(f"Guide {current['guide']} · {current['limits']}")
    print("Workflow digest", current["revision"])
    if not current["compatible"]:
        print("Hosted dispatch is blocked pending review.")


def main(argv=None):
    a = parser().parse_args(argv)
    try:
        if a.action == "town":
            from . import town

            print(json.dumps(town.run(a), ensure_ascii=False, indent=2))
            return 0
        if a.action == "workflow":
            print_workflow(a.json)
            return 0
        lib = Library(a.home)
        if a.action == "log":
            from .log_site import build_log

            print(
                json.dumps(
                    build_log(
                        lib, a.out, credits=a.credits, library=a.library, studies=a.studies, native=a.native
                    ),
                    indent=2,
                )
            )
            return 0
        if a.action == "check-library":
            from .audit import current

            result = current(
                lib, replay=a.replay, sections=a.sections, extended=a.extended, support=a.support
            )
            print(json.dumps(result, indent=2))
            return int(bool(result["issues"]))
        if a.action == "playground":
            from .playground import playground

            print(json.dumps(playground(lib, a.out, a.ids, fort_yard=a.fort_yard), indent=2))
            return 0
        if a.action == "picks":
            from .playground import picks

            print(json.dumps(picks(lib, a.file, apply=a.apply), indent=2))
            return 0
        if a.action == "export":
            from .collection import export

            print(
                json.dumps(
                    export(
                        lib,
                        a.out,
                        kept_only=a.kept_only,
                        latest_only=a.latest_only,
                        compact=a.compact,
                        prefabs=a.prefabs,
                    ),
                    indent=2,
                )
            )
            return 0
        if a.action == "serve":
            from .room import serve

            serve(lib, a.port, a.open)
            return 0
        if a.action == "list":
            print(lib.home, round(shutil.disk_usage(lib.home).free / 1e9, 2), "GB free")
            for r in lib.listing(a.limit):
                print(
                    f"#{r['id']:06d}",
                    r["status"],
                    r["decision"] or "·",
                    r["author"],
                    (r["info"] or {}).get("name", r["family"]),
                )
            return 0
        if a.action == "show":
            print(json.dumps(lib.get(a.id), indent=2))
            return 0
        if a.action == "verify":
            lib.read(a.id)
            print(json.dumps(verify_delivery(lib.folder(a.id)), indent=2))
            return 0
        runner = Factory(lib, report)
        if a.action == "play":
            runner.play(a.id, visible=not a.check)
            return 0
        from .room import gallery

        if a.action == "gallery":
            print(gallery(lib))
            return 0
        if a.action == "brief":
            print(
                "Queued for a future explicitly authorized session",
                lib.enqueue(author="codex", brief=a.text),
            )
        if a.action == "cancel":
            lib.cancel(a.id)
        if a.action == "review":
            change = {k: getattr(a, k) for k in ("rate", "cue", "palette") if getattr(a, k) is not None}
            child = lib.review(
                a.id,
                a.decision,
                a.note,
                author="codex" if a.change else "workshop",
                change=a.change,
                tuning=change,
            )
            if child:
                print("Queued new edition", child)
        plan = None
        if a.action == "bake":
            plan = Plan.bakes((a.id,), players=not a.prefab_only)
        if a.action == "bake-library":
            selected = lib.pending_bakes(a.limit, kept_only=a.kept_only, players=a.players)
            if a.dry_run or not selected:
                print(
                    json.dumps(
                        dict(
                            recipes=selected,
                            players=a.players,
                            count=len(selected),
                            free_bytes=shutil.disk_usage(lib.home).free,
                            required_bytes=studio.MIN_BAKE if a.players else studio.MIN_PREFAB,
                            model_sessions=0,
                        ),
                        indent=2,
                    )
                )
                return 0
            plan = Plan.bakes(selected, players=a.players)
        if a.action == "import":
            need(a.file.is_file() and a.file.stat().st_size <= 500_000, "Expected a bounded JSON recipe")
            raw = a.file.read_bytes()
            # Exported design.json is formatted and may be larger than its canonical data.
            d = check(decode(raw, limit=500_000))
            plan = Plan(
                author="import",
                native=a.native,
                indexed=a.indexed_drawings,
                only=lib.enqueue(author="import", design=d, parent=a.parent),
            )
        if a.action == "run":
            hosted = a.hosted_sessions is not None
            need(
                not a.family or (not hosted and not a.continuous and a.count == 1),
                "--family takes one workshop attempt",
            )
            count = a.hosted_sessions if hosted else (None if a.continuous else a.count)
            plan = Plan(
                author="codex" if hosted else "workshop",
                count=count,
                native=a.native,
                hosted_sessions=a.hosted_sessions or 0,
                policy_id=a.policy,
                indexed=a.indexed_drawings,
                workers=a.workers,
                review_limit=lib.backlog() + 8 if a.review_limit is None else a.review_limit,
                interval=a.interval,
            ).validate()
            if a.family:
                plan = Plan(only=lib.enqueue(family=a.family), native=a.native, indexed=a.indexed_drawings)
        code = 0
        if plan:

            def stop(*_):
                runner.stop()

            signal.signal(signal.SIGINT, stop)
            signal.signal(signal.SIGTERM, stop)

            def progress(state):
                report(state)
                if state["running"] and not state["job"] and state["completed"]:
                    gallery(lib)

            runner.notify = progress
            jobs = runner.run(plan)
            for item in jobs:
                print(lib.folder(item["id"]), item["status"])
            if any(j["status"] not in ("ready", "built", "verified") for j in jobs):
                code = 1
            if len(jobs) < (plan.count or 0):
                print("Remaining attempts did not start.", runner.snapshot()["stage"])
                code = 1
        print(gallery(lib))
        return code
    except (ValueError, RuntimeError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
