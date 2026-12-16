"""Record the authored farm in one pass. This does not evaluate a model.

The unmodified farm uses its public capture clock, normal HUD and input handlers. The browser
schedules its own Web Audio nodes on the same clock via an OfflineAudioContext. Only frames
from this page and those nodes enter the file. No device input, microphone or system audio.
"""

import argparse
import base64
import hashlib
import math
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from playwright.sync_api import sync_playwright

from matterbench.core import digest, read, write
from matterbench.reference import build_farm

WIDTH, HEIGHT, FPS, SECONDS, RATE = 1024, 640, 20, 82, 48000
ACTIONS = {
    1: "sound on",
    7: "v",
    7.5: "hold w",
    11.1: "release w",
    14.5: "hold s",
    16.35: "release s",
    18: "1",
    29: "2",
    48: "click refill",
    67.5: "e",
}
# Real pointer drags, expressed as (start, end, horizontal and vertical offsets in pixels).
DRAGS = (
    (11.25, 14.25, 102, 10),
    (19, 26, 94, 31),
    (37, 43, -45, 4),
    (61, 65, 26, 14),
)
# Identifiers come from the number of oscillators actually started by each sound in audio.js,
# including its modulation oscillators. Treat an unexpected or overlapping pattern as an error.
NOTES = {2: "Trough refill chime", 6: "Cow lowing", 8: "Pig grunting", 12: "Hen clucking"}

AUDIO = """
(() => {
  const sink = new OfflineAudioContext(1, __SIZE__, __RATE__);
  let enabled = false;
  window.shotTime = 0;
  window.onsets = [];
  window.AudioContext = class {
    get currentTime(){ return window.shotTime; }
    get state(){ return enabled ? 'running' : 'suspended'; }
    get destination(){ return sink.destination; }
    async resume(){ enabled = true; }
    async suspend(){ enabled = false; }
    createGain(){ return sink.createGain(); }
    createBiquadFilter(){ return sink.createBiquadFilter(); }
    createOscillator(){
      const node = sink.createOscillator(), start = node.start.bind(node);
      node.start = when => {
        window.onsets.push([window.shotTime,when]);
        start(when);
      };
      return node;
    }
  };
  window.finishSound = async () => {
    const pcm = (await sink.startRendering()).getChannelData(0);
    window.sessionAudio = new Uint8Array(pcm.buffer);
    return pcm.reduce((v,s) => Math.max(v, Math.abs(s)),0);
  };
  window.portion = offset =>
    btoa(String.fromCharCode(...window.sessionAudio.subarray(offset,offset+49152)));
})();
"""


def apply(page, t):
    action = ACTIONS.get(t)
    if action == "sound on":
        page.locator("#sound").click()
        page.wait_for_selector("#sound[aria-pressed=true]")
    elif action == "click refill":
        page.locator("#feed").click()
    elif action and action.startswith("hold "):
        page.keyboard.down(action[-1])
    elif action and action.startswith("release "):
        page.keyboard.up(action[-1])
    elif action:
        page.keyboard.press(action)
    if action in ("sound on", "click refill"):
        page.mouse.move(2, 2)
    for begin, end, dx, dy in DRAGS:
        if not begin <= t <= end:
            continue
        if t == begin:
            page.mouse.move(WIDTH / 2, HEIGHT / 2)
            page.mouse.down()
        scale = math.sin(math.pi * (t - begin) / (end - begin)) ** 2
        page.mouse.move(WIDTH / 2 + dx * scale, HEIGHT / 2 + dy * scale)
        if t == end:
            page.mouse.up()


def timestamp(value):
    ms = round(1000 * value)
    return f"{ms // 3600000:02d}:{(ms // 60000) % 60:02d}:{(ms // 1000) % 60:02d}.{ms % 1000:03d}"


def subtitles(onsets):
    groups = {}
    for tick, when in onsets:
        groups.setdefault(tick, []).append(when)
    cues, captions = [], ["WEBVTT\n\n"]
    for starts in groups.values():
        label = NOTES[len(starts)]
        t = round(min(starts), 3)
        cues.append({"start": t, "sound": label})
        captions.append(f"{timestamp(t)} --> {timestamp(min(t + 1.4, SECONDS))}\n[{label}]\n\n")
    if set(x["sound"] for x in cues) != set(NOTES.values()):
        raise ValueError("Missing animal call or refill sound")
    return "".join(captions), cues


def validate(samples):
    if len(samples) != FPS * SECONDS:
        raise ValueError("A frame observation is missing")
    if any(s["feed"] for s in samples[: 48 * FPS]):
        raise ValueError("Hay visible before refill")
    if not (samples[12 * FPS]["eye"][2] < -4.7 and samples[17 * FPS + 3]["eye"][2] > 0):
        raise ValueError("Did not enter and leave through the barn door")
    for start, end in ((48, 67.5), (67.5, SECONDS)):
        batch = samples[int(start * FPS) : int(end * FPS)]
        if batch[0]["feed"] < 0.99 or batch[-1]["feed"] != 0:
            raise ValueError("Could not verify trough refill and depletion")
        meal = next(s for s in batch if 0.3 < s["feed"] < 0.7)
        if (
            meal["distance"] > 0.15
            or meal["nod"] < 0.28
            or min(batch[i]["distance"] for i in [0, -1]) < 1.6
        ):
            raise ValueError("Cow did not complete the approach, head dip and departure")
    if samples[-1]["meals"] != "2 meals":
        raise ValueError("No second meal")


def play(page, out, stream, audio):
    errors, changes, samples, previous, trace = [], [], [], None, hashlib.sha256()
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("requestfailed", lambda r: errors.append(str(r.failure)))
    page.add_init_script(AUDIO.replace("__RATE__", str(RATE)).replace("__SIZE__", str(RATE * SECONDS)))
    page.goto((out / "farm/index.html").as_uri() + "?capture")
    page.wait_for_selector("body[data-ready=true]", state="attached", timeout=40000)
    page.evaluate("document.querySelector('#hud').hidden=false")
    page.evaluate("document.fonts.ready")
    for i in range(FPS * SECONDS):
        t = i / FPS
        page.evaluate("t=>window.shotTime=t", t)
        apply(page, t)
        snapshot = page.evaluate(
            """dt=>{
            farmView.advance(dt);
            const {camera,eye,cow,feed}=farmView.read();
            return {camera,eye,feed,distance:Math.hypot(cow.feet[0]-1.03,cow.feet[2]-1.69),nod:cow.nod,
            meals:document.querySelector('#meals').textContent,state:document.querySelector('#cow').textContent};
        }""",
            1 / FPS if i else 0,
        )
        samples.append(snapshot)
        state = (snapshot["camera"], snapshot["state"], snapshot["meals"])
        if previous != state or t in ACTIONS:
            changes.append({"frame": i, "t": t, "action": ACTIONS.get(t), **snapshot})
            previous = state
        raw = page.screenshot(type="png")
        stream.write(raw)
        trace.update(raw)
        if i % (FPS * 5) == 0:
            print(t, *state, flush=True)
        if errors:
            raise RuntimeError(errors)
    validate(samples)
    peak = page.evaluate("finishSound()")
    if not 0.03 < peak < 0.995:
        raise ValueError("No audible synthesized waveform or clipping")
    with audio.open("wb") as file:
        for i in range(0, SECONDS * RATE * 4, 49152):
            file.write(base64.b64decode(page.evaluate("i=>portion(i)", i)))
    assert audio.stat().st_size == SECONDS * RATE * 4
    tracks, cues = subtitles(page.evaluate("onsets"))
    return tracks, dict(
        changes=changes,
        sounds=cues,
        pcm_peak=peak,
        pcm_sha256=digest(audio.read_bytes()),
        frames_sha256=trace.hexdigest(),
        observations_sha256=digest(samples),
    )


def run(dest):
    if dest.exists() and any(dest.iterdir()):
        raise FileExistsError("Use an empty output folder")
    dest.mkdir(parents=True, exist_ok=True)
    version = subprocess.check_output(["ffmpeg", "-version"], text=True).splitlines()[0]
    with tempfile.TemporaryDirectory() as td, sync_playwright() as pw:
        path = Path(td)
        inputs = build_farm(path / "farm")
        shutil.copyfile("matterbench/web/mark.svg", path / "mark.svg")
        shutil.copyfile(
            "node_modules/@fontsource-variable/public-sans/files/public-sans-latin-wght-normal.woff2",
            path / "public-sans.woff2",
        )
        browser = pw.chromium.launch(
            chromium_sandbox=os.environ.get("MB_CONTAINER") != "1",
            args=["--enable-unsafe-swiftshader", "--disable-dev-shm-usage", "--mute-audio"],
        )
        page = browser.new_page(
            viewport={"width": WIDTH, "height": HEIGHT}, device_scale_factor=1, service_workers="block"
        )
        silent = path / "frames.mp4"
        audio = path / "track.f32le"
        ff = ["ffmpeg", "-nostdin", "-loglevel", "error"]
        command = ff + [
            "-f",
            "image2pipe",
            "-framerate",
            str(FPS),
            "-c:v",
            "png",
            "-i",
            "pipe:0",
            "-c:v",
            "libx264",
            "-preset",
            "slow",
            "-threads",
            "2",
            "-g",
            str(FPS * 2),
            "-crf",
            "25",
            "-maxrate",
            "2100k",
            "-bufsize",
            "3000k",
            "-pix_fmt",
            "yuv420p",
            str(silent),
        ]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            with encoder.stdin as stream:
                track, details = play(page, path, stream, audio)
            if encoder.wait() != 0:
                raise RuntimeError("Frame encoding failed")
        browser.close()
        mp4 = dest / "walkthrough.mp4"
        subprocess.run(
            ff
            + [
                "-i",
                str(silent),
                "-f",
                "f32le",
                "-ar",
                str(RATE),
                "-ac",
                "1",
                "-i",
                str(audio),
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                "-b:a",
                "96k",
                "-movflags",
                "+faststart",
                str(mp4),
            ],
            check=True,
        )
        write(dest / "walkthrough.vtt", track)
        record = {
            "source": "Authored reference. One continuous capture-clock run. No model evaluation.",
            "frames": FPS * SECONDS,
            "width": WIDTH,
            "height": HEIGHT,
            "fps": FPS,
            "seconds": SECONDS,
            "sample_rate": RATE,
            "inputs": inputs,
            "driver_sha256": digest(Path(__file__).read_bytes()),
            "task_sha256": digest(read("tasks/farm.json")),
            "chromium": browser.version,
            "ffmpeg": version,
            "drag_intervals": DRAGS,
            "files": {f.name: digest(f.read_bytes()) for f in (mp4, dest / "walkthrough.vtt")},
            **details,
        }
        write(dest / "walkthrough.json", record)
        print(f"Recorded {SECONDS} s, {mp4.stat().st_size} bytes and {len(details['sounds'])} audio cues")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    run(parser.parse_args().out)
