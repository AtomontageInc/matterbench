"""Build a read-only recipe distribution from a specific, audited gallery snapshot.

No workshop job, native world, editor, or model is started. Only allowlisted source
files and the matching one-shot and mechanism sounds enter the distribution.
"""

from io import BytesIO
import json
from pathlib import Path
import re
import shutil
import tempfile
import zipfile

from . import compiler
from .design import digest, need
from .log_site import file_in, public
from .matterlibrary import NATIVE_LIMIT, NATIVE_SIGNATURES, SITE, VERSION, package_files, validate_index

API = "api/v1"
STUDY = re.compile(r"Studies/ML ([A-Z][a-zA-Z0-9]{0,28})\.lua")
ENGINE = "Virtual Matter 80"
STUDY_SOUNDS = ("click", "bed", "handle", "stop")
MF_SOUNDS = ("click", "cue", "mechanism")
CLI = Path(__file__).with_name("matterlibrary.py")


def dump(d):
    return (json.dumps(d, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()


def pinned(root, name, sha):
    path = file_in(root, name)
    need(
        path.is_file() and 0 < path.stat().st_size <= 1_000_000,
        "Missing or oversized recipe member " + name,
    )
    blob = path.read_bytes()
    need(digest(blob) == sha, "Changed recipe member " + name)
    if name.endswith(".ogg"):
        need(blob.startswith(b"OggS") and b"vorbis" in blob[:80], "Expected a Vorbis sound")
    return blob


def unsafe(text):
    return re.search(
        r"(?i)(?:/Users/|/home/|/private/var/|~[/\\]|[a-z]:\\(?:Users|Documents)\\|"
        r"ssh-(?:rsa|ed25519)|BEGIN [A-Z ]*PRIVATE KEY|https?://|"
        r"bearer\s+[a-z0-9._-]{8,}|(?:sk-|gh[pousr]_)[a-z0-9_-]{16,}|"
        r"\b(?:password|access_token|api_key)\s*[:=]\s*['" + '"' + r"]?[^\s]{8,})",
        text,
    )


def validate_payload(files):
    for name, payload in files.items():
        if name.endswith(".ogg"):
            need(payload.startswith(b"OggS") and b"vorbis" in payload[:80], "Unexpected audio")
        else:
            text = payload.decode("utf-8")
            need(not unsafe(text), "Check private or external reference in " + name)
            if name.endswith(".lua"):
                need(
                    not re.search(
                        r"(?i)\b(?:dofile|loadfile|loadstring|load|os\.execute|io\.popen)\s*\(", text
                    ),
                    "Unexpected source loader in " + name,
                )


def workshop(lib, number, display, status):
    """Use current trusted templates with the checked brush data and original foley.

    Archived runtime keys are edition-specific. Never load a controller from a job.
    """
    job_record = lib.get(number)
    need(job_record["status"] == status, "Recipe status changed after this snapshot")
    info = job_record["info"]
    d = lib.read(number)
    # Library.read checks the entire design and its digest against this job.
    need(
        d["name"] == display["name"]
        and d["story"] == display["description"]
        and (d["mode"] == display["mode"] or display["mode"] in d.keys() & {"cart", "sight", "sorter"})
        and len(d["parts"]) == display["parts"],
        "This gallery points at a different recipe",
    )
    need(re.fullmatch("MF[a-f0-9]{12}", info["key"]), "Invalid archived recipe key")
    job = lib.folder(number)
    source = file_in(job, "source")
    recipe = compiler.source(d)
    key = compiler.key(d)
    bundle = "Montage/MatterFactory/" + key + "/"
    files = {"design.json": dump(d)}
    for name, code in recipe.items():
        files[name if name == "Install.lua" else bundle + name] = code.encode()
    for slot in MF_SOUNDS:
        name = f"MF {slot}.ogg"
        archived = "Montage/MatterFactory/" + info["key"] + "/" + name
        files[bundle + name] = pinned(source, archived, info["files"][archived])
    meta = {
        "kind": "workshop",
        "entry": bundle + "MF Recipe.lua",
        "install": "Install.lua",
        "import": "Montage/MatterFactory",
        "assetFolder": "MatterFactory/" + key,
        "design": "design.json",
        "designSha256": info["design_sha256"],
        "mode": d["mode"],
        "defaultVpm": 128,
        "placementScale": d.get("placement_scale", 1),
        "assembly": "Current MatterFactory runtime compiled from the archived brush design. Original sound effects.",
    }
    text = f"""## Try the recipe

Use an empty {ENGINE} test project with Editor Tools, Touch Kit and a 128 voxels/m scene. Import the MatterFactory folder under Montage into the project asset root, keeping the folder names, Lua and audio together. Check that the asset folder is MatterFactory/{key}.

Read Install.lua and run it once on the test server, outside the asset folder. It creates a demonstration floor, controls and a player, and disables the starter FPS in that test scene. Wait for the build to report ready.

```lua
return Scene:GetObjectByName("{key}"):FindScript("MF Build"):status()
```

The design is in design.json. The Lua entry point defines the brush geometry in metres. Use the MF Rig interface to integrate the object into a game with its own inputs and permissions. The demonstration is intended for a separate, empty scene.

## Controls and integration

Use WASD and the mouse or the touch controls. Press E or the action button to operate the prop. Hold for a spring. Use O or View to change cameras and R or Reset to start over. See MF Player.lua for the exact bindings and any extra actions.

After baking, find the object's MF Rig script and call rig:bind() on the server. Send presses and releases to rig:interact("use", down, playerX, playerZ) in the root's unscaled local frame. Update with rig:drive(dt, throttle, steering, heading, boundary). Supply your own collision, ownership and permission checks before handling another player's inputs.
"""
    if "placement_scale" in d:
        text += f"\nSet the baked prefab root's uniform scale to {d['placement_scale']:g} once. The installed density changes in inverse proportion to that scale.\n"
    return files, meta, text


def study_index(root):
    sums = {}
    for line in file_in(root, "SHA256SUMS").read_text().splitlines():
        sha, name = line.split("  ", 1)
        need(name not in sums and re.fullmatch("[a-f0-9]{64}", sha), "Invalid study checksums")
        sums[name] = sha
    catalog = json.loads(pinned(root, "catalog.json", sums["catalog.json"]))
    entries = {x["title"]: x for x in catalog["items"]}
    need(len(entries) == len(catalog["items"]), "Duplicate study title")
    return entries, sums


def study(root, entry, sums, display, guide):
    match = STUDY.fullmatch(entry["lua"])
    need(match and entry["sha256"] == sums[entry["lua"]], "Unknown study script or hash")
    key = match[1]
    need(entry["id"] == key.lower(), "Mismatched study alias")
    name = "ML " + key
    need(
        entry["title"] == display["name"]
        and entry["description"] == display["description"]
        and (entry["objects"], entry["joints"]) == (display["parts"], display["moving"]),
        "The studio kit differs from the selected study",
    )
    need(entry["demo"] == f"Place {key}.lua", "Unexpected study operator path")
    path = "Studies/" + name
    names = [entry["demo"], entry["lua"]] + [path + " " + s + ".ogg" for s in STUDY_SOUNDS]
    files = {f: pinned(root, f, sums[f]) for f in names}
    # Keep the original viewer in a released study when a new one is introduced.
    # The reviewed catalog may select a checksum, never a caller-supplied path.
    viewer = "Studies/ML Viewer.lua"
    source = viewer
    if "viewerSha256" in entry:
        version = entry["viewerSha256"]
        need(isinstance(version, str) and re.fullmatch(r"[a-f0-9]{64}", version), "Invalid viewer hash")
        source = f"Viewers/{version}/ML Viewer.lua"
        need(sums.get(source) == version, "Unreviewed viewer version")
    files[viewer] = pinned(root, source, sums[source])
    resolved = entry["resolution"]
    density = {
        g["label"]: (
            g["vpm"],
            [(p["id"], p["originalVpm"]) for p in resolved["parts"] if p["group"] == g["id"]],
        )
        for g in resolved["groups"]
    }
    public_density = {g["label"]: (g["vpm"], [tuple(p) for p in g["parts"]]) for g in guide["groups"]}
    need(
        resolved["defaultVpm"] == guide["defaultVpm"] and density == public_density,
        "Different study resolution",
    )
    meta = {
        "kind": "study",
        "entry": entry["lua"],
        "install": entry["demo"],
        "import": "Studies",
        "assetFolder": "Studies",
        "assembly": "Original standalone study with its controls, viewer and sound effects.",
        "defaultVpm": guide["defaultVpm"],
        "settings": entry["settings"],
        "allowed": entry["allowed"],
        "adaptation": entry["adaptation"],
        "anchors": entry["anchors"],
        "bounds": entry["bounds"],
        "editions": entry["editions"],
        "resolution": guide,
        "partGroups": [{"id": g["id"], "label": g["label"]} for g in resolved["groups"]],
        "controls": [{k: c[k] for k in ("id", "key", "title")} for c in entry["controls"]],
    }
    text = """## Before baking

The Lua file contains the design, editable settings, part densities, construction, motion and controls. See recipe.json for the option ranges. Leave EDITION and BAKE unchanged for the photographed version. Set density="suggested" for the recommended grid. Named groups and parts can override that choice. Change settings only before a fresh bake.
"""
    text += "\n" + entry["adaptation"] + "\n"
    if "layouts" in resolved and resolved["layouts"]:
        text += '\nThe palm accepts articulation="segmented", "whole" or "grove". The default tree uses 67, 24 or 12 objects respectively. All six coconuts remain separate.\n'
    text += f"""
## Try the recipe

Use a fresh, empty {ENGINE} test scene with Editor Tools, Touch Kit and a 128 voxels/m scene. Import Studies at the project asset root, retaining its exact name, Lua and Ogg files. When using several studies, load the shared ML Viewer only once.

Keep {entry["demo"]} outside the asset folder. Review it and run it once as a server command. The demo controls the camera and starter player. Wait for ready before playing.

```lua
return Scene:GetObjectByName("Library subject"):FindScript("{name}"):status()
```

For a portable object, set demo=false and choose a clear point before running the placement script. Supply the game's own controls, interaction permissions and boundaries. Use :resolution() to inspect the active grid and :use() to operate a control.

## Controls

"""
    text += "".join(f"- {c['key']} · {c['title']}\n" for c in meta["controls"])
    return files, meta, text


def archive(number, title, files, meta, notes):
    meta = dict(meta, schema="matterlibrary-recipe/v1", id=number, name=title, engine=ENGINE)
    files["recipe.json"] = dump(meta)
    files["README.md"] = (
        f"""# {title}

MatterLibrary #{number} · {ENGINE} · {meta["defaultVpm"]} voxels/m base at recipe size

Main recipe file `{meta["entry"]}`

{meta["assembly"]} This is source for a new bake. It contains no saved world or native prefab.

"""
        + notes
    ).encode()
    validate_payload(files)
    buffer = BytesIO()
    with zipfile.ZipFile(buffer, "w") as z:
        for path, body in sorted(files.items()):
            z.writestr(zipfile.ZipInfo(path), body, compress_type=zipfile.ZIP_DEFLATED)
    return buffer.getvalue()


# Reviewed, byte-pinned controllers that load named companion scripts through AE:GetScript.
# No source-loading exception for workshop entries, study kits or arbitrary native Lua.
CONTROLLERS = {
    "Project/CC Player/Controller Human.lua": (
        "97c96aa56b6d85072816151b3c6b92f906283fbda9ec7227883eb20f21be79b6",
        ["CC Player/Base Controller.lua"],
    ),
    "Project/Cortex Command/Animator Humanoid.lua": (
        "feccb86244e4488a5cb7faa72bb22b5d8b32d50320cce853a029d4a8c7d08aba",
        ["Cortex Command/Humanoid IK.lua"],
    ),
    "Project/Cortex Command/Controller AI Humanoid.lua": (
        "bd042330ec4155c687b98e901e6ebfaa7c0e413186c2cd23416370265265057e",
        ["CC Player/Base Controller.lua", "Cortex Command/Gold Mining.lua"],
    ),
    "Project/Cortex Command/Controller AI Rocket.lua": (
        "94d32e6e00d0065cdfd24f1c366595063986c690ac449bac1cd0ee982d50aaa9",
        ["CC Player/Base Controller.lua"],
    ),
    "Project/Cortex Command/Mecha/Controller AI Mecha.lua": (
        "7f7c5f5910fd758f6846b2e83492c3e1c28bdc61684506a1061a96ee277856b8",
        ["CC Player/Base Controller.lua"],
    ),
    "Project/Drone/Controller AI Drone.lua": (
        "e3a424d415e692ab75dc7f8b5473558ef800756a658647c0a2f6a4b2972e6dfe",
        ["CC Player/Base Controller.lua"],
    ),
}


def native_archive(folder, number, title, plate):
    """Select one previously reviewed package by release digest. Never walk a project."""
    need(folder is not None, "Select a verified native kit folder")
    path = file_in(Path(folder).absolute(), f"{number}.zip")
    need(path.is_file() and 0 < path.stat().st_size <= NATIVE_LIMIT, "Missing or oversized native kit")
    blob = path.read_bytes()
    item = dict(
        id=number,
        name=title,
        kind="native",
        entry="Recipe.lua",
        install="Use.lua",
        defaultVpm=plate["resolution"]["defaultVpm"],
        sha256=plate["sha256"],
        bytes=len(blob),
    )
    files = package_files(blob, item)
    meta = json.loads(files["recipe.json"])
    need(
        meta["engine"] == ENGINE
        and meta["collection"] == plate["collection"]
        and meta["category"] == plate["category"]
        and meta["resolution"] == plate["resolution"],
        "Native kit differs from its gallery entry",
    )
    for name, payload in files.items():
        if name in CONTROLLERS:
            sha, deps = CONTROLLERS[name]
            need(
                digest(payload) == sha and all("Project/" + dep in files for dep in deps),
                "Unexpected native controller or dependency",
            )
        elif Path(name).suffix in NATIVE_SIGNATURES and not name.endswith(".ogg"):
            need(name.startswith("Project/") and name + ".zma" in files, "Missing native asset metadata")
        else:
            validate_payload({name: payload})
    return blob, files, meta


def catalog(lib, data, output, kits=None, *, selected=None, native_kits=None, revision_bases=()):
    """Package the named, reviewed gallery entries. Never enumerate the job tree."""
    output = Path(output).absolute()
    need(not output.exists() and not output.is_symlink(), "Choose a new catalog folder")
    jobs = {r["id"]: r for r in data["events"]}
    need(len(jobs) == len(data["events"]), "Duplicate gallery event")
    ids = list(data["current"] if selected is None else selected)
    need(
        ids and len(ids) == len(set(ids)) and set(ids) <= set(data["current"]),
        "Expected current catalog IDs",
    )
    need(all(type(i) is int and i in jobs and 0 < i < 2**53 for i in ids), "Invalid recipe IDs")
    studies = any("study" in jobs[i] for i in ids)
    if studies:
        need(kits is not None, "Select a verified study kit folder")
        kits = Path(kits).absolute()
        entries, sums = study_index(kits)
    output.parent.mkdir(exist_ok=True, parents=True)
    records = []
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        dest = Path(temp) / "catalog"
        (dest / "recipes").mkdir(parents=True)
        for i in sorted(ids, key=lambda i: (0, i) if "study" in jobs[i] else (1, -i)):
            event = jobs[i]
            need(event["status"] in {"ready", "built", "verified"}, "Unreviewed recipe")
            display = data["designs"][str(event["design"])]
            title = public(display["name"], 110, "name")
            details = event.get("study")
            native = event.get("native")
            if native:
                blob, files, meta = native_archive(native_kits, i, title, native)
                need(meta["parts"] == display["parts"], "Native part count differs")
            else:
                if details:
                    files, meta, notes = study(kits, entries[title], sums, display, details["resolution"])
                else:
                    files, meta, notes = workshop(lib, i, display, event["status"])
                    if i in revision_bases:
                        # Reproduce the pinned release before appending the new operator commit.
                        files[meta["install"]] = compiler.archived_installer(
                            compiler.key(lib.read(i))
                        ).encode()
                blob = archive(i, title, files, meta, notes)
            if i not in revision_bases:
                for helper in (meta["install"], meta["entry"]):
                    body = files[helper]
                    need(
                        b"AssetPathInMontage" not in body
                        and b"GetDefaultBrushImages" not in body
                        and not (b"GetAssetsFiltered" in body and b".name==" in body.replace(b" ", b"")),
                        f"Use a UID-bound import helper for #{i}",
                    )
            relative = f"recipes/{i}.zip"
            tags = [*display["materials"], *(details["keywords"] if details else [])]
            if native:
                tags.extend([native["collection"], native["category"], *native["keywords"]])
            if details:
                tags.extend([entries[title]["id"], entries[title]["category"]])
                tags.extend(g["label"] for g in details["resolution"]["groups"])
                tags.extend(meta["anchors"])
                tags.extend(control["title"] for control in meta["controls"])
            item = {
                "id": i,
                "name": title,
                "description": public(display["description"], 1500, "description"),
                "status": event["status"],
                "interaction": public(display["mode"], 48, "interaction"),
                "tags": list(dict.fromkeys(public(s, 90, "tag") for s in tags)),
                "parts": display["parts"],
                "moving": display["moving"],
                "kind": meta["kind"],
                "defaultVpm": meta["defaultVpm"],
                "entry": meta["entry"],
                "install": meta["install"],
                "archive": relative,
                "sha256": digest(blob),
                "bytes": len(blob),
                "preview": SITE + "/views/" + event.get("pictures", display["pictures"])["small"] + ".webp",
            }
            if details:
                item["alias"] = entries[title]["id"]
            if native:
                item.update(
                    collection=native["collection"],
                    category=native["category"],
                    maker=meta["maker"],
                    publisher=meta["publisher"],
                )
            else:
                need(package_files(blob, item) == files, "Archive validation failed")
            (dest / relative).write_bytes(blob)
            records.append(item)
        payload = {
            "schema": "matterlibrary/v1",
            "engine": ENGINE,
            "version": VERSION,
            "client": {"file": "matterlibrary.py", "sha256": digest(CLI.read_bytes())},
            "count": len(records),
            "recipes": records,
        }
        validate_index(payload)
        (dest / "catalog.json").write_text(
            json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n"
        )
        shutil.copyfile(CLI, dest / "matterlibrary.py")
        dest.rename(output)
    return payload


def prepare_downloads(
    root, data, home, kits, html, *, publications=False, native_kits=None, revision_bases=()
):
    """Add source only to an explicitly requested release, using the same reviewed selection."""
    from .library import Library

    home = Path(home).expanduser().absolute()
    need(file_in(home, "factory.sqlite3").is_file(), "Supply the approved recipe library")
    lib = Library(home)
    api = root / API
    need(not native_kits or publications, "Native kits need a signed-off publication manifest")
    result = catalog(lib, data, api, kits, native_kits=native_kits, revision_bases=revision_bases)
    rows = result["recipes"]
    need({r["id"] for r in rows} == set(data["current"]), "Recipe list differs from gallery")
    for item in rows:
        photo = root / item["preview"].removeprefix(SITE + "/")
        need(photo.is_file(), "Missing recipe preview")
    need(digest((api / "matterlibrary.py").read_bytes()) == result["client"]["sha256"], "CLI changed")
    return write_access_guide(root, rows, result["client"]["sha256"], html, publications, bool(native_kits))


def write_access_guide(root, rows, client_sha, html, publications, native_kits):
    """Use the same pinned client and current catalog for full and incremental releases."""
    from html import escape

    from .log_site import ASSETS

    api = root / API
    # Keep the header and links in sync with the deployed gallery.
    icons = html[html.index('<svg aria-hidden="true" class="icons"') : html.index("</svg>") + 6]
    header = html[html.index("<header>") : html.index("</header>") + 9]
    example = next((r for r in rows if r.get("alias") == "palm"), rows[0])
    tokens = {
        "HEADER": icons + header.replace(' aria-current="page"', ""),
        "COUNT": str(len(rows)),
        "VERSION": VERSION,
        "SHA": client_sha,
        "ID": str(example["id"]),
        "NAME": escape(example["name"]),
        "QUERY": example.get("alias", str(example["id"])),
        "PREVIEW": example["preview"].removeprefix(SITE),
    }
    template = (ASSETS / "recipes.html").read_text()
    template = re.sub(
        "@IFPUBLICATIONS@(.*?)@ENDPUBLICATIONS@", r"\1" if publications else "", template, flags=re.DOTALL
    )
    page = re.sub("@([A-Z]+)@", lambda m: tokens[m[1]], template)
    if native_kits:
        page = page.replace("/api/v1/", "/api/v2/")
    (api.parent / "index.html").write_text(page)
    for ext in ("css", "js"):
        shutil.copyfile(ASSETS / ("recipes." + ext), api.parent / ("guide." + ext))
    commands = "search, show, read and get."
    git_note = ""
    if publications:
        commands = (
            "search, show, read, get, plan, stage, history, feedback and checkout. Use --maker with search."
        )
        git_note = "Read the optional git.clone (read-only Git URL), git.file (relative Git bundle) and history fields.\n"
    (root / "llms.txt").write_text(
        f"""# MatterLibrary

> Public Virtual Matter recipe source. No account needed.

- [CLI, MCP and direct download guide]({SITE}/api/)
- [Catalog]({SITE}/{API}/catalog.json)
- [Standalone Python CLI and stdio MCP server]({SITE}/{API}/matterlibrary.py)
- [Gallery]({SITE}/)

Search recipes by name, tags or description. Use the numeric id from /props/ID.
Resolve each archive relative to the catalog URL. For example {SITE}/{API}/{example["archive"]}
Check bytes and sha256 before extracting. Read README.md and recipe.json for setup.
The CLI accepts {commands}
The mcp subcommand exposes search_recipes,
get_recipe, read_recipe, plan_import and fetch_recipe. Downloads contain source for a new bake.
Call plan_import with numeric listing IDs in recipes. It uses the optional verified inventory.file
to avoid fetching ZIPs. Use object_only=true for reviewed studies to inspect options and omit demo
dependencies. Only mcp --project DIR checks a local asset root. Verify external UIDs in Studio.
{git_note}Only current reviewed entries have packages in the catalog. Demo scripts require an empty test project.
"""
    )
    if native_kits:
        llms = root / "llms.txt"
        llms.write_text(
            llms.read_text().replace("/api/v1/", "/api/v2/")
            + "\nUse the UID keys in recipe.json for asset identity. Keep .zma sidecars with the corresponding files. Never match by path. The CLI get and MCP fetch_recipe commands supply Studio sidecars. Use plan or stage to check shared UIDs and conflicting revisions before combining kits. Demo operators require an empty project.\n"
        )
    html = html.replace('data-routing="path"', 'data-routing="path" data-recipes="v1"').replace(
        "</head>",
        '  <link rel="alternate" type="application/json" title="Recipe catalog" href="/api/v1/catalog.json">\n</head>',
    )
    return html.replace("/api/v1/", "/api/v2/") if native_kits else html
