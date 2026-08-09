"""Rule registry. Each rule is one module with RULE, TITLE, APPLIES, check(report).

Contributor unit: add one file here = add one size heuristic.
"""
from __future__ import annotations

import importlib
import pkgutil


def all_rules():
    mods = []
    for m in pkgutil.iter_modules(__path__):
        mod = importlib.import_module(f"{__name__}.{m.name}")
        if hasattr(mod, "check") and hasattr(mod, "RULE"):
            mods.append(mod)
    return sorted(mods, key=lambda m: m.RULE)


def run_rules(report):
    findings = []
    for mod in all_rules():
        if report.kind in mod.APPLIES or "*" in mod.APPLIES:
            findings.extend(mod.check(report))
    report.findings = sorted(findings, key=lambda f: -f.size)
    return report.findings
