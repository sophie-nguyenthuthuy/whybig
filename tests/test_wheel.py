import zipfile

from whybig.analyzers import analyze
from whybig.detect import detect
from whybig.rules import run_rules


def make_wheel(path, files):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_STORED) as z:
        for name, data in files.items():
            z.writestr(name, data)


def test_wheel_analysis_and_rules(tmp_path):
    p = tmp_path / "pkg-1.0-py3-none-any.whl"
    make_wheel(p, {
        "pkg/__init__.py": b"x" * 100,
        "pkg/core.py": b"y" * 200,
        "pkg/__pycache__/core.cpython-312.pyc": b"c" * 300,
        "tests/test_core.py": b"t" * 500,
        "pkg-1.0.dist-info/METADATA": b"Name: pkg\nVersion: 1.0\n\nlong description",
    })
    assert detect(str(p)) == "wheel"
    r = analyze("wheel", str(p))
    assert r.meta["name"] == "pkg"
    assert r.meta["version"] == "1.0"
    run_rules(r)
    f = {x.rule: x for x in r.findings}
    assert f["WB003"].size == 300   # __pycache__
    assert f["WB005"].size == 500   # tests/
    assert "WB004" not in f
