import os
import subprocess

import pytest

from whybig.analyzers import analyze
from whybig.detect import detect
from whybig.rules import run_rules


def _git(cwd, *args):
    subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path):
    _git(tmp_path.parent, "init", "-q", str(tmp_path))
    _git(tmp_path, "config", "user.email", "t@t.t")
    _git(tmp_path, "config", "user.name", "t")
    return tmp_path


def test_big_blob_in_history_only(repo):
    big = repo / "dataset.bin"
    big.write_bytes(os.urandom(2 * 1024 * 1024))  # 2 MiB, incompressible
    (repo / "keep.txt").write_text("hello")
    _git(repo, "add", ".")
    _git(repo, "commit", "-qm", "add data")
    _git(repo, "rm", "-q", "dataset.bin")
    _git(repo, "commit", "-qm", "remove data")

    assert detect(str(repo)) == "git-repo"
    r = analyze("git-repo", str(repo))
    assert "dataset.bin" in r.meta["path_disk"]
    assert "dataset.bin" not in r.meta["head_paths"]
    assert "keep.txt" in r.meta["head_paths"]

    run_rules(r)
    f = {x.rule: x for x in r.findings}
    assert "WB011" in f
    assert "dataset.bin" in f["WB011"].paths


def test_small_repo_no_findings(repo):
    (repo / "a.txt").write_text("tiny")
    _git(repo, "add", ".")
    _git(repo, "commit", "-qm", "init")
    r = analyze("git-repo", str(repo))
    run_rules(r)
    assert not any(x.rule == "WB011" for x in r.findings)
