"""Protect the credential-free installation path in an independent checkout."""

import json
from pathlib import Path
import re
import tomllib
from urllib.parse import urlsplit


def check_dist(url, host):
    parsed = urlsplit(url)
    assert parsed.scheme == "https" and parsed.netloc == host
    assert parsed.path.startswith("/") and not parsed.query and not parsed.fragment


def test_node_graph_uses_integrity_checked_public_tarballs():
    packages = json.loads(Path("package-lock.json").read_text())["packages"]
    assert packages.pop("")["dependencies"] == json.loads(Path("package.json").read_text())["dependencies"]
    for entry in packages.values():
        check_dist(entry["resolved"], "registry.npmjs.org")
        assert entry["integrity"].startswith("sha512-")
        assert entry.get("license")


def test_python_graph_uses_public_hash_pinned_distributions():
    entries = tomllib.loads(Path("uv.lock").read_text())["package"]
    assert {p["name"] for p in entries if p["source"] == {"editable": "."}} == {"matterbench"}
    for entry in entries:
        if entry["name"] == "matterbench":
            continue
        assert entry["source"] == {"registry": "https://pypi.org/simple"}
        artifacts = list(entry.get("wheels", []))
        if "sdist" in entry:
            artifacts.append(entry["sdist"])
        assert artifacts
        for item in artifacts:
            check_dist(item["url"], "files.pythonhosted.org")
            assert re.fullmatch("sha256:[a-f0-9]{64}", item["hash"])
