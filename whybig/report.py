"""Terminal report rendering."""
from __future__ import annotations

from .core import culprits, human


def render_terminal(report, top=15):
    lines = []
    lines.append(f"whybig — {report.target}")
    lines.append(f"kind: {report.kind}   total: {human(report.total)}")
    if report.kind == "docker-image":
        layers = report.meta.get("layers", [])
        lines.append(f"layers: {len(layers)}")
    lines.append("")
    lines.append("Top culprits:")
    picks = culprits(report.tree, limit=top)
    if not picks:
        lines.append("  (nothing above 1% of total)")
    for path, node in picks:
        pct = 100 * node.size // max(report.total, 1)
        lines.append(f"  {human(node.size):>10}  {pct:>3}%  {path}")
    lines.append("")
    if report.findings:
        reclaim = sum(f.size for f in report.findings)
        lines.append(f"Findings ({len(report.findings)}, ~{human(reclaim)} reclaimable):")
        for f in report.findings:
            lines.append(f"  [{f.rule}] {human(f.size):>10}  {f.title}")
            lines.append(f"           {f.message}")
            lines.append(f"           fix: {f.fix}")
    else:
        lines.append("Findings: none — nothing obviously wasteful. Check the treemap.")
    return "\n".join(lines)
