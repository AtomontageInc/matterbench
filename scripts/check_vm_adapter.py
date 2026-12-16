"""Drive the published CLI with in-memory service doubles. No engine and no network path."""

import os
from pathlib import Path
import shlex
import tempfile
from unittest.mock import patch

from PIL import Image

from matterbench.adapters import GUIDES, VM
from matterbench.budget import Clock, Halt
from matterbench.core import lines, read, write


def simulate(cli, node):
    """Call only from an integrity-checked temporary installation."""
    fixture = Path(__file__).with_name("vm_fixture.mjs").resolve()
    with tempfile.TemporaryDirectory(prefix="mb-offline-vm-") as work:
        base = Path(work).resolve()
        profile = base / "profile"
        write(profile / "test-only", "simulation")
        write(profile / "credentials.json", {"access_token": "simulation", "expires_at": 4102444800000})
        write(profile / "scenario", "normal")
        pattern = Image.new("RGB", (64, 64), "white")
        pattern.paste("black", (0, 0, 32, 64))
        pattern.save(profile / "test-pattern.png")
        bindir = base / "bin"
        shim = bindir / "virtualmatter"
        command = shlex.join([str(node), "--import", fixture.as_uri(), str(cli)])
        write(shim, "#!/bin/sh\nexec " + command + ' "$@"\n')
        shim.chmod(0o700)
        env = {
            "PATH": os.pathsep.join([str(bindir), "/usr/bin", "/bin"]),
            "HOME": str(base),
            "TMPDIR": str(base),
            "VIRTUALMATTER_API_BASE": "https://service.invalid",
            "VIRTUALMATTER_OIDC_DISCOVERY": "https://service.invalid/discovery",
            "VIRTUALMATTER_CONFIG_DIR": str(profile),
        }
        code = (GUIDES / "control.lua").read_text()
        with patch.dict(os.environ, env, clear=True):
            vm = VM(base, Clock(55), "contract-test")
            log = base / "metadata/events.jsonl"
            vm.start(log)
            assert read(log.parent / "private-editor.json")["id"] == "simulated"
            assert "simulation" in read(log.parent / "engine.json")["response"]
            ok = vm.deploy(code, base / "clean/captures")
            assert ok["runtime"] and ok["render"] and not ok["probes"]
            assert (profile / "saved-source").read_text() == code
            write(profile / "scenario", "engine-error")
            failed = vm.deploy(code, base / "dirty/captures")
            assert not failed["runtime"] and failed["errors"] == ["test message"]
            for mode, status in (("lua-error", "runtime_error"), ("unknown", "outcome_unknown")):
                write(profile / "scenario", mode)
                try:
                    vm.deploy(code, base / mode / "captures")
                except Halt as e:
                    assert e.status == status, e.status
                else:
                    raise RuntimeError(f"Missed {mode}")
        trace = (profile / "trace").read_text().splitlines()
        assert trace.count("make") == trace.count("write") == trace.count("read") == 1
        assert trace.count("attach") == 4 and trace.count("version") == 1 and trace.count("advance") >= 2
        assert not any(e.startswith("unexpected") for e in trace)
        poses = [e.removeprefix("capture ") for e in trace if e.startswith("capture ")]
        assert poses == ["0,12,17,0,-32,0", "0,1.6,6,0,4,0", "4,4,5,38,0,0"] * 2, poses
        tools = [event for p in base.glob("*/tools.jsonl") for event in lines(p)]
        assert len([e for e in tools if e["operation"] == "errors" and e["tool"] == "atomo"]) == 1
        return {
            "transport": "Synthetic Fetch responses in the CLI process. Network sockets disabled.",
            "engine": False,
            "published": False,
            "real_credential": False,
            "commands": len(tools) + len(lines(log)),
            "make_calls": trace.count("make"),
            "uploads": trace.count("write"),
            "readbacks": trace.count("read"),
            "capture_poses": poses[:3],
            "checked": [
                "fresh mirror",
                "version response",
                "exact Lua bytes",
                "reload before attachment",
                "unchanged push",
                "three camera parameters",
                "engine errors",
                "Lua error",
                "unknown outcome stopped",
            ],
        }
