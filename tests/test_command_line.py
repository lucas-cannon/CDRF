import json

import pytest

from cdrf.cli import main
from newform import ROOT, WALKER, edit

EXAMPLE = str(ROOT / "examples" / "walker5.cdrf")


@pytest.fixture
def write(tmp_path):
    def f(data):
        p = tmp_path / "f.cdrf"
        p.write_text(data if isinstance(data, str) else json.dumps(data))
        return str(p)
    return f


def test_check(write, capsys):
    assert main(["check", EXAMPLE]) == 0 and capsys.readouterr().out == ""
    assert main(["check", write(edit(WALKER, "robots|walker|nodes|l0|features|length", 9))]) == 1
    assert "/robots/walker/nodes/l0/features/length: 9 is outside" in capsys.readouterr().out
    assert main(["check", write("{")]) == 1 and "not JSON" in capsys.readouterr().out
    assert main(["check", str(ROOT / "examples" / "walker.cdrf")]) == 1 and "expected CDRF 5.0" in capsys.readouterr().out


def test_hash(write, capsys):
    assert main(["hash", EXAMPLE]) == 0 and "robot walker: matches" in capsys.readouterr().out
    assert main(["hash", write(edit(WALKER, "space|name", "other"))]) == 1 and "does not match" in capsys.readouterr().out


def test_hash_without_a_schema_the_space_names(write, capsys):
    path = write(edit(WALKER, "space|schemas|sparkle", {"version": "1.0", "optional": True}))
    assert main(["hash", path]) == 0
    first, robot = capsys.readouterr().out.splitlines()
    assert first.startswith("partial:sha256:") and first.endswith("(not the space hash: it leaves out sparkle)")
    assert robot == "robot walker: not checked"
    assert main(["inspect", path]) == 0 and "space examples/walker partial:sha256:" in capsys.readouterr().out
    assert main(["check", path]) == 0 and "/robots/walker/space/hash was not checked" in capsys.readouterr().out


def test_files(tmp_path, write, capsys):
    (tmp_path / "a.txt").write_text("a")
    path = write({"cdrf": "5.0", "space": {"name": "t", "files": {"a.txt": "sha256:" + "0" * 64}}})
    assert main(["files", path]) == 0 and "a.txt: updated" in capsys.readouterr().out
    assert main(["files", path]) == 0 and "up to date" in capsys.readouterr().out
    assert main(["check", path]) == 0


def test_inspect(capsys):
    assert main(["inspect", EXAMPLE]) == 0
    out = capsys.readouterr().out
    assert "robot walker: 6 nodes, 5 edges, 0 hyperedges" in out and "nodes l1: Knee (length=0.04)" in out


def test_a_missing_file_is_an_error_not_a_traceback(capsys):
    assert main(["check", "nowhere.cdrf"]) == 1 and "error" in capsys.readouterr().err
