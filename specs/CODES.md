# Identification codes for the scripts -- specification

| Date | Change |
|---|---|
| 2027-01-02 | v1. The campaign's first two waves: sec. 1 to 5, Blocks 0 to 3. Plan approved by the user (D-373), on the answers of D-371 and the directive of D-370. |
| 2027-01-02 | v2, amendment 1 `[orchestrator]` (D-374), on two issues raised by the implementer of Block 2 and reproduced. (a) Sec. 2 and (REG-NAMING-01): the k-th class of one name in a scope, k >= 2, is one unit, whole, with the symbol `name#k`, whatever its body holds; before, the naming asked for the class's own statements and members, for which sec. 2 has no symbol (no such class in the six areas). (b) (REG-NAMING-01): what a unit with `#k` names says which definition it is. (c) Sec. 4: the result does not depend on the Python version for the files that parse under it; whether a file parses and the words of a `*` row are those of the Python that wrote the table (`x = f"{"a"}"` parses from 3.12 on and not before). (d) Block 2: the choices of the implementation that the entry did not state are written into it. Blocks concerned: 1 (oracle 6 gains the case of (a)) and 2. |
| 2027-01-02 | v3, amendment 2 `[orchestrator]` (D-375), on an issue raised by the implementer of Block 1 and reproduced with revision 03's own file, and on its report. (a) Block 1, oracle 9: the problems about a row come in the table's order, as under revision 03, so "the result does not depend on the order of the rows" is restricted to a table whose rows can be read and that has one revision per stem in force; as first written it contradicted the change scope's "must not change" (two unreadable rows swapped swap their two problems under revision 03 too). (b) (REG-CHECK-04), point 9, new: in an area whose markers are `later`, a code in force whose file is not among the area's source files is a problem; revision 03 caught such a code only as a code without a marker, which `later` no longer reports. (c) Block 1, change scope: the changes it did not name are named (a source file that is not UTF-8 text is a problem where revision 03 ended with an error; a problem about a row names the table's path). (d) Block 1: the choices of the implementation that the entry did not state are written into it. (e) The example of (REG-NAMING-01) named a file that is not on this branch; it now names one that is. Block concerned: 1. |
| 2027-01-02 | v4. Blocks 1 and 2 merged after the gate; Block 3 done (4,815 codes in six areas and 5 in REG; the check gives 0 problems). Wording only: three sentences of the paragraph "Stated with amendment 2" and the condition of oracle 9 are made to say exactly what the code does, as the implementer read them; Block 3's entry says how the table of REG is made (five codes, one per algorithm, as the entries of Blocks 0 to 2 name them) and gives the results; sec. 7 gains a question. |
| 2027-01-02 | v5, amendment 3 `[orchestrator]` (D-376), on the change audit of Block 1 (`specs/change_audits/2027-01-02_1320_codes-block1.md`, findings A1 to A7, A1 and A3 reproduced). (a) A1, lost behaviour, restored: `files_of` (Block 0) chose the files of an area with `glob`, which leaves out names that start with a dot, enters `__pycache__` and follows linked folders; revision 03 of the check did none of the three, so a hidden source file would have left the coverage in silence. `files_of` now walks the tree as revision 03 did; REG-PATHS-02. No file of the repository is concerned, and the tables do not change. (b) A3, lost behaviour, to be restored by the blocks' implementers: the check could be started with `python3 -I` and with `python3 -m`; sec. 4 now asks it of the three modules. (c) A2, A4 and A6 are declared in Block 1's change scope and in sec. 6; A5 and A7 need no change. Blocks concerned: 0 (the orchestrator), 1 and 2. |
| 2027-01-02 | v6, amendment 4 `[orchestrator]` (D-377), on the independent final check (`specs/test_reports/2027-01-02_1320_incremental.md`, PASS WITH ISSUES: no blocker, no major, findings F1 to F8 and S1 to S6, all eight reproduced). (a) F1: the text of a pseudo-symbol marks where functions and classes stand between its statements, so that a statement moved across one changes the fingerprint (REG-FINGERPRINT-04). `[corrected 2027-01-02: withdrawn by amendment 6]` (b) F4: a row `*` of a file that can be parsed is a problem. (c) F8: a pattern of the index that matches no file is a problem. (d) F3: a source file is read with a byte order mark at its start left out. (e) F5, F6 and the audit's A3: the errors `normalised` raises, the compiler's warnings silenced, the three ways of starting (REG-CHECK-05, REG-ADOPT-02). (f) F2 is stated as a limit and put to the user (sec. 7, question 3): it is the reach of the coverage rule, on which the user decided once (D-368). (g) F7 and S1 to S6: wording. Blocks concerned: 1 and 2 (code), 0 (wording), 3 (the tables are made again). |
| 2027-01-02 | v7, amendment 5 `[orchestrator]` (D-378): (REG-FINGERPRINT-04) as written an hour earlier in amendment 4 put the line `<definitions>` only between two runs that both hold kept lines, so that `N = 2` before `def f(a=N)` and after it, with nothing else in the module, still had one text. Found by the orchestrator while preparing the test of every module, before any code with the first wording was merged. Now the line stands wherever functions or classes stand: also before the first kept line and after the last. Block concerned: 1. |
| 2027-01-02 | v8, amendment 6 `[orchestrator]` (D-378): (REG-FINGERPRINT-04) is withdrawn before any code with it is merged; the fingerprint stays REG-FINGERPRINT-03 and no table changes. While preparing its test on every module the orchestrator found that the wording of amendment 5 does not give what it states either: with `def a`, `S`, `def D`, `def b`, the statement `S` moved below `D` leaves the text `<definitions>`, `S`, `<definitions>` as it was. A text that changes at every move of a statement across a function must also change when a function is added before a statement, so there is a real choice between catching every such move and leaving a module's code alone when a function is added. That is the third wording of one clause: by the rule of the fan-out it goes to the user (sec. 7, question 4), and F1 is a stated limit until then. The points 10 to 15 of amendment 4 stand. Block concerned: 1. |
| 2027-01-02 | v9. Blocks 1 and 2 merged again after amendments 3 to 6 (REG-CHECK-05, REG-ADOPT-02; the fingerprint stays REG-FINGERPRINT-03, its region drawn again without the class that reads a file); Block 3's results with the final tools; the index states the limits of the check. |
| 2027-01-02 | v10, amendment 7 `[orchestrator]` (D-379), on the second change audit (`specs/change_audits/2027-01-02_1415_codes-amendments3-6.md`: undeclared differences, 1 major, 4 minor, 2 notes, none showing on this repository) and the second final check (`specs/test_reports/2027-01-02_1415_incremental.md`: PASS WITH ISSUES, 1 minor, 5 notes); A1 (the tester's F9), A2, A4 and A5 reproduced. (a) A1: since amendment 3 a link that leads nowhere is listed as a file, and the generator ended with a traceback on it; now it refuses with a message and writes nothing. (b) A4 and the tester's F12: one function of Block 0 reads a source file for the check and for the generator, and a truncated byte order mark is again not UTF-8 text. (c) A5: a pipe, a socket or a device is not a source file. (d) A3: the check again turns a ValueError of a row (a null byte in a file's name) into one problem. (e) A2: in a pattern, `.` and empty components are left out, `**` as the last component needs a name, and a pattern with `..` matches no file. (f) Stated: F10 (one Python version decides what parses), F11 (the folder a pattern names before its first wildcard is entered whatever it is), S1 to S3, A6; A7 and F13 corrected. Blocks concerned: 0 (the orchestrator), 1 and 2. |
| 2027-01-02 | v11. Third round on `5c763ee`: the final check passes with issues (no blocker, no major, 2 minor, 4 notes: `specs/test_reports/2027-01-02_1505_incremental.md`); the change audit still finds one major undeclared difference and 3 notes (`specs/change_audits/2027-01-02_1505_codes-amendment7.md`). The major one, new with amendment 7: a source file in a folder that can be listed but not entered is left out in silence. As announced in D-379 the orchestrator stops here (D-380): no code is changed, the blocks keep their status, and the choice is the user's (sec. 7, question 5). One wrong cell of the table of REG corrected. |

Branch: `sci/codes`, made from `sci/coarse` at `5b3d341` (the reference branch, D-371). It goes into `sci/coarse`
by fast-forward after each wave, with the user's yes. Waves C1 and C2 add files under `specs/` only.

## 1. Goal

Every equation and every implementation of an algorithm in the scripts carries an identification code, kept in
one register with its history, so that the parts of the code can be tracked and a change to one part cannot
change another part unnoticed (the user, D-370; `scientific-coding`, section 12). The scripts of the reference
branch are 325 source files outside the tests, 144,146 lines, 3,537 functions and 223 classes `[counted on
5b3d341, D-371]`. The campaign has four waves (D-373):

- C1: the register's check on the reference's line, and a generator that lists what to register.
- C2: every area registered, mechanically, without touching a source file.
- C3: what each code names (the equation in full notation or the specification's item; which definitions are
  plumbing; where a function needs finer codes), area by area, reviewed by the user.
- C4, later: marker comments in the source, the codes in the records of every run, entry points that refuse
  to start when the check fails.

This file specifies C1 and C2. Not in them, by the approved plan: the 61 shell and job scripts; the file
`Inference_object.py`, which does not parse (invalid syntax at line 470) and is listed as not registered.
Found while planning and outside the six areas: 85 Python files under `docs/` and `specs/roadmap/roadmap.py`;
they are not registered and are named in the register's index.

## 2. Words

- A **code**: `<AREA>-<PART>-...-<NN>`, capitals, digits and hyphens: the area, one or more parts, and a
  two-digit revision from `01`. Its **stem** is the code without the revision. An area and a stem never change,
  and a code is never reused.
- An **area**: a named set of source files (sec. 3). A code belongs to the area its first part names.
- A **symbol** names lines of one source file. Kinds, with `name` a Python identifier:
  - `name`: a function, a class or an assigned name that is a direct statement of the module;
  - `Class.name`: a method, a nested class or an assigned name that is a direct statement of the body of the
    module-level class `Class`;
  - `name#k` and `Class.name#k`, k >= 2: the k-th function or class of that name among the direct statements
    of its scope, in source order (a property's setter after its getter); without `#k` the first is meant.
    On a class, `name#k` names the whole class, its members included: no symbol names a member or the own
    statements of the k-th class of one name, k >= 2 `[amendment 1]`;
  - `<module>`: the module's own statements, that is every line of the file that lies in no function or class
    which is a direct statement of the module;
  - `Class.<class>`: the class's own statements, that is every line of the class (its decorators and header
    included) that lies in no function or class which is a direct statement of its body.
  The last two are the **pseudo-symbols**. A function or class lies on the lines from its first decorator to
  its last line. A definition inside an `if`, `try`, `with`, `for` or `while` is not a direct statement: it
  belongs to the pseudo-symbol of the module or class that holds it.
- A **region**: the lines of the symbols the register gives for a code, all in one file.
- A **fingerprint**: 16 hexadecimal digits computed from a region's text (REG-FINGERPRINT-03, Block 1).
- A **marker**: a comment whose first token is a code, in a file scanned for the code's area. Any other
  occurrence of a code in a scanned file is a **citation**.
- A **definition**: a function, a class or an assigned name that is a statement of a module (also inside an
  `if`, `try`, `with`, `for` or `while` at module level) or of a class body. An import is not a definition.
- A **test file**: a file in a folder named `tests`, or whose name starts with `test_`. It holds citations and
  no equation: it is scanned, and nothing in it is registered `[amendment 4: "or named test_*.py" as first
  written; the rule of revision 03 and of the code never looked at the ending, and every pattern ends in .py]`.
- The **index**: `specs/REGISTER.md`. A **table**: the file that holds the codes of one area.

## 3. The register's layout (the contract between the blocks)

**The index**, `specs/REGISTER.md`, holds the rules in words and, under the heading `## Areas`, one table:

```
| Area | What it covers | Scanned | Table | Markers |
|---|---|---|---|---|
| TOOL | the tool | `sbitool/**/*.py` | `specs/register/TOOL.md` | later |
```

- Area: `[A-Z][A-Z0-9]*`, each once.
- Scanned: one or more patterns, each in backticks, separated by commas; a pattern is a path from the
  repository's top with `/` as separator, in the syntax of Python's `glob` with `**` for any depth of folders.
- Table: the path of the area's table, in backticks.
- Markers: `required` (every code in force has exactly one marker) or `later` (a code may have no marker yet).

**A table** has the five sections of the register as the check has read them since its revision 03, found by
their headings `## 1` to `## 5`:

1. `## 1. Codes in force`: `| Code | What it names | Statement | Where | Fingerprint | Since | Block |`; the cell
   "Where" is the file in backticks, then each symbol in backticks.
2. `## 2. History`: `| Code | Date | Commit | Decision | What changed | Evidence | Results produced with it |`.
3. `## 3. Rewrites without a new revision` (read by people only).
4. `## 4. Retired`: the code in the first cell.
5. `## 5. Not registered`: `| File | Definition | Why it has no code |`, file and definition in backticks. New
   here: the definition `*` stands for the whole file, which is then not parsed and has no code (a file that
   cannot be parsed).

A pipe inside a cell is written with a backslash before it; a file whose name holds a pipe or a backtick
cannot be written in a table. New here, before section 1, a table may hold one
**adoption line**:

```
Adopted: 2027-01-02, commit 5b3d3418, decision D-373
```

In a table with an adoption line, revision `01` of an adopted code is the code as it stood at that commit, and
it needs no row in section 2: the rows of a stem there run `02, 03, ...` or `01, 02, ...` in order up to the
revision in force; for a code at `01` there is no row, or the one row `01`. Without the line they run
`01, 02, ...` as before. A code created after the adoption commit gets its row `01` in section 2 and names its
own commit in the cell "Since"; the check cannot tell it from an adopted code and does not ask for the row
(a stated limit) `[amendment 4, S2 and S3]`.

**The areas of this branch** (Block 3 writes them into the index):

| Area | Scanned | Source files | Markers |
|---|---|---|---|
| TOOL | `sbitool/**/*.py` | 35 | later |
| PIPE | `hpc/pipeline/**/*.py` | 72 | later |
| JOINT | `hpc/joint/**/*.py` | 68 | later |
| DSN | `hpc/dsn/**/*.py` | 99 | later |
| HPC | `hpc/*.py` | 46 | later |
| ROOT | `*.py` | 5 | later |
| REG | `specs/register_check.py`, `specs/register_adopt.py`, `specs/register_paths.py` | 3 | required |

None of these names is the first part of a word of the form of a code anywhere in the existing scripts
`[checked on 5b3d341: the only such words are two of the form V-VT-40 in a deprecated file]`.

## 4. Conventions of the blocks

- Python 3.9 grammar, standard library only, pure ASCII, LF line ends (`hpc-python-compat`).
- Paths handed between functions are relative to the repository's top, with `/`.
- No function writes outside the paths it is given; the check writes nothing.
- Every function is deterministic: its result depends on the files' contents alone, not on the order in which
  the system lists them, nor on the Python version (3.9 to 3.13) for the files that parse under that version.
  Whether a file parses, and the words of the cell "Why it has no code" of a `*` row, are those of the Python
  that wrote the table; that cell is read by people only `[amendment 1]`.
- A source file is read as UTF-8 text, a byte order mark at its start left out: Python runs such a file
  `[amendment 4]`. One that is not UTF-8 text is treated as a file that cannot be parsed. The check and the
  generator read a source file with one function, `register_paths.read_source`, and in no other way
  `[amendment 7]`.
- One Python version decides what can be parsed. A file whose syntax only some versions accept has codes
  under those and a row `*` under the others, so its table cannot give 0 problems under all of them: the
  tables are written and checked under the oldest version in use. The scripts follow the grammar of Python
  3.9, and no file of this repository is concerned `[amendment 7, the second final check's F10]`.
- Each block has a smoke test made from `assets/smoke_test_template.py`, run as a script and through pytest.
- Each of the three modules `register_paths.py`, `register_check.py` and `register_adopt.py` can be imported
  and, where it has a command line, started in three ways: `python3 specs/<name>.py` from any folder, the
  same with `python3 -I`, and `python3 -m specs.<name>` from the repository's top. A module that imports
  another of the three puts its own folder on the import path first, if it is not there
  `[amendment 3; revision 03 of the check stood alone and could be started in all three ways]`.
- Problems are strings that name the code and the file, as in revision 03.

## 5. Blocks

### Block 0: where the register's parts are

- Module: `specs/register_paths.py`; smoke test `specs/test_register_paths.py`.
- Step: C1. Written by the orchestrator with the contract, because Blocks 1 and 2 both read it.
- Public API:
  - `AREA_RE`, `MODES = ("required", "later")`
  - `cells(line) -> list[str]`: the cells of a table row, exactly as revision 03's `_cells` gave them: the
    line stripped of blanks and of its outer pipes, split at the pipes that have no backslash before them,
    each cell stripped; an escaped pipe stays in its cell with its backslash.
  - `read_areas(register) -> dict`: `{area: {"covers": str, "patterns": tuple[str, ...], "table": str,
    "markers": "required" | "later"}}`, in the order of the index's table. ValueError, naming the line, for:
    no heading `## Areas` or no row under it; a row without five cells; an area that does not match `AREA_RE`
    or comes twice; a cell "Scanned" without a path in backticks; a cell "Table" without a path in backticks or
    with more than one; a mode outside `MODES`.
  - `read_source(path) -> str` `[amendment 7]`: the text of a source file as the register's tools read it:
    the file's bytes, a whole byte order mark at their start left out, decoded as UTF-8, the line ends
    `\r\n` and `\r` turned into `\n` as when Python reads text. For a file without a byte order mark it is
    what `open(path, encoding="utf-8").read()` gives. Raises OSError for a file that cannot be opened (a link
    that leads nowhere, no permission) and UnicodeDecodeError for bytes that are not UTF-8, a file that holds
    only the first one or two bytes of a byte order mark included; the error's `object` is the whole of the
    bytes after the mark, so that `start` counts from the file's first byte of text.
  - `files_of(root, patterns) -> list[str]`: the files under `root` whose path matches any of the patterns,
    as paths from `root` with `/`, each once, sorted. A pattern is matched component by component: `**`
    stands for any number of folders, none included; any other component is matched against one name with
    `fnmatch.fnmatchcase` (`*`, `?`, `[...]`), and a name that starts with a dot is matched like any other.
    The tree is walked as revision 03's `_source_files` walked it: a folder named `__pycache__` is not
    entered, a linked folder is not followed, and every name that is not a folder counts as a file, a link
    that leads nowhere included (the check then reports that it cannot read it). A folder named `.git` is
    not entered either. For a pattern without `**` no folder deeper than the pattern is entered
    `[amendment 3: as first written, with glob, "folders whose name starts with a dot are not entered"; and
    glob also left out hidden files, entered __pycache__ and followed linked folders]`.
    With amendment 7: a name counts as a file when it is a regular file, also through a link, or a link that
    leads nowhere; a pipe, a socket and a device do not (under amendment 3 they did, and reading one never
    ends). In a pattern, a component `.` and an empty component are left out (`./src//*.py` is `src/*.py`);
    `**` as the last component stands for one or more names (`a/**` is every file below `a`, and `a/b.py/**`
    is not the file `a/b.py`); a pattern with a component `..` matches no file, which the check reports
    (point 11). The rules on `__pycache__`, `.git` and linked folders hold
    below the folder the pattern names before its first wildcard: that folder itself is entered whatever it
    is, as revision 03 entered an area's folder `[the second final check's F11]`.
  - `is_test_file(relative) -> bool`: the rule of sec. 2.
  - `base_of(pattern) -> str`: the folders of a pattern before its first component that holds `*`, `?` or `[`,
    and before its last component in any case: `sbitool/**/*.py` gives `sbitool`, `hpc/*.py` gives `hpc`,
    `*.py` gives the empty string, `specs/register_check.py` gives `specs`; with amendment 7, `.` and empty
    components left out first (`./src/*.py` gives `src`).
- Inputs and outputs: as above; text files are read as UTF-8.
- Library calls: `os.walk`, `fnmatch.fnmatchcase`, `os.path`, `re`. Custom code: the parsing of the table,
  and the matching of a path against a pattern (`glob.glob` and `pathlib.Path.glob` were considered: the
  first leaves out names that start with a dot before Python 3.11 and cannot leave `__pycache__` out or stop
  at a linked folder; the second changed between 3.9 and 3.13).
- Identification codes: REG-PATHS-03 (all of the module); REG-PATHS-01 was the module with `glob`,
  REG-PATHS-02 the module of amendment 3.
- Change scope of amendment 7 (old: the module and its smoke test at `defbdb4`). Changes: `read_source`,
  new; in `files_of`, what counts as a file, the components `.` and empty left out, `**` as the last
  component; in `base_of`, the components `.` and empty left out; the docstring of `is_test_file`; the
  marker comment becomes REG-PATHS-03; the smoke test gains their cases. Must not change: `cells`,
  `read_areas`, `is_test_file`; `base_of` for a pattern without a component `.` or empty; the list
  `files_of` returns for patterns without a component `.`, `..` or empty and without `**` as the last
  component, on a tree without a pipe, a socket or a device (so: the files of the seven areas of this
  repository, the seven tables, and the check's result on it).
- Change scope (amendment 3; old: the module at `392ecfb`). Changes: `files_of` as above, with its helper
  and the constant of the folders that are not entered; the marker comment becomes REG-PATHS-02; the smoke
  test's oracle 2. Must not change: `cells`, `read_areas`, `is_test_file`, `base_of`; for a tree without a
  name that starts with a dot, without `__pycache__` and without links, the list `files_of` returns (so the
  seven tables of `specs/register/` and the check's result on this repository).
- Test oracles: 1. a written index gives the expected dictionary, order included; 2. `files_of`: the exact
  list on a made-up tree with `**`, a plain file, two patterns that overlap, a hidden file, a hidden folder,
  `__pycache__`, `.git`, a linked folder, a linked file and a link that leads nowhere; against
  `glob.glob(..., recursive=True)` on a tree without those; against revision 03's `_source_files` (read from
  the contract commit) for a folder given as `<folder>/**/*.py`; 3. each ValueError by its own case; 4.
  `is_test_file` and `base_of` on the cases of this entry; 5. escaped pipes in `cells`; 6. same result
  whatever the order in which the tree was created; 7. (amendment 7) `read_source`: the exact text for a file
  with `\r\n` and `\r` line ends and for one with a byte order mark; UnicodeDecodeError for a byte that is
  not UTF-8 and for a file of one or two bytes of the mark, OSError for a link that leads nowhere; the same
  text as `open(path, encoding="utf-8").read()` on every file of the seven areas of this repository;
  `files_of` does not list a named pipe, lists a link that leads nowhere, gives for `./src//*.py` what
  `src/*.py` gives, nothing for a pattern with `..`, and nothing for `a/b.py/**` with `a/b.py` a file.
- Data flow: read by Blocks 1 and 2.
- Confirmed: by the user with the plan (D-373).
- Status: smoke-tested 2027-01-02 (revision 03, amendment 7: 9 of 9 checks that apply, on Python 3.9, 3.10,
  3.11, 3.12 and 3.13; written and run by the orchestrator). Must not change, checked against the module of
  `defbdb4`: `cells`, `read_areas` and `is_test_file` have the fingerprints they had; `base_of` gives the
  same for every pattern of the index; the files of the seven areas are the same (415 files); `read_source`
  gives, for every one of them, the text `open(path, encoding="utf-8").read()` gives. Before it:
  smoke-tested 2027-01-02 (revision 02, amendment 3: 7 of 7 checks that apply, on Python 3.9, 3.10,
  3.11, 3.12 and 3.13; written and run by the orchestrator). Must not change, checked: `cells`, `read_areas`,
  `is_test_file` and `base_of` have the fingerprints they had; the files of the seven areas of this
  repository are the same under the two rules (415 files, test files included); the six generated tables,
  made again on a copy, are the same bytes; the check gives 0 problems. Revision 01 was smoke-tested the same
  day, 6 of 6 checks.

### Block 1: the check, revision 04

(The block keeps the name it got in the plan. The check's code is now REG-CHECK-06: revision 04 was the block
as first merged, 05 came with amendment 4, 06 with amendment 7.)

- Module: `specs/register_check.py`; smoke test `specs/test_register_check.py`. Both start from the files of
  `sci/posttrain` at `09f2c2f` (revision 03), copied here unchanged by the contract commit.
- Step: C1. An implementer agent.
- Mathematics:
  - (REG-FINGERPRINT-03) `normalised(path, symbols)`: for each symbol in the order given, the lines it names
    (sec. 2), each with its comment removed and the docstrings cut out exactly (the docstring of the module,
    of a class and of a function, wherever it lies on those lines), every run of whitespace collapsed to one
    space, the line stripped, empty lines dropped; each kept line prefixed by four spaces per level of block
    nesting below the symbol's first line (for `<module>`: below the file's first line); the lines joined by
    newlines, in source order; the symbols' texts joined by a newline. The fingerprint is the first 16
    hexadecimal digits of the SHA-256 of that text in UTF-8. Revision 03 adds the pseudo-symbols and `#k`; for
    every symbol revision 02 knew, the text and the fingerprint are the same as under revision 02.
    Stated limits: whitespace inside a string literal is collapsed like any other, and a blank line inside
    one is dropped like any other; only the length of a run of blanks is ignored (`x=1` and `x = 1` differ);
    a statement that shares a line with the end of a function or class (after a semicolon) goes with that
    function or class. `normalised` also accepts a dotted name of more than two parts and a name inside a
    function (`A.B.c`, `f.x`), as revision 03 did; sec. 2 does not list them and the register's tools never
    write them.
  - Stated limit `[the final check's F1; amendments 4 to 6; put to the user, sec. 7, question 4]`: the
    lines of a pseudo-symbol are joined in source order with nothing to show where the functions and classes
    of its scope stand among them. A statement moved across a function or a class, with no other change,
    keeps every fingerprint, also when the move changes a result: `N = 1`, `def f(a=N)`, `N = 2` has the
    text of `N = 1`, `N = 2`, `def f(a=N)`, in which the default of `f` is another. Two wordings of a
    revision 04 that would mark those places (amendments 4 and 5) were written and withdrawn the same day,
    before any code with them was merged: a text that changes at every such move also changes when a
    function is added before a statement, and whether that is wanted is the user's choice. Until then such a
    move is left to the change audit, which reads every changed line.
  - (REG-CHECK-04) `check(root, register)` returns the list of problems, empty when there is none. It reads the
    areas from the index (`register_paths.read_areas`), the files of each area (`files_of`), and each area's
    codes from its table. Revision 03's problems stand, with the same wording wherever their condition is the
    same: a region's fingerprint differs from the table's; a marker's code is not in force, or stands outside
    its region, or twice; a citation names a code that is not in the register or a revision other than the
    one in force; the history of a stem does not run in order up to the revision in force (with the adoption
    rule of sec. 3); a retired code in force; two revisions of one stem in force; a row that cannot be read;
    a file or symbol that is missing; a source file that cannot be scanned or parsed; a marker of an area
    that is not in the index; a definition of a scanned source file that lies in no region and is not listed
    in section 5; a wrong row of section 5. Changed or new with revision 04:
    1. the areas, their patterns, tables and marker modes come from the index: the constant `AREAS` and the
       argument `areas` of `check` are gone; an index that cannot be read is one problem, with the message of
       `read_areas`; a table that is missing is one problem;
    2. a code in a table whose first part is not the table's area is a problem;
    3. in an area whose markers are `later`, a code in force without a marker is not a problem; more than one
       marker, a marker outside its region and a marker of a code not in force stay problems;
    4. the adoption line (sec. 3): the key "adopted" of `read_register`, and the history rule;
    5. a row `*` of section 5: the file is not parsed and none of its definitions is reported; without such a
       row a file that cannot be parsed is the problem it was;
    6. a definition is in a region when its lines lie within the lines of a symbol of a code in force in the
       same file, pseudo-symbols included; a class is also in a region when every definition of its body is;
    7. each source file is read, tokenized and parsed once in a call of `check`, whatever the number of codes
       registered in it;
    8. `main` gains `--area`, to check or print the codes of the areas named only;
    9. in an area whose markers are `later`, a code in force whose file is not one of the area's source files
       (the files its patterns match, test files apart) is a problem; with `required` nothing is added: such
       a code shows as a code without a marker, as under revision 03 `[amendment 2]`.
    Stated with amendment 2, as implemented: a file with a `*` row is neither tokenized nor parsed, it is
    searched as plain text, and a code in it is a citation, never a marker; a code in force whose file has a
    `*` row is one problem; a table that is missing or cannot be read is one problem, and what concerns
    its area's own codes and the coverage of its files is then not reported (in those files, citations of
    other areas' codes and markers of areas that are not in the index still are); a code in the wrong table is one problem and
    still counts as registered, with its history; a row of section 5 is accepted in any area's table; the
    adoption line is the first line before `## 1` that starts with `Adopted: ` and has a text after it (one
    without a text is skipped); with `--area` the whole check runs and only the problems about the areas named
    are shown (by a code's area, a row's table, or the areas that scan a file), and an area that is not in an
    index that can be read gives a message and the return value 2 (an index that cannot be read is the one
    problem of point 1, with the return value 1).
  - (REG-CHECK-05) `[amendment 4]` As (REG-CHECK-04), and:
    10. a row `*` whose file can be parsed, by the Python that runs the check, is a problem that names the
        table and the file: the file is to be registered. Nothing else is reported about the file, as for
        any file listed whole. This replaces "is not parsed" in point 5 and in the paragraph above `[F4]`;
    11. a pattern of the index that matches no file is a problem that names the area and the pattern, one
        per such pattern `[F8]`;
    12. the compiler's warnings are silenced while a source file is parsed: the list of problems is the same
        when Python is started with `-W error`, and a run prints no warning `[F6]`;
    13. a source file is read as sec. 4 says, a byte order mark left out: such a file is parsed and checked
        like any other `[F3]`;
    14. `normalised` and `fingerprint` raise SyntaxError for a file that is not UTF-8 text or that holds a
        null byte, under every Python version `[F5]`;
    15. the module can be started in the three ways of sec. 4 `[the audit's A3]`.
    A code in the wrong table is one problem for the code in force and one for each revision of it that the
    history of that table names `[S4: "one problem" as first stated]`.
    In point 10, "nothing else is reported about the file" means: as for any file listed whole. A wrong
    citation found in its text and a code in force in it are still reported; an empty reason in the same row
    is not `[the second final check's S1]`.
  - (REG-CHECK-06) `[amendment 7]` As (REG-CHECK-05), and:
    16. a source file is read with `register_paths.read_source` and in no other way, so that a file that
        holds only the first one or two bytes of a byte order mark is not UTF-8 text again (under
        revision 05 it was read as an empty file) `[the second audit's A4, the second final check's F12]`;
    17. a ValueError raised while a row's file is opened or its symbols are resolved, which does not come
        from the file's contents (a null byte in the file's name; a number after `#` too long to read), is
        one problem that names the code and the file, as under revision 04, and not the end of the check
        `[the second audit's A3]`.
    Stated limit `[F2; put to the user, sec. 7]`: coverage is counted in definitions (point 6, and revision
    03). A scanned source file, or a class, whose own statements hold no definition (a script made of
    statements only; a module whose own statements are its imports; a class without a field) can be without
    a code, and the check does not say so. The first pass gives each of them a code; nothing in the check
    makes the code stay.
- Public API: `normalised(path, symbols) -> str`; `fingerprint(path, symbols) -> str`; `read_register(path)
  -> dict` with the keys "in_force", "history", "retired", "unregistered", "unreadable" as before and
  "adopted" (the text after `Adopted: `, or None); `check(root, register="specs/REGISTER.md") -> list[str]`;
  `main(argv=None) -> int` with `--root`, `--register`, `--print`, `--area`; `DIGITS = 16`.
- Inputs: a repository's top folder; the index's path from it. Outputs: as above; `normalised` and
  `fingerprint` raise FileNotFoundError, KeyError (the symbol that is not in the file) or SyntaxError (a file
  that cannot be parsed, is not UTF-8 text or holds a null byte).
- Library calls: `ast`, `tokenize`, `hashlib`, `re`, and `register_paths` for the index, the files, the test
  files and the cells. Custom code: the normalisation and the comparison, as in revision 03.
- Identification codes: REG-FINGERPRINT-03, REG-CHECK-06 (marked in the source; the orchestrator writes their
  rows). REG-CHECK-04 was the module as merged at `33f6791`, REG-CHECK-05 the module at `defbdb4`. The normalisation is not changed by amendment 4
  `[amendment 6]`. Decided at the gate: the class that reads a file, `_Source`, which the points 12 to 14
  change, is taken out of the region of REG-FINGERPRINT-03 and put into that of REG-CHECK-05, where the
  other reading (`_Files`) is; the eleven functions that stay in the region of REG-FINGERPRINT-03 have not
  changed (the table of REG, section 3).
- Change scope of amendment 7 (old: `specs/register_check.py` and its smoke test at `defbdb4`). Changes: the
  points 16 and 17; the marker comment of the check becomes REG-CHECK-06; the smoke test gains their cases.
  Must not change: the text of `normalised` and the fingerprint of every symbol of every file; the list of
  problems, order and wording included, for every tree and register except in the two cases of the points
  16 and 17; `read_register`; the command line and the three ways of starting; the silenced warnings.
- Change scope of amendment 4 (old: `specs/register_check.py` and its smoke test at `392ecfb`). Changes:
  the points 10 to 15; the marker comment of the check becomes REG-CHECK-05; the smoke test gains their
  cases; in the table of REG, `_Source` moves from the region of REG-FINGERPRINT-03, which keeps its
  revision, to the region of REG-CHECK-05; with point 14, `--print` shows SyntaxError where it showed
  UnicodeDecodeError for a code whose file is not UTF-8 text; a pattern without a file is reported also when
  the area's table is missing, and once when it is written twice. Must not change: the text of `normalised` and the fingerprint of every symbol, pseudo-symbols
  included, for every file without a byte order mark `[amendment 6]`; for a tree without a byte order mark,
  whose index has no pattern without a file and no row `*` of a file that can be parsed, the list of
  problems, order and wording included; `read_register`; the command line; everything the
  change scope below says must not change, in its reproducing setting, for such a tree.
- Change scope of revision 04 (old: the contract commit, whose two files are those of `sci/posttrain` at
  `09f2c2f`). Changes: the nine points of (REG-CHECK-04) `[S1: "the eight points above" as first written]`; the pseudo-symbols and `#k` in `normalised`, `fingerprint` and wherever a
  symbol is resolved; `AREAS`, `_source_files`, `_is_test_file` and `_cells` give way to the index and to
  `register_paths`; the two marker comments become REG-FINGERPRINT-03 and REG-CHECK-04; the smoke test is
  adapted to the index and the tables and extended; point 9; a source file that is not UTF-8 text or holds a
  null byte is a problem (revision 03 ended with an error); a problem about a row names the path of the
  table that holds it (revision 03 named the one register) `[amendment 2]`; with more than one area the
  problems about rows come table by table, in the sorted order of the areas (revision 03 read one register
  from top to bottom), the set of problems being the same; the module imports `register_paths`; in the smoke
  test, the check of the repository's own register is skipped when the repository has no index (it was
  reported as TODO) and its three deliberate changes are made in a file of this branch (they were made in
  `hpc/posttrain/`, which is not on it) `[amendment 3, the audit's A2 to A4]`. Must not change: for every symbol of the four kinds of
  revision 02 (a function, a class, `Class.name`, an assigned name), in any file, the text of `normalised`
  and the fingerprint; the wording of every problem whose condition is the same; the order in which
  revision 03's problems come for one area; what `read_register` returns under its five old keys for a table
  without an adoption line and without a `*` row; the meaning of `--root`, `--register` and `--print`.
  Reproducing setting: a register with one index row per area of the old constant, each pointing to one
  table, markers `required`, no adoption line, no pseudo-symbol: the list of problems is the one revision 03
  gives with the same areas (with one area: order included; with several: the same problems, those about
  rows table by table), whatever the tree holds: hidden files, `__pycache__`, links `[amendment 3]`. The
  three ways of starting the check of sec. 4.
- Test oracles:
  1. Known answer: the exact text of `normalised` for `<module>` and for `K.<class>` on a written source
     (imports, a constant, a statement inside an `if`, a function, a class with a decorator, a docstring,
     a field and two methods), and for `K.x#2` on a property with its setter.
  2. Reference: the fingerprint is the first 16 digits of `hashlib.sha256` of that text.
  3. Convergence: skipped, nothing is discretised.
  4. Invariants. `<module>` keeps its fingerprint when a function's or a method's body changes, and when
     comments, docstrings, blank lines or the spacing inside a line change; it changes when an import, a
     constant, a statement under an `if`, or a decorator-free statement at module level is added, removed or
     changed. `K.<class>` keeps it when a method's body changes; it changes with the class's bases, its
     decorator, a field, and a statement of its body. The invariants of revision 02's symbols as before.
     "The spacing inside a line" means the length of a run of blanks `[S5]`. Stated, and to be shown by
     a case: a statement moved across a function keeps the fingerprint of `<module>` (the limit of F1).
     Every fingerprint is the one the file of `392ecfb` gives `[amendment 6]`.
  5. Each problem of (REG-CHECK-04) and (REG-CHECK-05) by its own minimal case and by no other, the points 1
     to 15 included (a row `*` of a file that parses, and of one that does not; a pattern without a file; a
     file with a byte order mark checked like any other; the same list with `-W error` on a source with an
     invalid escape sequence, and nothing printed on the error stream; SyntaxError from `fingerprint` for a
     file that is not UTF-8 text and for one with a null byte; the three ways of starting):
     `later` and `required`; the adoption line with and without rows; the `*` row; a code in the wrong
     table; an unreadable index; a missing table; point 9 in a `later` area, and no added problem for the
     same code in a `required` area.
  6. Coverage: with `<module>`, `K.<class>` and one code per function and method registered, a made-up file
     has no definition outside a region; removing any one code's row gives exactly the problems of the
     definitions it held. The same with a second class of one name that has a method and a field, registered
     whole as `K#2`: its members lie in the region of `K#2` `[amendment 1]`.
  7. The old kinds: on sources of revision 03's smoke test, the fingerprints are the values revision 03
     gives (computed with the contract commit's file).
  8. One read per file: with 200 codes registered in one file, `check` opens that file a number of times
     that does not grow with the number of codes.
  9. Contract and determinism: types; two calls give the same list. For a table whose rows can all be read
     and that has one revision per stem in force or retired, the problems are the same whatever the order of its rows in
     sections 1, 4 and 5; the problems about a row (a row that cannot be read, a wrong row of section 5, a
     retired code) come in the table's order, as under revision 03, and within one stem the order of the
     rows of section 2 is what the history rule reads `[amendment 2]`.
- Data flow: reads what Block 0 gives; its `fingerprint` is handed to Block 2's `adopt_area`; its `check`
  reads the tables Block 2 writes.
- Confirmed: by the user with the plan (D-373).
- Status: smoke-tested 2027-01-02 after amendment 7 (16 of 16 checks that apply, the check of this
  repository's own register included, on Python 3.9 to 3.13), merged after the gate. The implementer's
  comparisons with the file of `defbdb4`: 0 of the 4,860 registered symbols of the seven tables differ in
  text or fingerprint; 2,000 random trees, with byte order marks, `\r\n` line ends, bytes that are not
  UTF-8, null bytes and links that lead nowhere among them, give the same list of problems; in revision 03's
  reproducing setting 3,000 random registers give revision 03's list. Also stated by the implementation:
  `normalised` and `fingerprint` called directly with a null byte in the path still raise ValueError, and a
  null byte in the index, in a table's path or in a pattern still ends the check with ValueError, as under
  revision 04. Before amendment 7: smoke-tested 2027-01-02 after amendments 3 to 6 (15 of 15 checks that apply, the check of this
  repository's own register included, on Python 3.9 to 3.13), merged after the gate. The implementer's
  comparisons for amendment 4: with the file of `392ecfb` and with the new one, 0 of the 4,857 registered
  symbols of the seven tables differ in text or fingerprint; 2,000 random trees give the same list of
  problems under both; 3,000 random registers in revision 03's reproducing setting give revision 03's list;
  the three ways of starting and `-W error` give the same output. Also stated by the implementation: for a
  file listed whole that parses, a wrong citation in its text and a code in force in it are still reported,
  an empty reason in the same row is not. Before amendment 4: smoke-tested 2027-01-02 (14 of 14 checks that apply, the check of this repository's own register
  included, on Python 3.9 and 3.13; 13 of 13 before the index existed, on 3.9, 3.10, 3.11, 3.12 and 3.13),
  merged after the gate. The implementer's comparisons: for the symbols of revision 02's kinds, the text and
  the fingerprint of the contract commit's file and of the new one agree on 9,498 symbols of the 411 files of
  the six areas that parse (test files included); the fingerprints of those and of 690 symbols of the new
  kinds are the same under Python 3.9, 3.10, 3.11, 3.12 and 3.13; in the reproducing setting, 3,000 random
  registers give the same list of problems under revision 03 and the new check, order included. Also stated
  by the implementation: a code whose file is missing or listed whole gives only that problem, not point 9
  as well.

### Block 2: the generator

- Module: `specs/register_adopt.py`; smoke test `specs/test_register_adopt.py`.
- Step: C1. An implementer agent.
- Mathematics:
  - (REG-NAMING-01) The units of a source file, in this order: `<module>`; then each function and class that
    is a direct statement of the module, in source order. A function is one unit, symbol `name`. A class whose
    body holds no function and no class as a direct statement is one unit, symbol `Class`. Any other class
    gives `Class.<class>`, then one unit per function or class that is a direct statement of its body, in
    source order, symbols `Class.name` (a nested class is one unit, whole). The k-th function or class of one
    name in one scope, k >= 2, has the symbol `name#k`; a class that is the k-th of its name, k >= 2, is one
    unit, whole, whatever its body holds `[amendment 1]`. Assigned names give no unit of their own: they lie
    in a pseudo-symbol or in a whole class.
    The parts of a unit's code: for `<module>`, `MODULE`; for a function, its name; for a whole class, its
    name; for `Class.<class>`, the class's name then `CLASS`; for a member, the class's name then the
    member's. A part is the name in capitals with every character outside A to Z and 0 to 9 removed, `X` if
    nothing is left. The code is the area, the parts of the file's path below the base of the first of the
    area's patterns that matches it (each folder and the file's name without `.py`, as parts), the unit's
    parts, and `01`, joined by hyphens. Within an area the codes are made file by file in sorted order and
    unit by unit in the order above; a stem that was already given takes the suffix 2, 3, ... on its last
    part, the first that is free.
    Example: `sbitool/progress.py`, function `_is_int`, area TOOL: `TOOL-PROGRESS-ISINT-01` `[amendment 2:
    the example first written named a file that is not on this branch]`.
  - (REG-ADOPT-01) The table of an area: for each of its source files that is not a test file, in sorted
    order, one row of section 1 per unit, with the fingerprint of the unit's symbols; a file that cannot be
    parsed gives no unit and one row `*` of section 5 with the words "cannot be parsed: ", the parser's
    message and, in parentheses, the line (for a file that is not UTF-8 text: "not UTF-8 text" and the line).
    The table has the adoption line, the five headings, and empty sections 2 to 4: section 2 with the header
    of sec. 3 of this file, sections 3 and 4 with the column headers of the register's template
    (`scientific-coding`, `references/register_template.md`).
  - (REG-ADOPT-02) `[amendment 4]` As (REG-ADOPT-01), and: a source file is read as sec. 4 says, a byte
    order mark at its start left out, so that such a file gives its units like any other (under revision 01
    it was listed whole as a file that cannot be parsed) `[F3]`; the module can be started in the three ways
    of sec. 4 `[the audit's A3]`.
  - (REG-ADOPT-03) `[amendment 7]` As (REG-ADOPT-02), and: a source file is read with
    `register_paths.read_source` and in no other way; when a source file of an area cannot be read (a link
    that leads nowhere, no permission), `adopt_area` raises the OSError, and `main` writes nothing at all,
    prints a message that names the file, and returns 2: the generator writes a table only from a tree it
    can read whole. Under revision 02 it ended with a traceback, and before amendment 3 such a link was not
    listed `[the second audit's A1, the second final check's F9]`. For a file that is not UTF-8 text the line
    in the row `*` is counted from the file's first line, whatever the file's size.
- Public API:
  - `part(name) -> str`
  - `module_parts(relative, base) -> tuple[str, ...]`
  - `units_of_source(source) -> list[tuple[tuple[str, ...], str, tuple[str, ...]]]`: (the unit's parts, what
    it names, its symbols), before the file's parts and the suffixes; SyntaxError for a source that does not
    parse. "What it names" is: "the module's own statements (imports, constants, what runs at import)", "the
    function `name`", "the class `Class`", "the class `Class`: its own statements", "the method
    `Class.name`", "the class `Class.name`"; for a unit whose symbol ends in `#k`, the same words followed by
    " (definition k of that name)", as in "the method `K.x` (definition 2 of that name)" `[amendment 1]`.
  - `adopt_area(root, area, patterns, fingerprint) -> dict`: `{"rows": [(code, what, file, symbols,
    fingerprint)], "unparsed": [(file, reason)]}`; `fingerprint` is a callable `(path, symbols) -> str`, in
    production `register_check.fingerprint`, called with the file's full path. ValueError for a source file
    whose name holds a pipe, a backtick or a line end (a test file has no row and is not looked at).
  - `table_text(area, covers, adopted, since, block, result) -> str`: the table as Markdown; the cell
    "Statement" of every row is `not yet stated`; the cell "Since" is `since`, the cell "Block" is `block`.
  - `main(argv=None) -> int`: `--root`, `--register` (the index), `--area NAME` (one or more) or `--all`,
    `--date`, `--commit`, `--decision`, `--block` (all four required); for each area named it writes the
    table at the path the index gives, with the adoption line `<date>, commit <commit>, decision <decision>`
    and the cell "Since" `<date>, <commit>`. It never writes over a table that exists: it then writes nothing
    at all and returns 2, as for an area that is not in the index and for two areas with one table. With
    `--all` the areas to write are those whose table does not exist. Every table is built before the first is
    written. An index that cannot be read raises the error of `register_paths.read_areas`.
- Inputs: as above. Outputs: the tables; nothing else is written; no source file is opened for writing.
- Library calls: `ast` for the units; `register_paths` for the index, the files, the test files and the
  base; `register_check.fingerprint` through the argument. Custom code: the naming.
- Identification codes: REG-NAMING-01, REG-ADOPT-03 (marked in the source; the orchestrator writes their rows).
  REG-ADOPT-01 was the module as merged at `4d1c36c`, REG-ADOPT-02 the module at `defbdb4`.
- Change scope of amendment 7 (old: `specs/register_adopt.py` and its smoke test at `defbdb4`). Changes:
  (REG-ADOPT-03); the marker comment becomes REG-ADOPT-03; the smoke test gains its cases. Must not change:
  `part`, `module_parts`, `units_of_source` and `table_text`; for a tree whose source files can all be read
  and hold no truncated byte order mark, the result of `adopt_area` and the tables `main` writes, byte for
  byte, with the same callable; the refusals of `main` and their return value; the three ways of starting.
- Change scope of amendment 4 (old: `specs/register_adopt.py` and its smoke test at `392ecfb`). Changes:
  (REG-ADOPT-02); the marker comment becomes REG-ADOPT-02; the smoke test gains the two cases. Must not
  change: `part`, `module_parts`, `units_of_source` and `table_text`; for a tree without a byte order mark,
  the result of `adopt_area` and the tables `main` writes, byte for byte, with the same callable.
- Test oracles:
  1. Known answer: the exact list of `units_of_source` for a written module: a function, a class without
     methods, a class with a field, a nested class and a property with its setter, a function inside an `if`,
     an empty module, a module that is one docstring.
  2. Reference: on every file of `specs/` that Blocks 0 to 2 wrote, the functions and classes that are
     direct statements of the module or of a class with members, found by an own walk of `ast`, are the
     symbols of the units, one each.
  3. Convergence: skipped, nothing is discretised.
  4. Naming: `part` and `module_parts` on names with underscores, digits, parentheses and dots; `_f` then `f`
     give `F` and `F2`; the same module name in two folders gives different codes; every code matches the
     form of a code and is unique in its area.
  5. `adopt_area` with a made-up callable: rows complete and in order; a file that does not parse is in
     "unparsed" and has no row; test files have no row; the callable gets full paths and the unit's symbols.
  6. Round trip: the text of `table_text`, read by `register_check.read_register` of the contract commit,
     gives the same codes, files, symbols and fingerprints in "in_force", the `*` rows in "unregistered",
     and no unreadable row; a file name with a parenthesis or a blank survives; one with a pipe or a
     backtick makes `adopt_area` raise ValueError.
  7. Determinism: two runs give the same bytes; the result does not depend on the order in which the files
     were created.
  8. `main`: a table that exists is not written over and 2 is returned with no file written; an area that is
     not in the index gives 2; `--all` writes one table per area of the index that has none.
  9. Amendment 4: a file that starts with a byte order mark gives the units of the same file without it, and
     no row `*`; `--help` works in the three ways of sec. 4.
  10. Amendment 7: with a link that leads nowhere among an area's files, `adopt_area` raises OSError and
      `main` returns 2, writes no table, also of another area named in the same call, and names the file on
      the error stream; a file of one byte `0xEF` is listed with a row `*` as not UTF-8 text; a file of
      more than 100,000 bytes whose last line holds a byte that is not UTF-8 has that line's number in its
      row.
- Data flow: reads what Block 0 gives and the source files; writes the tables Block 1's `check` reads.
- Confirmed: by the user with the plan (D-373).
- Status: smoke-tested 2027-01-02 after amendment 7 (13 of 13 checks that apply, on Python 3.9 to 3.13),
  merged after the gate. The implementer's comparison with the file of `defbdb4`: with one made-up
  fingerprint the six tables of this repository are the same bytes. Also stated by the implementation: the
  line given for a file that is not UTF-8 text counts `\n` only; a test file that is a link leading nowhere
  does not stop the generator, because test files are never read. Before amendment 7: smoke-tested
  2027-01-02 after amendment 4 (11 of 11 checks that apply, on Python 3.9 to 3.13),
  merged after the gate. The implementer's comparison: with one made-up fingerprint, the six tables of this
  repository written by the file of `392ecfb` and by the new one are the same bytes. Before amendment 4:
  smoke-tested 2027-01-02 (7 of 7 checks that apply, on Python 3.9, 3.10, 3.11, 3.12 and 3.13; 8 of
  8 with the real fingerprint once Block 1 was merged, on 3.9, 3.11 and 3.13), merged after the gate. Also stated by the
  implementation: `units_of_source` silences the compiler's warnings, which depend on the Python version, and
  gives SyntaxError for a null character; `module_parts` raises ValueError for a file that is not below the
  base.

### Block 3: the areas of the reference branch registered

- Modules: `specs/REGISTER.md`, `specs/register/TOOL.md`, `specs/register/PIPE.md`, `specs/register/JOINT.md`,
  `specs/register/DSN.md`, `specs/register/HPC.md`, `specs/register/ROOT.md`, `specs/register/REG.md` (the
  index, and one table for each of the seven areas of sec. 3; they are data, not code).
- Step: C2. Run by the orchestrator: it is the generator's production run, not new code.
- What is done: the index is written; `register_adopt.py` writes the tables of TOOL, PIPE, JOINT, DSN, HPC
  and ROOT with the adoption line of commit `5b3d3418` (run with `--area`, under Python 3.11). The table of
  REG is written by hand, markers required, with the five codes the entries of Blocks 0 to 2 name, one per
  algorithm: at first REG-PATHS-01, REG-FINGERPRINT-03, REG-CHECK-04, REG-NAMING-01 and REG-ADOPT-01; the
  revisions in force are those the paragraph "After amendments" below and the table itself give. Each region
  lists the functions and classes of its algorithm; the module's own statements of each of the three files
  lie in one of them (`<module>`), so that no definition and no import of the three files is outside a
  region and section 5 of that table is empty. The table has no adoption line; the rows of the earlier
  revisions of REG-FINGERPRINT and REG-CHECK are carried over word for word from the register of
  `sci/posttrain` at `09f2c2f` `[v4: the entry first said "one code per function and class of the three
  files", which the marker comments of Blocks 0 to 2, five in all, did not allow]`.
- Validation targets: `python3 specs/register_check.py` gives 0 problems; `git diff --stat
  origin/sci/coarse -- . ':!specs'` is empty (no source file touched); the number of codes of each area is
  the number of units an own count of `ast` gives; a change made to a copy of any function, method, class
  header, constant or import of a sample of files is reported with the code that holds it.
- Results, 2027-01-02, at the block's commit:
  - 0 problems under Python 3.9, 3.11 and 3.13 (5 s on 3.13);
  - no file outside `specs/` differs from `origin/sci/coarse`;
  - codes per area: TOOL 609, PIPE 1,355, JOINT 920, DSN 1,206, HPC 626, ROOT 99, in all 4,815, each the
    number an own count gives (324 modules, 3,537 functions, 63 whole classes, 160 classes' own statements,
    730 methods, 1 nested class); REG 5; no unit needs `#k`;
  - the six generated tables are the same bytes under Python 3.9, 3.11 and 3.13;
  - not a sample but every unit, on a copy: a statement added at the end of 4,263 of the 4,267 functions
    and methods (4 have their body on the line of the `def`) gives exactly those 4,263 codes, one problem
    each, and no other; a statement added at the end of every module gives exactly the 324 codes of the
    modules; an import added after the last import of the 318 modules that have one gives exactly their
    codes; a decorator added to every class, and a field added at its end, each give exactly the 223 codes
    of the classes (script: the orchestrator's `block3_validate.py`, kept outside the repository).
- Left out, and named in the index: the shell and job scripts; `Inference_object.py` (a row `*`); the Python
  files under `docs/`; `specs/roadmap/roadmap.py`.
- Data flow: consumes Blocks 0 to 2.
- Confirmed: by the user with the plan (D-373).
- After amendments 3 to 6 (2027-01-02, at the merge of Block 1's amendment 4): the six generated tables are
  unchanged, and written again on a copy with the final tools under Python 3.9 and 3.13 they are the same
  bytes; the table of REG holds REG-PATHS-02, REG-FINGERPRINT-03, REG-CHECK-05, REG-NAMING-01 and
  REG-ADOPT-02; the check gives 0 problems under Python 3.9, 3.11 and 3.13, with `-W error`, with `-I`, with
  `-m` and from another folder, and prints one line; the five rounds of changes on a copy give the same
  numbers as above; `Inference_object.py` replaced on the copy by a file that parses gives one problem; a
  slip in the folder of one pattern of the index is reported.
- After amendment 7 (2027-01-02): the table of REG holds REG-PATHS-03, REG-FINGERPRINT-03, REG-CHECK-06,
  REG-NAMING-01 and REG-ADOPT-03; the six generated tables are unchanged.
- Status: done 2027-01-02; the production run takes about a minute (one reading of the file per unit).

## 6. The plan

Wave C1, one fan-out: the contract commit holds this file, Block 0 (written and smoke-tested), the two files
of revision 03 unchanged, and the generator's stubs. Two Opus implementers work in parallel, one on Block 1 and
one on Block 2, each in its own worktree on its own files. The generator is built against the argument
`fingerprint` and revision 03's `read_register`, so it does not need Block 1's new code. Gate, merge. Wave
C2: Block 3. Then, in parallel on the merged commit: an independent Opus tester (final check) and an
independent Opus change auditor for Block 1 (old: the contract commit). The campaign's roadmap is
`specs/roadmap/codes.yaml` with its rendering `codes.md` (D-373, point 7): they are not code and belong to no
block.

## 7. Questions for the user

1. The 85 Python files under `docs/` and `specs/roadmap/roadmap.py` are outside the approved areas. Register
   them in a later wave (areas DOCS and a tool area), or leave them out?
2. A test file is one in a folder named `tests` or with a name that starts with `test_` (87 files in the
   areas' folders, not registered). 91 registered source files have "test" or "smoke" in their path without matching that rule
   (`smoke_test_*.py`, folders named `smoke_tests`, ...): TOOL 1, PIPE 6, JOINT 21, DSN 46, HPC 17. They have
   codes like any other file. In wave C3: keep their codes, or treat them as test files (their codes are then
   retired and the rule is widened)?
3. The check asks that every definition (a function, a class, an assigned name) lie in a code's region. It
   does not ask it of the other lines: a script made of statements only, the imports of a module, the header
   of a class without a field can be without a code unnoticed (the final check's F2). The first pass covers
   every line of every file that parses. Should the check ask that every line of a scanned source file lie
   in a region, or the file be listed as not registered? On `sci/posttrain` the user kept the narrower rule
   (D-368), when no code could yet name a module's own statements.
4. The code of a module's own statements (its imports, constants, what runs at import), and of a class's,
   does not see where the functions stand among those statements: a constant moved from above a function to
   below it keeps the fingerprint, also when a default value of that function changes with it (the final
   check's F1). To catch every such move, the fingerprint has to hold, in place of each function, a line
   with its name; it then also changes whenever a function is added, removed or renamed before a statement,
   so that in most scripts every new function asks for a new revision, or a recorded rewrite, of the
   module's code as well. Keep the fingerprint as it is and leave such moves to the change audit, or mark
   the functions' places and accept that upkeep?
5. After three rounds of the final check and the change audit one case is open (D-380). Since amendment 7 a
   source file whose folder can be listed but not entered (no permission) is left out of its area in
   silence: the check says nothing and the generator writes a table without it; before, the check reported
   it and the generator stopped. A folder that cannot be listed at all was always skipped in silence. Neither
   can arise in a checkout its owner can read. (A) Change Block 0 once more, so that a name the system cannot
   examine counts as a file (the check then reports it, the generator refuses) and a folder that cannot be
   listed is reported, and run a fourth audit and final check of that change; or (B) close waves C1 and C2
   as they are and state the two cases as limits. Open besides, and waiting for the same answer: a file
   name that is not UTF-8 ends the generator while it writes; the help text of `read_source`.
