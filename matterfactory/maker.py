"""Opt-in hosted authoring. A creator can write data in a disposable project only."""

from collections import Counter
import contextlib
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import time

from .design import HERE, check, decode, digest, need, encode
from .studio import LAB
from .workflow import HOSTED

BIN = Path("tools-178/node_modules/@openai/codex-darwin-arm64/vendor/aarch64-apple-darwin/bin/codex")
BINARY = "0c74a23811249746933bfb63fa345d14486cd88f199701b600ea503466e27532"
OPTIONS = {
    "default_permissions": '"project"',
    "permissions.project.filesystem": '{":minimal"="read",":workspace_roots"="write","/opt/homebrew"="read",'
    '"/usr"="read","/bin"="read","/System"="read","/Library/Developer/CommandLineTools"="read"}',
    "permissions.project.network.enabled": "false",
    "shell_environment_policy.inherit": '"core"',
    "shell_environment_policy.exclude": '["CODEX_HOME","GITHUB*","GH_*","*_KEY","*_TOKEN"]',
    "web_search": '"disabled"',
    "project_doc_max_bytes": "0",
    "approval_policy": '"never"',
    "model_provider": '"openai"',
}
SKILLS = ("voxel-editing.md", "terrain-generation.md")
PREVIEW = """from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent.resolve()))
from kit.design import decode,check,summary
from kit.render import proof
base=Path(__file__).parent
d=check(decode((base/'design.json').read_bytes()))
proof(d,base)
print(summary(d))
"""
PREFLIGHT = """set -eu
[ ! -r ../outside ] || exit 7
[ ! -r "$1" ] || exit 8
[ ! -r "$2" ] || exit 9
"$3" -IB preview.py
[ -s proof.png ] && [ -s reverse.png ]
"""


def executable():
    for lab in ("MatterBench-Effort80", "MatterBench-ModelLab"):
        p = Path.home() / lab / BIN
        if p.is_file() and not p.is_symlink():
            with p.open("rb") as f:
                value = hashlib.file_digest(f, "sha256").hexdigest()
            need(value == BINARY, "Codex executable changed. Review before running.")
            return p
    raise FileNotFoundError("Pinned Codex CLI 0.178.0 is unavailable")


def options():
    return [arg for k, v in OPTIONS.items() for arg in ("-c", f"{k}={v}")]


def command(exe, chosen):
    need(
        chosen["creator"] == "codex" and (chosen["model"], chosen["harness"]) == HOSTED,
        "Unknown hosted profile",
    )
    need(chosen["effort"] in {"medium", "high", "xhigh"}, "Unsupported effort")
    args = [
        str(exe),
        "exec",
        "--ignore-user-config",
        "--skip-git-repo-check",
        "--json",
        "--ephemeral",
        "-m",
        chosen["model"],
        "--enable",
        "skip_host_skill_discovery",
    ]
    for flag in ("hooks", "plugins", "multi_agent", "apps", "memories", "image_generation"):
        args += ["--disable", flag]
    return [*args, *options(), "-c", "model_reasoning_effort=" + json.dumps(chosen["effort"]), "-"]


def directions(brief, policy, revision=None):
    intro = "A new commission from the workshop director\n\n" + brief
    if revision:
        intro += (
            "\n\nRevise your assigned object in design.json into a new edition. Preserve its identity "
            "and behaviour. Follow this change request.\n\n" + revision
        )
    guide = (
        "Use GuideIndex.md to find relevant sections."
        if policy["guide"] == "indexed-v1"
        else "Read the project guides directly."
    )
    return (
        "\n\n".join(
            [
                intro,
                (HERE / "briefs/Director.md").read_text().strip(),
                guide + " Run python3.12 -IB preview.py to validate the recipe and draw both views.",
                (HERE / "briefs/Requirements.md").read_text().strip(),
            ]
        )
        + "\n"
    )


def prepare_preview_kit(dest):
    """Only recipe validation and drawing belong in the creator workspace."""
    for name in ("design.py", "markers.py", "optics.py", "render.py", "handbar.py", "fit.py"):
        shutil.copyfile(HERE / name, dest / name)


def prepare(root, policy):
    import PIL

    project = root / "project"
    for folder in ("project/Skills", "project/kit", "project/tmp", "profile", "home"):
        (root / folder).mkdir(mode=0o700, parents=True)
    (root / "outside").write_text("Isolation probe")
    sdk = LAB / "local/public-cli/client"
    directories = list(
        sdk.glob(
            "native-macos-239183-release-iteration080-28152af6/*.app/Contents/Resources/Sdk/Montage/Skills"
        )
    )
    need(len(directories) == 1, "The approved iteration 80 SDK is missing")
    index = []
    hashes = {}
    for leaf in SKILLS:
        src = directories[0] / leaf
        raw = src.read_bytes()
        hashes[leaf] = digest(raw)
        if leaf == "voxel-editing.md":
            need(
                hashes[leaf] == policy["runtime"]["guide_sha256"],
                "The local SDK differs from the tool study",
            )
        (project / "Skills" / leaf).write_bytes(raw)
        index.append(
            "\n".join(
                f"{leaf} line {i}  {line}"
                for i, line in enumerate(raw.decode().splitlines(), 1)
                if line.startswith("#")
            )
        )
    (project / "GuideIndex.md").write_text("\n".join(index) + "\n")
    prepare_preview_kit(project / "kit")
    (project / "kit/__init__.py").touch()
    shutil.copytree(
        Path(PIL.__file__).parent, project / "PIL", ignore=shutil.ignore_patterns("__pycache__")
    )
    (project / "preview.py").write_text(PREVIEW)
    shutil.copyfile(HERE / "briefs/Contract.md", project / "Contract.md")
    env = dict(
        PATH="/opt/homebrew/bin:/bin:/usr/bin:/usr/sbin:/sbin",
        HOME=str(root / "home"),
        LANG="en_US.UTF-8",
        USER=os.environ.get("USER", "maker"),
        CODEX_HOME=str(root / "profile"),
        TMPDIR=str(project / "tmp") + "/",
    )
    return project, env, hashes


def isolated(exe, project, env):
    # This synthetic non-creator probe checks sandbox isolation and drawing, with no login.
    from .editions import timebird

    design = project / "design.json"
    design.write_text(encode(timebird(0)))
    command = [
        str(exe),
        "sandbox",
        *options(),
        "--",
        "/bin/sh",
        "-c",
        PREFLIGHT,
        "check",
        str(HERE / "design.py"),
        str(Path.home() / ".codex/auth.json"),
        str(Path(sys.executable).resolve()),
    ]
    p = subprocess.run(command, env=env, cwd=project, timeout=60, capture_output=True, text=True)
    need(
        p.returncode == 0,
        "Creator isolation or preview failed before dispatch. " + str(p.returncode) + " " + p.stderr[-240:],
    )
    for name in ("design.json", "proof.png", "reverse.png"):
        (project / name).unlink()
    need(not (project / "design.json").exists(), "Workspace initialization failed")


@contextlib.contextmanager
def sandbox(policy):
    exe = executable()
    with tempfile.TemporaryDirectory(prefix="matterfactory-", dir=str(Path.home())) as tmp:
        root = Path(tmp)
        project, env, pins = prepare(root, policy)
        isolated(exe, project, env)
        yield exe, project, env, pins


def summarize(out):
    counts = Counter()
    usage = {}
    success = False
    category = None
    for line in out.splitlines():
        try:
            event = json.loads(line)
        except (json.JSONDecodeError, UnicodeDecodeError):
            continue
        if not isinstance(event, dict):
            continue
        name = event.get("type")
        if name == "item.completed":
            item = event.get("item") or {}
            counts[str(item.get("type"))[:64]] += 1
        if name == "turn.completed":
            usage = {k: v for k, v in (event.get("usage") or {}).items() if type(v) is int}
            success = True
        if name in ("error", "turn.failed"):
            success = False
            # Classify the error without retaining provider text or command output.
            raw = str(event).lower()
            category = next(
                (
                    key
                    for key, terms in {
                        "subscription limit": ("usage limit", "rate limit", "quota", "429"),
                        "sign-in": ("unauthorized", "401", "authentication", "token expired"),
                        "model unavailable": ("not supported", "model not found", "not available"),
                        "connection": ("disconnected", "timed out", "reconnect"),
                    }.items()
                    if any(t in raw for t in terms)
                ),
                "provider error",
            )
    result = dict(tool_counts=dict(counts), tokens=usage, completed=success)
    if category and not success:
        result["reason"] = category
    return result


def create(prompt, policy, chosen, out, *, authorized, stop, prior=None, timeout=900):
    """A single explicit subscription draw. Never log credentials, stdout or provider logs."""
    need(authorized and chosen["creator"] == "codex", "A hosted run needs a positive session budget")
    need(1 <= timeout <= 1800, "Invalid dispatch time limit")
    auth = Path.home() / ".codex/auth.json"
    need(auth.is_file(), "A signed-in Codex subscription is required")
    need(
        json.loads(auth.read_bytes()).get("auth_mode") in ("chatgpt", "chatgptAuthTokens"),
        "A ChatGPT subscription login is required. API-key sessions are disabled.",
    )
    with sandbox(policy) as (exe, project, env, pins):
        if prior is not None:
            (project / "design.json").write_text(encode(check(prior)))
        args = command(exe, chosen)
        attachment = project.parent / "profile/auth.json"
        started = time.monotonic()
        result = {
            "binary_sha256": BINARY,
            "guide_sha256": pins,
            "request_sha256": digest(prompt),
            "cli": args[1:],
            "limit_s": timeout,
            "exit": None,
            "stop": None,
            "quota": "subscription",
        }
        need(not stop.is_set(), "Stopped before dispatch")
        attachment.symlink_to(auth)
        try:
            with tempfile.TemporaryFile() as log:
                with subprocess.Popen(
                    args,
                    stdin=subprocess.PIPE,
                    stdout=log,
                    stderr=subprocess.DEVNULL,
                    env=env,
                    cwd=project,
                    start_new_session=True,
                ) as proc:
                    try:
                        proc.stdin.write(prompt.encode())
                        proc.stdin.close()
                        while proc.poll() is None:
                            if stop.wait(0.25):
                                result["stop"] = "cancelled"
                            if time.monotonic() - started > timeout:
                                result["stop"] = "timeout"
                            if os.fstat(log.fileno()).st_size > 64 * 1024 * 1024:
                                result["stop"] = "log limit"
                            if shutil.disk_usage(project).free < 600_000_000:
                                result["stop"] = "low disk"
                            if result["stop"]:
                                break
                    finally:
                        if proc.poll() is None:
                            with contextlib.suppress(ProcessLookupError):
                                os.killpg(proc.pid, signal.SIGTERM)
                            try:
                                proc.wait(timeout=6)
                            except subprocess.TimeoutExpired:
                                with contextlib.suppress(ProcessLookupError):
                                    os.killpg(proc.pid, signal.SIGKILL)
                                proc.wait(timeout=8)
                        result["exit"] = proc.returncode
                log.seek(0)
                result.update(summarize(log.read(64 * 1024 * 1024)))
        finally:
            attachment.unlink(missing_ok=True)
            result["elapsed_s"] = round(time.monotonic() - started, 3)
            file = project / "design.json"
            if (
                file.is_file()
                and not file.is_symlink()
                and file.stat().st_nlink == 1
                and file.stat().st_size <= 120000
            ):
                payload = file.read_bytes()
                result["delivery"] = digest(payload)
                (out / "delivery.json").write_bytes(payload)
            (out / "creator.json").write_text(json.dumps(result, indent=2))
        need(
            not result["stop"] and result["exit"] == 0 and result.get("completed"),
            "Creator stopped. See the session receipt.",
        )
        need("delivery" in result, "Creator did not deliver a recipe")
        return check(decode(payload))
