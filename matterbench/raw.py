"""Practical-track entry point. Run only inside the disposable offline worker image."""

import base64
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from . import PKG


def parse_source(data, language):
    """Parse text on stdin. No imports are resolved, no source is evaluated."""
    compiler, flags = {
        "lua": ("luac5.4", ["-p", "-"]),
        "javascript": ("node", ["--input-type=module", "--check", "-"]),
    }[language]
    version = (
        subprocess.check_output([compiler, "-v"], timeout=4, stderr=subprocess.STDOUT, text=True)
        .strip()
        .split("  ")[0]
    )
    # luac also accepts binary chunks. Our contract is plain text only.
    if language == "lua" and data.startswith(b"\x1b"):
        issues = ["Binary chunks are outside the source contract."]
    else:
        p = subprocess.run([compiler, *flags], input=data, capture_output=True, timeout=8)
        if p.returncode not in (0, 1):
            raise RuntimeError(f"Unexpected {compiler} exit {p.returncode}")
        issues = []
        if p.returncode:
            log = p.stderr.decode(errors="replace").strip().splitlines()
            message = next((s for s in log if "SyntaxError:" in s), None)
            if not (message or (language == "lua" and log and "stdin:" in log[0])):
                raise RuntimeError(f"Unrecognized {compiler} output")
            issues = [(message or log[0])[:400]]
    return {"syntax": not issues, "compiler": version, "errors": issues}


def load_stack(controls=None):
    """Keep the original default. Additional layouts are for diagnostic replays."""
    from .world import assets

    files = {k: v for k, v in assets().items() if k.startswith("three.")}
    tag = allowed = ""
    if controls:
        if controls not in ("mapped", "namespace"):
            raise ValueError("Unexpected starter")
        filename = "controls/OrbitControls.js"
        files["OrbitControls.js"] = (Path("node_modules/three/examples/jsm") / filename).read_bytes()
        module = "./three.module.js"
        if controls == "namespace":
            module = "./three.original.js"
            files["three.original.js"] = files["three.module.js"]
            files["three.module.js"] = (
                b"export * from './three.original.js';export { OrbitControls } from './OrbitControls.js';"
            )
        mappings = {
            "three": module,
            "three/addons/" + filename: "./OrbitControls.js",
            "three/examples/jsm/" + filename: "./OrbitControls.js",
        }
        source = json.dumps({"imports": mappings}, separators=(",", ":"))
        tag = f'<script type="importmap">{source}</script>'
        sha = base64.b64encode(hashlib.sha256(source.encode()).digest()).decode()
        allowed = f" 'sha256-{sha}'"
    files["index.html"] = (
        '<!doctype html><body style="margin:0">' + tag + '<script type=module src="main.js"></script>'
    ).encode()
    policy = f"default-src 'none'; script-src 'self'{allowed}; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"
    return files, policy


def inspect(js, controls=None):
    if os.getenv("MB_PARSER_ONLY") == "1":
        raise ValueError("This image only accepts syntax checks")
    from playwright.sync_api import sync_playwright
    from .browser import BASE, SIZE, variation

    isolated = os.getenv("MB_CONTAINER") == "1" and os.path.exists("/.dockerenv")
    if not isolated and js != (PKG / "guides/control.js").read_bytes():
        raise ValueError("Only the repository control can be tested outside the offline worker")
    parsed = parse_source(js, "javascript")
    if not parsed["syntax"]:
        return {**parsed, "build": False}
    files, policy = load_stack(controls)
    files["main.js"] = js
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            chromium_sandbox=not isolated,
            args=[
                "--enable-unsafe-swiftshader",
                "--disable-background-networking",
                "--disable-dev-shm-usage",
            ],
        )
        context = browser.new_context(viewport=SIZE, service_workers="block")

        def route(r):
            key = r.request.url.removeprefix(BASE)
            if key not in files:
                return r.abort()
            r.fulfill(
                body=files[key],
                content_type="text/javascript" if key.endswith(".js") else "text/html",
                headers={"Content-Security-Policy": policy},
            )

        context.route("**/*", route)
        p = context.new_page()

        def record(e):
            if len(errors) < 15:
                errors.append(str(e)[:400])

        p.on("pageerror", record)
        p.on("console", lambda m: record(m.text) if m.type == "error" else None)
        p.set_default_timeout(10000)
        p.goto(BASE + "index.html")
        p.wait_for_timeout(1200)
        first = p.screenshot()
        p.keyboard.press("w")
        p.keyboard.press("e")
        p.wait_for_timeout(600)
        second = p.screenshot()
        visible = p.locator("canvas").count() > 0 and variation(first) > 5
        browser.close()
        return dict(
            build=True,
            syntax=True,
            compiler=parsed["compiler"],
            runtime=not errors,
            render=visible,
            errors=errors,
            access="offline-container" if isolated else "native-authored-test",
            probes={},
            trace=[{"action": "w e"}],
            telemetry={"browser": browser.version},
            connection=True,
            overview=base64.b64encode(first).decode(),
            ground=base64.b64encode(second).decode(),
        )


if __name__ == "__main__":
    if os.getenv("MB_CONTAINER") != "1" or not os.path.exists("/.dockerenv"):
        raise SystemExit("Offline container required")
    data = sys.stdin.buffer.read(2_000_000)
    if len(sys.argv) == 3 and sys.argv[1] == "--syntax-only":
        print(json.dumps(parse_source(data, sys.argv[2])))
    elif os.getenv("MB_PARSER_ONLY") == "1":
        raise SystemExit("This image only accepts syntax checks")
    elif len(sys.argv) == 3 and sys.argv[1] == "--controls":
        print(json.dumps(inspect(data, sys.argv[2])))
    elif len(sys.argv) == 1:
        print(json.dumps(inspect(data)))
    else:
        raise SystemExit("Unknown worker operation")
