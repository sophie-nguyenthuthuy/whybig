"""__pycache__ dirs and stray .pyc files."""
from __future__ import annotations

from ..core import Finding, human, topmost

RULE = "WB003"
TITLE = "Python bytecode shipped"
APPLIES = {"docker-image", "wheel", "dir", "archive"}


def check(report):
    hits = topmost(
        report.tree,
        lambda p, n: n.name == "__pycache__" or n.name.endswith(".pyc"),
    )
    if not hits:
        return []
    size = sum(n.size for _, n in hits)
    return [Finding(
        rule=RULE, title=TITLE, size=size,
        message=f"{human(size)} of __pycache__/.pyc across {len(hits)} locations",
        fix="set PYTHONDONTWRITEBYTECODE=1 / add __pycache__ to .dockerignore and sdist excludes",
        paths=[p for p, _ in hits[:10]],
    )]
