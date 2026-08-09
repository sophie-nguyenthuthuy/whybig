"""Test suites packaged inside a wheel."""
from __future__ import annotations

from ..core import Finding, human, topmost

RULE = "WB005"
TITLE = "tests shipped in wheel"
APPLIES = {"wheel"}

_NAMES = {"tests", "test", "testing"}


def check(report):
    hits = topmost(report.tree, lambda p, n: n.name in _NAMES and n.children)
    if not hits:
        return []
    size = sum(n.size for _, n in hits)
    return [Finding(
        rule=RULE, title=TITLE, size=size,
        message=f"{human(size)} of test code at " + ", ".join(p for p, _ in hits),
        fix='exclude in pyproject: [tool.setuptools.packages.find] exclude = ["tests*"]',
        paths=[p for p, _ in hits],
    )]
