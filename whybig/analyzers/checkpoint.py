"""Model checkpoint analyzer: safetensors, GGUF, and PyTorch zip checkpoints.

No tensor data is loaded and no pickle is ever executed — safetensors/GGUF are
parsed from their headers, and PyTorch pickles are scanned opcode-by-opcode
with pickletools.genops to harvest key strings only.
"""
from __future__ import annotations

import json
import os
import pickletools
import struct
import zipfile

from ..core import Node, Report

KIND = "checkpoint"

# ggml tensor type id -> display name (common subset; unknown ids show as T<n>)
GGML_TYPES = {
    0: "F32", 1: "F16", 2: "Q4_0", 3: "Q4_1", 6: "Q5_0", 7: "Q5_1",
    8: "Q8_0", 9: "Q8_1", 10: "Q2_K", 11: "Q3_K", 12: "Q4_K", 13: "Q5_K",
    14: "Q6_K", 15: "Q8_K", 16: "IQ2_XXS", 17: "IQ2_XS", 18: "IQ3_XXS",
    24: "I8", 25: "I16", 26: "I32", 27: "I64", 28: "F64", 30: "BF16",
}


def analyze(path):
    low = str(path).lower()
    if low.endswith(".safetensors"):
        return _safetensors(path)
    if low.endswith(".gguf"):
        return _gguf(path)
    if zipfile.is_zipfile(path):
        return _pytorch_zip(path)
    # opaque blob — still give a one-node report
    size = os.path.getsize(path)
    tree = Node("")
    tree.add(os.path.basename(path), size)
    return Report(kind=KIND, target=str(path), total=size, tree=tree,
                  meta={"format": "unknown"})


def _tensor_tree(tensors):
    """tensors: list of (dotted_name, size, dtype) -> (tree, dtype_bytes)."""
    tree = Node("")
    dtype_bytes = {}
    for name, size, dtype in tensors:
        tree.add(name.replace(".", "/"), size)
        dtype_bytes[dtype] = dtype_bytes.get(dtype, 0) + size
    return tree, dtype_bytes


def _safetensors(path):
    with open(path, "rb") as f:
        (hlen,) = struct.unpack("<Q", f.read(8))
        header = json.loads(f.read(hlen))
    tensors = []
    for name, info in header.items():
        if name == "__metadata__":
            continue
        a, b = info["data_offsets"]
        tensors.append((name, b - a, info["dtype"]))
    tree, dtype_bytes = _tensor_tree(tensors)
    meta = {
        "format": "safetensors",
        "dtype_bytes": dtype_bytes,
        "tensor_names": [t[0] for t in tensors],
        "header_bytes": 8 + hlen,
    }
    return Report(kind=KIND, target=str(path), total=os.path.getsize(path),
                  tree=tree, meta=meta)


def _read_str(f):
    (n,) = struct.unpack("<Q", f.read(8))
    return f.read(n).decode("utf-8", "replace")


def _skip_kv_value(f, vtype):
    scalar = {0: 1, 1: 1, 2: 2, 3: 2, 4: 4, 5: 4, 6: 4, 7: 1, 10: 8, 11: 8, 12: 8}
    if vtype in scalar:
        f.read(scalar[vtype])
        return None
    if vtype == 8:
        return _read_str(f)
    if vtype == 9:
        (etype,) = struct.unpack("<I", f.read(4))
        (count,) = struct.unpack("<Q", f.read(8))
        for _ in range(count):
            _skip_kv_value(f, etype)
        return None
    raise ValueError(f"unknown GGUF kv type {vtype}")


def _gguf(path):
    fsize = os.path.getsize(path)
    with open(path, "rb") as f:
        if f.read(4) != b"GGUF":
            raise ValueError(f"{path!r}: bad GGUF magic")
        version, n_tensors, n_kv = struct.unpack("<IQQ", f.read(20))
        alignment = 32
        for _ in range(n_kv):
            key = _read_str(f)
            (vtype,) = struct.unpack("<I", f.read(4))
            if key == "general.alignment" and vtype in (4, 5):
                (alignment,) = struct.unpack("<I", f.read(4))
            else:
                _skip_kv_value(f, vtype)
        infos = []
        for _ in range(n_tensors):
            name = _read_str(f)
            (n_dims,) = struct.unpack("<I", f.read(4))
            f.read(8 * n_dims)  # dims
            ttype, offset = struct.unpack("<IQ", f.read(12))
            infos.append((name, ttype, offset))
        header_end = f.tell()
    data_start = (header_end + alignment - 1) // alignment * alignment
    data_len = fsize - data_start
    # tensor size = gap to the next offset (offsets are within the data section)
    infos.sort(key=lambda t: t[2])
    tensors = []
    for i, (name, ttype, offset) in enumerate(infos):
        end = infos[i + 1][2] if i + 1 < len(infos) else data_len
        dtype = GGML_TYPES.get(ttype, f"T{ttype}")
        tensors.append((name, max(end - offset, 0), dtype))
    tree, dtype_bytes = _tensor_tree(tensors)
    meta = {
        "format": "gguf",
        "gguf_version": version,
        "dtype_bytes": dtype_bytes,
        "tensor_names": [t[0] for t in tensors],
        "header_bytes": header_end,
    }
    return Report(kind=KIND, target=str(path), total=fsize, tree=tree, meta=meta)


def _pickle_strings(data, cap=5000):
    keys = []
    try:
        for op, arg, _pos in pickletools.genops(data):
            if isinstance(arg, str) and 0 < len(arg) < 200:
                keys.append(arg)
                if len(keys) >= cap:
                    break
    except Exception:
        pass  # truncated/exotic pickles: keep what we got
    return keys


def _pytorch_zip(path):
    tree = Node("")
    keys = []
    with zipfile.ZipFile(path) as z:
        for info in z.infolist():
            if info.is_dir():
                continue
            tree.add(info.filename, info.compress_size)
            if info.filename.endswith(".pkl"):
                keys.extend(_pickle_strings(z.read(info)))
    meta = {"format": "pytorch-zip", "pickle_keys": keys}
    return Report(kind=KIND, target=str(path), total=os.path.getsize(path),
                  tree=tree, meta=meta)
