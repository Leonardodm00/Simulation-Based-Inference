"""Smoke test for the generator of the register's tables -- Block 2 in specs/CODES.md (REG-NAMING-01, REG-ADOPT-03).

Checks
    test_known_answer     oracle 1: the exact units of a written module, an empty one, one that is a docstring
    test_reference        oracle 2: the units of the files of Blocks 0 to 2 against an own walk of ast
    test_convergence      skipped: nothing is discretised
    test_invariants       oracle 4: the naming, its suffixes, the form and the uniqueness of the codes
    test_contract         oracle 5: adopt_area with a made-up callable
    test_round_trip       oracle 6: the table read back by register_check.read_register
    test_determinism      oracle 7: the same bytes twice, and whatever the order in which the tree was made
    test_edge_cases       oracle 8: main, its refusals and --all
    test_byte_order_mark  oracle 9: a file that starts with the mark gives the units of the file without it
    test_ways_to_start    oracle 9: --help and an import in the three ways of sec. 4
    test_cannot_be_read   oracle 10: a link that leads nowhere, and a file without permission, stop main
    test_not_utf8         oracle 10: a truncated mark, and the line of a bad byte at the end of a large file
    test_production       main with register_check.fingerprint itself; skipped while it does not know <module>
    test_production_mark  oracle 9 with register_check.fingerprint itself; skipped while it does not read the mark

Run
    python3 specs/test_register_adopt.py
        Prints the environment and a PASS / FAIL / ERROR / TODO / SKIP table,
        then the full message of every failure. Exit code 1 if any check
        failed, errored or is still TODO.
    python3 -m pytest specs/test_register_adopt.py -q

Standard library only. Pure ASCII, LF only.
"""
from __future__ import annotations

import ast
import contextlib
import hashlib
import io
import os
import platform
import re
import subprocess
import sys
import tempfile
import time
import traceback
import unittest
from pathlib import Path
from unittest import mock

SPECS = Path(__file__).resolve().parent
sys.path.insert(0, str(SPECS))
import register_adopt as ra  # noqa: E402
import register_check as rc  # noqa: E402

OWN = "the module's own statements (imports, constants, what runs at import)"

MODULE = '''"""A module."""
import os
LIMIT = 3


def _plain(x):
    def inner():
        return x
    return inner


if LIMIT:
    def hidden():
        return 0


class Bare(Exception):
    """No members."""
    code = 1


@decorated
class Full:
    field = 2

    class Inner:
        def deep(self):
            return 1

    @property
    def x(self):
        return 1

    @x.setter
    def x(self, value):
        pass

    if field:
        def unseen(self):
            return 2


async def later():
    pass


def _plain():
    return 2


class Full:
    field = 3

    def x(self):
        return 3


class Bare:
    class Inner:
        pass

    class Inner:
        def deep(self):
            return 2


class Bare:
    code = 3


class Twice:
    class Inner:
        pass

    class Inner:
        def deep(self):
            return 2
'''

UNITS = [
    (("MODULE",), OWN, ("<module>",)),
    (("PLAIN",), "the function `_plain`", ("_plain",)),
    (("BARE",), "the class `Bare`", ("Bare",)),
    (("FULL", "CLASS"), "the class `Full`: its own statements", ("Full.<class>",)),
    (("FULL", "INNER"), "the class `Full.Inner`", ("Full.Inner",)),
    (("FULL", "X"), "the method `Full.x`", ("Full.x",)),
    (("FULL", "X"), "the method `Full.x` (definition 2 of that name)", ("Full.x#2",)),
    (("LATER",), "the function `later`", ("later",)),
    (("PLAIN",), "the function `_plain` (definition 2 of that name)", ("_plain#2",)),
    (("FULL",), "the class `Full` (definition 2 of that name)", ("Full#2",)),      # whole, its method included
    (("BARE",), "the class `Bare` (definition 2 of that name)", ("Bare#2",)),
    (("BARE",), "the class `Bare` (definition 3 of that name)", ("Bare#3",)),
    (("TWICE", "CLASS"), "the class `Twice`: its own statements", ("Twice.<class>",)),
    (("TWICE", "INNER"), "the class `Twice.Inner`", ("Twice.Inner",)),
    (("TWICE", "INNER"), "the class `Twice.Inner` (definition 2 of that name)", ("Twice.Inner#2",)),
]

TREE = {
    "src/core.py": "def _f():\n    pass\n\n\ndef f():\n    pass\n\n\ndef f2():\n    pass\n",
    "src/a/util.py": "def g():\n    pass\n",
    "src/b/util.py": "class K:\n    def g(self):\n        pass\n",
    "src/b/bad | no.txt": "not a source file",
    "src/b/with (odd) name.py": "",
    "src/broken.py": "x = 1\n%matplotlib inline\n",
    "src/tests/helper.py": "def t():\n    pass\n",
    "src/test_core.py": "def t():\n    pass\n",
    "tool.py": MODULE,
}
PATTERNS = ("src/**/*.py", "tool.py")

INDEX = """# Register

## Areas

| Area | What it covers | Scanned | Table | Markers |
|---|---|---|---|---|
| XA | the sources | `src/**/*.py` | `specs/register/XA.md` | later |
| XB | the tool \\| one file | `tool.py` | `specs/register/XB.md` | later |
"""
ARGS = ["--date", "2027-01-02", "--commit", "5b3d3418", "--decision", "D-373", "--block", "C2"]


def make_tree(tmp, tree=None, backwards=False):
    """Write a tree of files {relative path: text}; returns its top as a str."""
    for name, text in sorted((TREE if tree is None else tree).items(), reverse=backwards):
        path = Path(tmp) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return str(tmp)


def made_up(path, symbols):
    """A stand-in for register_check.fingerprint: 16 digits of the text and the symbols, the folder left out."""
    text = Path(path).read_text(encoding="utf-8") + "/" + "/".join(symbols)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def snapshot(root):
    """{relative path: bytes} of every file under root."""
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in Path(root).rglob("*") if p.is_file()}


def run_main(root, *args):
    """(exit code, standard error) of main on a tree, with the made-up fingerprint in production's place."""
    out, err = io.StringIO(), io.StringIO()
    with mock.patch.object(rc, "fingerprint", made_up), contextlib.redirect_stdout(out), \
            contextlib.redirect_stderr(err):
        code = ra.main(["--root", str(root)] + list(args) + ARGS)
    return code, err.getvalue()


def codes_of(tree, patterns):
    with tempfile.TemporaryDirectory() as tmp:
        return [row[0] for row in ra.adopt_area(make_tree(tmp, tree), "XA", patterns, made_up)["rows"]]


def test_known_answer():
    found = ra.units_of_source(MODULE)
    assert found == UNITS, "\n".join("%r\n%r" % pair for pair in zip(found, UNITS) if pair[0] != pair[1])
    for source in ("", '"""Only a docstring."""\n', "# only a comment\n"):
        assert ra.units_of_source(source) == UNITS[:1], source
    for source in ("%matplotlib inline\n", "x = 1\0\n"):
        try:
            ra.units_of_source(source)
        except SyntaxError:
            continue
        raise AssertionError("no SyntaxError for %r" % source)


def test_reference():
    # an own walk: the kind and line of each definition first, the symbols only afterwards, by counting names
    for name in ("register_paths.py", "test_register_paths.py", "register_check.py", "test_register_check.py",
                 "register_adopt.py", "test_register_adopt.py"):
        source = (SPECS / name).read_text(encoding="utf-8")
        expected = []

        def add(prefix, body, held=expected):
            names = [n.name for n in body if hasattr(n, "name")]
            for i, symbol in enumerate(names):
                before = names[:i].count(symbol)
                held.append(prefix + symbol + ("#%d" % (before + 1) if before else ""))

        for node in ast.parse(source).body:
            if isinstance(node, ast.ClassDef) and any(hasattr(n, "name") for n in node.body):
                add(node.name + ".", node.body)
            elif hasattr(node, "name"):
                expected.append(node.name)
        assert expected, name
        found = [symbols for _, _, symbols in ra.units_of_source(source)]
        assert all(len(symbols) == 1 for symbols in found), name
        real = [s for (s,) in found if not s.endswith(">")]
        assert sorted(real) == sorted(expected) and len(set(real)) == len(real), (name, real, expected)


def test_convergence():
    raise unittest.SkipTest("nothing is discretised")


def test_invariants():
    for name, expected in (("_sample_bank", "SAMPLEBANK"), ("__init__", "INIT"), ("v2_1", "V21"), ("_", "X"),
                           ("with (odd) name", "WITHODDNAME"), ("a.b", "AB"), ("", "X"), ("\u03c3", "X"),
                           ("d\u03c3_2", "D2")):
        assert ra.part(name) == expected, (name, ra.part(name))
    for relative, base, expected in (("sbitool/diagnostics.py", "sbitool", ("DIAGNOSTICS",)),
                                     ("hpc/dsn/sub_dir/a.b (1).py", "hpc/dsn", ("SUBDIR", "AB1")),
                                     ("tool.py", "", ("TOOL",)), ("a/__init__.py", "", ("A", "INIT"))):
        assert ra.module_parts(relative, base) == expected, (relative, ra.module_parts(relative, base))
    # the entry's example
    assert "XA-DIAGNOSTICS-SAMPLEBANK-01" in codes_of({"s/diagnostics.py": "def _sample_bank(): pass\n"}, ("s/*.py",))
    # the first suffix that is free, on the last part: f2 finds F2 taken by f
    codes = codes_of(TREE, PATTERNS)
    assert [c for c in codes if c.startswith("XA-CORE-")] == ["XA-CORE-MODULE-01", "XA-CORE-F-01", "XA-CORE-F2-01",
                                                              "XA-CORE-F22-01"], codes
    assert "XA-TOOL-FULL-X-01" in codes and "XA-TOOL-FULL-X2-01" in codes
    # one module name in two folders; and two files whose parts are the same
    assert "XA-A-UTIL-MODULE-01" in codes and "XA-B-UTIL-MODULE-01" in codes
    assert codes_of({"s/a_b.py": "", "s/ab.py": ""}, ("s/*.py",)) == ["XA-AB-MODULE-01", "XA-AB-MODULE2-01"]
    # the base is that of the first pattern that matches
    assert codes_of({"s/t/a.py": ""}, ("s/t/*.py", "s/**/*.py")) == ["XA-A-MODULE-01"]
    assert codes_of({"s/t/a.py": ""}, ("s/**/*.py", "s/t/*.py")) == ["XA-T-A-MODULE-01"]
    assert all(re.fullmatch(rc._CODE, code) for code in codes) and len(set(codes)) == len(codes), codes


def test_contract():
    calls = []

    def recorded(path, symbols):
        calls.append((path, symbols))
        return "%016x" % len(calls)

    with tempfile.TemporaryDirectory() as tmp:
        root = make_tree(tmp)
        before = snapshot(root)
        result = ra.adopt_area(root, "XA", PATTERNS, recorded)
        assert snapshot(root) == before, "a file changed"
        expected = []
        for name in ("src/a/util.py", "src/b/util.py", "src/b/with (odd) name.py", "src/core.py", "tool.py"):
            expected += [(name, what, symbols) for _, what, symbols in ra.units_of_source(TREE[name])]
        assert set(result) == {"rows", "unparsed"}
        assert [(row[2], row[1], row[3]) for row in result["rows"]] == expected, result["rows"]
        assert [row[4] for row in result["rows"]] == ["%016x" % (i + 1) for i in range(len(expected))]
        assert calls == [(os.path.join(root, *name.split("/")), symbols) for name, _, symbols in expected], calls
        assert len(result["unparsed"]) == 1, result["unparsed"]
        name, reason = result["unparsed"][0]
        assert name == "src/broken.py" and "invalid syntax" in reason and "line 2" in reason, reason
        # a source that is not UTF-8 text cannot be parsed either
        (Path(tmp) / "src" / "latin.py").write_bytes(b"x = 1\ny = '\xe9'\n")
        again = ra.adopt_area(root, "XA", PATTERNS, made_up)
        assert [n for n, _ in again["unparsed"]] == ["src/broken.py", "src/latin.py"]
        assert "line 2" in again["unparsed"][1][1], again["unparsed"]


def test_round_trip():
    with tempfile.TemporaryDirectory() as tmp:
        result = ra.adopt_area(make_tree(tmp), "XA", PATTERNS, made_up)
    result["unparsed"].append(("src/other  file.py", "a reason | with a pipe"))
    text = ra.table_text("XA", "the sources", "2027-01-02, commit 5b3d3418, decision D-373", "2027-01-02", "C2", result)
    assert text.endswith("\n") and text.isascii()
    lines = text.split("\n")
    headings = [line for line in lines if line.startswith("## ")]
    assert headings == ["## 1. Codes in force", "## 2. History", "## 3. Rewrites without a new revision",
                        "## 4. Retired", "## 5. Not registered"], headings
    for head in ("| Code | What it names | Statement | Where | Fingerprint | Since | Block |",
                 "| Code | Date | Commit | Decision | What changed | Evidence | Results produced with it |",
                 "| Code | Date | Commit | What was rewritten | Evidence that no result changed |",
                 "| Code (last revision) | Retired on | Commit | Decision | What replaced it, or why it went |",
                 "| File | Definition | Why it has no code |"):
        assert lines.count(head) == 1, head
    adopted = "Adopted: 2027-01-02, commit 5b3d3418, decision D-373"
    assert lines.count(adopted) == 1 and lines.index(adopted) < lines.index(headings[0])
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "XA.md"
        path.write_text(text, encoding="utf-8")
        read = rc.read_register(str(path))
    assert read["unreadable"] == [] and read["history"] == {} and read["retired"] == [], read
    assert list(read["in_force"]) == [row[0] for row in result["rows"]]
    for code, what, name, symbols, found in result["rows"]:
        assert read["in_force"][code] == {"names": what, "where": (name, symbols), "fingerprint": found,
                                          "since": "2027-01-02", "block": "C2"}, read["in_force"][code]
    assert any(row[2] == "src/b/with (odd) name.py" for row in result["rows"])
    assert read["unregistered"] == [(name, "*", reason.replace("|", "\\|")) for name, reason in result["unparsed"]]
    statements = [line.split(" | ")[2] for line in lines if line.startswith("| XA-")]
    assert statements == ["not yet stated"] * len(result["rows"])
    for odd in ("a|b.py", "a`b.py"):
        try:
            codes_of({"src/" + odd: ""}, PATTERNS)
        except ValueError as exc:
            assert odd in str(exc), exc
            continue
        raise AssertionError("no ValueError for %r" % odd)


def test_determinism():
    texts = []
    for backwards in (False, False, True):
        with tempfile.TemporaryDirectory() as tmp:
            result = ra.adopt_area(make_tree(tmp, backwards=backwards), "XA", PATTERNS, made_up)
            texts.append(ra.table_text("XA", "the sources", "a", "b", "c", result))
    assert texts[0] == texts[1] == texts[2]
    with tempfile.TemporaryDirectory() as one, tempfile.TemporaryDirectory() as two:
        for tmp, backwards in ((one, False), (two, True)):
            make_tree(tmp, dict(TREE, **{"specs/REGISTER.md": INDEX}), backwards)
            assert run_main(tmp, "--all")[0] == 0
        assert snapshot(one) == snapshot(two)


def test_edge_cases():
    tree = dict(TREE, **{"specs/REGISTER.md": INDEX})
    with tempfile.TemporaryDirectory() as tmp:
        root = make_tree(tmp, tree)
        before = snapshot(root)
        code, said = run_main(root, "--area", "XA", "NONE")                  # one area is there, one is not
        assert code == 2 and "NONE" in said and snapshot(root) == before, (code, said)
        assert run_main(root, "--area", "XB", "XB")[0] == 0
        after = snapshot(root)
        assert set(after) - set(before) == {"specs/register/XB.md"}
        assert all(after[name] == before[name] for name in before)
        assert b"\r" not in after["specs/register/XB.md"]
        code, said = run_main(root, "--area", "XA", "XB")                    # XB exists: XA is not written either
        assert code == 2 and "XB" in said and snapshot(root) == after, (code, said)
        assert run_main(root, "--all")[0] == 0                               # only the area that has none
        last = snapshot(root)
        assert set(last) - set(after) == {"specs/register/XA.md"} and all(last[n] == after[n] for n in after)
        for area in ("XA", "XB"):
            read = rc.read_register(os.path.join(root, "specs", "register", area + ".md"))
            assert read["in_force"] and not read["unreadable"], area
        assert read["in_force"]["XB-TOOL-MODULE-01"]["block"] == "C2"
        assert read["in_force"]["XB-TOOL-MODULE-01"]["since"] == "2027-01-02, 5b3d3418"
        assert "\nAdopted: 2027-01-02, commit 5b3d3418, decision D-373\n" in last["specs/register/XB.md"].decode()
    with tempfile.TemporaryDirectory() as tmp:                               # two areas with one table
        root = make_tree(tmp, dict(tree, **{"specs/REGISTER.md": INDEX.replace("XB.md", "XA.md")}))
        before = snapshot(root)
        assert run_main(root, "--all")[0] == 2 and snapshot(root) == before


def test_byte_order_mark():
    mark = b"\xef\xbb\xbf"
    with tempfile.TemporaryDirectory() as tmp:
        root = make_tree(tmp)
        path = Path(tmp) / "tool.py"

        def adopted():
            return ra.adopt_area(root, "XA", PATTERNS, lambda _path, symbols: "/".join(symbols))

        plain = adopted()
        assert any(row[2] == "tool.py" for row in plain["rows"])
        path.write_bytes(mark + MODULE.encode("utf-8"))
        assert adopted() == plain, "the mark changes the result"
        assert path.read_bytes().startswith(mark)                            # the file itself is left as it is
        # only the mark is left out: what cannot be parsed is listed as before, on the same line
        for body, words in ((b"x = 1\ny = '\xe9'\n", "not UTF-8 text (line 2)"), (b"x = 1\n%y\n", "(line 2)")):
            path.write_bytes(body)
            without = adopted()
            path.write_bytes(mark + body)
            assert adopted() == without and without["unparsed"][-1][0] == "tool.py"
            assert words in without["unparsed"][-1][1], without["unparsed"]


def test_ways_to_start():
    script = str(SPECS / "register_adopt.py")
    top = str(SPECS.parent)
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    with tempfile.TemporaryDirectory() as elsewhere:
        for arguments, folder in (([script, "--help"], elsewhere), (["-I", script, "--help"], elsewhere),
                                  ([os.path.join("specs", "register_adopt.py"), "--help"], top),
                                  (["-m", "specs.register_adopt", "--help"], top),
                                  (["-c", "import specs.register_adopt"], top)):
            done = subprocess.run([sys.executable, "-B"] + arguments, cwd=folder, env=env, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, universal_newlines=True)
            assert done.returncode == 0 and not done.stderr, (arguments, done.returncode, done.stderr)
            assert ("--decision" in done.stdout) == ("--help" in arguments), (arguments, done.stdout)


def test_cannot_be_read():
    with tempfile.TemporaryDirectory() as tmp:
        root = make_tree(tmp, dict(TREE, **{"specs/REGISTER.md": INDEX}))
        before = snapshot(root)
        link = Path(tmp) / "src" / "a" / ".#util.py"                         # as an editor's lock file
        link.symlink_to("nowhere")
        try:
            ra.adopt_area(root, "XA", PATTERNS, made_up)
        except OSError as exc:
            assert ".#util.py" in str(exc), exc
        else:
            raise AssertionError("no OSError for a link that leads nowhere")
        for arguments in (("--area", "XB", "XA"), ("--area", "XA"), ("--all",)):     # XB alone could be written
            code, said = run_main(root, *arguments)
            assert code == 2 and ".#util.py" in said and "Traceback" not in said, (arguments, code, said)
            assert snapshot(root) == before, arguments
        link.unlink()
        # no permission: made up, since the superuser reads every file
        read = ra.register_paths.read_source

        def refused(path):
            if path.endswith("core.py"):
                raise PermissionError(13, "Permission denied", path)
            return read(path)

        with mock.patch.object(ra.register_paths, "read_source", refused):
            code, said = run_main(root, "--area", "XB", "XA")
        assert code == 2 and "core.py" in said and snapshot(root) == before, (code, said)
        assert run_main(root, "--all")[0] == 0                               # the same tree, readable again


def test_not_utf8():
    large = b"x = 1\n" * 20000 + b"y = '\xe9'"
    assert len(large) > 100000
    mark = b"\xef\xbb\xbf"
    for body, line in ((b"\xef", 1), (b"\xef\xbb", 1), (large, 20001), (mark + large, 20001)):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "s.py").write_bytes(body)
            result = ra.adopt_area(tmp, "XA", ("*.py",), made_up)
        expected = {"rows": [], "unparsed": [("s.py", "cannot be parsed: not UTF-8 text (line %d)" % line)]}
        assert result == expected, (len(body), result)


def test_production():
    with tempfile.TemporaryDirectory() as tmp:
        root = make_tree(tmp, dict(TREE, **{"specs/REGISTER.md": INDEX}))
        try:
            rc.fingerprint(os.path.join(root, "tool.py"), ("<module>",))
        except KeyError:
            raise unittest.SkipTest("register_check.fingerprint of this commit does not know <module> (Block 1)")
        with contextlib.redirect_stdout(io.StringIO()):
            assert ra.main(["--root", root, "--all"] + ARGS) == 0
        for area in ("XA", "XB"):
            read = rc.read_register(os.path.join(root, "specs", "register", area + ".md"))
            for code, row in read["in_force"].items():
                name, symbols = row["where"]
                assert row["fingerprint"] == rc.fingerprint(os.path.join(root, name), symbols), code


def test_production_mark():
    with tempfile.TemporaryDirectory() as tmp:
        root = make_tree(tmp, {"tool.py": MODULE, "marked/tool.py": "\ufeff" + MODULE})
        try:
            rc.fingerprint(os.path.join(root, "marked", "tool.py"), ("later",))
        except SyntaxError:
            raise unittest.SkipTest("register_check.fingerprint of this commit does not read a file with the mark (Block 1)")
        plain = ra.adopt_area(root, "XA", ("*.py",), rc.fingerprint)
        marked = ra.adopt_area(root, "XA", ("marked/*.py",), rc.fingerprint)
        assert plain["unparsed"] == marked["unparsed"] == [] and len(plain["rows"]) == len(UNITS)
        assert [row[:2] + row[3:] for row in plain["rows"]] == [row[:2] + row[3:] for row in marked["rows"]]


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
