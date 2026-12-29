"""Synthetic isolated projects only. No account, editor, weights or model endpoint."""

import json
from types import SimpleNamespace

import pytest

from matterbench.project_loop import PAGE, Session, lookup, methods_for


def method(name, **fields):
    return {
        "name": name,
        "inputSchema": {
            "type": "object",
            "properties": {key: {"type": value} for key, value in fields.items()},
            "required": list(fields),
            "additionalProperties": False,
        },
    }


def action(name, **args):
    return json.dumps({"name": name, "arguments": args})


def test_project_listing_is_navigable_despite_many_assets(tmp_path):
    assets = tmp_path / "Assets"
    assets.mkdir()
    for i in range(200):
        (assets / f"{i:03}.png").touch()
    (tmp_path / "project.md").write_text("Vox example")
    (tmp_path / ".private").touch()
    (tmp_path / "elsewhere").symlink_to(tmp_path.parent, target_is_directory=True)
    spec = method("list_files")
    update = methods_for([spec])[0]
    assert "start" not in spec["inputSchema"]["properties"]
    assert "start" in update["inputSchema"]["properties"]
    root = lookup(tmp_path, "list_files", {})
    assert "Assets/" in root and "project.md" in root
    assert "private" not in root and "elsewhere" not in root and ".png" not in root
    page = lookup(tmp_path, "list_files", {"directory": "Assets"}).splitlines()
    assert f"Next start={len(page)}" in page[0]
    assert "199.png" in lookup(tmp_path, "list_files", {"directory": "Assets", "start": len(page)})
    assert "project.md:1" in lookup(tmp_path, "search", {"query": "vox", "path": "."})
    with pytest.raises(ValueError):
        lookup(tmp_path, "list_files", {"directory": "elsewhere"})
    with pytest.raises(ValueError):
        lookup(tmp_path, "read_file", {"path": "../secret"})


def test_paged_read_has_no_gaps(tmp_path):
    lines = ["A" * 290 for _ in range(160)]
    (tmp_path / "guide").write_text("\n".join(lines))
    received = []
    start = 1
    while start <= len(lines):
        result = lookup(tmp_path, "read_file", {"path": "guide", "start": start})
        assert len(result) <= PAGE + 80
        header, *body = result.splitlines()
        received.extend(body)
        start += len(body)
        if start <= len(lines):
            assert f"Next start={start}" in header
    assert received == [f"{i} {line}" for i, line in enumerate(lines, 1)]


def test_fixed_delivery_paths_match_the_workspace_before_dispatch(tmp_path):
    saved = []

    def write(name, args):
        saved.append(args["path"])
        return [{"type": "text", "text": "saved"}]

    project = SimpleNamespace(root=tmp_path, call=write)
    original = [method(name, path="string", content="string") for name in ("write_file", "append_file")]
    scoped = methods_for(original, writable_files=["Hinge Recipe.lua"])
    assert methods_for(original) == original
    for spec in scoped:
        assert spec["inputSchema"]["properties"]["path"]["enum"] == ["Hinge Recipe.lua"]
    session = Session([], scoped, input_limit=100)
    for name in ("write_file", "append_file"):
        bad = action(name, path="shared/hinge/Hinge Recipe.lua", content="wrong location")
        assert not session.accept(bad, "stop", project).ok
        assert session.accept(action(name, path="Hinge Recipe.lua", content="ok"), "stop", project).ok
    assert saved == ["Hinge Recipe.lua", "Hinge Recipe.lua"]
    for paths in ([], ["/file"], ["../other"], ["."], [".secret"], "file.lua"):
        with pytest.raises(ValueError):
            methods_for(original, writable_files=paths)
    with pytest.raises(ValueError, match="schema"):
        methods_for(scoped, writable_files=["other.lua"])


def test_whole_number_json_and_root_errors(tmp_path):
    (tmp_path / "guide").write_text("first\nsecond\nthird")
    spec = method("read_file", path="string", start="integer", lines="integer")
    session = Session([], [spec], input_limit=100)
    # JSON Schema accepts a whole number spelled as a decimal.
    read = action("read_file", path="guide", start=2.0, lines=1.0)
    assert "2 second" in session.accept(read, "stop", SimpleNamespace(root=tmp_path)).text
    with pytest.raises(ValueError, match="project root"):
        lookup(tmp_path, "list_files", {"directory": "/"})


def test_operator_deadline_interrupts_the_loop(tmp_path):
    def deadline(name, args):
        raise TimeoutError("deadline")

    session = Session([], [method("time_left")], input_limit=100)
    with pytest.raises(TimeoutError, match="deadline"):
        session.accept(action("time_left"), "stop", SimpleNamespace(root=tmp_path, call=deadline))


def test_rolling_window_preserves_progress_and_rechecks_reads(tmp_path):
    def write(name, args):
        assert name == "write_file"
        (tmp_path / args["path"]).write_text(args["content"])
        return [{"type": "text", "text": "saved"}]

    root = SimpleNamespace(root=tmp_path, call=write)
    methods = [method("write_file", path="string", content="string"), method("read_file", path="string")]
    fixed = [{"role": "system", "content": "instructions"}, {"role": "user", "content": "brief"}]
    session = Session(fixed, methods, input_limit=4)
    edit = action("write_file", path="task.lua", content="old")
    read = action("read_file", path="task.lua")
    assert session.accept(edit, "stop", root).ok
    assert not session.accept(read, "stop", root).repeated
    payload, size = session.request(list, len)
    assert payload[:2] == fixed and size == 4 and len(session.history) == 1
    assert "1 old" in payload[-1]["content"] and "Saved files: task.lua" in payload[-1]["content"]
    assert session.request(list, len) == (payload, size)
    assert session.accept(read, "stop", root).repeated
    assert session.accept(edit.replace("old", "new"), "stop", root).ok
    updated = session.accept(read, "stop", root)
    assert not updated.repeated and "1 new" in updated.text
    assert session.accept(action("finish", handoff="untested"), "stop", root).ok
    with pytest.raises(RuntimeError):
        session.accept(edit, "stop", root)


@pytest.mark.parametrize(
    "content,reason",
    [
        ("", "length"),
        (action("write_file", path="task.lua", content="partial"), "length"),
        ('{"name":"write_file"', "stop"),
        ('{"name":"x","name":"finish","arguments":{"handoff":"ambiguous"}}', "stop"),
        (action("unavailable"), "stop"),
        (action("write_file", path=42, content="malformed"), "stop"),
        (action("finish", handoff=""), "stop"),
    ],
)
def test_never_execute_bad_or_truncated_actions(content, reason):
    session = Session([], [method("write_file", path="string", content="string")], input_limit=10, rounds=1)
    failure = session.accept(content, reason, None)
    assert not failure.ok and failure.name == "transport" and "Nothing ran" in failure.text
    assert not session.writes
    with pytest.raises(RuntimeError):
        session.request(list, len)


def test_input_limits_never_remove_the_brief_or_latest_result():
    session = Session([{"role": "user", "content": "brief"}], [], input_limit=1)
    session.accept("", "length", None)
    with pytest.raises(ValueError, match="budget"):
        session.request(list, len)
    assert len(session.history) == 1
