#!/usr/bin/env python3
"""Check of the register of identification codes -- Block 1 of specs/CODES.md.

The index specs/REGISTER.md names the areas of the code base: the files each
area scans, the table that holds its codes, and whether every code must have
its marker already. A table holds the area's codes with what each names,
where it lives (a file and one or more symbols) and a fingerprint of that
region of the source. This script recomputes the fingerprints and compares
the source with the register, so that an equation that changed while its code
did not is found by a test. It writes nothing.

Words
    code      <AREA>-<PART>-...-<NN>, e.g. XA-GAP-01; NN is the revision, from 01
    symbol    what names lines of one file: a module-level function, class or
              assigned name (`name`); a member of a module-level class
              (`Class.name`); the k-th function or class of one name in its
              scope, k >= 2, whole (`name#k`, `Class.name#k`); the module's own
              statements (`<module>`: the lines in no module-level function or
              class); a class's own statements (`Class.<class>`: its lines in
              no function or class of its body)
    region    the lines of the symbols that the table's column "Where" names
              for a code, all in one file
    marker    a comment whose first token is a code; any other occurrence of
              a code in a scanned file is a citation
    definition  a function, a class or an assigned name that is a statement of
              a module or of a class body; each must lie in a region, or be
              listed in a table's sec. 5 ("Not registered"), where the
              definition * stands for a whole file that is not parsed

Run
    python3 specs/register_check.py                  exit 0 when nothing is wrong
    python3 specs/register_check.py --print          also print every region's fingerprint
    python3 specs/register_check.py --area XA XB     only the codes of the areas named
    python3 specs/register_check.py --root DIR --register INDEX
    python3 -I specs/register_check.py, and from the repository's top
    python3 -m specs.register_check                  the same

Exit code 1 when there is a problem, 2 when --area names an area that is not
in the index. The standard library only. Pure ASCII, LF only.
"""

import argparse
import ast
import collections
import hashlib
import io
import os
import re
import sys
import tokenize
import warnings

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:      # started with -I or -m, or imported as specs.register_check
    sys.path.insert(0, _HERE)
import register_paths  # noqa: E402

DIGITS = 16              # hexadecimal digits of a fingerprint
MODULE = "<module>"      # the symbol of a module's own statements
CLASS = "<class>"        # Class.<class>: the symbol of a class's own statements
WHOLE = "*"              # the definition that stands for a whole file in sec. 5 of a table

_CODE = r"[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+-\d\d"
_CODE_RE = re.compile(r"(?<![A-Za-z0-9-])(" + _CODE + r")(?![A-Za-z0-9-])")
_TICK_RE = re.compile(r"`([^`]+)`")
_NTH_RE = re.compile(r"(?:([^.#]+)\.)?([^.#]+)#([1-9][0-9]*)")    # name#k, Class.name#k
_DEFS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)


def _split(code):
    """('XA-GAP', 1) from 'XA-GAP-01'."""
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
    """([(line, column, text) of each comment], {line: block-nesting depth of the line}).

    The depth is the tokenizer's: it rises at an INDENT and falls at a DEDENT,
    whatever the width of the indentation. A physical line on which no token
    starts (inside a string that spans lines) has no entry.
    """
    comments, depths, depth = [], {}, 0
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type == tokenize.INDENT:
            depth += 1
        elif token.type == tokenize.DEDENT:
            depth -= 1
        elif token.type == tokenize.COMMENT:
            comments.append((token.start[0], token.start[1], token.string))
        elif token.type not in (tokenize.NL, tokenize.NEWLINE, tokenize.ENDMARKER):
            depths.setdefault(token.start[0], depth)
    return comments, depths


class _Source:
    """One source file: read at creation, tokenized and parsed at the first use of `scan` and `tree`, once each.

    The text is what register_paths.read_source gives; for a file that is not UTF-8 text the creation raises
    SyntaxError. An error of the tokenizer or of the parser is kept too, and raised again at every use;
    the compiler's warnings, which depend on the Python version, are silenced.
    """

    def __init__(self, path):
        try:
            self.text = register_paths.read_source(path)
        except UnicodeDecodeError as exc:
            raise SyntaxError(str(exc)) from exc
        self.lines = self.text.split("\n")
        self._kept = {}

    def _once(self, function):
        if function not in self._kept:
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    self._kept[function] = (function(self.text), None)
            except (SyntaxError, tokenize.TokenError) as exc:
                self._kept[function] = (None, exc)
            except ValueError as exc:      # ast.parse before Python 3.12, for a null byte
                self._kept[function] = (None, SyntaxError(str(exc)))
        value, error = self._kept[function]
        if error is not None:
            raise error
        return value

    @property
    def tree(self):
        return self._once(ast.parse)

    @property
    def scan(self):
        """What _scan_tokens gives."""
        return self._once(_scan_tokens)


def _docstring_cuts(node, lines):
    """{line number: [(first column, end column)]}, in characters, of the docstrings of
    `node` (a definition or a module) and of every definition nested in it (ast gives the columns in UTF-8 bytes)."""
    cuts = {}

    def column(number, offset):
        return len(lines[number - 1].encode("utf-8")[:offset].decode("utf-8"))

    for sub in ast.walk(node):
        if isinstance(sub, _DEFS + (ast.Module,)) and sub.body:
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


def _outside(body, first, last):
    """[(first line, last line)]: the runs of lines from first to last that lie in no function or class of body."""
    runs, start = [], first
    for a, b in sorted(_symbol_span(node) for node in body if isinstance(node, _DEFS)):
        if start < a:
            runs.append((start, a - 1))
        start = max(start, b + 1)
    if start <= last:
        runs.append((start, last))
    return runs


def _resolve(source, symbol):
    """(node, [(first line, last line)]) of a symbol of a _Source: the runs of lines it names, in source order,
    and the ast node that holds them. Raises KeyError for a symbol that is not in the file."""
    tree = source.tree
    if symbol == MODULE:
        return tree, _outside(tree.body, 1, len(source.lines))
    if symbol.endswith("." + CLASS):
        name = symbol[:-len("." + CLASS)]
        node = _find_symbol(tree, name) if "." not in name else None
        if not isinstance(node, ast.ClassDef):
            raise KeyError(symbol)
        return node, _outside(node.body, *_symbol_span(node))
    nth = _NTH_RE.fullmatch(symbol)
    if nth:
        holder, name, k = nth.group(1), nth.group(2), int(nth.group(3))
        scope = tree if holder is None else _find_symbol(tree, holder)
        if holder is not None and not isinstance(scope, ast.ClassDef):
            raise KeyError(symbol)
        same = [n for n in scope.body if isinstance(n, _DEFS) and n.name == name]
        if not 2 <= k <= len(same):
            raise KeyError(symbol)
        node = same[k - 1]
    else:
        node = _find_symbol(tree, symbol)
        if node is None:
            raise KeyError(symbol)
    return node, [_symbol_span(node)]


def _text(source, symbols):
    """normalised(), of a _Source."""
    tree, (comments, depths) = source.tree, source.scan
    lines, comment_at = source.lines, {line: column for line, column, _ in comments}
    texts = []
    for name in symbols:
        node, runs = _resolve(source, name)
        cuts = _docstring_cuts(node, lines)
        base = depth = 0 if node is tree else depths.get(runs[0][0], 0)
        kept = []
        for first, last in runs:
            for number in range(first, last + 1):
                depth = depths.get(number, depth)
                line = lines[number - 1]
                if number in comment_at:
                    line = line[:comment_at[number]]
                for start, end in sorted(cuts.get(number, []), reverse=True):
                    line = line[:start] + " " + line[end:]
                line = " ".join(line.split())
                if line:
                    kept.append("    " * max(depth - base, 0) + line)
        texts.append("\n".join(kept))
    return "\n".join(texts)


def _digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:DIGITS]


def normalised(path, symbols):
    """The text a fingerprint is taken of.

    For each symbol in the order given: the source lines it names (decorators
    included) with comments removed and docstrings cut out exactly, every run
    of whitespace inside a line collapsed to one space, each line stripped and
    empty lines dropped; each kept line is prefixed by four spaces per level of
    block nesting below the symbol's first line (for <module>: below the
    file's first line), so that a body re-indented consistently gives the same
    text and a statement moved into or out of a loop or a branch does not; the
    lines joined by newlines; the symbols' texts joined by a newline. Built
    from the source text, its tokens and line numbers alone, so that it does
    not depend on the Python version. Raises FileNotFoundError, KeyError (the
    missing symbol's name) or SyntaxError (a file that cannot be parsed, is
    not UTF-8 text or holds a null byte).

    Limits: whitespace inside a string literal is collapsed like any other, and
    a blank line inside one is dropped; a statement that shares a line with the
    end of a function or class goes with that function or class; the text of
    a pseudo-symbol does not say where the functions and classes stand, so that
    a statement moved across one leaves it as it was.
    """
    return _text(_Source(path), symbols)


def fingerprint(path, symbols):
    """The first DIGITS hexadecimal digits of the SHA-256 of normalised(path, symbols)."""
    # REG-FINGERPRINT-03
    return _digest(normalised(path, symbols))


def read_register(path):
    """What the table of an area holds.

    Returns {"in_force": {code: {"names", "where": (file, symbols), "fingerprint",
    "since", "block"}}, "history": {stem: [revisions in file order]}, "retired":
    [codes], "unregistered": [(file, definition, reason)], "unreadable": [rows
    that could not be read], "adopted": the text after "Adopted: " of the
    adoption line, or None}. The adoption line stands before section 1;
    without text it is none. Sections are found by their headings "## 1",
    "## 2", "## 4" and "## 5"; header, separator and empty rows are skipped.
    """
    out = {"in_force": {}, "history": {}, "retired": [], "unregistered": [], "unreadable": [],
           "adopted": None}
    section, before = None, True
    with open(path, encoding="utf-8") as handle:
        for raw in handle:
            line = raw.rstrip("\n")
            if line.startswith("## "):
                section = line[3:4]
                before = before and section != "1"
                continue
            if before and out["adopted"] is None and line.startswith("Adopted: "):
                out["adopted"] = line[len("Adopted: "):].strip() or None
            if section not in ("1", "2", "4", "5") or not line.lstrip().startswith("|"):
                continue
            cells = register_paths.cells(line)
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


def _heads(source):
    """[(code, line, column)]: the comments of a _Source whose first token has the form of a code."""
    found = []
    for number, column, text in source.scan[0]:
        words = text.lstrip("#").split()
        if words:
            head = words[0].rstrip(":")
            if re.fullmatch(_CODE, head):
                found.append((head, number, column + text.index(head)))
    return found


def _mentions(source):
    """[(code, line, column)]: every word of a _Source that has the form of a code."""
    return [(match.group(1), number, match.start(1)) for number, line in enumerate(source.lines, start=1)
            for match in _CODE_RE.finditer(line)]


class _Files:
    """The files under root, each opened once; an error of the reading is kept and raised again."""

    def __init__(self, root):
        self.root, self._kept = root, {}

    def __call__(self, relative):
        if relative not in self._kept:
            try:
                self._kept[relative] = _Source(os.path.join(self.root, relative))
            except (OSError, SyntaxError) as exc:
                self._kept[relative] = exc
        found = self._kept[relative]
        if isinstance(found, Exception):
            raise found
        return found


def _print_codes(root, areas):
    """Print the fingerprint of every region in the tables of these areas, sorted by code."""
    rows, load = [], _Files(root)
    for area in sorted(areas):
        try:
            rows += read_register(os.path.join(root, areas[area]["table"]))["in_force"].items()
        except (OSError, UnicodeDecodeError) as exc:
            print("the table of %s cannot be read: %s" % (area, exc))
    for code, row in sorted(rows, key=lambda item: item[0]):
        relative, symbols = row["where"]
        try:
            print("%s  %s  %s: %s" % (_digest(_text(load(relative), symbols)), code, relative, ", ".join(symbols)))
        except (OSError, KeyError, SyntaxError, ValueError, tokenize.TokenError) as exc:
            print("%s  %s  %s: %r" % ("?" * DIGITS, code, relative, exc))


def check(root, register="specs/REGISTER.md"):
    """Every problem found between the source and the register: a list of strings, empty when none.

    root: the repository's top folder; register: the index's path from it.

    A problem is: an index or a table that cannot be read; a pattern of the
    index that matches no file; a region whose fingerprint differs from the
    table's; a code in force with more than one
    marker, with none in an area whose markers are "required", or whose marker
    is not inside its region; a marker of a code that is not in force; a
    citation of a code that is not in the register or of a revision other than
    the one in force (for a retired code: its last); a history that does not
    run 01, 02, ... in order up to the revision in force or retired (in a
    table with an adoption line it may also begin at 02, and be empty for a
    code at 01); a retired code still in force; two revisions of one code in
    force; a row of a table that cannot be read; a code whose area is not in
    the index, or that stands in the table of another area; a missing file or
    symbol; in an area whose markers are "later", a code whose file is not a
    source file of its area (test files are not); a marker of an area that is
    not in the index; a definition of a scanned source file (test files apart)
    that is in no region and is not listed in a table's sec. 5; a row of
    sec. 5 whose file is not such a file, whose definition does not exist or
    is in a region, or whose reason is empty; a scanned source file that
    cannot be parsed (or is not UTF-8 text) and has no row * in sec. 5; a row
    * of a file that can be parsed; a code in force in a file that has a
    row *. Markers are looked for in the files scanned for their own area; any
    occurrence of a code of another area of the index is a citation, and so is
    any code in a file with a row *, which is searched as plain text. Of an
    area whose table cannot be read only that is reported.
    """
    # REG-CHECK-06
    return [text for _, text in _problems(root, register)]


def _problems(root, register):
    """The problems of check, in its order, each with the areas it is about: [(set of areas, text)].

    The area of a problem is that of the code it names; for a row, the area of
    its table; for a source file, the areas that scan it. None in place of the
    set: the index cannot be read, which concerns every area.
    """
    try:
        areas = register_paths.read_areas(os.path.join(root, register))
    except (OSError, ValueError) as exc:
        return [(None, "%s: the register cannot be read (%s)" % (register, exc))]
    problems = []

    def problem(about, text, *values):
        problems.append(({about} if isinstance(about, str) else set(about), text % values))

    files_of = {}
    for area in sorted(areas):
        found = set()
        for pattern in dict.fromkeys(areas[area]["patterns"]):
            matched = register_paths.files_of(root, [pattern])
            if not matched:
                problem(area, "%s: the pattern %s of the area %s matches no file", register, pattern, area)
            found.update(matched)
        files_of[area] = sorted(found)
    tables, no_table = {}, set()
    for area in sorted(areas):
        try:
            tables[area] = read_register(os.path.join(root, areas[area]["table"]))
        except (OSError, UnicodeDecodeError) as exc:
            problem(area, "%s: the table of the area %s cannot be read (%s)", areas[area]["table"], area, exc)
            no_table.add(area)
    for area, held in tables.items():
        for row in held["unreadable"]:
            problem(area, "%s: a row cannot be read: %s", areas[area]["table"], row)
    for area, held in tables.items():
        for code in sorted(set(held["in_force"]) | set(held["retired"])
                           | {"%s-%02d" % (stem, r) for stem, revisions in held["history"].items() for r in revisions}):
            if _area(code) not in areas:
                problem(area, "%s: its area %s is not scanned by the check (%s)",
                        code, _area(code), ", ".join(sorted(areas)))
            elif _area(code) != area:
                problem(area, "%s: it stands in %s, the table of the area %s, and not in that of its own area",
                        code, areas[area]["table"], area)

    # the tables together; a code that stands in a wrong table is still registered, its own table comes first
    in_force, retired, history, adopted = {}, [], {}, {}
    for area, held in tables.items():
        for code in held["retired"]:
            if _area(code) in areas:
                retired.append(code)
                adopted.setdefault(_split(code)[0], held["adopted"] is not None)
    for own in (True, False):
        for area, held in tables.items():
            for code, row in held["in_force"].items():
                if _area(code) in areas and (_area(code) == area) == own and code not in in_force:
                    in_force[code] = row
                    adopted[_split(code)[0]] = held["adopted"] is not None
            for stem, revisions in held["history"].items():
                if (_area(stem) == area) == own:
                    history.setdefault(stem, []).extend(revisions)
    known = {_split(code)[0]: _split(code)[1] for code in retired}
    known.update({_split(code)[0]: _split(code)[1] for code in in_force})

    # the files: those of each area, all of them, the source files, those that sec. 5 lists whole
    load = _Files(root)
    areas_of = {}
    for area in sorted(areas):
        for relative in files_of[area]:
            areas_of.setdefault(relative, set()).add(area)
    sources = [relative for relative in areas_of if not register_paths.is_test_file(relative)]
    source_areas = {relative: areas_of[relative] for relative in sources}
    whole = {relative for held in tables.values() for relative, name, _ in held["unregistered"]
             if name == WHOLE and relative in source_areas}

    spans = {}
    for code, row in sorted(in_force.items()):
        relative, symbols = row["where"]
        if relative in whole:
            problem(_area(code), "%s: its file %s is listed whole as not registered (sec. 5)", code, relative)
            continue
        try:
            source = load(relative)
            if areas[_area(code)]["markers"] == "later" and _area(code) not in source_areas.get(relative, ()):
                problem(_area(code), "%s: its file %s is not a source file of its area %s",
                        code, relative, _area(code))
            found = _digest(_text(source, symbols))
            spans[code] = (relative, [run for name in symbols for run in _resolve(source, name)[1]])
        except OSError:
            problem(_area(code), "%s: its file %s is missing", code, relative)
            continue
        except KeyError as exc:
            problem(_area(code), "%s: its symbol %s is not in %s", code, exc.args[0], relative)
            continue
        except (SyntaxError, ValueError, tokenize.TokenError) as exc:
            # ValueError: a null byte in the file's name, a number after "#" too long to read
            problem(_area(code), "%s: its file %s cannot be parsed (%s)", code, relative, getattr(exc, "msg", exc))
            continue
        if found != row["fingerprint"]:
            problem(_area(code), "%s: the region %s of %s changed (fingerprint %s, the register has %s): "
                    "raise the revision, or record the rewrite",
                    code, ", ".join(symbols), relative, found, row["fingerprint"])

    def cited(code, relative, number):
        stem, revision = _split(code)
        if _area(code) in no_table:
            return
        if stem not in known:
            problem(_area(code), "%s: cited at %s:%d but not in the register", code, relative, number)
        elif revision != known[stem]:
            problem(_area(code), "%s: cited at %s:%d, but the revision in the register is %02d",
                    code, relative, number, known[stem])

    marked, heads, mentions, unscannable = {}, {}, {}, set()
    for area in sorted(areas):
        for relative in files_of[area]:
            try:
                if relative not in mentions:
                    heads[relative] = [] if relative in whole else _heads(load(relative))
                    mentions[relative] = _mentions(load(relative))
            except (OSError, SyntaxError, tokenize.TokenError) as exc:
                if relative not in whole and area not in no_table:
                    problem(area, "%s: cannot be %s (%s)", relative,
                            "parsed" if isinstance(exc.__cause__, UnicodeDecodeError) else "scanned", exc)
                unscannable.add(relative)
                continue
            marker_at = {(number, column) for code, number, column in heads[relative] if _area(code) == area}
            for code, number, _ in heads[relative]:
                if _area(code) == area:
                    marked.setdefault(code, []).append((relative, number))
                    if code not in in_force and area not in no_table:
                        problem(area, "%s: marked at %s:%d but not in force in the register", code, relative, number)
            for code, number, column in mentions[relative]:
                if _area(code) == area and (number, column) not in marker_at:
                    cited(code, relative, number)
    for code in sorted(in_force):
        places = marked.get(code, [])
        if in_force[code]["where"][0] in whole or (not places and areas[_area(code)]["markers"] == "later"):
            continue
        if len(places) != 1:
            problem(_area(code), "%s: %d markers in the source, exactly one is needed%s",
                    code, len(places), "" if not places else " (" + ", ".join(
                        "%s:%d" % place for place in places) + ")")
        elif code in spans:
            relative, ranges = spans[code]
            if places[0][0] != relative or not any(a <= places[0][1] <= b for a, b in ranges):
                problem(_area(code), "%s: its marker at %s:%d is outside its region (%s)",
                        code, places[0][0], places[0][1], relative)

    for code in sorted(set(in_force) & set(retired)):
        problem(_area(code), "%s: retired and still in force", code)
    stems_in_force = collections.Counter(_split(code)[0] for code in in_force)
    for stem in sorted(stems_in_force):
        if stems_in_force[stem] > 1:
            problem(_area(stem), "%s: more than one revision in force", stem)
    for code in retired:
        if _split(code)[0] in stems_in_force and code not in in_force:
            problem(_area(code), "%s: retired, but a revision of it is in force", code)
    for stem, last in sorted(known.items()):
        revisions = history.get(stem, [])
        if revisions == list(range(1, last + 1)) or (adopted[stem] and revisions == list(range(2, last + 1))):
            continue
        problem(_area(stem), "%s: its history reads %s, it must run 01 to %02d in order%s",
                stem, ", ".join("%02d" % r for r in revisions) or "nothing", last,
                "" if not adopted[stem] else " (01, the code as adopted, may be left out)")

    # what each file holds of the codes of areas it is not scanned for, and of areas that are not in the index
    for relative, own in areas_of.items():
        if relative in unscannable:
            continue
        for code, number, _ in heads[relative]:
            if _area(code) not in areas:
                problem(own, "%s: marked at %s:%d, but its area %s is not scanned by the check (%s)",
                        code, relative, number, _area(code), ", ".join(sorted(areas)))
        for code, number, _ in mentions[relative]:
            if _area(code) in areas and _area(code) not in own:
                cited(code, relative, number)

    # coverage: every definition of a scanned source file is in a region, or listed as not registered
    def parses(relative):
        try:
            return load(relative).tree is not None
        except (OSError, SyntaxError):
            return False

    listed = {}
    for area, held in tables.items():
        table = areas[area]["table"]
        for relative, name, reason in held["unregistered"]:
            listed.setdefault(relative, {})[name] = area
            if relative not in source_areas:
                problem(area, "%s: sec. 5 lists %s of %s, which is not a scanned source file", table, name, relative)
            elif name == WHOLE and parses(relative):
                problem(area, "%s: sec. 5 lists %s whole as not registered, but it can be parsed: register it",
                        table, relative)
            elif not reason:
                problem(area, "%s: sec. 5 gives no reason for %s of %s", table, name, relative)
    regions_of = {}
    for code, (relative, ranges) in sorted(spans.items()):
        regions_of.setdefault(relative, []).extend((code, a, b) for a, b in ranges)
    for relative in sources:
        if relative in unscannable or relative in whole or areas_of[relative] & no_table:
            continue
        try:
            definitions = _definitions(load(relative).tree)
        except SyntaxError as exc:
            problem(areas_of[relative], "%s: cannot be parsed (%s)", relative, exc)
            continue
        regions = regions_of.get(relative, [])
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
            area = exempt[name]
            table = areas[area]["table"]
            where = [i for i, definition in enumerate(definitions) if definition[0] == name]
            holders = [held[i] for i in where if held[i] is not None]
            if not where:
                problem(area, "%s: sec. 5 lists %s, which is not a definition of %s", table, name, relative)
            elif holders:
                problem(area, "%s: sec. 5 lists %s of %s as not registered, but %s", table, name, relative,
                        "it is in the region of " + holders[0]
                        if holders[0] else "every definition of its body is in a region")
        for i, (name, first, last) in enumerate(definitions):
            parts = name.split(".")
            if held[i] is not None or any(".".join(parts[:k]) in exempt for k in range(1, len(parts) + 1)):
                continue
            if members_of[i]:
                continue  # a class is reported through those of its members that are in no region
            problem(areas_of[relative], "%s: %s (line %d) is in no region of the register and is not listed as "
                    "not registered (sec. 5)", relative, name, first)
    return problems


def main(argv=None):
    parser = argparse.ArgumentParser(description="Compare the source with the register of identification codes.")
    parser.add_argument("--root", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    parser.add_argument("--register", default="specs/REGISTER.md", help="the index, as a path from --root")
    parser.add_argument("--print", dest="show", action="store_true", help="print every region's fingerprint")
    parser.add_argument("--area", nargs="+", metavar="NAME", help="check or print the codes of these areas only")
    args = parser.parse_args(argv)
    areas = None
    try:
        areas = register_paths.read_areas(os.path.join(args.root, args.register))
    except (OSError, ValueError) as exc:
        if args.show:
            print("the register cannot be read: %s" % exc)
    if areas is not None:
        unknown = [name for name in args.area or [] if name not in areas]
        if unknown:
            print("not an area of %s: %s (it has %s)" % (args.register, ", ".join(unknown), ", ".join(sorted(areas))))
            return 2
        if args.show:
            _print_codes(args.root, {name: areas[name] for name in args.area or areas})
    problems = [text for about, text in _problems(args.root, args.register)
                if args.area is None or about is None or about & set(args.area)]
    for problem in problems:
        print("PROBLEM  " + problem)
    print("register check: %d problem(s)" % len(problems))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
