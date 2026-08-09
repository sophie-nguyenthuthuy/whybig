"""Source maps shipped to production."""
from __future__ import annotations

from ..core import Finding, human, topmost

RULE = "WB009"
TITLE = "source maps shipped"
APPLIES = {"docker-image", "dir", "archive"}

_SUFFIXES = (".js.map", ".mjs.map", ".css.map")


def check(report):
    hits = topmost(report.tree, lambda p, n: n.name.endswith(_SUFFIXES))
    if not hits:
        return []
    size = sum(n.size for _, n in hits)
    return [Finding(
        rule=RULE, title=TITLE, size=size,
        message=f"{human(size)} of source maps ({len(hits)} files)",
        fix="build prod without maps (or hidden-source-map uploaded to your error tracker only)",
        paths=[p for p, _ in hits[:10]],
    )]
