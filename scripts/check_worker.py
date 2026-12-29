"""Parse the Virtual Matter guides and iteration probes in an offline, read-only worker."""

import argparse
import hashlib
import json
from pathlib import Path

from matterbench.adapters import GUIDES, SYNTAX_IMAGE, isolated_parse
from matterbench.budget import Clock
from matterbench.core import command, write

PROBES = Path(__file__).resolve().with_name("iteration_tools")


def check():
    image = command(["docker", "image", "inspect", "--format", "{{.Id}}", SYNTAX_IMAGE])
    if not image:
        raise ValueError(f"Build {SYNTAX_IMAGE} from Dockerfile.syntax first")
    scripts = [
        *(GUIDES / name for name in ("attach.lua", "control.lua", "native_state.lua")),
        *(PROBES / name for name in ("tools.lua", "ring.lua", "inspect.lua", "depth.lua")),
    ]
    cases = [
        ("parse without executing", 'error("must never execute")', True),
        ("broken syntax", "local x =", False),
        *((path.name, path.read_text(encoding="utf-8"), True) for path in scripts),
    ]
    checks = []
    for name, source, expected in cases:
        result = isolated_parse(source, "lua", Clock(30), parser_only=True)
        if result["syntax"] is not expected or bool(result["errors"]) == expected:
            raise ValueError(f"Unexpected parser response for {name}: {result}")
        checks.append(dict(name=name, sha256=hashlib.sha256(source.encode()).hexdigest(), **result))
    return dict(image_id=image, language="lua", checks=checks)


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
