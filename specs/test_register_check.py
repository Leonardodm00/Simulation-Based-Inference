"""Smoke test for the register's check, revision 06 -- Block 1 in specs/CODES.md.

specs/register_check.py recomputes the fingerprint of every registered region
of the source and compares source and register. The oracles of the Block 1
entry, on a small source tree, index and tables built in a temporary folder:

    test_known_answer    oracle 1: the normalised text of <module>, K.<class>, K.x#2 and of a
                         function, against strings written by hand
    test_reference       oracle 2: the fingerprint against hashlib; symbols in the order given
    test_convergence     oracle 3, skipped: not a discretisation
    test_consistent      a consistent tree and register give no problem
    test_invariants      oracle 4: what must not, and what must, change a fingerprint
    test_edge_cases      oracle 5: each problem of revision 03, by its own minimal case
    test_revision_04     oracle 5: each of the nine points of revision 04, by its own minimal case
    test_revision_05     oracle 5: the points 10 to 15 of revision 05, by their own minimal cases
    test_revision_06     oracle 5: the points 16 and 17 of revision 06, by their own minimal cases
    test_coverage        oracles 5 and 6: every definition is in a region or listed as not registered
    test_full_coverage   oracle 6: a file registered whole, then without one code at a time
    test_old_kinds       oracle 7: the fingerprints of revision 03, as values
    test_old_check       the reproducing setting: the same problems as the contract commit's check
    test_one_read        oracle 8: a file is opened, tokenized and parsed once, whatever the number of codes
    test_contract        oracle 9: types; files not modified; missing file or symbol reported
    test_determinism     oracle 9: two calls give the same list, whatever the order of a table's rows
    test_repository      the repository itself passes, and three changes on a copy of it are
                         reported (skipped while it has no index)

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

import ast
import contextlib
import hashlib
import importlib.util
import io
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
import tokenize
import traceback
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import register_check as rc  # noqa: E402
import register_paths as rp  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
CONTRACT = "f62274bcf84f0a0504f5a57a916f2e8408bebcfb"     # its register_check.py is revision 03
AREAS = {"XA": ("src/area",)}                             # the folders scanned, per area
MOD = "src/area/mod.py"
INDEX, TABLE = "specs/REGISTER.md", "specs/register/%s.md"
OLD_REGISTER = "specs/REVISION_03.md"                     # the same rows in one file, as revision 03 read them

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

HELD = "class P:\n    RATE = 0.5\n\n    def m(self):\n        return self.RATE\n"

# oracle 7: what the contract commit's register_check.fingerprint gives for the symbols of revision 02
REVISION_03 = ((SOURCE, ("f",), "1055d0a2683cc7eb"), (SOURCE, ("K.g",), "593d51c87625ffc5"),
               (SOURCE, ("K",), "5e42baa2b033e047"), (SOURCE, ("f", "K.g"), "876f430a052acef8"),
               (LOOP, ("s",), "211ee1bb482436ee"), (LOOP, ("LIMIT",), "c0b64d26ae09bb4d"),
               (HELD, ("P.RATE",), "c32208313e35e52c"), (HELD, ("P.m",), "4ff82bcc0e2adcff"),
               (HELD, ("P",), "9a51049b6a5ecbfe"))

PARTS = '''"""The module's docstring,
on two lines."""
import math
import os   # a comment

LIMIT  =  3
if LIMIT > 2:
    FLAG = True

    def inner():
        """Cut out."""
        return 1


@staticmethod
def f(x):
    """The function's."""
    return x + LIMIT


@decorate(1)
class K(Base):
    """The class's."""

    RATE = 0.5   # a field
    if RATE:
        SLOW = 1

    def __init__(self):
        self._x = 0

    @property
    def x(self):
        """Get."""
        return self._x

    @x.setter
    def x(self, value):
        """Set."""
        self._x = value


print(LIMIT)
'''
# written by hand from PARTS
MODULE_TEXT = ("import math\nimport os\nLIMIT = 3\nif LIMIT > 2:\n    FLAG = True\n    def inner():\n"
               "        return 1\nprint(LIMIT)")
CLASS_TEXT = "@decorate(1)\nclass K(Base):\n    RATE = 0.5\n    if RATE:\n        SLOW = 1"
SETTER_TEXT = "@x.setter\ndef x(self, value):\n    self._x = value"
GETTER_TEXT = "@property\ndef x(self):\n    return self._x"
# <module> and the class's own statements: what register_check.fingerprint of 392ecfb gives
PSEUDO = ((SOURCE, "<module>", "b67c9ddef3e0c371"), (SOURCE, "K.<class>", "6a2853fdbec5769b"), (LOOP, "<module>", "c0b64d26ae09bb4d"),
          (PARTS, "<module>", "6603c9f61375cff9"), (PARTS, "K.<class>", "1e20b4e024c38133"), (HELD, "P.<class>", "34aac79daaedb664"))
UNITS = {"XA-MODULE-01": ("<module>",), "XA-F-01": ("f",), "XA-K-CLASS-01": ("K.<class>",),
         "XA-K-INIT-01": ("K.__init__",), "XA-K-X-01": ("K.x",), "XA-K-X2-01": ("K.x#2",)}
PARTS_ROWS = {code: (MOD, symbols) for code, symbols in UNITS.items()}


# --------------------------------------------------------------- helpers ---

def run_main(argv):
    """(exit code, what main printed)."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = rc.main(argv)
    return code, out.getvalue()


def register_text(rows, history, retired, extra_rows, unregistered, adopted=None):
    """The five sections of a table; rows: [(code, file, symbols, fingerprint)]."""
    lines = ["# Register", ""] + (["Adopted: %s" % adopted, ""] if adopted else [])
    lines += ["## 1. Codes in force", "",
              "| Code | Names | Statement | Where | Fingerprint | Since | Block |", "|---|---|---|---|---|---|---|"]
    lines += ["| %s | a name | y = a \\| b | `%s`, %s | %s | 2027-01-01, abc | 5 |"
              % (code, path, ", ".join("`%s`" % s for s in symbols), mark) for code, path, symbols, mark in rows]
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
    return "\n".join(lines) + "\n"


def index_text(areas, markers="required"):
    """The index: areas as AREAS, each with its table; markers: one mode, or {area: mode}."""
    modes = markers if isinstance(markers, dict) else dict.fromkeys(areas, markers)
    return "\n".join(["# The register", "", "## Areas", "", "| Area | What it covers | Scanned | Table | Markers |",
                      "|---|---|---|---|---|"]
                     + ["| %s | made up | %s | `%s` | %s |" % (
                         area, ", ".join("`%s/**/*.py`" % place for place in places), TABLE % area, modes[area])
                        for area, places in areas.items()]) + "\n"


def build(tmp, source=SOURCE, in_force=None, history=None, retired=(), extra_rows=(), unregistered=(),
          others=None, reference=SOURCE, areas=None, markers="required", adopted=None, table_of=None):
    """Write the tree under tmp and return its root. in_force: {code: (file, symbols)};
    the fingerprints written are the true ones of `reference` (SOURCE unless given) for
    src/area/mod.py, and of the file itself for a file of `others` ({path: source}),
    unless a tuple has a third entry. unregistered: rows (file, definition, reason) of sec. 5.
    A code goes into the table of its area, or of table_of[code]; extra_rows, unregistered and the
    codes of no area go into the first area's. adopted: {area: text of the adoption line}. All rows
    are also written as one register of revision 03 (OLD_REGISTER)."""
    root, areas = Path(tmp), AREAS if areas is None else areas
    (root / "src" / "area").mkdir(parents=True, exist_ok=True)
    (root / "specs" / "register").mkdir(parents=True, exist_ok=True)
    (root / "src" / "area" / "mod.py").write_text(source, encoding="utf-8")
    for path, text in (others or {}).items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(text, encoding="utf-8")
    reference_text, reference = reference, root / "src" / "area" / "_reference.txt"   # for the fingerprints
    reference.write_text(reference_text, encoding="utf-8")
    if in_force is None:
        in_force = {"XA-F-01": (MOD, ("f",)), "XA-G-01": (MOD, ("K.g",))}
    if history is None:
        history = [code[:-2] + "%02d" % r for code in in_force for r in range(1, int(code[-2:]) + 1)]
    rows = []
    for code, where in in_force.items():
        path, symbols = where[0], where[1]
        if len(where) > 2:
            mark = where[2]
        else:
            try:
                mark = rc.fingerprint(str(reference if path == MOD else root / path), symbols)
            except (KeyError, OSError, SyntaxError):
                mark = "0" * rc.DIGITS
        rows.append((code, path, symbols, mark))
    first = next(iter(areas))

    def home(code):
        area = (table_of or {}).get(code, code.split("-")[0])
        return area if area in areas else first

    for area in areas:
        (root / (TABLE % area)).write_text(register_text(
            [row for row in rows if home(row[0]) == area], [code for code in history if home(code) == area],
            [code for code in retired if home(code) == area], extra_rows if area == first else (),
            unregistered if area == first else (), (adopted or {}).get(area)), encoding="utf-8")
    (root / INDEX).write_text(index_text(areas, markers), encoding="utf-8")
    (root / OLD_REGISTER).write_text(register_text(rows, history, retired, extra_rows, unregistered), encoding="utf-8")
    return str(root)


COMPARE = {"old": None, "lists": []}      # test_old_check: the module of revision 03; the lists compared


def problems_of(**kwargs):
    with tempfile.TemporaryDirectory() as tmp:
        root = build(tmp, **kwargs)
        found = rc.check(root)
        if COMPARE["old"] is not None and not {"markers", "adopted", "table_of"} & set(kwargs):
            areas = kwargs.get("areas") or AREAS
            old = [text.replace(OLD_REGISTER + ":", TABLE % next(iter(areas)) + ":")
                   for text in COMPARE["old"].check(root, OLD_REGISTER, areas=areas)]
            COMPARE["lists"].append((old, found))
        return found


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
    # oracle 1: the text is compared character by character
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "m.py"
        path.write_text(SOURCE, encoding="utf-8")
        assert rc.normalised(str(path), ("f",)) == F_TEXT, repr(rc.normalised(str(path), ("f",)))
        path.write_text(PARTS, encoding="utf-8")
        for symbol, text in (("<module>", MODULE_TEXT), ("K.<class>", CLASS_TEXT), ("K.x#2", SETTER_TEXT),
                             ("K.x", GETTER_TEXT)):
            assert rc.normalised(str(path), (symbol,)) == text, repr(rc.normalised(str(path), (symbol,)))
        path.write_text("def g(): return 1\ndef g(): return 2\nclass g: pass\n", encoding="utf-8")
        assert rc.normalised(str(path), ("g#2", "g#3", "<module>")) == "def g(): return 2\nclass g: pass\n"


def test_reference():
    # oracle 2: the first 16 digits of hashlib.sha256 (exact)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "m.py"
        path.write_text(PARTS, encoding="utf-8")
        for symbol, text in (("<module>", MODULE_TEXT), ("K.<class>", CLASS_TEXT), ("K.x#2", SETTER_TEXT)):
            assert rc.fingerprint(str(path), (symbol,)) == hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
        path.write_text(SOURCE, encoding="utf-8")
        expected = hashlib.sha256(F_TEXT.encode("utf-8")).hexdigest()[:16]
        assert rc.fingerprint(str(path), ("f",)) == expected
        assert len(expected) == rc.DIGITS == 16
        # a decorated method; two symbols joined by a newline, in the order given; nested blocks keep
        # their depth; a module-level constant; code on a docstring's line stays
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
    # oracle 3
    raise unittest.SkipTest("not a discretisation: no step size to refine")


def test_consistent():
    assert problems_of() == [], problems_of()


def test_invariants():
    base = fingerprint_of(SOURCE)
    # oracle 4, the symbols of revision 02: what must not change the fingerprint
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
    # what must change it, and be reported with the code's name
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
    held = HELD
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "m.py"
        path.write_text(held, encoding="utf-8")
        assert rc.normalised(str(path), ("P.RATE",)) == "RATE = 0.5"
    assert fingerprint_of(held.replace("RATE = 0.5", "RATE = 0.25"), ("P.RATE",)) != fingerprint_of(held, ("P.RATE",))
    assert fingerprint_of(held.replace("return self.RATE", "return 2"), ("P.RATE",)) == fingerprint_of(held, ("P.RATE",))
    one = 'def one(x): "doc"; return x + 1\n'
    assert fingerprint_of(one.replace("x + 1", "x + 2"), ("one",)) != fingerprint_of(one, ("one",))
    assert fingerprint_of(one.replace('"doc"', '"another"'), ("one",)) == fingerprint_of(one, ("one",))
    # oracle 4, the pseudo-symbols: (old text, new text, <module> changes, K.<class> changes)
    cases = {
        "a function's body": ("return x + LIMIT", "return x - LIMIT", False, False),
        "a method's body": ("self._x = value", "self._x = 2 * value", False, False),
        "a method's decorator": ("@x.setter", "@x.deleter", False, False),
        "a function's decorator": ("@staticmethod\n", "", False, False),
        "a comment": ("# a comment", "# another", False, False),
        "a comment added": ("    RATE = 0.5", "    # new\n    RATE = 0.5", False, False),
        "the module's docstring": ("docstring,\non two", "words,\n\non three", False, False),
        "the class's docstring": ("The class's.", "Of the class.", False, False),
        "a docstring under an if": ("Cut out.", "Cut.", False, False),
        "blank lines": ("import os", "\n\nimport os", False, False),
        "blank lines in the class": ("    if RATE:", "\n\n    if RATE:", False, False),
        "spacing": ("LIMIT  =  3", "LIMIT = 3", False, False),
        "spacing in the class": ("RATE = 0.5", "RATE  =  0.5", False, False),
        "a function added": ("print(LIMIT)", "def new():\n    pass\n\n\nprint(LIMIT)", False, False),
        "a method added": ("    @property", "    def new(self):\n        pass\n\n    @property", False, False),
        "an import added": ("import math\n", "import math\nimport re\n", True, False),
        "an import removed": ("import math\n", "", True, False),
        "a constant": ("LIMIT  =  3", "LIMIT = 4", True, False),
        "a statement under an if": ("    FLAG = True", "    FLAG = False", True, False),
        "a function under an if": ("        return 1", "        return 2", True, False),
        "a statement removed": ("print(LIMIT)\n", "", True, False),
        "a statement added": ("print(LIMIT)\n", "print(LIMIT)\nprint(1)\n", True, False),
        "a statement out of its if": ("if LIMIT > 2:\n    FLAG = True\n", "FLAG = True\nif LIMIT > 2:\n", True, False),
        "the bases": ("class K(Base)", "class K(Other)", False, True),
        "the class's decorator": ("@decorate(1)", "@decorate(2)", False, True),
        "a field": ("RATE = 0.5", "RATE = 0.25", False, True),
        "a field removed": ("    RATE = 0.5   # a field\n", "", False, True),
        "a statement of the class's body": ("SLOW = 1", "SLOW = 2", False, True),
    }
    module, own = fingerprint_of(PARTS, ("<module>",)), fingerprint_of(PARTS, ("K.<class>",))
    for name, (old, new, module_changes, class_changes) in cases.items():
        assert PARTS.count(old) == 1, (name, PARTS.count(old))
        source = PARTS.replace(old, new)
        compile(source, "m.py", "exec")
        assert (fingerprint_of(source, ("<module>",)) != module) == module_changes, "<module>: " + name
        assert (fingerprint_of(source, ("K.<class>",)) != own) == class_changes, "K.<class>: " + name
    # the stated limit: a statement moved across a function keeps the fingerprint of <module>
    moved = ("N = 1\ndef f(a=N): return a\nN = 2\n", "N = 1\nN = 2\ndef f(a=N): return a\n")
    assert fingerprint_of(moved[0], ("<module>",)) == fingerprint_of(moved[1], ("<module>",))
    for source, symbol, mark in PSEUDO:
        assert fingerprint_of(source, (symbol,)) == mark, (symbol, fingerprint_of(source, (symbol,)), mark)
    branch = "if a:\n    b = 1\n    c = 2\n"                 # the indentation alone
    assert fingerprint_of(branch, ("<module>",)) != fingerprint_of(branch.replace("    c", "c"), ("<module>",))
    assert fingerprint_of(branch, ("<module>",)) == fingerprint_of(branch.replace("    ", "  "), ("<module>",))


def test_edge_cases():
    # oracle 5: each problem of revision 03, by its own minimal case and by no other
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
    two = {"XA-F-02": (MOD, ("f",)), "XA-G-01": (MOD, ("K.g",))}
    only(problems_of(source=second, in_force=two), "XA-F-01", "cited", "revision in the register is 02")
    fixed = second.replace("cites (XA-F-01)", "cites (XA-F-02)")
    assert problems_of(source=fixed, in_force=two) == []
    only(problems_of(source=fixed, in_force=two, history=["XA-F-02", "XA-F-01", "XA-G-01"]),
         "XA-F", "history reads 02, 01")
    third = fixed.replace("XA-F-02", "XA-F-03")
    only(problems_of(source=third, in_force={"XA-F-03": (MOD, ("f",)), "XA-G-01": (MOD, ("K.g",))},
                     history=["XA-F-01", "XA-F-03", "XA-G-01"]), "XA-F", "history reads 01, 03")
    only(problems_of(retired=["XA-G-01"]), "XA-G-01", "retired and still in force")
    only(problems_of(extra_rows=["| XA-Z-01 | a name | a statement | no file named | abc | 2027-01-01 | 5 |"]),
         "a row cannot be read", "XA-Z-01")
    only(problems_of(in_force={"XA-F-01": (MOD, ("f",), "0" * 16), "XA-G-01": (MOD, ("K.g",))}),
         "XA-F-01", "changed", "0000000000000000")
    # a code retired for good: cited with its last revision it is fine, marked it is not
    # (K.g then has no code: it is listed in sec. 5, or the coverage rule would speak too)
    gone = SOURCE.replace("        # XA-G-01: the half\n", "")
    listed = [(MOD, "K", "its code was retired")]
    assert problems_of(source=gone.replace("Half.", "Half (XA-G-01)."), in_force={"XA-F-01": (MOD, ("f",))},
                       history=["XA-F-01", "XA-G-01"], retired=["XA-G-01"], unregistered=listed) == []
    only(problems_of(in_force={"XA-F-01": (MOD, ("f",))}, history=["XA-F-01", "XA-G-01"], retired=["XA-G-01"],
                     unregistered=listed), "XA-G-01", "not in force")
    # a marker of an area that is not scanned
    only(problems_of(source=SOURCE.replace("    # XA-F-01\n", "    # XA-F-01\n    # XB-Q-01: a typing error\n")),
         "XB-Q-01", "marked at", "area XB is not scanned")
    # a word of that form inside a line, of an area that is not scanned, is not a code
    assert problems_of(source=SOURCE.replace("z = x + y   # add", "z = x + y   # as in ISO-8859-15")) == []
    # two scanned areas: each file is searched for the codes of both
    two_areas = {"XA": ("src/area",), "XC": ("src/other",)}
    other = {"src/other/h.py": "def h(v):\n    # XC-H-02\n    return v + 1\n"}
    both = {"XA-F-01": (MOD, ("f",)), "XA-G-01": (MOD, ("K.g",)), "XC-H-02": ("src/other/h.py", ("h",))}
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
                     in_force={"XA-F-01": (MOD, ("f",)), "XA-G-01": (MOD, ("K.g",)), "XA-H-01": ("src/other/h.py", ("h",))}),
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
    found = problems_of(in_force={"XA-F-01": (MOD, ("f",)), "XA-F-02": (MOD, ("f",)), "XA-G-01": (MOD, ("K.g",))})
    assert any("more than one revision in force" in p for p in found), found


def test_coverage():
    # oracle 5: every definition of a scanned source file is in a region, or listed in sec. 5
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
        only(problems_of(source=source), MOD, "%s (line" % name, "in no region")
        assert problems_of(source=source, unregistered=[(MOD, name, "plumbing")]) == [], name
    # once it is in a code's region it is not reported
    assert problems_of(source=helper, reference=helper,
                       in_force={"XA-F-01": (MOD, ("f", "helper")), "XA-G-01": (MOD, ("K.g",))}) == []
    # a class is in a region through its members (K, in SOURCE); listing a class covers its body
    assert problems_of() == []
    body = SOURCE + "\n\nclass Q:\n    A = 1\n\n    def m(self):\n        return self.A\n"
    found = problems_of(source=body)
    assert len(found) == 2 and all("in no region" in p for p in found), found
    assert any("Q.A (line" in p for p in found) and any("Q.m (line" in p for p in found), found
    assert problems_of(source=body, unregistered=[(MOD, "Q", "a helper class")]) == []
    # a second definition of a registered name, outside its region, is reported (and cannot be listed away)
    again = SOURCE + "\n\nf = None\n"
    only(problems_of(source=again), MOD, "f (line 23)", "in no region")
    only(problems_of(source=again, unregistered=[(MOD, "f", "a reason")]), "sec. 5", "f of", "in the region of XA-F-01")
    grown = SOURCE.replace("import math\n", "import math\n\nSCALE = 3\n") + "\nSCALE += 1\n"
    found = problems_of(source=grown)
    assert len(found) == 2 and all("SCALE (line" in p for p in found), found
    # test files are not subject to the rule
    tests = {"src/area/tests/check_it.py": "def a():\n    return 1\n", "src/area/test_mod.py": "B = 2\n"}
    assert problems_of(others=tests) == []
    only(problems_of(others={"src/area/extra.py": "B = 2\n"}), "src/area/extra.py", "B (line 1)", "in no region")
    # the rows of sec. 5
    only(problems_of(unregistered=[(MOD, "nothing", "a reason")]), "sec. 5", "nothing", "not a definition")
    only(problems_of(unregistered=[(MOD, "f", "a reason")]), "sec. 5", "f of", "in the region of XA-F-01")
    only(problems_of(unregistered=[(MOD, "K", "a reason")]), "sec. 5", "K of", "every definition of its body")
    only(problems_of(source=helper, unregistered=[(MOD, "helper", "")]), "sec. 5", "no reason", "helper")
    only(problems_of(unregistered=[("src/elsewhere.py", "x", "a reason")]), "sec. 5", "not a scanned source file")
    only(problems_of(unregistered=[("src/area/test_mod.py", "B", "a reason")], others=tests),
         "sec. 5", "not a scanned source file")
    only(problems_of(unregistered=["| src/area/mod.py | helper | no ticks |"]), "a row cannot be read", "no ticks")
    # a source file that cannot be parsed: its definitions cannot be listed
    only(problems_of(others={"src/area/broken.py": "x = = 1\n"}), "src/area/broken.py", "cannot be parsed")


def test_revision_04():
    # oracle 5: the nine points of (REG-CHECK-04), each by its own minimal case and by no other
    bare = SOURCE.replace("    # XA-F-01\n", "")
    with tempfile.TemporaryDirectory() as tmp:       # point 1: the index
        root = Path(build(tmp))
        good = (root / INDEX).read_text(encoding="utf-8")
        for text, words in ((good.replace("## Areas", "## Something"), "no heading '## Areas'"),
                            (good.replace("| required |", "| sometimes |"), "'sometimes'"),
                            (good.replace("| XA |", "| xa |"), "'xa' is not the name of an area")):
            (root / INDEX).write_text(text, encoding="utf-8")
            only(rc.check(str(root)), INDEX, "the register cannot be read", words)
        (root / INDEX).write_text(good, encoding="utf-8")
        assert rc.check(str(root)) == []
        (root / (TABLE % "XA")).unlink()
        only(rc.check(str(root)), TABLE % "XA", "the table of the area XA cannot be read")
    # a missing table says nothing about the other areas, and they nothing about its codes
    two_areas = {"XA": ("src/area",), "XC": ("src/other",)}
    other = {"src/other/h.py": "def h(v):\n    \"\"\"(XA-F-01)\"\"\"\n    # XC-H-01\n    return v + 1\n"}
    both = {"XA-F-01": (MOD, ("f",)), "XA-G-01": (MOD, ("K.g",)), "XC-H-01": ("src/other/h.py", ("h",))}
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(build(tmp, areas=two_areas, others=other, in_force=both))
        assert rc.check(str(root)) == []
        (root / (TABLE % "XA")).unlink()
        only(rc.check(str(root)), "the table of the area XA cannot be read")
    # point 2: a code in the table of another area, with its history or without
    only(problems_of(areas=two_areas, others=other, in_force=both, table_of={"XC-H-01": "XA"}),
         "XC-H-01", TABLE % "XA", "the table of the area XA")
    # point 3: markers later and required
    assert problems_of(source=bare, markers="later") == []
    only(problems_of(source=bare), "XA-F-01", "0 markers")
    only(problems_of(source=bare, areas=two_areas, others=other, in_force=both, markers={"XA": "required", "XC": "later"}),
         "XA-F-01", "0 markers")
    only(problems_of(source=SOURCE.replace("    # XA-F-01\n", "    # XA-F-01\n    # XA-F-01\n"), markers="later"),
         "XA-F-01", "2 markers")
    only(problems_of(source=bare.replace("import math\n", "import math\n# XA-F-01\n"), markers="later"),
         "XA-F-01", "outside its region")
    only(problems_of(source=SOURCE.replace("    # XA-F-01\n", "    # XA-F-01\n    # XA-H-01\n"), markers="later"),
         "XA-H-01", "not in force")
    # point 4: the adoption line; 01 needs no row, a later revision the rows from 02 or from 01
    line = {"XA": "2027-01-02, commit abc, decision D-1"}
    second = SOURCE.replace("XA-F-01", "XA-F-02")
    two = {"XA-F-02": (MOD, ("f",)), "XA-G-01": (MOD, ("K.g",))}
    only(problems_of(history=["XA-F-01"]), "XA-G", "history reads nothing, it must run 01 to 01 in order")
    for history in ([], ["XA-F-01"], ["XA-F-01", "XA-G-01"]):
        assert problems_of(history=history, adopted=line) == [], history
    for history in (["XA-F-02"], ["XA-F-01", "XA-F-02"]):
        assert problems_of(source=second, in_force=two, history=history, adopted=line) == [], history
    only(problems_of(source=second, in_force=two, history=["XA-F-02", "XA-G-01"]), "XA-F", "history reads 02")
    for history, words in (([], "nothing"), (["XA-F-01"], "01"), (["XA-F-02", "XA-F-01"], "02, 01"),
                           (["XA-F-02", "XA-F-03"], "02, 03")):
        only(problems_of(source=second, in_force=two, history=history, adopted=line),
             "XA-F", "history reads %s, it must run 01 to 02" % words)
    only(problems_of(history=["XA-F-02"], adopted=line), "XA-F", "history reads 02")
    # the line counts for its own table only
    only(problems_of(areas=two_areas, others=other, in_force=both, history=[], adopted={"XA": line["XA"]}),
         "XC-H", "history reads nothing")
    # point 5: a row * of sec. 5
    broken = {"src/area/broken.py": "x = = 1\n# XA-F-01\n\n\ndef lost():\n    return (XB-Q-01\n"}
    star = ("src/area/broken.py", "*", "it does not parse")
    assert len(problems_of(others=broken)) >= 1
    assert problems_of(others=broken, unregistered=[star]) == []
    only(problems_of(others=broken, unregistered=[star[:2] + ("",)]), "sec. 5", "no reason for * of src/area/broken.py")
    only(problems_of(unregistered=[star]), "sec. 5", "*", "not a scanned source file")
    only(problems_of(others={"src/area/broken.py": "x = = 1   # (XA-Q-01)\n"}, unregistered=[star]),
         "XA-Q-01", "cited at src/area/broken.py:1", "not in the register")
    only(problems_of(others=broken, unregistered=[star], in_force={
        "XA-F-01": (MOD, ("f",)), "XA-G-01": (MOD, ("K.g",)), "XA-LOST-01": ("src/area/broken.py", ("lost",))}),
         "XA-LOST-01", "src/area/broken.py", "listed whole as not registered")
    # a file that is not UTF-8 is reported, not raised
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(build(tmp))
        (root / "src" / "area" / "latin.py").write_bytes(b"NAME = '\xe9'\n")
        only(rc.check(str(root)), "src/area/latin.py", "cannot be parsed")
        build(tmp, unregistered=[("src/area/latin.py", "*", "not UTF-8 text")])
        assert rc.check(str(root)) == []
    # point 6: the regions of the pseudo-symbols; a marker at module level, and one in a method, which is outside
    top = "import math\n# XA-TOP-01\nRATE = 2\n\n\nclass C:\n    # XA-C-01\n    A = 1\n\n    def m(self):\n        return 1\n"
    rows = {"XA-TOP-01": (MOD, ("<module>",)), "XA-C-01": (MOD, ("C.<class>",))}
    only(problems_of(source=top, reference=top, in_force=rows), MOD, "C.m (line 10)", "in no region")
    inside = top.replace("    # XA-C-01\n", "").replace("        return 1", "        # XA-C-01\n        return 1")
    listed = [(MOD, "C.m", "plumbing")]
    assert problems_of(source=top, reference=top, in_force=rows, unregistered=listed) == []
    only(problems_of(source=inside, reference=inside, in_force=rows, unregistered=listed), "XA-C-01", "outside its region")
    only(problems_of(source=top, reference=top, in_force=rows, unregistered=listed + [(MOD, "RATE", "why")]),
         "sec. 5", "RATE of", "in the region of XA-TOP-01")
    # symbols that are not there
    for symbol in ("f#2", "f#1", "K.g#2", "Q.<class>", "f.<class>", "K#2", "K#2.g", "K#2.<class>", "<class>", "K.<module>"):
        pair(problems_of(in_force={"XA-F-01": (MOD, ("f",)), "XA-G-01": (MOD, (symbol,))}),
             ("XA-G-01", "its symbol %s is not in" % symbol), (MOD, "K.g (line", "in no region"))
    # point 9: a code whose file is not a source file of its area; where markers are required nothing is added
    for where, files in (("src/other/h.py", {"src/other/h.py": "def h(v):\n    return v + 1\n"}),
                         ("src/area/test_h.py", {"src/area/test_h.py": "def h(v):\n    return v + 1\n"}),
                         ("docs/h.py", {"docs/h.py": "def h(v):\n    return v + 1\n"})):
        rows = {"XA-F-01": (MOD, ("f",)), "XA-G-01": (MOD, ("K.g",)), "XA-H-01": (where, ("h",))}
        files["src/other/empty.py"] = ""                # so that the pattern of XC matches a file
        only(problems_of(areas=two_areas, others=files, in_force=rows, markers="later"),
             "XA-H-01", where, "not a source file of its area XA")
        only(problems_of(areas=two_areas, others=files, in_force=rows), "XA-H-01", "0 markers")
    del rows["XA-H-01"]
    rows["XC-G-01"] = rows.pop("XA-G-01")               # the file is another area's: the code's own area counts
    only(problems_of(source=SOURCE.replace("        # XA-G-01: the half\n", ""), areas=two_areas, in_force=rows,
                     others={"src/other/empty.py": ""}, markers="later"), "XC-G-01", MOD, "not a source file of its area XC")
    rows = {"XA-F-01": (MOD, ("f",)), "XA-G-01": (MOD, ("K.g",)), "XA-H-01": ("docs/none.py", ("h",))}
    only(problems_of(in_force=rows, markers="later"), "XA-H-01", "docs/none.py", "missing")     # said once
    # point 7 is test_one_read; point 8: --area
    with tempfile.TemporaryDirectory() as tmp:
        root = build(tmp, areas=two_areas, in_force=both, source=SOURCE.replace("z = x + y", "z = x - y"),
                     others={"src/other/h.py": other["src/other/h.py"] + "\n\nLOOSE = 1\n"})
        everything = rc.check(root)
        pair(everything, ("XA-F-01", "changed"), ("src/other/h.py", "LOOSE (line"))
        for names, kept in ((["XA"], everything[:1]), (["XC"], everything[1:]), (["XC", "XA"], everything), ([], everything)):
            code, text = run_main(["--root", root] + (["--area"] + names if names else []))
            assert code == 1 and text.splitlines() == ["PROBLEM  " + p for p in kept] + [
                "register check: %d problem(s)" % len(kept)], (names, text)
        code, text = run_main(["--root", root, "--print", "--area", "XC"])
        mark = rc.fingerprint(os.path.join(root, "src/other/h.py"), ("h",))
        assert text.splitlines()[0] == "%s  XC-H-01  src/other/h.py: h" % mark and "XA-F-01" not in text, text
        code, text = run_main(["--root", root, "--print"])
        assert [line.split()[1] for line in text.splitlines()[:3]] == ["XA-F-01", "XA-G-01", "XC-H-01"], text
        code, text = run_main(["--root", root, "--area", "XQ"])
        assert code == 2 and "XQ" in text, (code, text)


def started(root, *flags, module=False, folder=None, arguments=()):
    """A run of root/specs/register_check.py in a process of its own; module: with -m, from root."""
    what = ["-m", "specs.register_check"] if module else [str(Path(root) / "specs" / "register_check.py")]
    environment = {name: value for name, value in os.environ.items() if name not in ("PYTHONPATH", "PYTHONWARNINGS")}
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    return subprocess.run([sys.executable] + list(flags) + what + list(arguments), cwd=str(root if module else folder or root),
                          env=environment, capture_output=True, text=True)


def test_revision_05():
    # oracle 5: the points 10 to 15 of (REG-CHECK-05), each by its own minimal case and by no other
    # point 10: a row * of a file that can be parsed, and of one that cannot
    fine, star = {"src/area/s.py": "B = 2\n\n\ndef g():\n    return B\n"}, ("src/area/s.py", "*", "it did not parse")
    only(problems_of(others=fine, unregistered=[star]), TABLE % "XA", "src/area/s.py", "can be parsed")
    only(problems_of(others=fine, unregistered=[star[:2] + ("",)]), "src/area/s.py", "can be parsed")
    assert problems_of(others={"src/area/s.py": "def (\n"}, unregistered=[star]) == []
    # point 11: a pattern that matches no file, one problem for each
    only(problems_of(areas={"XA": ("src/area", "src/aera")}), INDEX, "XA", "src/aera/**/*.py", "matches no file")
    pair(problems_of(areas={"XA": ("src/area",), "XC": ("src/one", "src/two")}),
         ("XC", "src/one/**/*.py", "matches no file"), ("XC", "src/two/**/*.py", "matches no file"))
    # point 13: a byte order mark at the start of a file; the file is checked like any other
    marked = "\ufeff" + SOURCE
    assert problems_of(source=marked) == []
    assert fingerprint_of(marked) == fingerprint_of(SOURCE)
    assert fingerprint_of(marked, ("<module>",)) == fingerprint_of(SOURCE, ("<module>",))
    only(problems_of(source=marked.replace("return 2 * z", "return 3 * z")), "XA-F-01", "changed")
    only(problems_of(source=marked + "\n\nLOOSE = 1\n"), MOD, "LOOSE (line", "in no region")
    only(problems_of(source=marked.replace("    # XA-F-01\n", "")), "XA-F-01", "0 markers")
    # point 14: SyntaxError for a file that is not UTF-8 text and for one with a null byte
    for data in (b"x = '\xe9'\n", b"x = 1\n\x00\n", b"x = '\x00'\n"):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "m.py"
            path.write_bytes(data)
            for function in (rc.normalised, rc.fingerprint):
                try:
                    function(str(path), ("x",))
                except SyntaxError:
                    pass
                else:
                    raise AssertionError("no SyntaxError for %r" % data)
    # points 12 and 15, in processes of their own
    with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as elsewhere:
        root = build(tmp, source=SOURCE.replace("return 2 * z", "return 3 * z"),
                     others={"src/area/w.py": "import re\n\nP = re.compile('\\d')\n"},
                     unregistered=[("src/area/w.py", "P", "plumbing")])
        for name in ("register_check.py", "register_paths.py"):
            shutil.copyfile(Path(__file__).resolve().parent / name, Path(root) / "specs" / name)
        expected = "".join("PROBLEM  %s\n" % p for p in rc.check(root)) + "register check: 1 problem(s)\n"
        assert "XA-F-01" in expected and expected.count("PROBLEM") == 1, expected
        for run in (started(root), started(root, "-W", "error"), started(root, "-W", "always"),
                    started(root, folder=elsewhere), started(root, "-I", folder=elsewhere), started(root, module=True),
                    started(root, "-W", "error", module=True, arguments=["--area", "XA"])):
            assert (run.returncode, run.stdout, run.stderr) == (1, expected, ""), (run.args, run.stdout, run.stderr)
        run = subprocess.run([sys.executable, "-B", "-c", "import specs.register_check as c; print(c.DIGITS)"], cwd=root,
                             capture_output=True, text=True)
        assert (run.stdout, run.stderr) == ("16\n", ""), run


def test_revision_06():
    # oracle 5: the points 16 and 17 of (REG-CHECK-06)
    # point 16: a file of only the first one or two bytes of a byte order mark is not UTF-8 text; the whole mark is
    for data, readable in ((b"\xef", False), (b"\xef\xbb", False), (b"\xef\xbb\xbf", True)):
        with tempfile.TemporaryDirectory() as tmp:
            root = build(tmp)
            path = Path(root) / "src" / "area" / "mark.py"
            path.write_bytes(data)
            if readable:
                assert rc.check(root) == [] and rc.normalised(str(path), ("<module>",)) == ""
                continue
            only(rc.check(root), "src/area/mark.py", "cannot be parsed")
            try:
                rc.fingerprint(str(path), ("<module>",))
            except SyntaxError:
                pass
            else:
                raise AssertionError("no SyntaxError for %r" % data)
    # every source file is read with register_paths.read_source, once, and opened by nothing else
    with tempfile.TemporaryDirectory() as tmp:
        root, read, true_read = build(tmp, others={"src/area/more.py": ""}), [], rp.read_source

        def recorded(path):
            read.append(Path(path).relative_to(root).as_posix())
            with mock.patch("builtins.open", true_open):
                return true_read(path)

        true_open = open

        def refused(file, *args, **kwargs):
            assert not str(file).endswith(".py"), "%s is opened without read_source" % file
            return true_open(file, *args, **kwargs)

        with mock.patch.object(rp, "read_source", recorded), mock.patch("builtins.open", refused):
            assert rc.check(root) == []
        assert sorted(read) == ["src/area/mod.py", "src/area/more.py"], read
    # point 17: a null byte in the file's name of a row, a number after "#" too long to read: one problem, no error
    mark = "0" * rc.DIGITS
    for where, symbol in (("src/area/\0.py", "f"), (MOD, "f#" + "9" * 5000)):
        rows = {"XA-F-01": (MOD, ("f",)), "XA-G-01": (MOD, ("K.g",)), "XA-N-01": (where, (symbol,), mark)}
        for source, markers in ((SOURCE, "later"), (SOURCE.replace("import math\n", "import math\n# XA-N-01\n"), "required")):
            kwargs = {"source": source, "in_force": rows, "markers": markers}
            only(problems_of(**kwargs), "XA-N-01", where)
            with tempfile.TemporaryDirectory() as tmp:
                code, text = run_main(["--root", build(tmp, **kwargs), "--print"])
                assert code == 1 and [line.split()[1] for line in text.splitlines()[:3]] == list(rows), text
                assert text.splitlines()[2].startswith("?" * rc.DIGITS), text


def test_full_coverage():
    # oracle 6: with <module>, K.<class> and one code per function and method, nothing is outside a region;
    # without one code's row, the definitions it held are reported and nothing else
    held = {"XA-MODULE-01": ["LIMIT", "FLAG", "inner"], "XA-F-01": ["f"], "XA-K-CLASS-01": ["K.RATE", "K.SLOW"],
            "XA-K-INIT-01": ["K.__init__"], "XA-K-X-01": ["K.x"], "XA-K-X2-01": ["K.x"]}
    lines = {"XA-K-X-01": 32, "XA-K-X2-01": 37}      # the getter and the setter, from their decorators
    assert problems_of(source=PARTS, reference=PARTS, in_force=PARTS_ROWS, markers="later") == []
    for code, names in held.items():
        rows = {other: row for other, row in PARTS_ROWS.items() if other != code}
        found = problems_of(source=PARTS, reference=PARTS, in_force=rows, markers="later")
        assert [p.split(" (line")[0] for p in found] == ["%s: %s" % (MOD, name) for name in names], (code, found)
        assert all("in no region" in p for p in found), found
        if code in lines:
            only(found, "(line %d)" % lines[code])
    # amendment 1: a second class of one name is registered whole as K#2, its members lie in its region
    again = PARTS + "\n\n@decorate(2)\nclass K:\n    RATE = 2\n\n    def m(self):\n        return 1\n"
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "m.py"
        path.write_text(again, encoding="utf-8")
        text = "@decorate(2)\nclass K:\n    RATE = 2\n    def m(self):\n        return 1"
        assert rc.normalised(str(path), ("K#2",)) == text, repr(rc.normalised(str(path), ("K#2",)))
        assert rc.normalised(str(path), ("<module>", "K.<class>")) == MODULE_TEXT + "\n" + CLASS_TEXT
    rows = dict(PARTS_ROWS, **{"XA-K2-01": (MOD, ("K#2",))})
    assert problems_of(source=again, reference=again, in_force=rows, markers="later") == []
    pair(problems_of(source=again, reference=again, in_force=PARTS_ROWS, markers="later"),
         (MOD, "K.RATE (line 48)", "in no region"), (MOD, "K.m (line 50)", "in no region"))


def test_old_kinds():
    # oracle 7
    for source, symbols, mark in REVISION_03:
        assert fingerprint_of(source, symbols) == mark, (symbols, fingerprint_of(source, symbols), mark)


def test_old_check():
    # the change scope's reproducing setting: on every case of revision 03's smoke test the list of problems
    # is the one the contract commit's check gives (the name of the file that holds the rows apart)
    shown = subprocess.run(["git", "-C", str(REPO), "show", CONTRACT + ":specs/register_check.py"],
                           capture_output=True, text=True, encoding="utf-8") if shutil.which("git") else None
    if shown is None or shown.returncode:
        raise unittest.SkipTest("the contract commit's file cannot be read with git here")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "register_check_03.py"
        path.write_text(shown.stdout, encoding="utf-8")
        spec = importlib.util.spec_from_file_location("register_check_03", str(path))
        old = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(old)
    COMPARE["old"], COMPARE["lists"] = old, []
    try:
        for check in (test_consistent, test_invariants, test_edge_cases, test_coverage, test_contract):
            check()
    finally:
        COMPARE["old"] = None
    for before, now in COMPARE["lists"]:
        assert before == now, "revision 03 gave %r, now %r" % (before, now)
    assert len(COMPARE["lists"]) > 50 and sum(1 for before, _ in COMPARE["lists"] if before) > 30


def test_one_read():
    # oracle 8: opened, tokenized and parsed once with 2 codes and with 200
    def counts(number):
        source = "\n\n".join("def f%d(x):\n    return x + %d\n" % (i, i) for i in range(number))
        rows = {"XA-F%d-01" % i: (MOD, ("f%d" % i,)) for i in range(number)}
        seen = {"open": 0, "scan": 0, "parse": 0}
        true_open, true_scan, true_parse = open, tokenize.generate_tokens, ast.parse

        def opened(file, *args, **kwargs):
            seen["open"] += str(file).replace(os.sep, "/").endswith(MOD)
            return true_open(file, *args, **kwargs)

        def scanned(*args):
            seen["scan"] += 1
            return true_scan(*args)

        def parsed(*args, **kwargs):
            seen["parse"] += 1
            return true_parse(*args, **kwargs)

        with tempfile.TemporaryDirectory() as tmp:
            root = build(tmp, source=source, reference=source, in_force=rows, markers="later")
            with mock.patch("builtins.open", opened), mock.patch.object(tokenize, "generate_tokens", scanned), \
                    mock.patch.object(ast, "parse", parsed):
                assert rc.check(root) == []
        return seen

    assert counts(2) == counts(200) == {"open": 1, "scan": 1, "parse": 1}, (counts(2), counts(200))


def test_contract():
    # oracle 9: types; files not modified; a missing file or symbol is reported, not raised
    with tempfile.TemporaryDirectory() as tmp:
        root = build(tmp)
        files = [Path(root) / MOD, Path(root) / (TABLE % "XA"), Path(root) / INDEX]
        before = [p.read_bytes() for p in files]
        found = rc.check(root)
        register = rc.read_register(str(files[1]))
        assert isinstance(found, list) and found == []
        assert [p.read_bytes() for p in files] == before, "the check modified a file"
        assert set(register) == {"in_force", "history", "retired", "unregistered", "unreadable", "adopted"}
        assert register["unregistered"] == [] and register["adopted"] is None
        row = register["in_force"]["XA-G-01"]
        assert row["where"] == (MOD, ("K.g",)) and len(row["fingerprint"]) == rc.DIGITS
        assert register["history"] == {"XA-F": [1], "XA-G": [1]} and register["retired"] == []
        mark = rc.fingerprint(str(files[0]), ("f",))
        assert isinstance(mark, str) and len(mark) == 16 and set(mark) <= set("0123456789abcdef")
        for symbol in ("nope", "f#2", "Q.<class>"):
            try:
                rc.fingerprint(str(files[0]), (symbol,))
            except KeyError as exc:
                assert exc.args == (symbol,)
            else:
                raise AssertionError("no KeyError for %s" % symbol)
        build(tmp, adopted={"XA": "2027-01-02, commit abc, decision D-1"}, unregistered=[("a.py", "*", "why")])
        register = rc.read_register(str(files[1]))
        assert register["adopted"] == "2027-01-02, commit abc, decision D-1"
        assert register["unregistered"] == [("a.py", "*", "why")] and register["unreadable"] == []
    pair(problems_of(in_force={"XA-F-01": ("src/area/none.py", ("f",)), "XA-G-01": (MOD, ("K.g",))}),
         ("XA-F-01", "none.py", "missing"), (MOD, "f (line", "in no region"))
    pair(problems_of(in_force={"XA-F-01": (MOD, ("nope",)), "XA-G-01": (MOD, ("K.g",))}),
         ("XA-F-01", "nope", "is not in"), (MOD, "f (line", "in no region"))
    with tempfile.TemporaryDirectory() as tmp:
        only(rc.check(tmp), INDEX, "the register cannot be read")


def test_determinism():
    # oracle 9: two calls on one tree give the same list (a tree with three problems)
    kwargs = {"source": SOURCE.replace("return 2 * z", "return 3 * z").replace("    # XA-F-01\n", ""),
              "retired": ["XA-G-01"]}
    with tempfile.TemporaryDirectory() as tmp:
        root = build(tmp, **kwargs)
        first, second = rc.check(root), rc.check(root)
        assert first == second and len(first) == 3, first
    # the order of the rows of sec. 1, 4 and 5 does not matter in a table whose rows can be read
    faulty = [(MOD, "nothing", "a reason"), (MOD, "K", "a reason")]
    codes = ["XA-G-01", "XA-F-01"]
    other_order = {code: (MOD, ("f",) if code == "XA-F-01" else ("K.g",)) for code in codes}
    assert problems_of(in_force=other_order, history=codes, **kwargs) == first
    assert problems_of(unregistered=faulty) == problems_of(unregistered=faulty[::-1]) != []
    gone = {"source": kwargs["source"], "in_force": {"XA-F-01": (MOD, ("f",))}, "unregistered": [(MOD, "K", "retired")],
            "history": ["XA-F-01", "XA-G-01", "XA-Q-01", "XA-Q-02"]}
    assert problems_of(retired=["XA-G-01", "XA-Q-02"], **gone) == problems_of(retired=["XA-Q-02", "XA-G-01"], **gone) != []
    # the problems about a row come in the table's order, as in revision 03: a wrong row of sec. 5, a retired
    # code of which another revision is in force, a row that cannot be read
    wrong = [("z.py", "a", "why"), ("b.py", "a", "why")]
    one, other = problems_of(unregistered=wrong), problems_of(unregistered=wrong[::-1])
    assert one == other[::-1] and len(one) == 2 and "z.py" in one[0], (one, other)
    past = ["XA-G-02", "XA-F-02"]
    one, other = (["XA-G-02" in p for p in problems_of(retired=rows) if "retired, but" in p] for rows in (past, past[::-1]))
    assert (one, other) == ([True, False], [False, True]), (one, other)
    bad = ["| bad1 | x |", "| bad2 | x |"]
    one, other = problems_of(extra_rows=bad), problems_of(extra_rows=bad[::-1])
    assert one == other[::-1] and len(one) == 2, (one, other)


def test_repository():
    # the repository itself, through the command line (its own areas)
    if not (REPO / INDEX).exists():
        raise unittest.SkipTest("specs/REGISTER.md is not written yet: the repository has no index to check")
    run = subprocess.run([sys.executable, str(REPO / "specs" / "register_check.py")],
                         capture_output=True, text=True)
    assert run.returncode == 0, run.stdout + run.stderr
    assert "register check: 0 problem(s)" in run.stdout, run.stdout
    # a function, a constant and an import: each change, on a copy, is reported and nothing else is
    path = "hpc/pipeline/evaluation/ev_metrics.py"
    areas = rp.read_areas(str(REPO / INDEX))
    copied = {INDEX} | {a["table"] for a in areas.values()} | {
        name for a in areas.values() for name in rp.files_of(str(REPO), a["patterns"])}
    with tempfile.TemporaryDirectory() as tmp:
        for name in copied:
            (Path(tmp) / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(REPO / name, Path(tmp) / name)
        text = (Path(tmp) / path).read_text(encoding="utf-8")
        for old, new in (("np.mean(lq > ref[:, None], axis=1)", "np.mean(lq >= ref[:, None], axis=1)"),
                         ("RANK_BINS = 20", "RANK_BINS = 21"), ("import numpy as np", "import numpy as numpy")):
            assert text.count(old) == 1, "%r is not once in %s" % (old, path)
            (Path(tmp) / path).write_text(text.replace(old, new), encoding="utf-8")
            only(rc.check(tmp), "changed", path)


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
