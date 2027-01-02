"""Where the register's parts are (specs/CODES.md, Block 0).

The areas of the index specs/REGISTER.md, the files an area scans, and what
a test file is. Read by the check (register_check.py) and by the generator
(register_adopt.py), so that both see the same areas and the same files.

The index holds, under the heading "## Areas", one table:

    | Area | What it covers | Scanned | Table | Markers |
    |---|---|---|---|---|
    | TOOL | the tool | `sbitool/**/*.py` | `specs/register/TOOL.md` | later |

Identification code: REG-PATHS-01 (the whole module).

Standard library only, Python 3.9 grammar. Pure ASCII, LF only.
"""
import glob
import os
import re

AREA_RE = re.compile(r"[A-Z][A-Z0-9]*")    # the form of an area's name
MODES = ("required", "later")              # every code has its marker | a code may have no marker yet

_TICK_RE = re.compile(r"`([^`]+)`")
_GLOB_CHARS = "*?["


def cells(line):
    """The cells of a table row; a pipe written as a backslash and a pipe stays inside its cell."""
    return [cell.strip() for cell in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def read_areas(register):
    """The areas of the index, in the table's order.

    Returns {area: {"covers": str, "patterns": (pattern, ...), "table": path,
    "markers": "required" | "later"}}. Raises ValueError, naming the line, for
    an index without the heading "## Areas" or without a row under it, for a
    row without five cells, for an area whose name has not the form of
    AREA_RE or that comes twice, for a cell "Scanned" or "Table" without a
    path in backticks, and for a mode outside MODES. FileNotFoundError when
    the index is missing.
    """
    # REG-PATHS-01
    with open(register, encoding="utf-8") as handle:
        lines = handle.read().split("\n")
    areas, inside, seen_heading = {}, False, False
    for number, line in enumerate(lines, start=1):
        if line.startswith("## "):
            inside = line[3:].strip() == "Areas"
            seen_heading = seen_heading or inside
            continue
        if not inside or not line.lstrip().startswith("|"):
            continue
        row = cells(line)
        if not any(row) or set("".join(row)) <= set("-: ") or row[0] == "Area":
            continue
        where = "%s, line %d" % (register, number)
        if len(row) != 5:
            raise ValueError("%s: a row of the areas has %d cells, it must have 5" % (where, len(row)))
        area, covers, scanned, table, mode = row
        if not AREA_RE.fullmatch(area):
            raise ValueError("%s: %r is not the name of an area (capitals and digits, a capital first)" % (where, area))
        if area in areas:
            raise ValueError("%s: the area %s comes twice" % (where, area))
        patterns = tuple(_TICK_RE.findall(scanned))
        if not patterns:
            raise ValueError("%s: the area %s names no pattern in backticks" % (where, area))
        tables = _TICK_RE.findall(table)
        if len(tables) != 1:
            raise ValueError("%s: the area %s must name one table in backticks" % (where, area))
        if mode not in MODES:
            raise ValueError("%s: the markers of the area %s are %r, they must be one of %s"
                             % (where, area, mode, ", ".join(MODES)))
        areas[area] = {"covers": covers, "patterns": patterns, "table": tables[0], "markers": mode}
    if not seen_heading:
        raise ValueError("%s: no heading '## Areas'" % register)
    if not areas:
        raise ValueError("%s: no area under the heading '## Areas'" % register)
    return areas


def files_of(root, patterns):
    """The files under root that match any of the patterns: paths from root with "/", each once, sorted.

    A pattern is a path from root in the syntax of glob, with "**" for any
    depth of folders. Folders whose name starts with a dot are not entered.
    """
    found = set()
    for pattern in patterns:
        for full in glob.glob(os.path.join(glob.escape(root), *pattern.split("/")), recursive=True):
            if os.path.isfile(full):
                found.add(os.path.relpath(full, root).replace(os.sep, "/"))
    return sorted(found)


def is_test_file(relative):
    """True for a file in a folder named tests, or named test_*.py: it holds citations, no equation."""
    parts = relative.split("/")
    return "tests" in parts[:-1] or parts[-1].startswith("test_")


def base_of(pattern):
    """The folders of a pattern before its first component with a wildcard, and before its last component."""
    kept = []
    for component in pattern.split("/")[:-1]:
        if any(char in component for char in _GLOB_CHARS):
            break
        kept.append(component)
    return "/".join(kept)
