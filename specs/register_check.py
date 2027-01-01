#!/usr/bin/env python3
"""Check of the register of identification codes -- Block 5 of specs/POSTTRAIN.md.

specs/REGISTER.md holds every identification code with what it names, where
it lives (a file and one or more symbols) and a fingerprint of that region of
the source. This script recomputes the fingerprints and compares the source
with the register, so that an equation that changed while its code did not is
found by a test.

Words
    code      <AREA>-<OBJECT>-<NN>, e.g. PT-GAP-01; NN is the revision, from 01
    region    the symbols (function, class, or Class.method) of one file that
              the register's column "Where" names for a code
    marker    a comment whose first token is a code; any other occurrence of
              a code in a scanned file is a citation

Run
    python3 specs/register_check.py            exit 0 when nothing is wrong
    python3 specs/register_check.py --print    also print every region's fingerprint
    python3 specs/register_check.py --root DIR --register FILE

The standard library only. Pure ASCII, LF only.
"""

import argparse
import ast
import hashlib
import io
import os
import re
import sys
import tokenize

AREAS = {"PT": ("hpc/posttrain",), "REG": ("specs/register_check.py",)}   # folders or files scanned, per area
DIGITS = 16                                                              # hexadecimal digits of a fingerprint

_CODE = r"[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+-\d\d"
_CODE_RE = re.compile(r"(?<![A-Za-z0-9-])(" + _CODE + r")(?![A-Za-z0-9-])")
_TICK_RE = re.compile(r"`([^`]+)`")


def _split(code):
    """('PT-GAP', 1) from 'PT-GAP-01'."""
    return code[:-3], int(code[-2:])


def _area(code):
    return code.split("-", 1)[0]


def _find_symbol(tree, dotted):
    """The ast node of a module-level function or class, or of Class.method; None if absent."""
    scope = tree.body
    node = None
    for name in dotted.split("."):
        node = next((n for n in scope
                     if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.name == name),
                    None)
        if node is None:
            return None
        scope = node.body
    return node


def _comment_columns(source):
    """{line number: column where that line's comment starts}."""
    columns = {}
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type == tokenize.COMMENT:
            columns[token.start[0]] = token.start[1]
    return columns


def _docstring_lines(node):
    """Line numbers of the docstrings of `node` and of every definition nested in it."""
    lines = set()
    for sub in ast.walk(node):
        if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and sub.body:
            first = sub.body[0]
            if (isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant)
                    and isinstance(first.value.value, str)):
                lines.update(range(first.lineno, first.end_lineno + 1))
    return lines


def _symbol_span(node):
    """(first line, last line) of a definition, its decorators included."""
    return min([node.lineno] + [d.lineno for d in node.decorator_list]), node.end_lineno


def normalised(path, symbols):
    """The text a fingerprint is taken of.

    For each symbol in the order given: its source lines (decorators included)
    with comments removed, docstrings removed (whole lines), every run of
    whitespace collapsed to one space, each line stripped and empty lines
    dropped, joined by newlines; the symbols' texts joined by a newline.
    Built from the source text and line numbers alone, so that it does not
    depend on the Python version. Raises FileNotFoundError or KeyError (the
    missing symbol's name).
    """
    with open(path, encoding="utf-8") as handle:
        source = handle.read()
    tree = ast.parse(source)
    lines = source.split("\n")
    comments = _comment_columns(source)
    texts = []
    for name in symbols:
        node = _find_symbol(tree, name)
        if node is None:
            raise KeyError(name)
        first, last = _symbol_span(node)
        skip = _docstring_lines(node)
        kept = []
        for number in range(first, last + 1):
            if number in skip:
                continue
            line = lines[number - 1]
            if number in comments:
                line = line[:comments[number]]
            line = " ".join(line.split())
            if line:
                kept.append(line)
        texts.append("\n".join(kept))
    return "\n".join(texts)


def fingerprint(path, symbols):
    """The first DIGITS hexadecimal digits of the SHA-256 of normalised(path, symbols)."""
    # REG-FINGERPRINT-01
    return hashlib.sha256(normalised(path, symbols).encode("utf-8")).hexdigest()[:DIGITS]


def _cells(line):
    """The cells of a table row; a pipe written as a backslash and a pipe stays inside its cell."""
    return [cell.strip() for cell in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def read_register(path):
    """The register's three tables.

    Returns {"in_force": {code: {"names", "where": (file, symbols), "fingerprint",
    "since", "block"}}, "history": {stem: [revisions in file order]}, "retired":
    [codes], "unreadable": [rows that could not be read]}. Sections are found by
    their headings "## 1", "## 2" and "## 4"; header, separator and empty rows
    are skipped.
    """
    out = {"in_force": {}, "history": {}, "retired": [], "unreadable": []}
    section = None
    with open(path, encoding="utf-8") as handle:
        for raw in handle:
            line = raw.rstrip("\n")
            if line.startswith("## "):
                section = line[3:4]
                continue
            if section not in ("1", "2", "4") or not line.lstrip().startswith("|"):
                continue
            cells = _cells(line)
            if not any(cells) or set("".join(cells)) <= set("-: ") or cells[0].startswith("Code"):
                continue
            code = cells[0].strip("`")
            if not re.fullmatch(_CODE, code):
                out["unreadable"].append(line)
                continue
            if section == "1":
                ticks = _TICK_RE.findall(cells[3]) if len(cells) == 7 else []
                if len(ticks) < 2 or code in out["in_force"]:
                    out["unreadable"].append(line)
                    continue
                out["in_force"][code] = {"names": cells[1], "where": (ticks[0], tuple(ticks[1:])),
                                         "fingerprint": cells[4].strip("`"), "since": cells[5], "block": cells[6]}
            elif section == "2":
                stem, revision = _split(code)
                out["history"].setdefault(stem, []).append(revision)
            else:
                out["retired"].append(code)
    return out


def _source_files(root, places):
    """The .py files under the folders or files of an area, sorted, relative to root."""
    found = []
    for place in places:
        full = os.path.join(root, place)
        if os.path.isfile(full):
            found.append(place)
        for folder, dirs, names in os.walk(full):
            dirs[:] = sorted(d for d in dirs if d != "__pycache__")
            for name in sorted(names):
                if name.endswith(".py"):
                    found.append(os.path.relpath(os.path.join(folder, name), root).replace(os.sep, "/"))
    return sorted(set(found))


def _occurrences(root, relative, area):
    """(markers, citations) of one file: lists of (code, line number), for codes of `area`."""
    with open(os.path.join(root, relative), encoding="utf-8") as handle:
        source = handle.read()
    markers, marker_at = [], set()
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type == tokenize.COMMENT:
            words = token.string.lstrip("#").split()
            if words:
                head = words[0].rstrip(":")
                if re.fullmatch(_CODE, head) and _area(head) == area:
                    markers.append((head, token.start[0]))
                    marker_at.add((token.start[0], token.string.index(head) + token.start[1]))
    citations = []
    for number, line in enumerate(source.split("\n"), start=1):
        for match in _CODE_RE.finditer(line):
            if _area(match.group(1)) == area and (number, match.start(1)) not in marker_at:
                citations.append((match.group(1), number))
    return markers, citations


def check(root, register="specs/REGISTER.md", areas=None):
    """Every problem found between the source and the register: a list of strings, empty when none.

    A problem is: a region whose fingerprint differs from the register's; a
    code in force without a marker, with more than one, or whose marker is not
    inside its region; a marker of a code that is not in force; a citation of
    a code that is not in the register or of a revision other than the one in
    force (for a retired code: its last); a history that does not run 01, 02,
    ... in order up to the revision in force or retired; a retired code still
    in force; a row of the register that cannot be read; a missing file or
    symbol.
    """
    # REG-CHECK-01
    areas = AREAS if areas is None else areas
    problems = []
    try:
        reg = read_register(os.path.join(root, register))
    except OSError as exc:
        return ["%s: the register cannot be read (%s)" % (register, exc)]
    problems += ["%s: a row cannot be read: %s" % (register, row) for row in reg["unreadable"]]
    in_force = {code: row for code, row in reg["in_force"].items() if _area(code) in areas}
    retired = [code for code in reg["retired"] if _area(code) in areas]
    known = {_split(code)[0]: _split(code)[1] for code in retired}
    known.update({_split(code)[0]: _split(code)[1] for code in in_force})

    spans = {}
    for code, row in sorted(in_force.items()):
        relative, symbols = row["where"]
        path = os.path.join(root, relative)
        try:
            found = fingerprint(path, symbols)
            with open(path, encoding="utf-8") as handle:
                tree = ast.parse(handle.read())
            spans[code] = (relative, [_symbol_span(_find_symbol(tree, name)) for name in symbols])
        except OSError:
            problems.append("%s: its file %s is missing" % (code, relative))
            continue
        except KeyError as exc:
            problems.append("%s: its symbol %s is not in %s" % (code, exc.args[0], relative))
            continue
        except SyntaxError as exc:
            problems.append("%s: its file %s cannot be parsed (%s)" % (code, relative, exc.msg))
            continue
        if found != row["fingerprint"]:
            problems.append("%s: the region %s of %s changed (fingerprint %s, the register has %s): "
                            "raise the revision, or record the rewrite"
                            % (code, ", ".join(symbols), relative, found, row["fingerprint"]))

    marked = {}
    for area in sorted(areas):
        for relative in _source_files(root, areas[area]):
            try:
                markers, citations = _occurrences(root, relative, area)
            except (OSError, SyntaxError, tokenize.TokenError) as exc:
                problems.append("%s: cannot be scanned (%s)" % (relative, exc))
                continue
            for code, number in markers:
                marked.setdefault(code, []).append((relative, number))
                if code not in in_force:
                    problems.append("%s: marked at %s:%d but not in force in the register" % (code, relative, number))
            for code, number in citations:
                stem, revision = _split(code)
                if stem not in known:
                    problems.append("%s: cited at %s:%d but not in the register" % (code, relative, number))
                elif revision != known[stem]:
                    problems.append("%s: cited at %s:%d, but the revision in the register is %02d"
                                    % (code, relative, number, known[stem]))
    for code in sorted(in_force):
        places = marked.get(code, [])
        if len(places) != 1:
            problems.append("%s: %d markers in the source, exactly one is needed%s"
                            % (code, len(places), "" if not places else " (" + ", ".join(
                                "%s:%d" % place for place in places) + ")"))
        elif code in spans:
            relative, ranges = spans[code]
            if places[0][0] != relative or not any(a <= places[0][1] <= b for a, b in ranges):
                problems.append("%s: its marker at %s:%d is outside its region (%s)"
                                % (code, places[0][0], places[0][1], relative))

    for code in sorted(set(in_force) & set(retired)):
        problems.append("%s: retired and still in force" % code)
    stems = [_split(code)[0] for code in in_force]
    for stem in sorted({stem for stem in stems if stems.count(stem) > 1}):
        problems.append("%s: more than one revision in force" % stem)
    stems_in_force = {_split(code)[0] for code in in_force}
    for code in retired:
        if _split(code)[0] in stems_in_force and code not in in_force:
            problems.append("%s: retired, but a revision of it is in force" % code)
    for stem, last in sorted(known.items()):
        if _area(stem) not in areas:
            continue
        revisions = reg["history"].get(stem, [])
        if revisions != list(range(1, last + 1)):
            problems.append("%s: its history reads %s, it must run 01 to %02d in order"
                            % (stem, ", ".join("%02d" % r for r in revisions) or "nothing", last))
    return problems


def main(argv=None):
    parser = argparse.ArgumentParser(description="Compare the source with the register of identification codes.")
    parser.add_argument("--root", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    parser.add_argument("--register", default="specs/REGISTER.md")
    parser.add_argument("--print", dest="show", action="store_true", help="print every region's fingerprint")
    args = parser.parse_args(argv)
    if args.show:
        try:
            for code, row in sorted(read_register(os.path.join(args.root, args.register))["in_force"].items()):
                relative, symbols = row["where"]
                try:
                    print("%s  %s  %s: %s" % (fingerprint(os.path.join(args.root, relative), symbols), code,
                                              relative, ", ".join(symbols)))
                except (OSError, KeyError, SyntaxError) as exc:
                    print("%s  %s  %s: %r" % ("?" * DIGITS, code, relative, exc))
        except OSError as exc:
            print("the register cannot be read: %s" % exc)
    problems = check(args.root, args.register)
    for problem in problems:
        print("PROBLEM  " + problem)
    print("register check: %d problem(s)" % len(problems))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
