"""List advertised MCP tools with a disposable empty profile, without invoking any tool."""

import json
import os
import shutil
import subprocess
import tempfile


def inventory():
    executable = shutil.which("virtualmatter")
    if not executable:
        raise SystemExit("Install the optional Virtual Matter CLI")
    requests = [
        dict(
            jsonrpc="2.0",
            method="initialize",
            params=dict(
                protocolVersion="2025-03-26",
                capabilities={},
                clientInfo=dict(name="local-inventory", version="0.1.0"),
            ),
            id=1,
        ),
        dict(jsonrpc="2.0", method="notifications/initialized"),
        dict(jsonrpc="2.0", method="tools/list", params={}, id=2),
    ]
    with tempfile.TemporaryDirectory() as home:
        p = subprocess.run(
            [executable, "mcp"],
            input="\n".join(map(json.dumps, requests)) + "\n",
            env={"PATH": os.environ["PATH"], "HOME": home, "VIRTUALMATTER_CONFIG_DIR": home},
            text=True,
            cwd=home,
            capture_output=True,
            timeout=10,
            check=True,
        )
    records = {r["id"]: r["result"] for r in map(json.loads, p.stdout.splitlines()) if "result" in r}
    return dict(server=records[1]["serverInfo"], advertised=[x["name"] for x in records[2]["tools"]])


if __name__ == "__main__":
    print(json.dumps(inventory(), indent=2))
