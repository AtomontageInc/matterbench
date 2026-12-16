"""Install a pinned public CLI into empty profiles. No login, editor, game data or MCP tool calls."""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from vm_contracts import INTEGRITY


def run(version, simulate_services=False):
    npm = shutil.which("npm")
    node = shutil.which("node")
    if not npm or not node:
        raise SystemExit("Install Node.js with npm first")
    with tempfile.TemporaryDirectory(prefix="mb-vm-public-") as work:
        base = Path(work)
        if shutil.disk_usage(work).free < 600_000_000:
            raise SystemExit("Insufficient temporary disk space for an isolated npm installation")
        profile = base / "profile"
        profile.mkdir()
        home = base / "home"
        home.mkdir()
        env = dict(
            HOME=str(home),
            TMPDIR=work,
            LANG="en_US.UTF-8",
            VIRTUALMATTER_CONFIG_DIR=str(profile),
            PATH=os.pathsep.join(
                [
                    str(base / "node_modules/.bin"),
                    str(Path(node).parent),
                    str(Path(npm).parent),
                    "/usr/bin",
                    "/bin",
                ]
            ),
            NPM_CONFIG_USERCONFIG=os.devnull,
            NPM_CONFIG_CACHE=str(base / "npm-cache"),
        )

        def command(*args, timeout=25):
            p = subprocess.run(
                args,
                cwd=base,
                capture_output=True,
                env=env,
                stdin=subprocess.DEVNULL,
                timeout=timeout,
                text=True,
            )
            if p.returncode:
                raise RuntimeError(
                    f"{Path(args[0]).name} exit {p.returncode}: {(p.stderr or p.stdout)[-500:].replace(work, '<temp>')}"
                )
            return p.stdout.strip()

        (base / "package.json").write_text('{"name":"mb-public-check","private":true}')
        command(
            npm,
            "install",
            "--ignore-scripts",
            "--no-audit",
            "--no-fund",
            "--save-exact",
            "virtualmatter@" + version,
            timeout=240,
        )
        locked = json.loads((base / "package-lock.json").read_text())["packages"]
        if locked["node_modules/virtualmatter"]["integrity"] != "sha512-" + INTEGRITY[version]:
            raise RuntimeError("Unexpected CLI distribution")
        cli = str(base / "node_modules/.bin/virtualmatter")
        if command(cli, "--version") != version:
            raise RuntimeError("Unexpected installed version")
        flags = {
            "make": ["--json", "--region", "--track"],
            "push": ["--json"],
            "run-lua": ["--code", "--target"],
            "errors": [],
            "atomo": [],
            "screenshot": ["--at", "--rot", "--out"],
            "status": ["--json"],
            "publish": [],
            "mcp": [],
        }
        for name, options in flags.items():
            output = command(cli, name, "--help")
            if not all(option in output for option in options) or name not in output.lower():
                raise RuntimeError(f"Check help syntax for {name} on {version}")
        inventory = json.loads(
            command(sys.executable, str(Path(__file__).with_name("mcp_inventory.py").resolve()))
        )
        if (profile / "credentials.json").exists() or inventory["server"]["version"] != version:
            raise RuntimeError("Unexpected profile or MCP version")
        result = {
            "version": version,
            "node": command(node, "--version"),
            "npm": command(npm, "--version"),
            "package_integrity_checked": True,
            "fresh_home": True,
            "help_checked": flags,
            "mcp": inventory,
            "authenticated": False,
            "invoked_mcp_tools": 0,
            "remote_editor": False,
        }
        if simulate_services:
            from check_vm_adapter import simulate

            result["adapter_simulation"] = simulate(cli, node)
        return result


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("--version", choices=list(INTEGRITY))
    args.add_argument(
        "--simulate-services",
        action="store_true",
        help="Test the real CLI against local response fixtures without any engine calls",
    )
    args.add_argument("--log", type=Path)
    opt = args.parse_args()
    result = [
        run(version, opt.simulate_services) for version in ([opt.version] if opt.version else INTEGRITY)
    ]
    output = json.dumps(result, indent=2)
    if opt.log:
        opt.log.parent.mkdir(parents=True, exist_ok=True)
        opt.log.write_text(output + "\n")
    print(output)
