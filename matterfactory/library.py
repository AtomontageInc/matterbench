"""A single private library. Store the queue, review history and immutable attempt IDs."""

from contextlib import contextmanager, closing
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sqlite3

from .design import check, decode, digest, encode, need, one_of, text
from .director import choose_family, commission, validate_tuning, FAMILIES

DEFAULT = Path.home() / "MatterFactory"
AVAILABLE = ("ready", "built", "verified", "needs_review")
AUTHORS = ("workshop", "codex", "import", "rebake")


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def ident(value):
    need(type(value) is int and 0 < value < 2**53, "Expected a positive item number")
    return value


def line(value, n, what):
    need(type(value) is str and len(value) <= n, "Invalid " + what)
    return text(" ".join(value.split()), n, what) if value.strip() else ""


def request(author="workshop", family="auto", brief="", parent=None, change="", tuning=None, design=None):
    """One explicit author per item. An import can provide data only."""
    one_of(author, AUTHORS, "maker")
    one_of(family, {"auto", *FAMILIES}, "collection")
    brief = line(brief, 1600, "brief")
    change = line(change, 1000, "change request")
    options = validate_tuning({} if tuning is None else tuning)
    if parent is not None:
        ident(parent)
    need(not change or (parent and author == "codex"), "Only a hosted revision uses written changes")
    need(not brief or (author == "codex" and not parent), "Written briefs need a fresh hosted commission")
    need(not options or author == "workshop", "Only workshop editions take structured changes")
    need((design is not None) == (author == "import"), "Only imports take a design")
    if author == "import":
        check(design)
    if author == "rebake":
        need(parent, "Select an existing recipe to bake")
    if parent and author == "codex":
        need(change, "Give the creator a change to make")
    return dict(
        author=author,
        family=family,
        brief=brief,
        parent=parent,
        change=change,
        tuning=options,
        design=design,
    )


@contextmanager
def singleton(file):
    """A kernel lock survives a second process trying to start and vanishes on a crash."""
    import fcntl

    with file.open("a+b") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as e:
            raise RuntimeError("Another factory session is running") from e
        yield


class Library:
    def __init__(self, home=DEFAULT):
        self.home = Path(home).expanduser().absolute()
        need(not self.home.is_symlink(), "Choose a private library directory")
        self.home.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.home = self.home.resolve()
        need(
            self.home.stat().st_uid == os.getuid() and self.home.stat().st_mode & 0o077 == 0,
            "Use an owner-only folder for the private library (mode 700)",
        )
        self.items = self.home / "items"
        self.items.mkdir(mode=0o700, exist_ok=True)
        self.db = self.home / "factory.sqlite3"
        need(not self.db.is_symlink() and not self.items.is_symlink(), "Invalid library link")
        with self.transaction() as con:
            con.executescript("""
            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT, created TEXT NOT NULL, updated TEXT NOT NULL,
                status TEXT NOT NULL, stage TEXT NOT NULL, author TEXT NOT NULL, family TEXT NOT NULL,
                parent INTEGER REFERENCES jobs(id), request TEXT NOT NULL, edition INTEGER,
                decision TEXT NOT NULL DEFAULT '', error TEXT NOT NULL DEFAULT '',
                info TEXT, result TEXT, maker TEXT, fingerprint TEXT, workflow TEXT
            );
            CREATE TABLE IF NOT EXISTS decisions (
                id INTEGER PRIMARY KEY, job INTEGER NOT NULL REFERENCES jobs(id),
                decided TEXT NOT NULL, decision TEXT NOT NULL, note TEXT NOT NULL, child INTEGER
            );
            CREATE INDEX IF NOT EXISTS pending ON jobs(status,author,id);
            CREATE INDEX IF NOT EXISTS produced ON jobs(fingerprint);
            """)

    @contextmanager
    def transaction(self, write=False):
        with closing(sqlite3.connect(self.db, timeout=12)) as con:
            con.row_factory = sqlite3.Row
            con.execute("PRAGMA foreign_keys=ON")
            with con:
                if write:
                    con.execute("BEGIN IMMEDIATE")
                yield con

    def exclusive(self):
        return singleton(self.home / ".production.lock")

    def folder(self, i):
        p = self.items / f"{ident(i):06d}"
        need(not p.is_symlink(), "Bad item path")
        return p

    def recover(self):
        """Called only by the holder of the production lock. Never retry quota on startup."""
        with self.transaction(True) as con:
            con.execute(
                """UPDATE jobs SET status='interrupted', stage='Interrupted', updated=?,
                              error='Previous session ended during this attempt. Review before retrying.'
                              WHERE status='working'""",
                (now(),),
            )

    def insert(self, con, req):
        req = request(**req)
        if req["parent"]:
            row = con.execute("SELECT family,info FROM jobs WHERE id=?", (req["parent"],)).fetchone()
            need(row and row["info"], "Select a finished recipe")
            req["family"] = row["family"] if row["family"] in FAMILIES else "auto"
            if req["author"] == "workshop" and not req["tuning"]:
                need(row["family"] in FAMILIES, "Specify a change for this design")
        stamp = now()
        return con.execute(
            """INSERT INTO jobs(created,updated,status,stage,author,family,parent,request)
                            VALUES(?,?,'queued','Queued',?,?,?,?)""",
            (stamp, stamp, req["author"], req["family"], req["parent"], encode(req)),
        ).lastrowid

    def enqueue(self, **kwargs):
        with self.transaction(True) as con:
            return self.insert(con, kwargs)

    def cancel(self, i):
        with self.transaction(True) as con:
            count = con.execute(
                "UPDATE jobs SET status='cancelled',stage='Cancelled',updated=? WHERE id=? AND status='queued'",
                (now(), ident(i)),
            ).rowcount
            need(count == 1, "Only queued items can be cancelled")

    def review(self, i, decision, note="", *, author="workshop", change="", tuning=None):
        one_of(decision, {"keep", "pass", "revise", "clear"}, "decision")
        note = line(note, 1000, "review")
        with self.transaction(True) as con:
            job = con.execute("SELECT status,info FROM jobs WHERE id=?", (ident(i),)).fetchone()
            need(job and job["status"] not in ("queued", "working", "cancelled"), "Review a completed item")
            if decision in ("keep", "revise"):
                need(job["info"], "This attempt did not produce a recipe")
            child = None
            if decision == "revise":
                one_of(author, {"workshop", "codex"}, "maker")
                child = self.insert(con, dict(author=author, parent=i, change=change, tuning=tuning))
            else:
                need(not change and not tuning, "Choose Revise to change a design")
            self.record_decision(con, i, decision, note, child)
        return child

    @staticmethod
    def record_decision(con, i, decision, note, child):
        """Store an already validated review in the caller's write transaction."""
        stamp = now()
        con.execute(
            "INSERT INTO decisions(job,decided,decision,note,child) VALUES(?,?,?,?,?)",
            (i, stamp, decision, note, child),
        )
        con.execute(
            "UPDATE jobs SET decision=?,updated=? WHERE id=?",
            ("" if decision == "clear" else decision, stamp, i),
        )

    def _editions(self):
        """One current edition per design. Keep branches, skip superseded ancestors.

        A re-bake of the same design never replaces a revision. Prefer the
        strongest successful build, even after a later inconclusive attempt.
        """
        with self.transaction() as con:
            return con.execute(
                """
                WITH finished AS (
                    SELECT id, parent, status, decision, coalesce(fingerprint,cast(id AS text)) AS design
                    FROM jobs WHERE status IN ('ready','built','verified','needs_review')
                ), replaced AS (
                    SELECT p.design FROM finished c JOIN finished p ON c.parent=p.id
                    WHERE c.design!=p.design AND c.status!='needs_review'
                ), ranked AS (
                    SELECT *, row_number() OVER (PARTITION BY design ORDER BY
                        CASE status WHEN 'verified' THEN 3 WHEN 'built' THEN 2
                                    WHEN 'ready' THEN 1 ELSE 0 END DESC, id DESC) AS position
                    FROM finished WHERE design NOT IN (SELECT design FROM replaced)
                )
                SELECT id,status,decision,design FROM ranked WHERE position=1
                ORDER BY id DESC"""
            ).fetchall()

    def editions(self, *, pending=False):
        return [
            row["id"]
            for row in self._editions()
            if (not row["decision"] if pending else row["status"] != "needs_review")
        ]

    def pending_bakes(self, limit, *, kept_only=False, players=False):
        """Select current recipes once, with kept designs first. Never claim a job here."""
        need(type(limit) is int and 1 <= limit <= 1000, "Select a batch of 1 to 1000 designs")
        need(type(kept_only) is bool and type(players) is bool, "Invalid bake options")
        # A player check can follow a server-only bake. Honour the latest human
        # decision on that recipe, including a deliberate clear on the new build.
        with self.transaction() as con:
            reviews = dict(
                con.execute("""
                SELECT j.fingerprint,d.decision FROM decisions d JOIN jobs j ON j.id=d.job
                WHERE j.fingerprint IS NOT NULL ORDER BY d.id""")
            )
        kept, rest = [], []
        for r in self._editions():
            if r["status"] != "ready" and not (players and r["status"] == "built"):
                continue
            decision = reviews.get(r["design"], r["decision"])
            if decision == "keep":
                kept.append(r["id"])
            elif decision in ("", "clear") and not kept_only:
                rest.append(r["id"])
        return tuple((kept + rest)[:limit])

    def to_review(self):
        return self.editions(pending=True)

    def backlog(self):
        return len(self.to_review())

    @staticmethod
    def direction(con):
        history = con.execute("""SELECT family,'' AS review FROM jobs WHERE edition IS NOT NULL
            AND author IN ('workshop','codex') ORDER BY id""").fetchall()
        # A re-bake is the same recipe. Only the most recent decision for
        # each fingerprint counts, including an explicit clear.
        feedback = con.execute("""
            WITH opinions AS (
                SELECT j.family, coalesce(json_extract(j.info,'$.interaction'),json_extract(j.info, '$.mode')) AS mode, d.decision,
                    row_number() OVER (PARTITION BY j.fingerprint ORDER BY d.id DESC) AS position
                FROM decisions d JOIN jobs j ON j.id=d.job WHERE j.fingerprint IS NOT NULL
            )
            SELECT family,mode,decision FROM opinions WHERE position=1 AND decision IN ('keep','pass')
            """).fetchall()
        return dict(family=choose_family(history, feedback), votes=len(feedback))

    def claim(self, author, *, automatic=True, only=None):
        one_of(author, AUTHORS, "maker")
        with self.transaction(True) as con:
            if only is not None:
                job = con.execute(
                    "SELECT * FROM jobs WHERE id=? AND status='queued' AND author=?", (ident(only), author)
                ).fetchone()
                need(job, "Requested job is missing or has already started")
            else:
                job = con.execute(
                    "SELECT * FROM jobs WHERE status='queued' AND author=? ORDER BY id LIMIT 1", (author,)
                ).fetchone()
            if job is None:
                if not automatic or author not in ("codex", "workshop"):
                    return None
                i = self.insert(con, dict(author=author))
                job = con.execute("SELECT * FROM jobs WHERE id=?", (i,)).fetchone()
            i = job["id"]
            req = request(**json.loads(job["request"]))
            family = req["family"]
            if family == "auto":
                if author == "import":
                    family = "import"
                elif req["brief"] or req["parent"]:
                    family = "custom"
                else:
                    family = self.direction(con)["family"]
            edition = con.execute(
                """SELECT count(*) FROM jobs WHERE family=? AND author=?
                                AND edition IS NOT NULL""",
                (family, author),
            ).fetchone()[0]
            if not req["brief"]:
                if req["parent"]:
                    req["brief"] = "Prepare a new edition of the supplied object."
                elif author == "import":
                    req["brief"] = "Compile the provided design data."
                else:
                    req["brief"] = commission(family, edition, author)
            req.update(id=i, edition=edition, family=family)
            con.execute(
                """UPDATE jobs SET family=?,edition=?,status='working',updated=?,stage='Planning'
                           WHERE id=?""",
                (family, edition, now(), i),
            )
            return req

    def update(self, i, **fields):
        allowed = {"info", "result", "maker", "workflow", "fingerprint", "stage", "error", "status"}
        need(fields and set(fields) <= allowed, "Invalid job field")
        fields = {k: encode(v) if k in ("info", "result", "maker") else v for k, v in fields.items()}
        with self.transaction(True) as con:
            cmd = ", ".join(k + "=?" for k in fields)
            changed = con.execute(
                f"UPDATE jobs SET updated=?,{cmd} WHERE id=? AND status='working'",
                (now(), *fields.values(), ident(i)),
            ).rowcount
            need(changed == 1, "This attempt is no longer active")

    def duplicate(self, fp):
        with self.transaction() as con:
            row = con.execute(
                "SELECT id FROM jobs WHERE fingerprint=? ORDER BY id LIMIT 1", (fp,)
            ).fetchone()
            return row[0] if row else None

    @staticmethod
    def fields(row):
        data = dict(row)
        for k in ("info", "result", "maker"):
            if data[k] is not None:
                data[k] = json.loads(data[k])
        return data

    def listing(self, limit=96, before=None):
        need(type(limit) is int and 1 <= limit <= 500, "Invalid page size")
        with self.transaction() as con:
            rows = con.execute(
                """SELECT id,created,updated,status,stage,author,family,parent,edition,
                                decision,error,info,result,maker,workflow FROM jobs
                                WHERE id<? ORDER BY id DESC LIMIT ?""",
                (ident(before) if before else 2**53, limit),
            )
            return [self.fields(row) for row in rows]

    def get(self, i):
        with self.transaction() as con:
            row = con.execute("SELECT * FROM jobs WHERE id=?", (ident(i),)).fetchone()
            need(row, "Unknown item")
            out = self.fields(row)
            req = json.loads(out.pop("request"))
            out["request"] = {k: v for k, v in req.items() if k != "design"}
            out["reviews"] = [
                dict(r)
                for r in con.execute(
                    "SELECT decided,decision,note,child FROM decisions WHERE job=? ORDER BY id", (i,)
                )
            ]
            return out

    def read(self, i):
        info = self.get(i)["info"]
        need(info, "No finished recipe")
        path = self.folder(i) / "source/design.json"
        need(path.resolve() == path and path.stat().st_size <= 500_000, "Unexpected design path")
        # A pretty-printed archive may be larger than its canonical form.
        raw = path.read_bytes()
        d = check(decode(raw, limit=500_000))
        need(
            digest(encode(d)) == info["design_sha256"],
            "Archived design differs. Import it as a new edition.",
        )
        return d
