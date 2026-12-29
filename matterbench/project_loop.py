"""Bounded text observations for the isolated, single-action Virtual Matter project loop.

The operator supplies one project, the provider's token counter and the original
tool dispatcher. There is no model connection, shell or evaluation access here.
The operator keeps the complete receipts separately from the rolling transcript.
"""

from copy import deepcopy
from dataclasses import dataclass
import json
from pathlib import Path

from jsonschema import Draft202012Validator

from . import project_search

VERSION = 3
PAGE = 4608
LOOKUPS = {"read_file", "list_files", "search"}
WRITES = {"write_file", "append_file", "edit_file"}


def methods_for(specs, *, writable_files=None):
    """Expose the actual delivery paths to constrained decoding.

    The dispatcher must still enforce the workspace permissions. Omit
    writable_files for projects where the creator can choose new filenames.
    """
    if writable_files is not None:
        if not isinstance(writable_files, (tuple, list, set, frozenset)) or not writable_files:
            raise ValueError("Provide a nonempty collection of relative delivery paths")
        for path in writable_files:
            rel = project_search.relative_path(path)
            if not rel.parts or rel.as_posix() != path:
                raise ValueError("Use project-relative delivery paths")
    methods = deepcopy(specs)
    for method in methods:
        fields = method["inputSchema"]["properties"]
        if method["name"] in WRITES and writable_files is not None:
            path_schema = Draft202012Validator(fields["path"])
            if not all(path_schema.is_valid(path) for path in writable_files):
                raise ValueError("Delivery paths must satisfy the project tool schema")
            fields["path"]["enum"] = sorted(set(writable_files))
        elif method["name"] == "list_files":
            method["description"] = (
                "List one relative directory. Omit directory or use . for the project root. "
                "A trailing / denotes a subdirectory. Follow next start to page."
            )
            fields["start"] = {"type": "integer", "description": "First entry, default 1."}
        elif method["name"] == "read_file":
            method["description"] = (
                "Read numbered lines of a text file. For more, use the returned next start."
            )
        elif method["name"] == "search":
            method["description"] = project_search.DESCRIPTION
            fields["path"]["description"] = "Relative file or directory. Default is the project root."
    return methods


def _page(rows, start, count):
    first = max(1, int(start))
    body = []
    size = 0
    for number in range(first, min(first + max(1, int(count)), len(rows) + 1)):
        line = f"{number} {rows[number - 1]}"
        if body and size + len(line) > PAGE:
            break
        if len(line) > PAGE:
            line = line[:PAGE] + " [long line clipped]"
        body.append(line)
        size += len(line) + 1
    if not body:
        return f"{len(rows)} total. No entries at start={first}."
    last = first + len(body) - 1
    more = f". Next start={last + 1}" if last < len(rows) else ""
    return f"{first}-{last} of {len(rows)}{more}\n" + "\n".join(body)


def lookup(root, name, args):
    """Only public files in the assigned workspace. Never follow project links."""
    root = Path(root).resolve(strict=True)
    if name == "search":
        hits = project_search.search(root, **args)
        if len(hits) > PAGE:
            return hits[:PAGE].rsplit("\n", 1)[0] + "\n[More hits. Narrow the path or query.]"
        return hits
    if name == "list_files":
        if args.get("directory") == "/":
            raise ValueError("Use . for the project root. Absolute paths are unavailable.")
        directory = project_search.target(root, args.get("directory", "."))
        if not directory.is_dir():
            raise ValueError("Expected a project directory")
        rows = []
        for entry in sorted(directory.iterdir()):
            if entry.name.startswith(".") or entry.is_symlink():
                continue
            path = entry.relative_to(root).as_posix()
            if entry.is_dir():
                rows.append(path + "/")
            elif entry.is_file():
                rows.append(f"{path} ({entry.stat().st_size} bytes)")
        return _page(rows, args.get("start", 1), len(rows))
    if name != "read_file":
        raise ValueError("Unknown lookup")
    path = project_search.target(root, args["path"])
    if not path.is_file() or path.stat().st_size > project_search.MAX_BYTES:
        raise ValueError("Expected a text file up to 4 MiB")
    data = path.read_bytes()
    if b"\0" in data:
        raise ValueError("Binary files cannot be read as text")
    return _page(data.decode("utf-8").splitlines(), args.get("start", 1), args.get("lines", 120))


def _unique_keys(items):
    obj = dict(items)
    if len(obj) != len(items):
        raise ValueError("Duplicate action field")
    return obj


@dataclass(frozen=True)
class Outcome:
    name: str
    ok: bool
    text: str
    repeated: bool = False


class Session:
    """Keep instructions, current brief, most recent result and a small cross-window activity log."""

    def __init__(self, messages, methods, *, input_limit, rounds=160):
        self.fixed = messages
        self.validators = {m["name"]: Draft202012Validator(m["inputSchema"]) for m in methods}
        self.limit = input_limit
        self.rounds = rounds
        self.history = []
        self.activity = []
        self.writes = {}
        self.reads = {}
        self.done = False

    def request(self, make_request, count):
        """Size the actual serialized request, including the tool schemas and the progress note."""
        if self.done or len(self.activity) >= self.rounds:
            raise RuntimeError("Project session has ended")
        while True:
            messages = [*self.fixed, *(m for pair in self.history for m in pair)]
            if self.history:
                progress = (
                    f"Round {len(self.activity)}/{self.rounds}. Saved files: "
                    + (", ".join(self.writes)[-384:] or "none")
                    + ". Recent operations: "
                    + " | ".join(self.activity[-16:])[-1024:]
                )
                messages[-1] = {**messages[-1], "content": messages[-1]["content"] + "\n" + progress}
            payload = make_request(messages)
            size = count(payload)
            if size <= self.limit:
                return payload, size
            if len(self.history) <= 1:
                raise ValueError("Brief and latest exchange exceed the input budget")
            self.history.pop(0)

    def accept(self, content, reason, project):
        """Never dispatch an incomplete, malformed or unadvertised action."""
        if self.done or len(self.activity) >= self.rounds:
            raise RuntimeError("Project session has ended")
        if reason == "length":
            detail = "partial" if content else "empty"
            result = Outcome("transport", False, f"Output limit ({detail}). Nothing ran. Split the call.")
            return self._record("[Output limit]", {}, result)
        if reason != "stop":
            raise ValueError("Provider did not complete an action")
        try:
            action = json.loads(content, object_pairs_hook=_unique_keys)
            if not isinstance(action, dict) or set(action) != {"name", "arguments"}:
                raise ValueError
            name, args = action["name"], action["arguments"]
            if name == "finish":
                if not isinstance(args, dict) or set(args) != {"handoff"}:
                    raise ValueError
                if not isinstance(args["handoff"], str) or not args["handoff"].strip():
                    raise ValueError
                self.done = True
                return Outcome(name, True, args["handoff"])
            if (
                not isinstance(name, str)
                or name not in self.validators
                or not self.validators[name].is_valid(args)
            ):
                raise ValueError
        except (TypeError, ValueError, RecursionError):
            result = Outcome(
                "transport", False, "Invalid action. Nothing ran. Use one listed tool and its schema."
            )
            return self._record("[Invalid action]", {}, result)

        repeated = False
        try:
            if name in LOOKUPS:
                text = lookup(project.root, name, args)
                key = (name, json.dumps(args, sort_keys=True))
                previous = self.reads.get(key)
                repeated = previous is not None and previous[0] == text
                if repeated:
                    text = f"Unchanged since round {previous[1]}.\n" + text
                else:
                    self.reads[key] = (text, len(self.activity) + 1)
            else:
                blocks = project.call(name, args)
                text = "\n".join(
                    b["text"] if b["type"] == "text" else "[Image retained by operator]" for b in blocks
                )
                if len(text) > PAGE:
                    text = text[:PAGE] + "\n[Clipped. Request a smaller result.]"
                if name in WRITES:
                    self.writes[args["path"]] = len(self.activity) + 1
            result = Outcome(name, True, text, repeated)
        except TimeoutError:
            # The operator's wall clock can expire inside a lookup or a write.
            raise
        except (OSError, ValueError, KeyError) as exc:
            detail = type(exc).__name__ if isinstance(exc, OSError) else str(exc)
            result = Outcome(name, False, "Tool error: " + detail[:480])
        return self._record(content, args, result)

    def _record(self, content, args, result):
        target = args.get("path", args.get("directory", "")) or "."
        if result.name == "read_file" and result.ok:
            page = result.text.partition("\n")[2] if result.repeated else result.text
            target += " " + page.partition("\n")[0]
        if result.name == "search":
            target += " " + args.get("query", "")
        state = "failed" if not result.ok else "unchanged" if result.repeated else "ok"
        self.activity.append(f"{result.name} {str(target)[:96]} {state}")
        self.history.append(
            (
                {"role": "assistant", "content": content},
                {"role": "tool", "name": result.name, "content": result.text},
            )
        )
        return result
