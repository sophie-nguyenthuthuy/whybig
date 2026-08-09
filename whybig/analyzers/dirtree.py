"""Fallback analyzers: plain directories and generic tar/zip archives."""
from __future__ import annotations

import os
import tarfile
import zipfile

from ..core import Node, Report

KIND = "dir"


def analyze(path):
    if os.path.isdir(path):
        return _dir(path)
    return _archive(path)


def _dir(path):
    tree = Node("")
    root = str(path).rstrip("/")
    for dirpath, dirnames, filenames in os.walk(root):
        rel = os.path.relpath(dirpath, root)
        for fn in filenames:
            fp = os.path.join(dirpath, fn)
            try:
                st = os.lstat(fp)
            except OSError:
                continue
            if not os.path.isfile(fp) and not os.path.islink(fp):
                continue
            relpath = fn if rel == "." else f"{rel}/{fn}"
            tree.add(relpath, st.st_size)
    return Report(kind="dir", target=str(path), total=tree.size, tree=tree)


def _archive(path):
    tree = Node("")
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as z:
            for info in z.infolist():
                if not info.is_dir():
                    tree.add(info.filename, info.compress_size)
    else:
        with tarfile.open(path, "r:*") as t:
            for m in t:
                if m.isfile():
                    tree.add(m.name, m.size)
    return Report(kind="archive", target=str(path), total=tree.size, tree=tree)
