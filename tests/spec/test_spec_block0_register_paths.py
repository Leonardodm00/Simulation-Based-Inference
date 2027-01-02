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


# ---- amendments 3 and 4 of specs/CODES.md (REG-PATHS-02). They replace two expectations above, written for the base
# commit: names that start with a dot are matched like any other, and a test file is known by its first letters only.

def own_matches(parts, names):
    """Component by component, with a translation of its own for *, ? and [...]."""
    if not parts:
        return not names
    if parts[0] == "**":
        return own_matches(parts[1:], names) or (len(names) > 1 and own_matches(parts, names[1:]))
    regex = re.escape(parts[0]).replace(r"\*", ".*").replace(r"\?", ".").replace(r"\[", "[").replace(r"\]", "]").replace(r"\-", "-")
    return bool(names) and re.fullmatch(regex, names[0], re.S) is not None and own_matches(parts[1:], names[1:])


def own_tree(root, at=()):
    for entry in os.scandir(os.path.join(root, *at)):
        if entry.is_dir(follow_symlinks=False):
            if entry.name not in ("__pycache__", ".git"):
                yield from own_tree(root, at + (entry.name,))
        elif not entry.is_dir():
            yield at + (entry.name,)


@pytest.fixture
def tree(tmp_path):
    root = h.write(tmp_path / "top", {n: "" for n in (
        "a.py", ".h.py", "A.PY", "p/a.py", "p/.h.py", "p/.hid/d.py", "p/q/b.py", "p/q/r/c.py", "p/__pycache__/a.py",
        "p/q/__pycache__/b.py", "p/.git/e.py", ".git/e.py", "p/q/x1.py", "p/q/n.txt", "p/d.py/in.py")})
    h.write(tmp_path, {"out/l.py": ""})
    os.symlink(str(tmp_path / "out"), os.path.join(root, "p", "linked"))
    os.symlink(str(tmp_path / "out" / "l.py"), os.path.join(root, "p", "link.py"))
    os.symlink("nowhere", os.path.join(root, "p", "gone.py"))
    os.symlink(str(tmp_path / "out"), os.path.join(root, "p", "folder.py"))    # a linked folder is no file
    return root


def test_files_of_exact_with_hidden_names_caches_and_links(tree):
    assert rp.files_of(tree, ("p/**/*.py",)) == sorted([
        "p/a.py", "p/.h.py", "p/.hid/d.py", "p/q/b.py", "p/q/r/c.py", "p/q/x1.py", "p/d.py/in.py", "p/link.py", "p/gone.py"])
    assert rp.files_of(tree, ("*.py",)) == [".h.py", "a.py"]
    patterns = ["**/*.py", "p/**/*.py", "p/*.py", "*.py", "*/*.py", "p/*/*.py", "p/**/q/*.py", "p/q/x[0-9].py", "p/?.py",
                "**/q/**/*.py", "a.py", "none/*.py", "p/.*/*.py"]
    own = list(own_tree(tree))
    for chosen in [[p] for p in patterns] + [patterns]:
        expected = sorted({"/".join(n) for n in own if any(own_matches(p.split("/"), n) for p in chosen)})
        assert rp.files_of(tree, chosen) == expected, chosen


def test_files_of_against_glob_on_a_plain_tree(tmp_path):
    import glob
    root = h.write(tmp_path, {n: "" for n in ("a.py", "p/a.py", "p/q/b.py", "p/q/r/c.py", "s/t/u.py", "s/x.txt")})
    for pattern in ("**/*.py", "p/**/*.py", "p/*.py", "*.py", "*/*/*.py", "s/**/u.py"):
        found = {os.path.relpath(f, root).replace(os.sep, "/") for f in glob.glob(os.path.join(root, pattern), recursive=True)}
        assert rp.files_of(root, (pattern,)) == sorted(found)


def test_no_folder_deeper_than_the_pattern_is_entered(tree, monkeypatch):
    real, seen = os.walk, []

    def spy(top, *args, **kwargs):
        for item in real(top, *args, **kwargs):
            seen.append(os.path.relpath(item[0], tree))
            yield item
    monkeypatch.setattr(os, "walk", spy)
    for pattern, depth in (("*.py", 0), ("p/*.py", 1), ("p/*/*.py", 2)):
        del seen[:]
        rp.files_of(tree, (pattern,))
        assert seen and max(0 if s == "." else s.count(os.sep) + 1 for s in seen) == depth


def test_is_test_file_as_corrected():
    """Sec. 2 as amended: "or whose name starts with test_", whatever the ending."""
    assert rp.is_test_file("a/test_notes.md") is True and rp.is_test_file(".test_a.py") is False


# ---- amendment 7 of specs/CODES.md (REG-PATHS-03): read_source, what counts as a file, the components of a pattern.

MARK = b"\xef\xbb\xbf"


def own_text(data):
    data = data[3:] if data[:3] == MARK else data
    return re.sub("\r\n|\r", "\n", data.decode("utf-8"))


@pytest.mark.parametrize("data", [b"", MARK, b"a\r\nb\rc\n\r\n\r\r\nd", MARK + b"x\r", MARK + MARK + b"x\n", b"x" + MARK,
                                  "a\x0cb\x0b\x1c\u0085c\u2028d\x00 \u00e9\U0001f600\r\n".encode("utf-8"), b"y\r" * 70000])
def test_read_source_text(tmp_path, data):
    h.write(tmp_path, {"s.py": data})
    path = str(tmp_path / "s.py")
    assert rp.read_source(path) == own_text(data)
    if data[:3] != MARK:
        with open(path, encoding="utf-8") as handle:
            assert rp.read_source(path) == handle.read()


@pytest.mark.parametrize("data", [b"\xef", b"\xef\xbb", b"\xef\xbb(", MARK + b"\xef\xbb", b"ab\r\nc\xe9\n",
                                  MARK + b"ab\nc\xe9\n", b"x = 1\r\n" * 30000 + b"\xff" + b"y\n" * 9000])
def test_read_source_error_counts_from_the_files_first_byte_of_text(tmp_path, data):
    h.write(tmp_path, {"s.py": data})
    with pytest.raises(UnicodeDecodeError) as caught:
        rp.read_source(str(tmp_path / "s.py"))
    body = data[3:] if data[:3] == MARK else data
    bad = next(i for i in range(len(body)) if body[i] in (0xe9, 0xff) or body[i] == 0xef)     # the first bad sequence
    assert caught.value.object == body and caught.value.start == bad


def test_read_source_of_what_cannot_be_opened(tmp_path):
    os.symlink("nowhere", str(tmp_path / "gone.py"))
    for name in ("gone.py", "none.py"):
        with pytest.raises(OSError):
            rp.read_source(str(tmp_path / name))


def test_what_counts_as_a_file(tmp_path):
    import socket
    root = h.write(tmp_path, {"a/f.py": "", "a/d.py/x.txt": ""})
    os.mkfifo(os.path.join(root, "a", "pipe.py"))
    for name, target in (("l_file.py", "f.py"), ("l_gone.py", "nowhere"), ("l_self.py", "l_self.py"), ("l_pipe.py", "pipe.py"),
                         ("l_null.py", "/dev/null"), ("l_dir.py", "d.py")):
        os.symlink(target, os.path.join(root, "a", name))
    with socket.socket(socket.AF_UNIX) as held:
        here = os.getcwd()
        os.chdir(os.path.join(root, "a"))           # the path of a socket is limited to about 100 characters
        try:
            held.bind("sock.py")
        finally:
            os.chdir(here)
        for pattern in ("a/*.py", "**/*.py", "a/**"):
            assert [n for n in rp.files_of(root, (pattern,)) if n.endswith(".py")] == [
                "a/f.py", "a/l_file.py", "a/l_gone.py", "a/l_self.py"]
        assert rp.files_of(root, ("a/pipe.py", "a/sock.py", "a/l_null.py")) == []


def own_regex(pattern):
    """One regular expression for a whole path; None for a pattern that matches no file."""
    parts = [p for p in pattern.split("/") if p not in ("", ".")]
    if ".." in parts or not parts:
        return None
    out = ""
    for i, part in enumerate(parts):
        last = i == len(parts) - 1
        if part == "**":
            out += "(?:[^/]+/)*" + ("[^/]+" if last else "")
        else:
            out += re.escape(part).replace(r"\*", "[^/]*").replace(r"\?", "[^/]") + ("" if last else "/")
    return re.compile(out, re.S)


def test_patterns_with_dots_empty_components_and_a_last_double_star(tmp_path):
    names = ["s.py", "a/s.py", "a/b/s.py", "a/b/c/s.py", "a/b/c/t.txt", "a/.h/s.py", "b/a/b/t.py", "a/b.py", "a/c.py/s.py"]
    root = h.write(tmp_path, {n: "" for n in names})
    assert rp.files_of(root, ("./a//*.py",)) == rp.files_of(root, ("a/*.py",)) == ["a/b.py", "a/s.py"]
    assert rp.files_of(root, ("a/b.py/**",)) == rp.files_of(root, ("a/../s.py",)) == rp.files_of(root, ("a/*/../*.py",)) == []
    assert rp.files_of(root, ("a/**",)) == sorted(n for n in names if n.startswith("a/"))
    assert rp.files_of(root, ("**",)) == sorted(names) and rp.files_of(root, ("../**", ".", "a/", "a")) == []
    rng, hits = random.Random(7), 0
    for _ in range(3000):
        pattern = "/".join(rng.choice(["**", "**", "*", "a", "b", "c", "b.py", "*.py", "?.py", "s.py", ".", "", ".*", "c.*"]
                                      + [".."] * (rng.random() < .1)) for _ in range(rng.randint(1, 5)))
        regex = own_regex(pattern)
        expected = sorted(n for n in names if regex and regex.fullmatch(n))
        assert rp.files_of(root, (pattern,)) == expected, pattern
        hits += bool(expected)
    assert hits > 500


@pytest.mark.parametrize("pattern,base", [("./src/*.py", "src"), (".//a/./b//c/*.py", "a/b/c"), ("./*.py", ""), ("./a/s.py", "a"),
                                          ("a/**", "a"), ("**", ""), ("a/./[x]/b/*.py", "a"), ("a/s.py/.", "a")])
def test_base_of_with_dots(pattern, base):
    assert rp.base_of(pattern) == base
