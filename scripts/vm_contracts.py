"""Static checks of two public CLI distributions. No install scripts, account or remote editor."""

import base64
import hashlib
import io
import json
import tarfile
import urllib.request

INTEGRITY = {
    "0.6.8": "PFC5BkEK0ixgJa6l3p7NgOhAx9adEaZyxzB0lKerd7Jl+PWoTcoTzW2wJ9ShMd10P2+OgEA7ErfjUaNZRs+yjA==",
    "0.10.0": "10JMIOetsydCeGanmJk9Dxarl6s37CyLq77e4wCSHSWD9vZmGyBpN7jaM/x/VErqK9DylJN6Zs7FOFXVsQ5jWg==",
}


def inspect(version, checksum):
    url = f"https://registry.npmjs.org/virtualmatter/-/virtualmatter-{version}.tgz"
    with urllib.request.urlopen(url, timeout=25) as r:
        content = r.read(3_000_000)
    if base64.b64encode(hashlib.sha512(content).digest()).decode() != checksum:
        raise ValueError(f"Distribution digest changed for {version}")
    with tarfile.open(fileobj=io.BytesIO(content), mode="r:gz") as pkg:

        def file(name):
            return pkg.extractfile("package/" + name).read().decode()

        package = json.loads(file("package.json"))
        commands = file("dist/index.js")
        config = file("dist/config.js")
        atomo = file("dist/atomo.js")
        state = file("dist/state.js")
    check = {
        "package": package["version"] == version and package["name"] == "virtualmatter",
        "named_cli_commands": all(
            f'.command("{name}")' in commands
            for name in (
                "whoami",
                "make",
                "push",
                "run-lua",
                "atomo",
                "screenshot",
                "errors",
                "status",
                "publish",
                "mcp",
            )
        ),
        "config_overrides": all(
            "VIRTUALMATTER_" + key in config for key in ("API_BASE", "CONFIG_DIR", "OIDC_DISCOVERY")
        ),
        "mirror_identity": "framing_id" in state and "framing_id: framingId" in commands,
        "error_envelope": all(k in atomo for k in ("server_errors", "client_errors")),
        "after_reload": "--after-reload" in atomo,
        "screenshot_flags": all(k in commands for k in ("--at ", "--rot ", "--out ")),
    }
    return {
        "package": package["name"],
        "version": version,
        "node": package["engines"]["node"],
        "url": url,
        "sha512_base64": checksum,
        "static_checks": check,
    }


if __name__ == "__main__":
    results = [inspect(v, c) for v, c in INTEGRITY.items()]
    print(json.dumps(results, indent=2))
    if not all(all(r["static_checks"].values()) for r in results):
        raise SystemExit(1)
