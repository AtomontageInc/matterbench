"""Original one-shots and seamless wheel or motor noise. No music, downloads or services."""

import array
import math
import random
import subprocess
import sys
import shutil

RATE = 24000


def palette(d):
    """Choose foley for the moving assembly. Preserve the requested auxiliary cue."""
    drives = [p["drive"][0] for p in d["parts"]]
    wood = sum(b[1] == "wood" for p in d["parts"] for b in p["brushes"])
    if d["mode"] == "ride":
        mechanism = "wheel"
    elif d["mode"] == "index":
        mechanism = "ratchet"
    elif d["mode"] in ("latch", "spring"):
        mechanism = "air" if d["cue"] == "hiss" else "timber" if wood >= 8 else "ratchet"
    elif "reciprocate" in drives or "stroke" in drives:
        mechanism = "piston"
    elif any(d in drives for d in ("wave", "rock", "sweep")) or drives.count("spin") >= 3 or wood >= 12:
        mechanism = "gears"
    else:
        mechanism = "motor"
    return {"cue": d["cue"], "click": "knock" if wood >= 8 else "click", "mechanism": mechanism}


def pcm(effect, seed):
    rng = random.Random(seed)
    length = {
        "click": 0.18,
        "wheel": 1.0,
        "motor": 1.0,
        "piston": 1.0,
        "air": 1.0,
        "timber": 1.0,
        "ratchet": 1.0,
        "gears": 1.0,
        "knock": 0.21,
        "bell": 1.15,
        "horn": 0.5,
        "chime": 1.21,
        "clack": 0.32,
        "chirp": 0.46,
        "hiss": 0.64,
    }[effect]
    result = array.array("h")
    filt = 0
    tune = 0.958 + seed % 9 * 0.011
    for i in range(round(RATE * length)):
        t = i / RATE
        a = t * math.tau
        noise = rng.uniform(-1, 1)
        filt = 0.86 * filt + 0.14 * noise
        if effect in ("bell", "chime"):
            base = (1140 if effect == "bell" else 687) * tune
            y = 0
            for offset, amp in ((0, 0.84), (0.106, 0.39)):
                u = t - offset
                if u >= 0:
                    y += amp * sum(
                        level * math.exp(-u * decay) * math.sin(u * math.tau * base * ratio)
                        for ratio, level, decay in (
                            (1, 0.59, 4.6),
                            (1.014, 0.18, 4.2),
                            (2.65, 0.22, 9),
                            (3.81, 0.1, 15),
                        )
                    )
                    y += noise * 0.09 * math.exp(-u * 170)
        elif effect == "motor":
            y = (
                0.155 * math.sin(77 * a)
                + 0.055 * math.sin(154 * a)
                + (0.5 + 0.18 * math.sin(16 * a)) * filt
            )
        elif effect == "wheel":
            beat = t % (1 / 14)
            y = 0.28 * filt + math.exp(-beat * 420) * (
                0.58 * noise + 0.22 * math.sin(beat * math.tau * 1741)
            )
        elif effect == "piston":
            # Two exhausts and a dry wrist-pin impact per revolution.
            phase = t % 0.5
            breath = (noise - filt) * (0.045 + 0.33 * math.sin(phase * math.tau) ** 6)
            strike = math.exp(-phase * 49) * (0.42 * math.sin(phase * math.tau * 128 * tune) + 0.3 * noise)
            y = breath + strike + 0.18 * filt
        elif effect == "air":
            y = 0.38 * (noise - filt) * (0.8 + 0.07 * math.sin(7 * a)) + 0.15 * filt
        elif effect == "timber":
            # Short grains of friction on a sliding board.
            u = t % (1 / 17)
            y = 0.55 * filt + (0.11 * noise + 0.15 * math.sin(u * math.tau * 215 * tune)) * math.exp(
                -u * 87
            )
        elif effect in ("ratchet", "gears"):
            teeth = 13 if effect == "ratchet" else 8
            u = t % (1 / teeth)
            force = 0.52 if int(t * teeth) % 2 == 0 else 0.34
            y = 0.165 * filt + force * math.exp(-u * 154) * (
                0.53 * noise
                + 0.37 * math.sin(u * math.tau * 1630 * tune)
                + 0.32 * math.sin(u * math.tau * 423 * tune)
            )
            if effect == "gears":
                y += 0.043 * math.sin(96 * a + 0.11 * math.sin(a * 8))
        elif effect == "knock":
            y = 0.38 * noise * math.exp(-t * 145) + (
                0.57 * math.sin(a * 191 * tune) + 0.21 * math.sin(a * 539 * tune)
            ) * math.exp(-t * 34)
        elif effect == "horn":
            y = (
                math.tanh(2.6 * math.sin(376 * a * tune) + 1.2 * math.sin(511 * a * tune))
                * 0.38
                * min(1, t * 27, (length - t) * 11)
            )
        elif effect == "chirp":
            y = (
                0.46
                * math.sin(a * (1040 + 452 * math.sin(9 * t)) * tune)
                * math.sin(math.pi * t / length) ** 2
            )
        elif effect == "hiss":
            y = (noise - filt) * 0.43 * math.sin(math.pi * t / length)
        else:
            y = 0
            for start, freq in ((0, 725), (0.048, 321)):
                u = t - start
                if u >= 0:
                    y += (noise * 0.5 + 0.52 * math.sin(u * math.tau * freq * tune)) * math.exp(
                        -u * (65 if effect == "click" else 35)
                    )
        if length != 1:
            y *= min(1, t * 1300, (length - t) * 60)
        result.append(round(max(-0.94, min(0.94, y)) * 28000))
    if sys.byteorder == "big":
        result.byteswap()
    return result.tobytes()


def sounds(d, folder, seed):
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg with libvorbis is needed for Virtual Matter sounds")
    for slot, effect in palette(d).items():
        out = folder / ("MF " + slot + ".ogg")
        subprocess.run(
            [
                ffmpeg,
                "-v",
                "error",
                "-nostdin",
                "-f",
                "s16le",
                "-ar",
                str(RATE),
                "-ac",
                "1",
                "-i",
                "pipe:0",
                "-c:a",
                "libvorbis",
                "-flags:a",
                "+bitexact",
                "-fflags",
                "+bitexact",
                "-q:a",
                "5",
                "-map_metadata",
                "-1",
                str(out),
            ],
            input=pcm(effect, seed),
            timeout=15,
            check=True,
        )
