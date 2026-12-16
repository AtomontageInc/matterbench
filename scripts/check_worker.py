"""Verify the offline worker with known-good and intentionally broken local programs."""

import argparse
import json
import tempfile
from pathlib import Path

from matterbench.adapters import GUIDES, IMAGE, isolated_parse, practical
from matterbench.budget import Clock
from matterbench.core import command, write


def check():
    image = command(["docker", "image", "inspect", "--format", "{{.Id}}", IMAGE])
    if not image:
        raise ValueError("Build the trusted offline worker image first")
    observed = {"image_id": image, "parsers": [], "browser": []}
    for language, valid, broken in (
        ("lua", 'error("must never execute")', "local x ="),
        ("javascript", 'throw new Error("must never execute")', "function broken("),
    ):
        for source, expected in ((valid, True), (broken, False)):
            result = isolated_parse(source, language, Clock(30))
            assert result["syntax"] is expected and bool(result["errors"]) != expected
            observed["parsers"].append(dict(language=language, source=source, **result))

    cases = [
        ("invalid", "function missing(", (False, False, None, None), "SyntaxError"),
        ("throw", 'throw new Error("runtime marker")', (True, True, False, False), "runtime marker"),
        (
            "missing add-on",
            "import * as T from './three.module.js'; new T.OrbitControls();",
            (True, True, False, False),
            "OrbitControls",
        ),
        ("signal control", (GUIDES / "control.js").read_text(), (True, True, True, True), None),
    ]
    with tempfile.TemporaryDirectory() as td:
        for i, (name, js, expected, message) in enumerate(cases):
            folder = Path(td) / str(i)
            result = practical(js, folder, Clock(60))
            states = tuple(result.get(k) for k in ("syntax", "build", "runtime", "render"))
            assert states == expected and not result.get("probes"), (name, result)
            if message:
                assert any(message in e for e in result["errors"]), (name, result)
            else:
                assert not result["errors"] and (folder / "ground.png").exists()
            observed["browser"].append(dict(control=name, **result))
        # A separate import and a namespace lookup exercise different module layouts.
        original = (GUIDES / "control.js").read_text()
        for layout in ("mapped", "namespace"):
            for binding in ("import", "namespace"):
                declaration = (
                    "import {OrbitControls} from 'three/addons/controls/OrbitControls.js';"
                    if binding == "import"
                    else "const OrbitControls=T.OrbitControls;"
                )
                probe = (
                    original
                    + "\n"
                    + declaration
                    + "\nnew OrbitControls(camera,renderer.domElement).dispose();"
                )
                result = practical(probe, Path(td) / layout / binding, Clock(60), controls=layout)
                expected = binding == "import" or layout == "namespace"
                assert result["runtime"] is expected, (layout, binding, result)
                assert not result.get("probes")
                if expected:
                    assert result["render"]
                else:
                    assert any("OrbitControls" in message for message in result["errors"])
                observed["browser"].append(dict(control=binding, layout=layout, **result))
    return observed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--log", type=Path)
    options = parser.parse_args()
    evidence = check()
    if options.log:
        if options.log.exists():
            raise SystemExit("Use a new log path")
        write(options.log, evidence)
    print(json.dumps(evidence, indent=2))
