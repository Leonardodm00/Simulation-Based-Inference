"""Block 2 of specs/CODES.md, tested from the specification."""
import os
import re

import pytest
import register_helpers as h
import register_adopt as ra
import register_check as rc

MODULE = (("MODULE",), "the module's own statements (imports, constants, what runs at import)", ("<module>",))
SOURCE = '''import os
if os:
    def hidden(): pass
@d
def f(): pass
class Plain:
    a = 1
class K(Plain):
    b = 2
    if b:
        def inside(self): pass
    class Inner:
        def deep(self): pass
    @property
    def x_1(self): pass
    @x_1.setter
    def x_1(self, v): pass
async def f(): pass
class K:
    def n(self): pass
f = 3
'''
UNITS = [
    MODULE, (("F",), "the function `f`", ("f",)), (("PLAIN",), "the class `Plain`", ("Plain",)),
    (("K", "CLASS"), "the class `K`: its own statements", ("K.<class>",)),
    (("K", "INNER"), "the class `K.Inner`", ("K.Inner",)), (("K", "X1"), "the method `K.x_1`", ("K.x_1",)),
    (("K", "X1"), "the method `K.x_1` (definition 2 of that name)", ("K.x_1#2",)),
    (("F",), "the function `f` (definition 2 of that name)", ("f#2",)),
    (("K",), "the class `K` (definition 2 of that name)", ("K#2",))]


def test_units_known_answer():
    assert ra.units_of_source(SOURCE) == UNITS
    assert ra.units_of_source("") == [MODULE] == ra.units_of_source('"""only a docstring"""\n')
    with pytest.raises(SyntaxError):
        ra.units_of_source("def f(:\n")


def test_units_cover_every_line_once():
    """The units of a file are a partition of its lines."""
    own = h.Own(SOURCE)
    numbers = sorted(i for _, _, symbols in ra.units_of_source(SOURCE) for i in own.lines_of(symbols[0]))
    assert numbers == list(range(1, len(own.lines) + 1))


@pytest.mark.parametrize("name,expected", [("_is_int", "ISINT"), ("__init__", "INIT"), ("sha256", "SHA256"), ("_", "X"),
                                           ("fun(dep.)", "FUNDEP"), ("\u03b1", "X"), ("h\u00e9", "H")])
def test_part(name, expected):
    assert ra.part(name) == expected


def test_module_parts():
    assert ra.module_parts("sbitool/a_b/c.d.py", "sbitool") == ("AB", "CD")
    assert ra.module_parts("x (old).py", "") == ("XOLD",)
    assert ra.module_parts("hpc/dsn/_.py", "hpc") == ("DSN", "X")


def test_codes_suffixes_and_calls(tmp_path):
    h.write(tmp_path, {"p/m.py": "def _f(): pass\ndef f(): pass\ndef f2(): pass\ndef F_(): pass\nclass C:\n"
                                 "    def class_(self): pass\n", "p/q/m.py": "", "p/q_/m.py": "", "p/bad.py": "x = (\n",
                       "p/raw.py": b"a = 1\nb = '\xe9'\n", "p/test_m.py": "def t(): pass\n", "p/tests/k.py": ""})
    calls = []

    def fake(path, symbols):
        calls.append((path, symbols))
        return "%016x" % len(calls)
    got = ra.adopt_area(str(tmp_path), "XA", ("p/**/*.py",), fake)
    # _f -> F; f -> F2; f2 -> F2 is given, so F22; F_ -> F, F2 given, so F3
    assert [(row[0], row[2], row[3][0]) for row in got["rows"]] == [
        ("XA-M-MODULE-01", "p/m.py", "<module>"), ("XA-M-F-01", "p/m.py", "_f"), ("XA-M-F2-01", "p/m.py", "f"),
        ("XA-M-F22-01", "p/m.py", "f2"), ("XA-M-F3-01", "p/m.py", "F_"), ("XA-M-C-CLASS-01", "p/m.py", "C.<class>"),
        ("XA-M-C-CLASS2-01", "p/m.py", "C.class_"), ("XA-Q-M-MODULE-01", "p/q/m.py", "<module>"),
        ("XA-Q-M-MODULE2-01", "p/q_/m.py", "<module>")]
    assert calls == [(os.path.join(str(tmp_path), row[2]), row[3]) for row in got["rows"]]
    assert [row[4] for row in got["rows"]] == ["%016x" % (i + 1) for i in range(len(calls))]
    assert [name for name, _ in got["unparsed"]] == ["p/bad.py", "p/raw.py"]
    assert got["unparsed"][0][1].startswith("cannot be parsed: ") and got["unparsed"][0][1].endswith("(line 1)")
    assert "not UTF-8 text" in got["unparsed"][1][1] and "line 2" in got["unparsed"][1][1]


def test_base_of_the_first_pattern_that_matches(tmp_path):
    h.write(tmp_path, {"p/q/m.py": "", "p/k.py": ""})
    got = ra.adopt_area(str(tmp_path), "XA", ("p/q/*.py", "p/**/*.py"), lambda *a: "0")
    assert [row[0] for row in got["rows"]] == ["XA-K-MODULE-01", "XA-M-MODULE-01"]


@pytest.mark.parametrize("name", ["a|b.py", "a`b.py", "a\nb.py"])
def test_names_a_table_cannot_hold(tmp_path, name):
    h.write(tmp_path, {"p/" + name: ""})
    with pytest.raises(ValueError):
        ra.adopt_area(str(tmp_path), "XA", ("p/*.py",), lambda *a: "0")
    os.rename(str(tmp_path / "p" / name), str(tmp_path / "p" / ("test_" + name)))
    assert ra.adopt_area(str(tmp_path), "XA", ("p/*.py",), lambda *a: "0") == {"rows": [], "unparsed": []}


def test_table_text_read_back(tmp_path):
    rows = [("XA-F-01", "the function `f`", "p/a (b)  c.py", ("f",), "0" * 16),
            ("XA-K-01", "the class `K`", "p/d.py", ("K#2",), "1" * 16)]
    text = ra.table_text("XA", "all | of it", "D0, commit c, decision d", "D0, c", "B", {
        "rows": rows, "unparsed": [("p/x.py", "cannot be | parsed")]})
    h.write(tmp_path, {"T.md": text})
    codes, listed = h.own_table(str(tmp_path / "T.md"))
    assert codes == {row[0]: (row[2], list(row[3]), row[4]) for row in rows} and listed == [("p/x.py", "*")]
    got = rc.read_register(str(tmp_path / "T.md"))
    assert {c: r["where"] + (r["fingerprint"],) for c, r in got["in_force"].items()} == {r[0]: r[2:] for r in rows}
    assert got["adopted"] == "D0, commit c, decision d" and got["unreadable"] == [] and got["history"] == {}
    assert [(a, b) for a, b, _ in got["unregistered"]] == [("p/x.py", "*")]
    assert [line[:4] for line in text.split("\n") if line.startswith("## ")] == ["## 1", "## 2", "## 3", "## 4", "## 5"]
    assert text.index("\nAdopted: ") < text.index("\n## 1") and text.count("| not yet stated |") == 2


INDEX = ("## Areas\n\n| Area | c | s | t | m |\n|---|---|---|---|---|\n| XA | a | `p/*.py` | `r/A.md` | later |\n"
         "| XB | b | `q/*.py` | `r/B.md` | later |\n| XC | b | `q/*.py` | `r/B.md` | later |\n")
ARGS = ["--register", "R.md", "--date", "D0", "--commit", "c", "--decision", "d", "--block", "B"]


def snapshot(root):
    return {os.path.join(at, n): open(os.path.join(at, n), "rb").read() for at, _, names in os.walk(root) for n in names}


def test_main(tmp_path, capsys):
    root = h.write(tmp_path, {"R.md": INDEX, "p/a.py": SOURCE, "q/b.py": "x = 1\n"})
    args, start = ["--root", root] + ARGS, snapshot(root)
    for bad in (["--area", "XA", "QQ"], ["--area", "XA", "XB", "XC"], ["--all"]):
        assert ra.main(args + bad) == 2 and snapshot(root) == start
    assert ra.main(args + ["--area", "XA"]) == 0
    after = snapshot(root)
    assert {k: after[k] for k in start} == start and set(after) - set(start) == {os.path.join(root, "r/A.md")}
    assert ra.main(args + ["--area", "XB", "XA"]) == 2 and snapshot(root) == after
    h.write(root, {"R.md": INDEX[:INDEX.index("| XC")]})
    assert ra.main(args + ["--all"]) == 0 and os.path.exists(os.path.join(root, "r/B.md"))
    assert snapshot(root)[os.path.join(root, "r/A.md")] == after[os.path.join(root, "r/A.md")]
    assert rc.check(root, "R.md") == []                          # the boundary of Blocks 2 and 1
    assert re.search(r"^Adopted: D0, commit c, decision d$", open(os.path.join(root, "r/B.md")).read(), re.M)
    for missing in ("--date", "--commit", "--decision", "--block"):
        i = args.index(missing)
        with pytest.raises(SystemExit):
            ra.main(args[:i] + args[i + 2:] + ["--all"])


def test_nothing_written_when_an_area_fails(tmp_path):
    root = h.write(tmp_path, {"R.md": INDEX[:INDEX.index("| XC")], "p/a.py": "", "q/a|b.py": ""})
    start = snapshot(root)
    with pytest.raises(ValueError):
        ra.main(["--root", root] + ARGS + ["--all"])
    assert snapshot(root) == start


# ---- amendments 3 and 4 of specs/CODES.md (REG-ADOPT-02)

def test_byte_order_mark(tmp_path):
    import register_check
    h.write(tmp_path, {"p/m.py": SOURCE, "q/m.py": b"\xef\xbb\xbf" + SOURCE.encode(), "q/bad.py": b"\xef\xbb\xbfx = 1\ny = '\xe9'\n"})
    plain, marked = (ra.adopt_area(str(tmp_path), "XA", (p,), register_check.fingerprint) for p in ("p/*.py", "q/*.py"))
    assert [r[:2] + r[3:] for r in plain["rows"]] == [r[:2] + r[3:] for r in marked["rows"]] and len(plain["rows"]) == len(UNITS)
    assert [f for f, _ in marked["unparsed"]] == ["q/bad.py"] and "line 2" in marked["unparsed"][0][1]
    own = h.Own(SOURCE)
    assert [r[4] for r in marked["rows"]] == [own.fingerprint(list(s)) for _, _, s in UNITS]


def test_hidden_files_have_codes(tmp_path):
    h.write(tmp_path, {"p/.h.py": "", "p/h.py": "", "p/.d/h.py": "", "p/__pycache__/h.py": ""})
    got = ra.adopt_area(str(tmp_path), "XA", ("p/**/*.py",), lambda *a: "0")
    assert sorted((r[0], r[2]) for r in got["rows"]) == [
        ("XA-D-H-MODULE-01", "p/.d/h.py"), ("XA-H-MODULE-01", "p/.h.py"), ("XA-H-MODULE2-01", "p/h.py")]


def test_an_area_without_a_file(tmp_path, capsys):
    """The triage of F8: the generator writes an empty table and says 0 codes; the check then names the pattern."""
    root = h.write(tmp_path, {"R.md": INDEX[:INDEX.index("| XB")], "q/b.py": ""})
    assert ra.main(["--root", root] + ARGS + ["--all"]) == 0 and "0 codes" in capsys.readouterr().out
    got = rc.check(root, "R.md")
    assert len(got) == 1 and "p/*.py" in got[0]


# ---- amendment 7 of specs/CODES.md (REG-ADOPT-03)

TWO = INDEX[:INDEX.index("| XC")]


@pytest.mark.parametrize("areas", [["--all"], ["--area", "XA", "XB"], ["--area", "XB", "XA"]])
def test_a_link_that_leads_nowhere(tmp_path, capsys, areas):
    root = h.write(tmp_path, {"R.md": TWO, "p/a.py": SOURCE, "q/b.py": "x = 1\n"})
    os.symlink("nowhere", os.path.join(root, "q", ".#b.py"))
    with pytest.raises(OSError):
        ra.adopt_area(root, "XB", ("q/*.py",), rc.fingerprint)
    assert ra.main(["--root", root] + ARGS + areas) == 2
    said = capsys.readouterr()
    assert ".#b.py" in said.err and "Traceback" not in said.err and sorted(os.listdir(root)) == ["R.md", "p", "q"]
    assert ra.main(["--root", root] + ARGS + ["--area", "XA"]) == 0                # an area that can be read is written
    os.rename(os.path.join(root, "q", ".#b.py"), os.path.join(root, "q", "test_b.py"))
    assert ra.main(["--root", root] + ARGS + ["--area", "XB"]) == 0                # a test file is not read


def as_nobody(function):
    """The value of function() run in a child without the superuser's rights (the superuser reads everything)."""
    if os.getuid() != 0:
        return function()
    child = os.fork()
    if child == 0:
        code = 99
        try:
            os.setgroups([])
            os.setgid(65534)
            os.setuid(65534)
            code = function()
        finally:
            os._exit(code)
    return os.waitstatus_to_exitcode(os.waitpid(child, 0)[1])


@pytest.fixture
def open_tree():
    """A tree of its own that every user can enter and write to (tmp_path is closed to others)."""
    import shutil
    import tempfile
    root = tempfile.mkdtemp()
    h.write(root, {"R.md": TWO.replace("p/*.py", "p/**/*.py"), "p/a.py": "x = 1\n", "p/sub/c.py": "def g():\n    return 1\n",
                   "q/b.py": "x = 1\n"})
    os.chmod(root, 0o777)
    yield root
    os.chmod(os.path.join(root, "p", "sub"), 0o755)
    shutil.rmtree(root)


def test_a_file_without_permission(open_tree):
    os.chmod(os.path.join(open_tree, "p", "sub", "c.py"), 0)
    assert as_nobody(lambda: ra.main(["--root", open_tree] + ARGS + ["--all"])) == 2 and not os.path.exists(open_tree + "/r")


@pytest.mark.parametrize("mode", [0o000, 0o444])
def test_a_folder_without_permission(open_tree, mode):
    """(REG-ADOPT-03): "the generator writes a table only from a tree it can read whole"."""
    os.chmod(os.path.join(open_tree, "p", "sub"), mode)
    got = as_nobody(lambda: ra.main(["--root", open_tree] + ARGS + ["--all"]))
    assert got == 2 and not os.path.exists(open_tree + "/r")


@pytest.mark.parametrize("before,mark", [(b"x = 1\n" * 40000, b""), (b"x = 1\r\n" * 40000, b"\xef\xbb\xbf"), (b"", b"")])
def test_the_line_of_a_byte_that_is_not_utf8(tmp_path, before, mark):
    h.write(tmp_path, {"p/a.py": mark + before + b"y = '\xe9'\n" + b"z = 1\n" * 3000})
    (name, reason), = ra.adopt_area(str(tmp_path), "XA", ("p/*.py",), rc.fingerprint)["unparsed"]
    assert name == "p/a.py" and reason == "cannot be parsed: not UTF-8 text (line %d)" % (before.count(b"\n") + 1)


def test_a_truncated_mark_is_listed_whole(tmp_path):
    root = h.write(tmp_path, {"R.md": TWO, "p/a.py": b"\xef", "p/b.py": b"\xef\xbb", "q/b.py": ""})
    got = ra.adopt_area(root, "XA", ("p/*.py",), rc.fingerprint)
    assert got == {"rows": [], "unparsed": [(n, "cannot be parsed: not UTF-8 text (line 1)") for n in ("p/a.py", "p/b.py")]}
    assert ra.main(["--root", root] + ARGS + ["--all"]) == 0 and rc.check(root, "R.md") == []


def test_a_pattern_written_with_a_dot_gives_the_same_table(tmp_path):
    texts = []
    for pattern in ("p/**/*.py", "./p//**/*.py", "p/./**/*.py"):
        root = h.write(tmp_path / str(len(texts)), {"R.md": TWO.replace("p/*.py", pattern), "p/a.py": SOURCE, "p/s/a.py": SOURCE,
                                                   "q/b.py": ""})
        assert ra.main(["--root", root] + ARGS + ["--all"]) == 0 and rc.check(root, "R.md") == []
        texts.append(open(os.path.join(root, "r", "A.md"), "rb").read())
    assert texts[0] == texts[1] == texts[2] and texts[0].count(b"| XA-") == 2 * len(UNITS)
