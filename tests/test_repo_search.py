import pytest

from planner.pipeline import DEFAULT_REPO
from planner.repo_search import RepoAccessError, RepoSearch


@pytest.fixture
def repo():
    return RepoSearch(DEFAULT_REPO, ["app/", "tests/", "README.md"])


def test_finds_code(repo):
    hits = repo.search(["captured_amount"])
    assert hits and all(h.path.startswith("app/") for h in hits)


def test_only_allowed_paths_listed(repo):
    assert "requirements.txt" not in repo.files()
    assert "app/main.py" in repo.files()


@pytest.mark.parametrize("path", ["../../pyproject.toml", "/etc/passwd", "requirements.txt"])
def test_reads_outside_read_paths_are_refused(repo, path):
    with pytest.raises(RepoAccessError):
        repo.read(path)


def test_planner_has_no_write_api(repo):
    assert not any(hasattr(repo, m) for m in ("write", "delete", "commit", "run"))


def test_missing_repo_raises(tmp_path):
    with pytest.raises(RepoAccessError):
        RepoSearch(tmp_path / "missing", ["app/"])


def test_outline_lists_defs_and_module_level_names(tmp_path):
    (tmp_path / "app.py").write_text(
        "import re\n\nclass Handler:\n    payments = {}\n\n    def do_POST(self):\n"
        "        local = 1\n        return local\n\ndef create_server():\n    return 1\n")
    lines = RepoSearch(tmp_path, ["app.py"]).outline()
    assert lines == ["app.py:3: class Handler:", "app.py:4: payments = {}",
                     "app.py:6: def do_POST(self):", "app.py:10: def create_server():"]


def test_context_block_includes_the_outline(tmp_path):
    (tmp_path / "app.py").write_text("def capture(amount):\n    return amount\n")
    text, files = RepoSearch(tmp_path, ["app.py"]).context_block(["nothing-matches"])
    assert "app.py:1: def capture(amount):" in text and files == ["app.py"]
