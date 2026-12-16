"""Package the independently authored farm illustration. No model input is used here."""

import shutil
import subprocess
from pathlib import Path
from . import PKG
from .core import digest, read, write

FILES = ("index.html", "farm.css", "main.js", "animals.js", "audio.js", "land.js", "shapes.js")
CAPTURES = ("overview", "herd", "barn", "refill", "eating", "departure")
RECORDING = ("walkthrough.mp4", "walkthrough.vtt")


def build_farm(path):
    root = PKG / "farm"
    for name in FILES:
        if (root / name).is_symlink() or not (root / name).is_file():
            raise ValueError("Missing or linked authored farm source")
    for name in ("index.html", "farm.css"):
        write(path / name, (root / name).read_bytes())
    bundle = subprocess.run(
        [
            "node_modules/.bin/esbuild",
            str(root / "main.js"),
            "--bundle",
            "--minify",
            "--legal-comments=inline",
            "--format=iife",
            "--log-level=error",
        ],
        capture_output=True,
        check=True,
    )
    write(path / "farm.js", bundle.stdout)
    shutil.copyfile("node_modules/three/LICENSE", path / "THREE-LICENSE.txt")
    return {f: digest((root / f).read_bytes()) for f in FILES}


def include_farm(path, task):
    hashes = build_farm(path / "farm")
    folder = Path("docs/farm-reference")
    if not (folder / "checks.json").is_file():
        return {"captures": []}
    report = read(folder / "checks.json")
    if report["inputs"] != hashes or report["task_sha256"] != digest(task):
        raise ValueError("Recheck the authored farm after changing its code or task")
    for name in CAPTURES:
        image = folder / f"{name}.png"
        if image.is_symlink() or digest(image.read_bytes()) != report["captures"][name]:
            raise ValueError("Authored farm frame changed")
        shutil.copyfile(image, path / "farm" / image.name)
    write(path / "farm/checks.json", report)
    write(path / "farm/task.json", task)
    result = {"captures": list(CAPTURES), "checks": report["checks"]}
    if (folder / "walkthrough.json").is_file():
        result["recording"] = include_recording(folder, path / "farm", hashes, task)
    return result


def include_recording(folder, dest, hashes, task):
    log = folder / "walkthrough.json"
    clip = read(log)
    driver = Path("scripts/record_farm.py")
    if (
        log.is_symlink()
        or clip["inputs"] != hashes
        or clip["task_sha256"] != digest(task)
        or clip["driver_sha256"] != digest(driver.read_bytes())
        or (clip["seconds"], clip["fps"], clip["frames"]) != (82, 20, 1640)
        or (clip["width"], clip["height"]) != (1024, 640)
        or set(clip["files"]) != set(RECORDING)
    ):
        raise ValueError("Recheck the authored farm recording against its task, code and driver")
    events = clip["changes"]
    refills = [(e["t"], e["action"]) for e in events if e["action"] in ("e", "click refill")]
    if (
        refills != [(48, "click refill"), (67.5, "e")]
        or events[-1]["meals"] != "2 meals"
        or sum(e["state"] == "Eating hay" for e in events) != 2
        or sum(e["sound"] == "Trough refill chime" for e in clip["sounds"]) != 2
    ):
        raise ValueError("Verify the recording timeline before presenting the two meals")
    for name in RECORDING:
        file = folder / name
        if file.is_symlink() or digest(file.read_bytes()) != clip["files"][name]:
            raise ValueError("Farm recording or captions changed")
    for name in RECORDING:
        shutil.copyfile(folder / name, dest / name)
    shutil.copyfile(log, dest / log.name)
    return {
        "seconds": clip["seconds"],
        "bytes": (folder / "walkthrough.mp4").stat().st_size,
        "sounds": len(clip["sounds"]),
    }
