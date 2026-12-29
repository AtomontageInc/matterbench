"""Publish only the selected measurements from fresh, empty native Studio probes."""

import argparse
from pathlib import Path
import json
import sys
import hashlib

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
from record_virtual_matter import DATA, sdk, vm  # noqa: E402

STEPS = ("tools", "ring", "inspect", "depth")
SCRIPTS = {k: (BASE / "iteration_tools" / (k + ".lua")).read_bytes() for k in STEPS}
FIELDS = {"pending", "mesh_count", "occupied", "editable", "density", "origin", "center", "size", "samples"}


def read(root, file):
    return json.loads((root / (file + ".json")).read_bytes())


def extract(folder, expected):
    def checked(filename):
        data = read(folder, filename)
        reply = (folder / (filename + ".stdout")).read_bytes().strip()
        vm.require(reply.startswith(b"NATIVE_START") and reply.endswith(b"NATIVE_END"), "Incomplete probe")
        vm.require(
            data == json.loads(reply.removeprefix(b"NATIVE_START").removesuffix(b"NATIVE_END")),
            "Different server results",
        )
        return data

    ver = checked("version")
    launch = read(folder, "launch")
    vm.require("--network=none" in launch and "--pull=never" in launch, "Require isolated Studio")
    vm.require(ver["hash"] == expected["revision"] and ver["branch"] == expected["branch"], "Wrong Studio")
    measured = {name: checked(name) for name in STEPS}
    for key, source in SCRIPTS.items():
        vm.require((folder / (key + ".lua")).read_bytes() == source, "Different test input")
    vm.require(
        measured["inspect"].keys() == FIELDS
        and all(row.keys() == {"hit", "from"} for row in measured["inspect"]["samples"]),
        "Unexpected inspection data",
    )
    return {"build": ver["version"], "measurement": measured}


def project(repo, records):
    selected = sdk(repo)
    tools = {
        "schema": vm.TOOLS,
        "platform": vm.NAME,
        "probe_sha256": {k: hashlib.sha256(data).hexdigest() for k, data in SCRIPTS.items()},
        "iterations": [],
    }
    sessions = set()
    for number, header in zip(vm.REVISIONS, selected["iterations"], strict=True):
        runs = []
        for repeat in (1, 2):
            folder = records / f"matched{repeat}-{number}"
            ident = (folder / "container.id").read_text().strip()
            vm.require(ident and ident not in sessions, "Expected a fresh engine")
            sessions.add(ident)
            runs.append(extract(folder, header))
        vm.require(runs[0]["build"] == runs[1]["build"], "Changed version")
        declared = header.pop("functions")
        measured = runs[0]["measurement"]["tools"]
        available = sorted(k for k, t in measured.items() if t in ("function", "constructed"))
        tools["iterations"].append(
            {
                **header,
                "build": runs[0]["build"],
                "declared": declared,
                "functions": available,
                "observations": [r["measurement"] for r in runs],
            }
        )
    return tools


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sdk", required=True, type=Path)
    parser.add_argument("--records", required=True, type=Path)
    parser.add_argument(
        "--write", action="store_true", help="Replace only the reviewed iteration measurements"
    )
    args = parser.parse_args()
    doc = project(args.sdk, args.records)
    vm.validate_iterations(doc)
    output = DATA / "iterations.json"
    if args.write:
        output.write_text(json.dumps(doc, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    else:
        vm.require(json.loads(output.read_bytes()) == doc, "Different iteration measurement")
    print(
        "Both revisions, two fresh sessions each, identical Lua inputs. Native inventory and ring checks passed."
    )


if __name__ == "__main__":
    main()
