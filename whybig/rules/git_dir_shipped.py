"""A .git directory baked into the artifact (image, wheel, archive)."""
from __future__ import annotations

from ..core import Finding, human, topmost

RULE = "WB004"
TITLE = ".git directory shipped"
APPLIES = {"docker-image", "wheel", "archive"}  # not git-repo/dir: .git is expected there


def check(report):
    hits = topmost(report.tree, lambda p, n: n.name == ".git")
    if not hits:
        return []
    size = sum(n.size for _, n in hits)
    return [Finding(
        rule=RULE, title=TITLE, size=size,
        message=f"{human(size)} of git history at " + ", ".join(p for p, _ in hits),
        fix="add .git to .dockerignore; COPY only what the build needs, or use multi-stage builds",
        paths=[p for p, _ in hits],
    )]
