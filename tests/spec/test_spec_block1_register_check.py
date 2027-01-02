"""Block 1 of specs/CODES.md, tested from the specification."""
import builtins
import hashlib
import os
import random
import subprocess
import sys

import pytest
import register_helpers as h
import register_check as rc

CONTRACT = "f62274bc"     # the contract commit: revision 03's file, unchanged

SOURCE = '''"""Doc of the module."""
import os   # a comment
from a import (b,
               c)

N  =  3
if N:
    M = "x # y"   # z
else:
    def hidden():
        return 1


@deco(1)
def f(a, b=N):
    """Doc of f."""
    for i in a:
        b += i

    return b


@wrap
class K(Base):
    """Doc
    of K."""
    field: int = 1

    @property
    def x(self):
        "doc"; y = 1
        return y

    other = 2

    @x.setter
    def x(self, v):
        if v:
            self.y = v


TAIL = f([1])
'''
TEXTS = {
    "<module>": 'import os\nfrom a import (b,\nc)\nN = 3\nif N:\n    M = "x # y"\nelse:\n    def hidden():\n'
                '        return 1\nTAIL = f([1])',
    "f": "@deco(1)\ndef f(a, b=N):\n    for i in a:\n        b += i\n    return b",
    "K.<class>": "@wrap\nclass K(Base):\n    field: int = 1\n    other = 2",
    "K.x": "@property\ndef x(self):\n    ; y = 1\n    return y",
    "K.x#2": "@x.setter\ndef x(self, v):\n    if v:\n        self.y = v",
    "N": "N = 3", "K.other": "other = 2"}


@pytest.fixture
def src(tmp_path):
    def make(text, name="s.py"):
        h.write(tmp_path, {name: text})
        return str(tmp_path / name)
    return make


def test_known_texts_and_hash(src):
    path = src(SOURCE)
    for symbol, text in TEXTS.items():
        assert rc.normalised(path, (symbol,)) == text
        assert rc.fingerprint(path, (symbol,)) == hashlib.sha256(text.encode()).hexdigest()[:16]
    both = TEXTS["K.x#2"] + "\n" + TEXTS["<module>"]
    assert rc.normalised(path, ("K.x#2", "<module>")) == both
    for symbol in ("<module>", "f", "K.<class>", "K.x", "K.x#2"):       # the own reference gives the same
        assert h.Own(SOURCE).text([symbol]) == TEXTS[symbol]


@pytest.mark.parametrize("old,new,changed", [
    ("N  =  3", "N = 3  # why", ()), ('"""Doc of f."""', '"""Other\n\n    doc."""', ()),
    ("\n\nTAIL", "\n\n\n\n# c\nTAIL", ()), ("return b", "return -b", ("f",)),
    ("        b += i\n\n    return b", "        b += i\n\n        return b", ("f",)), ("@deco(1)", "@deco(2)", ("f",)),
    ("import os", "import sys", ("<module>",)), ("N  =  3", "N = 4", ("<module>", "N")),
    ("        return 1", "        return 2", ("<module>",)), ("TAIL = f([1])", "TAIL = f([2])", ("<module>",)),
    ('M = "x # y"', 'M = "x # z"', ("<module>",)), ("K(Base)", "K(Other)", ("K.<class>",)),
    ("@wrap", "@wrap2", ("K.<class>",)), ("field: int = 1", "field: int = 2", ("K.<class>",)),
    ("other = 2", "other = 3", ("K.<class>", "K.other")), ("return y", "return 2", ("K.x",)),
    ("self.y = v", "self.y = -v", ("K.x#2",)), ("    other = 2\n", "    other = 2\n    g()\n", ("K.<class>",))])
def test_invariance_and_sensitivity(src, old, new, changed):
    assert SOURCE.count(old) == 1
    before = {s: rc.fingerprint(src(SOURCE), (s,)) for s in TEXTS}
    after = {s: rc.fingerprint(src(SOURCE.replace(old, new), "t.py"), (s,)) for s in TEXTS}
    assert {s for s in TEXTS if before[s] != after[s]} == set(changed)


def test_hard_layouts_against_the_own_reference(src):
    text = ('\u00e9 = "\u00e8 # no"  # \u00e0\nclass K:\n\t"""\u00e9"""; z = 1  # c\n\tdef m(self): return """a\n'
            '  # b\n"""\n\n\tasync def n(self):\n\t\ttry:\n\t\t\tpass\n\t\texcept E:\n\t\t\tq = [\n  1,  # one\n]\n'
            '\t\tfinally:\n\t\t\tif a: b\n\t\t\telif c:\n\t\t\t\td\n\t\t\telse: e = (1,\n2)\n\x0c\ndef g(): "doc"\n'
            'def h(x):\n  w = f"""{x} # {x!r}\n  k"""\n  return x \\\n     + 1')
    path, own = src(text), h.Own(text)
    for symbol in h.own_symbols(text):
        assert rc.normalised(path, (symbol,)) == own.text([symbol]), symbol


def test_errors(src):
    path = src(SOURCE)
    with pytest.raises(FileNotFoundError):
        rc.fingerprint(path + "x", ("f",))
    for symbol in ("g", "K.y", "K.x#3", "f#2", "f.<class>", "Q.<class>", "hidden", "N#2", "K.x#1"):
        with pytest.raises(KeyError) as error:
            rc.fingerprint(path, (symbol,))
        assert error.value.args[0] == symbol
    with pytest.raises(SyntaxError):
        rc.fingerprint(src("def f(:\n", "bad.py"), ("f",))


@pytest.mark.parametrize("data", [b"x = '\xe9'\n", b"x = 1\x00\n"])
def test_a_file_that_is_not_text_raises_what_the_entry_lists(src, data):
    """Sec. 4: a file that is not UTF-8 text is one that cannot be parsed; Block 1 lists SyntaxError for it."""
    with pytest.raises(SyntaxError):
        rc.fingerprint(src(data, "bytes.py"), ("x",))


# ---- check: one made-up repository, one fault at a time

CODE1 = "| Code | What | Statement | Where | Fingerprint | Since | Block |\n|---|---|---|---|---|---|---|\n"
XA_SRC = "import os\nC = 1\n\n\ndef f(x):\n    return x + C\n\n\nclass K:\n    w = 2\n\n    def m(self):\n        return 1\n"
XB_SRC = "# XB-MOD-01\nD = 1\n\n\ndef g():\n    # XB-G-02\n    return D\n"


def table(rows, history=(), retired=(), not_registered=(), adopted=None):
    out = "# t\n\n" + ("Adopted: %s\n\n" % adopted if adopted else "") + "## 1. Codes in force\n\n" + CODE1
    out += "".join("| %s | n | s | `%s`, %s | %s | d | b |\n" % (c, f, ", ".join("`%s`" % s for s in syms), fp)
                   for c, f, syms, fp in rows)
    out += "\n## 2. History\n\n| Code | Date |\n|---|---|\n" + "".join("| %s | d | c | D | w | e | r |\n" % c for c in history)
    out += "\n## 3. Rewrites\n\n| Code |\n|---|\n\n## 4. Retired\n\n| Code | x |\n|---|---|\n"
    out += "".join("| %s | d |\n" % c for c in retired) + "\n## 5. Not registered\n\n| File | Definition | Why |\n|---|---|---|\n"
    return out + "".join("| `%s` | `%s` | %s |\n" % row for row in not_registered)


class Repo:
    """XA: later and adopted; XB: required and not adopted. Clean until a test changes a part."""

    def __init__(self, root):
        self.root = str(root)
        self.files = {"a/s.py": XA_SRC, "b/t.py": XB_SRC, "a/tests/u.py": "# see XA-F-01\n"}
        self.modes, self.patterns = {"XA": "later", "XB": "required"}, {"XA": "`a/**/*.py`", "XB": "`b/*.py`"}
        self.a = dict(rows=[self.row("XA-MOD-01", "a/s.py", "<module>"), self.row("XA-F-01", "a/s.py", "f"),
                            self.row("XA-KC-01", "a/s.py", "K.<class>"), self.row("XA-KM-01", "a/s.py", "K.m")],
                      history=[], retired=[], not_registered=[], adopted="2027-01-01, commit x, decision D")
        self.b = dict(rows=[self.row("XB-MOD-01", "b/t.py", "<module>"), self.row("XB-G-02", "b/t.py", "g")],
                      history=["XB-MOD-01", "XB-G-01", "XB-G-02"], retired=[], not_registered=[])

    def row(self, code, name, *symbols):
        return (code, name, symbols, h.Own(self.files[name]).fingerprint(symbols))

    def put(self, index=None):
        text = index or "## Areas\n\n| Area | c | s | t | m |\n|---|---|---|---|---|\n" + "".join(
            "| %s | c | %s | `r/%s.md` | %s |\n" % (k, self.patterns[k], k, self.modes[k]) for k in ("XA", "XB"))
        h.write(self.root, dict(self.files, **{"R.md": text, "r/XA.md": table(**self.a), "r/XB.md": table(**self.b)}))

    def check(self):
        self.put()
        return rc.check(self.root, "R.md")


@pytest.fixture
def repo(tmp_path):
    return Repo(tmp_path)


def only(problems, *words):
    assert len(problems) == 1, problems
    for word in words:
        assert word in problems[0], problems


def test_clean(repo):
    assert repo.check() == []


def test_changed_region(repo):
    repo.files["a/s.py"] = XA_SRC.replace("x + C", "x - C")
    only(repo.check(), "XA-F-01", "a/s.py")


@pytest.mark.parametrize("old,new,code", [("import os", "import sys", "XA-MOD-01"), ("C = 1", "C = 2", "XA-MOD-01"),
                                          ("class K:", "class K(dict):", "XA-KC-01"), ("w = 2", "w = 3", "XA-KC-01"),
                                          ("return 1", "return 2", "XA-KM-01")])
def test_changed_region_names_its_code(repo, old, new, code):
    repo.files["a/s.py"] = XA_SRC.replace(old, new)
    only(repo.check(), code)


def test_markers_later(repo):
    repo.files["a/s.py"] = XA_SRC.replace("    return x", "    # XA-F-01\n    return x")
    assert repo.check() == []
    repo.files["a/s.py"] = XA_SRC.replace("    return x", "    # XA-F-01\n    # XA-F-01: again\n    return x")
    only(repo.check(), "XA-F-01", "2 markers")
    repo.files["a/s.py"] = XA_SRC.replace("import os", "import os  # XA-F-01")
    only(repo.check(), "XA-F-01", "outside its region")
    repo.files["a/s.py"] = XA_SRC.replace("import os", "import os  # XA-NO-01")
    only(repo.check(), "XA-NO-01", "not in force")


def test_markers_required(repo):
    repo.files["b/t.py"] = XB_SRC.replace("    # XB-G-02\n", "")
    only(repo.check(), "XB-G-02", "0 markers")


def test_citations(repo):
    repo.files["a/tests/u.py"] = "x = 1  # see XB-G-01\n"
    only(repo.check(), "XB-G-01", "a/tests/u.py:1")
    repo.files["a/tests/u.py"] = "x = 'XA-Q-01'\n"
    only(repo.check(), "XA-Q-01", "a/tests/u.py:1")


def test_marker_of_an_unknown_area(repo):
    repo.files["a/tests/u.py"] = "# ZZ-Q-01\n"
    only(repo.check(), "ZZ-Q-01")


def test_history_without_adoption(repo):
    repo.b["history"] = ["XB-MOD-01", "XB-G-02"]
    only(repo.check(), "XB-G")
    repo.b["history"] = ["XB-G-01", "XB-G-02"]
    only(repo.check(), "XB-MOD")


def test_history_with_adoption(repo):
    row = repo.a["rows"].pop(1)
    repo.a["rows"].append(("XA-F-03",) + row[1:])
    repo.files["a/tests/u.py"] = ""
    for history, good in ((["XA-F-02", "XA-F-03"], True), (["XA-F-01", "XA-F-02", "XA-F-03"], True), ([], False),
                          (["XA-F-03"], False), (["XA-F-03", "XA-F-02"], False), (["XA-F-02"], False)):
        repo.a["history"] = history
        got = repo.check()
        assert (got == []) if good else (len(got) == 1 and "XA-F" in got[0]), (history, got)


def test_retired(repo):
    repo.a["retired"] = ["XA-F-01"]
    only(repo.check(), "XA-F-01", "retired")
    repo.a["retired"] = ["XA-OLD-02"]
    repo.a["history"] = ["XA-OLD-02"]
    assert repo.check() == []


def test_two_revisions_in_force(repo):
    repo.a["rows"].append(("XA-F-02",) + repo.a["rows"][1][1:])
    repo.a["history"] = ["XA-F-02"]
    assert any("XA-F:" in p and "more than one revision" in p for p in repo.check())


def test_wrong_table(repo):
    repo.a["rows"].append(repo.b["rows"].pop())
    repo.b["history"] = ["XB-MOD-01"]
    repo.a["history"] = ["XB-G-01", "XB-G-02"]
    got = repo.check()       # registered with its history: nothing else. Each revision named there is a code.
    assert [p.split(":")[0] for p in got] == ["XB-G-01", "XB-G-02"] and all("r/XA.md" in p for p in got)


def test_code_of_an_area_not_in_the_index(repo):
    repo.a["rows"].append(("ZZ-F-01",) + repo.a["rows"][1][1:])
    only(repo.check(), "ZZ-F-01")


def test_missing_symbol_and_file(repo):
    repo.a["rows"].append(("XA-G-01", "a/s.py", ("gone",), "0" * 16))
    only(repo.check(), "XA-G-01", "gone")
    repo.a["rows"][-1] = ("XA-G-01", "a/no.py", ("gone",), "0" * 16)
    only(repo.check(), "XA-G-01", "a/no.py", "missing")


def test_unreadable_row_names_the_table(repo):
    repo.put()
    path = os.path.join(repo.root, "r", "XA.md")
    text = open(path).read().replace(CODE1, CODE1 + "| XA-F-1 | bad |\n")
    open(path, "w").write(text)
    only(rc.check(repo.root, "R.md"), "r/XA.md", "XA-F-1")


def test_missing_table_and_index(repo):
    repo.put()
    os.remove(os.path.join(repo.root, "r", "XA.md"))
    only(rc.check(repo.root, "R.md"), "r/XA.md")
    repo.put(index="# nothing\n")
    only(rc.check(repo.root, "R.md"), "R.md", "## Areas")
    only(rc.check(repo.root, "none.md"), "none.md")


@pytest.mark.parametrize("data", ["def f(:\n", b"x = '\xe9'\n", b"x = 1\x00\n"])
def test_file_that_cannot_be_parsed(repo, data):
    repo.files["a/bad.py"] = data
    only(repo.check(), "a/bad.py")
    repo.a["not_registered"] = [("a/bad.py", "*", "cannot be parsed")]
    assert repo.check() == []


def test_star_row(repo):
    repo.files["a/w.py"] = "def q():  # XA-F-01\n    return 1\n"
    repo.a["not_registered"] = [("a/w.py", "*", "why")]
    assert repo.check() == []                                   # a code there is a citation, never a marker
    repo.a["rows"].append(("XA-Q-01", "a/w.py", ("q",), "0" * 16))
    only(repo.check(), "XA-Q-01", "a/w.py")


def test_coverage_and_section_5(repo):
    repo.files["a/n.py"] = "if 1:\n    Z = 1\n\n\ndef q():\n    return 1\n"
    got = repo.check()
    assert len(got) == 2 and "Z" in got[0] and " q " in got[1]
    repo.a["not_registered"] = [("a/n.py", "Z", "why"), ("a/n.py", "q", "why")]
    assert repo.check() == []
    for row in (("a/s.py", "f", "why"), ("a/s.py", "none", "why"), ("a/gone.py", "f", "why")):
        repo.a["not_registered"] = repo.a["not_registered"][:2] + [row]
        only(repo.check(), row[1], row[0])
    repo.a["not_registered"] = [("a/n.py", "Z", "why"), ("a/n.py", "q", "")]
    only(repo.check(), "q", "reason")


def test_removing_a_row_gives_the_definitions_it_held(repo):
    held = {"XA-MOD-01": ["C"], "XA-F-01": ["f"], "XA-KC-01": ["K.w"], "XA-KM-01": ["K.m"]}
    rows, repo.files["a/tests/u.py"] = repo.a["rows"], ""
    for code, names in held.items():
        repo.a["rows"] = [row for row in rows if row[0] != code]
        only(repo.check(), names[0] + " (line")


def test_second_class_whole(repo):
    text = "class K:\n    a = 1\n\n    def m(self):\n        return 1\n\n\nclass K:\n    b = 1\n\n    def n(self):\n        return 2\n"
    repo.files.update({"a/s.py": text, "a/tests/u.py": ""})
    repo.a["rows"] = [repo.row("XA-A-01", "a/s.py", "<module>"), repo.row("XA-B-01", "a/s.py", "K.<class>"),
                      repo.row("XA-C-01", "a/s.py", "K.m"), repo.row("XA-D-01", "a/s.py", "K#2")]
    assert repo.check() == []
    repo.a["rows"].pop()
    got = repo.check()
    assert len(got) == 2 and "K.b (line 9)" in got[0] and "K.n (line 11)" in got[1]


def test_point_9(repo):
    repo.files["c/o.py"] = "def q():\n    return 1\n"
    repo.a["rows"].append(repo.row("XA-Q-01", "c/o.py", "q"))
    only(repo.check(), "XA-Q-01", "c/o.py")
    repo.a["rows"][-1] = repo.row("XA-Q-01", "a/tests/u.py", "<module>")
    only(repo.check(), "XA-Q-01", "a/tests/u.py")
    repo.a["rows"].pop()
    repo.b["rows"].append(repo.row("XB-Q-01", "c/o.py", "q"))
    repo.b["history"].append("XB-Q-01")
    only(repo.check(), "XB-Q-01", "0 markers")


def test_rows_in_any_order_and_repeatable(repo):
    repo.files["a/n.py"] = "Z = 1\n\n\ndef q():\n    return 1\n"
    repo.files["a/s.py"] = XA_SRC.replace("x + C", "x").replace("w = 2", "w = 9")
    repo.a["not_registered"] = [("a/n.py", "Z", "why")]
    first = repo.check()
    assert len(first) == 3 and first == rc.check(repo.root, "R.md")
    for seed in range(5):
        random.Random(seed).shuffle(repo.a["rows"])
        assert repo.check() == first


def test_openings_do_not_grow_and_nothing_is_written(repo, monkeypatch):
    real, seen = builtins.open, []

    def spy(path, mode="r", *args, **kwargs):
        seen.append((str(path), mode))
        return real(path, mode, *args, **kwargs)
    counts = []
    for n in (1, 200):
        text = "".join("def f%d():\n    return %d\n" % (i, i) for i in range(n))
        repo.files.update({"a/s.py": text, "a/tests/u.py": ""})
        own = h.Own(text)
        repo.a["rows"] = [("XA-F%d-01" % i, "a/s.py", ("f%d" % i,), own.fingerprint(["f%d" % i])) for i in range(n)]
        repo.put()
        with monkeypatch.context() as patch:
            del seen[:]
            patch.setattr(builtins, "open", spy)
            assert rc.check(repo.root, "R.md") == []
        counts.append(sum(p.endswith("s.py") for p, _ in seen))
        assert all(set(m) <= set("rbt") for _, m in seen)
    assert counts[0] == counts[1]


def test_main(repo, capsys):
    args = ["--root", repo.root, "--register", "R.md"]
    repo.put()
    assert rc.main(args) == 0
    repo.files["a/s.py"] = XA_SRC.replace("x + C", "x - C")
    repo.put()
    capsys.readouterr()
    assert rc.main(args) == 1 and "XA-F-01" in capsys.readouterr().out
    assert rc.main(args + ["--area", "XB"]) == 0 and "XA-F-01" not in capsys.readouterr().out
    assert rc.main(args + ["--area", "XA", "XB"]) == 1
    assert rc.main(args + ["--area", "QQ"]) == 2
    capsys.readouterr()
    rc.main(args + ["--print", "--area", "XB"])
    out = capsys.readouterr().out
    assert repo.b["rows"][0][3] in out and "XB-G-02" in out and "XA-" not in out
    repo.put(index="# nothing\n")
    assert rc.main(args) == 1 and rc.main(args + ["--area", "QQ"]) == 1


@pytest.fixture(scope="module")
def old(tmp_path_factory):
    """Revision 03's module, from the contract commit."""
    done = subprocess.run(["git", "-C", h.REPO, "show", CONTRACT + ":specs/register_check.py"], capture_output=True)
    if done.returncode:
        pytest.skip("the contract commit is not in this clone")
    path = tmp_path_factory.mktemp("old") / "register_check_03.py"
    path.write_bytes(done.stdout)
    sys.path.insert(0, str(path.parent))
    import register_check_03
    return register_check_03


def test_reproducing_setting_against_revision_03(repo, old):
    """Both areas required, one table, no adoption, no pseudo-symbol: 300 random registers, the same list."""
    files = {"a/s.py": "# XA-F-01\nC = 1\n\n\ndef f(x):\n    # XA-F-02\n    return x  # XB-G-02\n",
             "b/t.py": "def g():\n    # XB-G-01 y\n    return 1\n\n\nclass K:\n    z = 1\n\n    def m(self):\n"
                       "        # XB-M-01\n        return 2  # ZZ-A-01\n", "a/tests/u.py": "# XB-M-02\n# XA-C-01\n"}
    areas = {"XA": ("a",), "XB": ("b",)}           # folders, in revision 03
    rng, lengths = random.Random(1), []
    for _ in range(300):
        pool = [(c, f, (s,), h.Own(files[f]).fingerprint((s,)) if rng.random() < .7 and s in ("f", "g", "K", "K.m") else "0" * 16)
                for c, f, s in (("XA-F-01", "a/s.py", "f"), ("XA-F-02", "a/s.py", "f"), ("XB-G-01", "b/t.py", "g"),
                                ("XB-M-01", "b/t.py", "K.m"), ("XB-M-02", "b/t.py", "K"), ("XA-C-01", "a/s.py", "C"),
                                ("XB-N-01", "b/no.py", "n"), ("XB-O-01", "b/t.py", "no"))]
        codes = [p[0] for p in pool]
        text = table([p for p in pool if rng.random() < .5], [c for c in codes if rng.random() < .6],
                     [c for c in codes if rng.random() < .15],
                     [r for r in (("a/s.py", "C", "w"), ("b/t.py", "K.z", ""), ("b/t.py", "g", "w"), ("q.py", "g", "w"))
                      if rng.random() < .4])
        index = "## Areas\n\n| Area | c | s | t | m |\n|---|---|---|---|---|\n"
        h.write(repo.root, dict(files, **{"one.md": text}))
        before = old.check(repo.root, "one.md", areas)
        # the same rows, each in the table of its own area (the rows of sec. 5 in XA's)
        split = {}
        for area in areas:
            other = "XB" if area == "XA" else "XA"
            keep = [l for l in text.split("\n") if not l.startswith("| %s-" % other)
                    and not (l.startswith("| `") and area == "XB")]
            split["r/%s.md" % area] = "\n".join(keep)
            index += "| %s | c | `%s/**/*.py` | `r/%s.md` | required |\n" % (area, areas[area][0], area)
        h.write(repo.root, dict(split, **{"R.md": index}))
        after = rc.check(repo.root, "R.md")
        # compared as sorted lists with the table's path written the same way: two tables may order two areas' rows
        clean = lambda ps: sorted(p.replace("r/XA.md", "T").replace("r/XB.md", "T").replace("one.md", "T") for p in ps)
        assert clean(after) == clean(before)
        lengths.append(len(after))
    assert max(lengths) > 5 and len(set(lengths)) > 4          # the random registers are not all alike


# ---- amendments 3 to 6 of specs/CODES.md (REG-CHECK-05, points 10 to 15). Point 10 replaces the expectation of
# test_star_row above, written for the base commit: a row * of a file that parses is a problem.

BOM = b"\xef\xbb\xbf"


def test_point_10_a_repaired_file(repo):
    repo.a["not_registered"] = [("a/w.py", "*", "cannot be parsed")]
    for data in ("def q(:\n", b"x = '\xe9'\n", b"x = 1\x00\n"):
        repo.files["a/w.py"] = data
        assert repo.check() == []
    repo.files["a/w.py"] = "def q():  # XA-F-01\n    return 1\n"
    only(repo.check(), "r/XA.md", "a/w.py")                                      # q has no code: not said
    repo.files["a/w.py"] = BOM + b"def q():\n    return 1\n"
    only(repo.check(), "r/XA.md", "a/w.py")


def test_point_10_what_is_still_reported(repo):
    """Status of Block 1: a wrong citation and a code in force there are reported, an empty reason is not."""
    repo.files["a/w.py"] = "def q():  # XA-NO-01\n    return 1\n"
    repo.a["not_registered"] = [("a/w.py", "*", "")]
    repo.a["rows"].append(("XA-Q-01", "a/w.py", ("q",), "0" * 16))
    got = repo.check()
    assert len(got) == 3 and sum("XA-NO-01" in p for p in got) == 1 and sum("XA-Q-01" in p for p in got) == 1


def test_point_11_a_pattern_without_a_file(repo):
    repo.patterns["XA"] = "`a/**/*.py`, `aa/**/*.py`"
    only(repo.check(), "XA", "aa/**/*.py")
    repo.patterns["XA"] = "`a/**/*.py`, `aa/*.py`, `aa/*.py`, `ab.py`"           # once if it is written twice
    got = repo.check()
    assert len(got) == 2 and "aa/*.py" in got[0] and "ab.py" in got[1]
    repo.patterns["XA"] = "`a/**/*.py`, `aa/*.py`"
    repo.put()
    os.remove(os.path.join(repo.root, "r", "XA.md"))
    got = rc.check(repo.root, "R.md")
    assert len(got) == 2 and sum("aa/*.py" in p for p in got) == 1 and sum("r/XA.md" in p for p in got) == 1
    repo.patterns["XA"] = "`a/**/*.py`"                                           # the slip in a folder's name of F8
    repo.patterns["XB"] = "`b/*.py`, `a/tests/*.py`"                              # test files alone are files
    repo.files["a/tests/u.py"] = ""
    assert repo.check() == []


def run(repo, *how):
    return subprocess.run([sys.executable] + list(how) + ["--root", repo.root, "--register", "R.md"],
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=h.REPO)


def test_point_12_the_warnings(repo):
    text = XA_SRC + "S = '\\d'\nT = 1 is 1\n"
    repo.files["a/s.py"] = text
    repo.a["rows"][0] = repo.row("XA-MOD-01", "a/s.py", "<module>")
    script = os.path.join(h.SPECS, "register_check.py")
    for broken in (False, True):
        repo.files["a/s.py"] = text.replace("x + C", "x - C") if broken else text
        repo.put()
        plain, strict = run(repo, script), run(repo, "-W", "error", script)
        assert plain.returncode == strict.returncode == int(broken) and plain.stdout == strict.stdout
        assert plain.stderr == strict.stderr == b"" and plain.stdout.count(b"PROBLEM") == int(broken)


def test_point_13_the_byte_order_mark(repo, src):
    plain, marked = src(SOURCE), src(BOM + SOURCE.encode(), "bom.py")
    for symbol, text in TEXTS.items():
        assert rc.normalised(marked, (symbol,)) == text == rc.normalised(plain, (symbol,))
    repo.files["b/t.py"] = BOM + XB_SRC.encode()                                   # its first line is a marker
    assert repo.check() == []
    repo.files["b/t.py"] = BOM + XB_SRC.replace("return D", "return -D").encode()
    only(repo.check(), "XB-G-02")
    repo.files["b/t.py"] = BOM + XB_SRC.encode() + b"\n\ndef new():\n    return 1\n"
    only(repo.check(), "new", "b/t.py")


@pytest.mark.parametrize("data", [b"x = '\xe9'\n", b"x = 1\x00\n", b"x = 1  # \x00\n", BOM + b"x = '\xe9'\n", BOM + BOM + b"x = 1\n"])
def test_point_14_syntax_error(src, data):
    path = src(data, "b.py")
    for function in (rc.normalised, rc.fingerprint):
        with pytest.raises(SyntaxError):
            function(path, ("x",))


@pytest.mark.parametrize("name", ["register_check", "register_adopt", "register_paths"])
def test_point_15_the_ways_of_starting(tmp_path, name):
    script = os.path.join(h.SPECS, name + ".py")
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    for how, at in (([script], str(tmp_path)), (["-I", script], str(tmp_path)), (["-m", "specs." + name], h.REPO)):
        done = subprocess.run([sys.executable] + how + ["--help"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=at, env=env)
        assert done.returncode == 0 and done.stderr == b"" and (b"usage" in done.stdout) == (name != "register_paths")
    done = subprocess.run([sys.executable, "-c", "import specs.%s" % name], cwd=h.REPO, env=env, stderr=subprocess.PIPE)
    assert done.returncode == 0, done.stderr


def test_the_stated_limit_of_f1(src):
    """Entry of Block 1: `N = 1`, `def f(a=N)`, `N = 2` has the text of `N = 1`, `N = 2`, `def f(a=N)`."""
    f = "def f(a=N):\n    return a\n"
    one, two = src("N = 1\n" + f + "N = 2\n", "one.py"), src("N = 1\nN = 2\n" + f, "two.py")
    assert rc.normalised(one, ("<module>",)) == rc.normalised(two, ("<module>",)) == "N = 1\nN = 2"


def test_reproducing_setting_with_hidden_files_caches_and_links(tmp_path, old):
    """Amendment 3: the list of revision 03 whatever the tree holds, order included (one area, one table)."""
    bad = "def z():\n    return 1  # XA-NO-01\n"
    root = h.write(tmp_path / "t", {"a/s.py": "# XA-F-01\ndef f():\n    return 1\n", "a/.h.py": bad, "a/.hid/k.py": bad,
                                   "a/__pycache__/c.py": bad, "a/q/__pycache__/c.py": bad, "a/q/n.py": bad})
    h.write(tmp_path, {"out/l.py": bad})
    os.symlink(str(tmp_path / "out"), os.path.join(root, "a", "linked"))
    os.symlink(str(tmp_path / "out" / "l.py"), os.path.join(root, "a", "link.py"))
    os.symlink("nowhere", os.path.join(root, "a", "gone.py"))
    rows = [("XA-F-01", "a/s.py", ("f",), h.Own("def f():\n    return 1\n").fingerprint(["f"]))]
    h.write(root, {"T.md": table(rows, history=["XA-F-01"]), "R.md": "## Areas\n\n| Area | c | s | t | m |\n"
                   "|---|---|---|---|---|\n| XA | c | `a/**/*.py` | `T.md` | required |\n"})
    before, after = old.check(root, "T.md", {"XA": ("a",)}), rc.check(root, "R.md")
    # the marker of XA-F-01 stands outside f, as well: every kind of line is there; 4 files give two problems each
    assert after == before and len(before) >= 9 and not any("__pycache__" in p or "linked" in p for p in before)


# ---- amendment 7 of specs/CODES.md (REG-CHECK-06, points 16 and 17)

@pytest.mark.parametrize("data", [b"\xef", b"\xef\xbb"])
def test_point_16_a_truncated_mark(repo, src, data):
    path = src(data, "b.py")
    for function in (rc.normalised, rc.fingerprint):
        with pytest.raises(SyntaxError):
            function(path, ("<module>",))
    repo.files["a/w.py"] = data
    only(repo.check(), "a/w.py")
    repo.a["not_registered"] = [("a/w.py", "*", "not UTF-8 text")]
    assert repo.check() == []


@pytest.mark.parametrize("path,symbol", [("a/\x00.py", "f"), ("a/s.py\x00", "<module>"), ("a/s.py", "f#" + "9" * 5000),
                                         ("a/s.py", "K.m#" + "9" * 5000)])
def test_point_17_one_problem_for_a_damaged_row(repo, capsys, path, symbol):
    repo.a["rows"].append(("XA-Q-01", path, (symbol,), "0" * 16))
    only(repo.check(), "XA-Q-01", path)
    capsys.readouterr()
    assert rc.main(["--root", repo.root, "--register", "R.md", "--print"]) == 1
    said = capsys.readouterr()
    assert said.err == "" and said.out.count("PROBLEM") == 1 and "XA-F-01" in said.out         # the other codes are printed
    repo.files["a/s.py"] = XA_SRC.replace("x + C", "x - C")                                    # and the check goes on
    got = repo.check()
    assert len(got) == 2 and sum("XA-F-01" in p for p in got) == 1


def test_a_link_that_leads_nowhere_and_a_pipe(repo):
    repo.put()
    os.mkfifo(os.path.join(repo.root, "a", "pipe.py"))             # not a source file: reading it would never end
    assert rc.check(repo.root, "R.md") == []
    os.symlink("nowhere", os.path.join(repo.root, "a", "gone.py"))
    only(rc.check(repo.root, "R.md"), "a/gone.py")


def test_patterns_written_with_a_dot(repo):
    repo.patterns["XA"] = "`./a//**/*.py`"
    assert repo.check() == []
    repo.patterns["XA"] = "`a/**/*.py`, `a/../a/*.py`"
    only(repo.check(), "XA", "a/../a/*.py")
