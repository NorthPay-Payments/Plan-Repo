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
