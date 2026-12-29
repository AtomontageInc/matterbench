"""Fresh checkout of the native Virtual Matter reports. No inference or hosted editors."""

import argparse
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path


def check_signal(grade, stage):
    """Interpret archived Signal Rock decisions without launching that track."""
    expected = {"walk": "pass", "spin": "pass", "switch": "pass"}
    checks = {row["id"]: row["status"] for row in grade["checks"]}
    if (
        grade["status"] == "success"
        and grade["passed"] == grade["total"] == len(grade["checks"]) == 3
        and checks == expected
    ):
        return
    # An error can include local paths or captured output. Report only known signals.
    errors = str(grade.get("errors", []))
    timeout = re.search(r"Timeout ([0-9]+)ms exceeded", errors)
    detail = ""
    if timeout:
        action = "waiting for the first frame" if "#hud[hidden]" in errors else "in the browser"
        detail = f" · timed out after {timeout[1]} ms {action}"
    states = ", ".join(f"{key} {checks.get(key, 'missing')}" for key in expected)
    raise RuntimeError(f"Signal Rock {stage} · {grade['status']} · {states}{detail}")


def run(reuse_browser, reuse_packages=False, release=False):
    if not __debug__:
        raise SystemExit("Run without -O so the verification checks execute")
    start = time.monotonic()
    repo = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix="mb-clean-") as work:
        base = Path(work)
        floor = (145_000_000 if reuse_packages else 850_000_000) + (0 if reuse_browser else 850_000_000)
        floor += 700_000_000  # Git objects and the checked-out evidence.
        if shutil.disk_usage(base).free < floor:
            raise SystemExit("Insufficient temporary disk space. See REPRODUCIBILITY.md for cache options.")
        home = base / "home"
        home.mkdir()
        dest = base / "checkout"
        programs = {k: shutil.which(k) for k in ("git", "uv")}
        if not all(programs.values()):
            raise SystemExit("Install Git and uv first")
        # A parent directory may also contain credentials helpers, local editor tools or agents.
        tools = base / "tools"
        tools.mkdir()
        for name in (*programs, "python3.12", "sh", "bash", "env", "uname", "sysctl", "ps"):
            if exe := shutil.which(name):
                (tools / name).symlink_to(Path(exe).resolve())
        env = {
            "HOME": str(home),
            "PATH": str(tools),
            "UV_CACHE_DIR": str(home / "uv-cache"),
            "UV_NO_CONFIG": "1",
            "XDG_CONFIG_HOME": str(home / "config"),
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "PYTHONNOUSERSITE": "1",
            "LANG": "en_US.UTF-8",
            "TMPDIR": work,
            "PLAYWRIGHT_BROWSERS_PATH": str(home / "browser"),
        }
        if reuse_packages:
            env.update(
                UV_CACHE_DIR=subprocess.check_output(["uv", "cache", "dir"], text=True).strip(),
                UV_OFFLINE="1",
            )
        if reuse_browser:
            from playwright.sync_api import sync_playwright

            with sync_playwright() as pw:
                exe = Path(pw.chromium.executable_path)
                env["PLAYWRIGHT_BROWSERS_PATH"] = str(
                    next(d for d in exe.parents if d.name.startswith("chromium-")).parent
                )
        if os.name != "posix":
            raise SystemExit("This harness needs Linux or macOS")

        def command(*args, cwd=dest):
            print(
                "  →",
                " ".join(str(a).replace(str(repo), "<source>").replace(work, "<tmp>") for a in args),
                flush=True,
            )
            result = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True, timeout=900)
            if result.returncode:
                raise RuntimeError(result.stdout[-1200:] + result.stderr[-1100:])
            return result.stdout.strip()

        command("git", "clone", "--quiet", "--no-local", repo, dest, cwd=base)
        rev = command("git", "rev-parse", "HEAD")
        assert not (dest / "runs").exists()
        assert not any((dest / k).exists() for k in (".codex", ".agents", "private", ".env", "ballots"))
        command("uv", "sync", "--frozen", "--no-dev", "--python", "3.12")
        env["PATH"] = str(dest / ".venv/bin") + os.pathsep + env["PATH"]
        if not reuse_browser:
            command("python", "-m", "playwright", "install", "--only-shell", "chromium")
        doc = json.loads(command("matterbench", "doctor"))
        assert doc["webgl2"] and not any(doc["credentials_present"].values())
        assert doc["cli"] is None and doc["vm_test_profile"] == "not configured"
        assert doc["vm_auth"] == "not checked" and not doc["docker_worker"]
        assert not any(shutil.which(x, path=env["PATH"]) for x in ("gh", "llama-completion", "codex"))
        assert not command("git", "status", "--porcelain")
        command("matterbench", "validate")
        command("matterbench", "comparisons", "--media")
        command("matterbench", "hinge", "--media")
        command("matterbench", "model-trials", "--media")
        inventory = json.loads(command("matterbench", "iterations"))
        assert len(inventory["added"]) == 32 and len(inventory["shared"]) == 17
        for number in ("79", "80"):
            spec = json.loads(
                command("matterbench", "run", "--task", "signal", "--iteration", number, "--dry-run")
            )
            assert len(spec["jobs"]) == 1
            job = spec["jobs"][0]
            assert job["environment"] == "virtualmatter" and job["iteration"] == int(number)
        command("python", "-I", "scripts/record_virtual_matter.py")
        command("python", "-I", "website/preview.py", "--check")
        command("matterbench", "site", "--out", "site")
        site = json.loads((dest / "site/release.json").read_bytes())
        assert site["platform"] == "Virtual Matter" and site["iterations"] == [79, 80]
        assert not (dest / "site/play").exists() and not (dest / "runs").exists()
        additional = []
        if release:
            command("python", "-I", "scripts/verify_site_release.py", "--folder", "site")
            command("python", "-I", "scripts/check_comparisons.py", "--all-pages")
            additional.extend(
                [
                    "full release inventory, portable checks, range requests and retired routes",
                    "all routes at desktop and mobile widths, navigation and playback",
                ]
            )
        assert not command("git", "status", "--porcelain")
        return dict(
            commit=rev,
            system=doc["system"],
            arch=doc["architecture"],
            browser=doc["chromium"],
            python=doc["python"],
            release=site["release"],
            browser_cache_reused=reuse_browser,
            package_caches_reused=reuse_packages,
            elapsed_s=round(time.monotonic() - start, 1),
            runner_sha256=doc["runner_sha256"],
            verified=[
                "clean checkout",
                "isolated home and tool paths",
                "native evidence, original media and hinge records",
                "iteration tool comparison and two pinned dry runs",
                "offline website export",
                *additional,
            ],
            excluded=["live editor", "model calls", "external submissions", "public deployment"],
        )


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("--reuse-browser", action="store_true")
    args.add_argument("--reuse-package-cache", action="store_true")
    args.add_argument(
        "--release",
        action="store_true",
        help="Verify the native release, player recordings and responsive comparison pages",
    )
    args.add_argument("--log", type=Path)
    options = args.parse_args()
    evidence = json.dumps(
        run(options.reuse_browser, options.reuse_package_cache, options.release), indent=2
    )
    if options.log:
        options.log.parent.mkdir(exist_ok=True, parents=True)
        options.log.write_text(evidence + "\n")
    print(evidence)
