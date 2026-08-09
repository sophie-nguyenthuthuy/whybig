"""Core data model: size tree, findings, report."""
from __future__ import annotations

import dataclasses


class Node:
    """A node in the size tree. Sizes are cumulative (dir size = sum of children)."""

    __slots__ = ("name", "size", "children", "meta")

    def __init__(self, name, size=0):
        self.name = name
        self.size = size
        self.children = {}
        self.meta = {}

    def child(self, name):
        if name not in self.children:
            self.children[name] = Node(name)
        return self.children[name]

    def add(self, path, size):
        """Add `size` bytes at slash-separated `path`, creating intermediate dirs.

        Repeated adds to the same path accumulate (used for duplicate copies
        across Docker layers). Returns the leaf node.
        """
        parts = [p for p in path.replace("\\", "/").split("/") if p and p != "."]
        node = self
        node.size += size
        for part in parts:
            node = node.child(part)
            node.size += size
        return node

    def iter(self, path=""):
        """Yield (path, node) for every descendant (root excluded)."""
        for name, child in self.children.items():
            p = f"{path}/{name}" if path else name
            yield p, child
            yield from child.iter(p)

    def to_dict(self, max_depth=6, max_children=40):
        d = {"name": self.name or "/", "size": self.size}
        if self.children and max_depth > 0:
            kids = sorted(self.children.values(), key=lambda n: -n.size)
            shown = kids[:max_children]
            d["children"] = [k.to_dict(max_depth - 1, max_children) for k in shown]
            rest = kids[max_children:]
            if rest:
                d["children"].append(
                    {"name": f"(+{len(rest)} more)", "size": sum(k.size for k in rest)}
                )
        return d


@dataclasses.dataclass
class Finding:
    rule: str      # e.g. "WB001"
    title: str     # short label
    size: int      # estimated reclaimable bytes
    message: str   # what was found, with numbers
    fix: str       # concrete remediation
    paths: list = dataclasses.field(default_factory=list)


@dataclasses.dataclass
class Report:
    kind: str      # docker-image | wheel | checkpoint | js-bundle | git-repo | dir | archive
    target: str
    total: int
    tree: Node
    meta: dict = dataclasses.field(default_factory=dict)
    findings: list = dataclasses.field(default_factory=list)


def human(n):
    n = float(n)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return f"{n:.1f} {unit}" if unit != "B" else f"{int(n)} B"
        n /= 1024
    return f"{n:.1f} TB"


def topmost(tree, pred):
    """Top-most nodes matching pred(path, node); does not descend into matches.

    Avoids double counting nested matches (e.g. a __pycache__ dir and its .pyc
    children).
    """
    out = []

    def rec(path, node):
        for name, child in node.children.items():
            p = f"{path}/{name}" if path else name
            if pred(p, child):
                out.append((p, child))
            else:
                rec(p, child)

    rec("", tree)
    return out


def culprits(tree, limit=15, min_frac=0.01):
    """Nodes that concentrate mass: big enough, and no single child dominates."""
    total = max(tree.size, 1)
    picks = []
    for path, node in tree.iter():
        if node.size < max(total * min_frac, 1):
            continue
        biggest_child = max((c.size for c in node.children.values()), default=0)
        if biggest_child < 0.8 * node.size:
            picks.append((path, node))
    picks.sort(key=lambda pn: -pn[1].size)
    return picks[:limit]
