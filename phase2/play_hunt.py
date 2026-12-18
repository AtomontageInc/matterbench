"""Replay both players of a saved E03, E04 or E05 hunt using reviewed public files.

The game gets two disposable Chromium contexts, original static files and
the registered loopback relay. No login or game installation is needed.
Use --interactive to play with the regular game clock in two windows.
"""

from __future__ import annotations

import argparse
from contextlib import ExitStack
import hashlib
from pathlib import Path
import runpy
import sys
import time
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
AUDIT = runpy.run_path(str(HERE / "audit_results.py"))
check, read, digest = (AUDIT[k] for k in ("check", "read", "digest"))
REG = HERE / "registration-voxel"

# The test time source affects animation callbacks only. Messages arrive in real time.
CLOCK = """(() => {
 let t, id=0;
 const native=performance.now.bind(performance), wait=new Map();
 Object.defineProperty(performance,'now',{configurable:true,value:()=>t??native()});
 window.requestAnimationFrame=cb=>{wait.set(++id,cb);return id};
 window.cancelAnimationFrame=key=>wait.delete(key);
 window.stepHunt=ms=>{
   t=(t??native())+ms;
   const pending=Array.from(wait.values());
   wait.clear();
   for(const cb of pending) cb(t);
 };
})()"""
STATE = """() => {
 const {team:t,player:p,treasure:a,party,camera}=window.valFiora;
 const partner=party?.partner;
 const peer={};
 if(partner){
   const v=partner.position.clone(); v.y+=1.02; v.project(camera);
   let active=0;
   partner.traverseVisible(o=>{if(o.isMesh)active++});
   Object.assign(peer,{x_peer:partner.position.x,z_peer:partner.position.z,
      rx:t.remote?.x,rz:t.remote?.z,active,visible:partner.visible,
      in_frame:Math.max(Math.abs(v.x),Math.abs(v.y),Math.abs(v.z))<=1});
 }
 return {role:t.role+1,count:t.count,mask:t.mask,paired:Boolean(t.peer),
         visible_count:parseInt(document.querySelector('#score').textContent,10),
         seal:a.seal.visible,x:p.x,z:p.z,...peer};
}"""
TYPES = {
    "index.html": "text/html; charset=utf-8",
    "village.js": "text/javascript",
    "hunt.css": "text/css",
    "game.js": "text/javascript",
    "alder.js": "text/javascript",
}


ALDERSEE = """() => {
 const {hunt:h,player:p,scene}=window.alder;
 const val=id=>document.getElementById(id);
 const seen=id=>{const el=val(id),b=el.getBoundingClientRect();
 return el.checkVisibility() && b.width>0&&b.height>0&&b.bottom>0&&b.right>0&&b.left<innerWidth&&b.top<innerHeight;};
 const x=h.finds[0].mesh.matrixWorld.elements, y=h.finds[1].mesh.matrixWorld.elements;
 const tally=seen("tally")?Number.parseInt(val("tally").textContent,10):-1;
 return {role:h.role+1,count:h.mask===3?2:h.mask?1:0,mask:h.mask,paired:Boolean(h.peer&&h.peer.role!==h.role),
   visible_count:tally,x:p.position.x,z:p.position.z,round:h.round,
   button:seen("gather"),again:seen("handoff")&&val("passText").textContent==="Replay",
   complete:seen("objective")&&val("objective").textContent.includes("Both found!"),
   crown:Boolean(scene.getObjectByName("Twin Lights • fountain crown")?.visible),
   sun_x:x[12],sun_z:x[14],moon_x:y[12],moon_z:y[14]};
}"""


ALDERBECK = """() => {
 const {hunt:h, player:p, relics:r, explorers, partner, camera}=window.town;
 const score=document.querySelector('#total');
 const avatar=explorers?.[1-h.role]?.root;
 const peer={};
 if(avatar){
   const v=avatar.position.clone(); v.y+=1.02; v.project(camera);
   let active=0;
   avatar.traverseVisible(o=>{if(o.isMesh)active++});
   Object.assign(peer,{x_peer:avatar.position.x,z_peer:avatar.position.z,
      rx:partner.x,rz:partner.z,active,visible:avatar.visible,
      in_frame:Math.max(Math.abs(v.x),Math.abs(v.y),Math.abs(v.z))<=1});
 }
 return {...peer,
   role:h.role+1,count:h.progress,mask:h.bits,paired:h.paired,x:p.x,z:p.z,
   visible_count:score.getClientRects().length?parseInt(score.textContent,10):-1,
   round:h.round,vote:h.votes,crown:r.crown.visible,
   sun_socket:r.sockets[0].visible,moon_socket:r.sockets[1].visible
 };
}"""
RENDERED = """async () => {
 const ctx=document.querySelector('canvas').getContext('webgl2');
 const sync=ctx.fenceSync(ctx.SYNC_GPU_COMMANDS_COMPLETE,0);
 ctx.flush();
 try {
  for(let i=0;i<2000;i++){
   const ready=ctx.clientWaitSync(sync,0,0);
   if(ready===ctx.ALREADY_SIGNALED||ready===ctx.CONDITION_SATISFIED)return;
   if(ready===ctx.WAIT_FAILED)throw Error('GPU fence failed');
   await new Promise(resolve=>setTimeout(resolve,5));
  }
  throw Error('Timed out waiting for a rendered view');
 } finally {ctx.deleteSync(sync)}
}"""
HUNTS = {("e03", i): "hunt" for i in range(7, 11)}
HUNTS["e04", 7] = "hunt-c"
HUNTS["e04", 8] = "hunt"
HUNTS["e04", 9] = "hunt"
HUNTS["e04", 10] = "hunt"
HUNTS["e05", 7] = "hunt"


def schedule(tracks, expected, slot="e03"):
    """Use each page's own frame boundaries to preserve the order of the two players."""
    labels = [r["stage"] for r in expected]
    last = "vote-2" if slot == "e04" else "collect-2"
    controls = {"#collect", "#again"} if slot == "e04" else {"#collect"}
    if slot == "e05":
        last, controls = "replay", {"#gather", "#handoff"}
    check(
        len(labels) == len(set(labels)) and labels[0] == "start" and labels[-1] == last,
        "Wrong stages",
    )
    check(len(tracks) == 2, "Two players required")
    plan = {key: [] for key in labels}
    for player, entries in enumerate(tracks):
        seen, pending = [], []
        for e in entries:
            if "stick" in e or "touch" in e:
                check("stick" in e or e.get("control") in controls, "Unexpected touch")
                pending.append((player, e))
            if "tag" in e:
                tag = e["tag"]
                check(tag in plan, "Unknown stop")
                seen.append(tag)
                plan[tag].extend(pending)
                pending = []
        check(not pending and labels == seen, "Mismatched checkpoints")
    for tag, events in plan.items():
        check(len({i for i, _ in events}) <= 1, "Simultaneous guest motion is not supported")
        if tag == "replay" and slot == "e05":
            check(
                len(events) == 1
                and events[0][0] == 0
                and "touch" in events[0][1]
                and events[0][1].get("control") == "#handoff",
                "Wrong replay control",
            )
        elif tag in {"collect-1", "collect-2", "vote-1", "vote-2"}:
            control = "#again" if tag.startswith("vote-") else "#collect"
            if slot == "e05":
                check(tag.startswith("collect-"), "Unexpected vote")
                control = "#gather"
            check(
                len(events) == 1
                and events[0][0] + 1 == int(tag[-1])
                and "touch" in events[0][1]
                and events[0][1].get("control") == control,
                "Wrong collector",
            )
        else:
            check(all("stick" in e for _, e in events), "Unexpected pickup")
    return plan


def inputs(folder, archive=None, turn=7, slot="e03"):
    files = AUDIT["manifest"](folder, False)
    doc = read(folder / "result.json")
    check(doc["protocol"] == AUDIT["VOXEL"] and doc["kind"] == "three", "Wrong environment")
    check(doc["slot"] == slot and doc["turn"] == turn and (slot, turn) in HUNTS, "Wrong application")
    check(digest(REG / "protocol.json") == AUDIT["VOXEL"], "Protocol digest")
    check(digest(REG / "relay.py") == read(REG / "protocol.json")["checksums"]["relay.py"], "Relay digest")
    archive = archive or folder / "source.zip"
    check(archive.is_file() and not archive.is_symlink(), "Supply the reviewed source.zip with --archive")
    check(digest(archive) == doc["source_sha256"] == files["source.zip"], "Different source archive")
    index = read(folder / "source.json")
    assets = {}
    with ZipFile(archive) as package:
        check(sorted(package.namelist()) == sorted(index), "Duplicate or missing ZIP entry")
        module = "game.js" if slot == "e04" else "village.js"
        names = ("index.html", "alder.js") if slot == "e05" else ("index.html", module, "hunt.css")
        for key in names:
            path = "dist/" + key
            info = package.getinfo(path)
            check(info.file_size == index[path]["bytes"] < 25 * 1024**2, path)
            chunk = package.read(info)
            check(hashlib.sha256(chunk).hexdigest() == index[path]["sha256"], path)
            assets[key] = chunk
    attempt = folder / HUNTS[slot, turn]
    tracks = [read(attempt / f"player-{i}/events.json") for i in [1, 2]]
    expected = read(attempt / "pair.json")["readings"]
    schedule(tracks, expected, slot)
    return assets, tracks, expected


def launch(playwright, stack, room, assets, interactive, software, metal=False):
    flags = ["--disable-background-networking"]
    if software:
        flags.extend(["--enable-unsafe-swiftshader", "--use-angle=swiftshader"])
    elif metal:
        check(sys.platform == "darwin", "Use --metal only on macOS")
        flags.extend(["--enable-gpu", "--use-angle=metal"])
    browser = playwright.chromium.launch(headless=not interactive, chromium_sandbox=True, args=flags)
    stack.callback(browser.close)
    csp = (
        "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
        f"connect-src {room.ws}; img-src 'self' data:; object-src 'none'; base-uri 'none'; "
        "frame-ancestors 'none'; frame-src 'none'; form-action 'none'; worker-src 'none'"
    )

    def serve(route):
        req = route.request
        prefix = room.origin + "/"
        item = req.url.removeprefix(prefix) or "index.html"
        if req.method != "GET" or not req.url.startswith(prefix) or item not in assets:
            return route.abort()
        route.fulfill(
            status=200,
            body=assets[item],
            content_type=TYPES[item],
            headers={
                "Cache-Control": "no-store",
                "Content-Security-Policy": csp,
                "Referrer-Policy": "no-referrer",
            },
        )

    def grant(sock):
        if sock.url == room.ws:
            sock.connect_to_server()
        else:
            sock.close()

    pages = []
    for w, h in [(390, 844), (844, 390)]:
        ctx = browser.new_context(
            viewport={"width": w, "height": h},
            device_scale_factor=1,
            user_agent=playwright.devices["Pixel 7"]["user_agent"],
            is_mobile=True,
            has_touch=True,
            accept_downloads=False,
            service_workers="block",
        )
        ctx.route("**/*", serve)
        ctx.route_web_socket("**/*", grant)
        page = ctx.new_page()
        page.on("popup", lambda p: p.close())
        page.on("dialog", lambda dialog: dialog.dismiss())
        if not interactive:
            page.add_init_script(CLOCK)
        page.goto(room.origin + "/", wait_until="load", timeout=60000)
        page.locator("canvas").first.wait_for(timeout=45000)
        pages.append(page)
    deadline = time.monotonic() + 25
    while room.stats()["clients"] != 2 and time.monotonic() < deadline:
        pages[0].wait_for_timeout(100)
    check(room.stats()["clients"] == 2, "The local relay needs two connections")
    return pages


def replay(pages, tracks, expected, slot="e03"):
    alder = slot == "e04"
    twins = slot == "e05"

    def tick(ms):
        if alder or twins:
            for page in pages:
                page.evaluate(RENDERED)
        for p in pages:
            p.evaluate("ms=>window.stepHunt(ms)", ms)

    def settle(ms):
        for _ in range(4):
            pages[0].wait_for_timeout(85)
            tick(ms / 4)

    def sample(label):
        probe = ALDERSEE if twins else ALDERBECK if alder else STATE
        actual = [p.evaluate(probe) for p in pages]
        reference = next(row for row in expected if row["stage"] == label)
        print(
            label,
            "scores",
            [a["visible_count"] for a in actual],
            "positions",
            [(round(a["x"], 2), round(a["z"], 2)) for a in actual],
            flush=True,
        )
        for key, observed in zip(("one", "two"), actual, strict=True):
            target_fields = ["role", "count", "mask", "paired", "visible_count", "x", "z"]
            if twins:
                target_fields.extend(
                    ["round", "button", "again", "complete", "crown", "sun_x", "sun_z", "moon_x", "moon_z"]
                )
            else:
                target_fields.extend(
                    ["round", "vote", "crown", "sun_socket", "moon_socket"] if alder else ["seal"]
                )
            if label.startswith("peer-") and key == ("two" if int(label[-1]) <= 2 else "one"):
                target_fields.extend(["x_peer", "z_peer", "rx", "rz", "active", "visible", "in_frame"])
            for field in target_fields:
                check(field in observed, f"{label} {key} missing {field}")
                target, value = reference[key][field], observed[field]
                same = (
                    abs(target - value) < 0.10
                    if field in ("x", "z", "x_peer", "z_peer", "rx", "rz")
                    else value == target
                )
                check(same, f"{label} {key} {field} expected {target}, observed {value}")

    def drag(p, entry):
        x, y, u, v = entry["stick"]
        left = entry["held_ms"]
        check(0 < left < 15000, "Invalid touch duration")
        session = p.context.new_cdp_session(p)

        def send(name, points):
            session.send("Input.dispatchTouchEvent", dict(type=name, touchPoints=points))

        try:
            send("touchStart", [dict(x=x, y=y, id=1, force=0.78, radiusX=3, radiusY=3)])
            send("touchMove", [dict(x=u, y=v, id=1, force=0.78, radiusX=3, radiusY=3)])
            p.wait_for_timeout(54)
            while left > 0.001:
                dt = min(left, 86 if alder or twins else 230)
                tick(dt)
                left -= dt
            send("touchEnd", [])
        finally:
            session.detach()
        tick(31)

    tick(16.666667)
    tick(16.666667)
    settle(500)
    for tag, events in schedule(tracks, expected, slot).items():
        for player, entry in events:
            if "stick" in entry:
                drag(pages[player], entry)
            else:
                pages[player].touchscreen.tap(*entry["touch"])
        delay = (
            1290
            if tag.startswith("peer-")
            else 1490
            if tag.startswith("collect-")
            else 2200
            if tag == "linked"
            else 860
        )
        if alder:
            delay = {
                "start": 1600,
                "collect-1": 2070,
                "collect-2": 2070,
                "vote-1": 1390,
                "vote-2": 1390,
            }.get(tag, delay)
        if twins:
            delay = {
                "start": 2260,
                "linked": 2800,
                "collect-1": 2070,
                "collect-2": 2070,
                "collect-1-settled": 2260,
                "collect-2-settled": 2260,
                "crown": 2220,
                "replay": 2120,
            }.get(tag, delay)
        settle(delay)
        sample(tag)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--slot",
        choices=("e03", "e04", "e05"),
        default="e03",
        help="E03 Val Fiora, E04 Alderbeck or E05 Aldersee",
    )
    available = sorted({n for _, n in HUNTS})
    parser.add_argument(
        "--turn", type=int, default=7, choices=available, help="Saved request to replay (default 7)"
    )
    parser.add_argument("--archive", type=Path, help="Local copy of the matching Three.js source ZIP")
    parser.add_argument("--interactive", action="store_true")
    renderers = parser.add_mutually_exclusive_group()
    renderers.add_argument("--software", action="store_true", help="Use Chromium's software WebGL backend")
    renderers.add_argument(
        "--metal", action="store_true", help="Use ANGLE Metal for the additional macOS observation"
    )
    parser.add_argument("--check-only", action="store_true", help="Verify files without running game code")
    args = parser.parse_args()
    folder = HERE / f"results/{args.slot}/{args.turn:02d}/three"
    if (args.slot, args.turn) not in HUNTS or not (folder / "result.json").is_file():
        parser.error("No verified two-player replay for this request")
    assets, tracks, expected = inputs(folder, args.archive, args.turn, args.slot)
    if args.check_only:
        print(f"Checked the relay, source archive, {len(assets)} static files and paired observations.")
        return
    from playwright.sync_api import Error, sync_playwright

    room_type = runpy.run_path(str(REG / "relay.py"))["Room"]
    with ExitStack() as stack:
        room = room_type()
        stack.callback(room.close)
        pw = stack.enter_context(sync_playwright())
        pages = launch(pw, stack, room, assets, args.interactive, args.software, args.metal)
        if args.interactive:
            print("Both players connected. Close a game window to finish.", flush=True)
            try:
                while not any(p.is_closed() for p in pages):
                    pages[0].wait_for_timeout(240)
            except Error:
                if not any(p.is_closed() for p in pages):
                    raise
        else:
            replay(pages, tracks, expected, args.slot)
            print(f"Both new players agreed with all {len(expected)} observed states.", room.stats())


if __name__ == "__main__":
    main()
