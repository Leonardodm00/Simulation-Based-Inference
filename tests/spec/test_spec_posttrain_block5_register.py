"""Spec-derived tests of Block 5 of specs/POSTTRAIN.md (specs/register_check.py, specs/REGISTER.md).

Every tree is built or copied into a temporary folder. ASCII, LF only.
"""
import ast
import hashlib
import io
import re
import shutil
import subprocess
import sys
import tokenize
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "specs"))
import register_check as rc  # noqa: E402

SRC = '''"""Cites PT-F-01."""
import functools


@functools.lru_cache(None)
def f(x):
    """Doc of f."""
    # PT-F-01: the rule
    s = "a # b"   # why
    for i in range(3):
        x = x + 1

    return x


class C:
    def g(self,   x):
        return x * 2


def h(x):
    return x
'''
AREAS = {"PT": ("src",)}


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()[:16]


NORM_F = ('@functools.lru_cache(None)\ndef f(x):\n    s = "a # b"\n    for i in range(3):\n'
          '        x = x + 1\n    return x')


def tree(tmp, src=SRC, rows=None, history=("PT-F-01",), retired=(), listed=()):
    """Sec. 5 always lists C.g and h, the definitions of SRC in no region (REG-CHECK-03); `listed` adds rows."""
    (tmp / "src").mkdir(exist_ok=True)
    (tmp / "src" / "a.py").write_text(src)
    rows = [("PT-F-01", "`src/a.py`, `f`", sha(NORM_F))] if rows is None else rows
    text = "# R\n\n## 1. Codes in force\n\n| Code | Names | Statement | Where | Fingerprint | Since | Block |\n|---|---|---|---|---|---|---|\n"
    text += "".join("| %s | n | s \\| t | %s | %s | d | 1 |\n" % r for r in rows)
    text += "\n## 2. History\n\n| Code | Date |\n|---|---|\n" + "".join("| %s | d |\n" % h for h in history)
    text += "\n## 4. Retired codes\n\n| Code (last revision) | Retired on |\n|---|---|\n" + "".join(
        "| %s | d |\n" % r for r in retired)
    text += "\n## 5. Not registered\n\n| File | Definition | Why it has no code |\n|---|---|---|\n" + "".join(
        "| `%s` | `%s` | %s |\n" % r for r in [("src/a.py", "C.g", "r"), ("src/a.py", "h", "r")] + list(listed))
    (tmp / "R.md").write_text(text)
    return rc.check(str(tmp), "R.md", AREAS)


def test_normalised_text_by_hand(tmp_path):
    assert tree(tmp_path) == []
    p = str(tmp_path / "src" / "a.py")
    assert rc.normalised(p, ["f"]) == NORM_F
    assert rc.fingerprint(p, ["f"]) == sha(NORM_F)
    assert rc.normalised(p, ["C.g", "h"]) == "def g(self, x):\n    return x * 2\ndef h(x):\n    return x"
    with pytest.raises(KeyError):
        rc.normalised(p, ["nope"])
    with pytest.raises(FileNotFoundError):
        rc.normalised(p + "x", ["f"])


@pytest.mark.parametrize("name,kw,word", [
    ("missing marker", dict(src=SRC.replace("# PT-F-01: the rule", "# the rule")), "PT-F-01"),
    ("two markers", dict(src=SRC.replace("# why", "# PT-F-01")), "PT-F-01"),
    ("outside", dict(src=SRC.replace("# PT-F-01: the rule", "#") + "\n# PT-F-01\n"), "PT-F-01"),
    ("unregistered marker", dict(src=SRC + "\n# PT-G-01\n"), "PT-G-01"),
    ("unregistered citation", dict(src=SRC + "\nX = 'see (PT-G-01)'\n"), "PT-G-01"),
    ("old revision cited", dict(src=SRC + "\n# see PT-F-02\n"), "PT-F-02"),
    ("history gap", dict(history=("PT-F-01", "PT-F-03")), "PT-F"),
    ("no history", dict(history=()), "PT-F"),
    ("retired in force", dict(retired=("PT-F-01",)), "PT-F-01"),
    ("constant", dict(src=SRC.replace("x + 1", "x + 2")), "PT-F-01"),
    ("decorator", dict(src=SRC.replace("(None)", "(1)")), "PT-F-01"),
    ("area not scanned", dict(rows=[("PT-F-01", "`src/a.py`, `f`", sha(NORM_F)),
                                    ("PX-F-07", "`src/none.py`, `f`", "0" * 16)]), "PX-F-07"),
    ("area not scanned, retired", dict(retired=("PX-F-01",)), "PX-F-01"),
    ("string", dict(src=SRC.replace("a # b", "a # c")), "PT-F-01"),
    ("missing file", dict(rows=[("PT-F-01", "`src/b.py`, `f`", "0" * 16)]), "PT-F-01"),
    ("missing symbol", dict(rows=[("PT-F-01", "`src/a.py`, `zz`", "0" * 16)]), "PT-F-01"),
])
def test_each_failure_is_reported_with_its_code(tmp_path, name, kw, word):
    out = tree(tmp_path, **kw)
    assert out and any(word in p for p in out), (name, out)


def test_two_revisions_in_force(tmp_path):
    rows = [(c, "`src/a.py`, `f`", sha(NORM_F)) for c in ("PT-F-01", "PT-F-02")]
    assert any("more than one revision" in p for p in tree(tmp_path, rows=rows, history=("PT-F-01", "PT-F-02")))


def test_comment_docstring_blank_lines_do_not_count(tmp_path):
    s = SRC.replace("Doc of f.", "Other\n    words.").replace("# why", "").replace("x = x + 1\n", "x = x  +  1\n\n\n")
    assert tree(tmp_path, src=s) == []


def test_a_statement_moved_out_of_its_loop_is_reported(tmp_path):
    """Purpose of the block: a changed equation whose code was not raised is found by the check."""
    s = SRC.replace("        x = x + 1\n\n    return x", "        s = s\n    x = x + 1\n\n    return x")
    base = SRC.replace("        x = x + 1\n", "        s = s\n        x = x + 1\n")
    n = NORM_F.replace("x = x + 1", "s = s\n        x = x + 1")
    rows = [("PT-F-01", "`src/a.py`, `f`", sha(n))]
    assert tree(tmp_path, src=base, rows=rows) == []
    a, b = {}, {}
    exec(compile(base, "a", "exec"), a)
    exec(compile(s, "b", "exec"), b)
    assert a["f"](0) == 3 and b["f"](0) == 1  # another function
    assert tree(tmp_path, src=s, rows=rows) != []


def reference_fingerprint(path, symbols):
    """Independent of the code under test: the depth of a line is that of the statement it belongs to,
    counted on the syntax tree (the code counts the tokenizer's INDENT and DEDENT). ASCII sources."""
    src = Path(path).read_text()
    lines = src.splitlines()
    for t in tokenize.generate_tokens(io.StringIO(src).readline):
        if t.type == tokenize.COMMENT:
            lines[t.start[0] - 1] = lines[t.start[0] - 1][:t.start[1]]
    defs, depth, owner = {}, {}, {}

    def walk(body, d, prefix):
        for n in body:
            first = min([n.lineno] + [v.lineno for v in getattr(n, "decorator_list", [])])
            for i in range(first, n.end_lineno + 1):
                # a line belongs to the outermost statement that starts on it, else to the innermost that holds it
                if owner.get(i) != "start":
                    depth[i] = d
            owner[first] = owner[n.lineno] = "start"  # the decorators' line, and the definition's own
            if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
                defs.setdefault(prefix + n.name, n)
            elif isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name):
                defs.setdefault(prefix + n.targets[0].id, n)
            elif isinstance(n, ast.AnnAssign):
                defs.setdefault(prefix + n.target.id, n)
            name = prefix + getattr(n, "name", "?") + "."
            walk(getattr(n, "body", []), d + 1, name)
            for h in getattr(n, "handlers", []):
                walk(h.body, d + 1, name)
            other = getattr(n, "orelse", [])
            is_elif = len(other) == 1 and isinstance(other[0], ast.If) and isinstance(n, ast.If) \
                and lines[other[0].lineno - 1].lstrip().startswith("elif")
            walk(other, d if is_elif else d + 1, name)
            walk(getattr(n, "finalbody", []), d + 1, name)
    walk(ast.parse(src).body, 0, "")
    out = []
    for s in symbols:
        n = defs[s]
        first = min([n.lineno] + [v.lineno for v in getattr(n, "decorator_list", [])])
        text = {i: lines[i - 1] for i in range(first, n.end_lineno + 1)}
        for d in ast.walk(n):
            if isinstance(d, (ast.FunctionDef, ast.ClassDef)) and ast.get_docstring(d, clean=False) is not None:
                e = d.body[0]
                tail = text[e.end_lineno][e.end_col_offset:]
                head = text[e.lineno][:e.col_offset]
                for i in range(e.lineno, e.end_lineno + 1):
                    text[i] = ""
                text[e.lineno] = head + " " + tail if e.lineno == e.end_lineno else head
                if e.lineno != e.end_lineno:
                    text[e.end_lineno] = tail
        for i, t in text.items():
            t = re.sub(r"\s+", " ", t).strip()
            if t:
                out.append("    " * (depth[i] - depth[first]) + t)
    return sha("\n".join(out))


def test_the_real_register(tmp_path):
    reg = rc.read_register(str(ROOT / "specs" / "REGISTER.md"))
    spec = (ROOT / "specs" / "POSTTRAIN.md").read_text()
    # the codes of the blocks' entries; the revisions no longer in force, which the text still names, apart
    codes = set(re.findall(r"\b(?:PT|REG)-[A-Z-]+-\d\d\b", spec))
    codes -= {"PT-NEED-01", "PT-VERDICT-01", "REG-CHECK-01", "REG-CHECK-02", "REG-FINGERPRINT-01"}
    assert set(reg["in_force"]) == codes and len(codes) == 19 and not reg["unreadable"]
    for code, row in reg["in_force"].items():
        assert reference_fingerprint(ROOT / row["where"][0], row["where"][1]) == row["fingerprint"], code


def test_a_statement_added_in_every_registered_symbol_is_reported(tmp_path):
    for d in ("hpc/posttrain", "specs"):
        shutil.copytree(ROOT / d, tmp_path / d, ignore=shutil.ignore_patterns("test_reports", "__pycache__"))
    assert rc.check(str(tmp_path)) == []
    reg = rc.read_register(str(ROOT / "specs" / "REGISTER.md"))
    for code, row in reg["in_force"].items():
        p = tmp_path / row["where"][0]
        src = p.read_text()
        lines = src.split("\n")
        for s in row["where"][1]:
            node = next((n for n in ast.walk(ast.parse(src))
                         if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name == s.split(".")[-1]), None)
            if node is None:  # a module-level constant: another value
                mut = [re.sub(r"^%s = " % s, "%s = 0 or " % s, v) for v in lines]
                assert mut != lines
            else:
                last = node.body[-1].lineno - 1  # a statement added before the last one
                mut = lines[:last] + [" " * node.body[-1].col_offset + "_mutant = 0"] + lines[last:]
            p.write_text("\n".join(mut))
            out = rc.check(str(tmp_path))
            assert any(q.startswith(code) and "changed" in q for q in out), (code, s, out)
        p.write_text(src)
    assert rc.check(str(tmp_path)) == []


def test_command_line_exit_status(tmp_path):
    cmd = [sys.executable, str(ROOT / "specs" / "register_check.py")]
    before = (ROOT / "specs" / "REGISTER.md").read_bytes()
    r = subprocess.run(cmd + ["--print"], capture_output=True, text=True)
    assert r.returncode == 0 and len(re.findall(r"^[0-9a-f]{16}  ", r.stdout, re.M)) == 19
    assert subprocess.run(cmd + ["--root", str(tmp_path)], capture_output=True).returncode == 1
    assert before == (ROOT / "specs" / "REGISTER.md").read_bytes()


HARD = '''W = (1,
     2)
V: float = 0.5  # half


class K:
  """Doc"""
  a: int = 1

  @property
  def m(self): "one line"; return self.a  # c


def k(x,
      y=(1,
         2)):
  r\'\'\'Doc
  # not a comment\'\'\'; z = """A
   # kept   B
"""
  if x: z = 1
  elif y:
    try:
      z = [1,
  2]
    except ValueError:
      pass
    # odd comment
  else:
    for i in y:
      if i:
        continue
    z = 3
  return z
'''


def test_normalised_text_of_harder_sources_by_hand(tmp_path):
    p = tmp_path / "h.py"
    p.write_text(HARD)
    assert rc.normalised(str(p), ["W"]) == "W = (1,\n2)"
    assert rc.normalised(str(p), ["V"]) == "V: float = 0.5"
    assert rc.normalised(str(p), ["K"]) == ("class K:\n    a: int = 1\n    @property\n"
                                            "    def m(self): ; return self.a")
    assert rc.normalised(str(p), ["K.m", "K.a"]) == "@property\ndef m(self): ; return self.a\na: int = 1"
    assert rc.normalised(str(p), ["k"]) == (
        "def k(x,\ny=(1,\n2)):\n    ; z = \"\"\"A\n    # kept B\n    \"\"\"\n    if x: z = 1\n    elif y:\n"
        "        try:\n            z = [1,\n            2]\n        except ValueError:\n            pass\n"
        "    else:\n        for i in y:\n            if i:\n                continue\n        z = 3\n    return z")
    for s in ("W", "V", "K", "K.m", "k"):
        assert rc.fingerprint(str(p), [s]) == reference_fingerprint(p, [s]), s
    with pytest.raises(KeyError):
        rc.normalised(str(p), ["K.b"])


def test_consistent_reindentation_and_nesting_do_not_count(tmp_path):
    """Widths 2, 4, 8 and a tab; the function as it is, and as a method."""
    body = HARD[HARD.index("def k(x"):]
    prints = set()
    for unit in ("  ", "    ", "        ", "\t"):
        out = []
        for line in body.split("\n"):
            n = (len(line) - len(line.lstrip(" "))) // 2
            out.append(unit * n + line.lstrip(" "))
        p = tmp_path / "i.py"
        p.write_text("\n".join(out))
        prints.add(rc.fingerprint(str(p), ["k"]))
        p.write_text("class Z:\n" + "\n".join(unit + v if v else v for v in out))
        prints.add(rc.fingerprint(str(p), ["Z.k"]))
    assert len(prints) == 1


def test_changes_of_nesting_and_beside_a_docstring_count(tmp_path):
    p = tmp_path / "h.py"
    p.write_text(HARD)
    ref = {s: rc.fingerprint(str(p), [s]) for s in ("W", "V", "K", "k")}
    for s, a, b in (("k", "    z = 3", "      z = 3"), ("k", "    z = 3", "  z = 3"), ("k", "; z = ", "; w = "),
                    ("K", "return self.a", "return self.b"), ("W", "     2)", "     3)"), ("V", "0.5", "0.25"),
                    ("k", "        continue\n", "        continue\n      z = 3\n")):
        q = HARD.replace(a, b)
        assert q != HARD
        p.write_text(q)
        assert rc.fingerprint(str(p), [s]) != ref[s], (s, a, b)


@pytest.mark.parametrize("path,old,new,code", [
    ("toy_net.py", "\n            opt.step()\n", "\n        opt.step()\n", "PT-TOY-FIT-01"),
    ("need.py", "j / 20.0 for j", "j / 40.0 for j", "PT-NEED-CFG-01"),
    ("need.py", "delta: float = 0.05 ", "delta: float = 0.20 ", "PT-NEED-CFG-01"),
    ("need.py", 'AS_BULK = "as the bulk"', 'AS_BULK = "fine"', "PT-NEED-CFG-01"),
    ("toy.py", "sigma: float = 0.3 ", "sigma: float = 0.6 ", "PT-TOY-CFG-01"),
    ("toy.py", "> cfg.kappa).all(dim=1)", "> cfg.kappa).any(dim=1)", "PT-TOY-PRIOR-01"),
    ("toy_net.py", "patience: int = 8 ", "patience: int = 80 ", "PT-TOY-NETCFG-01"),
])
def test_the_mutations_the_last_report_found_unseen(tmp_path, path, old, new, code):
    for d in ("hpc/posttrain", "specs"):
        shutil.copytree(ROOT / d, tmp_path / d, ignore=shutil.ignore_patterns("test_reports", "__pycache__"))
    p = tmp_path / "hpc" / "posttrain" / path
    s = p.read_text()
    assert s.count(old) == 1
    p.write_text(s.replace(old, new))
    out = rc.check(str(tmp_path))
    assert len(out) == 1 and out[0].startswith(code), out


# ---- REG-CHECK-03 (amendment 5): coverage, markers of areas not scanned, citations across areas ----

def copy_repo(tmp_path):
    for d in ("hpc/posttrain", "specs"):
        shutil.copytree(ROOT / d, tmp_path / d, ignore=shutil.ignore_patterns("test_reports", "__pycache__"))


def own_definitions(src):
    """The entry's words on the syntax tree, by parents instead of by descent: a function, a class or
    an assigned name none of whose ancestors is a function. [(dotted name, first line, last line)]"""
    t = ast.parse(src)
    parent = {c: n for n in ast.walk(t) for c in ast.iter_child_nodes(n)}
    out = []
    for n in ast.walk(t):
        up, a = [], parent.get(n)
        while a is not None:
            up.append(a)
            a = parent.get(a)
        if any(isinstance(a, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)) for a in up):
            continue
        prefix = "".join(a.name + "." for a in reversed(up) if isinstance(a, ast.ClassDef))
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            first = min([n.lineno] + [d.lineno for d in n.decorator_list])
            out.append((prefix + n.name, first, n.end_lineno))
        elif isinstance(n, (ast.Assign, ast.AnnAssign)):
            for target in getattr(n, "targets", None) or [n.target]:
                for leaf in ast.walk(target):
                    if isinstance(leaf, ast.Name) and isinstance(leaf.ctx, ast.Store):
                        out.append((prefix + leaf.id, n.lineno, n.end_lineno))
    return out


def test_every_definition_of_the_repository_is_in_a_region_or_listed():
    """The check's claim on the real files, by own code: lines of the symbols against lines of definitions."""
    reg = rc.read_register(str(ROOT / "specs" / "REGISTER.md"))
    listed = {(f, n) for f, n, _ in reg["unregistered"]}
    files = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "hpc" / "posttrain").rglob("*.py")
                   if "tests" not in p.relative_to(ROOT).parts) + ["specs/register_check.py"]
    total = 0
    for f in files:
        defs = own_definitions((ROOT / f).read_text())
        held = set()
        for row in reg["in_force"].values():
            if row["where"][0] == f:
                for s in row["where"][1]:
                    spans = [(a, b) for n, a, b in defs if n == s]
                    assert len(spans) == 1, (f, s)
                    held |= {d for d in defs if spans[0][0] <= d[1] and d[2] <= spans[0][1]}
        for d in defs:
            members = [e for e in defs if e[0].startswith(d[0] + ".")]
            assert d in held or (f, d[0]) in listed or (members and all(e in held for e in members)), (f, d)
        total += len(defs)
    assert total > 80 and len(listed) == 3  # not an empty comparison; the spec's "3 definitions listed"


def test_any_helper_or_constant_added_to_a_source_file_is_reported(tmp_path):
    copy_repo(tmp_path)
    for f in ("hpc/posttrain/toy.py", "hpc/posttrain/toy_net.py", "hpc/posttrain/need.py",
              "hpc/posttrain/_ptpath.py", "specs/register_check.py"):
        p = tmp_path / f
        src = p.read_text()
        for extra in ("def _zz(v):\n    return v\n", "_zz = 3\n", "class _zz:\n    pass\n"):
            p.write_text(src + "\n\n" + extra)
            out = rc.check(str(tmp_path))
            assert len(out) == 1 and "_zz" in out[0] and f in out[0], (f, extra, out)
        p.write_text(src)
    new = tmp_path / "hpc" / "posttrain" / "sub" / "new.py"  # a new file in a new folder
    new.parent.mkdir()
    new.write_text("A = 1\n")
    out = rc.check(str(tmp_path))
    assert len(out) == 1 and "sub/new.py" in out[0]
    new.rename(new.with_name("test_new.py"))
    assert rc.check(str(tmp_path)) == []


@pytest.mark.parametrize("path,old,new,code", [
    ("need.py", "h = np.asarray(hpd, dtype=np.float64)", "h = np.asarray(hpd, dtype=np.float64) ** 2", "PT-GAP-01"),
    ("need.py", "a = np.asarray(levels, dtype=np.float64)", "a = np.asarray(levels, dtype=np.float64) / 2", "PT-GAP-01"),
    ("toy.py", "_EDGE = ", "_EDGE = 2.0 ** 21 * ", "PT-TOY-PRIOR-01"),
    ("toy_net.py", "_HPD_CHUNK = ", "_HPD_CHUNK = 2 * ", "PT-TOY-HPD-01"),
    ("toy_net.py", "raise diverged(\"a batch's training loss\")", "break", "PT-TOY-FIT-01"),
])
def test_the_helpers_the_second_report_found_unseen(tmp_path, path, old, new, code):
    copy_repo(tmp_path)
    p = tmp_path / "hpc" / "posttrain" / path
    s = p.read_text()
    assert s.count(old) == 1
    p.write_text(s.replace(old, new))
    out = rc.check(str(tmp_path))
    assert len(out) == 1 and out[0].startswith(code), out


def test_markers_of_other_areas_and_citations_across_areas(tmp_path):
    copy_repo(tmp_path)
    need, chk = tmp_path / "hpc/posttrain/need.py", tmp_path / "specs/register_check.py"
    s, c = need.read_text(), chk.read_text()
    mark = "    # PT-GAP-01"
    for extra, word in (("    # PX-GAP-09: a typing error\n", "PX-GAP-09"), ("    # see REG-CHECK-02\n", "REG-CHECK-02"),
                        ("    # see (REG-NONE-01)\n", "REG-NONE-01")):
        need.write_text(s.replace(mark, extra + mark))
        out = rc.check(str(tmp_path))
        assert len(out) == 1 and word in out[0] and "need.py" in out[0], out
    for extra in ("    # see REG-CHECK-03\n", "    # the set ISO-8859-15\n", "    # see PX-GAP-09\n"):
        need.write_text(s.replace(mark, extra + mark))
        assert rc.check(str(tmp_path)) == [], extra
    need.write_text(s)
    chk.write_text(c.replace('"""Check of', '"""(PT-NEED-01) Check of', 1))
    out = rc.check(str(tmp_path))
    assert len(out) == 1 and "PT-NEED-01" in out[0], out


def coverage(tmp, src, rows5, name="a.py", rows=None):
    """Problems of the tree of SRC + src (or of SRC and a second file holding src) with these rows of sec. 5."""
    if name != "a.py":
        (tmp / "src" / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp / "src" / name).write_text(src)
        src = ""
    return tree(tmp, src=SRC + src, rows=rows, listed=rows5)


@pytest.mark.parametrize("src,names", [
    ("\nX = 1\n", ["X"]), ("\nX: int = 1\n", ["X"]), ("\nX = Y = 1\n", ["X", "Y"]), ("\n(X, [Y, *Z]) = 1, [2, 3]\n", ["X", "Y", "Z"]),
    ("\nasync def X():\n    pass\n", ["X"]), ("\nif 1:\n    X = 1\nelif 2:\n    Y = 1\nelse:\n    def Z(): pass\n", ["X", "Y", "Z"]),
    ("\ntry:\n    X = 1\nexcept ValueError:\n    Y = 1\nelse:\n    Z = 1\nfinally:\n    W = 1\n", ["X", "Y", "Z", "W"]),
    ("\nwith open('q') as f0:\n    X = 1\nfor i in ():\n    Y = 1\nwhile 0:\n    Z = 1\n", ["X", "Y", "Z"]),
    ("\nclass D:\n    X = 1\n    class E:\n        def m(self): pass\n", ["D.X", "D.E.m"]),
    ("\nclass D:\n    pass\n", ["D"]), ("\n@functools.lru_cache(None)\ndef X(): pass\n", ["X"]),
])
def test_each_form_of_definition_is_reported_until_listed(tmp_path, src, names):
    out = coverage(tmp_path, src, [])
    assert len(out) == len(names) and all(any(" %s " % n in p for p in out) for n in names), out
    assert coverage(tmp_path, src, [("src/a.py", n, "because") for n in names]) == []


@pytest.mark.parametrize("src", ["\nimport os\nfrom os import path as q\n", "\nh.x = 1\n"])
def test_what_is_no_definition_is_not_reported(tmp_path, src):
    assert coverage(tmp_path, src, []) == []


def test_a_name_inside_a_registered_function_or_a_second_definition(tmp_path):
    assert coverage(tmp_path, "", []) == []
    for rows5 in ([], [("src/a.py", "f", "r")]):  # listing the name does not hide the second definition
        out = coverage(tmp_path, "\ndef f(x):\n    return 0\n", rows5)
        assert any("f (line" in p and "in no region" in p for p in out) or any("is in the region of PT-F-01" in p for p in out), out
        assert out


@pytest.mark.parametrize("row,word", [
    (("src/a.py", "nope", "r"), "nope"), (("src/a.py", "f", "r"), "PT-F-01"), (("src/none.py", "f", "r"), "src/none.py"),
    (("src/tests/b.py", "B", "r"), "src/tests/b.py"), (("src/a.py", "s", "r"), " s"),
])
def test_wrong_rows_of_section_5_are_reported(tmp_path, row, word):
    (tmp_path / "src" / "tests").mkdir(parents=True)
    (tmp_path / "src" / "tests" / "b.py").write_text("B = 1\n")
    out = coverage(tmp_path, "", [row])
    assert len(out) == 1 and word in out[0], out


def test_an_empty_reason_and_an_unreadable_row_of_section_5(tmp_path):
    out = coverage(tmp_path, "\nX = 1\n", [("src/a.py", "X", "")])
    assert len(out) == 1 and "X" in out[0] and "reason" in out[0], out
    coverage(tmp_path, "", [])
    with open(tmp_path / "R.md", "a") as h:
        h.write("| src/a.py | h | r |\n")
    out = rc.check(str(tmp_path), "R.md", AREAS)
    assert len(out) == 1 and "cannot be read" in out[0], out


def test_test_files_hold_no_definition_but_their_citations_count(tmp_path):
    for name in ("tests/b.py", "test_b.py", "sub/tests/deep/b.py"):
        d = tmp_path / name.replace("/", "_")
        d.mkdir()
        assert coverage(d, "B = 1\n", [], name=name) == []
        assert len(coverage(d, "B = 1  # see PT-F-02\n", [], name=name)) == 1
    d = tmp_path / "x"
    d.mkdir()
    for name in ("testing/b.py", "b_test.py"):
        assert len(coverage(d, "B = 1\n", [], name=name)) == 1
        (d / "src" / name).unlink()


def test_a_class_held_by_its_members(tmp_path):
    src = "\nclass D:\n    X = 1\n\n    def m(self):\n        return 2\n"
    n = {"X": sha("X = 1"), "m": sha("def m(self):\n    return 2")}
    f = ("PT-F-01", "`src/a.py`, `f`", sha(NORM_F))
    both = [("PT-F-01", "`src/a.py`, `f`, `D.X`, `D.m`", sha(NORM_F + "\nX = 1\ndef m(self):\n    return 2"))]
    assert n and coverage(tmp_path, src, [], rows=both) == []
    out = coverage(tmp_path, src, [("src/a.py", "D", "r")], rows=both)
    assert len(out) == 1 and " D " in out[0], out
    one = [("PT-F-01", "`src/a.py`, `f`, `D.X`", sha(NORM_F + "\nX = 1"))]
    out = coverage(tmp_path, src, [], rows=one)
    assert len(out) == 1 and "D.m" in out[0], out
    assert len(coverage(tmp_path, src, [], rows=[f])) == 2
