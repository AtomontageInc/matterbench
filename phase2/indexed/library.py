"""Import the reviewed text package locally and serve an explicit subset by topic."""

import argparse
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path

PACKAGE = "4be627b1cd831c51b19fee473ef8cf4d36760ad87ced8b1b4f6f80e85fbe1664"
PACKAGE_NAME = "vmatter-indexed-20261217-v1"
DOMAINS = {
    "assets": 5,
    "embed-and-public-api": 5,
    "lua-authoring": 12,
    "run-and-debug": 6,
    "setup-and-connect": 6,
    "world-files": 5,
    "world-lifecycle": 7,
}
# The assigned project already exists. The bridge manages sync and CLI calls.
ALLOWED = {
    "lua-authoring": (*range(1, 11), 12),
    "run-and-debug": (1, 2, 6),
    "world-files": (2, 3),
    "assets": (5,),
}
NOTICE = """Draft project reference. Check the installed SDK and actual behavior.
Use only your project tools. Shell CLI examples describe the service behind those tools.
Use project.push, fetch, run_lua, errors, logs, capture and guest for this project.
Do not install, log in, change settings, upload assets, spend credits or publish.
The current assignment and project tools take precedence over the examples."""


def sha(data):
    return hashlib.sha256(data).hexdigest()


def serialize(obj):
    return (json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode()


def regular(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 65536:
        raise ValueError(f"Expected a small regular file: {path.name}")
    return path.read_bytes()


def prepare(source):
    inputs, installed, topics = {}, {}, {}
    for domain, size in DOMAINS.items():
        name = "vmatter-" + domain
        directory = source / ("indexed-skill." + name)
        if directory.is_symlink() or not directory.is_dir():
            raise ValueError(f"Missing directory for {domain}")
        files = sorted(f for f in directory.iterdir() if f.name != ".DS_Store")
        if len(files) != size + 1 or files[-1].name != "SKILL.md":
            raise ValueError(f"Unexpected files in {domain}")
        for i, file in enumerate(files, 1):
            data = regular(file)
            inputs[file.relative_to(source).as_posix()] = sha(data)
            if file.name == "SKILL.md":
                text = data.decode()
                if not text.startswith("---\nname: " + directory.name + "\ndescription: "):
                    raise ValueError("Unexpected skill header")
                header, body = text.split("\n---\n", 1)
                description = header.splitlines()[2].removeprefix("description: ")
                meta = f"---\nname: {name}\ndescription: {json.dumps(description)}\n---\n"
                data = (
                    meta + "\n" + NOTICE + "\n" + body.replace("indexed-skill.vmatter-", "vmatter-")
                ).encode()
            elif not re.fullmatch(rf"{i:02d}\.vmatter\.[A-Za-z0-9]+\.txt", file.name):
                raise ValueError("Unexpected reference name")
            elif i in ALLOWED.get(domain, ()):
                key = f"{domain}/{i:02d}"
                topics[key] = {"path": f"{name}/{file.name}", "sha256": sha(data)}
            installed[f"{name}/{file.name}"] = data
    inventory = "".join(f"{h}  {name}\n" for name, h in sorted(inputs.items()))
    if len(inputs) != 53 or sha(inventory.encode()) != PACKAGE:
        raise ValueError("The reviewed package digest does not match")
    manifest = {
        "package_sha256": PACKAGE,
        "installed": {k: sha(v) for k, v in installed.items()},
        "topics": topics,
    }
    return installed, manifest


def install(source, dest):
    files, manifest = prepare(source)
    if dest.exists() or dest.is_symlink():
        raise FileExistsError(dest)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp) / "library"
        for name, data in files.items():
            f = stage / name
            f.parent.mkdir(mode=0o700, exist_ok=True, parents=True)
            f.write_bytes(data)
            f.chmod(0o400)
        (stage / "manifest.json").write_bytes(serialize(manifest))
        (stage / "manifest.json").chmod(0o400)
        stage.rename(dest)
    return manifest


def open_library(dest, expected):
    if dest.is_symlink() or not dest.is_dir():
        raise ValueError("Missing indexed library")
    data = regular(dest / "manifest.json")
    if sha(data) != expected:
        raise ValueError("Changed index")
    manifest = json.loads(data)
    if manifest["package_sha256"] != PACKAGE:
        raise ValueError("Unexpected documentation version")
    # Read only approved project references. No path is accepted from a tool call.
    content, index = {}, []
    for domain, numbers in ALLOWED.items():
        for number in numbers:
            key = f"{domain}/{number:02d}"
            entry = manifest["topics"][key]
            file = dest / entry["path"]
            if file.parent != dest / ("vmatter-" + domain) or file.parent.is_symlink():
                raise ValueError("Invalid reference directory")
            raw = regular(file)
            if sha(raw) != entry["sha256"]:
                raise ValueError("Changed project reference")
            title = raw.decode().splitlines()[0].lstrip("# ")
            index.append(f"{key} — {title}")
            content[key] = NOTICE + "\n\n" + raw.decode()
    return {"index": NOTICE + "\n\n" + "\n".join(index), **content}


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    manifest = install(args.source, args.destination)
    checksum = sha(serialize(manifest))
    docs = open_library(args.destination, checksum)
    print(f"{len(manifest['installed'])} files, {len(docs) - 1} project topics, manifest {checksum}")
