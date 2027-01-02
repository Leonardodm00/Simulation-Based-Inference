"""Block 3 of specs/CODES.md: this repository's own index and tables against an own count and an own fingerprint.

The counts are those specs/CODES.md states for the block's commit. A later
commit that registers new codes changes them: the numbers then follow the
specification.
"""
import collections
import glob
import io
import os
import re
import tokenize

import pytest
import register_helpers as h

AREAS = collections.OrderedDict([              # sec. 3: folder, recursive, files, codes
    ("TOOL", ("sbitool", True, 35, 609)), ("PIPE", ("hpc/pipeline", True, 72, 1355)),
    ("JOINT", ("hpc/joint", True, 68, 920)), ("DSN", ("hpc/dsn", True, 99, 1206)), ("HPC", ("hpc", False, 46, 626)),
    ("ROOT", ("", False, 5, 99))])
REG_FILES = ["specs/register_adopt.py", "specs/register_check.py", "specs/register_paths.py"]


def sources(area):
    """The area's source files, from an own walk."""
    folder, deep, _, _ = AREAS[area]
    out = []
    for at, folders, names in os.walk(os.path.join(h.REPO, folder)):
        folders[:] = [f for f in folders if not f.startswith(".")] if deep else []
        for name in names:
            path = os.path.relpath(os.path.join(at, name), h.REPO).replace(os.sep, "/")
            if name.endswith(".py") and not name.startswith((".", "test_")) and "tests" not in path.split("/")[:-1]:
                out.append(path)
    return sorted(out)


def read(path):
    with open(os.path.join(h.REPO, path), encoding="utf-8") as handle:
        return handle.read()


def tables(area):
    return h.own_table(os.path.join(h.REPO, "specs", "register", area + ".md"))


@pytest.mark.parametrize("area", AREAS)
def test_codes_symbols_and_fingerprints(area):
    codes, listed = tables(area)
    files = sources(area)
    assert len(files) == AREAS[area][2] and len(codes) == AREAS[area][3]
    assert listed == ([("Inference_object.py", "*")] if area == "ROOT" else [])
    by_file = collections.defaultdict(list)
    for code, (path, symbols, found) in codes.items():         # in the table's order
        assert re.fullmatch(area + r"(-[A-Z0-9]+)+-01", code) and len(symbols) == 1
        by_file[path].append((symbols[0], found))
    assert list(by_file) == [f for f in files if (f, "*") not in listed]
    for path, rows in by_file.items():
        own = h.Own(read(path))
        assert [symbol for symbol, _ in rows] == h.own_symbols(read(path))
        for symbol, found in rows:
            assert own.fingerprint([symbol]) == found, (path, symbol)
        numbers = sorted(i for symbol, _ in rows for i in own.lines_of(symbol))
        assert numbers == list(range(1, len(own.lines) + 1)), path


def test_reg():
    codes, listed = tables("REG")
    assert sorted(codes) == ["REG-ADOPT-01", "REG-CHECK-04", "REG-FINGERPRINT-03", "REG-NAMING-01", "REG-PATHS-01"]
    assert listed == []
    markers, lines = [], collections.defaultdict(list)
    for path in REG_FILES:
        for token in tokenize.generate_tokens(io.StringIO(read(path)).readline):
            if token.type == tokenize.COMMENT and token.string.lstrip("# ").split(" ")[0] in codes:
                markers.append((token.string.lstrip("# ").split(" ")[0], path, token.start[0]))
    assert sorted(m[0] for m in markers) == sorted(codes)
    for code, (path, symbols, found) in codes.items():
        own = h.Own(read(path))
        assert own.fingerprint(symbols) == found, code
        region = [i for symbol in symbols for i in own.lines_of(symbol)]
        assert [m[2] in region for m in markers if m[:2] == (code, path)] == [True]
        lines[path] += region
    for path in REG_FILES:
        assert sorted(lines[path]) == list(range(1, len(h.Own(read(path)).lines) + 1))
    text = read("specs/register/REG.md")
    history = re.findall(r"^\| (REG-[A-Z]+)-(\d\d) \|", text[text.index("## 2"):text.index("## 3")], re.M)
    for code in codes:
        assert [int(r) for s, r in history if s == code[:-3]] == list(range(1, int(code[-2:]) + 1))


def test_generated_tables_are_reproduced(tmp_path):
    """The generator gives the six tables again, byte for byte (about a minute)."""
    import shutil
    import register_adopt
    for area in AREAS:
        for path in sources(area):
            os.makedirs(os.path.dirname(str(tmp_path / path)), exist_ok=True)
            shutil.copyfile(os.path.join(h.REPO, path), str(tmp_path / path))
    h.write(tmp_path, {"specs/REGISTER.md": read("specs/REGISTER.md")})
    assert register_adopt.main(["--root", str(tmp_path), "--date", "2027-01-02", "--commit", "5b3d3418", "--decision",
                                "D-373", "--block", "C2", "--area"] + list(AREAS)) == 0
    for area in AREAS:
        name = "specs/register/%s.md" % area
        made, kept = (open(os.path.join(str(top), name), encoding="utf-8").read() for top in (tmp_path, h.REPO))
        if area == "ROOT":      # sec. 4: the words of a * row are those of the Python that wrote the table
            made, kept = (re.sub(r"(`\*` \| ).*", r"\1", text) for text in (made, kept))
        assert made == kept, area


def test_index_is_ascii_and_lists_the_areas():
    text = read("specs/REGISTER.md")
    rows = [h.own_cells(line) for line in text[text.index("## Areas"):].split("\n") if line.startswith("| ")][1:]
    assert [(r[0], r[4]) for r in rows] == [(a, "later") for a in AREAS] + [("REG", "required")]
    for path in REG_FILES + [p.replace("register_", "test_register_") for p in REG_FILES]:
        data = open(os.path.join(h.REPO, path), "rb").read()
        data.decode("ascii")
        assert b"\r" not in data
    assert glob.glob(os.path.join(h.REPO, "specs", "register", "*.md")).__len__() == 7


# ---- amendments 3 to 6 of specs/CODES.md. test_reg above holds the revisions of the base commit.

def test_reg_codes_in_force_after_amendment_6():
    codes, listed = tables("REG")
    assert sorted(codes) == ["REG-ADOPT-02", "REG-CHECK-05", "REG-FINGERPRINT-03", "REG-NAMING-01", "REG-PATHS-02"]
    assert listed == []
    markers, lines = [], collections.defaultdict(list)
    for path in REG_FILES:
        for token in tokenize.generate_tokens(io.StringIO(read(path)).readline):
            head = token.string.lstrip("# ").split(" ")[0]
            if token.type == tokenize.COMMENT and re.fullmatch(r"REG(-[A-Z0-9]+)+-\d\d", head):
                markers.append((head, path, token.start[0]))
    assert sorted(m[0] for m in markers) == sorted(codes)
    for code, (path, symbols, found) in codes.items():
        own = h.Own(read(path))
        assert own.fingerprint(symbols) == found, code
        region = [i for symbol in symbols for i in own.lines_of(symbol)]
        assert [m[2] in region for m in markers if m[:2] == (code, path)] == [True]
        lines[path] += region
    for path in REG_FILES:                       # no line of the three files is in no region, and none in two
        assert sorted(lines[path]) == list(range(1, len(h.Own(read(path)).lines) + 1))
    text = read("specs/register/REG.md")
    history = re.findall(r"^\| (REG-[A-Z]+)-(\d\d) \|", text[text.index("## 2"):text.index("## 3")], re.M)
    for code in codes:
        assert [int(r) for s, r in history if s == code[:-3]] == list(range(1, int(code[-2:]) + 1))


def test_what_the_index_says_it_leaves_out():
    """The counts in the index's prose, by an own walk."""
    text = " ".join(read("specs/REGISTER.md").split())
    said = {"scripts": int(re.search(r"job scripts \((\d+) files\)", text).group(1)),
            "docs": int(re.search(r"under `docs/` \((\d+)\)", text).group(1)),
            "tests": int(re.search(r"`test_`: (\d+) in the areas' folders", text).group(1))}
    found = collections.Counter()
    for at, folders, names in os.walk(h.REPO):
        folders[:] = [f for f in folders if f != ".git"]
        for name in names:
            path = os.path.relpath(os.path.join(at, name), h.REPO).replace(os.sep, "/")
            if name.endswith((".sh", ".pbs", ".slurm", ".qsub", ".sbatch")):
                found["scripts"] += 1
            elif name.endswith(".py") and path.startswith("docs/"):
                found["docs"] += 1
            elif name.endswith(".py") and path.split("/")[0] in ("hpc", "sbitool") or path.startswith("test_"):
                found["tests"] += name.startswith("test_") or "tests" in path.split("/")[:-1]
    assert dict(found) == said


# ---- amendment 7 of specs/CODES.md. The revisions are read in the specification, so that the next one needs no new test.

def reg_codes_of_the_spec():
    """The codes the items "Identification codes" of sec. 5 give first: those in force."""
    items = re.findall(r"- Identification codes: (.*?)(?:\(marked|\(all of)", " ".join(read("specs/CODES.md").split()))
    return sorted(code for item in items for code in re.findall(r"REG-[A-Z]+-\d\d", item))


def test_reg_codes_in_force_are_those_of_the_spec():
    codes, listed = tables("REG")
    expected = reg_codes_of_the_spec()
    assert len(expected) == 5 and sorted(codes) == expected and listed == []
    markers, lines = [], collections.defaultdict(list)
    for path in REG_FILES:
        for token in tokenize.generate_tokens(io.StringIO(read(path)).readline):
            head = token.string.lstrip("# ").split(" ")[0]
            if token.type == tokenize.COMMENT and re.fullmatch(r"REG(-[A-Z0-9]+)+-\d\d", head):
                markers.append((head, path, token.start[0]))
    assert sorted(m[0] for m in markers) == expected
    for code, (path, symbols, found) in codes.items():
        own = h.Own(read(path))
        assert own.fingerprint(symbols) == found, code
        region = [i for symbol in symbols for i in own.lines_of(symbol)]
        assert [m[2] in region for m in markers if m[:2] == (code, path)] == [True]
        lines[path] += region
    for path in REG_FILES:                       # no line of the three files is in no region, and none in two
        assert sorted(lines[path]) == list(range(1, len(h.Own(read(path)).lines) + 1))


def test_the_row_of_the_fingerprint_says_where_the_reader_is():
    """Section 1 of REG's table: the code said to hold `_Source` is the one in force whose region holds it."""
    text = read("specs/register/REG.md")
    said = re.search(r"`_Source`\) is under (REG-CHECK-\d\d)", text[text.index("## 1"):text.index("## 2")]).group(1)
    holder, = [code for code, (_, symbols, _) in tables("REG")[0].items() if "_Source" in symbols]
    assert said == holder


def test_the_source_files_are_read_in_one_way():
    """Sec. 4: the check and the generator read a source file with read_source, and in no other way."""
    import register_adopt
    import register_check
    import register_paths
    assert register_check.register_paths is register_paths is register_adopt.register_paths
    opened = {path: len(re.findall(r"(?<![\w.])open\(", "\n".join(h.Own(read(path)).clean))) for path in REG_FILES}
    # the table read by the check; the table written by the generator; the index and a source file in register_paths
    assert opened == {"specs/register_check.py": 1, "specs/register_adopt.py": 1, "specs/register_paths.py": 2}
