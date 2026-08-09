"""Git repo analyzer: on-disk (packed) weight of every object across ALL
history, attributed to file paths. Answers "why is my clone so big", which is
usually about history, not the worktree."""
from __future__ import annotations

import subprocess

from ..core import Node, Report

KIND = "git-repo"


def _git(path, *args, input_text=None):
    return subprocess.run(
        ["git", "-C", str(path), *args],
        input=input_text, capture_output=True, text=True, check=True,
    ).stdout


def analyze(path):
    objects = _git(path, "rev-list", "--objects", "--all")
    batch = _git(
        path, "cat-file",
        "--batch-check=%(objecttype) %(objectsize) %(objectsize:disk) %(rest)",
        input_text=objects,
    )
    path_disk = {}   # path -> summed on-disk bytes across all versions
    path_versions = {}
    other_disk = 0   # commits/trees overhead
    for line in batch.splitlines():
        parts = line.split(" ", 3)
        if len(parts) < 3:
            continue
        otype, _size, disk = parts[0], parts[1], parts[2]
        try:
            disk = int(disk)
        except ValueError:
            continue
        if otype == "blob":
            p = parts[3] if len(parts) > 3 and parts[3] else "(no path)"
            path_disk[p] = path_disk.get(p, 0) + disk
            path_versions[p] = path_versions.get(p, 0) + 1
        else:
            other_disk += disk

    try:
        head = set(_git(path, "ls-tree", "-r", "--name-only", "HEAD").splitlines())
    except subprocess.CalledProcessError:
        head = set()

    tree = Node("")
    for p, disk in path_disk.items():
        tree.add(p, disk)
    if other_disk:
        tree.add("(commits+trees)", other_disk)

    meta = {
        "path_disk": path_disk,
        "path_versions": path_versions,
        "head_paths": head,
    }
    return Report(kind=KIND, target=str(path), total=tree.size, tree=tree, meta=meta)
