#!/usr/bin/env python3
"""Check of the register of identification codes -- Block 5 of specs/POSTTRAIN.md.

specs/REGISTER.md holds every identification code with what it names, where
it lives (a file and one or more symbols) and a fingerprint of that region of
the source. This script recomputes the fingerprints and compares the source
with the register, so that an equation that changed while its code did not is
found by a test.

Words
    code      <AREA>-<OBJECT>-<NN>, e.g. PT-GAP-01; NN is the revision, from 01
    region    the symbols of one file that the register's column "Where" names
              for a code: module-level functions, classes and assigned names
              (constants), or Class.method, or Class.NAME
    marker    a comment whose first token is a code; any other occurrence of
              a code in a scanned file is a citation
    definition  a function, a class or an assigned name that is a statement of
              a module or of a class body; each must lie in a region, or be
              listed in the register's sec. 5 ("Not registered")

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


def _assigns(node, name):
    """True when `node` is an assignment to the plain name `name`."""
    if isinstance(node, ast.Assign):
        return any(isinstance(t, ast.Name) and t.id == name for t in node.targets)
    return isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.target.id == name


def _find_symbol(tree, dotted):
    """The ast node of a module-level function, class or assigned name, or of
    Class.method (or Class.NAME); None if absent."""
    scope = tree.body
    node = None
    names = dotted.split(".")
    for position, name in enumerate(names):
        node = next((n for n in scope
                     if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.name == name),
                    None)
        if node is None and position == len(names) - 1:
            node = next((n for n in scope if _assigns(n, name)), None)
        if node is None:
            return None
        scope = getattr(node, "body", [])
    return node


def _scan_tokens(source):
    """({line: column where its comment starts}, {line: block-nesting depth of the line}).

    The depth is the tokenizer's: it rises at an INDENT and falls at a DEDENT,
    whatever the width of the indentation. A physical line on which no token
    starts (inside a string that spans lines) has no entry.
    """
    comments, depths, depth = {}, {}, 0
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type == tokenize.INDENT:
            depth += 1
        elif token.type == tokenize.DEDENT:
            depth -= 1
        elif token.type == tokenize.COMMENT:
            comments[token.start[0]] = token.start[1]
        elif token.type not in (tokenize.NL, tokenize.NEWLINE, tokenize.ENDMARKER):
            depths.setdefault(token.start[0], depth)
    return comments, depths


def _docstring_cuts(node, lines):
    """{line number: [(first column, end column)]}, in characters, of the docstrings of
    `node` and of every definition nested in it (ast gives the columns in UTF-8 bytes)."""
    cuts = {}

    def column(number, offset):
        return len(lines[number - 1].encode("utf-8")[:offset].decode("utf-8"))

    for sub in ast.walk(node):
        if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and sub.body:
            first = sub.body[0]
            if (isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant)
                    and isinstance(first.value.value, str)):
                for number in range(first.lineno, first.end_lineno + 1):
                    start = column(number, first.col_offset) if number == first.lineno else 0
                    end = (column(number, first.end_col_offset) if number == first.end_lineno
                           else len(lines[number - 1]))
                    cuts.setdefault(number, []).append((start, end))
    return cuts


def _symbol_span(node):
    """(first line, last line) of a definition or an assignment, decorators included."""
    return min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", [])]), node.end_lineno


def normalised(path, symbols):
    """The text a fingerprint is taken of.

    For each symbol in the order given: its source lines (decorators included)
    with comments removed and docstrings cut out exactly, every run of
    whitespace inside a line collapsed to one space, each line stripped and
    empty lines dropped; each kept line is prefixed by four spaces per level of
    block nesting below the symbol's first line, so that a body re-indented
    consistently gives the same text and a statement moved into or out of a
    loop or a branch does not; the lines joined by newlines; the symbols'
    texts joined by a newline. Built from the source text, its tokens and line
    numbers alone, so that it does not depend on the Python version. Raises
    FileNotFoundError or KeyError (the missing symbol's name).
    """
    with open(path, encoding="utf-8") as handle:
        source = handle.read()
    tree = ast.parse(source)
    lines = source.split("\n")
    comments, depths = _scan_tokens(source)
    texts = []
    for name in symbols:
        node = _find_symbol(tree, name)
        if node is None:
            raise KeyError(name)
        first, last = _symbol_span(node)
        cuts = _docstring_cuts(node, lines)
        base = depth = depths.get(first, 0)
        kept = []
        for number in range(first, last + 1):
            depth = depths.get(number, depth)
            line = lines[number - 1]
            if number in comments:
                line = line[:comments[number]]
            for start, end in sorted(cuts.get(number, []), reverse=True):
                line = line[:start] + " " + line[end:]
            line = " ".join(line.split())
            if line:
                kept.append("    " * max(depth - base, 0) + line)
        texts.append("\n".join(kept))
    return "\n".join(texts)


def fingerprint(path, symbols):
    """The first DIGITS hexadecimal digits of the SHA-256 of normalised(path, symbols)."""
    # REG-FINGERPRINT-02
    return hashlib.sha256(normalised(path, symbols).encode("utf-8")).hexdigest()[:DIGITS]


def _cells(line):
    """The cells of a table row; a pipe written as a backslash and a pipe stays inside its cell."""
    return [cell.strip() for cell in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def read_register(path):
    """The register's tables.

    Returns {"in_force": {code: {"names", "where": (file, symbols), "fingerprint",
    "since", "block"}}, "history": {stem: [revisions in file order]}, "retired":
    [codes], "unregistered": [(file, definition, reason)], "unreadable": [rows
    that could not be read]}. Sections are found by their headings "## 1",
    "## 2", "## 4" and "## 5"; header, separator and empty rows are skipped.
    """
    out = {"in_force": {}, "history": {}, "retired": [], "unregistered": [], "unreadable": []}
    section = None
    with open(path, encoding="utf-8") as handle:
        for raw in handle:
            line = raw.rstrip("\n")
            if line.startswith("## "):
                section = line[3:4]
                continue
            if section not in ("1", "2", "4", "5") or not line.lstrip().startswith("|"):
                continue
            cells = _cells(line)
            if not any(cells) or set("".join(cells)) <= set("-: ") or cells[0].startswith("File" if section == "5" else "Code"):
                continue
            if section == "5":  # `file` | `definition` | why it has no code
                ticks = [_TICK_RE.fullmatch(cell) for cell in cells[:2]]
                if len(cells) != 3 or not all(ticks):
                    out["unreadable"].append(line)
                else:
                    out["unregistered"].append((ticks[0].group(1), ticks[1].group(1), cells[2]))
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


def _definitions(tree):
    """Every definition of a module, in source order: [(name, first line, last line)].

    A definition is a function, a class or an assigned name that is a statement
    of the module (also inside an if, try, with, for, while or match there) or
    of a class body; a member's name is Class.member. What is inside a function
    belongs to that function.
    """
    found = []

    def visit(body, prefix):
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                found.append((prefix + node.name,) + _symbol_span(node))
                if isinstance(node, ast.ClassDef):
                    visit(node.body, prefix + node.name + ".")
            elif isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                for target in targets:
                    for leaf in ast.walk(target):
                        if isinstance(leaf, ast.Name) and isinstance(leaf.ctx, ast.Store):
                            found.append((prefix + leaf.id, node.lineno, node.end_lineno))
            else:
                for field in ("body", "orelse", "finalbody"):
                    inner = getattr(node, field, None)
                    if isinstance(inner, list):
                        visit(inner, prefix)
                for branch in list(getattr(node, "handlers", [])) + list(getattr(node, "cases", [])):
                    visit(branch.body, prefix)

    visit(tree.body, "")
    return found


def _is_test_file(relative):
    """True for a file in a folder named tests, or named test_*.py: it holds citations, no equation."""
    parts = relative.split("/")
    return "tests" in parts[:-1] or parts[-1].startswith("test_")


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


def _foreign(root, relative, areas, own):
    """(citations, strangers) of one file, beyond what its own areas look for: lists of (code, line number).

    `own` are the areas the file is scanned for. A citation here is any
    occurrence, also at the head of a comment, of a code of another scanned
    area; a stranger is a comment that begins with a word of the form of a
    code whose area is not scanned at all.
    """
    with open(os.path.join(root, relative), encoding="utf-8") as handle:
        source = handle.read()
    strangers = []
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type == tokenize.COMMENT:
            words = token.string.lstrip("#").split()
            if words:
                head = words[0].rstrip(":")
                if re.fullmatch(_CODE, head) and _area(head) not in areas:
                    strangers.append((head, token.start[0]))
    citations = []
    for number, line in enumerate(source.split("\n"), start=1):
        for match in _CODE_RE.finditer(line):
            if _area(match.group(1)) in areas and _area(match.group(1)) not in own:
                citations.append((match.group(1), number))
    return citations, strangers


def check(root, register="specs/REGISTER.md", areas=None):
    """Every problem found between the source and the register: a list of strings, empty when none.

    A problem is: a region whose fingerprint differs from the register's; a
    code in force without a marker, with more than one, or whose marker is not
    inside its region; a marker of a code that is not in force; a citation of
    a code that is not in the register or of a revision other than the one in
    force (for a retired code: its last); a history that does not run 01, 02,
    ... in order up to the revision in force or retired; a retired code still
    in force; two revisions of one code in force; a row of the register that
    cannot be read; a code of the register whose area is not scanned; a
    missing file or symbol; a marker of an area that is not scanned; a
    definition of a scanned source file (test files apart) that is in no
    region and is not listed in the register's sec. 5; a row of sec. 5 whose
    file is not such a file, whose definition does not exist or is in a
    region, or whose reason is empty; a scanned source file that cannot be
    parsed. Markers are looked for in the files scanned for their own area;
    any occurrence of a code of another scanned area is a citation.
    """
    # REG-CHECK-03
    areas = AREAS if areas is None else areas
    problems = []
    try:
        reg = read_register(os.path.join(root, register))
    except OSError as exc:
        return ["%s: the register cannot be read (%s)" % (register, exc)]
    problems += ["%s: a row cannot be read: %s" % (register, row) for row in reg["unreadable"]]
    listed = sorted(set(reg["in_force"]) | set(reg["retired"])
                    | {"%s-%02d" % (stem, r) for stem, revisions in reg["history"].items() for r in revisions})
    for code in listed:
        if _area(code) not in areas:
            problems.append("%s: its area %s is not scanned by the check (%s)"
                            % (code, _area(code), ", ".join(sorted(areas))))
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

    marked, files_of, unscannable = {}, {}, set()
    for area in sorted(areas):
        files_of[area] = _source_files(root, areas[area])
        for relative in files_of[area]:
            try:
                markers, citations = _occurrences(root, relative, area)
            except (OSError, SyntaxError, tokenize.TokenError) as exc:
                problems.append("%s: cannot be scanned (%s)" % (relative, exc))
                unscannable.add(relative)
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

    # revision 03, after every problem of revision 02: what each file holds of the codes of areas it is
    # not scanned for, and of areas that are not scanned at all
    scanned = []
    for area in sorted(areas):
        scanned += [relative for relative in files_of[area] if relative not in scanned]
    for relative in scanned:
        if relative in unscannable:
            continue
        own = {area for area in areas if relative in files_of[area]}
        citations, strangers = _foreign(root, relative, areas, own)
        for code, number in strangers:
            problems.append("%s: marked at %s:%d, but its area %s is not scanned by the check (%s)"
                            % (code, relative, number, _area(code), ", ".join(sorted(areas))))
        for code, number in citations:
            stem, revision = _split(code)
            if stem not in known:
                problems.append("%s: cited at %s:%d but not in the register" % (code, relative, number))
            elif revision != known[stem]:
                problems.append("%s: cited at %s:%d, but the revision in the register is %02d"
                                % (code, relative, number, known[stem]))

    # coverage: every definition of a scanned source file is in a region, or listed as not registered
    sources = [relative for relative in scanned if not _is_test_file(relative)]
    listed = {}
    for relative, name, reason in reg["unregistered"]:
        listed.setdefault(relative, {})[name] = reason
        if relative not in sources:
            problems.append("%s: sec. 5 lists %s of %s, which is not a scanned source file"
                            % (register, name, relative))
        elif not reason:
            problems.append("%s: sec. 5 gives no reason for %s of %s" % (register, name, relative))
    for relative in sources:
        if relative in unscannable:
            continue
        try:
            with open(os.path.join(root, relative), encoding="utf-8") as handle:
                definitions = _definitions(ast.parse(handle.read()))
        except (OSError, SyntaxError) as exc:
            problems.append("%s: cannot be parsed (%s)" % (relative, exc))
            continue
        regions = [(code, a, b) for code, (where, ranges) in sorted(spans.items()) if where == relative
                   for a, b in ranges]
        # per definition: the code whose region holds it, "" for a class held through its members, else None
        held = [None] * len(definitions)
        members_of = [[] for _ in definitions]
        for i in range(len(definitions) - 1, -1, -1):
            name, first, last = definitions[i]
            members_of[i] = [j for j, (other, a, b) in enumerate(definitions)
                             if j != i and first <= a and b <= last and other.startswith(name + ".")
                             and "." not in other[len(name) + 1:]]
            inside = [code for code, a, b in regions if a <= first and last <= b]
            if inside:
                held[i] = inside[0]
            elif members_of[i] and all(held[j] is not None for j in members_of[i]):
                held[i] = ""
        exempt = listed.get(relative, {})
        for name in sorted(exempt):
            where = [i for i, definition in enumerate(definitions) if definition[0] == name]
            holders = [held[i] for i in where if held[i] is not None]
            if not where:
                problems.append("%s: sec. 5 lists %s, which is not a definition of %s" % (register, name, relative))
            elif holders:
                problems.append("%s: sec. 5 lists %s of %s as not registered, but %s"
                                % (register, name, relative, "it is in the region of " + holders[0]
                                   if holders[0] else "every definition of its body is in a region"))
        for i, (name, first, last) in enumerate(definitions):
            parts = name.split(".")
            if held[i] is not None or any(".".join(parts[:k]) in exempt for k in range(1, len(parts) + 1)):
                continue
            if members_of[i]:
                continue  # a class is reported through those of its members that are in no region
            problems.append("%s: %s (line %d) is in no region of the register and is not listed as "
                            "not registered (sec. 5)" % (relative, name, first))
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
