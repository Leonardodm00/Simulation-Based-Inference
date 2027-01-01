"""Smoke test for the register's check -- Block 5 in specs/POSTTRAIN.md.

specs/register_check.py recomputes the fingerprint of every registered region
of the source and compares source and register. The oracles of the Block 5
entry, on a small source tree and register built in a temporary folder:

    test_known_answer    oracle 1: the normalised text and its fingerprint, against
                         strings written by hand and hashlib
    test_reference       oracle 1, second case: a decorated method of a class
    test_consistent      oracle 2: a consistent tree and register give no problem
    test_invariants      oracles 3 and 4: what must not, and what must, change a fingerprint
    test_edge_cases      oracle 5: each failure of the check, by its own minimal case
    test_coverage        oracle 8: every definition is in a region or listed as not registered
    test_contract        oracle 6: types; files not modified; missing file or symbol reported
    test_determinism     oracle 6: two calls give the same list
    test_repository      oracle 7: the repository itself passes, and three changes of
                         helpers on a copy of it are reported
    test_convergence     skipped: not a discretisation

Run
    python3 specs/test_register_check.py
        Prints a PASS / FAIL / ERROR / TODO / SKIP table, then the full message
        of every failure. Exit code 1 if any check failed, errored or is TODO.
    python3 -m pytest specs/test_register_check.py -q

The codes used here belong to made-up areas (XA, scanned by these tests; XC,
scanned by some; XB, never scanned), which the repository's own check does not
know. Pure ASCII, LF only.
"""
from __future__ import annotations

import hashlib
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import register_check as rc  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
AREAS = {"XA": ("src/area",)}

SOURCE = '''"""A module that cites (XA-F-01)."""
import math


def f(x, y):
    """The sum, doubled.

    (XA-F-01)
    """
    # XA-F-01
    z = x + y   # add
    return 2 * z


class K:
    @staticmethod
    def g(a):
        """Half."""
        # XA-G-01: the half
        return a / 2.0
'''

F_TEXT = "def f(x, y):\n    z = x + y\n    return 2 * z"          # written by hand from SOURCE
G_TEXT = "@staticmethod\ndef g(a):\n    return a / 2.0"

LOOP = '''LIMIT = (1, 2)


def s(xs):
    t = 0
    for x in xs:
        t += x
        if t > LIMIT[1]:
            t *= 2
            t -= 1
        t += 1
    return t
'''
S_TEXT = ("def s(xs):\n    t = 0\n    for x in xs:\n        t += x\n        if t > LIMIT[1]:\n"
          "            t *= 2\n            t -= 1\n        t += 1\n    return t")


# --------------------------------------------------------------- helpers ---

def build(tmp, source=SOURCE, in_force=None, history=None, retired=(), extra_rows=(), unregistered=(),
          others=None, reference=SOURCE):
    """Write the tree under tmp and return its root. in_force: {code: (file, symbols)};
    the fingerprints written are the true ones of `reference` (SOURCE unless given) for
    src/area/mod.py, and of the file itself for a file of `others` ({path: source}),
    unless a tuple has a third entry. unregistered: rows (file, definition, reason) of sec. 5."""
    root = Path(tmp)
    (root / "src" / "area").mkdir(parents=True, exist_ok=True)
    (root / "specs").mkdir(exist_ok=True)
    (root / "src" / "area" / "mod.py").write_text(source, encoding="utf-8")
    for path, text in (others or {}).items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(text, encoding="utf-8")
    reference_text, reference = reference, root / "src" / "area" / "_reference.txt"   # for the fingerprints
    reference.write_text(reference_text, encoding="utf-8")
    if in_force is None:
        in_force = {"XA-F-01": ("src/area/mod.py", ("f",)), "XA-G-01": ("src/area/mod.py", ("K.g",))}
    if history is None:
        history = [code[:-2] + "%02d" % r for code in in_force for r in range(1, int(code[-2:]) + 1)]
    lines = ["# Register", "", "## 1. Codes in force", "",
             "| Code | Names | Statement | Where | Fingerprint | Since | Block |", "|---|---|---|---|---|---|---|"]
    for code, where in in_force.items():
        path, symbols = where[0], where[1]
        if len(where) > 2:
            mark = where[2]
        else:
            try:
                mark = rc.fingerprint(str(reference if path == "src/area/mod.py" else root / path), symbols)
            except (KeyError, OSError):
                mark = "0" * rc.DIGITS
        lines.append("| %s | a name | y = a \\| b | `%s`, %s | %s | 2027-01-01, abc | 5 |"
                     % (code, path, ", ".join("`%s`" % s for s in symbols), mark))
    lines += list(extra_rows)
    lines += ["", "## 2. History", "", "| Code | Date | Commit | Decision | What changed | Evidence | Results |",
              "|---|---|---|---|---|---|---|"]
    lines += ["| %s | 2027-01-01 | abc | D-1 | first | test | none |" % code for code in history]
    lines += ["", "## 3. Rewrites without a new revision", "", "| Code | Date | Commit | What | Evidence |",
              "|---|---|---|---|---|", "| | | | | |", "", "## 4. Retired codes", "",
              "| Code (last revision) | Retired on | Commit | Decision | What replaced it |", "|---|---|---|---|---|"]
    lines += ["| %s | 2027-01-01 | abc | D-2 | gone |" % code for code in retired]
    lines += ["", "## 5. Not registered", "", "| File | Definition | Why it has no code |", "|---|---|---|"]
    lines += [row if isinstance(row, str) else "| `%s` | `%s` | %s |" % row for row in unregistered]
    (root / "specs" / "REGISTER.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return str(root)


def problems_of(areas=None, **kwargs):
    with tempfile.TemporaryDirectory() as tmp:
        return rc.check(build(tmp, **kwargs), areas=AREAS if areas is None else areas)


def fingerprint_of(source, symbols=("f",)):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "m.py"
        path.write_text(source, encoding="utf-8")
        return rc.fingerprint(str(path), symbols)


def only(problems, *needles):
    """Exactly one problem, and it holds every needle."""
    assert len(problems) == 1, "expected one problem, got %d: %r" % (len(problems), problems)
    for needle in needles:
        assert needle in problems[0], "%r not in %r" % (needle, problems[0])


def pair(problems, first, second):
    """Exactly two problems: one holds every needle of `first`, the other every needle of `second`."""
    assert len(problems) == 2, "expected two problems, got %d: %r" % (len(problems), problems)
    for needles in (first, second):
        assert sum(all(n in problem for n in needles) for problem in problems) == 1, (needles, problems)


# ---------------------------------------------------------------- checks ---

def test_known_answer():
    # oracle 1: the text is compared character by character, the fingerprint with hashlib (exact)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "m.py"
        path.write_text(SOURCE, encoding="utf-8")
        assert rc.normalised(str(path), ("f",)) == F_TEXT, repr(rc.normalised(str(path), ("f",)))
        expected = hashlib.sha256(F_TEXT.encode("utf-8")).hexdigest()[:16]
        assert rc.fingerprint(str(path), ("f",)) == expected
        assert len(expected) == rc.DIGITS == 16


def test_reference():
    # oracle 1, further cases: a decorated method; two symbols joined by a newline, in the order given;
    # nested blocks keep their depth; a module-level constant; code on a docstring's line stays
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "m.py"
        path.write_text(SOURCE, encoding="utf-8")
        assert rc.normalised(str(path), ("K.g",)) == G_TEXT, repr(rc.normalised(str(path), ("K.g",)))
        both = hashlib.sha256((G_TEXT + "\n" + F_TEXT).encode("utf-8")).hexdigest()[:16]
        assert rc.fingerprint(str(path), ("K.g", "f")) == both
        assert rc.fingerprint(str(path), ("f", "K.g")) != both
        path.write_text(LOOP, encoding="utf-8")
        assert rc.normalised(str(path), ("s",)) == S_TEXT, repr(rc.normalised(str(path), ("s",)))
        assert rc.normalised(str(path), ("LIMIT",)) == "LIMIT = (1, 2)"
        path.write_text('def one(x): "doc"; return x + 1\n', encoding="utf-8")
        assert rc.normalised(str(path), ("one",)) == "def one(x): ; return x + 1"


def test_convergence():
    raise unittest.SkipTest("not a discretisation: no step size to refine")


def test_consistent():
    # oracle 2
    assert problems_of() == [], problems_of()


def test_invariants():
    base = fingerprint_of(SOURCE)
    # oracle 3: what must not change the fingerprint
    same = {
        "comment added": SOURCE.replace("    z = x + y   # add", "    # a new comment\n    z = x + y   # add, again"),
        "comment removed": SOURCE.replace("   # add", ""),
        "docstring reworded": SOURCE.replace("The sum, doubled.", "Twice the sum of x and y, as a number."),
        "blank lines": SOURCE.replace("    z = x + y   # add\n", "\n    z = x + y   # add\n\n"),
        "trailing space": SOURCE.replace("    return 2 * z\n", "    return 2 * z   \n"),
        "spacing inside a line": SOURCE.replace("z = x + y", "z  =  x +  y"),
        "indentation": SOURCE.replace("    z = x + y   # add\n    return 2 * z", "        z = x + y\n        return 2 * z")
                             .replace('    """The sum, doubled.\n\n    (XA-F-01)\n    """\n    # XA-F-01\n',
                                      '        """The sum, doubled."""\n        # XA-F-01\n'),
    }
    for name, source in same.items():
        compile(source, "m.py", "exec")
        assert fingerprint_of(source) == base, "%s changed the fingerprint" % name
    deeper = "class C:\n" + "\n".join("    " + line if line else line for line in SOURCE.split("\n")[4:12]) + "\n"
    compile(deeper, "m.py", "exec")
    assert fingerprint_of(deeper, ("C.f",)) == base, "moving the whole symbol into a class changed the fingerprint"
    assert fingerprint_of(LOOP.replace("    ", "        "), ("s",)) == fingerprint_of(LOOP, ("s",))
    # oracle 4: what must change it, and be reported with the code's name
    changed = {
        "a constant": SOURCE.replace("return 2 * z", "return 3 * z"),
        "an operator": SOURCE.replace("z = x + y", "z = x - y"),
        "a renamed variable": SOURCE.replace("z = x + y", "w = x + y").replace("return 2 * z", "return 2 * w"),
        "a statement added": SOURCE.replace("    return 2 * z", "    z = abs(z)\n    return 2 * z"),
    }
    for name, source in changed.items():
        compile(source, "m.py", "exec")
        assert fingerprint_of(source) != base, "%s did not change the fingerprint" % name
        only(problems_of(source=source), "XA-F-01", "changed", "src/area/mod.py")
    # indentation alone: a statement moved out of its branch, then out of its loop
    loop = fingerprint_of(LOOP, ("s",))
    out_of_branch = LOOP.replace("            t -= 1", "        t -= 1")
    out_of_loop = LOOP.replace("        t += 1", "    t += 1")
    for name, source in (("out of its branch", out_of_branch), ("out of its loop", out_of_loop)):
        compile(source, "m.py", "exec")
        assert fingerprint_of(source, ("s",)) != loop, "a statement moved %s kept the fingerprint" % name
    assert fingerprint_of(LOOP.replace("LIMIT = (1, 2)", "LIMIT = (1, 3)"), ("LIMIT",)) != fingerprint_of(LOOP, ("LIMIT",))
    held = "class P:\n    RATE = 0.5\n\n    def m(self):\n        return self.RATE\n"
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "m.py"
        path.write_text(held, encoding="utf-8")
        assert rc.normalised(str(path), ("P.RATE",)) == "RATE = 0.5"
    assert fingerprint_of(held.replace("RATE = 0.5", "RATE = 0.25"), ("P.RATE",)) != fingerprint_of(held, ("P.RATE",))
    assert fingerprint_of(held.replace("return self.RATE", "return 2"), ("P.RATE",)) == fingerprint_of(held, ("P.RATE",))
    one = 'def one(x): "doc"; return x + 1\n'
    assert fingerprint_of(one.replace("x + 1", "x + 2"), ("one",)) != fingerprint_of(one, ("one",))
    assert fingerprint_of(one.replace('"doc"', '"another"'), ("one",)) == fingerprint_of(one, ("one",))


def test_edge_cases():
    # oracle 5: each failure of the check, by its own minimal case and by no other
    mod = "src/area/mod.py"
    only(problems_of(source=SOURCE.replace("    # XA-F-01\n", "")), "XA-F-01", "0 markers")
    only(problems_of(source=SOURCE.replace("    # XA-F-01\n", "    # XA-F-01\n    # XA-F-01 again\n")),
         "XA-F-01", "2 markers")
    only(problems_of(source=SOURCE.replace("    # XA-F-01\n", "").replace("import math\n", "import math\n# XA-F-01\n")),
         "XA-F-01", "outside its region")
    only(problems_of(source=SOURCE.replace("    # XA-F-01\n", "    # XA-F-01\n    # XA-H-01\n")),
         "XA-H-01", "not in force")
    only(problems_of(source=SOURCE.replace("cites (XA-F-01)", "cites (XA-F-01) and (XA-Q-01)")),
         "XA-Q-01", "not in the register")
    second = SOURCE.replace("    # XA-F-01\n", "    # XA-F-02\n").replace("    (XA-F-01)\n", "    (XA-F-02)\n")
    two = {"XA-F-02": (mod, ("f",)), "XA-G-01": (mod, ("K.g",))}
    only(problems_of(source=second, in_force=two), "XA-F-01", "cited", "revision in the register is 02")
    fixed = second.replace("cites (XA-F-01)", "cites (XA-F-02)")
    assert problems_of(source=fixed, in_force=two) == []
    only(problems_of(source=fixed, in_force=two, history=["XA-F-02", "XA-F-01", "XA-G-01"]),
         "XA-F", "history reads 02, 01")
    third = fixed.replace("XA-F-02", "XA-F-03")
    only(problems_of(source=third, in_force={"XA-F-03": (mod, ("f",)), "XA-G-01": (mod, ("K.g",))},
                     history=["XA-F-01", "XA-F-03", "XA-G-01"]), "XA-F", "history reads 01, 03")
    only(problems_of(retired=["XA-G-01"]), "XA-G-01", "retired and still in force")
    only(problems_of(extra_rows=["| XA-Z-01 | a name | a statement | no file named | abc | 2027-01-01 | 5 |"]),
         "a row cannot be read", "XA-Z-01")
    only(problems_of(in_force={"XA-F-01": (mod, ("f",), "0" * 16), "XA-G-01": (mod, ("K.g",))}),
         "XA-F-01", "changed", "0000000000000000")
    # a code retired for good: cited with its last revision it is fine, marked it is not
    # (K.g then has no code: it is listed in sec. 5, or the coverage rule of oracle 8 would speak too)
    gone = SOURCE.replace("        # XA-G-01: the half\n", "")
    listed = [(mod, "K", "its code was retired")]
    assert problems_of(source=gone.replace("Half.", "Half (XA-G-01)."), in_force={"XA-F-01": (mod, ("f",))},
                       history=["XA-F-01", "XA-G-01"], retired=["XA-G-01"], unregistered=listed) == []
    only(problems_of(in_force={"XA-F-01": (mod, ("f",))}, history=["XA-F-01", "XA-G-01"], retired=["XA-G-01"],
                     unregistered=listed), "XA-G-01", "not in force")
    # a marker of an area that is not scanned
    only(problems_of(source=SOURCE.replace("    # XA-F-01\n", "    # XA-F-01\n    # XB-Q-01: a typing error\n")),
         "XB-Q-01", "marked at", "area XB is not scanned")
    # a word of that form inside a line, of an area that is not scanned, is not a code
    assert problems_of(source=SOURCE.replace("z = x + y   # add", "z = x + y   # as in ISO-8859-15")) == []
    # two scanned areas: each file is searched for the codes of both
    two_areas = {"XA": ("src/area",), "XC": ("src/other",)}
    other = {"src/other/h.py": "def h(v):\n    # XC-H-02\n    return v + 1\n"}
    both = {"XA-F-01": (mod, ("f",)), "XA-G-01": (mod, ("K.g",)), "XC-H-02": ("src/other/h.py", ("h",))}
    assert problems_of(areas=two_areas, others=other, in_force=both) == []
    only(problems_of(areas=two_areas, others=other, in_force=both,
                     source=SOURCE.replace("cites (XA-F-01)", "cites (XA-F-01) and (XC-H-01)")),
         "XC-H-01", "cited at src/area/mod.py", "revision in the register is 02")
    # in a file that is not scanned for its area a code is a citation, also at the head of a comment
    assert problems_of(areas=two_areas, others=other, in_force=both,
                       source=SOURCE.replace("    # XA-F-01\n", "    # XA-F-01\n    # XC-H-02\n")) == []
    only(problems_of(areas=two_areas, others=other, in_force=both,
                     source=SOURCE.replace("    # XA-F-01\n", "    # XA-F-01\n    # XC-H-01\n")),
         "XC-H-01", "cited at src/area/mod.py", "revision in the register is 02")
    # markers are looked for in the files of the code's own area, as in revision 02: a code whose region
    # and only marker are in another area's file has none
    astray = {"src/other/h.py": "def h(v):\n    # XA-H-01\n    return v + 1\n"}
    only(problems_of(areas=two_areas, others=astray,
                     in_force={"XA-F-01": (mod, ("f",)), "XA-G-01": (mod, ("K.g",)), "XA-H-01": ("src/other/h.py", ("h",))}),
         "XA-H-01", "0 markers")
    # two areas that hold the same files: nothing is reported twice, nothing new
    assert problems_of(areas={"XA": ("src/area",), "XC": ("src/area",)}) == []
    # a row of sec. 1 that does not begin with a code, whatever its first word
    only(problems_of(extra_rows=["| File-X-01 | a name | a statement | `src/area/mod.py`, `f` | abc | 2027-01-01 | 5 |"]),
         "a row cannot be read", "File-X-01")
    # a row of an area that the check does not scan
    only(problems_of(extra_rows=["| XB-Q-01 | a name | a statement | `src/area/mod.py`, `f` | %s | 2027-01-01 | 5 |"
                                 % ("0" * 16)]), "XB-Q-01", "area XB is not scanned")
    # two revisions of one code in force
    found = problems_of(in_force={"XA-F-01": (mod, ("f",)), "XA-F-02": (mod, ("f",)), "XA-G-01": (mod, ("K.g",))})
    assert any("more than one revision in force" in p for p in found), found


def test_contract():
    # oracle 6: types; files not modified; a missing file or symbol is reported, not raised
    mod = "src/area/mod.py"
    with tempfile.TemporaryDirectory() as tmp:
        root = build(tmp)
        files = [Path(root) / "src" / "area" / "mod.py", Path(root) / "specs" / "REGISTER.md"]
        before = [p.read_bytes() for p in files]
        found = rc.check(root, areas=AREAS)
        register = rc.read_register(str(files[1]))
        assert isinstance(found, list) and found == []
        assert [p.read_bytes() for p in files] == before, "the check modified a file"
        assert set(register) == {"in_force", "history", "retired", "unregistered", "unreadable"}
        assert register["unregistered"] == []
        row = register["in_force"]["XA-G-01"]
        assert row["where"] == (mod, ("K.g",)) and len(row["fingerprint"]) == rc.DIGITS
        assert register["history"] == {"XA-F": [1], "XA-G": [1]} and register["retired"] == []
        mark = rc.fingerprint(str(files[0]), ("f",))
        assert isinstance(mark, str) and len(mark) == 16 and set(mark) <= set("0123456789abcdef")
    pair(problems_of(in_force={"XA-F-01": ("src/area/none.py", ("f",)), "XA-G-01": (mod, ("K.g",))}),
         ("XA-F-01", "none.py", "missing"), (mod, "f (line", "in no region"))
    pair(problems_of(in_force={"XA-F-01": (mod, ("nope",)), "XA-G-01": (mod, ("K.g",))}),
         ("XA-F-01", "nope", "is not in"), (mod, "f (line", "in no region"))
    with tempfile.TemporaryDirectory() as tmp:
        only(rc.check(tmp, areas=AREAS), "the register cannot be read")


def test_determinism():
    # oracle 6: two calls on one tree give the same list (a tree with three problems)
    with tempfile.TemporaryDirectory() as tmp:
        root = build(tmp, source=SOURCE.replace("return 2 * z", "return 3 * z").replace("    # XA-F-01\n", ""),
                     retired=["XA-G-01"])
        first, second = rc.check(root, areas=AREAS), rc.check(root, areas=AREAS)
        assert first == second and len(first) == 3, first


def test_repository():
    # oracle 7: the repository itself, through the command line (its own areas)
    if not (REPO / "specs" / "REGISTER.md").exists():
        raise NotImplementedError("specs/REGISTER.md is not written yet")
    run = subprocess.run([sys.executable, str(REPO / "specs" / "register_check.py")],
                         capture_output=True, text=True)
    assert run.returncode == 0, run.stdout + run.stderr
    assert "register check: 0 problem(s)" in run.stdout, run.stdout
    assert rc.check(str(REPO)) == []
    # three helpers that registered functions compute with: each change is reported, with its code
    changes = (("hpc/posttrain/need.py", "h = np.asarray(hpd, dtype=np.float64)",
                "h = np.asarray(hpd, dtype=np.float64) ** 2", "PT-GAP-01"),
               ("hpc/posttrain/need.py", "a = np.asarray(levels, dtype=np.float64)",
                "a = np.asarray(levels, dtype=np.float64) / 2", "PT-GAP-01"),
               ("hpc/posttrain/toy.py", "_EDGE = 2.0 ** -24", "_EDGE = 2.0 ** -3", "PT-TOY-PRIOR-01"))
    for path, old, new, code in changes:
        with tempfile.TemporaryDirectory() as tmp:
            for folder in ("hpc/posttrain", "specs"):
                shutil.copytree(REPO / folder, Path(tmp) / folder, ignore=shutil.ignore_patterns("__pycache__"))
            text = (Path(tmp) / path).read_text(encoding="utf-8")
            assert text.count(old) == 1, "%r is not once in %s" % (old, path)
            (Path(tmp) / path).write_text(text.replace(old, new), encoding="utf-8")
            only(rc.check(tmp), code, "changed", path)


def test_coverage():
    # oracle 8: every definition of a scanned source file is in a region, or listed in sec. 5
    mod = "src/area/mod.py"
    helper = SOURCE + "\n\ndef helper(v):\n    return v * 2\n"
    added = {
        "helper": helper,
        "SCALE": SOURCE.replace("import math\n", "import math\n\nSCALE = 3\n"),
        "K.h": SOURCE + "\n    def h(self):\n        return 1\n",
        "K.RATE": SOURCE.replace("class K:\n", "class K:\n    RATE = 0.5\n\n"),
        "E": SOURCE + "\n\nclass E(Exception):\n    pass\n",
        "FLAG": SOURCE.replace("import math\n", "import math\n\nif math.pi > 3:\n    FLAG = 1\n"),
    }
    for name, source in added.items():
        compile(source, "m.py", "exec")
        only(problems_of(source=source), mod, "%s (line" % name, "in no region")
        assert problems_of(source=source, unregistered=[(mod, name, "plumbing")]) == [], name
    # once it is in a code's region it is not reported
    assert problems_of(source=helper, reference=helper,
                       in_force={"XA-F-01": (mod, ("f", "helper")), "XA-G-01": (mod, ("K.g",))}) == []
    # a class is in a region through its members (K, in SOURCE); listing a class covers its body
    assert problems_of() == []
    body = SOURCE + "\n\nclass Q:\n    A = 1\n\n    def m(self):\n        return self.A\n"
    found = problems_of(source=body)
    assert len(found) == 2 and all("in no region" in p for p in found), found
    assert any("Q.A (line" in p for p in found) and any("Q.m (line" in p for p in found), found
    assert problems_of(source=body, unregistered=[(mod, "Q", "a helper class")]) == []
    # a second definition of a registered name, outside its region, is reported (and cannot be listed away)
    again = SOURCE + "\n\nf = None\n"
    only(problems_of(source=again), mod, "f (line 23)", "in no region")
    only(problems_of(source=again, unregistered=[(mod, "f", "a reason")]), "sec. 5", "f of", "in the region of XA-F-01")
    grown = SOURCE.replace("import math\n", "import math\n\nSCALE = 3\n") + "\nSCALE += 1\n"
    found = problems_of(source=grown)
    assert len(found) == 2 and all("SCALE (line" in p for p in found), found
    # test files are not subject to the rule
    tests = {"src/area/tests/check_it.py": "def a():\n    return 1\n", "src/area/test_mod.py": "B = 2\n"}
    assert problems_of(others=tests) == []
    only(problems_of(others={"src/area/extra.py": "B = 2\n"}), "src/area/extra.py", "B (line 1)", "in no region")
    # the rows of sec. 5
    only(problems_of(unregistered=[(mod, "nothing", "a reason")]), "sec. 5", "nothing", "not a definition")
    only(problems_of(unregistered=[(mod, "f", "a reason")]), "sec. 5", "f of", "in the region of XA-F-01")
    only(problems_of(unregistered=[(mod, "K", "a reason")]), "sec. 5", "K of", "every definition of its body")
    only(problems_of(source=helper, unregistered=[(mod, "helper", "")]), "sec. 5", "no reason", "helper")
    only(problems_of(unregistered=[("src/elsewhere.py", "x", "a reason")]), "sec. 5", "not a scanned source file")
    only(problems_of(unregistered=[("src/area/test_mod.py", "B", "a reason")], others=tests),
         "sec. 5", "not a scanned source file")
    only(problems_of(unregistered=["| src/area/mod.py | helper | no ticks |"]), "a row cannot be read", "no ticks")
    # a source file that cannot be parsed: its definitions cannot be listed
    only(problems_of(others={"src/area/broken.py": "x = = 1\n"}), "src/area/broken.py", "cannot be parsed")


# ---------------------------------------------------------------- runner ---

def main():
    checks = [(name, obj) for name, obj in globals().items() if name.startswith("test_") and callable(obj)]
    print("== %s" % Path(__file__).name)
    print("python %s | %s" % (platform.python_version(), platform.platform()))
    results = []
    for name, func in checks:
        start = time.perf_counter()
        try:
            func()
            status, detail = "PASS", ""
        except unittest.SkipTest as exc:
            status, detail = "SKIP", str(exc)
        except NotImplementedError as exc:
            status, detail = "TODO", str(exc)
        except AssertionError as exc:
            status, detail = "FAIL", str(exc) or traceback.format_exc()
        except Exception:  # unexpected errors are reported, never hidden
            status, detail = "ERROR", traceback.format_exc()
        results.append((name, status, time.perf_counter() - start, detail))
    width = max(len(name) for name, _, _, _ in results)
    for name, status, seconds, detail in results:
        lines = detail.strip().splitlines()
        print(("%-5s  %-*s  %8.3fs  %s" % (status, width, name, seconds, lines[0] if lines else "")).rstrip())
    for name, status, _seconds, detail in results:
        if status in ("FAIL", "ERROR"):
            print("\n---- %s: %s\n%s" % (status, name, detail.strip()))
    counts = {s: sum(1 for r in results if r[1] == s) for s in ("PASS", "FAIL", "ERROR", "TODO", "SKIP")}
    print("\n-- " + ", ".join("%d %s" % (n, s.lower()) for s, n in counts.items()))
    return 1 if counts["FAIL"] + counts["ERROR"] + counts["TODO"] else 0


if __name__ == "__main__":
    os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
    sys.exit(main())
