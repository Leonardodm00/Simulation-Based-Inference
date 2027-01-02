"""Own reference code for the tests of specs/CODES.md, written from the specification alone.

Nothing here calls the code under test. Exact comparisons everywhere: texts
and hashes have no tolerance.
"""
import ast
import hashlib
import io
import os
import re
import sys
import tokenize
import warnings

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SPECS = os.path.join(REPO, "specs")
if SPECS not in sys.path:
    sys.path.insert(0, SPECS)

DEFS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
FUNCS = DEFS[:2]


def parse(source):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return ast.parse(source)


def write(root, files):
    for name, text in files.items():
        path = os.path.join(str(root), *name.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        data = text if isinstance(text, bytes) else text.encode("utf-8")
        with open(path, "wb") as handle:
            handle.write(data)
    return str(root)


def own_cells(line):
    out, cell, previous = [], "", ""
    body = line.strip().strip("|")
    for char in body:
        if char == "|" and previous != "\\":
            out.append(cell.strip())
            cell = ""
        else:
            cell += char
        previous = char
    return out + [cell.strip()]


def own_table(path):
    """{code: (file, [symbols], fingerprint)}, [(file, definition)] of a table, read by an own parser."""
    section, codes, out5 = "", {}, []
    for line in open(path, encoding="utf-8").read().split("\n"):
        if line.startswith("## "):
            section = line[3]
        elif line.startswith("| ") and not line.startswith(("| Code", "| File")):
            row = own_cells(line)
            if section == "1":
                ticks = re.findall("`([^`]+)`", row[3])
                assert row[0] not in codes
                codes[row[0]] = (ticks[0], ticks[1:], row[4])
            elif section == "5":
                out5.append((row[0].strip("`"), row[1].strip("`")))
    return codes, out5


def span(node):
    return min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", [])]), node.end_lineno


def own_depths(tree, lines):
    """{line: block depth} from the nesting of the ast, not from the tokenizer."""
    depth = {}

    def block(body, d):
        if not body:
            return
        first = span(body[0])[0]
        before = lines[first - 1].encode("utf-8")[:body[0].col_offset].decode("utf-8")
        inline = first == body[0].lineno and before.strip() != ""
        for node in body:
            here = d - 1 if inline else d
            a, b = span(node)
            if not inline:
                for number in range(a, b + 1):
                    depth[number] = here
            visit(node, here)

    def visit(node, d):
        for field in ("body", "orelse", "finalbody"):
            inner = getattr(node, field, None)
            if not isinstance(inner, list):
                continue
            if (field == "orelse" and isinstance(node, ast.If) and len(inner) == 1 and isinstance(inner[0], ast.If)
                    and lines[inner[0].lineno - 1].encode("utf-8")[inner[0].col_offset:].startswith(b"elif")):
                visit(inner[0], d)
            else:
                block(inner, d + 1)
        for handler in getattr(node, "handlers", []):
            block(handler.body, d + 1)
        for case in getattr(node, "cases", []):
            for number in range(case.pattern.lineno, case.body[-1].end_lineno + 1):
                depth[number] = d + 1
            block(case.body, d + 2)

    block(tree.body, 0)
    return depth


class Own:
    """An own computation of (REG-FINGERPRINT-03) for one source text."""

    def __init__(self, source):
        self.tree = parse(source)
        self.lines = source.split("\n")
        self.depth = own_depths(self.tree, self.lines)
        masked = [list(line) for line in self.lines]
        for token in tokenize.generate_tokens(io.StringIO(source).readline):
            if token.type == tokenize.COMMENT:
                row = masked[token.start[0] - 1]
                row[token.start[1]:] = [" "] * (len(row) - token.start[1])
        for node in ast.walk(self.tree):
            if isinstance(node, DEFS + (ast.Module,)) and ast.get_docstring(node, clean=False) is not None:
                doc = node.body[0]
                for number in range(doc.lineno, doc.end_lineno + 1):
                    raw = self.lines[number - 1].encode("utf-8")
                    a = len(raw[:doc.col_offset].decode("utf-8")) if number == doc.lineno else 0
                    b = len(raw[:doc.end_col_offset].decode("utf-8")) if number == doc.end_lineno else len(raw.decode("utf-8"))
                    masked[number - 1][a:b] = [" "] * (b - a)
        self.clean = [re.sub(r"\s+", " ", "".join(row)).strip() for row in masked]

    def lines_of(self, symbol):
        def pick(scope, name):
            name, _, k = name.partition("#")
            same = [n for n in scope if isinstance(n, DEFS) and n.name == name]
            return same[int(k or 1) - 1]
        if symbol == "<module>":
            inside = {i for n in self.tree.body if isinstance(n, DEFS) for i in range(span(n)[0], span(n)[1] + 1)}
            return [i for i in range(1, len(self.lines) + 1) if i not in inside]
        head, _, member = symbol.partition(".")
        node = pick(self.tree.body, head)
        if member == "<class>":
            inside = {i for n in node.body if isinstance(n, DEFS) for i in range(span(n)[0], span(n)[1] + 1)}
            return [i for i in range(span(node)[0], span(node)[1] + 1) if i not in inside]
        if member:
            node = pick(node.body, member)
        return list(range(span(node)[0], span(node)[1] + 1))

    def text(self, symbols):
        out = []
        for symbol in symbols:
            numbers = self.lines_of(symbol)
            base = 0 if symbol == "<module>" else self.depth[numbers[0]]
            out.append("\n".join("    " * (self.depth[i] - base) + self.clean[i - 1] for i in numbers if self.clean[i - 1]))
        return "\n".join(out)

    def fingerprint(self, symbols):
        return hashlib.sha256(self.text(symbols).encode("utf-8")).hexdigest()[:16]


def own_symbols(source):
    """The symbols of the units of a source, in the order of (REG-NAMING-01)."""
    def numbered(body):
        seen = {}
        for node in body:
            if isinstance(node, DEFS):
                seen[node.name] = seen.get(node.name, 0) + 1
                yield node, node.name + ("#%d" % seen[node.name] if seen[node.name] > 1 else "")
    out = ["<module>"]
    for node, symbol in numbered(parse(source).body):
        members = list(numbered(node.body)) if isinstance(node, ast.ClassDef) else []
        if members and "#" not in symbol:
            out.append(symbol + ".<class>")
            out += [symbol + "." + inner for _, inner in members]
        else:
            out.append(symbol)
    return out
