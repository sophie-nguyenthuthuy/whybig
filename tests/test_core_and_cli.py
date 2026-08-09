import json

from whybig.cli import main
from whybig.core import Node, culprits, human, topmost
from whybig.rules import all_rules


def test_node_add_accumulates():
    t = Node("")
    t.add("a/b/c.txt", 10)
    t.add("a/b/c.txt", 5)
    t.add("a/d.txt", 1)
    assert t.size == 16
    assert t.children["a"].size == 16
    assert t.children["a"].children["b"].size == 15


def test_topmost_does_not_double_count():
    t = Node("")
    t.add("x/__pycache__/a.pyc", 10)
    t.add("x/__pycache__/b.pyc", 20)
    hits = topmost(t, lambda p, n: n.name == "__pycache__" or n.name.endswith(".pyc"))
    assert len(hits) == 1
    assert hits[0][1].size == 30


def test_culprits_prefers_concentrated_dirs():
    t = Node("")
    for i in range(10):
        t.add(f"cache/pip/whl{i}.whl", 100)
    t.add("app/main.py", 50)
    picks = culprits(t)
    paths = [p for p, _ in picks]
    assert paths[0] == "cache/pip"  # mass spread over 10 children -> dir qualifies


def test_human():
    assert human(0) == "0 B"
    assert human(1536) == "1.5 KB"
    assert human(3 * 1024**3) == "3.0 GB"


def test_rules_registry_unique_and_complete():
    rules = all_rules()
    ids = [r.RULE for r in rules]
    assert len(ids) == len(set(ids))
    assert len(rules) >= 12
    for r in rules:
        assert r.TITLE and r.APPLIES and callable(r.check)


def test_cli_dir_json_and_html(tmp_path, capsys):
    proj = tmp_path / "proj"
    (proj / "src").mkdir(parents=True)
    (proj / "src" / "app.py").write_text("print('hi')")
    (proj / "src" / "app.js.map").write_bytes(b"{}" * 100)

    assert main([str(proj), "--json"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["kind"] == "dir"
    assert any(f["rule"] == "WB009" for f in out["findings"])

    html_out = tmp_path / "report.html"
    assert main([str(proj), "--html", str(html_out)]) == 0
    page = html_out.read_text()
    assert "why is this so big?" in page
    assert "app.js.map" in page  # embedded tree data
    assert "WB009" in page


def test_cli_bad_path(capsys):
    assert main(["/nonexistent/definitely-not-here"]) == 1
    assert "whybig:" in capsys.readouterr().err
