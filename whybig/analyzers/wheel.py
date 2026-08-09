"""Python wheel analyzer. Tree sizes use *compressed* bytes (what the wheel
actually weighs); uncompressed totals go in meta."""
from __future__ import annotations

import zipfile

from ..core import Node, Report

KIND = "wheel"


def analyze(path):
    tree = Node("")
    uncompressed = 0
    name = version = ""
    with zipfile.ZipFile(path) as z:
        for info in z.infolist():
            if info.is_dir():
                continue
            tree.add(info.filename, info.compress_size)
            uncompressed += info.file_size
        for info in z.infolist():
            if info.filename.endswith(".dist-info/METADATA"):
                for line in z.read(info).decode("utf-8", "replace").splitlines():
                    if line.startswith("Name:"):
                        name = line.split(":", 1)[1].strip()
                    elif line.startswith("Version:"):
                        version = line.split(":", 1)[1].strip()
                    elif not line.strip():
                        break
                break
    meta = {"uncompressed_total": uncompressed, "name": name, "version": version}
    return Report(kind=KIND, target=str(path), total=tree.size, tree=tree, meta=meta)
