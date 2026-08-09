"""Pip download/wheel cache shipped inside the artifact."""
from __future__ import annotations

from ..core import Finding, human, topmost

RULE = "WB001"
TITLE = "pip cache shipped"
APPLIES = {"docker-image", "dir", "archive"}


def check(report):
    hits = topmost(report.tree, lambda p, n: p.split("/")[-2:] == [".cache", "pip"])
    if not hits:
        return []
    size = sum(n.size for _, n in hits)
    return [Finding(
        rule=RULE, title=TITLE, size=size,
        message=f"{human(size)} of pip cache at " + ", ".join(p for p, _ in hits),
        fix="pip install --no-cache-dir, or RUN --mount=type=cache,target=/root/.cache/pip",
        paths=[p for p, _ in hits],
    )]
