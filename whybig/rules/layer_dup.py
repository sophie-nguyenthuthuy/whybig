"""Same path written in multiple Docker layers — only the last copy is
visible, every earlier copy is pure waste you still download."""
from __future__ import annotations

from ..core import Finding, human

RULE = "WB006"
TITLE = "files duplicated across layers"
APPLIES = {"docker-image"}


def check(report):
    copies = report.meta.get("path_copies", {})
    wasted = 0
    offenders = []
    for path, versions in copies.items():
        if len(versions) < 2:
            continue
        w = sum(size for _, size in versions[:-1])  # all but the surviving copy
        wasted += w
        offenders.append((w, path, len(versions)))
    if not wasted:
        return []
    offenders.sort(reverse=True)
    top = ", ".join(f"{p} (x{n}, {human(w)})" for w, p, n in offenders[:5])
    return [Finding(
        rule=RULE, title=TITLE, size=wasted,
        message=f"{human(wasted)} shadowed by later layers; worst: {top}",
        fix="combine the RUN/COPY steps that rewrite these paths, or use a multi-stage build",
        paths=[p for _, p, _ in offenders[:10]],
    )]
