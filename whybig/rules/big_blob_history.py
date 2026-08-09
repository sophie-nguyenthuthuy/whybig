"""Large blobs that live only in git history — deleted from the worktree but
still downloaded by every clone."""
from __future__ import annotations

from ..core import Finding, human

RULE = "WB011"
TITLE = "large blobs in history only"
APPLIES = {"git-repo"}

THRESHOLD = 1024 * 1024  # 1 MiB on-disk (packed)


def check(report):
    path_disk = report.meta.get("path_disk", {})
    head = report.meta.get("head_paths", set())
    offenders = [
        (disk, p) for p, disk in path_disk.items()
        if disk >= THRESHOLD and p not in head and p != "(no path)"
    ]
    if not offenders:
        return []
    offenders.sort(reverse=True)
    size = sum(d for d, _ in offenders)
    top = ", ".join(f"{p} ({human(d)})" for d, p in offenders[:5])
    return [Finding(
        rule=RULE, title=TITLE, size=size,
        message=f"{human(size)} of blobs not in HEAD: {top}",
        fix="git filter-repo --strip-blobs-bigger-than 1M (history rewrite!), or move to Git LFS",
        paths=[p for _, p in offenders[:10]],
    )]
