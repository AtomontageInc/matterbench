"""Town Works. Parameterized, searchable, first-party recipes for a private library."""

from contextlib import closing, contextmanager
from functools import partial
from itertools import product
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from . import creatures, forts, gardens, garrison, houses, people, transport
from .design import Invalid, check, decode, digest, encode, need
from .town_kit import Plan, TINTS, color


PATTERNS = {
    **{"fort-" + style: partial(forts.fort, style) for style in forts.STYLES},
    **{style: partial(houses.house, style) for style in houses.HOMES},
    "lane": gardens.lane,
    "market": gardens.market,
    "oak": gardens.oak,
    "grove": gardens.grove,
    "river": gardens.river,
    "island": gardens.island,
    "kitchen-garden": gardens.garden,
    **{role: partial(people.person, role) for role in people.ROLES},
    **{animal: partial(creatures.creature, animal) for animal in creatures.COATS},
    "jeep": transport.jeep,
    "tank": transport.tank,
    "scooter": transport.scooter,
    "truck": transport.truck,
    "skiff": transport.skiff,
    "company": garrison.company,
    "bridge-command": garrison.bridge_game,
    "armory": garrison.armory,
    "target": garrison.target,
}
FIELDS = ("width", "depth", "towers", "floors", "rooms", "count", "color")
QUANTITIES = {"tower": "towers", "floor": "floors", "room": "rooms", "guard": "count", "sentry": "count"}
NUMBERS = {v: i for i, v in enumerate("zero one two three four five six seven eight nine".split())}
SKIP = set("a an and the in with to of style make me my please build for want i need like".split())
ALIASES = {
    "fourwheeldrive": "4x4",
    "story": "floor",
    "storey": "floor",
    "stories": "floors",
    "storeys": "floors",
    "sentries": "guards",
    "wooden": "timber",
    "homes": "house",
    "houses": "house",
    "castles": "castle",
    "forts": "fort",
}


def make(key, **values) -> Plan:
    need(type(key) is str and key in PATTERNS, "Choose a pattern from matterfactory town")
    kwargs = {k: v for k, v in values.items() if v is not None}
    need(kwargs.keys() <= set(FIELDS), "Unknown design setting")
    if "color" in kwargs:
        kwargs["tint"] = color(kwargs.pop("color"))
    try:
        return PATTERNS[key](**kwargs)
    except TypeError as e:
        if "unexpected keyword argument" in str(e):
            raise ValueError(f"{key} does not accept those options") from e
        raise


def layouts(key):
    """Enumerate the complete supported geometry domain without hiding build errors."""
    if key.startswith("fort-"):
        for w, d, n in product(forts.WIDTHS, forts.DEPTHS, range(5)):
            yield make(key, width=w, depth=d, towers=n)
    elif key in houses.HOMES:
        for w, d, n in product((8, 10, 12), (6, 8), (1, 2, 3)):
            if key == "bakery" and (d != 8 or w < 10):
                continue
            maximum = 2 * n if w == 8 or key == "bakery" else 3 * n
            for rooms in range(2 * n, maximum + 1):
                yield make(key, width=w, depth=d, floors=n, rooms=rooms)
    elif key == "company":
        for n in range(2, 6):
            yield make(key, count=n)
    else:
        yield make(key)


@contextmanager
def deliver(dest):
    """Keep aborted exports private. Never replace an intervening file."""
    if dest.exists():
        raise FileExistsError(dest)
    with TemporaryDirectory(prefix=".town-", dir=dest.parent) as tmp:
        staged = Path(tmp) / dest.name
        yield staged
        staged.chmod(0o600)
        os.link(staged, dest)


def write_catalog(dest):
    """A read-only consumer needs just SQLite, with no Studio or Python installation."""
    dest = Path(dest).expanduser().absolute()
    need(dest.suffix == ".sqlite3" and dest.parent.is_dir(), "Choose a new .sqlite3 file")
    with deliver(dest) as staged:
        result = _build_catalog(staged)
    return {"database": str(dest), **result}


def _build_catalog(dest):
    dest.touch(mode=0o600, exist_ok=False)
    con = sqlite3.connect(dest)
    try:
        with con:
            con.executescript("""
                PRAGMA user_version=1;
                CREATE TABLE patterns (id TEXT PRIMARY KEY, family TEXT NOT NULL, title TEXT NOT NULL,
                    tags TEXT NOT NULL, defaults TEXT NOT NULL, description TEXT NOT NULL);
                CREATE TABLE layouts (pattern TEXT NOT NULL REFERENCES patterns(id),
                    width INTEGER, depth INTEGER, towers INTEGER, floors INTEGER, rooms INTEGER,
                    count INTEGER, scale REAL NOT NULL, anchors_m TEXT NOT NULL, recipe TEXT NOT NULL,
                    sha256 TEXT PRIMARY KEY);
                CREATE INDEX dimensions ON layouts(pattern,width,depth,towers,floors,rooms,count);
            """)
            for key in PATTERNS:
                base = make(key)
                con.execute(
                    "INSERT INTO patterns VALUES(?,?,?,?,?,?)",
                    (
                        key,
                        base.family,
                        base.recipe["name"],
                        encode(base.tags),
                        encode(base.settings),
                        base.recipe["story"],
                    ),
                )
                for plan in layouts(key):
                    data = encode(plan.recipe)
                    con.execute(
                        "INSERT INTO layouts VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                        (
                            key,
                            *(plan.settings.get(k) for k in FIELDS[:-1]),
                            plan.scale,
                            encode(plan.anchors),
                            data,
                            digest(data),
                        ),
                    )
        need(con.execute("PRAGMA quick_check").fetchall() == [("ok",)], "Catalog integrity check failed")
        return {
            "patterns": len(PATTERNS),
            "layouts": con.execute("SELECT COUNT(*) FROM layouts").fetchone()[0],
        }
    finally:
        con.close()


def tokens(text):
    return [ALIASES.get(t, t) for t in re.findall(r"#[a-f0-9]{6}\b|[a-z0-9]+", text.casefold())]


def parse_query(query):
    """Small explicit vocabulary. No guesses for unrecognized prose or counts."""
    need(isinstance(query, str) and len(query) <= 256, "Search is limited to 256 characters")
    query = re.sub(r"\b4\s*[xX×]\s*4\b", "fourwheeldrive", query)
    words = tokens(re.sub(r"(?<=\d)[xX×](?=\d)", " by ", query))
    values = {}
    terms = []
    i = 0

    def set_field(field, value):
        need(field not in values or values[field] == value, "Choose one value for " + field)
        values[field] = value

    while i < len(words):
        t = words[i]
        n = NUMBERS.get(t, int(t) if t.isdecimal() else None)
        if t == "no" and i + 1 < len(words) and words[i + 1] == "towers":
            n = 0
        if t in TINTS or t.startswith("#"):
            set_field("color", t)
        elif n is not None and i + 1 < len(words) and words[i + 1].rstrip("s") in QUANTITIES:
            set_field(QUANTITIES[words[i + 1].rstrip("s")], n)
            i += 1
        elif (
            n is not None
            and i + 2 < len(words)
            and words[i + 1] in ("by", "x")
            and words[i + 2].isdecimal()
        ):
            set_field("width", n)
            set_field("depth", int(words[i + 2]))
            i += 2
        elif t not in SKIP:
            terms.append(t)
        i += 1
    return terms, values


def _dimensions(key, defaults, values):
    """Keep the supplied counts fixed. Choose a feasible floor count when left open."""
    settings = defaults | values
    if key in houses.HOMES:
        width = settings["width"]
        if "rooms" in values and "floors" not in values:
            rooms = settings["rooms"]
            limit = 2 if width == 8 or key == "bakery" else 3
            lower = (rooms + limit - 1) // limit
            settings["floors"] = max(lower, min(settings["floors"], rooms // 2))
        elif "rooms" not in values and (width == 8 or settings["floors"] != defaults["floors"]):
            settings["rooms"] = 2 * settings["floors"]
    return {k: settings[k] for k in FIELDS[:-1] if k in settings}


def _catalog_plan(db, key, family, tags, defaults, dimensions, tint):
    # Six bound parameters select one precomputed geometry, including zero towers.
    result = db.execute(
        """SELECT scale, anchors_m, recipe, sha256 FROM layouts
           WHERE pattern=? AND width IS ? AND depth IS ? AND towers IS ?
           AND floors IS ? AND rooms IS ? AND count IS ?""",
        (key, *(dimensions.get(k) for k in FIELDS[:-1])),
    ).fetchone()
    if result is None:
        return None
    scale, anchors, raw, sha = result
    need(digest(raw) == sha, "Catalog recipe digest does not match")
    recipe = check(decode(raw))
    need(recipe.get("placement_scale", 1) == scale, "Catalog scale does not match")
    if tint is not None:
        # A custom finish also affects trim and shade ramps. Apply only that pattern's rules.
        return make(key, **dimensions, color=tint)
    return Plan(key, family, scale, recipe, defaults | dimensions, tuple(tags), decode(anchors))


def _matches(terms, values, db=None):
    results = []
    if db is not None:
        need(db.execute("PRAGMA user_version").fetchone() == (1,), "Unsupported town index")
        rows = db.execute("SELECT id, family, title, tags, defaults FROM patterns ORDER BY rowid")
        stored = {k: (f, t, decode(tags), decode(d)) for k, f, t, tags, d in rows}
        need(stored.keys() == PATTERNS.keys(), "Rebuild the town index for this catalog")
    for key in PATTERNS:
        if db is not None:
            family, title, tags, defaults = stored[key]
        else:
            plan = make(key)
            family, title, tags, defaults = plan.family, plan.recipe["name"], plan.tags, plan.settings
        if not values.keys() <= defaults.keys():
            continue
        name = set(tokens(key + " " + title))
        all_words = name | set(tokens(" ".join((family, *tags))))
        if not all(t in all_words or t.rstrip("s") in all_words for t in terms):
            continue
        dims = _dimensions(key, defaults, values)
        if db is not None:
            candidate = _catalog_plan(db, key, family, tags, defaults, dims, values.get("color"))
            if candidate is None:
                continue
        else:
            try:
                candidate = make(key, **dims, color=values.get("color")) if values else plan
            except Invalid:
                continue
        results.append((sum(t in name for t in terms), candidate))
    return [p for _, p in sorted(results, key=lambda v: -v[0])]


def search(query="", *, catalog=None, **options):
    terms, values = parse_query(query)
    for k, v in options.items():
        need(k not in values or values[k] == v, "Conflicting " + k)
        values[k] = v
    need(values.keys() <= set(FIELDS), "Unknown design setting")
    for k in values.keys() - {"color"}:
        need(type(values[k]) is int and 0 <= values[k] <= 999, "Choose a whole number for " + k)
    if "color" in values:
        values["color"] = color(values["color"])
    if catalog is None:
        return _matches(terms, values)
    path = Path(catalog).expanduser().absolute()
    need(path.is_file() and path.stat().st_size <= 64_000_000, "Choose a local Town Works index")
    try:
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
            db.execute("PRAGMA trusted_schema=OFF")
            return _matches(terms, values, db)
    except (sqlite3.Error, KeyError, TypeError, AttributeError) as exc:
        raise Invalid("Unreadable Town Works index") from exc


def matching(lib, plans):
    hashes = {digest(encode(p.recipe)): p.key for p in plans}
    found = {}
    for i in lib.editions():
        row = lib.get(i)
        sha = row["info"]["design_sha256"]
        if sha in hashes:
            need(digest(encode(lib.read(i))) == sha, "Stored recipe differs from its manifest")
            found[hashes[sha]] = i
    return found


def add(lib, plans):
    """Import only the selected recipes. No general production queue or provider."""
    from .factory import MIN_SOURCE, Factory, Plan as JobPlan, verify_delivery
    from .room import gallery

    plans = list(plans)
    need(plans and len({p.key for p in plans}) == len(plans), "Select distinct designs")
    for p in plans:
        check(p.recipe)
    ids = matching(lib, plans)
    for plan in plans:
        if plan.key not in ids:
            need(shutil.disk_usage(lib.home).free > MIN_SOURCE, "Low disk space. No new recipe was queued")
            i = lib.enqueue(author="import", design=plan.recipe)
            results = Factory(lib).run(JobPlan(author="import", only=i, indexed=True))
            need(
                len(results) == 1 and results[0]["id"] == i and results[0]["status"] == "ready",
                f"Check private attempt #{i} before retrying",
            )
            ids[plan.key] = i
        i = ids[plan.key]
        need(lib.read(i) == plan.recipe, f"Wrong design for #{i}")
        verify_delivery(lib.folder(i))
    gallery(lib)
    return ids


def sources(dest, plans):
    """Source-only export. Keep the staging area to one design, without a queue or renderer."""
    dest = Path(dest).expanduser().absolute()
    need(dest.suffix == ".zip" and dest.parent.is_dir() and not dest.exists(), "Choose a new .zip file")
    plans = list(plans)
    need(
        plans and len({p.key for p in plans}) == len(plans) and all(p.key in PATTERNS for p in plans),
        "Choose distinct town patterns",
    )
    with deliver(dest) as staged:
        result = _pack(staged, plans)
    return {"file": str(dest), **result}


def _pack(dest, plans):
    from . import compiler, controls

    records = []
    overview = [
        "# Town Works",
        "",
        "Choose one folder. Read Use.md before importing the Montage folder into an empty Virtual Matter test project. The scripts build editable voxels. Each design.json can also be imported separately into MatterFactory.",
        "",
        "These are source recipes. No baked world is included. The controls reports exercise the Lua modules offline. Test your own placement, movement and touch controls in Studio.",
        "",
    ]
    with ZipFile(dest, "x") as archive:

        def save(name, data):
            archive.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)

        for plan in plans:
            need(
                shutil.disk_usage(dest.parent).free > 64_000_000, "Insufficient room for the source archive"
            )
            d = plan.recipe
            with TemporaryDirectory(dir=dest.parent) as tmp:
                root = Path(tmp) / "source"
                info = compiler.compile_bundle(d, root, draw=False)
                compiler.verify_source(root, d)
                test = controls.exercise(d, root, info["key"])
                need(test.get("passed") or test.get("unavailable"), "Control check failed")
                for name, sha in info["files"].items():
                    data = (root / name).read_bytes()
                    need(sha == digest(data), "Source member changed")
                    save(plan.key + "/" + name, data)
                save(plan.key + "/manifest.json", (root / "manifest.json").read_bytes())
                save(plan.key + "/controls.json", encode(test))
                records.append(
                    dict(
                        **plan.metadata(),
                        key=info["key"],
                        sha256=info["design_sha256"],
                        syntax=info["syntax"],
                        controls=bool(test.get("passed")),
                    )
                )
                overview.append(f"- [{d['name']}]({plan.key}/Use.md) · {plan.family} · {d['story']}")
        save("README.md", "\n".join(overview) + "\n")
        save("designs.json", json.dumps(records, indent=2, ensure_ascii=False) + "\n")
    with ZipFile(dest) as archive:
        need(archive.testzip() is None, "Source export failed its integrity check")
    return dict(
        designs=len(records),
        controllers=sum(r["controls"] for r in records),
        sha256=digest(dest.read_bytes()),
    )


def cli(sub):
    p = sub.add_parser("town", help="Find, adjust and export local town recipes without inference")
    p.add_argument("key", nargs="?", choices=PATTERNS)
    p.add_argument("--search", help='For example, "blue colonial fort with two towers"')
    p.add_argument("--catalog", type=Path, help="Look up layouts in a saved SQLite index")
    for field in FIELDS:
        p.add_argument("--" + field, type=str if field == "color" else int)
    choice = p.add_mutually_exclusive_group()
    choice.add_argument("--out", type=Path, help="Save one recipe as JSON")
    choice.add_argument(
        "--sources", type=Path, help="Save the matching Lua kits and control checks without drawings"
    )
    choice.add_argument("--index", type=Path, help="Write the SQLite catalog of layouts")
    choice.add_argument(
        "--add", action="store_true", help="Compile one recipe into the chosen private library"
    )
    choice.add_argument(
        "--all", action="store_true", help="Import missing defaults into the private library"
    )
    choice.add_argument("--editor", type=Path, help="Save the offline building editor")


def run(a):
    from .library import Library

    values = {k: getattr(a, k) for k in FIELDS if getattr(a, k) is not None}
    need(not (a.key and (a.search is not None or a.catalog)), "Use a key or a search")
    if a.index or a.all or a.editor:
        need(
            not (a.key or a.search is not None or a.catalog or values),
            "Use this operation on the whole catalog",
        )
    if a.index:
        return write_catalog(a.index)
    if a.editor:
        from .town_editor import write_editor

        return write_editor(a.editor)
    if a.key:
        plans = [make(a.key, **values)]
    else:
        plans = search(a.search or "", catalog=a.catalog, **values)
    if a.sources:
        return sources(a.sources, plans)
    if a.add or a.out:
        need(len(plans) == 1, f"Choose one matching pattern. Found {len(plans)}")
    if a.add or a.all:
        lib = Library(a.home)
        return {"items": add(lib, plans), "gallery": (lib.home / "index.html").as_uri() + "#library"}
    if a.out:
        dest = a.out.expanduser().absolute()
        need(dest.suffix == ".json", "Choose a new .json file")
        with deliver(dest) as staged:
            staged.write_text(encode(plans[0].recipe) + "\n", encoding="utf-8")
        return {"file": str(dest), **plans[0].metadata()}
    return [p.metadata() for p in plans]
