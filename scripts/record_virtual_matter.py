"""Reproduce the public subset of the native trials. Never execute submitted code."""

import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from matterbench import virtual_matter as vm  # noqa: E402

DATA = ROOT / "website/bench/data"
PHASE = ROOT / "phase2"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(obj):
    return (json.dumps(obj, indent=2, ensure_ascii=False) + "\n").encode()


def sdk(repo):
    """Compare the same declared Lua surface at the two observed engine commits."""
    entries = []
    for number, commit in vm.REVISIONS.items():

        def read(name):
            return subprocess.check_output(
                ["git", "-C", str(repo), "show", f"{commit}:Resources/Sdk/Montage/{name}"]
            )

        api = read("apiEmmyAtomontage.lua")
        guide = read("Skills/voxel-editing.md")
        names = set(
            re.findall(
                rb"^function ((?:Shape|Vox|Noise)[:.]\w+|Box|Sphere|Capsule|Cylinder|Polyhedron)\(",
                api,
                re.M,
            )
        )
        entries.append(
            {
                "branch": f"release/iteration{number:03}",
                "revision": commit,
                "api_sha256": sha(api),
                "voxel_guide_sha256": sha(guide),
                "functions": sorted(n.decode("ascii") for n in names),
            }
        )
    return {"schema": vm.SDK, "platform": vm.NAME, "iterations": entries}


def inspect_source(payload, checks, recipes):
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        vm.require(set(archive.namelist()) == set(checks), "Unexpected source list")
        found = []
        for name in archive.namelist():
            content = archive.read(name)
            vm.require(sha(content) == checks[name]["sha256"], "Source changed")
            if not name.lower().endswith((".txt", ".lua")):
                continue
            vm.require(
                not re.search(
                    rb"\bMesh\b|AddVertex|AddIndex|PrimitiveTopology|\.mesh\b|LoadModel|VertexBuffer",
                    content,
                    re.I,
                ),
                "Check submitted mesh use",
            )
            if b"VoxelData" in content and b"Vox:Add" in content:
                vm.require(recipes[name]["sha256"] == sha(content), "Recipe differs from audit")
                found.append(sha(content))
    vm.require(found, "No native voxel recipe")
    return sorted(found)


def result(key, archives, amendment, output):
    folder = Path("phase2/results", key, "01/vm")
    local = ROOT / folder
    hashes = {line[66:]: line[:64] for line in (local / "sha256.txt").read_text().splitlines()}

    def read(name):
        path = local / name
        if not path.is_file():
            path = archives / folder / name
        payload = path.read_bytes()
        vm.require(sha(payload) == hashes[name], f"Changed {key} {name}")
        return payload

    row = json.loads(read("result.json"))
    review = row["review"]
    session = row["session"]
    condition = amendment["comparisons"].get(key, "original")
    vm.require(row["protocol"] == amendment["protocol_sha256"], "Protocol changed")
    vm.require(
        row["kind"] == review["kind"] == session["kind"] == "vm"
        and row["turn"] == 1
        and row["slot"] == review["slot"] == key,
        "Wrong scope",
    )
    vm.require(row["source_sha256"] == hashes["source.zip"], "Different source")
    vm.require(review["request_sha256"] == session["user_sha256"], "Different user request")
    vm.require(row["prompt_sha256"] == session["prompt_sha256"], "Different creator input")
    vm.require(all(session[k] == row[k] for k in ("model", "effort", "cli", "task")), "Session mismatch")
    vm.require(
        (b"Use project.skill" in read("prompt.txt")) == (condition == "indexed-v1"), "Guide mismatch"
    )
    construction = json.loads(read("native/construction.json"))
    if archives is not None:
        recipes = inspect_source(
            read("source.zip"), json.loads(read("source.json")), construction["changed_files"]
        )
    else:
        recipes = sorted(
            e["sha256"]
            for n, e in construction["changed_files"].items()
            if n in json.loads(read("source.json")) and {"volume", "brush"} <= e["lines"].keys()
        )
        vm.require(recipes, "No native source record")
    render = json.loads(read("render.json"))
    vm.require(
        render["engine"]["live"] and render["engine"]["running_iteration"] == "iteration079",
        "Unexpected engine",
    )
    frames = {
        d["file"]: {k: d[k] for k in ("sha256", "pose", "wait_ms", "warmup_sha256")}
        for d in render["images"]
    }
    frames["first.jpg"] = {
        "sha256": row["early_capture"]["sha256"],
        "elapsed_s": row["early_capture"]["by_seconds"],
    }
    for name, info in frames.items():
        vm.require(hashes[name] == info["sha256"] == review["evidence_digest"][name], "Different capture")
        path = "media/vm/" + key + "/" + name
        output[path] = read(name) if archives is not None else (DATA / path).read_bytes()
    native = json.loads(read("native/inventory.json"))
    inputs = {}
    for name in sorted(hashes):
        if not re.fullmatch(r"native/(?:parts|inventory|landmarks(?:-[01])?)\.csv", name):
            continue
        vm.require(review["evidence_digest"][name] == hashes[name], "Evidence changed")
        target = key + "-" + Path(name).name
        output[target] = read(name)
        inputs[target] = hashes[name]
    rules = {k: v["outcome"] for k, v in review["requirements"].items()}
    vm.require(
        sum(v == "verified" for v in rules.values()) == review["counts"]["verified"]
        and len(rules) == review["counts"]["applicable"],
        "Changed grading",
    )
    return {
        "id": key,
        "title": row["title"],
        "task": row["task"],
        "play": row["play"],
        "platform": vm.NAME,
        "branch": "release/iteration079",
        "revision": render["engine"]["running_commit"],
        "model": row["model"],
        "effort": row["effort"],
        "cli": row["cli"],
        "condition": condition,
        "bridge_sha256": session["bridge_sha256"],
        "guide_calls": session["tools"].get("skill", 0),
        "started_utc_s": session["start"],
        "elapsed_s": session["duration"],
        "budget_s": session["allocated_seconds"],
        "timeout": session["timeout"],
        "brief_sha256": session["user_sha256"],
        "prompt_sha256": row["prompt_sha256"],
        "protocol_sha256": row["protocol"],
        "source_sha256": row["source_sha256"],
        "result_sha256": hashes["result.json"],
        "recipe_sha256": recipes,
        "inspection_sha256": hashes["native/construction.json"],
        "inventory": {k: native[k] for k in ("nonempty", "editable", "mesh", "unreadable", "scope")},
        "measurements": inputs,
        "checks": rules,
        "frames": frames,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--archives",
        type=Path,
        help="Local copy of the archived evidence root, for a full source and image review",
    )
    parser.add_argument("--sdk", type=Path, help="Local Git checkout containing both engine revisions")
    parser.add_argument(
        "--write", action="store_true", help="Refresh public records after checking the original inputs"
    )
    args = parser.parse_args()
    if args.write and (not args.archives or not args.sdk):
        parser.error("--write requires both original sources")
    lock = (PHASE / "indexed/lock.json").read_bytes()
    output = {}
    tools = json.loads((DATA / "iterations.json").read_bytes())
    if args.sdk:
        vm.require(sdk(args.sdk) == vm.sdk_only(tools), "SDK declarations changed")
    study = {
        "schema": vm.STUDY,
        "platform": vm.NAME,
        "amendment_sha256": sha(lock),
        "runs": [result(k, args.archives, json.loads(lock), output) for k in vm.SLOTS],
    }
    output.update(
        {
            "worlds.json": encode(study),
            "iterations.json": (DATA / "iterations.json").read_bytes(),
            "worlds.csv": vm.table(study),
        }
    )
    vm.validate(study, tools, output.__getitem__, media=True)
    for name, blob in output.items():
        target = DATA / name
        if args.write:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(blob)
        else:
            vm.require(target.read_bytes() == blob, f"Different public record {name}")
    print(
        f"{len(output)} Virtual Matter files agree. Source archives {'inspected' if args.archives else 'omitted'}. SDK {'inspected' if args.sdk else 'omitted'}."
    )


if __name__ == "__main__":
    main()
