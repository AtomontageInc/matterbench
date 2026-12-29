"""Exercise the actual stdio tool boundary without a model, editor or browser session."""

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import condition
import library


def exchange(root, slot, kind, expected):
    base = root / (slot + "-" + kind)
    log = base / "telemetry"
    log.mkdir(parents=True)
    (base / "work").mkdir()
    now = time.time()
    (log / "runtime.json").write_bytes(library.serialize({"turn": 1, "start": now, "until": now + 60}))
    topics = ["index", "lua-authoring/05", "../manifest.json", "world-lifecycle/06", "/etc/passwd"]
    requests = [{"id": 0, "method": "tools/list"}]
    for i, t in enumerate(topics, 1):
        requests.append(
            {"id": i, "method": "tools/call", "params": {"name": "skill", "arguments": {"topic": t}}}
        )
    proc = subprocess.run(
        [sys.executable, "-IB", str(condition.HERE / "project.py"), str(base), kind],
        cwd=base / "work",
        input="".join(json.dumps(msg) + "\n" for msg in requests),
        capture_output=True,
        timeout=30,
        text=True,
        check=False,
    )
    if proc.returncode:
        raise RuntimeError(proc.stderr[-500:])
    response = [json.loads(row)["result"] for row in proc.stdout.splitlines()]
    names = {m["name"] for m in response[0]["tools"]}
    allowed = (
        {"time_left", "preview", "errors"}
        if kind == "three"
        else {"time_left", "guest", "capture", "push", "fetch", "read_synced", "logs", "run_lua", "errors"}
    )
    if expected:
        allowed.add("skill")
        assert "GetBounds" in response[2]["content"][0]["text"]
        assert "lua-authoring/05" in response[1]["content"][0]["text"]
    assert names == allowed
    assert [r["isError"] for r in response[1:]] == [not expected, not expected, True, True, True]
    assert not list((base / "work").iterdir())
    print(slot, kind, "verified", len(names), "tools, indexed lookup", expected)


def test(library_root=None):
    if not __debug__:
        raise RuntimeError("Enable assertions for the test")
    print("Condition", condition.verify())
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        exchange(root, "l02", "vm", False)
        exchange(root, "v02", "three", False)
        if library_root:
            docs = library.open_library(library_root, condition.MANIFEST)
            assert len(docs) == 18
            for key, sha in json.loads((library_root / "manifest.json").read_text())["installed"].items():
                assert library.sha(library.regular(library_root / key)) == sha
            folder = root / library.PACKAGE_NAME
            shutil.copytree(library_root, folder)
            exchange(root, "v02", "vm", True)
            guide = next((folder / "vmatter-lua-authoring").glob("05.*.txt"))
            guide.chmod(0o600)
            guide.write_bytes(b"changed")
            try:
                library.open_library(folder, condition.MANIFEST)
            except ValueError as exc:
                assert "Changed project reference" in str(exc)
            else:
                raise AssertionError("Modified guide was accepted")
            print("Checked all installed files and rejected a modified guide")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--library", type=Path)
    test(parser.parse_args().library)
