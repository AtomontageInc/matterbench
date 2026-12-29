from pathlib import Path

import pytest

from matterbench.project_search import search


def test_search_project_root_and_subdirectories(tmp_path):
    (tmp_path / "Skills").mkdir()
    (tmp_path / "Skills" / "Voxel Guide.md").write_text("one\nbrush²\n")
    (tmp_path / "AGENTS.md").write_text("Brush [1]\n")
    expected = "AGENTS.md:1 Brush [1]\nSkills/Voxel Guide.md:2 brush²"
    assert search(tmp_path, "brush") == search(tmp_path, "brush", ".") == expected
    assert search(tmp_path, "brush", "./Skills") == "Skills/Voxel Guide.md:2 brush²"
    assert search(tmp_path, "[1]", "AGENTS.md") == "AGENTS.md:1 Brush [1]"
    assert search(tmp_path, "absent", ".") == "No matches"
    assert search(tmp_path, "brush", ".", limit=1) == "AGENTS.md:1 Brush [1]"


@pytest.mark.parametrize("invalid", ["..", "../outside", "/tmp", ".hidden", ".hidden/a", "a\\b", "a\0b"])
def test_cannot_read_other_projects(tmp_path, invalid):
    with pytest.raises(ValueError):
        search(tmp_path, "private", invalid)


def test_discovery_ignores_hidden_large_and_binary_files_and_links(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    (tmp_path / "outside").write_text("private")
    (project / "file-link").symlink_to(tmp_path / "outside")
    (project / "directory-link").symlink_to(tmp_path, target_is_directory=True)
    (project / ".env").write_text("private")
    (project / ".hidden").mkdir()
    (project / ".hidden/child").write_text("private")
    (project / "binary").write_bytes(b"private\x00")
    (project / "other").write_bytes(b"private\xff")
    (project / "large").write_bytes(b"private" + b"\n" * 4_194_304)
    assert search(project, "private", ".") == "No matches"
    for path in ("file-link", "directory-link", "directory-link/outside", "not-here"):
        with pytest.raises(ValueError):
            search(project, "private", path)


def test_search_is_bounded_and_uses_relative_paths(tmp_path):
    (tmp_path / "text").write_text(("match " + "x" * 500 + "\n") * 120)
    result = search(tmp_path, "match", ".", limit=500)
    assert str(Path(tmp_path)) not in result
    assert result.startswith("text:1 match ")
    assert len(result) <= 18000
    assert len(result.splitlines()) <= 100
