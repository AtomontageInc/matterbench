"""A private review room with an offline edition. Never serve a directory or provider log."""

from contextlib import suppress
from functools import lru_cache
import http.server
import json
import mimetypes
import os
from pathlib import Path
import re
import secrets
import shutil
import signal
import threading
import time
from urllib.parse import urlsplit, quote
import webbrowser

from . import maker, workflow, studio
from .design import HERE, SOUNDS, decode, need, one_of
from .director import FAMILIES, PALETTES
from .factory import Factory, Plan, MIN_BAKE, MIN_SOURCE, message
from .sweep import observation
from .library import ident
from .inspection import VIEWS
from .materials import inventory, remeasure

WEB = HERE / "web"
PAGE_SIZE = 48
ARCHIVES = {"prefab": "native/object.zip", "scene": "native/play.zip"}
FILE = re.compile(r"/items/([1-9][0-9]{0,14})/([a-z]+)")
MAX_REQUEST = 12000
WRITE_TOKEN = "X-MatterFactory"


def media(lib, item):
    """Only these files may cross the HTTP boundary."""
    if not item["info"]:
        return {}
    folder = lib.folder(item["id"])
    key = item["info"]["key"]
    need(re.fullmatch("MF[a-f0-9]{12}", key), "Bad asset identifier")
    photo = {"ride": "mounted", "spring": "hold"}.get(item["info"]["mode"], "active")
    names = {
        "drawing": "source/proof.png",
        "back": "source/reverse.png",
        "recipe": "recipe.zip",
        "sound": f"source/Montage/MatterFactory/{key}/MF cue.ogg",
        "mechanism": f"source/Montage/MatterFactory/{key}/MF mechanism.ogg",
        "click": f"source/Montage/MatterFactory/{key}/MF click.ogg",
        "design": "source/design.json",
        "still": "native/desktop/reset.jpg",
        "action": f"native/desktop/{photo}.jpg",
        "portrait": f"native/portrait/{photo}.jpg",
        "landscape": f"native/landscape/{photo}.jpg",
        "movie": "native/clip/motion.mp4",
    }
    if item["status"] == "verified":
        names.update(ARCHIVES)
    if item["status"] == "built" and (item.get("result") or {}).get("prefab_only"):
        names["prefab"] = ARCHIVES["prefab"]
    names.update({k: "inspection/" + leaf for k, leaf in VIEWS.items()})
    if item["info"]["mode"] == "ride":
        names.update(mounted="inspection/mounted.png", turn="inspection/turn.png")
    if item["status"] in ("queued", "working"):
        names = {k: v for k, v in names.items() if not v.startswith("native/")}
    allowed = {}
    for k, name in names.items():
        p = folder / name
        if p.is_file() and p.resolve() == p and 0 < p.stat().st_size <= 64_000_000:
            allowed[k] = p
    return allowed


def compact(p):
    def rank(r):
        return {
            k: r[k]
            for k in ("model", "harness", "effort", "verified", "total", "coverage", "build", "revision")
        }

    best = p["recommendation"]
    return dict(
        revision=p["revision"],
        best=rank(best),
        runtime=p["runtime"],
        guide=p["guide"],
        guideSource=p.get("guide_source", {}).get("branch"),
        observed=best.get("conditions", []),
        excluded=len(p["other_outcomes"]),
        guideCounts=p["guides"][p["guide"]],
        compatible=p["compatible"],
        prop=p["props"].get(best["model"]),
        comparisons=[rank(a) for a in p["candidates"]],
        limits=p["limits"],
        evidence=len(p["evidence"]),
    )


@lru_cache(maxsize=384)
def _inventory(lib, i, signature, summary):
    """Recalculate when either the source or a measured input changes."""
    return inventory(remeasure(lib.read(i), lib.folder(i), json.loads(summary)))


def volume_readings(lib, i, summary):
    root = lib.folder(i)
    files = [
        "source/design.json",
        "native/removed.json",
        "native/interiors.json",
        "native/composition.json",
        "inspection/stock.json",
        "inspection/stock-128.json",
    ]
    signature = []
    for rel in files:
        path = root / rel
        need(path.resolve() == path, "Unexpected measurement path")
        if path.is_file():
            s = path.stat()
            signature.append((rel, s.st_ino, s.st_size, s.st_ctime_ns, s.st_mtime_ns))
    return _inventory(lib, i, tuple(signature), json.dumps(summary, sort_keys=True))


def card(lib, item, offline=False):
    i = item["id"]
    files = media(lib, item)
    clean = {
        k: item[k]
        for k in (
            "id",
            "author",
            "family",
            "edition",
            "status",
            "decision",
            "created",
            "updated",
            "stage",
            "parent",
            "maker",
            "workflow",
        )
    }
    if item["info"]:
        origin = lib.folder(i) / "station.json"
        if origin.is_file() and origin.resolve() == origin and origin.stat().st_size < 4096:
            source = json.loads(origin.read_bytes())
            label = source.get("station")
            if label in ("cabinets", "machines", "miniatures"):
                clean["station"] = label
            change = source.get("change")
            if item.get("parent") and type(change) is str and change:
                clean["revision"] = change[:360]
        clean["info"] = {
            k: item["info"].get(k)
            for k in (
                "name",
                "mode",
                "cue",
                "audio",
                "parts",
                "moving",
                "size_m",
                "operations",
                "story",
                "key",
                "syntax",
                "design_sha256",
                "interaction",
                "pilot",
                "caveat",
            )
        }
    if item["result"]:
        r = item["result"]
        clean["test"] = {
            "native": r["native"],
            "hits": r["rays"],
            "duplicate": r["duplicate"],
            "verified": r["verified"],
            "serverOnly": r.get("prefab_only", False),
            "motion": r.get("motion", {}),
            "timeline": r.get("timeline"),
            "alignment": r.get("alignment"),
            "sorter": r.get("sorter"),
            "sight": r.get("sight"),
            "optical": r.get("optical"),
            "cart": r.get("cart"),
            "cores": r.get("cores"),
            "composition": r.get("composition"),
            "clients": {k: [sum(bool(ok) for ok in v.values()), len(v)] for k, v in r["clients"].items()},
        }
        if r.get("composition"):
            try:
                clean["test"]["inventory"] = volume_readings(lib, i, r["composition"])
            except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError, ArithmeticError):
                clean["test"]["composition"] = None
                clean["test"]["inventoryUnavailable"] = True
        if r.get("walls", {}) and r["walls"].get("tested"):
            from .walls import readings

            try:
                clean["test"]["walls"] = readings(lib.read(i), lib.folder(i), r["walls"])
            except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError, ArithmeticError):
                clean["test"]["wallsUnavailable"] = True
    if "section" in files:
        report = files["section"].parent / "report.json"
        if report.is_file() and report.resolve() == report and report.stat().st_size < 120000:
            data = json.loads(report.read_bytes())
            if data["design_sha256"] == item["info"]["design_sha256"]:
                clean["inspection"] = {
                    k: data[k]
                    for k in (
                        "density",
                        "materials",
                        "interior",
                        "warnings",
                        "total",
                        "changed",
                        "planes_m",
                    )
                }
        stock = observation(report.parent, "stock", item["info"]["design_sha256"])
        if stock:
            clean["stock"] = {
                k: stock[k]
                for k in ("density", "parts", "materials", "unlinked", "thin", "empty", "lowest", "horizon")
            }
        sweep = observation(report.parent, "movement", item["info"]["design_sha256"])
        if sweep:
            clean["sweep"] = {k: sweep[k] for k in ("density", "poses", "contacts", "warnings")}
        fit = report.with_name("rider.json")
        if fit.is_file() and fit.resolve() == fit and fit.stat().st_size < 25000:
            data = json.loads(fit.read_bytes())
            if (
                data.get("schema") == "matterfactory.rider/1"
                and data.get("key") == item["info"]["key"]
                and data.get("design_sha256") == item["info"]["design_sha256"]
            ):
                clean["fit"] = {
                    k: data[k]
                    for k in (
                        "passed",
                        "frames",
                        "hand_error_m",
                        "sole_error_m",
                        "lateral_error_m",
                        "joint_error_m",
                    )
                }
                clean["fit"]["hand_height_mm"] = data.get("hand_height_mm", 27)
                feet = data.get("anchors", {}).get("feet", {})
                if feet.get("id") and all(
                    feet.get(k, {}).get("body", {}).get("id") == feet["id"] for k in ("l", "r")
                ):
                    clean["fit"]["fixed_pads"] = True
                if data.get("clearance"):
                    clean["fit"]["clearance"] = data["clearance"]
        simulation = report.with_name("controls.json")
        if (
            simulation.is_file()
            and simulation.resolve() == simulation
            and simulation.stat().st_size < 12000
        ):
            data = json.loads(simulation.read_bytes())
            if (
                data.get("schema") == "matterfactory.controls/1"
                and data.get("key") == item["info"]["key"]
                and data.get("design_sha256") == item["info"]["design_sha256"]
            ):
                clean["controls"] = {
                    k: data[k]
                    for k in (
                        "passed",
                        "frames",
                        "moved",
                        "sound_requests",
                        "reason",
                        "unavailable",
                        "alignment",
                        "sorter",
                        "sight",
                        "optical",
                        "cart",
                    )
                    if k in data
                }
    clean["media"] = {
        k: quote(file.relative_to(lib.home).as_posix()) if offline else f"/items/{i}/{k}"
        for k, file in files.items()
    }
    if not offline:
        clean["error"] = item["error"]
    return clean


def details(lib, i):
    job = lib.get(i)
    extra = {}
    if job["info"]:
        d = lib.read(i)
        extra["rate"] = d["rate"]
        extra["drives"] = [
            dict(name=p["id"], drive=p["drive"], brushes=len(p["brushes"])) for p in d["parts"]
        ]
    root = lib.folder(i)
    if (root / "workflow.json").is_file() and job["workflow"]:
        extra["flow"] = compact(json.loads((root / "workflow.json").read_text()))
    if (root / "brief.txt").is_file():
        extra["brief"] = (root / "brief.txt").read_text()
    extra["reviews"] = job["reviews"]
    if (root / "creator.json").is_file() and job["status"] != "working":
        session = json.loads((root / "creator.json").read_text())
        extra["creator"] = {k: session.get(k) for k in ("tokens", "elapsed_s", "completed", "tool_counts")}
    return extra


def volume(lib, i):
    """Revalidate the archive before supplying interactive brush data to a browser."""
    d = lib.read(i)
    out = {k: d[k] for k in ("rate", "mode", "parts")}
    if d["mode"] == "ride":
        from .fit import anchors

        out.update(fit=anchors(d), seat=d["seat"])
        if "cart" in d:
            out["cart"] = d["cart"]
    if "alignment" in d:
        from .alignment import rules

        out["alignment"] = rules(d)
    if "sight" in d:
        from .sight import rules

        out["sight"] = rules(d)
    if "sorter" in d:
        from .sorter import rules

        out["sorter"] = rules(d)
    return out


def status(lib, runner=None, *, offline=False, before=None, flow=None):
    rows = lib.listing(PAGE_SIZE + 1, before)
    if offline:
        while rows and len(rows) >= PAGE_SIZE + 1:
            chunk = lib.listing(500, before=rows[-1]["id"])
            rows.extend(chunk)
            if len(chunk) < 500:
                break
    free = shutil.disk_usage(lib.home).free
    reporting = runner.snapshot() if runner else dict(running=False, stage="Gallery")
    counts = {}
    with lib.transaction() as con:
        direction = lib.direction(con) if not offline else None
        for record in con.execute("SELECT status,count(*) AS n FROM jobs GROUP BY status"):
            counts[record["status"]] = record["n"]
        pending = dict(
            con.execute("SELECT author,count(*) FROM jobs WHERE status='queued' GROUP BY author")
        )
        latest = con.execute("""SELECT id FROM jobs WHERE status IN ('ready','built','verified','needs_review','failed')
                                ORDER BY id DESC LIMIT 1""").fetchone()
    if flow is None:
        try:
            flow = compact(workflow.policy())
        except (ValueError, OSError, LookupError, TypeError) as e:
            flow = dict(error=message(e), compatible=False)
    assets = {}
    if offline:
        for r in rows:
            if not r["info"]:
                continue
            fingerprint = r["info"]["design_sha256"]
            if fingerprint not in assets:
                with suppress(ValueError, OSError, LookupError):
                    assets[fingerprint] = volume(lib, r["id"])
    pending_review = lib.to_review()
    return dict(
        state=reporting,
        volumes=assets,
        items=[card(lib, r, offline) for r in (rows if offline else rows[:PAGE_SIZE])],
        offline=offline,
        more=not offline and len(rows) > PAGE_SIZE,
        counts=counts,
        queue=pending,
        backlog=len(pending_review),
        toReview=pending_review,
        editions=lib.editions(),
        latest=latest[0] if latest else 0,
        flow=flow,
        families=list(FAMILIES),
        direction=direction,
        palettes=[list(p[:2]) for p in PALETTES],
        cues=sorted(SOUNDS),
        native=(studio.LAB / "scripts/lab.py").is_file() and bool(shutil.which("docker")),
        roomForBake=free > MIN_BAKE,
        roomForPrefab=free > studio.MIN_PREFAB,
        roomForRecipe=free > MIN_SOURCE,
        freeGB=round(free / 1e9, 2),
    )


def markup(initial, token=None):
    from .stage import stage

    config = (
        json.dumps(dict(initial=initial, token=token, actor=stage()), ensure_ascii=True, allow_nan=False)
        .replace("<", r"\u003c")
        .replace(">", r"\u003e")
        .replace("&", r"\u0026")
    )
    page = (WEB / "index.html").read_text()
    track = (WEB / "ride_view.js").read_text()
    if initial.get("fortYard"):
        track = (WEB / "fort.js").read_text() + "\n" + track
    return (
        page.replace("/* ROOM CSS */", (WEB / "app.css").read_text())
        .replace("/* VOLUME JS */", (WEB / "volume.js").read_text())
        .replace("/* RIDE JS */", (WEB / "ride.js").read_text())
        .replace("/* TRACK JS */", track)
        .replace("/* LAYERS JS */", (WEB / "layers.js").read_text())
        .replace("/* ROOM JS */", (WEB / "app.js").read_text())
        .replace("/* ROOM CONFIG */", "const CONFIG = " + config + ";")
    )


def gallery(lib):
    """Write an immediately viewable file. No credential, private comments or write capability."""
    dest = lib.home / "index.html"
    tmp = lib.home / (".gallery-" + secrets.token_hex(7))
    with tmp.open("x") as f:
        f.write(markup(status(lib, offline=True)))
    os.replace(tmp, dest)
    return dest


@lru_cache(maxsize=1)
def current_flow(slot):
    try:
        return compact(workflow.policy())
    except (ValueError, OSError, LookupError, TypeError) as e:
        return dict(error=message(e), compatible=False)


class Room(http.server.ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False

    def __init__(self, lib, port=0):
        need(type(port) is int and 0 <= port <= 65535, "Invalid review port")
        super().__init__(("127.0.0.1", port), Handler)
        self.lib = lib
        self.secret = secrets.token_urlsafe(32)
        self.address = f"127.0.0.1:{self.server_port}"
        self.origin = "http://" + self.address
        self.operations = threading.Lock()
        self.factory = Factory(lib, self.notify)
        self.last_notice = None

    def notify(self, state):
        if not state["running"] or (not state["job"] and state["completed"]):
            batch = (state["session"], state["completed"])
            if self.last_notice != batch:
                self.last_notice = batch
                try:
                    gallery(self.lib)
                except (ValueError, OSError, LookupError) as e:
                    print("Gallery update failed", message(e), flush=True)

    def state(self, before=None):
        return status(self.lib, self.factory, flow=current_flow(int(time.monotonic() // 15)), before=before)

    def act(self, data):
        """One user action. Paid authority cannot be inferred from queued work or restored after a stop."""
        need(type(data) is dict, "A JSON object is required")
        action = data.get("action")
        defaults = {"action"}
        fields = {
            "stop": set(),
            "start": {
                "author",
                "native",
                "count",
                "authorize",
                "policy",
                "continuous",
                "workers",
                "reviewSlots",
            },
            "review": {"id", "decision", "note", "change", "tuning", "author"},
            "commission": {"brief", "family", "author"},
            "play": {"id"},
            "bake": {"id"},
            "prefab": {"id"},
            "bake-library": {"limit", "players", "keptOnly"},
            "cancel": {"id"},
        }
        one_of(action, set(fields), "action")
        need(set(data) <= defaults | fields[action], "Unexpected action fields")
        f = self.factory
        lib = self.lib
        i = data.get("id")
        child = None
        if action == "stop":
            f.stop()
        elif action == "start":
            author = data.get("author", "workshop")
            one_of(author, {"workshop", "codex"}, "maker")
            native = data.get("native", False)
            continuous = data.get("continuous", False)
            need(type(continuous) is bool, "Invalid run mode")
            count = data.get("count", 1)
            slots = data.get("reviewSlots", 8)
            need(type(slots) is int and 1 <= slots <= 100, "Select a review allowance of 1 to 100 designs")
            budget = 0
            if author == "codex":
                need(
                    data.get("authorize") == "use-hosted-subscription" and not continuous,
                    "Confirm the number of hosted subscription sessions",
                )
                p = workflow.policy()
                workflow.select(p, author)
                need(data.get("policy") == p["revision"], "Refresh and review the new workflow")
                budget = count
                maker.executable()
                need((Path.home() / ".codex/auth.json").is_file(), "Sign in to Codex first")
            else:
                need(not data.get("authorize"), "Unexpected subscription request")
            plan = Plan(
                author=author,
                native=native,
                count=None if continuous else count,
                hosted_sessions=budget,
                policy_id=data.get("policy"),
                workers=data.get("workers", 1),
                review_limit=lib.backlog() + slots,
            ).validate()
            if native:
                studio.preflight()
            f.start(plan)
        elif action == "review":
            child = lib.review(
                ident(i),
                data.get("decision"),
                data.get("note", ""),
                author=data.get("author", "workshop"),
                change=data.get("change", ""),
                tuning=data.get("tuning"),
            )
            f.changed.set()
        elif action == "commission":
            author = data.get("author", "workshop")
            one_of(author, {"workshop", "codex"}, "maker")
            child = lib.enqueue(
                author=author, family=data.get("family", "auto"), brief=data.get("brief", "")
            )
            f.changed.set()
        elif action == "cancel":
            lib.cancel(ident(i))
        elif action == "play":
            item = lib.get(ident(i))
            need(item["status"] == "verified", "Play requires a verified native item")
            studio.preflight()
            f.start(play=i)
        elif action in ("bake", "prefab"):
            need(not f.snapshot()["running"], "Stop the active session before a single bake")
            prefab_only = action == "prefab"
            studio.preflight(prefab_only=prefab_only)
            lib.read(ident(i))
            f.start(Plan.bakes((i,), players=not prefab_only))
        elif action == "bake-library":
            need(not f.snapshot()["running"], "Stop the active session before a batch bake")
            players = data.get("players", False)
            parents = lib.pending_bakes(
                data.get("limit"), players=players, kept_only=data.get("keptOnly", False)
            )
            plan = Plan.bakes(parents, players=players)
            f.preflight(plan.prefab_only)
            f.start(plan)
        if action in ("cancel", "review", "commission"):
            gallery(lib)
        reply = {"ok": True, "queued": child}
        if action in ("cancel", "review"):
            reply["updated"] = card(lib, lib.get(i))
        return reply


class Handler(http.server.BaseHTTPRequestHandler):
    server: Room

    def log_message(self, *args):
        pass

    def setup(self):
        super().setup()
        self.connection.settimeout(12)
        self.nonce = secrets.token_urlsafe(24)

    def valid(self):
        return self.headers.get_all("Host") == [self.server.address] and self.headers.get(
            "Sec-Fetch-Site", ""
        ) in ("", "same-origin", "none")

    def headers_for(self, code, content_type, length, *, download=None, extra=None):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(length))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "private, no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header(
            "Content-Security-Policy",
            f"default-src 'none'; script-src 'nonce-{self.nonce}'; style-src 'nonce-{self.nonce}'; "
            "img-src 'self' data:; media-src 'self'; connect-src 'self'; base-uri 'none'; "
            "frame-ancestors 'none'; form-action 'none'",
        )
        if download:
            self.send_header("Content-Disposition", f'attachment; filename="{download}"')
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()

    def reply(self, obj, code=200):
        body = json.dumps(obj, allow_nan=False).encode()
        self.headers_for(code, "application/json; charset=utf-8", len(body))
        self.wfile.write(body)

    def do_GET(self):
        if not self.valid():
            return self.reply({"error": "Private room"}, 403)
        try:
            path = urlsplit(self.path).path
            if path == "/":
                page = markup(self.server.state(), self.server.secret)
                body = (
                    page.replace("<script>", f'<script nonce="{self.nonce}">')
                    .replace("<style>", f'<style nonce="{self.nonce}">')
                    .encode()
                )
                self.headers_for(200, "text/html; charset=utf-8", len(body))
                return self.wfile.write(body)
            if path == "/status":
                return self.reply(self.server.state())
            more = re.fullmatch(r"/older/([1-9][0-9]{0,14})", path)
            if more:
                return self.reply(self.server.state(int(more[1])))
            detail = re.fullmatch(r"/item/([1-9][0-9]{0,14})", path)
            if detail:
                return self.reply(details(self.server.lib, int(detail[1])))
            geometry = re.fullmatch(r"/volume/([1-9][0-9]{0,14})", path)
            if geometry:
                return self.reply(volume(self.server.lib, int(geometry[1])))
            m = FILE.fullmatch(path)
            if m:
                i = int(m[1])
                target = media(self.server.lib, self.server.lib.get(i)).get(m[2])
                if target:
                    return self.file(target, i, m[2])
            self.reply({"error": "Unavailable"}, 404)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except (OSError, ValueError, LookupError):
            self.reply({"error": "Item unavailable"}, 404)

    def file(self, p, i, kind):
        extra = {"Accept-Ranges": "bytes"}
        total = p.stat().st_size
        lo, hi = 0, total - 1
        code = 200
        span = self.headers.get("Range")
        if span:
            m = re.fullmatch(r"bytes=(\d{0,14})-(\d{0,14})", span)
            if not m or not (m[1] or m[2]):
                return self.reply({"error": "Invalid range"}, 416)
            if m[1]:
                lo = int(m[1])
                if m[2]:
                    hi = min(hi, int(m[2]))
            else:
                lo = max(0, total - int(m[2]))
            if lo > hi:
                return self.headers_for(416, "text/plain", 0, extra={"Content-Range": f"bytes */{total}"})
            extra["Content-Range"] = f"bytes {lo}-{hi}/{total}"
            code = 206
        length = hi - lo + 1
        download = (
            f"MatterFactory-{i:06d}-{kind}{p.suffix}"
            if kind in {"recipe", "prefab", "scene", "design"}
            else None
        )
        mime = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
        self.headers_for(code, mime, length, download=download, extra=extra)
        with p.open("rb") as f:
            f.seek(lo)
            while length:
                part = f.read(min(131072, length))
                if not part:
                    break
                self.wfile.write(part)
                length -= len(part)

    def do_POST(self):
        if not (
            self.path == "/action"
            and self.valid()
            and self.headers.get("Origin") == self.server.origin
            and self.headers.get_content_type() == "application/json"
            and secrets.compare_digest(
                self.headers.get(WRITE_TOKEN, "").encode(), self.server.secret.encode()
            )
        ):
            return self.reply({"error": "This action needs the active review room"}, 403)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            need(
                not self.headers.get("Transfer-Encoding") and 0 < size <= MAX_REQUEST,
                "Unexpected request size",
            )
            data = decode(self.rfile.read(size))
            with self.server.operations:
                reply = self.server.act(data)
            self.reply(reply)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except (ValueError, RuntimeError, OSError, LookupError, TypeError) as e:
            self.reply({"error": message(e)}, 400)
        except Exception as e:
            self.reply({"error": message(e)}, 500)


def serve(lib, port=0, open_browser=False):
    with Room(lib, port) as room:
        print("MatterFactory", room.origin, flush=True)
        print("Keep this window open. Press Control-C to close the review room.", flush=True)
        gallery(lib)
        if open_browser:
            webbrowser.open(room.origin)

        def end(*args):
            raise KeyboardInterrupt

        for signum in (signal.SIGTERM, signal.SIGHUP):
            signal.signal(signum, end)
        try:
            room.serve_forever(poll_interval=0.35)
        except KeyboardInterrupt:
            pass
        finally:
            room.factory.stop()
            room.factory.join()
            with suppress(OSError):
                gallery(lib)
