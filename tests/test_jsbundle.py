import json

from whybig.analyzers import analyze
from whybig.detect import detect

_CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"


def vlq(*nums):
    out = ""
    for n in nums:
        v = (n << 1) if n >= 0 else ((-n << 1) | 1)
        while True:
            d = v & 31
            v >>= 5
            if v:
                d |= 32
            out += _CHARS[d]
            if not v:
                break
    return out


def test_sourcemap_attribution(tmp_path):
    line = "var a=1;var b=2;"  # 16 bytes: a.js owns [0,8), b.js owns [8,16)
    bundle = tmp_path / "bundle.js"
    bundle.write_text(line + "\n")
    seg1 = vlq(0, 0, 0, 0)          # gencol 0 -> source 0
    seg2 = vlq(8, 1, 0, 0)          # gencol +8 -> source +1
    (tmp_path / "bundle.js.map").write_text(json.dumps({
        "version": 3,
        "sources": ["webpack://myapp/src/a.js", "src/b.js"],
        "mappings": f"{seg1},{seg2}",
    }))
    assert detect(str(bundle)) == "js-bundle"
    r = analyze("js-bundle", str(bundle))
    assert r.meta["has_map"] is True
    sizes = {p: n.size for p, n in r.tree.iter() if not n.children}
    assert sizes["src/a.js"] == 8
    assert sizes["src/b.js"] == 8
    assert sizes["(unmapped)"] == 1  # the trailing newline
    assert r.total == 17


def test_no_map_single_node(tmp_path):
    bundle = tmp_path / "app.js"
    bundle.write_text("console.log(1)")
    r = analyze("js-bundle", str(bundle))
    assert r.meta["has_map"] is False
    assert r.tree.size == 14
