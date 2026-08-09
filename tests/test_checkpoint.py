import json
import pickle
import struct
import zipfile

from whybig.analyzers import analyze
from whybig.detect import detect
from whybig.rules import run_rules


def _findings(report):
    run_rules(report)
    return {f.rule: f for f in report.findings}


def make_safetensors(path, tensors):
    """tensors: {name: (dtype, nbytes)}; writes offsets back to back."""
    header, off = {}, 0
    for name, (dtype, nbytes) in tensors.items():
        header[name] = {"dtype": dtype, "shape": [nbytes], "data_offsets": [off, off + nbytes]}
        off += nbytes
    raw = json.dumps(header).encode()
    with open(path, "wb") as f:
        f.write(struct.pack("<Q", len(raw)) + raw + b"\0" * off)


def test_safetensors_fp32_and_optimizer(tmp_path):
    p = tmp_path / "model.safetensors"
    make_safetensors(p, {
        "model.layers.0.weight": ("F32", 400),
        "model.layers.1.weight": ("F32", 400),
        "optimizer.exp_avg.0": ("F32", 400),
    })
    assert detect(str(p)) == "checkpoint"
    r = analyze("checkpoint", str(p))
    assert r.meta["format"] == "safetensors"
    assert r.meta["dtype_bytes"] == {"F32": 1200}
    f = _findings(r)
    assert f["WB007"].size == 600      # halve all F32 bytes
    assert f["WB008"].size == 400      # the exp_avg tensor


def test_safetensors_fp16_no_finding(tmp_path):
    p = tmp_path / "half.safetensors"
    make_safetensors(p, {"w": ("F16", 200)})
    f = _findings(analyze("checkpoint", str(p)))
    assert "WB007" not in f


def _gguf_str(s):
    return struct.pack("<Q", len(s)) + s.encode()


def test_gguf_offset_sizing(tmp_path):
    b = b"GGUF" + struct.pack("<IQQ", 3, 2, 0)
    b += _gguf_str("tok.weight") + struct.pack("<I", 1) + struct.pack("<Q", 8)
    b += struct.pack("<IQ", 0, 0)     # F32 @ offset 0
    b += _gguf_str("blk.0.w") + struct.pack("<I", 1) + struct.pack("<Q", 4)
    b += struct.pack("<IQ", 1, 32)    # F16 @ offset 32
    b += b"\0" * ((-len(b)) % 32)     # align data section
    b += b"\0" * 48                   # 32 bytes tensor1 + 16 bytes tensor2
    p = tmp_path / "m.gguf"
    p.write_bytes(b)
    r = analyze("checkpoint", str(p))
    assert r.meta["format"] == "gguf"
    assert r.meta["dtype_bytes"] == {"F32": 32, "F16": 16}


def test_pytorch_zip_optimizer_keys(tmp_path):
    p = tmp_path / "ckpt.pt"
    payload = pickle.dumps({"state_dict": {"w": 0}, "optimizer": {"exp_avg": 1}})
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("archive/data.pkl", payload)
        z.writestr("archive/data/0", b"\0" * 1000)
    r = analyze("checkpoint", str(p))
    assert r.meta["format"] == "pytorch-zip"
    assert "optimizer" in r.meta["pickle_keys"]
    f = _findings(r)
    assert "WB008" in f
