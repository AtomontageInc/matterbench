from pathlib import Path

import pytest

from matterbench.articles import article, repository_link, source_navigation


def test_private_or_unset_repository_keeps_only_available_download():
    header = Path("matterbench/web/index.html").read_text()
    data = {"setup": {"repository": None}}
    assert "repository.zip" not in source_navigation(header, data)
    data["source"] = True
    assert source_navigation(header, data) == header
    assert "github.com" not in header


def test_repo_header_and_fallback_for_script_free_readers():
    header = Path("matterbench/web/index.html").read_text()
    project = "https://github.com/example/project"
    data = {"setup": {"repository": project, "sponsor": "Example"}, "source": True}
    html = source_navigation(header, data)
    assert f'id="repo" href="{project}">GitHub</a>' in html
    assert html.count('href="repository.zip" download>Source ZIP</a>') == 1
    page = article("Test", "Guide", "Lead", "<p>Example</p>", data)
    assert f'href="{project}">GitHub</a>' in page
    assert 'href="../repository.zip">Source ZIP</a>' in page


@pytest.mark.parametrize(
    "url",
    [
        "git@example.org:project/code",
        "http://example.org/org/repo",
        "https://user@example.org/org/repo",
        "https://example.org/org/repo?token=redacted",
        "https://example.org/org/repo#section",
        "javascript:alert(1)",
        True,
    ],
)
def test_repository_does_not_accept_credentials_or_untrusted_schemes(url):
    with pytest.raises(ValueError):
        repository_link({"repository": url})
