"""Build only the new site. No archive overlay, checkout serving or network calls."""

import csv
from html.parser import HTMLParser
import io
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(PROJECT)]

from matterbench import hinge, model_trials, showcase, virtual_matter as vm  # noqa: E402
from render import SITE_HEADER, pages  # noqa: E402
import native  # noqa: E402
import showcase_pages  # noqa: E402

DATA = HERE / "data"
BRAND = {
    "library-mark.svg": (
        PROJECT / "matterbench/web/library-mark.svg",
        "c6af576703a3abdd94a894355073ab64d3d280b4864d634754fa1e3f2a61f4bf",
    ),
    "mark.svg": (
        PROJECT / "matterbench/web/mark.svg",
        "2ec2298a9390929469fe91351d7936ad465dbc11c60aef24ba4517e0bf91b60f",
    ),
    "public-sans.woff2": (
        HERE.parent / "static/public-sans.woff2",
        "5ed4d31c988e73b258894244f209069ebe77dc7e564861954b21198b6de90d68",
    ),
    "OFL.txt": (
        HERE.parent / "static/OFL.txt",
        "705a497c781f6463ff819abb513bb495f3fb05256f1d20321e3275813c0bafa5",
    ),
}
HOST = "https://bench.virtualmatter.ai"
LIBRARY = "https://library.virtualmatter.ai/"


def manifest(files):
    return "".join(f"{hinge.digest(content)}  {name}\n" for name, content in sorted(files.items())).encode()


def archive(files):
    """Stable ordering, timestamps, permissions and names. No submitted executable code."""
    dest = io.BytesIO()
    with ZipFile(dest, "w") as z:
        for name, content in sorted({**files, "SHA256SUMS": manifest(files)}.items()):
            hinge.require(
                re.fullmatch(
                    r"[a-z0-9][a-z0-9_-]*\.(?:txt|csv|json|py)|README\.txt|SHA256SUMS",
                    name,
                ),
                "Invalid download name",
            )
            info = ZipInfo(name, (2026, 12, 23, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, content, compress_type=ZIP_DEFLATED, compresslevel=9)
    return dest.getvalue()


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.urls = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if "id" in values:
            hinge.require(values["id"] not in self.ids, f"Duplicate HTML id {values['id']}")
            self.ids.add(values["id"])
        for attr in ("href", "src", "poster"):
            if attr in values:
                if tag == "a" and attr == "href" and values[attr] == LIBRARY:
                    continue
                self.urls.append(values[attr])


def check_links(files, projects):
    pages = {}
    for name, body in files.items():
        hinge.require(
            body and (name == "_headers" or all(not p.startswith(".") for p in name.split("/"))),
            f"Invalid or empty release file {name}",
        )
        if name.endswith(".html"):
            parsed = Links()
            parsed.feed(body.decode())
            pages[name] = parsed
    for name, page in pages.items():
        for ref in page.urls:
            if ref in projects:
                continue
            parsed = urlsplit(ref)
            hinge.require(
                ref.startswith(("/", "#", HOST + "/")) and not ref.startswith("//"), f"External URL {ref}"
            )
            path = parsed.path
            if name == "404.html" and path == "/404/":
                continue
            key = path.lstrip("/") + ("index.html" if path.endswith("/") else "") if path else name
            hinge.require(key in files, f"Missing file {key} on {name}")
            if parsed.fragment:
                hinge.require(parsed.fragment in pages[key].ids, f"Missing anchor {ref} on {name}")


def hinge_assets():
    doc = json.loads((DATA / "study.json").read_bytes())
    traces = hinge.validate_study(DATA, doc, media=True)
    public = {
        key: hinge.read_file(path.parent, path.name, expected) for key, (path, expected) in BRAND.items()
    }
    for key in ("bench.css", "compare.js"):
        public[key] = (HERE / key).read_bytes()
    public["site-header.css"] = SITE_HEADER
    public["_headers"] = (HERE / "headers").read_bytes()
    download = {
        "study.json": (DATA / "study.json").read_bytes(),
        "README.txt": (DATA / "README.txt").read_bytes(),
    }
    for name, row in traces.items():
        csvfile = name + ".csv"
        download[csvfile] = hinge.read_file(DATA, csvfile, row["csv_sha256"])
        for file, code in row.get("media", {}).items():
            public[f"media/{name}/{file}"] = hinge.read_file(DATA / "media" / name, file, code)
    public.update(pages(doc))
    download["verify.py"] = (PROJECT / "matterbench/hinge.py").read_bytes()
    return public, download, doc, traces


def model_assets(public, download):
    """Include reviewed measurements only. Empty slots cannot introduce substitute media."""
    download["models.json"] = hinge.read_file(DATA, "models.json", model_trials.MODEL_RECORD)
    download["starter-80.csv"] = hinge.read_file(DATA, "starter-80.csv", model_trials.STARTER)
    report = json.loads(download["models.json"])
    rows = model_trials.validate(DATA, report, media=True)
    download["fable.json"] = hinge.read_file(DATA, "fable.json", model_trials.FABLE_RECORD)
    followup = json.loads(download["fable.json"])
    fable = model_trials.validate_fable(DATA, followup, rows, media=True)
    for key, starter in followup["starters"].items():
        name = f"{key}-starter.csv"
        download[name] = hinge.read_file(DATA, name, starter["parts_sha256"])
    download["effort.json"] = hinge.read_file(DATA, "effort.json", model_trials.EFFORT_RECORD)
    effort = model_trials.validate_effort(DATA, json.loads(download["effort.json"]), rows, media=True)
    download["nemo.json"] = hinge.read_file(DATA, "nemo.json", model_trials.NEMO_RECORD)
    nemo = model_trials.validate_nemo(DATA, json.loads(download["nemo.json"]), rows, media=True)
    download["context.json"] = hinge.read_file(DATA, "context.json", model_trials.CONTEXT_RECORD)
    wide = model_trials.validate_context(DATA, json.loads(download["context.json"]), nemo, rows, media=True)
    for group, target in ((nemo, 24576), (wide, 131072)):
        for key, row in group.items():
            name = f"{key}-actions.csv"
            payload = download[name] = hinge.read_file(DATA, name, row["action_sha256"])
            group[key] = dict(
                row,
                activity=model_trials.context_stats(payload, row["task"], target),
                steps=list(csv.DictReader(io.StringIO(payload.decode()), strict=True)),
            )
            if group is nemo:
                group[key]["repetition"] = model_trials.check_action_log(DATA, row)
    for key, visit in (report["lift_views"] | followup["lift_views"]).items():
        folder = "media/" + key
        for state, info in visit["frames"].items():
            filename = state + ".png"
            public[f"{folder}/{filename}"] = hinge.read_file(DATA / folder, filename, info["sha256"])
    for key, frames in model_trials.GUESTS.items():
        folder = "media/vm/" + key
        for name, info in frames.items():
            public[f"{folder}/{name}"] = hinge.read_file(DATA / folder, name, info["sha256"])
    for row in (*rows.values(), *fable.values(), *effort.values(), *nemo.values(), *wide.values()):
        for name, sha in row.get("measurements", {}).items():
            download[name] = hinge.read_file(DATA, name, sha)
        for name, info in row.get("frames", {}).items():
            folder = "media/vm/" + row["id"]
            public[f"{folder}/{name}"] = hinge.read_file(DATA / folder, name, info["sha256"])
        if "host_incident" in row:
            folder = "media/vm/" + row["id"]
            public[f"{folder}/host.jpg"] = hinge.read_file(
                DATA / folder, "host.jpg", row["host_incident"]["player_message_sha256"]
            )
        if row["id"] == "fable-lighthouse":
            folder = "media/vm/fable-lighthouse"
            public[f"{folder}/reset.jpg"] = hinge.read_file(
                DATA / folder, "reset.jpg", row["reset_view"]["sha256"]
            )
        if "editor_at_end" in row:
            folder = "media/vm/" + row["id"]
            public[f"{folder}/end.jpg"] = hinge.read_file(
                DATA / folder, "end.jpg", row["editor_at_end"]["sha256"]
            )
        trace = row.get("trace")
        if trace:
            name = trace["id"] + ".csv"
            download[name] = hinge.read_file(DATA, name, trace["csv_sha256"])
            folder = "media/" + trace["id"]
            for filename, code in trace["media"].items():
                public[f"{folder}/{filename}"] = hinge.read_file(DATA / folder, filename, code)
    # The local reproduction is separate from the locked hosted attempts and their scores.
    host = rows["sonnet-lighthouse"]
    replay = model_trials.verify_replay(DATA, host, media=True)
    name = "cinder-replay.json"
    download[name] = hinge.read_file(DATA, name, model_trials.REPLAY_RECORD)
    for name, code in replay["measurements"].items():
        if name.startswith("cinder-"):
            download[name] = hinge.read_file(DATA, name, code)
    folder = "media/vm/cinder-replay"
    for name, frame in replay["frames"].items():
        public[f"{folder}/{name}"] = hinge.read_file(DATA / folder, name, frame["sha256"])
    rows[host["id"]] = dict(host, replay=replay)
    download["model_trials.py"] = (PROJECT / "matterbench/model_trials.py").read_bytes()
    return rows, fable, effort, nemo, wide


def showcase_assets(public, download):
    """Farm, cutaway and catalogue records with their reviewed pictures."""
    for name, expected in (
        ("farm.json", showcase.FARM_RECORD),
        ("cutaway.json", showcase.CUTAWAY_RECORD),
        ("props.json", showcase.PROPS_RECORD),
        ("props.csv", showcase.PROPS_TABLE),
    ):
        download[name] = hinge.read_file(DATA, name, expected)
    farm, answers, results, props = showcase.validate(DATA)
    for name, expected in showcase.media(farm, answers, props):
        folder, _, file = name.rpartition("/")
        public[name] = hinge.read_file(DATA / folder, file, expected)
    download["showcase.py"] = (PROJECT / "matterbench/showcase.py").read_bytes()
    doc = json.loads(download["farm.json"])
    catalogue = json.loads((DATA / "props.json").read_bytes())
    public.update(showcase_pages.pages(farm, doc, answers, results, catalogue))
    return farm, answers, props


def build():
    """Export a closed set of inspected native results and their original media."""
    public, download, doc, traces = hinge_assets()
    for file in ("worlds.json", "worlds.csv", "iterations.json"):
        download[file] = (DATA / file).read_bytes()
    study = json.loads(download["worlds.json"])
    tools = json.loads(download["iterations.json"])
    for step, sha in tools["probe_sha256"].items():
        hinge.require(step in {"tools", "ring", "inspect", "depth"}, "Unexpected probe")
        download[f"{step}-probe.txt"] = hinge.read_file(
            PROJECT / "scripts/iteration_tools", step + ".lua", sha
        )
    index = vm.validate(study, tools, lambda name: (DATA / name).read_bytes(), media=True)
    for row in index.values():
        for file, expected in row["measurements"].items():
            download[file] = hinge.read_file(DATA, file, expected)
        for file, info in row["frames"].items():
            folder = "media/vm/" + row["id"]
            public[f"{folder}/{file}"] = hinge.read_file(DATA / folder, file, info["sha256"])
    download["virtual_matter.py"] = (PROJECT / "matterbench/virtual_matter.py").read_bytes()
    trials, fable, effort, nemo, wide = model_assets(public, download)
    attempts = trials | fable | effort | nemo | wide
    farm, answers, props = showcase_assets(public, download)
    public.update({"data/" + key: blob for key, blob in download.items() if not key.endswith(".py")})
    public["matterbench-data.zip"] = archive(download)
    public.update(native.pages(index, tools, doc, attempts))
    urls = [HOST + "/" + f.removesuffix("index.html") for f in sorted(public) if f.endswith("index.html")]
    public["sitemap.xml"] = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{u}</loc></url>\n" for u in urls)
        + "</urlset>\n"
    ).encode()
    public["robots.txt"] = f"User-agent: *\nAllow: /\nSitemap: {HOST}/sitemap.xml\n".encode()
    # Cloudflare may prepend managed robots rules. Headers are deployment metadata.
    hashes = manifest({k: v for k, v in public.items() if k not in ("robots.txt", "_headers")})
    public["checksums.txt"] = hashes
    public["release.json"] = (
        json.dumps(
            {
                "name": "MatterBench",
                "study": study["schema"],
                "release": "vm-" + hinge.digest(hashes)[:14],
                "sha256": hinge.digest(hashes),
                "files": "/checksums.txt",
                "platform": vm.NAME,
                "iterations": list(vm.REVISIONS),
                "worlds": len(index) + sum(r["status"] == "built" for r in attempts.values()) + len(farm),
                "model_trials": len(trials),
                "models": "/data/models.json",
                "fable_trials": len(fable),
                "fable": "/data/fable.json",
                "effort_trials": len(effort),
                "effort": "/data/effort.json",
                "nemo_trials": len(nemo),
                "nemo": "/data/nemo.json",
                "context_trials": len(wide),
                "context": "/data/context.json",
                "farm_trials": len(farm),
                "farm": "/data/farm.json",
                "cutaway_answers": len(answers),
                "cutaway": "/data/cutaway.json",
                "prop_designs": len(props),
                "props": "/data/props.json",
                "comparisons": {
                    "model": len(model_trials.BRIEFS) + 2,
                    **{axis: len(cases) for axis, cases in vm.PAIRS.items()},
                    "harness": len(vm.PAIRS["harness"]) + len(model_trials.CONTEXT_PAIRS),
                    "platform": len(model_trials.PLATFORM_PAIRS),
                    "effort": len(model_trials.EFFORT_PAIRS),
                },
                "hinge_protocol": doc["protocol"],
                "hinge_traces": len(traces) + sum(bool(r.get("trace")) for r in attempts.values()),
                "data": "/data/worlds.json",
                "hinge": "/data/study.json",
                "platforms": "/data/iterations.json",
            },
            indent=2,
        )
        + "\n"
    ).encode()
    check_links(
        public,
        {r["play"] for r in (*index.values(), *attempts.values(), *farm.values()) if r.get("play")},
    )
    return public
