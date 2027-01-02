"""The generator of the register's tables (specs/CODES.md, Block 2).

For an area of the index specs/REGISTER.md it lists the units of every
source file (the module's own statements, each function, each class or its
own statements and members), names the code of each, and writes the area's
table with the fingerprint of each unit. It opens no source file for
writing, never writes over a table that exists, and writes nothing when a
source file cannot be read.

Identification codes: REG-NAMING-01 in units_of_source (with part and
module_parts), REG-ADOPT-03 in adopt_area (with table_text).

Run
    python3 specs/register_adopt.py --area TOOL --date 2027-01-02 --commit 5b3d3418 --decision D-373 --block C2
    python3 specs/register_adopt.py --all   --date 2027-01-02 --commit 5b3d3418 --decision D-373 --block C2
It starts from any folder, also with python3 -I, and from the repository's
top as python3 -m specs.register_adopt.

Standard library only, Python 3.9 grammar. Pure ASCII, LF only.
"""
import argparse
import ast
import os
import re
import sys
import warnings

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:          # started with -I or -m: the two modules beside this one are not found otherwise
    sys.path.insert(0, _HERE)

import register_check   # noqa: E402  (the fingerprint, in main only)
import register_paths   # noqa: E402  (the index, the files of an area, the test files, the base of a pattern, a file's text)

STATEMENT = "not yet stated"      # the cell "Statement" of every row the generator writes

_FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
_NOT_IN_A_TABLE = "|`\r\n"         # characters of a file's name that a table's row cannot hold


def _numbered(body):
    """The functions and classes among the direct statements of a scope, in source order, each with its symbol there.

    body: the scope's statements. Returns [(node, symbol)]: the name, and for
    the k-th function or class of one name, k >= 2, name#k.
    """
    seen, found = {}, []
    for node in body:
        if isinstance(node, _FUNCTIONS + (ast.ClassDef,)):
            k = seen[node.name] = seen.get(node.name, 0) + 1
            found.append((node, node.name if k == 1 else "%s#%d" % (node.name, k)))
    return found


def _which(symbol):
    """The words that say which definition of its name a symbol name#k names; nothing for a symbol without #k."""
    k = symbol.partition("#")[2]
    return " (definition %s of that name)" % k if k else ""


def part(name):
    """A part of a code: the name in capitals, every character outside A to Z and 0 to 9 removed; "X" if nothing is left.

    name: str. Returns str, never empty.
    """
    return re.sub(r"[^A-Z0-9]", "", name.upper()) or "X"


def module_parts(relative, base):
    """The parts a file's path gives to its codes.

    relative: the file's path from the repository's top, with "/"; base: the
    folders the area's pattern starts with (register_paths.base_of), "" for
    none. Returns a tuple of parts: one per folder below base and one for the
    file's name without ".py", each through part().
    """
    below = relative[len(base) + 1:] if base else relative
    if base and not relative.startswith(base + "/"):
        raise ValueError("%s does not lie below %s" % (relative, base))
    folders = below.split("/")
    name = folders.pop()
    return tuple(part(folder) for folder in folders) + (part(name[:-3] if name.endswith(".py") else name),)


def units_of_source(source):
    """The units of a source file, in the order of (REG-NAMING-01), before the file's parts and the suffixes.

    source: the file's text. Returns a list of (parts, what, symbols):
    parts, a tuple of str, the unit's own parts ("MODULE",), (name,),
    (class, "CLASS") or (class, member); what, a str, what the unit names,
    with " (definition k of that name)" at its end for a symbol with #k;
    symbols, a tuple with the unit's one symbol ("<module>", "name",
    "name#2", "Class", "Class.<class>", "Class.name", "Class.name#2").
    Raises SyntaxError for a source that does not parse.
    """
    # REG-NAMING-01
    # Custom: the order and the names are this register's own convention; ast gives the statements.
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")      # a warning of the compiler depends on the Python version
        try:
            tree = ast.parse(source)
        except ValueError as exc:            # a null character, before Python 3.12
            raise SyntaxError(str(exc)) from exc
    units = [(("MODULE",), "the module's own statements (imports, constants, what runs at import)", ("<module>",))]
    for node, symbol in _numbered(tree.body):
        name = node.name
        if isinstance(node, _FUNCTIONS):
            units.append(((part(name),), "the function `%s`" % name, (symbol,)))
            continue
        members = _numbered(node.body)
        # The k-th class of one name, k >= 2, is one unit, whole: no symbol names a member of it (sec. 2).
        if not members or symbol != name:
            units.append(((part(name),), "the class `%s`" % name, (symbol,)))
            continue
        units.append(((part(name), "CLASS"), "the class `%s`: its own statements" % name, (name + ".<class>",)))
        for member, inner in members:
            kind = "method" if isinstance(member, _FUNCTIONS) else "class"
            units.append(((part(name), part(member.name)), "the %s `%s.%s`" % (kind, name, member.name),
                          ("%s.%s" % (name, inner),)))
    return [(parts, what + _which(symbol), (symbol,)) for parts, what, (symbol,) in units]


def adopt_area(root, area, patterns, fingerprint):
    """The rows of an area's table.

    root: the repository's top folder; area: its name; patterns: the area's
    patterns, in the index's order; fingerprint: a callable (path, symbols)
    -> str, called with the file's full path and a unit's symbols
    (register_check.fingerprint in production). Returns {"rows": [(code,
    what, file, symbols, fingerprint)], "unparsed": [(file, reason)]}: the
    rows file by file in sorted order and unit by unit; no row for a test
    file; a file that does not parse is in "unparsed" with the parser's
    message and line and has no row. A file is read with
    register_paths.read_source. Raises ValueError for a source file whose name
    holds a pipe, a backtick or a line end, and OSError for one that cannot be
    read (a link that leads nowhere, no permission).
    """
    # REG-ADOPT-03
    bases = {}                                # file -> the base of the first pattern that matches it
    for pattern in patterns:
        for relative in register_paths.files_of(root, (pattern,)):
            bases.setdefault(relative, register_paths.base_of(pattern))
    rows, unparsed, given = [], [], set()
    for relative in sorted(bases):
        if register_paths.is_test_file(relative):
            continue
        if any(char in relative for char in _NOT_IN_A_TABLE):
            raise ValueError("%r: a file whose name holds a pipe, a backtick or a line end cannot be written in a table"
                             % relative)
        full = os.path.join(root, *relative.split("/"))
        try:
            units = units_of_source(register_paths.read_source(full))
        except UnicodeDecodeError as exc:
            line = exc.object[:exc.start].count(b"\n") + 1
            unparsed.append((relative, "cannot be parsed: not UTF-8 text (line %d)" % line))
            continue
        except SyntaxError as exc:
            unparsed.append((relative, "cannot be parsed: %s%s"
                             % (exc.msg, "" if exc.lineno is None else " (line %d)" % exc.lineno)))
            continue
        above = (area,) + module_parts(relative, bases[relative])
        for parts, what, symbols in units:
            first = stem = "-".join(above + parts)
            k = 2
            while stem in given:
                stem = "%s%d" % (first, k)
                k += 1
            given.add(stem)
            rows.append((stem + "-01", what, relative, symbols, fingerprint(full, symbols)))
    return {"rows": rows, "unparsed": unparsed}


def _cell(text):
    """A text as a cell of a Markdown table: on one line, its pipes with a backslash before them."""
    return " ".join(text.split()).replace("|", "\\|")


def _head(*names):
    """The header of a Markdown table and the line under it."""
    return ["| %s |" % " | ".join(names), "|" + "---|" * len(names)]


def table_text(area, covers, adopted, since, block, result):
    """The Markdown of an area's table (specs/CODES.md, sec. 3).

    covers: what the area covers, in words; adopted: the text of the adoption
    line after "Adopted: "; since, block: the cells "Since" and "Block" of
    every row; result: what adopt_area returned. The cell "Statement" of
    every row is STATEMENT. Returns str, ending with a newline.
    """
    lines = ["# Identification codes of the area %s" % area, "",
             "What the area covers: %s. The rules are in the index, `specs/REGISTER.md`." % covers, "",
             "Adopted: %s" % adopted, "",
             "## 1. Codes in force", ""]
    lines += _head("Code", "What it names", "Statement", "Where", "Fingerprint", "Since", "Block")
    for code, what, relative, symbols, found in result["rows"]:
        # a file's name is written as it is, its blanks included: adopt_area refuses one that breaks a row
        where = ", ".join("`%s`" % name for name in (relative,) + tuple(symbols))
        lines.append("| %s |" % " | ".join((code, what, STATEMENT, where, _cell(found), _cell(since), _cell(block))))
    lines += ["", "## 2. History", ""]
    lines += _head("Code", "Date", "Commit", "Decision", "What changed", "Evidence", "Results produced with it")
    lines += ["", "## 3. Rewrites without a new revision", ""]
    lines += _head("Code", "Date", "Commit", "What was rewritten", "Evidence that no result changed")
    lines += ["", "## 4. Retired", ""]
    lines += _head("Code (last revision)", "Retired on", "Commit", "Decision", "What replaced it, or why it went")
    lines += ["", "## 5. Not registered", ""]
    lines += _head("File", "Definition", "Why it has no code")
    lines += ["| `%s` | `*` | %s |" % (relative, _cell(reason)) for relative, reason in result["unparsed"]]
    return "\n".join(lines) + "\n"


def main(argv=None):
    """The command line: --root, --register, --area NAME ... or --all, --date, --commit, --decision, --block.

    Writes the table of each area named at the path the index gives. Returns
    0; 2, with nothing written at all, when a table to write exists already,
    an area is not in the index, two areas have one table, or a source file of
    an area cannot be read (the message names it). With --all the tables to write are those
    of the areas that have none.
    """
    parser = argparse.ArgumentParser(description="Write the tables of the register's areas that have none yet.")
    parser.add_argument("--root", default=os.path.dirname(_HERE))
    parser.add_argument("--register", default="specs/REGISTER.md", help="the index, from the root")
    which = parser.add_mutually_exclusive_group(required=True)
    which.add_argument("--area", nargs="+", metavar="NAME", help="the areas to write; each must have no table yet")
    which.add_argument("--all", action="store_true", help="every area of the index that has no table yet")
    parser.add_argument("--date", required=True, help="the day of adoption, YYYY-MM-DD")
    parser.add_argument("--commit", required=True, help="the commit at which the code stands as registered")
    parser.add_argument("--decision", required=True, help="the decision that adopts the codes")
    parser.add_argument("--block", required=True, help='the cell "Block" of every row')
    args = parser.parse_args(argv)

    def refuse(message):
        print("nothing written: %s" % message, file=sys.stderr)
        return 2

    areas = register_paths.read_areas(os.path.join(args.root, args.register))
    paths = {area: os.path.join(args.root, entry["table"]) for area, entry in areas.items()}
    if args.all:
        names = [area for area in areas if not os.path.lexists(paths[area])]
    else:
        names = list(dict.fromkeys(args.area))
    for area in names:
        if area not in areas:
            return refuse("the area %s is not in %s" % (area, args.register))
        if os.path.lexists(paths[area]):
            return refuse("the table %s of the area %s exists already" % (areas[area]["table"], area))
    if len({os.path.normpath(paths[area]) for area in names}) != len(names):
        return refuse("two of the areas have the same table")

    adopted = "%s, commit %s, decision %s" % (args.date, args.commit, args.decision)
    since = "%s, %s" % (args.date, args.commit)
    texts, said = {}, {}
    for area in names:                        # every table is made before the first is written
        try:
            result = adopt_area(args.root, area, areas[area]["patterns"], register_check.fingerprint)
        except OSError as exc:                # its text names the file
            return refuse("a source file of the area %s cannot be read: %s" % (area, exc))
        texts[area] = table_text(area, areas[area]["covers"], adopted, since, args.block, result)
        said[area] = "%s: %d codes, %d files not parsed, written to %s" % (
            area, len(result["rows"]), len(result["unparsed"]), areas[area]["table"])
    for area in names:
        os.makedirs(os.path.dirname(paths[area]) or ".", exist_ok=True)
        with open(paths[area], "x", encoding="utf-8", newline="\n") as handle:
            handle.write(texts[area])
        print(said[area])
    return 0


if __name__ == "__main__":
    sys.exit(main())
