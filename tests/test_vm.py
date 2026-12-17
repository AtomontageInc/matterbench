"""Contract simulator, never an engine or remote credential test."""

import json
from pathlib import Path
import pytest
from PIL import Image
from matterbench.adapters import VM, vm_environment
from matterbench.budget import Clock, Halt
from matterbench.core import lines, write


def test_vm_production_guard(checkout, monkeypatch):
    for base in [
        "https://make.virtualmatter.ai",
        "http://vm.example.test",
        "https://virtualmatter.ai",
        "https://make.virtualmatter.ai.:443",
        "https://API.VirtualMatter.ai",
        "https://a@make.virtualmatter.ai",
        "https://%6dake.virtualmatter.ai",
        "https://example.test?live",
    ]:
        monkeypatch.setenv("VIRTUALMATTER_API_BASE", base)
        monkeypatch.setenv("VIRTUALMATTER_CONFIG_DIR", str(checkout / "identity"))
        with pytest.raises(Halt):
            vm_environment()


def setup(monkeypatch, checkout):
    monkeypatch.setenv("VIRTUALMATTER_API_BASE", "https://bench.example.test")
    monkeypatch.setenv("VIRTUALMATTER_CONFIG_DIR", str(checkout / "identity"))
    monkeypatch.setenv("OPENAI_API_KEY", "test-never-shared")
    monkeypatch.setattr("matterbench.adapters.shutil.which", lambda cmd: "vm")


def test_vm_sequence_and_semantic_errors(checkout, monkeypatch):
    setup(monkeypatch, checkout)
    commands = []
    error = []
    captures = []
    waits = []
    monkeypatch.setattr("matterbench.vm_capture.time.sleep", waits.append)

    def mock(args, seconds, env, cwd):
        commands.append(args[1])
        assert "OPENAI_API_KEY" not in env
        assert Path(env["HOME"]) == checkout / "home"
        body = {}
        if args[1] == "make":
            m = Path(args[3])
            write(m / ".virtualmatter.json", {"framing_id": "editor"})
            body = dict(
                id="test-fixture", edit_url="https://private.invalid/edit", framing_id="editor", region="EU"
            )
        elif args[1] == "screenshot":
            out = args[args.index("--out") + 1]
            captures.append((args[2:6], Path(out), len(waits)))
            im = Image.new("RGB", (64, 64), "white")
            im.paste("#000", (0, 0, 32, 32))
            im.save(out)
        elif args[1] == "errors":
            body = json.dumps({"server_errors": error, "client_errors": []})
        elif args[1] == "atomo" and args[3] == "errors":
            assert args[2:] == ["--", "errors", "--after-reload", "World.lua"]
        elif args[1] == "atomo":
            assert args[2:4] == ["--", "run-lua"] and "AssetPathInMontage" in args[4]
        elif args[1] == "push":
            assert "World.lua" in args and "--force" not in args
            body = [{"path": "World.lua", "status": "pushed"}]
        return 0, json.dumps(body).encode(), b""

    monkeypatch.setattr("matterbench.adapters.limited", mock)
    vm = VM(checkout, Clock(30), "trial")
    vm.start(checkout / "log/events.jsonl")
    obs = vm.deploy("return {}", checkout / "shot")
    assert obs["render"] and obs["runtime"] and obs["probes"] == {}
    assert commands == [
        "whoami",
        "make",
        "run-lua",
        "push",
        "atomo",
        "atomo",
        *(["screenshot"] * 6),
        "errors",
    ]
    assert waits == [2, 2, 2]
    for i, name in enumerate(("overview", "ground", "detail")):
        warm, still = captures[2 * i : 2 * i + 2]
        assert warm[0] == still[0]
        assert warm[1] == checkout / "shot" / "warmup" / (name + ".png")
        assert still[1] == checkout / "shot" / (name + ".png")
        assert (warm[2], still[2]) == (i, i + 1)
    error.append("script failed")
    assert not vm.deploy("error('x')", checkout / "shot2")["runtime"]
    assert commands.count("make") == 1 and "publish" not in commands
    before = len(commands)
    write(vm.mirror / ".virtualmatter.json", {"framing_id": "different"})
    with pytest.raises(Halt, match="does not match"):
        vm.deploy("return {}", checkout / "shot3")
    assert len(commands) == before


def test_no_retry_after_unknown_exit(checkout, monkeypatch):
    setup(monkeypatch, checkout)
    monkeypatch.setattr("matterbench.adapters.limited", lambda *a, **kw: (3, b"", b"timeout"))
    with pytest.raises(Halt, match="Do not retry") as err:
        VM(checkout, Clock(1), "trial").start(checkout / "log")
    assert err.value.status == "outcome_unknown" and len(lines(checkout / "log")) == 1


def test_vm_profile_cannot_link_live_credentials(checkout, monkeypatch):
    setup(monkeypatch, checkout)
    profile = checkout / "identity"
    profile.mkdir()
    (profile / "credentials.json").symlink_to(checkout / "some-other-profile")
    with pytest.raises(Halt):
        vm_environment()


def test_creation_record_allows_only_the_published_progress_prefix():
    from matterbench.adapters import created_editor

    made = {"framing_id": "fixture", "id": "sample", "edit_url": "https://service.invalid/edit/fixture"}
    progress = "Resolving session for framing fixture (this can cold-start one) ...\nSession ready at https://service.invalid/s/example. Downloading files ...\n"
    body = json.dumps(made, indent=2)
    assert created_editor(body) == created_editor(progress + body) == made
    for invalid in [
        body + body,
        body + " status",
        progress + "{}",
        "diagnostic\n" + body,
        progress.replace("fixture", "other") + body,
        progress.replace("Downloading files", "Redirecting") + body,
    ]:
        with pytest.raises(Halt):
            created_editor(invalid)


def test_cli_cannot_start_interactive_login(checkout, monkeypatch):
    setup(monkeypatch, checkout)
    environment = vm_environment()
    assert environment["VIRTUALMATTER_NO_AUTO_LOGIN"] == "1"
    assert "OPENAI_API_KEY" not in environment
