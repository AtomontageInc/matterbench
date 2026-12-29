"""Foreground production and playback. No background service, recurring jobs or local model."""

from contextlib import contextmanager
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
import json
from pathlib import Path
import shutil
import threading
import time
import traceback
import uuid

from . import controls, maker, rider, studio, workflow
from .compiler import compile_bundle, pack
from .design import HERE, check, digest, encode, need, one_of
from .director import FAMILIES, fingerprint, tune, workshop
from .library import AUTHORS, ident, now
from .inspection import inspect

REVIEW_LIMIT = 8
MIN_SOURCE = 650_000_000
MIN_BAKE = studio.MIN_BAKE


@dataclass(frozen=True)
class Plan:
    author: str = "workshop"
    native: bool = False
    count: int | None = 1
    hosted_sessions: int = 0
    only: int | None = None
    review_limit: int = REVIEW_LIMIT
    interval: float = 12
    policy_id: str | None = None
    workers: int = 1
    prefab_only: bool = False
    parents: tuple[int, ...] = ()
    indexed: bool = False

    def validate(self):
        one_of(self.author, AUTHORS, "maker")
        need(type(self.indexed) is bool, "Invalid colour indexing switch")
        need(type(self.native) is bool, "Invalid bake switch")
        need(
            type(self.prefab_only) is bool and (not self.prefab_only or self.native),
            "A prefab-only job needs a native bake",
        )
        need(
            self.count is None or (type(self.count) is int and 1 <= self.count <= 1000),
            "Invalid batch size",
        )
        need(
            type(self.hosted_sessions) is int and 0 <= self.hosted_sessions <= 25,
            "Choose up to 25 hosted sessions",
        )
        need(type(self.review_limit) is int and 1 <= self.review_limit <= 1_000_000, "Bad review limit")
        need(type(self.workers) is int and 1 <= self.workers <= 3, "Use one to three creators")
        if self.workers > 1:
            need(
                self.author == "codex" and not self.native and self.count and self.workers <= self.count,
                "Parallel creators require a budgeted hosted batch with Studio disabled",
            )
        need(type(self.interval) in (float, int) and 0 <= self.interval <= 86400, "Bad interval")
        if self.only is not None:
            ident(self.only)
            need(self.count == 1, "Single item expected")
        if self.author == "codex":
            need(
                self.count and self.count == self.hosted_sessions,
                "Set an explicit, finite subscription session budget",
            )
            need(
                type(self.policy_id) is str and len(self.policy_id) == 64,
                "Review the current hosted recommendation",
            )
        else:
            need(self.hosted_sessions == 0, "A workshop run cannot use a subscription")
        need(type(self.parents) is tuple, "Invalid list of recipes")
        if self.parents:
            need(
                self.author == "rebake" and self.only is None and self.count == len(self.parents),
                "Only a finite native bake may use a list of recipes",
            )
            need(len({ident(i) for i in self.parents}) == self.count, "Duplicate recipe")
        if self.author in ("import", "rebake"):
            need(self.only or self.parents, "Choose an individual item")
            if self.author == "rebake":
                need(self.native, "A rebake needs Studio")
        return self

    @classmethod
    def bakes(cls, parents, *, players=False):
        need(bool(parents), "No matching recipes need a bake")
        need(type(players) is bool, "Invalid player switch")
        return cls(
            author="rebake",
            native=True,
            prefab_only=not players,
            parents=tuple(parents),
            count=len(parents),
            interval=0,
        ).validate()


def save(path, data):
    with path.open("x") as f:
        json.dump(data, f, indent=2, ensure_ascii=False, allow_nan=False)


def event(folder, stage, **extra):
    with (folder / "events.jsonl").open("a") as f:
        f.write(encode(dict(time=now(), stage=stage, **extra)) + "\n")


def delivery_paths(folder):
    for name in ("recipe.zip", "native/object.zip", "native/play.zip", "native/clip/motion.mp4"):
        path = folder / name
        if path.is_file():
            yield name, path


def integrity(folder):
    return {name: digest(path.read_bytes()) for name, path in delivery_paths(folder)}


def verify_delivery(folder):
    sums = json.loads((folder / "checksums.json").read_text())
    need(sums and sums == integrity(folder), "Delivery files differ from recorded checksums")
    return sums


class Factory:
    def __init__(self, library, notify=None):
        self.library = library
        self.notify = notify
        self.lock = threading.RLock()
        self.compiler_lock = threading.Lock()
        self.stopping = threading.Event()
        self.changed = threading.Event()
        self.thread = None
        self.state = dict(
            running=False,
            stage="Off",
            job=None,
            completed=0,
            failed=0,
            available=0,
            session=None,
            author=None,
            native=False,
            playing=False,
            error="",
        )

    def snapshot(self):
        with self.lock:
            return dict(self.state, stopping=self.state["running"] and self.stopping.is_set())

    def report(self, **changes):
        with self.lock:
            self.state.update(changes)
        if self.notify:
            self.notify(self.snapshot())

    def stop(self):
        self.stopping.set()
        self.changed.set()

    def join(self):
        if self.thread:
            self.thread.join()

    @contextmanager
    def ownership(self, author, native, budget, play=None):
        with self.library.exclusive():
            self.library.recover()
            self.stopping.clear()
            self.changed.clear()
            self.report(
                running=True,
                stage="Opening player" if play else "Checking configuration",
                job=play,
                completed=0,
                failed=0,
                available=budget,
                session=uuid.uuid4().hex,
                author=author,
                native=native,
                playing=bool(play),
                error="",
            )
            try:
                yield
            except (Exception, KeyboardInterrupt) as e:
                self.report(stage="Stopped", error=message(e))
                raise
            finally:
                self.report(running=False, job=None, playing=False, available=0)

    def start(self, plan=None, *, play=None):
        """Start on a user gesture and report immediate lock or configuration errors."""
        if play is not None:
            ident(play)
        else:
            plan.validate()
        started = threading.Event()
        errors = []

        def work():
            try:
                if play is not None:
                    self.play(play, on_start=started.set)
                else:
                    self.run(plan, on_start=started.set)
            except Exception as e:
                errors.append(e)
            finally:
                started.set()

        with self.lock:
            need(
                not self.state["running"] and not (self.thread and self.thread.is_alive()),
                "A session is active",
            )
            self.thread = threading.Thread(target=work, daemon=False, name="MatterFactory")
            self.thread.start()
        need(started.wait(16), "No startup signal from the factory")
        if errors:
            raise errors[0]

    def play(self, i, *, visible=True, on_start=None):
        """Open an existing archive, never execute a user-supplied script or model."""
        job = self.library.get(i)
        need(job["result"] and job["result"]["verified"], "Select a verified native item")
        dest = self.library.folder(i)
        d = self.library.read(i)
        verify_delivery(dest)
        with self.ownership("replay", True, 0, play=i):
            if on_start:
                on_start()
            out = dest / "replays" / self.state["session"]
            self.report(stage="Opening a private Virtual Matter player")
            result = studio.replay(
                d,
                dest / "source",
                dest / "native",
                out,
                receipt=job["info"],
                visible=visible,
                stop=self.stopping,
            )
            if not visible:
                need(result and all(result.values()), "Replay checks failed")
            self.report(stage="Player closed" if visible else "Replay passed")
            return result

    def run(self, plan, on_start=None):
        plan.validate()
        completed = []
        with self.ownership(plan.author, plan.native, plan.hosted_sessions):
            if on_start:
                on_start()
            if plan.workers > 1:
                return self.parallel(plan)
            consecutive = 0
            while not self.stopping.is_set():
                if plan.count is not None and len(completed) >= plan.count:
                    self.report(stage="Batch complete")
                    break
                if plan.only is None and not plan.parents and self.library.backlog() >= plan.review_limit:
                    self.report(stage="Waiting for reviews", job=None)
                    # Explicit finite runs return unused quota rather than resuming it later.
                    if plan.count is not None:
                        break
                    self.changed.wait(4)
                    self.changed.clear()
                    continue
                need(shutil.disk_usage(self.library.home).free > MIN_SOURCE, "Stopped for low disk space")
                profile = workflow.policy()
                choice = workflow.select(profile, plan.author)
                if plan.author == "codex":
                    need(
                        plan.policy_id == profile["revision"],
                        "The workflow has changed. Review it before spending quota.",
                    )
                    need(self.state["available"] > 0, "No hosted sessions remaining")
                only = plan.only
                if plan.parents:
                    parent = plan.parents[len(completed)]
                    self.library.read(parent)
                    self.preflight(plan.prefab_only)
                    if self.stopping.is_set():
                        break
                    only = self.library.enqueue(author="rebake", parent=parent)
                req = self.library.claim(plan.author, only=only)
                if not req:
                    break
                if plan.author == "codex":
                    self.report(available=self.state["available"] - 1)
                job = self.produce(req, profile, choice, plan)
                completed.append(job)
                failed = job["status"] in ("failed", "interrupted", "needs_review")
                consecutive = consecutive + 1 if failed else 0
                self.report(
                    job=None,
                    completed=len(completed),
                    failed=self.state["failed"] + int(failed),
                    stage=job["stage"],
                    error=job["error"],
                )
                if failed and (
                    plan.author == "codex"
                    or plan.parents
                    or consecutive >= 2
                    or (plan.native and job["result"] is None)
                ):
                    self.report(stage="Paused after an unsuccessful attempt")
                    break
                if plan.count is None or len(completed) < plan.count:
                    self.stopping.wait(plan.interval)
            if self.stopping.is_set():
                self.report(stage="Stopped")
            return completed

    def parallel(self, plan):
        """One session budget. Reserve review slots before each wave of isolated creators."""
        completed = []
        with ThreadPoolExecutor(max_workers=plan.workers, thread_name_prefix="creator") as pool:
            while len(completed) < plan.count and not self.stopping.is_set():
                capacity = plan.review_limit - self.library.backlog()
                count = min(plan.workers, capacity, plan.count - len(completed))
                if count < 1:
                    self.report(stage="Waiting for reviews", job=None)
                    return completed
                need(
                    shutil.disk_usage(self.library.home).free > MIN_SOURCE + count * 120_000_000,
                    "Too little space for parallel workspaces. Use one creator.",
                )
                active = []
                for _ in range(count):
                    if self.stopping.is_set():
                        break
                    profile = workflow.policy()
                    choice = workflow.select(profile, plan.author)
                    need(
                        self.state["available"] > 0 and profile["revision"] == plan.policy_id,
                        "The workflow or subscription limit changed. Review before resuming.",
                    )
                    req = self.library.claim(plan.author)
                    self.report(available=self.state["available"] - 1)
                    active.append(pool.submit(self.produce, req, profile, choice, plan))
                for future in as_completed(active):
                    job = future.result()
                    completed.append(job)
                    self.report(
                        job=None,
                        completed=len(completed),
                        failed=sum(j["status"] != "ready" for j in completed),
                        stage=job["stage"],
                        error=job["error"] or self.state["error"],
                    )
                if any(j["status"] != "ready" for j in completed):
                    self.report(stage="Paused after an unsuccessful attempt")
                    return completed
                if len(completed) < plan.count:
                    self.stopping.wait(plan.interval)
        self.report(stage="Stopped" if self.stopping.is_set() else "Batch complete")
        return completed

    def preflight(self, prefab_only):
        need(
            shutil.disk_usage(self.library.home).free > (studio.MIN_PREFAB if prefab_only else MIN_BAKE),
            "Low space for Studio. Start a recipe-only batch.",
        )
        if prefab_only:
            studio.preflight(prefab_only=True)
        else:
            studio.preflight()

    def produce(self, req, profile, choice, plan):
        i = req["id"]
        lib = self.library
        dest = lib.folder(i)
        start = time.monotonic()

        def progress(stage):
            event(dest, stage)
            lib.update(i, stage=stage)
            self.report(stage=stage, job=i, error="")

        info = result = None
        error = ""
        status, stage = "failed", "Failed"
        try:
            dest.mkdir(mode=0o700)
            save(dest / "workflow.json", profile)
            save(
                dest / "request.json",
                dict(req, drawing_encoding="bounded-palette-v1") if plan.indexed else req,
            )
            save(dest / "maker.json", choice)
            lib.update(i, maker=choice, workflow=profile["revision"])
            progress("Writing the brief")
            prompt = maker.directions(req["brief"], profile, req["change"])
            (dest / "brief.txt").write_text(prompt)
            for leaf in ("Director.md", "Contract.md", "Requirements.md"):
                shutil.copyfile(HERE / "briefs" / leaf, dest / leaf)
            need(not self.stopping.is_set(), "Stopped before design")
            if plan.native and not plan.parents:
                self.preflight(plan.prefab_only)
            d = self.design(req, prompt, profile, choice, dest, plan, progress)
            with self.compiler_lock:
                fp = fingerprint(d)
                previous = lib.duplicate(fp)
                if previous and req["author"] in ("workshop", "codex") and not req["parent"]:
                    save(dest / "repeat.json", d)
                    raise ValueError(f"Repeated design from #{previous}. Retained for inspection.")
                progress("Drawing and compiling Lua")
                opts = {"indexed": True} if plan.indexed else {}
                info = compile_bundle(d, dest / "source", **opts)
                pack(dest / "source", d, dest / "recipe.zip")
                lib.update(i, info=info, fingerprint=fp)
                progress("Checking moving parts and cross-sections")
                inspect(d, dest / "inspection", **opts)
                if (dest / "inspection").is_dir():
                    progress("Exercising Lua controls")
                    observed = controls.record(d, dest, info["key"])
                    need(
                        observed.get("passed") is not False,
                        "Check the Lua controls. " + observed.get("reason", ""),
                    )
                    if d["mode"] == "ride":
                        progress("Checking steering and foot contact")
                        rider.record(d, dest / "inspection", **opts)
            status, stage = "ready", "Recipe ready"
            if plan.native:
                if self.stopping.is_set():
                    stage = "Recipe ready, stopped before Studio"
                else:
                    status, stage = "needs_review", "Bake needs review"
                    bake = studio.prefab if plan.prefab_only else studio.bake
                    result = bake(d, dest / "source", dest / "native", progress=progress)
                    info["links_sha256"] = digest((dest / "native/links.json").read_bytes())
                    lib.update(i, info=info)
                    if plan.prefab_only:
                        need(
                            result.get("prefab_only")
                            and not result["verified"]
                            and not result["clients"]
                            and not result["failures"]
                            and result["native"] == len(d["parts"])
                            and result["mesh"] == 0
                            and result["duplicate"]
                            and set(result["motion"]) == {p["id"] for p in d["parts"]},
                            "Incomplete prefab measurements",
                        )
                        status, stage = "built", "Prefab checked on server"
                    elif result["verified"]:
                        status, stage = "verified", "Native checks passed"
                    else:
                        error = "Some guest checks are incomplete. See the retained measurements."
            save(dest / "checksums.json", integrity(dest))
        except (Exception, KeyboardInterrupt) as exc:
            error = message(exc)
            if self.stopping.is_set() or isinstance(exc, KeyboardInterrupt):
                self.stopping.set()
                status, stage = "interrupted", "Interrupted"
            elif info and (dest / "recipe.zip").is_file():
                status, stage = "needs_review", "Bake needs review"
            else:
                status, stage = "failed", "Failed"
            if dest.is_dir():
                (dest / "error.log").write_text(traceback.format_exc()[-12000:])
        finally:
            if dest.is_dir():
                event(dest, stage, elapsed_s=round(time.monotonic() - start, 3), status=status)
            lib.update(i, status=status, stage=stage, result=result, error=error)
        return lib.get(i)

    def design(self, req, prompt, profile, choice, dest, plan, progress):
        author = req["author"]
        prior = self.library.read(req["parent"]) if req["parent"] else None
        if author == "codex":
            progress("Creating with the hosted subscription")
            return maker.create(
                prompt,
                profile,
                choice,
                dest,
                authorized=plan.hosted_sessions > 0,
                stop=self.stopping,
                prior=prior,
            )
        if author == "import":
            return check(req["design"])
        if author == "rebake":
            return prior
        progress("Shaping the workshop edition")
        if prior and req["tuning"]:
            return tune(prior, req["tuning"])
        need(req["family"] in FAMILIES, "Unknown plan")
        return tune(workshop(req["family"], req["edition"]), req["tuning"])


def message(exc):
    return (str(exc) or type(exc).__name__).replace(str(Path.home()), "~")[:440]
