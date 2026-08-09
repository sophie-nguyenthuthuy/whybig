"""Static libraries (.a/.la) shipped in a runtime artifact — link-time only."""
from __future__ import annotations

from ..core import Finding, human, topmost

RULE = "WB012"
TITLE = "static libraries shipped"
APPLIES = {"docker-image", "wheel", "dir", "archive"}


def check(report):
    hits = topmost(report.tree, lambda p, n: n.name.endswith((".a", ".la")))
    if not hits:
        return []
    size = sum(n.size for _, n in hits)
    if size < 64 * 1024:  # not worth flagging
        return []
    return [Finding(
        rule=RULE, title=TITLE, size=size,
        message=f"{human(size)} of static libs ({len(hits)} files)",
        fix="remove -dev packages / *.a from the final stage; runtime only needs shared libs",
        paths=[p for p, _ in hits[:10]],
    )]
