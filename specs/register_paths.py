"""Where the register's parts are (specs/CODES.md, Block 0).

The areas of the index specs/REGISTER.md, the files an area scans, and what
a test file is. Read by the check (register_check.py) and by the generator
(register_adopt.py), so that both see the same areas and the same files.

The index holds, under the heading "## Areas", one table:

    | Area | What it covers | Scanned | Table | Markers |
    |---|---|---|---|---|
    | TOOL | the tool | `sbitool/**/*.py` | `specs/register/TOOL.md` | later |

Identification code: REG-PATHS-02 (the whole module).

Standard library only, Python 3.9 grammar. Pure ASCII, LF only.
"""
import fnmatch
import os
import re

AREA_RE = re.compile(r"[A-Z][A-Z0-9]*")    # the form of an area's name
MODES = ("required", "later")              # every code has its marker | a code may have no marker yet

_TICK_RE = re.compile(r"`([^`]+)`")
_GLOB_CHARS = "*?["
_NOT_ENTERED = ("__pycache__", ".git")     # folders whose files belong to no area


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
    # REG-PATHS-02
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


def _matches(pattern, path):
    """True when the components of a path match those of a pattern.

    pattern, path: tuples of components. "**" stands for any number of
    folders, none included; any other component is matched against one name
    with fnmatch.fnmatchcase, so that a name that starts with a dot is matched
    like any other and the case of the letters counts on every system.
    """
    if not pattern:
        return not path
    if pattern[0] == "**":
        return any(_matches(pattern[1:], path[skipped:]) for skipped in range(len(path) + 1))
    return bool(path) and fnmatch.fnmatchcase(path[0], pattern[0]) and _matches(pattern[1:], path[1:])


def files_of(root, patterns):
    """The files under root whose path matches any of the patterns: paths from root with "/", each once, sorted.

    A pattern is a path from root, matched component by component (_matches).
    The tree is walked as revision 03 of the check walked it: a folder named
    __pycache__ is not entered, a linked folder is not followed, and every
    name that is not a folder counts as a file, a link that leads nowhere
    included. A folder named .git is not entered either. For a pattern
    without "**" no folder deeper than the pattern is entered.
    """
    # Custom: glob.glob leaves out the names that start with a dot (include_hidden exists only from Python
    # 3.11), enters __pycache__ and follows linked folders. Checked: glob.glob, glob.iglob, pathlib.Path.glob
    # (what it does with links and with a pattern's last component changed between Python 3.9 and 3.13).
    found = set()
    for pattern in patterns:
        base = base_of(pattern)
        above = tuple(base.split("/")) if base else ()
        below = tuple(pattern.split("/"))[len(above):]
        deep = "**" in below
        top = os.path.join(root, *above)
        for folder, folders, names in os.walk(top):      # os.walk lists a linked folder and does not enter it
            inner = os.path.relpath(folder, top)
            here = () if inner == os.curdir else tuple(inner.split(os.sep))
            if deep or len(here) + 1 < len(below):
                folders[:] = sorted(name for name in folders if name not in _NOT_ENTERED)
            else:
                folders[:] = []
            for name in names:
                if _matches(below, here + (name,)):
                    found.add("/".join(above + here + (name,)))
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
