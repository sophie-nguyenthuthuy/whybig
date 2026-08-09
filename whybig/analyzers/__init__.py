"""Analyzer registry: one module per artifact type, each exposing KIND + analyze(path)."""
from __future__ import annotations

from . import checkpoint, dirtree, docker_image, gitrepo, jsbundle, wheel

_ANALYZERS = {m.KIND: m for m in (checkpoint, dirtree, docker_image, gitrepo, jsbundle, wheel)}
# dirtree also handles generic archives
_ANALYZERS["archive"] = dirtree
_ANALYZERS["dir"] = dirtree


def analyze(kind, path):
    if kind not in _ANALYZERS:
        raise ValueError(f"no analyzer for kind {kind!r}")
    return _ANALYZERS[kind].analyze(path)


def kinds():
    return sorted(_ANALYZERS)
