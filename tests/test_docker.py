from whybig.analyzers import analyze
from whybig.detect import detect
from whybig.rules import run_rules


def _findings(report):
    run_rules(report)
    return {f.rule: f for f in report.findings}


def test_detect_docker_tar(make_docker_tar):
    p = make_docker_tar([{"app/a.txt": b"x" * 10}])
    assert detect(str(p)) == "docker-image"


def test_layer_merge_and_total(make_docker_tar):
    p = make_docker_tar([
        {"app/a.txt": b"a" * 100, "app/b.txt": b"b" * 50},
        {"etc/c.conf": b"c" * 25},
    ])
    r = analyze("docker-image", str(p))
    assert r.total == 175
    assert len(r.meta["layers"]) == 2
    assert r.meta["layers"][0]["size"] == 150
    assert r.meta["layers"][0]["cmd"] == "RUN step0"


def test_pip_cache_rule(make_docker_tar):
    p = make_docker_tar([{"root/.cache/pip/wheels/x.whl": b"w" * 1000,
                          "app/main.py": b"m" * 10}])
    r = analyze("docker-image", str(p))
    f = _findings(r)
    assert "WB001" in f
    assert f["WB001"].size == 1000


def test_apt_cache_rule(make_docker_tar):
    p = make_docker_tar([{"var/lib/apt/lists/deb.gz": b"d" * 500}])
    f = _findings(analyze("docker-image", str(p)))
    assert "WB002" in f
    assert f["WB002"].size == 500


def test_layer_dup_rule(make_docker_tar):
    p = make_docker_tar([
        {"app/model.bin": b"v1" * 300},   # 600 B, shadowed
        {"app/model.bin": b"v2" * 400},   # 800 B, survives
    ])
    r = analyze("docker-image", str(p))
    f = _findings(r)
    assert "WB006" in f
    assert f["WB006"].size == 600  # only the shadowed copy is waste


def test_whiteouts_skipped(make_docker_tar):
    p = make_docker_tar([{"app/.wh.old.txt": b"", "app/new.txt": b"n" * 5}])
    r = analyze("docker-image", str(p))
    assert r.total == 5
    assert r.meta["whiteouts"] == ["app/.wh.old.txt"]


def test_node_modules_and_git_rules(make_docker_tar):
    p = make_docker_tar([{
        "srv/node_modules/lodash/index.js": b"l" * 2000,
        "srv/.git/objects/aa/bb": b"g" * 900,
    }])
    f = _findings(analyze("docker-image", str(p)))
    assert f["WB010"].size == 2000
    assert f["WB004"].size == 900
