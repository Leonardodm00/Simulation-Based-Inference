# Identification codes of the area REG

What the area covers: the register's own check, generator and paths (`specs/register_check.py`,
`specs/register_adopt.py`, `specs/register_paths.py`). The rules are in the index, `specs/REGISTER.md`. This
table is written by hand; every code has its marker comment in the source. It has no adoption line: the
history of each code runs from `01`. The rows of REG-FINGERPRINT-01 and -02 and of REG-CHECK-01 to -03, in
sections 2 and 3, are carried over word for word from `specs/REGISTER.md` of the branch `sci/posttrain` at
`09f2c2f`, where those revisions were made; the commits they name are on that branch.

## 1. Codes in force

| Code | What it names | Statement | Where | Fingerprint | Since | Block |
|---|---|---|---|---|---|---|
| REG-PATHS-02 | where the register's parts are: the areas of the index, the files of an area, the test files | `specs/CODES.md`, Block 0, (REG-PATHS-02) | `specs/register_paths.py`, `<module>`, `cells`, `read_areas`, `_matches`, `files_of`, `is_test_file`, `base_of` | ea03daf6b1967375 | 2027-01-02, the commit "block 0: amendment 3" | C1, Block 0 |
| REG-FINGERPRINT-03 | the fingerprint of a region of the source | the first `DIGITS` = 16 hexadecimal digits of the SHA-256 of the region's lines with comments and docstrings removed, whitespace collapsed, and each line prefixed by its block-nesting depth below the symbol's first line; `specs/CODES.md`, Block 1, (REG-FINGERPRINT-03). The constants it uses (`DIGITS`, `MODULE`, `CLASS`) lie in the module's own statements, under REG-CHECK-04 | `specs/register_check.py`, `_assigns`, `_find_symbol`, `_scan_tokens`, `_Source`, `_docstring_cuts`, `_symbol_span`, `_outside`, `_resolve`, `_text`, `_digest`, `normalised`, `fingerprint` | e700d7cb7b93201d | 2027-01-02, 33f67914 | C1, Block 1 |
| REG-CHECK-04 | the comparison of the source with the register, its command line, and the module's own statements (imports and constants) | the problems listed in `specs/CODES.md`, Block 1, (REG-CHECK-04), points 1 to 9 | `specs/register_check.py`, `<module>`, `_split`, `_area`, `read_register`, `_definitions`, `_heads`, `_mentions`, `_Files`, `_print_codes`, `check`, `_problems`, `main` | 650f4d4bf3d706c6 | 2027-01-02, 33f67914 | C1, Block 1 |
| REG-NAMING-01 | the units of a source file and the names of their codes | `specs/CODES.md`, Block 2, (REG-NAMING-01) | `specs/register_adopt.py`, `_numbered`, `_which`, `part`, `module_parts`, `units_of_source` | 0da4a1a686e78158 | 2027-01-02, 4d1c36c3 | C1, Block 2 |
| REG-ADOPT-02 | the table of an area, written from its source files; the command line that never writes over a table; the module's own statements | `specs/CODES.md`, Block 2, (REG-ADOPT-02) | `specs/register_adopt.py`, `<module>`, `adopt_area`, `_cell`, `_head`, `table_text`, `main` | f336479152c75162 | 2027-01-02, 2b551b1a | C1, Block 2 |

## 2. History

| Code | Date | Commit | Decision | What changed from the previous revision, and why | Evidence | Results produced with it |
|---|---|---|---|---|---|---|
| REG-FINGERPRINT-01 | 2027-01-01 | Block 5's commit | D-358 | first revision: the fingerprint, from the source text and line numbers alone | test_register_check.py (oracles 1, 3, 4) | this register |
| REG-CHECK-01 | 2027-01-01 | Block 5's commit | D-358 | first revision: the check's failures | test_register_check.py (oracles 2, 5, 6, 7) | this register |
| REG-FINGERPRINT-02 | 2027-01-01 | Block 5's second commit | D-364 | each line keeps its block-nesting depth, and docstrings are cut exactly: revision 01 stripped every line, so a statement moved out of its loop kept the fingerprint, and dropped code that shared a line with a docstring (the tester's findings F1, F7) | test_register_check.py (oracles 1, 3, 4) | this register |
| REG-CHECK-02 | 2027-01-01 | Block 5's second commit | D-364 | a code of an area that is not scanned is a problem (revision 01 skipped such a row in silence: F2); module-level assigned names can be symbols | test_register_check.py (oracles 2, 5, 6, 7) | this register |
| REG-CHECK-03 | 2027-01-01 | Block 5's third commit | D-365 | every definition of a scanned source file must be in a region or listed in section 5 (under revision 02 a helper or a constant that a registered function computes with could be in none: `_checked_hpd`, `_checked_levels`, `_EDGE`, the second tester's finding F1); a marker of an area that is not scanned is a problem, and every scanned file is searched for the codes of every scanned area (F3) | test_register_check.py (oracles 5, 7, 8) | this register |
| REG-FINGERPRINT-03 | 2027-01-02 | 33f67914 | D-373, D-374 | two new kinds of symbol and one suffix: `<module>` (the module's own statements), `Class.<class>` (a class's own statements) and `name#k` (the k-th function or class of one name in its scope, whole), so that imports, constants, class headers and a property's setter can be registered; for every symbol revision 02 knew, the text and the fingerprint are the same as under revision 02; each file is read, tokenized and parsed once | `specs/test_register_check.py` (known answer, reference, invariants, the old kinds against the file of revision 02); the implementer's comparison on 9,498 symbols of 411 files of the reference branch, and the same fingerprints under Python 3.9 to 3.13 | the tables of `specs/register/` |
| REG-CHECK-04 | 2027-01-02 | 33f67914 | D-373, D-375 | the areas, their files, tables and marker modes come from the index; one table per area; a code in the wrong table is a problem; in an area whose markers are `later` a code without a marker is not a problem, and a code whose file is not a source file of its area is one; the adoption line and its history rule; a file listed whole (`*`) is not parsed; coverage by line sets, pseudo-symbols included; `--area`; a source file that is not UTF-8 text is a problem (revision 03 ended with an error). In the reproducing setting of `specs/CODES.md`, Block 1, the list of problems is revision 03's | `specs/test_register_check.py` (each problem by its own case, coverage, the old check against the new, one read per file, determinism); the implementer's 3,000 random registers, old against new, with no list that differs | the tables of `specs/register/` |
| REG-PATHS-01 | 2027-01-02 | f62274bc | D-373 | first revision: the index's table of areas and the files of an area | `specs/test_register_paths.py` | the tables of `specs/register/` |
| REG-PATHS-02 | 2027-01-02 | the commit "block 0: amendment 3" | D-373, D-376 | the files of an area are found by walking the tree as revision 03 of the check walked it, each path matched against the pattern component by component: a name that starts with a dot is matched like any other, `__pycache__` and `.git` are not entered, a linked folder is not followed, a link that leads nowhere counts as a file. Revision 01 used `glob.glob`, which left hidden files and folders out, entered `__pycache__` and followed linked folders, so that a hidden source file was in no area (the change audit of Block 1, finding A1) | `specs/test_register_paths.py` (the exact list on a tree with all of these; against `glob.glob` on a tree without them; against revision 03's own walk) | the tables of `specs/register/`: the files of the seven areas are the same under revision 01 and 02 (415 files, test files included; no hidden name, no `__pycache__`, no link in them), so no table changed |
| REG-NAMING-01 | 2027-01-02 | 4d1c36c3 | D-373, D-374 | first revision: the units of a source file and the names of their codes | `specs/test_register_adopt.py` (known answer, reference, naming); an own count of the units of the six areas, 4,815 | the tables of `specs/register/` |
| REG-ADOPT-01 | 2027-01-02 | 4d1c36c3 | D-373, D-374 | first revision: the table of an area | `specs/test_register_adopt.py` (round trip, determinism, the command line, the production run) | the tables of `specs/register/` |
| REG-ADOPT-02 | 2027-01-02 | 2b551b1a | D-377 | a source file is read with a byte order mark at its start left out (`utf-8-sig`): Python runs such a file, and revision 01 listed it whole as a file that cannot be parsed, after which nothing in it was checked (the final check's F3); the module puts its own folder on the import path, so that it starts with `python3 -I` and `python3 -m` as well (the change audit's A3) | `specs/test_register_adopt.py` (the byte order mark; the ways of starting); the implementer's comparison: with one made-up fingerprint, the six tables of this repository written by revision 01 and by revision 02 are the same bytes | the tables of `specs/register/` `[corrected 2027-01-02: this cell first said "as written again under REG-FINGERPRINT-04"; that revision was withdrawn (D-378) and the tables were not written again]` |

## 3. Rewrites without a new revision

| Code | Date | Commit | What was rewritten | Evidence that no result changed |
|---|---|---|---|---|
| REG-FINGERPRINT-02 | 2027-01-01 | Block 5's third commit | the region is extended to `DIGITS`; no line of the source changes for it | the fingerprint of the extended region is the same on `specs/register_check.py` at 430159c and now (5eb218449890f587) |
| REG-CHECK-03 | 2027-01-01 | 4f8da96d, then 150af6e3 | revision 03 was built twice on the same day, before the wave that introduced it was closed: its first build (4f8da96d) matched markers across areas and skipped a row that began with "File", which lost two problems of revision 02; the change audit found it and the second build (150af6e3) put revision 02's code for the markers and the scan back and runs the additions after it. The revision in force is the second build | not a rewrite with identical results: the two builds differ in the cases the audits name (`specs/change_audits/2027-01-01_1618_posttrain-amendment5.md`, A1, A2, A4, A5; `2027-01-01_1711_posttrain-amendment5-settlement.md`). The number was kept because no result was produced with the first build: the repository's own register gives 0 problems under both. D-366 |

## 4. Retired

| Code (last revision) | Retired on | Commit | Decision | What replaced it, or why it went |
|---|---|---|---|---|

## 5. Not registered

| File | Definition | Why it has no code |
|---|---|---|
