"""Loopback-only replay of one bounded, validated world. Never serve a directory."""

import json
import math
import secrets
import tempfile
import threading
from contextlib import contextmanager, suppress
from http import HTTPStatus
from pathlib import Path

from websockets.datastructures import Headers
from websockets.exceptions import ConnectionClosed
from websockets.http11 import Response
from websockets.sync.server import serve

from .bundles import open_example
from .core import digest, encode, ident, read, trial
from .world import assets, validate


def load_world(run, step=None, archive=None):
    """Treat submitted content as data. Use the local player for both sources."""
    ident(run)
    with tempfile.TemporaryDirectory() as tmp:
        if archive is not None:
            base = open_example(archive, Path(tmp) / "bundle")
            if run not in read(base / "experiment.json")["runs"]:
                raise ValueError("No matching trial in this archive")
            folder = base / run
        else:
            folder = trial(run)
        result = read(folder / "result.json")
        c = result["configuration"]
        if c["environment"] != "threejs" or c["track"] != "controlled":
            raise ValueError("Interactive replay requires a controlled Three.js source")
        steps = result["steps"]
        if not steps or step is not None and not 1 <= step <= len(steps):
            raise ValueError("No such completed snapshot")
        snap = steps[-1 if step is None else step - 1]
        turn, attempt = snap["turn"], snap["attempts"]
        if type(turn) is not int or type(attempt) is not int or attempt not in (1, 2):
            raise ValueError("Invalid snapshot")
        source = folder / "steps" / f"{turn:02}" / f"attempt-{attempt}"
        world = source / ("world.json" if archive is not None else "source/world.json")
        if not world.is_file() or world.is_symlink() or world.stat().st_size > 1_500_000:
            raise ValueError("No replayable world in this snapshot")
        raw = world.read_bytes()
        if digest(raw) != snap["source_sha256"]:
            raise ValueError("Source changed or redacted. Choose an intact snapshot.")
        return validate(json.loads(raw))


def message(text, gems):
    if not isinstance(text, str):
        raise ValueError("Text frames required")
    data = json.loads(text)
    if not (
        isinstance(data, dict)
        and set(data) == {"op", "epoch", "pos", "items", "unlocked"}
        and data["op"] in ("join", "reset", "update")
        and type(data["epoch"]) is int
        and type(data["unlocked"]) is bool
        and isinstance(data["pos"], list)
        and len(data["pos"]) == 3
        and all(type(x) in (float, int) and abs(x) <= 300 and math.isfinite(x) for x in data["pos"])
        and isinstance(data["items"], list)
        and len(data["items"]) == gems
        and all(type(x) is bool for x in data["items"])
    ):
        raise ValueError("Unexpected event shape")
    return data


class Relay:
    """Bounded two-peer transport. It has no connection to the scoring process."""

    def __init__(self, gems):
        self.gems = gems
        self.lock = threading.Lock()
        self.connected = set()
        self.epoch = 0
        self.stats = dict(connections=0, events=0, forwarded_bytes=0, resets=0, departures=0)

    def send(self, client, data):
        data = encode(dict(data, epoch=self.epoch))
        with suppress(ConnectionClosed):
            client.send(data)
            self.stats["forwarded_bytes"] += len(data.encode())

    def __call__(self, client):
        with self.lock:
            if len(self.connected) == 2:
                client.close(1008, "Two players already connected")
                return
            self.connected.add(client)
            self.stats["connections"] += 1
            self.send(client, {"op": "ready"})
        try:
            for incoming in client:
                event = message(incoming, self.gems)
                with self.lock:
                    if event["epoch"] != self.epoch:
                        continue
                    self.stats["events"] += 1
                    if event["op"] == "reset":
                        self.epoch += 1
                        self.stats["resets"] += 1
                        self.send(client, {"op": "ack"})
                    for other in self.connected - {client}:
                        self.send(other, event)
        except (ValueError, RecursionError, OverflowError):
            client.close(1008, "Invalid player data")
        except ConnectionClosed:
            pass
        finally:
            with self.lock:
                self.connected.remove(client)
                self.stats["departures"] += 1
                for other in self.connected:
                    self.send(other, {"op": "leave"})


@contextmanager
def local_player(world, port=0, shared=False):
    """One random session URL. Only allow the trusted viewer assets and this world."""
    validate(world)
    if shared and "cooperative" not in world.get("features", []):
        raise ValueError("Shared play requires the cooperative feature")
    files = assets()
    files["world.json"] = encode(world).encode()
    if shared:
        files["index.html"] = files["index.html"].replace(
            b'<html lang="en">', b'<html lang="en" data-shared>'
        )
    relay = Relay(sum(p[-1] == "gold" for p in world["parts"]))
    prefix = "/" + secrets.token_urlsafe(24) + "/"
    types = {
        "html": "text/html",
        "js": "text/javascript",
        "css": "text/css",
        "json": "application/json",
        "txt": "text/plain",
    }

    def fetch(conn, request):
        path = request.path
        if request.headers.get_all("Host") != [host] or not path.startswith(prefix):
            return conn.respond(HTTPStatus.NOT_FOUND, "Not found")
        key = path[len(prefix) :] or "index.html"
        if shared and key == "session" and request.headers.get_all("Origin") == [origin]:
            return None
        if key not in files:
            return conn.respond(HTTPStatus.NOT_FOUND, "Not found")
        body = files[key]
        policy = "default-src 'none'; script-src 'self'; style-src 'self'; base-uri 'none'; frame-ancestors 'none'; connect-src 'self'"
        if shared:
            policy += " ws://" + host
        headers = Headers(
            {
                "Content-Type": types[key.split(".")[-1]] + "; charset=utf-8",
                "Content-Length": str(len(body)),
                "Content-Security-Policy": policy,
                "Referrer-Policy": "no-referrer",
                "X-Content-Type-Options": "nosniff",
                "Cache-Control": "no-store",
                "Connection": "close",
            }
        )
        return Response(200, "OK", headers, body)

    with serve(
        relay,
        "127.0.0.1",
        port,
        process_request=fetch,
        server_header=None,
        compression=None,
        open_timeout=5,
        close_timeout=1,
        max_size=32_768,
        max_queue=8,
    ) as server:
        host = f"127.0.0.1:{server.socket.getsockname()[1]}"
        origin = "http://" + host
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield origin + prefix, relay.stats
        finally:
            server.shutdown()
            thread.join(timeout=3)


def replay(run, step, port, archive=None, shared=False):
    world = load_world(run, step, archive)
    with local_player(world, port, shared) as (url, _):
        print(f"{url}  ·  Ctrl+C stops replay", flush=True)
        if shared:
            print("Open the same URL in a second browser profile on this computer.", flush=True)
        threading.Event().wait()
