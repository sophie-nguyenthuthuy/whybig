"""Docker image analyzer: `docker save` tarballs and OCI layout directories.

Builds a merged filesystem tree across layers. Duplicate copies of the same
path in multiple layers are *summed* in the tree (that duplication is exactly
the waste we want visible) and recorded in meta["path_copies"] for the
layer-duplication rule.
"""
from __future__ import annotations

import json
import os
import tarfile

from ..core import Node, Report

KIND = "docker-image"


def _norm(name):
    while name.startswith("./"):
        name = name[2:]
    return name.lstrip("/")


def _scan_layer(tf, layer_idx, tree, path_copies, whiteouts):
    size = 0
    for m in tf:
        if not m.isfile():
            continue
        name = _norm(m.name)
        if not name:
            continue
        base = name.rsplit("/", 1)[-1]
        if base.startswith(".wh."):
            whiteouts.append(name)
            continue
        tree.add(name, m.size)
        path_copies.setdefault(name, []).append((layer_idx, m.size))
        size += m.size
    return size


def _open_layer_from_tar(outer, member_name):
    fobj = outer.extractfile(member_name)
    return tarfile.open(fileobj=fobj, mode="r:*")


def analyze(path):
    tree = Node("")
    path_copies = {}
    whiteouts = []
    layers = []
    cmds = []

    if os.path.isdir(path):
        layer_files, cmds = _oci_dir_layers(path)
        for i, lp in enumerate(layer_files):
            with tarfile.open(lp, "r:*") as lt:
                lsize = _scan_layer(lt, i, tree, path_copies, whiteouts)
            layers.append({"index": i, "ref": os.path.basename(lp), "size": lsize})
    else:
        with tarfile.open(path, "r:*") as outer:
            names = set(outer.getnames())
            if "manifest.json" not in names:
                raise ValueError(f"{path!r}: no manifest.json — not a `docker save` tar")
            manifest = json.load(outer.extractfile("manifest.json"))[0]
            cfg_name = manifest.get("Config")
            if cfg_name and cfg_name in names:
                cfg = json.load(outer.extractfile(cfg_name))
                cmds = [
                    h.get("created_by", "")
                    for h in cfg.get("history", [])
                    if not h.get("empty_layer")
                ]
            for i, lref in enumerate(manifest.get("Layers", [])):
                with _open_layer_from_tar(outer, lref) as lt:
                    lsize = _scan_layer(lt, i, tree, path_copies, whiteouts)
                layers.append({"index": i, "ref": lref, "size": lsize})

    for i, layer in enumerate(layers):
        layer["cmd"] = cmds[i] if i < len(cmds) else ""

    meta = {
        "layers": layers,
        "path_copies": path_copies,
        "whiteouts": whiteouts,
    }
    return Report(kind=KIND, target=str(path), total=tree.size, tree=tree, meta=meta)


def _oci_dir_layers(path):
    """OCI layout dir: index.json -> manifest blob -> layer blobs."""
    with open(os.path.join(path, "index.json")) as f:
        index = json.load(f)
    digest = index["manifests"][0]["digest"]
    mpath = os.path.join(path, "blobs", *digest.split(":"))
    with open(mpath) as f:
        manifest = json.load(f)
    cmds = []
    cfg_digest = manifest.get("config", {}).get("digest")
    if cfg_digest:
        cpath = os.path.join(path, "blobs", *cfg_digest.split(":"))
        if os.path.exists(cpath):
            with open(cpath) as f:
                cfg = json.load(f)
            cmds = [
                h.get("created_by", "")
                for h in cfg.get("history", [])
                if not h.get("empty_layer")
            ]
    layer_files = [
        os.path.join(path, "blobs", *layer["digest"].split(":"))
        for layer in manifest.get("layers", [])
    ]
    return layer_files, cmds
