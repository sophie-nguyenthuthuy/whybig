"""APT package lists / archive cache left in a Docker layer."""
from __future__ import annotations

from ..core import Finding, human, topmost

RULE = "WB002"
TITLE = "apt cache shipped"
APPLIES = {"docker-image", "dir", "archive"}

_TARGETS = ("var/lib/apt/lists", "var/cache/apt")


def check(report):
    hits = topmost(report.tree, lambda p, n: any(p.endswith(t) for t in _TARGETS))
    if not hits:
        return []
    size = sum(n.size for _, n in hits)
    return [Finding(
        rule=RULE, title=TITLE, size=size,
        message=f"{human(size)} of apt metadata at " + ", ".join(p for p, _ in hits),
        fix="end the same RUN with: && rm -rf /var/lib/apt/lists/* (or use --mount=type=cache)",
        paths=[p for p, _ in hits],
    )]
