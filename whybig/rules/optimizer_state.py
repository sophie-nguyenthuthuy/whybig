"""Optimizer state saved alongside weights — training resume data an
inference checkpoint doesn't need (Adam state is 2x the weights)."""
from __future__ import annotations

from ..core import Finding, human

RULE = "WB008"
TITLE = "optimizer state in checkpoint"
APPLIES = {"checkpoint"}

_TOKENS = ("optimizer", "exp_avg", "exp_avg_sq", "momentum_buffer", "adam", "opt_state")


def _matches(name):
    low = name.lower()
    return any(t in low for t in _TOKENS)


def check(report):
    names = report.meta.get("tensor_names") or []
    matched = [n for n in names if _matches(n)]
    size = 0
    if matched:
        # sum bytes of matching tensor subtrees
        for path, node in report.tree.iter():
            if not node.children and _matches(path):
                size += node.size
    else:
        keys = report.meta.get("pickle_keys") or []
        matched = sorted({k for k in keys if _matches(k)})
    if not matched:
        return []
    sized = f"{human(size)} of " if size else ""
    return [Finding(
        rule=RULE, title=TITLE, size=size,
        message=f"{sized}optimizer state detected (keys: {', '.join(matched[:5])})",
        fix="save weights only: torch.save(model.state_dict()) or safetensors.save_model(model)",
    )]
