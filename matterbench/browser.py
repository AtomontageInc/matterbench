"""Externally driven input tests. The page sees bounded scene data, never tests or answers."""

import io
import json
import os
import statistics
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

from PIL import Image, ImageStat, ImageChops
from playwright.sync_api import sync_playwright

from .core import encode, write
from .world import assets, validate

BASE = "https://player.invalid/"
SIZE = {"width": 960, "height": 600}
# Read live object transforms, material colors and actual UI text, never an author's status fields.
READ = """() => {
 const {player,peer,roles,train,sun}=runtime, p=o=>o.position.toArray();
 return {pos:p(player),peer:peer.visible?p(peer):null,
   light:(roles.beam||[]).map(b=>[b.rotation.y,b.visible,b.position.y,b.children[0].material.color.getHexString(),b.children[0].scale.x]),
   car:(roles.train||[]).length?p(train):null,npcs:(roles.npc||[]).map(p),
   gems:(roles.gold||[]).map(o=>o.visible),sun:sun.intensity,
   text:document.querySelector('#state').textContent};
}"""


def variation(png):
    with Image.open(io.BytesIO(png)) as im:
        im = im.convert("RGB").resize((96, 60))
        return round(max(ImageStat.Stat(im).stddev), 3)


def descent_trace(positions, floors):
    """Supported descent v2. Reaching a low coordinate alone cannot establish motion."""
    if len(positions) != 13:
        raise ValueError("Need the spawn and twelve forward observations")
    support = [
        any(
            abs(x - p[1]) <= p[4] / 2 + 0.015
            and abs(z - p[3]) <= p[6] / 2 + 0.015
            and abs(y - (p[2] + p[5] / 2)) < 0.05
            for p in floors
        )
        for x, y, z in positions
    ]
    start, end = positions[0], positions[-1]
    moved = [(a, b) for a, b in zip(positions, positions[1:]) if a != b]
    walking = all(
        abs(b[0] - a[0]) < 1e-6 and abs(a[2] - b[2] - 0.5) < 1e-6 and abs(a[1] - b[1]) < 0.305
        for a, b in moved
    )
    drop = start[1] - end[1]
    surface = abs(start[1]) < 0.05
    return {
        "rule": "supported-v2",
        "positions": positions,
        "support": support,
        "surface": surface,
        "moves": len(moved),
        "step_sizes_valid": walking,
        "drop_m": drop,
        "endpoint_only": end[1] <= -2,
        "passed": surface and all(support) and bool(moved) and walking and drop >= 2,
    }


def peer_move(record):
    """A changed local position must also replace the old position at the other client."""
    origin, target = record["from"], record["to"]
    return (
        record["seen_before"] == origin
        and record["seen_after"] == target
        and (origin[0], origin[2]) != (target[0], target[2])
    )


class Probe:
    def __init__(self, page, folder):
        self.p = page
        self.folder = folder
        self.trace = []
        self.results = {}
        self.sync = []
        self.beacon = None
        self.descent = None
        self.peer_motion = None

    def descend(self, start):
        points = [start] + [self.keys("w")["pos"] for _ in range(12)]
        self.descent = d = descent_trace(points, self.p.evaluate("runtime.floors"))
        self.check(
            "descend",
            d["passed"],
            f"Supported descent v2. W ×12: {start} → {points[-1]}. "
            f"Surface start: {d['surface']}. Supported positions: {sum(d['support'])}/13. "
            f"Valid step sizes: {d['step_sizes_valid']}. Moves: {d['moves']}. Drop: {d['drop_m']:g} m.",
        )

    def observe(self, action, page=None):
        s = (page or self.p).evaluate(READ)
        self.trace.append({"action": action, "client": 2 if page and page != self.p else 1, **s})
        return s

    def keys(self, keys, page=None):
        for k in keys:
            (page or self.p).keyboard.press(k)
        return self.observe(keys, page)

    def advance(self, seconds):
        self.p.evaluate("d=>{runtime.tick(d);runtime.render()}", seconds)
        return self.observe(f"advance {seconds}s")

    def capture(self, name, view=None):
        self.p.evaluate("v=>{if(v)runtime.setView(v);runtime.render()}", view)
        data = self.p.screenshot(type="png")
        write(self.folder / (name + ".png"), data)
        return variation(data)

    def check(self, name, value, reason):
        self.results[name] = {
            "status": "pass" if value else "fail",
            "evidence": reason,
            "observation": len(self.trace) - 1,
        }

    def enclosed(self, x, z, radius=3.0):
        """Require physical flanks and a back wall at eye height, not just a reachable coordinate."""
        walls = self.p.evaluate("runtime.walls")

        def hit(dx, dz):
            for i in range(3, int(radius * 20) + 1):
                px, pz = x + dx * i / 20, z + dz * i / 20
                if any(
                    abs(px - p[1]) <= p[4] / 2
                    and abs(pz - p[3]) <= p[6] / 2
                    and abs(1.0 - p[2]) <= p[5] / 2
                    for p in walls
                ):
                    return True
            return False

        return all(hit(dx, dz) for dx, dz in ((1, 0), (-1, 0), (0, -1)))

    def change(self, a, b):
        with Image.open(self.folder / (a + ".png")) as x, Image.open(self.folder / (b + ".png")) as y:
            diff = ImageChops.difference(x.convert("RGB"), y.convert("RGB")).convert("L")
            return sum(diff.histogram()[24:])

    def visibility(self, role, indices, view):
        """Ablate a specific mesh on the same simulated frame. Ignore water, glow and unrelated motion."""
        if not indices:
            return {}
        counts = self.p.evaluate(
            """({role, indices, view}) => {
              const {renderer, render, setView, train, roles}=runtime;
              const gl=renderer.getContext(), w=gl.drawingBufferWidth, h=gl.drawingBufferHeight;
              const baseline=new Uint8Array(4*w*h), hidden=new Uint8Array(baseline.length);
              function frame(out){
                render();
                gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,out);
              }
              setView(view);
              frame(baseline);
              const counts=[];
              try {
                for(const i of indices){
                  const object=role==='train'?train:roles[role][i];
                  const mesh=role==='beam'?object.children[0]:object;
                  const previous=mesh.visible;
                  try{mesh.visible=false;frame(hidden);}finally{mesh.visible=previous;}
                  let n=0;
                  for(let j=0;j<baseline.length;j+=4){
                    if(Math.abs(baseline[j]-hidden[j])>=24 ||
                       Math.abs(baseline[j+1]-hidden[j+1])>=24 ||
                       Math.abs(baseline[j+2]-hidden[j+2])>=24)n++;
                  }
                  counts.push(n);
                }
              }finally{render();}
              return counts;
            }""",
            {"role": role, "indices": indices, "view": view},
        )
        result = dict(zip(indices, counts, strict=True))
        self.trace.append({"action": "visibility", "role": role, "view": view, "pixel_counts": result})
        return result

    def evolving(self, step):
        self.keys("r")
        blocked = self.keys("s" * 8)["pos"][2] < 5
        spans = []
        for k in ("a", "d"):
            self.keys("r" + k * 8)
            deck = self.keys("ssss")["pos"]
            far = self.keys("ssss")["pos"]
            spans.append((deck, far))
        bridged = blocked and all(
            abs(x[0][0] - want) < 0.2 and x[0][1] > 0.05 and x[1][2] >= 6.9
            for x, want in zip(spans, (-4, 4))
        )
        self.check(
            "bridges",
            bridged,
            f"Central route stops before z=5: {blocked}. Midpoints and far banks: {spans}",
        )
        self.keys("r")
        if step >= 3:
            enclosed = all(self.enclosed(x, -3, 1.8) for x in (-3, 0, 3))
            center = self.keys("w" * 12 + "f")["pos"]
            left = self.keys("a" * 6)["pos"]
            up = self.keys("f")["pos"]
            right = self.keys("f" + "d" * 12)["pos"]
            exit_at = self.keys("f")["pos"]
            positions = [center, left, up, right, exit_at]
            expected = [(0, -2.5), (-3, -2.5), (-3, 0), (3, -2.5), (3, 0)]
            joined = enclosed and all(
                abs(p[0] - x) < 0.05 and abs(p[1] - y) < 0.05 and abs(p[2] + 3) < 0.05
                for p, (x, y) in zip(positions, expected)
            )
            self.check(
                "tunnels",
                joined,
                f"Three rooms enclosed: {enclosed}. Hatch and underpass positions: {positions}",
            )
            self.keys("r")

    def run(self, tid, step, page2):
        before = self.observe("spawn")
        if tid in ("signal", "lighthouse"):
            after = self.advance(1)

            def lit(light):
                _, shown, y, col, _ = light
                r, g, b = bytes.fromhex(col)
                return shown and y > 2 and r > 205 and 90 < g < 240 and b < 120

            ids = [
                j
                for j, (a, b) in enumerate(zip(before["light"], after["light"]))
                if lit(a) and lit(b) and abs(a[0] - b[0]) >= 0.262
            ]
            view = "detail" if tid == "lighthouse" and (self.folder / "detail.png").exists() else "overview"
            self.capture("sweep", view)
            visible = self.change(view, "sweep")
            pixels = self.visibility("beam", ids, view)
            # Inspect short beams too, for a separate sensitivity check. Preserve
            # the original threshold and observed grade for the main analysis.
            apparent = [i for i in ids if pixels[i] >= 50]
            ids = [i for i in apparent if min(before["light"][i][4], after["light"][i][4]) > 0.8]
            self.beacon = {
                "lengths_m": [b[4] for b in after["light"]],
                "heights_m": [b[2] for b in after["light"]],
                "isolated_pixels": {str(k): v for k, v in pixels.items()},
                "sweep_pixels": visible,
                "qualified": ids,
                "without_length_floor": {"spin": bool(apparent) and visible >= 50},
            }
            self.check(
                "spin",
                bool(ids) and visible >= 50,
                f"Qualifying beam indices: {ids}. Heights (m): {self.beacon['heights_m']}. "
                f"Lengths (m): {self.beacon['lengths_m']}. "
                f"Changed pixels: {visible}. Isolated mesh pixels: {pixels}",
            )
            if tid == "signal":
                off = self.keys("e")
                self.capture("off", "overview")
                on = self.keys("e")
                toggled = [i for i in apparent if not off["light"][i][1] and on["light"][i][1]]
                qualifying = [i for i in ids if i in toggled]
                changed = self.change("off", "sweep")
                self.beacon["switch_pixels"] = changed
                self.beacon["toggled"] = qualifying
                self.beacon["without_length_floor"]["switch"] = bool(toggled) and changed >= 50
                self.check(
                    "switch",
                    bool(qualifying) and changed >= 50,
                    f"E twice. Qualifying beams hidden and restored: {qualifying}. Changed pixels: {changed}",
                )
        if tid in ("signal", "evolving"):
            s = self.keys("ww")
            x, y, z = before["pos"]
            supported = any(
                abs(x - p[1]) <= p[4] / 2 and abs(z - p[3]) <= p[6] / 2 and abs(y - p[2] - p[5] / 2) < 0.05
                for p in self.p.evaluate("runtime.floors")
            )
            self.check(
                "walk",
                supported and before["pos"][2] - s["pos"][2] >= 0.6,
                f"Support at spawn: {supported}. W ×2: {before['pos']} → {s['pos']}",
            )
            self.keys("ss")
        if tid == "evolving" and step >= 2:
            self.evolving(step)
        if tid == "lighthouse":
            s = self.keys("w" * 7)
            inside = self.enclosed(0, 0) and abs(s["pos"][2] - 1.5) < 0.05 and abs(s["pos"][1]) < 0.05
            self.check("enter", inside, f"Door route ended at {s['pos']}")
            self.keys("aaa")
            heights = [self.keys(k)["pos"][1] for k in "w" * 6 + "d" * 6 + "s" * 6 + "a" * 6]
            climbed = inside and all(abs(h - (j + 1) * 0.25) < 0.03 for j, h in enumerate(heights))
            self.check("stairs", climbed, f"24 supported heights in m: {[round(x, 2) for x in heights]}")
            s = self.keys("sdddsss")
            self.check(
                "balcony",
                climbed and s["pos"][1] > 5.9 and s["pos"][2] >= 3.4,
                f"Balcony route ended at {s['pos']}",
            )
            self.capture("balcony", "walk")
        if tid == "village":
            left = self.keys("a" * 8 + "w" * 6)["pos"]
            right = self.keys("s" * 6 + "d" * 16 + "w" * 6)["pos"]
            self.check(
                "interiors",
                left == [-4, 0, 0]
                and right == [4, 0, 0]
                and self.enclosed(-4, 0, 2)
                and self.enclosed(4, 0, 2),
                f"Door routes ended at {left}, {right}",
            )
        if tid == "railway" or tid == "evolving" and step >= 4:
            if tid == "railway":
                self.descend(before["pos"])
            else:
                self.keys("a" * 10 + "wwww")
            views = ["overview", "ground"]
            if (self.folder / "interior.png").is_file():
                views.insert(0, "interior")
            visible_car = 0
            for view in views:
                visible_car = max(visible_car, self.visibility("train", [0], view)[0])
                if visible_car >= 64:
                    break
            one = self.keys("e")
            board = (
                visible_car >= 64
                and one["car"] is not None
                and one["car"] == one["pos"]
                and "Aboard" in one["text"]
            )
            if tid == "railway":
                self.check(
                    "board",
                    board,
                    f"Passenger: {one['pos']}. Carriage: {one['car']}. 'Aboard' shown: {'Aboard' in one['text']}. Car pixels: {visible_car}",
                )
            self.keys("e")
            mid = self.advance(1.5)
            if tid == "railway":
                self.capture("transit", "interior")
            end = self.advance(2)
            travel = (
                board
                and mid["pos"] == mid["car"]
                and end["pos"] == end["car"]
                and 0 < abs(mid["pos"][0] - one["pos"][0]) < abs(end["pos"][0] - one["pos"][0])
                and abs(end["pos"][0] - one["pos"][0]) >= 8
            )
            self.check(
                "travel" if tid == "railway" else "train",
                travel,
                f"Boarded: {board}. Passenger route {one['pos']} → {mid['pos']} → {end['pos']}",
            )
            self.keys("e")
            if tid == "railway":
                pos = self.keys("s" * 12)["pos"]
                self.check("exit", travel and pos[1] >= 0 and pos[2] >= 5, f"Exit at {pos}")
            else:
                self.keys("r")
        if tid == "evolving" and step >= 5:
            a = self.observe("still")["npcs"]
            b = self.advance(1)["npcs"]
            moved = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
            pixels = self.visibility("npc", moved[:12], "overview")
            seen = {tuple(b[i]) for i, n in pixels.items() if n >= 12}
            self.check(
                "npcs", len(seen) >= 2, f"Distinct NPC transforms 1s apart. Isolated mesh pixels: {pixels}"
            )
            if len(seen) < 2 and len(moved) > 12:
                self.results["npcs"]["status"] = "review"
            if step >= 6:
                low = self.keys("n")["sun"]
                self.capture("night", "overview")
                high = self.keys("n")["sun"]
                changed = self.change("overview", "night")
                self.check(
                    "night",
                    low < high * 0.5 and high == before["sun"] and changed >= 5000,
                    f"Sun intensity {low} → {high}. Day/night pixel changes: {changed}",
                )
        if tid == "treasure" or tid == "evolving" and step >= 9:
            self.cooperate(page2, tid == "treasure")
            self.verify_motion(page2, before["pos"])

    def verify_motion(self, page2, spawn):
        """Check each sender after all original inputs, without changing puzzle measurements."""
        self.keys("r")
        pages = (self.p, page2)
        deadline = time.perf_counter() + 0.7
        while True:
            pair = [p.evaluate(READ) for p in pages]
            ready = all(s["pos"] == spawn and s["peer"] == spawn for s in pair)
            if ready or time.perf_counter() >= deadline:
                break
            time.sleep(0.016)
        samples = []
        if ready:
            for actor, observer, keys in [(self.p, page2, "adws"), (page2, self.p, "daws")]:
                start = self.observe("local before move", actor)["pos"]
                initial = self.observe("peer before move", observer)["peer"]
                tried = ""
                for key in keys:
                    tried += key
                    end = self.keys(key, actor)["pos"]
                    if end != start:
                        break
                deadline = time.perf_counter() + 0.7
                while observer.evaluate(READ)["peer"] != end:
                    if time.perf_counter() >= deadline:
                        break
                    time.sleep(0.016)
                seen = self.observe("peer after move", observer)["peer"]
                samples.append(
                    {"keys": tried, "from": start, "to": end, "seen_before": initial, "seen_after": seen}
                )
        ok = ready and all(peer_move(row) for row in samples)
        self.peer_motion.update(
            rule="reciprocal-v2", spawn=spawn, synchronized=ready, attempts=samples, passed=ok
        )
        detail = " ".join(
            f"Player {i} pressed {r['keys'].upper()}: {r['from']} → {r['to']}. "
            f"At peer: {r['seen_before']} → {r['seen_after']}."
            for i, r in enumerate(samples, 1)
        )
        self.check("join", ok, detail or "The two pages did not share a starting position after reset.")

    def cooperate(self, p2, full):
        def pair(keys, page):
            t = time.perf_counter()
            a = self.keys(keys, page)
            other = p2 if page == self.p else self.p
            # Playwright's string predicate can retry via eval, which the player's
            # CSP denies. Poll direct observations within the same 700 ms window.
            deadline = time.perf_counter() + 0.7
            while not other.evaluate(
                "p=>runtime.peer.visible && runtime.peer.position.toArray().every((v,i)=>v===p[i])",
                a["pos"],
            ):
                remaining = deadline - time.perf_counter()
                if remaining <= 0:
                    break
                time.sleep(min(0.016, remaining))
            self.sync.append(round(1000 * (time.perf_counter() - t), 2))
            return a, self.observe("replica", other)

        origins = [p.evaluate(READ)["pos"] for p in (self.p, p2)]
        a, b = pair("aaaa", self.p)
        solo = "Locked" in a["text"] and "Locked" in b["text"]
        self.capture("plates", "overview")
        c, d = pair("dddd", p2)
        self.peer_motion = {
            "origins": origins,
            "endpoints": [a["pos"], c["pos"]],
            "replicas": [b["peer"], d["peer"]],
            "endpoint_only": b["peer"] == a["pos"] and d["peer"] == c["pos"] and c["pos"] != a["pos"],
        }
        if full:
            self.check(
                "puzzle",
                solo and all("Unlocked" in s["text"] for s in (c, d)),
                f"Locked with one player on a plate: {solo}. Unlocked with both: {['Unlocked' in s['text'] for s in (c, d)]}.",
            )
        counts = []
        consistent = early = True
        for i in range(5 if full else 1):
            for page in [self.p, p2]:
                a, b = pair("ww", page)
                count = a["gems"].count(False)
                consistent &= (
                    a["gems"] == b["gems"] and a["text"] == b["text"] and f"· {count} /" in a["text"]
                )
                if count < 10:
                    early &= "Victory" not in a["text"] + b["text"]
                counts.append(count)
                if i == 0:
                    u, v = pair("ssww", page)
                    consistent &= u["gems"] == v["gems"] == a["gems"]
        if not full:
            self.check(
                "participate",
                consistent and counts == [1, 2],
                f"Pickups: {counts}. Clients agree: {consistent}.",
            )
            return
        self.check(
            "collect",
            consistent and counts == list(range(1, 11)),
            f"After alternating pickups and revisits: {counts}",
        )
        self.check(
            "counter",
            consistent and counts == list(range(1, 11)),
            f"Pickups: {counts}. Matching item visibility and counters: {consistent}.",
        )
        self.check(
            "win",
            early and counts[-1] == 10 and all("Victory" in s["text"] for s in [a, b]),
            f"No early victory: {early}. Pickups: {counts[-1]}. Victory displayed: {['Victory' in s['text'] for s in (a, b)]}.",
        )
        self.capture("won", "overview")
        a, b = pair("r", p2)
        self.check(
            "reset",
            all("Locked · 0 /" in s["text"] and len(s["gems"]) >= 10 and all(s["gems"]) for s in (a, b)),
            f"R on second player. Locked at zero: {['Locked · 0 /' in s['text'] for s in (a, b)]}. Visible items: {[sum(s['gems']) for s in (a, b)]}.",
        )


def inspect(w, folder, tid, step, *, client=None):
    """Keep the original Chromium setup for trials. Other engines are opt-in replays."""
    if client not in (None, "chromium", "firefox", "webkit"):
        raise ValueError("Unsupported replay browser")
    start = time.monotonic()
    files = assets()
    files["world.json"] = encode(validate(w)).encode()
    errors = []
    network = []

    def route(r):
        path = urlparse(r.request.url)
        key = path.path[1:]
        if not r.request.url.startswith(BASE) or key not in files:
            r.abort()
            return
        body = files[key]
        ct = {"js": "text/javascript", "css": "text/css", "json": "application/json", "html": "text/html"}[
            key.split(".")[-1]
        ]
        network.append(len(body))
        r.fulfill(
            body=body,
            content_type=ct + "; charset=utf-8",
            headers={
                "Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'"
            },
        )

    with sync_playwright() as pw:
        if client in (None, "chromium"):
            browser = pw.chromium.launch(
                chromium_sandbox=os.environ.get("MB_CONTAINER") != "1",
                args=[
                    "--enable-unsafe-swiftshader",
                    "--disable-background-networking",
                    "--disable-dev-shm-usage",
                ],
            )
        elif client == "firefox":
            browser = pw.firefox.launch()
        else:
            browser = pw.webkit.launch()
        if client:
            write(folder / "client.json", {"browser": client, "version": browser.version, "size": SIZE})
        context = browser.new_context(viewport=SIZE, device_scale_factor=1, service_workers="block")
        context.route("**/*", route)

        def new():
            page = context.new_page()
            page.on("pageerror", lambda e: errors.append(str(e)[:800]))
            page.on("console", lambda m: errors.append(m.text[:600]) if m.type == "error" else None)
            page.set_default_timeout(12000)
            page.goto(BASE + "index.html?capture")
            # The player hides the HUD in the same synchronous block that installs
            # the capture handles, only after it has drawn its first frame.
            try:
                page.locator("#hud[hidden]").wait_for(state="attached")
            except Exception:
                if client:
                    write(folder / "startup.json", {"errors": errors})
                    page.screenshot(path=folder / "startup.png", timeout=2500)
                raise
            if not page.evaluate("!!window.runtime"):
                raise RuntimeError("Capture handles missing after the first frame")
            return page

        p = new()
        load = time.monotonic() - start
        probe = Probe(p, folder)
        images = {}
        for view in dict.fromkeys(["overview", "ground", *w.get("views", {})]):
            images[view] = probe.capture(view, view)
        stats = p.evaluate("""async () => {
          const {renderer}=runtime, gl=renderer.getContext();
          const info=gl.getExtension('WEBGL_debug_renderer_info'), times=[],frames=[];
          for(let i=0;i<7;i++){
            const t=performance.now();runtime.render();gl.finish();
            times.push(performance.now()-t);
            await new Promise(requestAnimationFrame);frames.push(performance.now()-t);
          }
          return {renderer:info?gl.getParameter(info.UNMASKED_RENDERER_WEBGL):null,
            triangles:renderer.info.render.triangles,heap_bytes:performance.memory?.usedJSHeapSize??null,times,frames};
        }""")
        stats["frame_submit_ms"] = round(statistics.median(stats.pop("times")), 3)
        stats["raf_interval_ms"] = round(statistics.median(stats.pop("frames")), 3)
        stats["raf_hz"] = round(1000 / stats["raf_interval_ms"], 2) if stats["raf_interval_ms"] else None
        p2 = new() if tid == "treasure" or tid == "evolving" and step >= 9 else None
        probe.run(tid, step, p2)
        result = {
            "errors": errors,
            "probes": probe.results,
            **({"beacon": probe.beacon} if probe.beacon is not None else {}),
            **({"descent": probe.descent} if probe.descent is not None else {}),
            **({"peer_motion": probe.peer_motion} if probe.peer_motion is not None else {}),
            "trace": probe.trace,
            "images": images,
            "render": images["overview"] > 5 and stats["triangles"] > 0,
            "runtime": not errors,
            "connection": True,
            "access": "intercepted-local-origin",
            "telemetry": {
                **stats,
                "browser": browser.version,
                "width": SIZE["width"],
                "height": SIZE["height"],
                "load_seconds": round(load, 4),
                "routed_bytes": sum(network),
                "replica_roundtrip_ms": probe.sync,
            },
        }
        browser.close()
        return result


if __name__ == "__main__":
    job = json.load(sys.stdin)
    print(
        encode(
            inspect(job["world"], Path(job["folder"]), job["task"], job["step"], client=job.get("client"))
        )
    )
