"""Block 0 of specs/CODES.md, tested from the specification."""
import os
import random
import re

import pytest
import register_helpers as h
import register_paths as rp

HEAD = "# x\n\n## Areas\n\n| Area | What it covers | Scanned | Table | Markers |\n|---|---|---|---|---|\n"
GOOD = "| XB | b \\| c | `b/*.py`, `c/**/*.py` | `t/B.md` | later |\n| XA | a | `*.py` | `t/A.md` | required |\n"


def test_cells():
    assert rp.cells("  | a | b \\| c |  | d |  ") == ["a", "b \\| c", "", "d"]


def test_read_areas_exact_and_ordered(tmp_path):
    h.write(tmp_path, {"R.md": HEAD + GOOD + "\n## Other\n\n| not | read |\n"})
    got = rp.read_areas(str(tmp_path / "R.md"))
    assert got == {"XB": {"covers": "b \\| c", "patterns": ("b/*.py", "c/**/*.py"), "table": "t/B.md", "markers": "later"},
                   "XA": {"covers": "a", "patterns": ("*.py",), "table": "t/A.md", "markers": "required"}}
    assert list(got) == ["XB", "XA"]


@pytest.mark.parametrize("row", [
    "| XC | c | `c.py` | `t/C.md` |", "| XC | c | `c.py` | `t/C.md` | later | more |",
    "| xc | c | `c.py` | `t/C.md` | later |", "| X-C | c | `c.py` | `t/C.md` | later |",
    "| XA | c | `c.py` | `t/C.md` | later |", "| XC | c | c.py | `t/C.md` | later |",
    "| XC | c | `c.py` | t/C.md | later |", "| XC | c | `c.py` | `t/C.md` | maybe |",
    "| XC | c | `c.py` | `t/C.md` | |"])
def test_read_areas_errors_name_the_line(tmp_path, row):
    h.write(tmp_path, {"R.md": HEAD + GOOD + row + "\n"})
    with pytest.raises(ValueError, match="line 9"):
        rp.read_areas(str(tmp_path / "R.md"))


@pytest.mark.parametrize("text", ["# x\n", HEAD, "## Area\n" + GOOD])
def test_read_areas_empty(tmp_path, text):
    h.write(tmp_path, {"R.md": text})
    with pytest.raises(ValueError):
        rp.read_areas(str(tmp_path / "R.md"))


def own_match(relative, pattern):
    regex = ""
    parts = pattern.split("/")
    for i, part in enumerate(parts):
        if part == "**":
            regex += r"(?:[^/.][^/]*/)*"
        else:
            piece = re.escape(part).replace(r"\*", "[^/]*").replace(r"\?", "[^/]")
            regex += ("(?![.])" if part[0] in "*?" else "") + piece + ("/" if i < len(parts) - 1 else "")
    return re.fullmatch(regex, relative) is not None


def test_files_of_against_an_own_walk(tmp_path):
    names = ["a.py", "b.txt", "p/a.py", "p/q/b.py", "p/q/r/c.py", "p/.hid/d.py", ".git/e.py", "p/q/x1.py",
             "p/q/x22.py", "z (old).py", "p[1]/k.py", "p/tests/test_a.py"]
    patterns = ["**/*.py", "p/**/*.py", "p/*.py", "*.py", "p/q/x?.py", "a.py", "missing/*.py"]
    lists = []
    for turn in range(3):
        root = tmp_path / ("t[%d]" % turn)            # the root itself holds glob characters
        random.Random(turn).shuffle(names)
        h.write(root, {n: "" for n in names})
        os.makedirs(str(root / "p" / "folder.py"))     # a folder is not a file
        for chosen in [(p,) for p in patterns] + [tuple(patterns)]:
            expected = sorted({n for n in names if any(own_match(n, p) for p in chosen)})
            assert rp.files_of(str(root), chosen) == expected
        lists.append(rp.files_of(str(root), tuple(patterns)))
    assert lists[0] == lists[1] == lists[2]


@pytest.mark.parametrize("name,expected", [
    ("tests/a.py", True), ("a/tests/b/c.py", True), ("test_a.py", True), ("a/test_b.py", True),
    ("a/mytests/b.py", False), ("smoke_test_a.py", False), ("tests.py", False), ("a/testing.py", False),
    ("test_a/b.py", False), ("a/tests", False)])
def test_is_test_file(name, expected):
    assert rp.is_test_file(name) is expected


def test_is_test_file_needs_the_py_ending():
    """Sec. 2: a file "named test_*.py"."""
    assert rp.is_test_file("a/test_notes.md") is False


@pytest.mark.parametrize("pattern,expected", [
    ("sbitool/**/*.py", "sbitool"), ("hpc/*.py", "hpc"), ("*.py", ""), ("specs/register_check.py", "specs"),
    ("a/b?/c/*.py", "a"), ("a/b/[xy]/d.py", "a/b"), ("a/b/c.py", "a/b"), ("**/*.py", "")])
def test_base_of(pattern, expected):
    assert rp.base_of(pattern) == expected
