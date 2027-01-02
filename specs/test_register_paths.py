"""Smoke test for the register's areas and files -- Block 0 in specs/CODES.md (REG-PATHS-03).

Checks
    test_known_answer    oracle 1: a written index gives the expected areas, in order
    test_reference       oracle 2: files_of, the exact list on a made-up tree with hidden names, __pycache__,
                         .git and links; against glob.glob on a tree without them
    test_old_walk        oracle 2: files_of against revision 03's _source_files, read from the contract commit
    test_read_source     oracle 7: the text of a source file (line ends, the byte order mark, what is not UTF-8)
    test_files_of_names  oracle 7: what counts as a file; the components "." and ".."; "**" as the last component
    test_convergence     skipped: nothing is discretised
    test_invariants      oracle 4: is_test_file and base_of on the entry's cases
    test_contract        oracle 5: cells, escaped pipes included; the types returned
    test_determinism     oracle 6: the same result whatever the order in which the tree was made
    test_edge_cases      oracle 3: each refusal of read_areas by its own case

Run
    python3 specs/test_register_paths.py
        Prints the environment and a PASS / FAIL / ERROR / TODO / SKIP table,
        then the full message of every failure. Exit code 1 if any check
        failed, errored or is still TODO.
    python3 -m pytest specs/test_register_paths.py -q

Standard library only. Pure ASCII, LF only.
"""
from __future__ import annotations

import glob
import os
import platform
import subprocess
import sys
import tempfile
import time
import traceback
import unittest
from pathlib import Path

HERE = str(Path(__file__).resolve().parent)
sys.path.insert(0, HERE)
import register_paths as rp  # noqa: E402

INDEX = """# Register

Some words before the table, with a | pipe | in them.

## Areas

| Area | What it covers | Scanned | Table | Markers |
|---|---|---|---|---|
| XA | the first area | `src/a/**/*.py` | `specs/register/XA.md` | later |
| XB2 | two patterns \\| and a pipe | `src/b/*.py`, `tool.py` | `specs/register/XB2.md` | required |

## Something else

| Area | What it covers | Scanned | Table | Markers |
|---|---|---|---|---|
| XC | not an area: another section | `x/*.py` | `specs/register/XC.md` | later |
"""

TREE = ["src/a/one.py", "src/a/deep/two.py", "src/a/deep/er/three.py", "src/a/notes.txt", "src/a/tests/test_one.py",
        "src/b/four.py", "src/b/sub/five.py", "tool.py", "other.py", "src/a/.hidden/six.py", "src/a/with (odd) name.py"]


def make_tree(tmp, names=TREE):
    for name in names:
        path = Path(tmp) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x = 1\n", encoding="utf-8")
    return str(tmp)


def index_of(text):
    handle = tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8")
    handle.write(text)
    handle.close()
    return handle.name


def refusal(text, *needles):
    try:
        rp.read_areas(index_of(text))
    except ValueError as exc:
        for needle in needles:
            assert needle in str(exc), "%r not in %r" % (needle, str(exc))
        return
    raise AssertionError("no ValueError for %r" % needles[0])


def test_known_answer():
    areas = rp.read_areas(index_of(INDEX))
    assert list(areas) == ["XA", "XB2"], list(areas)                     # the table's order; other sections not read
    assert areas["XA"] == {"covers": "the first area", "patterns": ("src/a/**/*.py",),
                           "table": "specs/register/XA.md", "markers": "later"}, areas["XA"]
    assert areas["XB2"]["patterns"] == ("src/b/*.py", "tool.py") and areas["XB2"]["markers"] == "required"
    assert areas["XB2"]["covers"] == "two patterns \\| and a pipe"


def link(target, name):
    """Make the link `name` to `target`; False where the system makes no links."""
    try:
        os.symlink(target, name)
    except (OSError, NotImplementedError, AttributeError):
        return False
    return True


def odd_tree(tmp):
    """The made-up tree, and in it: a hidden file, __pycache__, .git, a linked folder and file, a dead link."""
    root = make_tree(tmp)
    for name in ("src/a/.dot.py", "src/a/__pycache__/cached.py", "src/a/.git/hook.py", "elsewhere/far.py"):
        path = Path(root) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x = 1\n", encoding="utf-8")
    linked = (link(os.path.join("..", "..", "elsewhere"), os.path.join(root, "src", "a", "linked"))
              and link("one.py", os.path.join(root, "src", "a", "again.py"))
              and link("nowhere.py", os.path.join(root, "src", "a", "dead.py")))
    return root, linked


def test_reference():
    # the exact list: "**" is any depth of folders (none included), "*" stays inside one folder; a name that
    # starts with a dot is matched like any other; __pycache__ and .git are not entered; a linked folder is not
    # followed; a linked file and a link that leads nowhere are files
    with tempfile.TemporaryDirectory() as tmp:
        root, linked = odd_tree(tmp)
        deep = ["src/a/.dot.py", "src/a/.hidden/six.py", "src/a/deep/er/three.py", "src/a/deep/two.py",
                "src/a/one.py", "src/a/tests/test_one.py", "src/a/with (odd) name.py"]    # test files are scanned
        if linked:
            deep = sorted(deep + ["src/a/again.py", "src/a/dead.py"])
        assert rp.files_of(root, ("src/a/**/*.py",)) == deep, (rp.files_of(root, ("src/a/**/*.py",)), deep)
        assert rp.files_of(root, ("src/b/*.py",)) == ["src/b/four.py"]            # src/b/sub/five.py is deeper
        assert rp.files_of(root, ("*.py",)) == ["other.py", "tool.py"]
        assert rp.files_of(root, ("src/*/*.py",)) == sorted(
            [name for name in deep if name.count("/") == 2] + ["src/b/four.py"])
        assert rp.files_of(root, ("src/**",))[:1] == ["src/a/.dot.py"]            # "**" last: every file below
        # two patterns that overlap give each file once; a plain file is a pattern; a missing one gives nothing
        assert rp.files_of(root, ("src/a/**/*.py", "src/a/*.py", "tool.py", "none.py")) == sorted(deep + ["tool.py"])
        assert rp.files_of(root, ("src/a/notes.txt",)) == ["src/a/notes.txt"]
        assert rp.files_of(root, ("SRC/a/*.py",)) == [] or os.path.isdir(os.path.join(root, "SRC"))  # case counts
    # against glob.glob, on a tree without hidden names, __pycache__ and links, where the two must agree
    with tempfile.TemporaryDirectory() as tmp:
        root = make_tree(tmp, [name for name in TREE if "/." not in name])
        for pattern in ("src/a/**/*.py", "src/**/*.py", "src/b/*.py", "*.py", "src/*/*.py", "src/a/one.py", "**/*.py"):
            by_glob = sorted(os.path.relpath(full, root).replace(os.sep, "/")
                             for full in glob.glob(os.path.join(glob.escape(root), *pattern.split("/")), recursive=True)
                             if os.path.isfile(full))
            assert rp.files_of(root, (pattern,)) == by_glob and by_glob, (pattern, rp.files_of(root, (pattern,)), by_glob)


def test_old_walk():
    # revision 03 of the check chose the files of an area with its own _source_files(root, folders): the files a
    # folder gave then are those the pattern <folder>/**/*.py gives now, hidden names, __pycache__ and links included
    top = os.path.dirname(HERE)
    try:
        old = subprocess.run(["git", "-C", top, "show", "f62274bcf84f0a0504f5a57a916f2e8408bebcfb:specs/register_check.py"],
                             capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError) as exc:
        raise unittest.SkipTest("revision 03's file cannot be read from git here (%s)" % type(exc).__name__)
    scope = {"__name__": "register_check_03"}
    exec(compile(old, "register_check_03.py", "exec"), scope)
    with tempfile.TemporaryDirectory() as tmp:
        root, linked = odd_tree(tmp)
        if not linked:
            raise unittest.SkipTest("this system makes no links")
        for folder in ("src", "src/a", "src/b", "src/a/deep", "elsewhere", "missing"):
            was = [name for name in scope["_source_files"](root, (folder,)) if "/.git/" not in name]
            now = rp.files_of(root, (folder + "/**/*.py",))
            assert was == now, (folder, was, now)
        assert "src/a/.dot.py" in rp.files_of(root, ("src/**/*.py",))


def refused(call, *errors):
    try:
        call()
    except errors:
        return True
    return False


def test_read_source():
    with tempfile.TemporaryDirectory() as tmp:
        def put(name, data):
            path = os.path.join(tmp, name)
            with open(path, "wb") as handle:
                handle.write(data)
            return path

        assert rp.read_source(put("a.py", b"x = 1\r\ny = 2\rz = 3\n")) == "x = 1\ny = 2\nz = 3\n"
        assert rp.read_source(put("b.py", b"\xef\xbb\xbfx = 1\n")) == "x = 1\n"          # the mark is left out
        assert rp.read_source(put("c.py", b"\xef\xbb\xbf")) == "" and rp.read_source(put("d.py", b"")) == ""
        assert rp.read_source(put("e.py", b"s = '\xc3\xa9'\n")) == "s = '\u00e9'\n"       # UTF-8 beyond ASCII
        for name, data in (("f.py", b"\xef"), ("g.py", b"\xef\xbb"), ("h.py", b"x = '\xe9'\n")):
            path = put(name, data)
            assert refused(lambda: rp.read_source(path), UnicodeDecodeError), name
        # the error says where in the whole file it is, also in a file read in more than one piece by open()
        big = b"\xef\xbb\xbf" + b"a = 1\n" * 30000 + b"b = '\xe9'\n"
        path = put("i.py", big)
        try:
            rp.read_source(path)
        except UnicodeDecodeError as exc:
            assert exc.object == big[3:] and exc.object[:exc.start].count(b"\n") == 30000
        else:
            raise AssertionError("a byte that is not UTF-8 must raise UnicodeDecodeError")
        assert refused(lambda: rp.read_source(os.path.join(tmp, "missing.py")), OSError)
        if link("nowhere.py", os.path.join(tmp, "dead.py")):
            assert refused(lambda: rp.read_source(os.path.join(tmp, "dead.py")), OSError)
    # on every file of the areas of this repository: the text open(path, encoding="utf-8").read() gives
    top = os.path.dirname(HERE)
    index = os.path.join(top, "specs", "REGISTER.md")
    if os.path.isfile(index):
        compared = 0
        for entry in rp.read_areas(index).values():
            for relative in rp.files_of(top, entry["patterns"]):
                full = os.path.join(top, *relative.split("/"))
                try:
                    with open(full, encoding="utf-8") as handle:
                        expected = handle.read()
                except (OSError, UnicodeDecodeError):
                    continue
                if not expected.startswith("\ufeff"):
                    assert rp.read_source(full) == expected, relative
                    compared += 1
        assert compared > 0


def test_files_of_names():
    with tempfile.TemporaryDirectory() as tmp:
        root = make_tree(tmp)
        plain = rp.files_of(root, ("src/a/*.py",))
        assert plain == ["src/a/one.py", "src/a/with (odd) name.py"], plain
        # "." and empty components are left out, in files_of and in base_of
        assert rp.files_of(root, ("./src//a/./*.py",)) == plain
        assert rp.base_of("./src//a/*.py") == "src/a" and rp.base_of("./*.py") == "" and rp.base_of("src/a/*.py") == "src/a"
        # a pattern with a component ".." matches no file
        assert rp.files_of(root, ("src/a/../b/*.py",)) == [] and rp.files_of(root, ("src/../tool.py",)) == []
        # "**" as the last component stands for one or more names
        assert rp.files_of(root, ("src/b/**",)) == ["src/b/four.py", "src/b/sub/five.py"]
        assert rp.files_of(root, ("src/a/one.py/**",)) == []
        # a named pipe is not a file; a link that leads nowhere is one
        if hasattr(os, "mkfifo") and not refused(lambda: os.mkfifo(os.path.join(root, "src", "b", "pipe.py")), OSError):
            assert rp.files_of(root, ("src/b/*.py",)) == ["src/b/four.py"]
        if link("nowhere.py", os.path.join(root, "src", "b", "dead.py")):
            assert rp.files_of(root, ("src/b/*.py",)) == ["src/b/dead.py", "src/b/four.py"]
        # the folder a pattern names before its first wildcard is entered whatever it is; below it a linked
        # folder is not followed
        if link("a", os.path.join(root, "src", "linked")):
            assert rp.files_of(root, ("src/linked/*.py",)) == [name.replace("src/a/", "src/linked/") for name in plain]
            assert not [name for name in rp.files_of(root, ("src/**/*.py",)) if name.startswith("src/linked/")]


def test_convergence():
    raise unittest.SkipTest("nothing is discretised")


def test_invariants():
    for name, expected in (("sbitool/tests/test_a.py", True), ("sbitool/tests/helper.py", True),
                           ("sbitool/test_a.py", True), ("test_a.py", True), ("sbitool/a_test.py", False),
                           ("sbitool/testing/a.py", False), ("tests.py", False), ("sbitool/latest/a.py", False)):
        assert rp.is_test_file(name) is expected, name
    for pattern, expected in (("sbitool/**/*.py", "sbitool"), ("hpc/*.py", "hpc"), ("*.py", ""),
                              ("specs/register_check.py", "specs"), ("hpc/pipeline/**/*.py", "hpc/pipeline"),
                              ("a/b*/c/*.py", "a"), ("tool.py", "")):
        assert rp.base_of(pattern) == expected, (pattern, rp.base_of(pattern))


def test_contract():
    assert rp.cells("| a | b \\| c |  | d |") == ["a", "b \\| c", "", "d"]
    assert rp.cells("  |---|---|  ") == ["---", "---"]
    assert rp.cells("no pipes") == ["no pipes"]
    areas = rp.read_areas(index_of(INDEX))
    assert isinstance(areas, dict) and all(isinstance(v["patterns"], tuple) for v in areas.values())
    assert rp.MODES == ("required", "later") and rp.AREA_RE.fullmatch("XB2") and not rp.AREA_RE.fullmatch("2X")
    with tempfile.TemporaryDirectory() as tmp:
        found = rp.files_of(make_tree(tmp), ("src/**/*.py",))
        assert isinstance(found, list) and all(isinstance(f, str) and "\\" not in f for f in found)
        assert "src/a/with (odd) name.py" in found


def test_determinism():
    with tempfile.TemporaryDirectory() as one, tempfile.TemporaryDirectory() as two:
        a = rp.files_of(make_tree(one), ("src/**/*.py", "*.py"))
        b = rp.files_of(make_tree(two, list(reversed(TREE))), ("*.py", "src/**/*.py"))
        assert a == b == sorted(a) and len(a) == len(set(a)), (a, b)
    # a folder whose own name holds a wildcard character is taken literally
    with tempfile.TemporaryDirectory() as tmp:
        root = make_tree(os.path.join(tmp, "odd[1]root"))
        assert rp.files_of(root, ("*.py",)) == ["other.py", "tool.py"]


def test_edge_cases():
    head = "## Areas\n\n| Area | What it covers | Scanned | Table | Markers |\n|---|---|---|---|---|\n"
    good = "| XA | words | `a/*.py` | `specs/register/XA.md` | later |\n"
    assert list(rp.read_areas(index_of(head + good))) == ["XA"]
    refusal("# no areas here\n\n" + good, "no heading '## Areas'")
    refusal(head, "no area under the heading")
    refusal(head + "| XA | words | `a/*.py` | `specs/register/XA.md` |\n", "4 cells", "line 5")
    refusal(head + "| xa | words | `a/*.py` | `specs/register/XA.md` | later |\n", "'xa'", "not the name of an area")
    refusal(head + good + good, "XA comes twice", "line 6")
    refusal(head + "| XA | words | a/*.py | `specs/register/XA.md` | later |\n", "names no pattern")
    refusal(head + "| XA | words | `a/*.py` | specs/register/XA.md | later |\n", "must name one table")
    refusal(head + "| XA | words | `a/*.py` | `one.md`, `two.md` | later |\n", "must name one table")
    refusal(head + "| XA | words | `a/*.py` | `specs/register/XA.md` | sometimes |\n", "'sometimes'", "required, later")
    try:
        rp.read_areas("/nonexistent/REGISTER.md")
    except FileNotFoundError:
        pass
    else:
        raise AssertionError("a missing index must raise FileNotFoundError")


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
