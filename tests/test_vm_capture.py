from types import SimpleNamespace

import pytest

from matterbench import vm_capture as camera


def test_guest_settles_only_images_after_actions():
    actions = [{"op": "swipe", "ms": 108, "hold_ms": 290}]
    request = {"actions": actions, "wait_ms": 70}
    assert camera.guest_request(request) == {"actions": actions, "wait_ms": 2000}
    assert request["wait_ms"] == 70
    assert camera.guest_request({})["wait_ms"] == 2000
    for extra in ({"wait_ms": 7300}, {"image": False}, {"close": True}):
        assert camera.guest_request(request | extra) == request | extra


def test_warm_renderer_once_per_pose(tmp_path, monkeypatch):
    sleeps = []
    times = iter((0, 2_004_000_000))
    monkeypatch.setattr(camera, "time", SimpleNamespace(monotonic_ns=times.__next__, sleep=sleeps.append))
    dst = tmp_path / "view.png"
    events = []

    def render(path):
        events.append((path, len(sleeps)))
        path.write_bytes(b"\xff\xd8\xff" + path.parent.name.encode())

    receipt = camera.capture_still(dst, render)
    assert events == [(tmp_path / "warmup/view.png", 0), (dst, 1)]
    assert sleeps == [2.0] and receipt["wait_ms"] == 2004
    assert receipt["warmup_sha256"] != receipt["sha256"]
    with pytest.raises(FileExistsError):
        camera.capture_still(dst, render)
    assert len(events) == 2


def test_never_retry_or_pass_off_a_warmup_as_the_final_frame(tmp_path, monkeypatch):
    sleeps = []
    monkeypatch.setattr(camera.time, "sleep", sleeps.append)
    dst = tmp_path / "view.png"
    seen = []

    def failed(path):
        seen.append(path)
        raise RuntimeError("no response")

    with pytest.raises(RuntimeError, match="no response"):
        camera.capture_still(dst, failed)
    assert len(seen) == 1 and not sleeps and not dst.exists()
    with pytest.raises(ValueError, match="PNG or JPEG"):
        camera.capture_still(dst, lambda path: path.write_bytes(b"invalid"))
    assert not sleeps and not dst.exists()
    warm = tmp_path / "warmup/view.png"
    assert warm.read_bytes() == b"invalid"
    warm.unlink()

    def render(path):
        if path == dst:
            failed(path)
        path.write_bytes(b"\xff\xd8\xffmock")

    with pytest.raises(RuntimeError, match="no response"):
        camera.capture_still(dst, render)
    assert warm.exists() and not dst.exists() and sleeps == [2.0]


@pytest.mark.parametrize("budget", [[1.95], [3, 0]])
def test_clock_still_applies(tmp_path, monkeypatch, budget):
    monkeypatch.setattr(camera.time, "sleep", lambda delay: None)
    with pytest.raises(TimeoutError):
        camera.capture_still(
            tmp_path / "view.png",
            lambda target: target.write_bytes(b"\xff\xd8\xffmock"),
            remaining=iter(budget).__next__,
        )
    assert (tmp_path / "warmup/view.png").exists() and not (tmp_path / "view.png").exists()


def test_agent_tools_in_a_separate_draft(tmp_path):
    import subprocess
    import shutil
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    draft = tmp_path / "draft"
    draft.mkdir()
    registered = root / "phase2/registration-voxel/project.py"
    shutil.copyfile(registered, draft / "project.py")
    shutil.copyfile(root / "matterbench/vm_capture.py", draft / "vm_capture.py")
    subprocess.run(["git", "apply", root / "phase2/settled-views.patch"], cwd=draft, check=True)
    assert (draft / "project.py").read_bytes() != registered.read_bytes()
    # Exercise the actual tool dispatch with local fakes. No browser, account or network.
    (draft / "simulate.py").write_text("""
import sys, types, io, json, contextlib, base64
from pathlib import Path
base=Path.cwd()
for name in ('work', 'telemetry', 'project'):
    (base/name).mkdir()
sys.modules['surfaces']=types.SimpleNamespace(Browser=None)
sys.argv += [str(base), 'vm']
import project, vm_capture
calls=[]
def render(args, timeout):
    calls.append(tuple(args[:-1]))
    Path(args[-1]).write_bytes(b'\\xff\\xd8\\xff'+str(len(calls)).encode())
    return {'exit':0}
project.invoke=render
project.timing=lambda:dict(turn=1,remaining_s=100)
vm_capture.time.sleep=calls.append
items=project.vm('capture',dict(at='0,1,2',rot='3,4,0'))
assert calls == [('screenshot','--at','0,1,2','--rot','3,4,0','--out'),2.0,calls[0]]
assert base64.b64decode(items[1]['data']) == b'\\xff\\xd8\\xff3'
assert next((base/'telemetry/warmup').iterdir()).read_bytes() == b'\\xff\\xd8\\xff1'
class Preview:
    def __init__(self,*args):pass
    def act(self,args):
        calls.append(args)
        return {},None
    def close(self):pass
project.Browser=Preview
for kind,tool,expected in [('vm','guest',2000),('three','preview',400)]:
    project.KIND=kind
    message={'id':1,'method':'tools/call','params':{'name':tool,'arguments':{'wait_ms':400}}}
    sys.stdin=io.StringIO(json.dumps(message)+'\\n')
    with contextlib.redirect_stdout(io.StringIO()) as buf:
        project.run()
    assert not json.loads(buf.getvalue())['result']['isError']
    assert calls[-1]['wait_ms']==expected
""")
    subprocess.run([sys.executable, "-B", "simulate.py"], cwd=draft, check=True, timeout=30)
