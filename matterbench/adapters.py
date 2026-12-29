"""Adapter boundary. Only trusted, bounded JSON worlds enter the local browser."""

import base64
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlparse

from . import PKG
from .browser import variation
from .budget import Halt
from .core import append, digest, encode, read, write
from .privacy import redact
from .vm_capture import capture_still
from .virtual_matter import REVISIONS
from .world import validate

GUIDES = PKG / "guides"
ENVS = ("threejs", "virtualmatter")
TRACKS = ("controlled", "practical")
WORKFLOWS = ("direct", "repair", "visual", "structured", "edits", "assembly")
IMAGE = "matterbench:0.1.0"
SYNTAX_IMAGE = "matterbench-syntax:0.1.0"


def guide(env, track, workflow=None):
    if workflow in ("edits", "assembly"):
        return (GUIDES / "controlled.md").read_text() + "\n" + (GUIDES / (workflow + ".md")).read_text()
    name = "virtualmatter" if env == "virtualmatter" else "raw" if track == "practical" else "threejs"
    return "\n".join((GUIDES / (n + ".md")).read_text() for n in (track, name))


def filename(config):
    if config["environment"] == "virtualmatter":
        return "World.lua"
    return "world.json" if config["track"] == "controlled" else "main.js"


def limited(args, seconds, **kwargs):
    # A browser that hangs must not outlive the trial.
    p = subprocess.Popen(
        args,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        start_new_session=True,
        **{k: v for k, v in kwargs.items() if k != "data"},
    )
    try:
        out, err = p.communicate(kwargs.get("data"), timeout=seconds)
    except BaseException as e:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        p.wait()
        if isinstance(e, subprocess.TimeoutExpired):
            raise Halt("timeout", "Worker exceeded wall-clock allowance") from e
        raise
    return p.returncode, out, err


def web(raw, config, folder, step, clock):
    if filename(config) == "main.js":
        return practical(raw, folder, clock)
    try:
        world = validate(json.loads(raw))
    except (ValueError, TypeError, OverflowError, RecursionError) as e:
        raise Halt("build_error", str(e)[:500]) from e
    job = {"world": world, "folder": str(folder.resolve()), "task": config["task"], "step": step}
    env = {
        k: os.environ[k]
        for k in ("PATH", "HOME", "TMPDIR", "PLAYWRIGHT_BROWSERS_PATH", "MB_CONTAINER", "LANG")
        if k in os.environ
    }
    rc, out, err = limited(
        [sys.executable, "-m", "matterbench.browser"], clock.left(), env=env, data=encode(job).encode()
    )
    if rc:
        raise Halt("infrastructure_error", redact(err.decode(errors="replace")[-1200:]))
    return {"build": True, **json.loads(out)}


def offline_worker(raw, clock, syntax_only=None, controls=None, *, parser_only=False):
    # Deliberately no host mounts, network, Docker socket, API keys or persistent client profile.
    import uuid

    if parser_only and syntax_only not in ("lua", "javascript"):
        raise ValueError("The parser image requires a source language")
    if not shutil.which("docker"):
        raise Halt("infrastructure_error", "Build the Docker image first")
    name = "mb-" + uuid.uuid4().hex
    cmd = [
        "docker",
        "run",
        "--rm",
        "-i",
        "--pull=never",
        "--name",
        name,
        "--network=none",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--memory=1200m",
        "--cpus=2",
        "--pids-limit=170",
        "--read-only",
        "--tmpfs",
        "/tmp:rw,size=256m",
        "--shm-size=256m",
        "--entrypoint",
        "python",
        SYNTAX_IMAGE if parser_only else IMAGE,
        "-m",
        "matterbench.raw",
    ]
    if syntax_only is not None:
        if syntax_only not in ("lua", "javascript"):
            raise ValueError("Unknown source language")
        cmd += ["--syntax-only", syntax_only]
    if controls is not None:
        if syntax_only or controls not in ("mapped", "namespace"):
            raise ValueError("Invalid starter configuration")
        cmd += ["--controls", controls]
    try:
        rc, out, err = limited(cmd, clock.left(), data=raw.encode())
    except BaseException:
        subprocess.run(["docker", "rm", "-f", name], timeout=10, capture_output=True)
        raise
    if rc:
        raise Halt("infrastructure_error", redact(err.decode(errors="replace")[-600:]))
    return out


def parse_evidence(payload, language):
    """Untrusted parser responses can supply diagnostics, never scores."""
    prefix = "Lua 5.4." if language == "lua" else "v"
    if (
        not isinstance(payload, dict)
        or type(payload.get("syntax")) is not bool
        or not isinstance(payload.get("compiler"), str)
        or not payload["compiler"].startswith(prefix)
        or not isinstance(payload.get("errors"), list)
        or payload.get("probes")
        or payload.get("publication") is not None
        or (not payload["syntax"] and not payload["errors"])
    ):
        raise Halt("infrastructure_error", "Invalid parser response")
    return {
        "syntax": payload["syntax"],
        "compiler": redact(payload["compiler"])[:80],
        "errors": [redact(str(v))[:400] for v in payload["errors"][:15]],
    }


def isolated_parse(raw, language, clock, *, parser_only=False):
    out = offline_worker(raw, clock, syntax_only=language, parser_only=parser_only)
    if len(out) > 16000:
        raise Halt("infrastructure_error", "Oversized parser response")
    parsed = parse_evidence(json.loads(out), language)
    if parsed["syntax"] and parsed["errors"]:
        raise Halt("infrastructure_error", "Inconsistent parser response")
    return parsed


def practical(raw, folder, clock, controls=None):
    return practical_evidence(offline_worker(raw, clock, controls=controls), folder)


def practical_evidence(out, folder):
    """Only transport liveness and fixed screenshots across the untrusted worker boundary."""
    if len(out) > 16_000_000:
        raise Halt("infrastructure_error", "Oversized worker response")
    result = json.loads(out)
    if isinstance(result, dict) and result.get("syntax") is False:
        return {**parse_evidence(result, "javascript"), "build": False, "access": "offline-container"}
    if (
        not isinstance(result, dict)
        or any(type(result.get(field)) is not bool for field in ("build", "runtime", "render"))
        or not isinstance(result.get("errors"), list)
        or result.get("probes")
        or result.get("publication") is not None
    ):
        raise Halt("infrastructure_error", "Invalid practical worker response")
    for view in ["overview", "ground"]:
        data = base64.b64decode(result.get(view, ""), validate=True)
        if (
            not data.startswith(b"\x89PNG\r\n\x1a\n")
            or len(data) < 24
            or int.from_bytes(data[16:20], "big") != 960
            or int.from_bytes(data[20:24], "big") != 600
        ):
            raise Halt("infrastructure_error", "Missing or invalid practical capture")
        write(folder / (view + ".png"), data)
    parsed = parse_evidence(result, "javascript")
    return dict(
        **parsed,
        build=result["build"],
        runtime=result["runtime"] and not parsed["errors"],
        render=result["render"],
        access="offline-container",
        connection=True,
        probes={},
        trace=[{"action": "w e"}],
        telemetry={"browser": redact(str(result.get("telemetry", {}).get("browser", "")))[:80]},
    )


def lua_code(source, *, keep_components=False):
    """Mask comments and literals, optionally keeping component names."""
    # Mask multiline comments and strings as well as short, escaped quotes.
    opening = re.compile(r"""--|\[(=*)\[|["']""")
    long_open = re.compile(r"\[(=*)\[")
    pieces = []
    start = 0
    while m := opening.search(source, start):
        pieces.append(source[start : m.start()])
        start = m.end()
        if m[0] in ('"', "'"):
            while start < len(source):
                ch = source[start]
                start += 1
                if ch == "\\":
                    start += 1
                elif ch == m[0]:
                    break
        else:
            block = long_open.match(source, start) if m[0] == "--" else m
            closer = "]" + block[1] + "]" if block else "\n"
            end = source.find(closer, block.end() if block else start)
            start = end + len(closer) if end >= 0 else len(source)
        if (
            keep_components
            and m[0] != "--"
            and re.fullmatch(
                r"""["'\[=]+\s*(?:Mesh|ModelFile|VertexBuffer|PrimitiveTopology)\s*["'\]=]+""",
                source[m.start() : start],
                re.IGNORECASE,
            )
        ):
            pieces.append("Mesh")
    pieces.append(source[start:])
    return " ".join(pieces)


def literal_lua_loop(source):
    """Flag common unconditional loops outside comments and string literals."""
    return bool(re.search(r"\bwhile(?:\s+true\s+|\s*\(\s*true\s*\)\s*)do\b", lua_code(source)))


def require_voxel_source(source):
    """Reject explicit polygon construction before upload. This is only a negative filter."""
    code = lua_code(source, keep_components=True)
    if re.search(
        r"\b(?:Mesh|ModelFile|AddVertex|AddIndex|LoadModel|PrimitiveTopology|VertexBuffer)\b",
        code,
        re.IGNORECASE,
    ):
        raise Halt(
            "blocked",
            "Polygon or mesh construction detected. Physical features require editable Virtual Matter voxels.",
        )


def native_state(reply, iteration):
    """An unexpected platform cannot pass through a native-only trial."""
    try:
        if reply.startswith('"'):
            reply = json.loads(reply)
        if not (reply.startswith("MB_NATIVE:") and reply.endswith(":MB_END")):
            raise ValueError
        record = json.loads(reply[len("MB_NATIVE:") : -len(":MB_END")])
        if not isinstance(record, dict) or not record.get("version") or type(record["volumes"]) is not int:
            raise ValueError
        for group in ("meshes", "locked"):
            if record[group] == []:
                record[group] = {}
            if not isinstance(record[group], dict) or any(
                type(v) is not int or v < 1 for v in record[group].values()
            ):
                raise ValueError
    except (ValueError, TypeError, KeyError, AttributeError) as error:
        raise Halt("infrastructure_error", "Missing Virtual Matter server inspection") from error
    if (
        iteration not in REVISIONS
        or record.get("branch") != f"release/iteration{iteration:03}"
        or record.get("revision") != REVISIONS[iteration]
    ):
        raise Halt(
            "blocked", "The test editor does not match the selected Virtual Matter branch and revision"
        )
    return record


def check_native_change(initial, record):
    for group in ("meshes", "locked"):
        if any(value > initial[group].get(key, 0) for key, value in record[group].items()):
            raise Halt(
                "blocked",
                "New mesh or non-editable voxel data. Preserve this attempt for construction review.",
            )


def vm_environment():
    env = {
        k: os.environ[k]
        for k in (
            "PATH",
            "LANG",
            "HOME",
            "TMPDIR",
            "VIRTUALMATTER_API_BASE",
            "VIRTUALMATTER_CONFIG_DIR",
            "VIRTUALMATTER_OIDC_DISCOVERY",
        )
        if k in os.environ
    }
    u = urlparse(env.get("VIRTUALMATTER_API_BASE", ""))
    profile = Path(env.get("VIRTUALMATTER_CONFIG_DIR", ""))
    default = (Path.home() / ".config/virtualmatter").resolve()
    if (
        u.scheme != "https"
        or not u.hostname
        or not re.fullmatch(r"[a-z0-9.-]+(?::[0-9]{1,5})?", u.netloc.lower())
        or u.hostname.rstrip(".")
        in ("make.virtualmatter.ai", "virtualmatter.ai", "api.virtualmatter.ai", "www.virtualmatter.ai")
        or u.query
        or u.fragment
        or u.params
        or "\\" in u.path
        or not profile.is_absolute()
        or profile.resolve() == default
        or (profile / "credentials.json").is_symlink()
    ):
        raise Halt(
            "blocked",
            "Hosted execution requires an explicit non-production HTTPS API and isolated CLI profile.",
        )
    env["VIRTUALMATTER_NO_AUTO_LOGIN"] = "1"
    return env


def created_editor(output):
    """Some published CLIs print mirror progress on stdout before the JSON object."""
    lines = output.strip().splitlines()
    framing = None
    if len(lines) >= 2 and lines[0].startswith("Resolving session for framing "):
        prefix = re.fullmatch(
            r"Resolving session for framing ([a-zA-Z0-9._-]+) \(this can cold-start one\) \.\.\.", lines[0]
        )
        if not (
            prefix and re.fullmatch(r"Session ready at https://\S+\. Downloading files \.\.\.", lines[1])
        ):
            raise Halt(
                "infrastructure_error",
                "Unexpected editor creation progress. Check the tenant before retrying.",
            )
        framing = prefix[1]
        lines = lines[2:]
    try:
        made = json.loads("\n".join(lines))
    except ValueError as exc:
        raise Halt(
            "infrastructure_error", "Ambiguous creation output. Check the tenant before retrying."
        ) from exc
    if not isinstance(made, dict) or not all(made.get(k) for k in ("framing_id", "id", "edit_url")):
        raise Halt("infrastructure_error", "Missing editor identity. Check the tenant before retrying.")
    if framing is not None and made["framing_id"] != framing:
        raise Halt("blocked", "The progress output and new editor identity disagree.")
    return made


class VM:
    """One new disposable editor per trial. Never attach to a supplied editor or publish."""

    def __init__(self, root, clock, run, *, iteration=None):
        self.iteration = iteration
        self.initial = None
        self.root = Path(root)
        self.mirror = self.root / "mirror"
        self.clock = clock
        self.run = run
        self.env = None

    def cli(self, *args, inside=True):
        if inside:
            self.check_mirror()
        rc, out, err = limited(
            ["virtualmatter", *args],
            self.clock.left(),
            env=self.env,
            cwd=self.mirror if inside else self.root,
        )
        log = redact(err.decode(errors="replace"))[-600:]
        if rc and args[0] == "atomo" and not log:
            log = redact(out.decode(errors="replace"))[-600:]
        append(
            self.log,
            tool=args[0],
            operation=args[2] if args[0] == "atomo" else args[0],
            code=rc,
            error=log,
            bytes=len(out),
            sha256=digest(out),
        )
        if rc:
            if rc == 3:
                raise Halt("outcome_unknown", "Engine may have run the command. Do not retry.")
            raise Halt(
                "runtime_error" if args[0] == "atomo" and rc == 1 else "infrastructure_error",
                log or f"{args[0]} exit {rc}",
            )
        return out.decode(errors="replace").strip()

    def check_mirror(self):
        state = self.mirror / ".virtualmatter.json"
        if (
            self.mirror.is_symlink()
            or state.is_symlink()
            or not state.is_file()
            or not self.framing
            or read(state).get("framing_id") != self.framing
        ):
            raise Halt("blocked", "Local mirror does not match the newly created editor")

    def start(self, log):
        self.env = vm_environment()
        # A CLI which ignores the isolated profile must not fall back to the operator's home.
        home = self.root / "home"
        home.mkdir(mode=0o700, exist_ok=False)
        self.env.update(HOME=str(home), TMPDIR=str(home))
        self.log = log
        if not shutil.which("virtualmatter"):
            raise Halt("infrastructure_error", "Missing virtualmatter executable")
        self.cli("whoami", inside=False)
        made = created_editor(self.cli("make", "MB " + self.run, str(self.mirror), "--json", inside=False))
        self.framing = made.get("framing_id")
        write(log.parent / "private-editor.json", {"url": made["edit_url"], "id": made["id"]})
        self.check_mirror()
        if (self.mirror / "World.lua").exists() or (self.mirror / "World.lua").is_symlink():
            raise Halt("blocked", "Default template already contains World.lua")
        if self.iteration is not None:
            self.initial = self.inspect_native(log.parent / "initial-native.json")
            build = self.initial["branch"] + " " + self.initial["revision"]
        else:
            build = self.cli("run-lua", "--code", "return AE:GetVersion()")
        write(
            log.parent / "engine.json",
            {"response": redact(build), "files": made.get("file_count"), "region": made.get("region")},
        )

    def inspect_native(self, destination):
        result = self.cli("atomo", "--", "run-lua", (GUIDES / "native_state.lua").read_text())
        record = native_state(result, self.iteration)
        write(destination, record)
        if self.initial is not None:
            check_native_change(self.initial, record)
        return record

    def deploy(self, raw, folder):
        require_voxel_source(raw)
        if self.iteration is not None and self.initial is None:
            raise Halt("blocked", "Missing Virtual Matter baseline")
        if raw.startswith("\x1b") or literal_lua_loop(raw):
            raise Halt(
                "blocked",
                "Binary chunk or literal unconditional Lua loop. No upload. Use engine callbacks.",
            )
        self.log = folder.parent / "tools.jsonl"
        self.check_mirror()
        write(self.mirror / "World.lua", raw)
        result = json.loads(self.cli("push", "World.lua", "--json"))
        if (
            not isinstance(result, list)
            or len(result) != 1
            or result[0].get("path") != "World.lua"
            or result[0].get("status") not in ("pushed", "unchanged")
        ):
            raise Halt("infrastructure_error", "The CLI did not acknowledge the expected World.lua")
        if result[0]["status"] == "pushed":
            self.cli("atomo", "--", "errors", "--after-reload", "World.lua")
        self.cli("atomo", "--", "run-lua", (GUIDES / "attach.lua").read_text())
        folder.mkdir(parents=True, exist_ok=True)
        shots = {}
        for name, at, rot in [
            ("overview", "0,12,17", "0,-32,0"),
            ("ground", "0,1.6,6", "0,4,0"),
            ("detail", "4,4,5", "38,0,0"),
        ]:
            path = folder.resolve() / (name + ".png")
            pose = ("screenshot", "--at", at, "--rot", rot)
            try:
                receipt = capture_still(
                    path, lambda target: self.cli(*pose, "--out", str(target)), remaining=self.clock.left
                )
            except TimeoutError as exc:
                raise Halt("timeout", str(exc)) from exc
            append(self.log, tool="camera", operation="settle", view=name, **receipt)
            shots[name] = variation(path.read_bytes())
        if self.iteration is not None:
            self.inspect_native(folder / "native.json")
        errors = json.loads(self.cli("errors"))
        if isinstance(errors, str):
            errors = json.loads(errors)
        if not isinstance(errors, dict) or not all(
            isinstance(errors.get(k), list) for k in ("server_errors", "client_errors")
        ):
            raise Halt("infrastructure_error", "Unrecognized CLI error envelope")
        errors = redact(errors["server_errors"] + errors["client_errors"])
        return dict(
            build=True,
            connection=True,
            render=shots["overview"] > 5,
            runtime=not errors,
            errors=errors,
            probes={},
            images=shots,
            access="private-editor",
            telemetry={},
            trace=[],
        )


def syntax_check(raw, clock):
    if raw.startswith("\x1b"):
        raise Halt("blocked", "Binary chunks are outside the source contract.")
    compiler = shutil.which("luac")
    if not compiler:
        return None
    with tempfile.TemporaryDirectory() as temp:
        rc, _, err = limited([compiler, "-p", "-"], clock.left(), cwd=temp, env={}, data=raw.encode())
    if rc:
        raise Halt("build_error", redact(err.decode(errors="replace")[-500:]))
    return True
