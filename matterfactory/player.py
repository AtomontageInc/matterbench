"""Observe native part motion live, separately from the player's controller state."""

import json
import math
import time
import subprocess

from .compiler import key
from .studio import save, settle

SAMPLE = """
local r=assert(h:FindScript("MF Rig"))
local p=assert(stage:FindScript("MF Player"))
assert(p.linked and r.ready and r.net.state,"Driver unavailable")
local function xyz(v) return {v.x,v.y,v.z} end
local snapshot={parts={},frame=Time.fixedFrame,rider=xyz(p.doll.pilot.pos),state={}}
for k,v in pairs(r.net.state) do
    if type(v)=="number" or type(v)=="boolean" or type(v)=="string" then snapshot.state[k]=v end
end
for _,part in ipairs(r.spec.parts) do
    local o=assert(r.bodies[part.id])
    snapshot.parts[part.id]={at=xyz(o.pos),x=xyz(o.rot*Vec3(1,0,0)),up=xyz(o.rot*Vec3(0,1,0))}
end
"""
CLIENT = """
local cam=Scene:GetActiveCamera()
local v=Client:GetViewportSize()
snapshot.camera=cam.obj.name
snapshot.eye=xyz(cam.obj.pos)
snapshot.dir=xyz(cam.obj.rot*Vec3(0,0,-1))
snapshot.view=p.view
snapshot.pan=p.pan
snapshot.tilt=p.tilt
snapshot.sound={events=r.sound.events,starts=r.sound.starts,duration=r.sound.last and r.sound.last.playbackLength,
                loop=r.sound.loop and r.sound.loop.playing or false}
snapshot.controls={}
snapshot.touch=p.touch.touchMode
snapshot.allowed=Input:GetAllowGameInput() and not editor:inEditMode()
snapshot.mobile=Client:IsMobile()
snapshot.fingers=#Input:Fingers()
local move=Services.actions.move:value()
snapshot.move={move.x,move.y}
for k,a in pairs(p.touch.actionOf) do
    local c=p.touch:get(k)
    if c and c.net and c.net.percPos then
        local pos=touchChrome:layoutPos(c.net.percPos,v)
        snapshot.controls[a]={label=k,x=pos.x,y=pos.y,active=c.obj.active,
            diameter=touchChrome:diameter(c.net.sizeDp or c.sizeDp or 0)}
    end
end
"""


def different(a, b):
    return any(math.dist(a[axis], b[axis]) > 0.015 for axis in ("at", "x", "up"))


def axle_turn(a, b):
    """Pitch relative to world up. Translation and turning the whole vehicle do not count."""
    return any(abs(a[vector][1] - b[vector][1]) > 0.015 for vector in ("x", "up"))


class Probe:
    def __init__(self, engine, page, d, dest, touch=False, *, label=None):
        self.engine, self.page, self.design, self.dest = engine, page, d, dest
        self.label = label or key(d)
        self.touch = touch
        self.start = time.monotonic()
        self.controls = {}
        self.cdp = None
        self.checks = {}
        if touch:
            self.cdp = page.context.new_cdp_session(page)
            self.cdp.send("Emulation.setTouchEmulationEnabled", {"enabled": True, "maxTouchPoints": 5})
            page.evaluate("""() => {
              window.factoryEvents=[];
              for(const name of ["touchstart","touchmove","touchend","touchcancel"])
                window.addEventListener(name, e=>window.factoryEvents.push({
                   event:name,t:e.timeStamp,trusted:e.isTrusted,fingers:e.touches.length,
                   scroll:[scrollX,scrollY],locked:!!document.pointerLockElement
                }),{capture:true,passive:true});
            }""")

    def log(self, kind, **event):
        with (self.dest / "inputs.jsonl").open("a") as f:
            f.write(json.dumps(dict(t=round(time.monotonic() - self.start, 4), kind=kind, **event)) + "\n")

    def check(self, name, result):
        self.log("check", name=name, passed=bool(result))
        self.checks[name] = bool(result)

    def state(self, name, client=False):
        label = self.label
        setup = (
            f'local h=Scene:GetObjectByName("{label}") local stage=Scene:GetObjectByName("{label} Demo")\n'
        )
        v = self.engine.lua(
            "probe." + name, "snapshot", setup + SAMPLE + (CLIENT if client else ""), client=client
        )
        self.log("client" if client else "server", name=name, sample=v)
        return v

    def send(self, kind, *points):
        message = dict(
            type="touch" + kind,
            touchPoints=[
                dict(id=i + 1, x=round(x, 2), y=round(y, 2), radiusX=5, radiusY=5, force=0.7)
                for i, (x, y) in enumerate(points)
            ],
        )
        self.log("touch", **message)
        self.cdp.send("Input.dispatchTouchEvent", message)

    def at(self, control):
        v = self.controls[control]
        return v["x"], v["y"]

    def key(self, control, pressed):
        if self.touch:
            if pressed:
                self.send("Start", self.at(control))
            else:
                self.send("End")
        else:
            k = {"mfHome": "r", "mfView": "o", "mfUse": "e", "mfStop": "Space", "mfCue": "j"}[control]
            self.log("key", key=k, pressed=pressed)
            (self.page.keyboard.down if pressed else self.page.keyboard.up)(k)

    def tap(self, control, ms=180):
        self.key(control, True)
        try:
            self.page.wait_for_timeout(ms)
        finally:
            self.key(control, False)
        self.page.wait_for_timeout(250)

    def walk(self):
        w, h = self.page.viewport_size.values()
        wait = self.page.wait_for_timeout
        if self.touch:
            x, y = self.at("move")
            u, v = w * 0.61, h * 0.415
            self.send("Start", (x, y))
            wait(70)
            self.send("Start", (x, y), (u, v))
            wait(70)
            try:
                for i in range(1, 11):
                    self.send("Move", (x, y - 2.6 * i), (u + 3.4 * i, v - 0.95 * i))
                    wait(30)
                a = self.state("two fingers", True)
                for i in range(1, 9):
                    self.send("Move", (x, y - 26), (u + 34 + 2.7 * i, v - 9.5))
                    wait(35)
                b = self.state("two fingers turning", True)
                self.check(
                    "simultaneous",
                    a["fingers"] == b["fingers"] == 2
                    and a["move"][1] > 0.1
                    and b["move"][1] > 0.1
                    and abs(b["pan"] - a["pan"]) > 0.005,
                )
            finally:
                self.send("End")
        else:
            self.log("walk", key="w", duration=420)
            self.page.keyboard.down("w")
            self.page.wait_for_timeout(420)
            self.page.keyboard.up("w")
        wait(310)

    def ride(self):
        if self.touch:
            x, y = self.at("move")
            self.send("Start", (x, y))
            self.page.wait_for_timeout(70)
            for i in range(1, 8):
                self.send("Move", (x + 3 * i, y - 6 * i))
                self.page.wait_for_timeout(35)
        else:
            self.log("drive", keys=["w", "d"])
            self.page.keyboard.down("w")
            self.page.keyboard.down("d")
        try:
            self.page.wait_for_timeout(1060)
            moving = self.state("moving")
            sound = self.state("rolling", True)["sound"]
        finally:
            if self.touch:
                self.send("End")
            else:
                self.page.keyboard.up("d")
                self.page.keyboard.up("w")
        self.check("drive", moving["state"]["speed"] > 0.25 and moving["state"]["travelled"] > 0.15)
        self.check("turn", abs(moving["state"]["yaw"]) > 0.02)
        self.check("mechanism sound", sound["loop"])
        self.key("mfStop", True)
        try:
            self.page.wait_for_timeout(810)
            stop = self.state("brake")["state"]
            self.check("brake", stop["braking"] and stop["speed"] < 0.06)
        finally:
            self.key("mfStop", False)
        settle(self.page, self.dest / "ride.jpg")
        self.tap("mfUse")
        result = self.state("step off")
        self.check("dismount", not result["state"]["mounted"] and result["state"]["changes"] == 2)
        return moving

    def exercise(self):
        first = self.state("initial", True)
        self.check("camera", first["camera"] == "Workshop Camera" and first["allowed"])
        self.controls = first["controls"]
        if self.touch:
            w, h = self.page.viewport_size.values()
            buttons = [b for k, b in self.controls.items() if k not in ("move", "look")]
            self.check("touch", first["mobile"] and first["touch"])
            self.check(
                "controls",
                len(buttons) >= 4
                and all(
                    b["active"]
                    and b["label"]
                    and b["diameter"] >= 44
                    and all(
                        b["diameter"] / 2 < v < limit - b["diameter"] / 2
                        for v, limit in ((b["x"], w), (b["y"], h))
                    )
                    for b in buttons
                )
                and all(
                    math.hypot(a["x"] - b["x"], a["y"] - b["y"]) > (a["diameter"] + b["diameter"]) * 0.5
                    for i, a in enumerate(buttons)
                    for b in buttons[i + 1 :]
                ),
            )
        self.walk()
        walked = self.state("walked")
        self.check("walk", math.dist(walked["rider"], first["rider"]) > 0.12)
        self.tap("mfHome")
        rest = self.state("reset after walk")
        self.check("reset", math.dist(rest["rider"], first["rider"]) < 0.05)
        self.tap("mfView")
        if "sight" in self.design:
            settle(self.page, self.dest / "scope.jpg")
            scope = self.state("ocular", True)
            self.check("scope", scope["view"] == 1 and math.dist(scope["dir"], [0, 0, -1]) < 0.001)
            self.tap("mfView")
        settle(self.page, self.dest / "view.jpg")
        view = self.state("view", True)
        self.check("overview", view["view"] == 2 and math.dist(first["eye"], view["eye"]) > 1)
        self.tap("mfHome")
        self.tap("mfCue")
        if "cart" in self.design:
            self.page.wait_for_timeout(2050)
            settle(self.page, self.dest / "open.jpg")
            served = self.state("open", True)
            self.check(
                "open display",
                served["state"]["amount"] == 1
                and not served["state"]["mounted"]
                and any(
                    different(rest["parts"][p["id"]], served["parts"][p["id"]])
                    for p in self.design["parts"]
                    if p["drive"][0] in ("swing", "slide")
                ),
            )
            self.check(
                "serve cue",
                served["sound"]["events"] > first["sound"]["events"]
                and served["sound"].get("duration", 0) > 0,
            )
            self.tap("mfCue")
            self.page.wait_for_timeout(2050)
            self.check("close display", self.state("display closed")["state"]["amount"] == 0)
            self.tap("mfHome")
        elif "sight" in self.design:
            self.page.wait_for_timeout(260 + math.ceil(1000 / self.design["rate"]))
            self.check("elevation", self.state("tilted")["state"]["el"] == 0.5)
            self.tap("mfHome")
        elif "sorter" in self.design:
            self.check("dial selector", self.state("selected")["state"]["selected"] == 2)
            self.tap("mfHome")
        else:
            sound = self.state("sound", True)["sound"]
            self.check("cue", sound["events"] > first["sound"]["events"] and sound.get("duration", 0) > 0)
        self.key("mfUse", True)
        try:
            self.page.wait_for_timeout(950 if "cart" in self.design else 710)
            active = self.state("use")
            if self.design["mode"] == "spring":
                settle(self.page, self.dest / "hold.jpg")
        finally:
            self.key("mfUse", False)
        self.page.wait_for_timeout(250)
        mode = self.design["mode"]
        if mode == "ride":
            self.check(
                "mount",
                active["state"]["mounted"]
                and active["state"]["mounting"] == 0
                and math.dist(active["rider"], rest["rider"]) > 1,
            )
            settle(self.page, self.dest / "mounted.jpg")
            moved = self.ride()
            wheels = [p["id"] for p in self.design["parts"] if p["drive"][0] == "roll"]
            self.check(
                "rotating wheels",
                wheels and all(axle_turn(rest["parts"][name], moved["parts"][name]) for name in wheels),
            )
        elif "sight" in self.design:
            from .sight import route, axes

            captured = False
            for i, (command, az, el, hit, n) in enumerate(route(self.design, first_pan=True)):
                if i:
                    self.tap("mfCue" if command == "cue" else "mfUse")
                self.page.wait_for_timeout(260 + math.ceil(1000 / self.design["rate"]))
                state = self.state(f"sight-{i}")["state"]
                self.check(
                    f"bearing {i}",
                    state["az"] == az / 2
                    and state["el"] == el / 2
                    and state["found"] == n
                    and state["hit"] == hit
                    and state["won"] == (n == 3),
                )
                if hit and not captured:
                    self.tap("mfView")
                    settle(self.page, self.dest / "sighting.jpg")
                    eye = self.state("sighting", True)
                    self.check(
                        "on target", eye["view"] == 1 and math.dist(eye["dir"], axes(az, el)[2]) < 0.001
                    )
                    self.tap("mfView")
                    self.tap("mfView")
                    captured = True
            self.page.wait_for_timeout(2200)
            settle(self.page, self.dest / "active.jpg")
            moved = self.state("launched", True)
            sound = moved["sound"]
            self.check(
                "survey complete",
                moved["state"]["stars"] == 7
                and moved["state"]["grant"] == 1
                and moved["state"]["cues"] == 3,
            )
            self.check("cue", sound["events"] >= 3 and sound.get("duration", 0) > 0)
        elif "sorter" in self.design:
            from .sorter import rules

            for index, mark in enumerate(rules(self.design)["targets"], 1):
                if index > 1:
                    self.tap("mfCue")
                for step in range(mark["turns"]):
                    if (index, step) != (1, 0):
                        self.tap("mfUse")
                    self.page.wait_for_timeout(260 + math.ceil(1000 / self.design["rate"]))
                    state = self.state(f"dial-{index}-{step}")["state"]
                    expected = index - int(step + 1 < mark["turns"])
                    self.check(
                        f"turn wheel {index} to {step + 1}",
                        state["selected"] == index
                        and state["aligned"] == expected
                        and state["won"] == (expected == 3),
                    )
            self.page.wait_for_timeout(2200)
            settle(self.page, self.dest / "active.jpg")
            moved = self.state("letter", True)
            sound = moved["sound"]
            self.check("cue", sound["events"] > first["sound"]["events"] and sound.get("duration", 0) > 0)
            self.check("delivered", moved["state"]["grant"] == 1 and moved["state"]["cues"] == 1)
        elif mode == "index":

            def detent(turn):
                self.page.wait_for_timeout(250 + math.ceil(1000 / self.design["rate"]))
                snap = self.state(f"station-{turn}")
                s = snap["state"]
                self.check(
                    f"stopped at {turn}",
                    not s["running"]
                    and s["slot"] == turn % 4
                    and abs(s["spin"] - turn * math.pi / 2) < 0.001,
                )
                return snap

            moved = detent(1)
            settle(self.page, self.dest / "active.jpg")
            for turn in (2, 3, 4):
                self.tap("mfUse")
                final = detent(turn)
            self.check(
                "four clicks return to start",
                all(
                    not different(rest["parts"][p["id"]], final["parts"][p["id"]])
                    for p in self.design["parts"]
                ),
            )
        else:
            moved = active
            self.check("activate", moved["state"]["running"] and moved["state"]["amount"] > 0.02)
            if mode != "spring":
                settle(self.page, self.dest / "active.jpg")
                self.tap("mfUse")
            self.page.wait_for_timeout(1100)
            self.check("deactivate", not self.state("released")["state"]["running"])
        changed = [
            p["id"]
            for p in self.design["parts"]
            if p["drive"][0] != "fixed" and different(rest["parts"][p["id"]], moved["parts"][p["id"]])
        ]
        self.log("part motion", changed=changed)
        self.check("moving voxels", changed)
        self.tap("mfHome")
        settle(self.page, self.dest / "reset.jpg")
        final = self.state("end", True)
        self.check(
            "restored",
            not final["state"]["mounted"]
            and final["state"]["travelled"] == 0
            and final["state"]["amount"] == 0
            and final["view"] == 0
            and not any(different(final["parts"][p], rest["parts"][p]) for p in rest["parts"]),
        )
        if self.touch:
            events = self.page.evaluate("window.factoryEvents")
            save(self.dest / "touch.json", events)
            self.check(
                "native input",
                events and all(v["trusted"] and not v["locked"] and v["scroll"] == [0, 0] for v in events),
            )
        self.engine.errors()
        save(self.dest / "checks.json", self.checks)
        return self.checks


def film(page, d, dest):
    """Record the official player, using ordinary keys only. Audio is tested separately."""
    from review import canvas

    wait = page.wait_for_timeout

    def key(k, ms=175):
        page.keyboard.down(k)
        wait(ms)
        page.keyboard.up(k)

    key("r")
    wait(2300)
    canvas.begin(page, dest)
    try:
        wait(900)
        if "cart" in d:
            key("e")
            wait(670)
            page.keyboard.down("w")
            wait(570)
            page.keyboard.down("d")
            wait(1280)
            page.keyboard.up("d")
            page.keyboard.up("w")
            key("Space", 750)
            key("j")
            wait(2260)
            key("e")
            wait(1200)
            key("j")
            wait(1930)
        elif "sight" in d:
            from .sight import route

            for command, *_ in route(d):
                key("j" if command == "cue" else "e")
                wait(250 + math.ceil(1000 / d["rate"]))
            wait(2300)
        elif "sorter" in d:
            from .sorter import rules

            for i, target in enumerate(rules(d)["targets"]):
                if i:
                    key("j")
                for _ in range(target["turns"]):
                    key("e")
                    wait(250 + math.ceil(1000 / d["rate"]))
            wait(2300)
        elif d["mode"] == "ride":
            key("e")
            wait(565)
            key("j")
            page.keyboard.down("w")
            wait(850)
            page.keyboard.down("d")
            wait(2450)
            page.keyboard.up("d")
            wait(420)
            page.keyboard.up("w")
            key("Space", 945)
            wait(170)
            key("e")
        else:
            page.keyboard.down("e")
            if d["mode"] != "spring":
                wait(190)
                page.keyboard.up("e")
            wait(1280)
            key("j")
            wait(2160)
            if d["mode"] == "spring":
                page.keyboard.up("e")
            else:
                key("e")
        wait(1600)
    finally:
        for k in ("w", "d", "Space", "e", "j"):
            page.keyboard.up(k)
        canvas.end(page, dest)
    result = canvas.inspect_video(dest)
    save(dest / "capture.json", result)
    key("r")
    wait(2150)
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-threads",
            "1",
            "-i",
            str(dest / "player.webm"),
            "-an",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "20",
            "-threads",
            "1",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(dest / "motion.mp4"),
        ],
        check=True,
        timeout=90,
    )
    return dict(seconds=result["duration_s"], frames=result["samples"], audio=False)
