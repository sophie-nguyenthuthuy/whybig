"""Checkpoint dominated by float32 tensors — halving precision halves the file."""
from __future__ import annotations

from ..core import Finding, human

RULE = "WB007"
TITLE = "float32 weights"
APPLIES = {"checkpoint"}


def check(report):
    dtype_bytes = report.meta.get("dtype_bytes")
    if not dtype_bytes:
        return []
    total = sum(dtype_bytes.values())
    f32 = dtype_bytes.get("F32", 0)
    if total == 0 or f32 < 0.5 * total:
        return []
    savings = f32 // 2
    return [Finding(
        rule=RULE, title=TITLE, size=savings,
        message=f"{human(f32)} of {human(total)} tensor bytes are F32 "
                f"({100 * f32 // total}%)",
        fix="save in bf16/fp16 for inference (model.half()), or quantize (Q8_0/Q4_K for GGUF)",
    )]
