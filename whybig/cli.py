"""whybig CLI: point it at an artifact, learn why it's big."""
from __future__ import annotations

import argparse
import dataclasses
import json
import sys

from . import __version__
from .analyzers import analyze, kinds
from .core import human
from .detect import detect
from .report import render_terminal
from .rules import run_rules
from .treemap import render_html


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="whybig",
        description="Why is this so big? Size treemap + ranked culprits and fixes "
                    "for Docker images, wheels, model checkpoints, JS bundles, and git repos.",
    )
    ap.add_argument("path", help="artifact to analyze (file or directory)")
    ap.add_argument("--kind", choices=kinds(), help="override auto-detection")
    ap.add_argument("--html", metavar="OUT", help="write a self-contained treemap HTML report")
    ap.add_argument("--json", action="store_true", help="emit the full report as JSON")
    ap.add_argument("--top", type=int, default=15, help="culprits to list (default 15)")
    ap.add_argument("--version", action="version", version=f"whybig {__version__}")
    args = ap.parse_args(argv)

    try:
        kind = args.kind or detect(args.path)
        report = analyze(kind, args.path)
    except (OSError, ValueError) as e:
        print(f"whybig: {e}", file=sys.stderr)
        return 1
    run_rules(report)

    if args.json:
        out = {
            "kind": report.kind,
            "target": report.target,
            "total": report.total,
            "tree": report.tree.to_dict(),
            "findings": [dataclasses.asdict(f) for f in report.findings],
        }
        print(json.dumps(out, indent=2, default=list))
        return 0

    print(render_terminal(report, top=args.top))
    if args.html:
        with open(args.html, "w", encoding="utf-8") as f:
            f.write(render_html(report))
        print(f"\ntreemap: {args.html} ({human(report.total)} mapped)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
