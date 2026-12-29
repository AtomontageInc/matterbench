from http.client import HTTPConnection
import json
from pathlib import Path
from urllib.parse import urlsplit

import pytest
from websockets.exceptions import ConnectionClosedError, InvalidStatus
from websockets.sync.client import connect

from matterbench.core import digest, encode, write
from matterbench.fixtures import generate
from matterbench.replay import load_world, local_player, message


def test_unknown_replay_browser_cannot_start_a_worker(tmp_path):
    from matterbench.browser import inspect

    with pytest.raises(ValueError, match="Unsupported replay browser"):
        inspect({}, tmp_path, "signal", 1, client="unexpected")
    assert not list(tmp_path.iterdir())


def event(**fields):
    entry = dict(op="update", pos=[0, 0, 0], items=[True] * 10, unlocked=False, epoch=0)
    entry.update(fields)
    return encode(entry)


@pytest.mark.parametrize(
    "bad",
    [
        {"op": "ack"},
        {"epoch": True},
        {"unlocked": "no"},
        {"pos": [301, 0, 0]},
        {"items": [True]},
        {"items": [0] * 10},
        {"probe": "pass"},
    ],
)
def test_bad_event_shape(bad):
    with pytest.raises(ValueError):
        message(event(**bad), 10)


@pytest.fixture
def inert_page(monkeypatch):
    """Test the local HTTP and WebSocket boundaries without including a retired viewer."""
    monkeypatch.setattr("matterbench.replay.assets", lambda: {"index.html": b'<html lang="en"></html>'})


def test_scoped_replay(checkout, inert_page):
    world = generate("signal", 1, None, "fixture")
    with pytest.raises(ValueError, match="cooperative"), local_player(world, shared=True):
        pass
    with local_player(world) as (url, _):
        p = urlsplit(url)
        assert p.hostname == "127.0.0.1"

        def get(path, host=p.netloc):
            conn = HTTPConnection(p.hostname, p.port, timeout=4)
            conn.request("GET", path, headers={"Host": host})
            r = conn.getresponse()
            body = r.read()
            conn.close()
            return r.status, body

        assert get(p.path) == (200, b'<html lang="en"></html>')
        assert get(p.path + "world.json") == (200, encode(world).encode())
        for path in (
            "/",
            p.path + "session",
            p.path + "../../README.md",
            p.path + "%2e%2e%2f.git",
            p.path + "world.json?u",
        ):
            assert get(path)[0] == 404
        assert get(p.path, "wrong.invalid")[0] == 404


def test_private_replay_rejects_source_changes(checkout):
    tid = "exp-aaaaaaaaaaaa-001-t0001"
    folder = Path("runs") / tid.rsplit("-t", 1)[0] / tid
    w = generate("signal", 1, None, "fixture")
    path = folder / "steps/01/attempt-1/source/world.json"
    write(path, encode(w))
    write(
        folder / "result.json",
        dict(
            configuration=dict(track="controlled", environment="threejs"),
            steps=[dict(turn=1, attempts=1, source_sha256=digest(w))],
        ),
    )
    assert load_world(tid) == w
    with pytest.raises(ValueError, match="snapshot"):
        load_world(tid, 2)
    write(path, "{}")
    with pytest.raises(ValueError, match="changed"):
        load_world(tid)


def test_only_two_clients_and_reset_invalidates_old_updates(checkout, inert_page):
    world = generate("treasure", 1, None, "fixture")
    with local_player(world, shared=True) as (url, stats):
        address = url.replace("http:", "ws:") + "session"
        origin = "http://" + urlsplit(url).netloc

        def join(site=origin):
            return connect(address, origin=site, proxy=None, open_timeout=3, close_timeout=1)

        def receive(connection):
            return json.loads(connection.recv(timeout=2))

        with pytest.raises(InvalidStatus):
            join("https://wrong.invalid")
        with join() as a, join() as b:
            assert receive(a) == receive(b) == dict(op="ready", epoch=0)
            with join() as c, pytest.raises(ConnectionClosedError):
                receive(c)
            a.send(event(op="reset"))
            assert receive(a) == dict(op="ack", epoch=1)
            assert receive(b)["op"] == "reset"
            b.send(event(epoch=0, unlocked=True))
            b.send(event(epoch=1, unlocked=False))
            assert receive(a) == json.loads(event(epoch=1))
            b.send(event(op="unknown"))
            with pytest.raises(ConnectionClosedError):
                receive(b)
            assert receive(a) == dict(op="leave", epoch=1)
        assert stats["events"] == 2
        assert stats["resets"] == 1
