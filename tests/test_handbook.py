from zipfile import ZipFile

import pytest

from matterbench import handbook
from matterbench.articles import article
from matterbench.core import write
from matterbench.publish import link_guides


def test_only_project_documents_and_sources(tmp_path):
    project = tmp_path / "site"
    write(
        project / "METHODOLOGY.md",
        "# Evaluation\n\n[guide](REPRODUCIBILITY.md#test)\n\n[external](https://example.org/a)\n\n[local](near.md)\n\n[private](../private.txt)",
    )
    write(project / "REPRODUCIBILITY.md", "# How to\n\n## Test\n\n### Detail\n\n## Test")
    write(project / "data/issue/README.md", "# Model")
    write(project / "near.md", "Unlisted")
    write(tmp_path / "private.txt", "secret")
    (project / "README.md").symlink_to(tmp_path / "private.txt")
    guides = handbook.pages(project)
    assert guides == {
        "METHODOLOGY.md": "guides/methodology.html",
        "REPRODUCIBILITY.md": "guides/reproducibility.html",
    }
    data = {"handbook": guides, "setup": {"sponsor": "Example"}}
    handbook.install(project, data, article)
    output = (project / "guides/methodology.html").read_text()
    assert 'href="reproducibility.html#topic-test"' in output
    assert 'href="../METHODOLOGY.md" download' in output
    assert 'href="https://example.org/a"' in output
    assert 'href="../near.md"' in output
    assert "private.txt" not in output
    assert "<script" not in output
    assert "On this page" not in output
    assert "topic-test-1" in (project / "guides/reproducibility.html").read_text()
    assert "On this page" in (project / "guides/reproducibility.html").read_text()
    assert (project / "guides/index.html").is_file()


def test_no_active_content_in_guides(tmp_path):
    name = "README.md"
    write(
        tmp_path / name,
        """# Quickstart

<script>bad()</script>

![remote](https://example.org/a.png)

[x](javascript:bad)

[command](file:///a)

[local](http://127.0.0.1/)

| Task | Count |
|---|---|
| Signal | 3 |

```html
<script>source()</script>
```
""",
    )
    body = handbook.render(tmp_path, name, handbook.pages(tmp_path))
    assert "<script" not in body and "&lt;script&gt;" in body
    assert "<img" not in body and "a.png" not in body
    assert "href=" not in body
    assert '<th scope="col">Count</th>' in body
    assert 'class="scroll"' in body
    assert '<code class="language-html">' in body


@pytest.mark.parametrize(
    "href",
    [
        "//example.org/page",
        "%2fother",
        "../secret",
        "%2e%2e/secret",
        "..%5csecret",
        "https://name:secret@example.com",
        "data:text/plain,abc",
    ],
)
def test_disallowed_destination(tmp_path, href):
    assert handbook.target(tmp_path, "README.md", href, {}) is None


def test_guide_references_resolve_at_both_depths(tmp_path):
    site = tmp_path / "site"
    site.mkdir()
    with ZipFile(site / "repository.zip", "w") as public:
        public.writestr(
            "examples/COLUMNS.md",
            "# Dictionary\n\n[discussion](../docs/RAILWAY_REVIEW.md) [data](trials.csv)",
        )
        public.writestr("examples/trials.csv", "id,task\n")
        public.writestr("docs/RAILWAY_REVIEW.md", "# Railway")
    link_guides(site, ["RAILWAY_REVIEW.md"])
    assert (
        "[discussion](RAILWAY_REVIEW.md) [data](downloads/trials.csv)" in (site / "COLUMNS.md").read_text()
    )
    assert (
        "[discussion](../RAILWAY_REVIEW.md) [data](trials.csv)"
        in (site / "downloads/COLUMNS.md").read_text()
    )
    text = handbook.render(site, "COLUMNS.md", handbook.pages(site))
    assert 'href="railway-review.html"' in text
    assert 'href="../downloads/trials.csv"' in text
