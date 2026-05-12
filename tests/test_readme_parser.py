import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest


REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = REPO_ROOT / "parser" / "readme.js"


def run_readme_parser(tmp_path):
    if shutil.which("node") is None:
        pytest.skip("node is required to exercise parser/readme.js")

    return subprocess.run(
        ["node", str(SCRIPT_PATH)],
        cwd=tmp_path,
        text=True,
        capture_output=True,
        check=True,
    )


def write_papers(tmp_path, papers):
    (tmp_path / "papers.json").write_text(
        json.dumps(papers),
        encoding="utf8",
    )


def test_merges_new_papers_without_duplicating_existing_entries(tmp_path):
    (tmp_path / "readme.md").write_text(
        "\n".join(
            [
                "# Awesome TinyML",
                "",
                "Intro text.",
                "",
                "## Papers (1)",
                "- [Existing Paper](https://example.test/existing)",
                "",
                "## Last Updated",
                "Old timestamp",
                "",
                "## Contributing",
                "Send a pull request.",
                "",
            ]
        ),
        encoding="utf8",
    )
    write_papers(
        tmp_path,
        [
            {
                "title": "Existing Paper",
                "link": "https://example.test/existing",
            },
            {
                "title": "New Paper",
                "link": "https://example.test/new",
            },
        ],
    )

    result = run_readme_parser(tmp_path)
    readme = (tmp_path / "readme.md").read_text(encoding="utf8")

    assert "README updated successfully." in result.stdout
    assert "## Papers (2)" in readme
    assert readme.count("- [Existing Paper](https://example.test/existing)") == 1
    assert "- [New Paper](https://example.test/new)" in readme
    assert "Old timestamp" not in readme
    assert re.search(r"## Last Updated\n.+UTC\n\n+## Contributing", readme)


def test_creates_missing_readme_with_papers_and_timestamp(tmp_path):
    write_papers(
        tmp_path,
        [
            {"title": "First Paper", "link": "https://example.test/first"},
            {"title": "Second Paper", "link": "https://example.test/second"},
        ],
    )

    run_readme_parser(tmp_path)
    readme = (tmp_path / "readme.md").read_text(encoding="utf8")

    assert readme.startswith("## Papers (2)")
    assert "- [First Paper](https://example.test/first)" in readme
    assert "- [Second Paper](https://example.test/second)" in readme
    assert re.search(r"## Last Updated\n.+UTC\n?$", readme)


def test_adds_papers_section_to_existing_readme(tmp_path):
    (tmp_path / "readme.md").write_text(
        "# Awesome TinyML\n\n## Resources\nExisting resources.\n",
        encoding="utf8",
    )
    write_papers(
        tmp_path,
        [{"title": "Tiny Paper", "link": "https://example.test/tiny"}],
    )

    run_readme_parser(tmp_path)
    readme = (tmp_path / "readme.md").read_text(encoding="utf8")

    assert "## Resources\nExisting resources." in readme
    assert "## Papers (1)" in readme
    assert "- [Tiny Paper](https://example.test/tiny)" in readme
    assert "## Last Updated" in readme


def test_malformed_papers_json_keeps_existing_papers(tmp_path):
    (tmp_path / "readme.md").write_text(
        "\n".join(
            [
                "# Awesome TinyML",
                "",
                "## Papers",
                "- [Existing Paper](https://example.test/existing)",
                "",
            ]
        ),
        encoding="utf8",
    )
    (tmp_path / "papers.json").write_text("{not valid json", encoding="utf8")

    result = run_readme_parser(tmp_path)
    readme = (tmp_path / "readme.md").read_text(encoding="utf8")

    assert "Error reading or parsing papers.json:" in result.stderr
    assert "## Papers (1)" in readme
    assert readme.count("- [Existing Paper](https://example.test/existing)") == 1
    assert "## Last Updated" in readme
