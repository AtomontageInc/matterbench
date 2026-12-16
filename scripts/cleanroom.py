"""Fresh checkout with a disposable HOME and cold caches. No provider or editor account."""

import argparse
import json
import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path


def run(reuse_browser, reuse_packages=False, release=False):
    if not __debug__:
        raise SystemExit("Run without -O so the verification checks execute")
    start = time.monotonic()
    repo = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix="mb-clean-") as work:
        base = Path(work)
        floor = (145_000_000 if reuse_packages else 850_000_000) + (0 if reuse_browser else 850_000_000)
        zip_size = sum(f.stat().st_size for f in (repo / "examples").glob("exp-*.zip"))
        floor += zip_size * (6 if release else 2)
        if shutil.disk_usage(base).free < floor:
            raise SystemExit("Insufficient temporary disk space. See REPRODUCIBILITY.md for cache options.")
        home = base / "home"
        home.mkdir()
        dest = base / "checkout"
        programs = {k: shutil.which(k) for k in ("node", "npm", "git", "uv")}
        if not all(programs.values()):
            raise SystemExit("Install Node, npm, Git and uv first")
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
            "NPM_CONFIG_USERCONFIG": os.devnull,
            "NPM_CONFIG_GLOBALCONFIG": str(home / "no-global-npmrc"),
            "NPM_CONFIG_CACHE": str(home / "npm-cache"),
            "LANG": "en_US.UTF-8",
            "TMPDIR": work,
            "PLAYWRIGHT_BROWSERS_PATH": str(home / "browser"),
        }
        if reuse_packages:
            env.update(
                UV_CACHE_DIR=subprocess.check_output(["uv", "cache", "dir"], text=True).strip(),
                UV_OFFLINE="1",
                NPM_CONFIG_CACHE=subprocess.check_output(
                    ["npm", "config", "get", "cache"], text=True
                ).strip(),
                NPM_CONFIG_OFFLINE="true",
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
        command("npm", "ci", "--ignore-scripts", "--no-fund", "--no-audit")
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
        additional = []
        if release:
            command("python", "scripts/fetch_examples.py", "--check")
            command("python", "scripts/example_report.py")
            assert not command("git", "status", "--porcelain")
            command("matterbench", "site", "--examples", "--out", "site-examples")
            command("python", "scripts/check_site.py", "site-examples")
            command("python", "scripts/check_play.py", "site-examples")
            catalog = json.loads((dest / "site-examples/catalog.json").read_text())
            assert len(catalog["sampling_snapshots"]) == 4
            additional = [
                f"{len(catalog['runs'])} released trials",
                "all archive hashes and recorded tables",
                "four sampling packages",
                "published controls played on loopback",
            ]
        command("matterbench", "run", "--suite", "smoke")
        first = next((dest / "runs").glob("*/*/result.json"))
        result = json.loads(first.read_text())
        assert result["status"] == "success" and result["grade"]["passed"] == 3
        assert (first.parent / "screenshots/overview.png").stat().st_size > 10000
        assert "success" in command("matterbench", "evaluate", result["id"])
        command("matterbench", "report", result["experiment"])
        assert "Signal Rock" in (first.parent / "report.html").read_text()
        spec = json.loads((dest / "tasks/signal.json").read_text())
        spec.update(id="extra", title="Reproduction control", number="101")
        (dest / "tasks/extra.json").write_text(json.dumps(spec))
        command("matterbench", "validate")
        assert "extra" in command("matterbench", "list", "tasks")
        command("matterbench", "run", "--task", "extra")
        command("matterbench", "site")
        command("python", "scripts/check_site.py", "site")
        folder = command("matterbench", "export", result["experiment"])
        assert "verified" in command("matterbench", "verify", folder)
        assert (dest / (folder + ".zip")).is_file()
        assert "verified" in command("matterbench", "verify", folder + ".zip")
        assert "1 re-evaluated · 0 changed" in command("matterbench", "audit", folder + ".zip")
        return dict(
            commit=rev,
            system=doc["system"],
            arch=doc["architecture"],
            browser=doc["chromium"],
            python=doc["python"],
            node=doc["node"],
            browser_cache_reused=reuse_browser,
            package_caches_reused=reuse_packages,
            elapsed_s=round(time.monotonic() - start, 1),
            trial=result["id"],
            runner_sha256=doc["runner_sha256"],
            verified=[
                "clone",
                "offline installs from package caches" if reuse_packages else "cold package installs",
                "no model keys",
                "no editor CLI, coding agent, GitHub CLI, inference binary or Docker",
                *additional,
                "browser",
                "smoke 3/3",
                "re-evaluation",
                "report",
                "added task",
                "gallery playback",
                "submission ZIP integrity",
                "independent archive audit",
            ],
            excluded=["live VM editor", "paid providers", "external submission", "public deployment"],
        )


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("--reuse-browser", action="store_true")
    args.add_argument("--reuse-package-cache", action="store_true")
    args.add_argument("--release", action="store_true", help="Also rebuild and play the reviewed examples")
    args.add_argument("--log", type=Path)
    options = args.parse_args()
    evidence = json.dumps(
        run(options.reuse_browser, options.reuse_package_cache, options.release), indent=2
    )
    if options.log:
        options.log.parent.mkdir(exist_ok=True, parents=True)
        options.log.write_text(evidence + "\n")
    print(evidence)
