"""The generator of the register's tables (specs/CODES.md, Block 2).

For an area of the index specs/REGISTER.md it lists the units of every
source file (the module's own statements, each function, each class or its
own statements and members), names the code of each, and writes the area's
table with the fingerprint of each unit. It opens no source file for
writing and never writes over a table that exists.

Identification codes: REG-NAMING-01 in units_of_source (with part and
module_parts), REG-ADOPT-01 in adopt_area (with table_text).

Run
    python3 specs/register_adopt.py --area TOOL --date 2027-01-02 --commit 5b3d3418 --decision D-373 --block C2
    python3 specs/register_adopt.py --all   --date 2027-01-02 --commit 5b3d3418 --decision D-373 --block C2

Standard library only, Python 3.9 grammar. Pure ASCII, LF only.
"""
import sys

import register_paths  # noqa: F401  (the index, the files of an area, the test files, the base of a pattern)

STATEMENT = "not yet stated"      # the cell "Statement" of every row the generator writes


def part(name):
    """A part of a code: the name in capitals, every character outside A to Z and 0 to 9 removed; "X" if nothing is left.

    name: str. Returns str, never empty.
    """
    raise NotImplementedError("Block 2")


def module_parts(relative, base):
    """The parts a file's path gives to its codes.

    relative: the file's path from the repository's top, with "/"; base: the
    folders the area's pattern starts with (register_paths.base_of), "" for
    none. Returns a tuple of parts: one per folder below base and one for the
    file's name without ".py", each through part().
    """
    raise NotImplementedError("Block 2")


def units_of_source(source):
    """The units of a source file, in the order of (REG-NAMING-01), before the file's parts and the suffixes.

    source: the file's text. Returns a list of (parts, what, symbols):
    parts, a tuple of str, the unit's own parts ("MODULE",), (name,),
    (class, "CLASS") or (class, member); what, a str, what the unit names;
    symbols, a tuple with the unit's one symbol ("<module>", "name",
    "name#2", "Class", "Class.<class>", "Class.name", "Class.name#2").
    Raises SyntaxError for a source that does not parse.
    """
    # REG-NAMING-01
    raise NotImplementedError("Block 2")


def adopt_area(root, area, patterns, fingerprint):
    """The rows of an area's table.

    root: the repository's top folder; area: its name; patterns: the area's
    patterns, in the index's order; fingerprint: a callable (path, symbols)
    -> str, called with the file's full path and a unit's symbols
    (register_check.fingerprint in production). Returns {"rows": [(code,
    what, file, symbols, fingerprint)], "unparsed": [(file, reason)]}: the
    rows file by file in sorted order and unit by unit; no row for a test
    file; a file that does not parse is in "unparsed" with the parser's
    message and line and has no row. Raises ValueError for a file whose name
    holds a pipe or a backtick.
    """
    # REG-ADOPT-01
    raise NotImplementedError("Block 2")


def table_text(area, covers, adopted, since, block, result):
    """The Markdown of an area's table (specs/CODES.md, sec. 3).

    covers: what the area covers, in words; adopted: the text of the adoption
    line after "Adopted: "; since, block: the cells "Since" and "Block" of
    every row; result: what adopt_area returned. The cell "Statement" of
    every row is STATEMENT. Returns str, ending with a newline.
    """
    raise NotImplementedError("Block 2")


def main(argv=None):
    """The command line: --root, --register, --area NAME ... or --all, --date, --commit, --decision, --block.

    Writes the table of each area named at the path the index gives. Returns
    0; 2, with nothing written at all, when a table to write exists already
    or an area is not in the index.
    """
    raise NotImplementedError("Block 2")


if __name__ == "__main__":
    sys.exit(main())
