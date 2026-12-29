"""Optional private adapter to MatterBench M0's isolated VM 80 and official WASM player.

This module never contacts a hosted project. It needs the operator's installed, pinned
M0 runtime. It can only create and clean up its own new, networkless test session.
"""

from contextlib import contextmanager, suppress
import base64
import json
import math
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import time

from .compiler import verify_source, key, SCRIPTS
from .asset_uids import AUDIO_ROLES, RESOLVER, TOUCH, WORKSHOP_ROLES, sidecar, uid, workshop_install
from .design import need, digest

LAB = Path.home() / "MatterBench-M0"
SERVER = "80.0.21948"
CLIENT = "80.0.21332"
REVISION = "28152af6e6bce0e082d5e4677657c099ee5bba4a"
IMAGE = "registry.atomontage.app/atomontage-studio/release/iteration080@sha256:ee5574666b45535d542cf077e85278fc5b382c84c1dc1aca311e49658add0ab7"
MIN_BAKE = 5_000_000_000
MIN_GUEST = 3_000_000_000
# The no-player path uses one isolated 1088 MiB server with a 1920 MiB swap-inclusive
# hard cap. No browser, screenshots or video encoding are allowed in this path.
MIN_PREFAB = 3_000_000_000

PUSH = """
from pathlib import Path
import json,base64,sys,time
root=Path('/persist/Montage')
items=json.load(sys.stdin)
for rel in items:
    f=root/rel
    assert f.resolve()==f and f.is_relative_to(root) and not f.exists()
    assert f.parts[3] in ('MatterFactory','Voxels','Scenes') or f.name.endswith(('.aePrefab','.aePrefab.zma'))
    for p in reversed(f.parents):
        if not p.exists():
            p.mkdir()
            time.sleep(.45)
for rel in sorted(items,key=lambda p:(not p.endswith('.zma'),p.endswith('.aeScene'))):
    with (root/rel).open('xb') as f:
        f.write(base64.b64decode(items[rel],validate=True))
"""


def save(path, data):
    with path.open("x") as f:
        json.dump(data, f, indent=2, allow_nan=False)


def until(read, predicate, timeout, label, delay=0.28):
    end = time.monotonic() + timeout
    while True:
        item = read()
        if predicate(item):
            return item
        if time.monotonic() > end:
            raise TimeoutError(f"{label} timed out. Last state {str(item)[:200]}")
        time.sleep(delay)


def preflight(*, prefab_only=False):
    need(
        (LAB / "scripts/lab.py").is_file() and (LAB / "studio.json").is_file(),
        "The private MatterBench M0 runtime is unavailable. Use source mode or install the operator adapter.",
    )
    reserve = MIN_PREFAB if prefab_only else MIN_BAKE
    need(
        shutil.disk_usage(LAB).free > reserve,
        f"This Studio mode requires more than {reserve // 10**9} GB of free disk.",
    )
    subprocess.run(["docker", "image", "inspect", IMAGE], stdout=subprocess.DEVNULL, check=True, timeout=12)


@contextmanager
def studio(out, *, prefab_only=False):
    preflight(prefab_only=prefab_only)
    from .library import singleton

    with singleton(LAB / "local" / ".matterfactory.lock"), _studio(out) as engine:
        engine.prefab_only = prefab_only
        yield engine


@contextmanager
def _studio(out):
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    if str(LAB) not in sys.path:
        sys.path.insert(0, str(LAB))
    from scripts import lab
    from m0.vm import Engine

    need(lab.ROOT == LAB and lab.IMAGE == IMAGE, "Unexpected local Studio installation")
    session, ident = lab.scoped("mf-" + secrets.token_hex(7))
    need(not session.exists(), "Expected unused Studio session")
    relay = None
    with (out / "relay.log").open("xb") as f:
        try:
            project = lab.provision(session, ident, lab.LOCAL / "starters", web=True)
            lab.inspect_container(ident, project)
            server_hash = subprocess.check_output(
                ["docker", "exec", ident, "sha256sum", "/app/Studio"], timeout=20, text=True
            ).split()[0]
            need(server_hash == lab.LAB["server_sha256"], "Studio executable differs")
            relay = subprocess.Popen(
                [sys.executable, "-IB", str(LAB / "scripts/relay.py"), ident],
                stdout=f,
                stderr=subprocess.STDOUT,
            )
            engine = Engine(project, out, "studio")
            engine.factory_id = ident
            engine.env["HOME"] = str(session)

            def loaded():
                need(relay.poll() is None, "Studio relay closed")
                if not (project / "AGENTS.md").exists() or not (out / "relay.log").stat().st_size:
                    return False
                p = subprocess.run(
                    [
                        *engine.prefix,
                        "run-lua",
                        "return Server:GetCurrentScene() and Server:GetCurrentScene().name",
                    ],
                    cwd=project,
                    env=engine.env,
                    capture_output=True,
                    timeout=40,
                )
                return p.returncode == 0 and p.stdout.strip() == b"InitScene"

            until(loaded, bool, 130, "Studio startup", 1.3)
            info = engine.probe(require_player=False)
            need(
                info["runtime"]["hash"] == REVISION
                and info["runtime"]["version"] == SERVER
                and not info["clients"],
                "Expected pinned Studio with no players",
            )
            yield engine
        finally:
            if (session / "container.id").is_file():
                lab.stop(session, ident)
                for file in ("studio.log", "launch.json", "outcome.json"):
                    if (session / file).is_file():
                        shutil.copyfile(session / file, out / file)
                if relay:
                    with suppress(subprocess.TimeoutExpired):
                        relay.wait(timeout=6)
                    if relay.poll() is None:
                        relay.terminate()
                        relay.wait(timeout=10)
                uid = (session / "container.id").read_text().strip()
                need(re.fullmatch("[a-f0-9]{64}", uid), "Unexpected session ID")
                subprocess.run(["docker", "rm", uid], check=True, stdout=subprocess.DEVNULL, timeout=25)
                # Only this transient editor's generated working copy. Receipts stay in out.
                if (
                    session.parent == LAB / "local"
                    and session.name == ident[4:]
                    and not session.is_symlink()
                ):
                    shutil.rmtree(session)


@contextmanager
def guest(engine, out, orientation="desktop", visible=False):
    need(not getattr(engine, "prefab_only", False), "Player disabled during a server-only bake")
    need(shutil.disk_usage(out.parent).free > MIN_GUEST, "Low disk space. Stopped before launching guest.")
    from review.guest import guest as local_web, open_guest, client, sync_playwright
    from review.canvas import LAUNCH

    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    previous = engine.lua("peers", "Server:GetClients()")
    need(not previous, "Wait for the previous player to close")
    with local_web(out) as url, sync_playwright() as pw:
        browser = pw.chromium.launch(headless=not visible, args=LAUNCH)
        try:
            ctx, page = open_guest(browser, out, url, orientation)
            client(engine, page, out, [])
            page.screenshot(path=str(out / "first.png"))
            state = engine.lua(
                "player.version",
                "{runtime=AE:GetVersion(),edit=editor:inEditMode(),mobile=Client:IsMobile(),url=Client:GetMontageURL(),size={v.x,v.y}}",
                "local v=Client:GetViewportSize()",
                client=True,
            )
            need(
                state.pop("url") == url
                and state["runtime"]["version"] == CLIENT
                and state["runtime"]["hash"] == REVISION,
                "Wrong WASM client",
            )
            need(state["mobile"] == (orientation != "desktop"), "Unexpected client device mode")
            save(out / "client.json", dict(**state, browser=browser.version))
            engine.original_edit = state["edit"]
            if state["edit"]:
                engine.set_edit(False)
            # A connected peer can still have an empty canvas. Preserve the first frame.
            deadline = time.monotonic() + 70
            while "world visuals ready" not in (out / "engine.log").read_text(errors="replace").lower():
                need(time.monotonic() < deadline, "No world-ready signal from the official player")
                page.wait_for_timeout(175)
            page.screenshot(path=str(out / "first-visible.png"))
            settle(page, out / "arrival.jpg")
            yield page
        finally:
            if browser.is_connected():
                browser.close()
    until(lambda: engine.lua("peers", "Server:GetClients()"), lambda ids: not ids, 30, "Player disconnect")
    engine.peer = None


def settle(page, dest):
    need(not dest.exists(), "Preserve the previous capture")
    page.wait_for_timeout(2250)
    page.screenshot(path=str(dest), quality=94)


def push(engine, items):
    from m0.local import inspect_container

    inspect_container(engine.factory_id, engine.project)
    need(items and sum(len(b) for b in items.values()) <= 24_000_000, "Unexpected transport size")
    for rel in items:
        need(all(re.fullmatch("[A-Za-z0-9][A-Za-z0-9 ._-]*", s) for s in Path(rel).parts), "Bad asset path")
    data = {name: base64.b64encode(b).decode("ascii") for name, b in items.items()}
    subprocess.run(
        ["docker", "exec", "-i", engine.factory_id, "python3", "-I", "-c", PUSH],
        check=True,
        text=True,
        input=json.dumps(data),
        timeout=48,
    )
    for name, b in items.items():
        dest = engine.project / name
        need(not dest.is_symlink() and dest.read_bytes() == b, "Studio file transport changed " + name)


def assigned_uid(root, member, kind):
    """Read the sidecar paired with a file Studio just created, before resolving it."""
    path = root / (member + ".zma")
    need(path.resolve() == path and path.is_relative_to(root), "Unexpected sidecar location")

    def read():
        if not path.is_file() or path.stat().st_size == 0:
            return None
        need(path.resolve() == path and path.stat().st_size <= 12_000_000, "Unsafe asset metadata")
        try:
            token, actual = sidecar(path.read_bytes())
        except ValueError as exc:
            # Newly written XML can be observed before the final close tag.
            if str(exc) == "Invalid asset metadata":
                return None
            raise
        need(actual == kind, "Wrong type for asset UID " + token)
        return token

    return until(read, bool, 40, "Studio UID for " + member)


def wait_for_assets(engine, required):
    needs = ",".join(f'["{uid(k)}"]="{v}"' for k, v in required.items())
    code = (
        RESOLVER
        + f"""
local ok,why=pcall(resolveAssets,{{{needs}}})
local state=ok and "ready" or tostring(why)
"""
    )
    until(
        lambda: engine.lua("import.lookup", "state", code), lambda v: v == "ready", 45, "Studio asset UIDs"
    )


def install(engine, d, folder):
    path = verify_source(folder, d)
    files = WORKSHOP_ROLES.values()
    items = {}
    for name in files:
        p = path / name
        need(not p.is_symlink() and p.is_file() and p.stat().st_size < 250000, "Invalid package file")
        items[p.relative_to(folder / "Montage").as_posix()] = p.read_bytes()
    # Push is create-only. Read the metadata of these exact new writes once
    # to receive Studio's assigned IDs. Never search an existing world by name.
    for rel in items:
        need(not (engine.project / (rel + ".zma")).exists(), "Asset metadata already exists")
    push(engine, items)
    base = path.relative_to(folder / "Montage")
    roles = {"touch": TOUCH}
    for role, name in WORKSHOP_ROLES.items():
        kind = "AudioFile" if role in AUDIO_ROLES else "LuaFile"
        roles[role] = assigned_uid(engine.project, (base / name).as_posix(), kind)
    need(len(set(roles.values())) == len(roles), "Conflicting assigned asset UIDs")
    wait_for_assets(engine, {v: "AudioFile" if k in AUDIO_ROLES else "LuaFile" for k, v in roles.items()})
    save(engine.out / "asset-uids.json", roles)
    engine.errors()
    src = workshop_install(key(d), roles)
    state = engine.lua("attach", "(function()\n" + src + "\nend)()")
    save(engine.out / "initial.json", state)


def host(d):
    return 'local h=assert(Scene:GetObjectByName("' + key(d) + '"))\n'


def finish(engine, d):
    def trace():
        status = engine.lua("bake.progress", 'h:FindScript("MF Build"):status()', host(d))
        with (engine.out / "bake.jsonl").open("a") as f:
            f.write(json.dumps(status) + "\n")
        need(status["state"] != "failed", status.get("problem", "Bake failed"))
        engine.errors()
        return status

    done = until(trace, lambda v: v["state"] == "ready", 120, "Native geometry", 0.8)
    need(done["committed"] == done["operations"] and done["committed"] > 0, "Incomplete bake")
    return done


def persist(engine, d):
    files = engine.lua("save", f'h:FindScript("MF Build"):save("{key(d)}")', host(d), timeout=100)
    save(engine.out / "saved.json", files)
    engine.errors()
    return files


def reopen(engine, d, scene_uid, initial=False, *, label=None):
    label = label or key(d)
    scene_uid = uid(scene_uid)
    n = engine.lua("scene.count", "Server:GetSceneLoadCount()")
    if initial:
        code = (
            RESOLVER
            + f"""
local key="{scene_uid}"
local saved=resolveAssets({{[key]="Scene"}})
assert(Server:OpenScene(saved[key]))
"""
        )
    else:
        code = f'assert(Server:GetCurrentScene().id=="{scene_uid}") Server:ReloadScene()'
    engine.lua("reload", "true", code, timeout=90)
    until(
        lambda: engine.lua(
            "scene.status", '{n=Server:GetSceneLoadCount(),ok=Scene:GetObjectByName("' + label + '")~=nil}'
        ),
        lambda x: x["n"] > n and x["ok"],
        55,
        "Reload scene",
    )
    time.sleep(2.1)
    engine.errors()


def dependencies(d, files, *, label=None, legacy_demo=False):
    """Compute allowed paths independently. Never copy a project tree."""
    from .stage import stage

    label = label or key(d)
    need(re.fullmatch("MF[a-f0-9]{12}", label), "Invalid archive label")
    extras = {p["id"] for p in stage()}
    if legacy_demo:
        extras -= {"forearml", "forearmr"}
    core = {p["id"] for p in d["parts"]}
    need(not extras & core, "Reserved test part")
    expected = {n: "Voxels/" + label + " " + n.replace("_", " ") + ".am" for n in core | extras}
    expected.update(scene="Scenes/" + label + ".aeScene", prefab=f"{label}/{label}.aePrefab")
    need(files == expected, "Unexpected output paths")
    prefix = "MatterFactory/" + label + "/MF "
    body = {expected[k] for k in core} | {files["prefab"]}
    body |= {prefix + s[3:] + ".lua" for s in SCRIPTS if s != "MF Player"}
    body |= {prefix + name + ".ogg" for name in ("cue", "click", "mechanism")}
    demo = {expected[k] for k in extras} | {
        files["scene"],
        prefix + "Player.lua",
        "Voxels/Terrain/" + label + " Terrain.am",
    }
    return body, demo


def read_files(root, d, files, *, label=None, legacy_demo=False):
    import xml.etree.ElementTree as ET

    label = label or key(d)
    body, demo = dependencies(d, files, label=label, legacy_demo=legacy_demo)
    refs = {}
    data = {}
    for rel in sorted(body | demo):
        for suffix in ("", ".zma"):
            path = root / (rel + suffix)
            need(
                path.resolve() == path and path.is_file() and 0 < path.stat().st_size <= 12_000_000,
                "Missing or invalid asset " + rel,
            )
            data[rel + suffix] = path.read_bytes()
        meta = ET.fromstring(data[rel + ".zma"])
        guid = meta.findtext("id")
        need(
            meta.tag == "atomontage"
            and meta.findtext("file") == Path(rel).name
            and re.fullmatch("[a-f0-9]{32}", guid or "")
            and guid not in refs.values(),
            "Invalid sidecar " + rel,
        )
        refs[rel] = guid
    prefab = ET.fromstring(data[files["prefab"]])
    need(prefab.get("type") == "Prefab", "Missing native prefab")
    need(prefab.findtext("./Obj/Name") == label, "Wrong prefab root")
    links = {i.text for i in prefab.iter("id")}
    need({refs[s] for s in body - {files["prefab"]}} == links, "Unresolved or foreign prefab dependencies")
    need(
        len(prefab.findall('.//v[@type="VoxelData"]')) == len(d["parts"])
        and not prefab.findall('.//v[@type="Mesh"]'),
        "Unexpected physical construction",
    )
    scene = ET.fromstring(data[files["scene"]])
    known = {i.text for i in scene.iter("id")}
    need(all(refs[r] in known for r in demo - {files["scene"]}), "Missing test scene dependencies")
    return data


def package(engine, d, folder, files):
    """Keep replay files, but only duplicate the demo as a ZIP on the player path."""
    import zipfile

    body, _ = dependencies(d, files)
    data = read_files(engine.project, d, files)
    for name, payload in data.items():
        if name.startswith("MatterFactory/") and not name.endswith(".zma"):
            need((folder / "Montage" / name).read_bytes() == payload, "Source or sound differs")
    dest = engine.out / "Montage"
    dest.mkdir()
    for name, payload in data.items():
        target = dest / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(payload)
    need(read_files(dest.absolute(), d, files) == data, "Export changed native files")
    save(engine.out / "links.json", {name: digest(b) for name, b in data.items()})
    bundles = {"object": body | {r + ".zma" for r in body}}
    if not getattr(engine, "prefab_only", False):
        bundles["play"] = set(data)
    for leaf, subset in bundles.items():
        with zipfile.ZipFile(engine.out / (leaf + ".zip"), "x", compression=zipfile.ZIP_DEFLATED) as z:
            for name in sorted(subset):
                z.writestr("Montage/" + name, data[name])
        with zipfile.ZipFile(engine.out / (leaf + ".zip")) as z:
            need(z.testzip() is None, "Corrupt export")


# Keep the original primitive-centre hits and misses. If cutouts removed those
# centres, also measure rays chosen from the independently rasterized solid.
INSPECT = """
local function xyz(v) return {v.x,v.y,v.z} end
local recipe=assert(h:FindScript("MF Recipe"))
local spec=recipe:manifest()
local result={name=h.name,base=xyz(h.pos),parts={},mesh=#h:GetComponentsWithChildren("Mesh",true)}
for _,p in ipairs(spec.parts) do
  local ob=assert(h:GetChild(spec.key.." "..(p.id:gsub("_"," "))))
  local vd=assert(ob:GetComponentByType("VoxelData"))
  local rays={}
  local hits=0
  local function at(v) return h:LocalToWorld(v) end
  local function probe(c,i)
    local a,b=at(c+Vec3(0,0,3.8)),at(c-Vec3(0,0,3.8))
    local hit=Cast:Ray(a,b-a):Force(ob):WithMaterial():WithColor():Run()
    local found=hit and hit.obj==ob or false
    if found then hits=hits+1 end
    rays[#rays+1]={brush=i,source=i and "centre" or "section",a=xyz(a),b=xyz(b),
      hit=found,position=hit and xyz(hit.pos),material=hit and hit.material}
  end
  for i=#p.brushes,1,-1 do
    local brush=p.brushes[i]
    if brush[2]~="cut" then
      local c=Vec3(brush[4],brush[5],brush[6])
      if brush[1]=="rod" or brush[1]=="bar" then c=(c+Vec3(brush[7],brush[8],brush[9]))*.5 end
      probe(c,i)
      if #rays>=10 or hits>=4 then break end
    end
  end
  if hits<4 then
    for _,v in ipairs(sections[p.id]) do
      probe(Vec3(v[1],v[2],0))
      if hits>=4 then break end
    end
  end
  result.parts[#result.parts+1]={id=p.id,position=xyz(ob.pos),localPos=xyz(ob.localPos),
    editable=vd.editable and vd.data.isEditable,occupied=vd.data.hasAnyVoxels,volume=vd.data.volume,
    saved=ob.save and vd.save,scale=ob.scale,vpm=1/(vd.data.voxelSize*ob.scale),hits=hits,rays=rays}
end
"""


def inspect_geometry(engine, d, filename, setup=None):
    import math
    from .compiler import literal
    from .inspection import ray_targets

    program = (setup or host(d)) + "local sections=" + literal(ray_targets(d)) + "\n" + INSPECT
    obs = engine.lua("native.inspect", "result", program)
    save(engine.out / filename, obs)
    need(obs["mesh"] == 0 and len(obs["parts"]) == len(d["parts"]), "Unexpected mesh or part count")
    for p, item in zip(d["parts"], obs["parts"], strict=True):
        need(
            p["id"] == item["id"] and item["occupied"] and item["editable"] and item["volume"] > 0,
            "Missing editable geometry for " + p["id"],
        )
        need(
            math.dist(p["pivot"], item["localPos"]) < 0.006 and abs(item["vpm"] - 128) < 0.01,
            "Wrong part frame for " + p["id"],
        )
        need(item["hits"] > 0, "No native solid ray for " + p["id"])
    return obs


CORE_PROBE = """
assert(h.name=="Factory Copy")
local rig=assert(h:FindScript("MF Rig"))
assert(rig:interact("reset",true,0,0))
rig:drive(0,0,0,0,10)
assert(not MFDepth)
MFDepth={rows={},committed=0}
local function probe(i)
    if not targets[i] then MFDepth.done=true return end
    local test=targets[i]
    local obj=assert(rig.bodies[test.part])
    local v=test.point
    local pos=h:LocalToWorld(Vec3(v[1],v[2],v[3]))
    local row={material=test.material,part=test.part,at={pos.x,pos.y,pos.z}}
    MFDepth.rows[i]=row
    Vox:Remove(Box(pos,Vec3(.016,.016,.016))):Force(obj)
        :CountMaterial(test.materials)
        :OnError(function(reason) row.reason=tostring(reason) end)
        :OnFinished(function(stats,_,status)
            row.status=status
            row.stats=stats or {}
            row.amount=stats and stats[test.material] or 0
            MFDepth.committed=i
            probe(i+1)
        end):Run()
end
probe(1)
"""


def inspect_interiors(engine, d, src):
    """Sample only the temporary duplicate, after saving and testing its movement."""
    from .compiler import literal
    from .inspection import core_targets
    from .materials import COUNT_ALL, compare, targets as inventory_targets

    bodies = inventory_targets(d)
    declared = {p["part"]: p["materials"] for p in bodies}
    targets = core_targets(d)
    for t in targets:
        t["materials"] = declared[t["part"]]
    # Reset even a very thin assembly with no safe depth samples. The inventory
    # boxes are expressed in the common rest frame.
    setup = src + "local targets=" + literal(targets) + "\n" + CORE_PROBE
    engine.lua("core.begin", "true", setup)
    trace = until(
        lambda: engine.lua("core.progress", "MFDepth"), lambda x: x.get("done"), 35, "Core sampling"
    )
    rows = trace["rows"] or []
    matched = sum(
        r.get("status") == "success"
        and r.get("amount", 0) > 0
        and (r["part"], r["material"]) == (t["part"], t["material"])
        for r, t in zip(rows, targets)
    )
    save(engine.out / "interiors.json", dict(targets=targets, observed=rows, matched=matched))
    need(
        len(rows) == matched == len(targets), "A native material sample differs from the intended interior"
    )
    setup = src + "local items=" + literal(bodies) + "\n" + COUNT_ALL
    engine.lua("material.begin", "true", setup)
    full = until(
        lambda: engine.lua("material.progress", "MFCount"), lambda x: x.get("done"), 45, "Full part count"
    )
    save(engine.out / "removed.json", dict(targets=bodies, trace=full))
    result = compare(d, engine.out.parent / "inspection", full["rows"], rows)
    save(engine.out / "composition.json", result)
    summary = result["summary"]
    need(not summary["missing"], "Missing native materials " + str(summary["missing"])[:180])
    return dict(
        matched=matched, tested=len(targets), materials=sorted({t["material"] for t in targets})
    ), summary


def check_timeline(d, active):
    """Require the commanded endpoints and measured joint transforms."""
    trace = active["timeline"]
    frames = trace["frames"]
    mode = d["mode"]
    need(mode == active["mode"], "Unexpected control mode")
    if "cart" in d:
        from .cart import validate

        validate(d, active)
        return
    if mode in ("latch", "spring", "index"):
        need(frames >= 80 and trace["step"] * frames * d["rate"] >= 1 - 1e-7, "Incomplete cycle")
    else:
        need(trace["total"] == frames == 61, "Incomplete drive test")
    if "sight" in d:
        from .sight import validate

        validate(d, active)
        return
    if "sorter" in d:
        from .sorter import validate

        validate(d, active)
        return
    if mode == "ride":
        need(active["mounted"] and active["travel"] > 0.1, "Inactive copy")
    elif mode == "index":
        need(
            trace["total"] == frames * 4
            and trace["stops"] == [1, 2, 3, 0]
            and abs(active["spin"] - math.pi / 2) < 1e-6
            and active["slot"] == 1,
            "Incomplete four-position cycle",
        )
    elif mode in ("latch", "spring"):
        need(
            trace["total"] == frames * 2
            and abs(active["amount"] - 1) < 1e-6
            and abs(trace["closed"]) < 1e-6
            and trace["maxFraction"] < 1e-6,
            "Incomplete return stroke",
        )
        need(
            trace["maxDistance"] < 0.0001 and trace["maxAxis"] < 0.0001,
            "Native joints departed from the commanded stroke",
        )
    else:
        need(active["amount"] > 0.01, "Inactive copy")


def duplicate(engine, d, prefab_uid):
    """Exercise an independent prefab instance without the demo pad or old controller."""
    from . import walls

    label = key(d)
    setup = (
        RESOLVER
        + f"""
local key="{uid(prefab_uid)}"
local a=resolveAssets({{[key]="Prefab"}})[key]
local h=assert(Server:InsertPrefab(a,"Factory Copy",false))
h.pos=Vec3(4,20,-3)
h.rot=Quat.identity
"""
    )
    engine.lua("prefab.insert", "h.name", setup)
    src = 'local h=assert(Scene:GetObjectByName("Factory Copy"))\n'
    time.sleep(2.2)
    at_rest = inspect_geometry(engine, d, "copy.json", src)
    need(at_rest["base"] == [4, 20, -3], "Copy lost its placement")
    readings = walls.inspect(engine, d, src)
    from .design import HERE

    probe, invocation = (
        ("sorter.lua", "probeSorter(r,other,false)")
        if "sorter" in d
        else ("native_motion.lua", "probeCopy(r,other)")
    )
    if "sight" in d:
        probe, invocation = "sight.lua", "probeSight(r,other,false)"
    if "cart" in d:
        probe, invocation = "cart.lua", "probeCart(r,other,false)"
    test = (
        src + (HERE / "checks" / probe).read_text() + "\n"
        'local r=assert(h:FindScript("MF Rig"))\n'
        f'local other=Scene:GetObjectByName("{label}"):FindScript("MF Rig")\n'
        f"local measured={invocation}\n"
    )
    if "alignment" in d:
        from .alignment import exercises
        from .compiler import literal

        test += (HERE / "checks/outcomes.lua").read_text()
        test += "\nmeasured.alignment=challengeProof(r,other," + literal(exercises(d)) + ",false)\n"
    active = engine.lua("prefab.api", "measured", test)
    active["walls"] = readings
    save(engine.out / "copy-movement.json", active)
    need(active["close"] and not active["far"] and active["independent"], "Copy range or isolation failed")
    need(active["cue"], "Object rejected its cue input")
    for part in d["parts"]:
        peak = active["motion"][part["id"]]
        if part["drive"][0] == "fixed":
            need(peak < 1e-8, "Unexpected body movement")
        else:
            need(peak > 1e-10, "No native motion from " + part["id"])
    check_timeline(d, active)
    if "sight" in d:
        from .sightlines import inspect as sight_lines

        active["optical"] = sight_lines(engine, d, src)
    active["cores"], active["composition"] = inspect_interiors(engine, d, src)
    engine.lua("prefab.release", "true", src + "Scene:DestroyObject(h)")
    engine.errors()
    return active


def proof_run(engine, d, folder, clients, record=True, progress=None):
    """Return results only after source, geometry, duplication and guest checks."""
    from .player import Probe, film

    if progress is None:

        def progress(msg):
            pass

    out = engine.out
    prefab_only = getattr(engine, "prefab_only", False)
    if prefab_only:
        need(not clients and not record, "A prefab-only session must stay headless")
    progress("Importing Lua and sound")
    install(engine, d, folder)
    progress("Baking native parts")
    baked = finish(engine, d)
    files = persist(engine, d)
    progress("Reloading and checking geometry")
    dependencies(d, files)
    reopen(engine, d, assigned_uid(engine.project, files["scene"], "Scene"))
    package(engine, d, folder, files)
    inspected = inspect_geometry(engine, d, "native.json")
    copy = duplicate(engine, d, assigned_uid(engine.project, files["prefab"], "Prefab"))
    result = dict(
        prefab_only=prefab_only,
        bake=baked,
        native=len(inspected["parts"]),
        mesh=inspected["mesh"],
        rays=sum(i["hits"] for i in inspected["parts"]),
        duplicate=True,
        motion=copy["motion"],
        timeline=copy["timeline"],
        cores=copy["cores"],
        walls=copy["walls"],
        alignment=copy.get("alignment"),
        sorter=copy.get("sorter"),
        sight=copy.get("sight"),
        optical=copy.get("optical"),
        cart=copy.get("cart"),
        composition=copy["composition"],
        clients={},
        failures={},
    )
    for orientation in clients:
        progress("Testing " + orientation)
        area = out / orientation
        try:
            with guest(engine, area, orientation) as page:
                probe = Probe(engine, page, d, area, orientation != "desktop")
                result["clients"][orientation] = probe.exercise()
                if record and orientation == "desktop":
                    need(shutil.disk_usage(out).free > MIN_GUEST, "Low disk space before recording")
                    progress("Recording motion")
                    result["clip"] = film(page, d, out / "clip")
                    engine.errors()
        except Exception as exc:
            result["failures"][orientation] = str(exc)[:780]
            if engine.uncertain:
                break
    result["verified"] = (
        set(result["clients"]) == {"desktop", "portrait", "landscape"}
        and not result["failures"]
        and all(c and all(c.values()) for c in result["clients"].values())
    )
    save(out / "results.json", result)
    return result


def bake(d, folder, out, clients=("desktop", "portrait", "landscape"), record=True, progress=None):
    if progress:
        progress("Starting isolated Studio")
    with studio(out) as engine:
        return proof_run(engine, d, folder, clients, record, progress)


def prefab(d, folder, out, progress):
    """Build and re-open a reusable object. Guest controls and sound remain untested."""
    progress("Starting isolated server without a player")
    with studio(out, prefab_only=True) as engine:

        def guarded(stage):
            need(shutil.disk_usage(out).free > 2_000_000_000, "Low disk during server bake")
            progress(stage)

        return proof_run(engine, d, folder, (), False, guarded)


def replay_files(d, folder, archive, receipt):
    """Trust only the compiled and baked bytes pinned in the operator's library.

    Never read the authority to execute code from a downloaded package. An older
    compiler may have produced the asset, so its label and captured hashes matter.
    """
    from .design import check, encode

    label = receipt["key"]
    need(re.fullmatch("MF[a-f0-9]{12}", label), "Invalid archive label")
    need(receipt["design_sha256"] == digest(encode(check(d))), "Recipe differs from library")
    link_bytes = (archive / "links.json").read_bytes()
    need(digest(link_bytes) == receipt["links_sha256"], "Native receipt has changed")
    files = json.loads((archive / "saved.json").read_text())
    pins = json.loads(link_bytes)
    # Older pinned demonstration scenes used one-piece arms. The receipt,
    # never the project or the incoming file list, determines the allowed layout.
    legacy_demo = f"Voxels/{label} forearmr.am" not in pins
    data = read_files((archive / "Montage").absolute(), d, files, label=label, legacy_demo=legacy_demo)
    need(pins == {name: digest(b) for name, b in data.items()}, "Archive integrity check failed")
    for rel, b in data.items():
        if rel.endswith(".lua") or rel.endswith(".ogg"):
            source = folder / "Montage" / rel
            need(
                source.resolve() == source.absolute()
                and source.read_bytes() == b
                and receipt["files"]["Montage/" + rel] == digest(b),
                "Archive scripts or SFX changed",
            )
    return data


def replay(d, folder, archive, out, *, receipt, visible=True, timeout=1800, stop=None):
    """Re-import saved files in a fresh test project. The installed player remains private."""
    data = replay_files(d, folder, archive, receipt)
    label = receipt["key"]
    with studio(out) as e:
        push(e, data)
        files = json.loads((archive / "saved.json").read_text())
        scene_uid, kind = sidecar(data[files["scene"] + ".zma"])
        need(kind == "Scene", "Expected saved scene UID")
        wait_for_assets(e, {scene_uid: "Scene"})
        reopen(e, d, scene_uid, initial=True, label=label)
        inspect_geometry(e, d, "replay.json", f'local h=assert(Scene:GetObjectByName("{label}"))\n')
        with guest(e, out / "desktop", visible=visible) as page:
            if visible:
                end = time.monotonic() + timeout
                while not page.is_closed() and time.monotonic() < end and not (stop and stop.is_set()):
                    try:
                        page.wait_for_timeout(200)
                    except Exception:
                        if not page.is_closed():
                            raise
                        break
            else:
                from .player import Probe

                return Probe(e, page, d, out / "desktop", label=label).exercise()
