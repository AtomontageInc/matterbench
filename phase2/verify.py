"""Verify the frozen protocol and replay the numeric C01 checks without running a creator."""

from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
REGISTRATION = "e882d216cc52c7bc3864c2fdfc4f0e9192bf2e5f90e0912a9da44b517ae57827"


def require(passed: bool, detail: str) -> None:
    if not passed:
        raise ValueError(detail)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read(path: Path):
    return json.loads(path.read_bytes())


def rows(path: Path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def safe_file(root: Path, name: str) -> Path:
    item = root / name
    require(not item.is_symlink() and item.resolve().is_relative_to(root.resolve()), name)
    require(item.is_file(), name)
    return item


def manifest(root: Path, name: str) -> None:
    for line in (root / name).read_text(encoding="utf-8").splitlines():
        digest, member = line.split("  ", 1)
        require(sha(safe_file(root, member).read_bytes()) == digest, member)


MOBILE = "f5d01d87fb8901e2706e99bc348c397fdbb0abf5cbe9fd50c2a5c8c989ff48b6"
VOXEL = "653d110e4a30af263a8453c12560e26de016d72e01977545984a438ce8fc5d3a"


def check_registration(folder: Path, expected: str) -> None:
    file = folder / "protocol.json"
    require(sha(file.read_bytes()) == expected, "The registered condition differs")
    plan = read(file)
    if expected == MOBILE:
        require(plan["supersedes"]["protocol_sha256"] == REGISTRATION, "Previous registration")
        require(plan["supersedes"]["retained_excluded_pairs"] == {"e01": 4}, "Earlier results")
        require("e01" not in plan["pairs"], "Do not pool the earlier town pair")
    if expected == VOXEL:
        require(plan["supersedes"]["protocol_sha256"] == MOBILE, "Previous registration")
        require(plan["supersedes"]["retained_excluded_pairs"] == {"e01": 4, "e02": 4}, "Archive")
        require(not {"e01", "e02"}.intersection(plan["pairs"]), "Earlier attempts stay separate")
        require({"medium.py", "inspection.lua"} <= plan["checksums"].keys(), "Medium instructions")
    for name, digest in plan["checksums"].items():
        require(sha(safe_file(folder, name).read_bytes()) == digest, name)
    criteria = read(folder / "criteria.json")
    total = 0
    for task, details in plan["tasks"].items():
        for number, (req, original) in enumerate(
            zip(details["requests"], criteria[task]["turns"], strict=True), 1
        ):
            require(req["number"] == number, task)
            if expected in (MOBILE, VOXEL):
                require("phone in portrait and landscape" in req["brief"], task)
                ids = [row["id"] for row in req["requirements"]]
                require(ids.count("touch") == int(number == 1), "Touch starts once per world")
                if expected == VOXEL:
                    require("native medium" in req["brief"], task)
                    require(ids.count("medium") == int(number == 1), "Medium starts once per world")
            require(req["brief"].startswith(original["prompt"]), task)
            require(sha(req["brief"].encode()) == req["brief_sha256"], task)
            require(req["requirements"] == original["requirements"], task)
            total += 6
    require(total == plan["planned_requests"] == 72, "Request count")
    require(len(set(plan["pairs"])) * 2 == plan["creations"] == 18, "Creation count")


def check_package(folder: Path) -> None:
    index = read(folder / "source.json")
    with ZipFile(folder / "source.zip") as archive:
        require(sorted(archive.namelist()) == sorted(index), "Unexpected or duplicate archive entries")
        for record in archive.infolist():
            name = record.filename
            path = PurePosixPath(name)
            require(not path.is_absolute() and ".." not in path.parts and "\\" not in name, name)
            require(record.file_size == index[name]["bytes"] < 8_000_000, name)
            require(sha(archive.read(record)) == index[name]["sha256"], name)
    session = read(folder / "session.json")
    require(session["prompt_sha256"] == sha((folder / "prompt.txt").read_bytes()), "Prompt hash")
    require(len(rows(folder / "activity.csv")) == session["actions"], "Activity count")
    evidence = read(folder / "evidence.json")
    for item in evidence["captures"] + read(folder / "early.json"):
        require(sha(safe_file(folder, item["file"]).read_bytes()) == item["sha256"], item["file"])


def beam_speed(arm: str, data: dict, route: list[dict]) -> float:
    if arm == "vm":
        speed = []
        directions = data["directions"]
        for a, b in zip(directions, directions[1:]):
            angle = math.atan2(b[1], b[3]) - math.atan2(a[1], a[3])
            shortest = math.atan2(math.sin(angle), math.cos(angle))
            speed.append(abs(math.degrees(shortest)) / (b[0] - a[0]))
    else:
        speed = []
        for a, b in zip(route[::30], route[30::30]):
            angle = float(b["beam_yaw_rad"]) - float(a["beam_yaw_rad"])
            speed.append(abs(math.degrees(angle)) / (float(b["s"]) - float(a["s"])))
    require(len(speed) >= 2, "Insufficient measurements")
    return sum(speed) / len(speed)


def inspect(folder: Path, arm: str) -> dict:
    check_package(folder)
    truth = read(folder / "evidence.json")
    route = rows(folder / "route.csv")
    samples = rows(folder / "support.csv")
    checks = [bool(row["hit_y"]) and abs(float(row["y"]) - float(row["hit_y"])) <= 0.30 for row in samples]
    support = {"observed": len(checks), "within_30cm": sum(checks)}
    require(truth["support"] == support, f"{arm} support count")
    speed = beam_speed(arm, truth, route)
    session = read(folder / "session.json")
    net = float(route[-1]["y"]) - float(route[0]["y"])
    return {
        "actions": session["actions"],
        "duration": session["duration"],
        "support": support,
        "beam_deg_s": round(speed, 3),
        "route_net_rise_m": round(net, 2),
    }


def main() -> None:
    check_registration(ROOT / "registration", REGISTRATION)
    check_registration(ROOT / "registration-mobile", MOBILE)
    check_registration(ROOT / "registration-voxel", VOXEL)
    cal = ROOT / "calibration"
    manifest(cal, "SHA256SUMS")
    results = read(cal / "pair.json")
    common = (cal / "brief.txt").read_bytes()
    print("Three protocols verified. Protocol 03 has 18 registered creations and 72 planned requests.")
    print("Four earlier requests per world in E01 and E02 are reported separately.")
    print("Calibration C01 is excluded from scoring.")
    for arm in ("vm", "three"):
        session = read(cal / arm / "session.json")
        require(session["user_sha256"] == sha(common), arm)
        require((cal / arm / "prompt.txt").read_bytes().startswith(common), arm)
        stats = inspect(cal / arm, arm)
        require(stats["support"] == results[arm]["support"], arm)
        require(abs(stats["beam_deg_s"] - results[arm]["avg_beam_deg_s"]) < 0.002, arm)
        print(arm, json.dumps(stats, sort_keys=True))
    print("This verifies the recorded files and measurements. Fresh runtime tests are separate.")


if __name__ == "__main__":
    main()
