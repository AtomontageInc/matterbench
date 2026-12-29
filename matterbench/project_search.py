"""Version 2 of the literal search tool for isolated Virtual Matter creator projects.

The original file-only implementation failed on an explicit project root. Keep
its receipts intact and identify this tool version on subsequent submissions.
This tool operates inside the creator's designated, single-writer workspace.
"""

from pathlib import Path

VERSION = 2
DESCRIPTION = "Find literal text in a file or directory. Omit path or use . for the entire project."
MAX_BYTES = 4 * 1024**2


def relative_path(path):
    """Validate visible project paths, including files that do not exist yet."""
    if not isinstance(path, str) or len(path) > 360 or "\0" in path or "\\" in path:
        raise ValueError("Use a relative project path")
    rel = Path(path)
    if rel.is_absolute() or any(name.startswith(".") for name in rel.parts):
        raise ValueError("Use a visible project path")
    return rel


def target(root, path):
    item = root
    for name in relative_path(path).parts:
        item = item / name
        if item.is_symlink():
            raise ValueError("Project links are unavailable")
    if not (item.is_dir() or item.is_file()):
        raise ValueError("No such project file or directory")
    return item


def _files(item):
    if item.is_file():
        yield item
        return
    # Prune links and private directories before traversing them.
    for directory, subdirs, names in item.walk(follow_symlinks=False):
        subdirs[:] = sorted(n for n in subdirs if not n.startswith("."))
        for name in sorted(names):
            entry = directory / name
            if not name.startswith(".") and not entry.is_symlink() and entry.is_file():
                yield entry


def search(root, query, path=".", limit=30):
    """Return bounded file:line excerpts, independent of how the root was specified."""
    root = Path(root).resolve(strict=True)
    if not root.is_dir() or not isinstance(query, str) or not query:
        raise ValueError("Provide a project directory and literal search text")
    needle = query.casefold()
    limit = min(100, max(1, int(limit)))
    hits = []
    for entry in _files(target(root, path)):
        if entry.stat().st_size > MAX_BYTES:
            continue
        data = entry.read_bytes()
        if b"\0" in data:
            continue
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            continue
        for index, line in enumerate(text.splitlines(), 1):
            if needle in line.casefold():
                hits.append(f"{entry.relative_to(root)}:{index} {line[:420]}")
                if len(hits) == limit:
                    return "\n".join(hits)[:18000]
    return "\n".join(hits)[:18000] or "No matches"
