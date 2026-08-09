"""Auto-detect what kind of artifact a path is."""
from __future__ import annotations

import os
import tarfile
import zipfile

KINDS = ("docker-image", "wheel", "checkpoint", "js-bundle", "git-repo", "dir", "archive")

_CHECKPOINT_EXTS = (".safetensors", ".gguf", ".pt", ".pth", ".ckpt")
_JS_EXTS = (".js", ".mjs", ".cjs")
_TAR_EXTS = (".tar", ".tgz", ".tar.gz")


def detect(path):
    if os.path.isdir(path):
        if os.path.exists(os.path.join(path, "oci-layout")) or (
            os.path.exists(os.path.join(path, "index.json"))
            and os.path.isdir(os.path.join(path, "blobs"))
        ):
            return "docker-image"
        if os.path.exists(os.path.join(path, ".git")):
            return "git-repo"
        return "dir"

    low = path.lower()
    if low.endswith(".whl"):
        return "wheel"
    if low.endswith(_CHECKPOINT_EXTS):
        return "checkpoint"
    if low.endswith(_JS_EXTS):
        return "js-bundle"
    if low.endswith(_TAR_EXTS):
        try:
            with tarfile.open(path, "r:*") as t:
                names = set(t.getnames())
            if "manifest.json" in names or "oci-layout" in names:
                return "docker-image"
        except tarfile.TarError:
            pass
        return "archive"
    if low.endswith(".zip"):
        return "archive"
    if zipfile.is_zipfile(path):
        # bare pytorch zips sometimes ship without an extension
        return "checkpoint"
    raise ValueError(
        f"cannot detect artifact type of {path!r}; pass --kind explicitly"
    )
