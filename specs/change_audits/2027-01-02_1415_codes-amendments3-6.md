# Change audit report -- 2027-01-02

Base: 392ecfba4406e9d78d9a45629ff17af9eae28b43   Head: defbdb4d4710a75713638a9f97e309579673cffb
Declared change: `specs/CODES.md` at the head, section 5: in "Block 0" the item "Change scope (amendment 3)"; in
"Block 1" the item "Change scope of amendment 4", with points 10 to 15 of (REG-CHECK-05) and "Identification
codes"; in "Block 2" the item "Change scope of amendment 4", with (REG-ADOPT-02). Decisions D-376, D-377, D-378
(the decision log was not available to the audit).

## Verdict

UNDECLARED DIFFERENCES: no BLOCKER, one MAJOR, four MINOR, two NOTE. None shows on this repository: its seven
areas hold the same 415 files, the 4,817 codes present in both registers keep their rows except the one the
declaration names, the six generated tables are the same bytes, and the check gives 0 problems under both commits
on Python 3.9 to 3.13. On 1,500 made-up trees of the declared kind (no byte order mark, no hidden name, no link,
no pattern without a file, no row `*` of a file that parses) every output is the same, order and wording included.
The differences lie outside that kind. The MAJOR one: the generator now ends with a traceback, and writes nothing,
on a tree that holds a link that leads nowhere (an editor's lock file `.#x.py` is one); before, it wrote the
table. The declaration covers that case for the check only. It fails loudly and loses nothing.

## The declaration, as read

Changes, Block 0:
- D1: `files_of` walks the tree and matches component by component: hidden names matched, `__pycache__` and `.git`
  not entered, linked folders not followed, every name that is not a folder is a file (a dead link included, "the
  check then reports that it cannot read it"), no folder deeper than a pattern without `**`.
- D2: a helper and the constant of the folders not entered.
- D3: the marker becomes REG-PATHS-02.
- D4: the smoke test's oracle 2.

Changes, Block 1:
- D5 (point 10): a row `*` of a file that parses is a problem.
- D6 (point 11): a pattern that matches no file is a problem, once if written twice, also with the table missing.
- D7 (point 12): the compiler's warnings silenced.
- D8 (point 13): a byte order mark left out.
- D9 (point 14): SyntaxError for a file that is not UTF-8 or holds a null byte; `--print` shows it so.
- D10 (point 15): the three ways of starting.
- D11: the marker becomes REG-CHECK-05.
- D12: the smoke test gains the cases.
- D13: `_Source` moves from the region of REG-FINGERPRINT-03 (revision kept) to that of REG-CHECK-05.

Changes, Block 2:
- D14: the generator leaves the byte order mark out.
- D15: the three ways of starting.
- D16: the marker becomes REG-ADOPT-02.
- D17: two cases in the smoke test.

Must not change:
- U1: `cells`, `read_areas`, `is_test_file`, `base_of`.
- U2: the list of `files_of` for a tree without a name that starts with a dot, `__pycache__` or links; the seven
  tables and the check's result on this repository.
- U3: the text of `normalised` and the fingerprint of every symbol, for a file without a byte order mark.
- U4: for a tree without a byte order mark, without a pattern without a file and without a row `*` of a file that
  parses: the list of problems, order and wording.
- U5: `read_register`; the command line.
- U6: what the change scope of revision 04 says must not change, in its reproducing setting.
- U7: `part`, `module_parts`, `units_of_source`, `table_text`.
- U8: for a tree without a byte order mark, the result of `adopt_area` and the tables of `main`, byte for byte.

## Files

| File | Change | Expected | Covered by |
|---|---|---|---|
| specs/register_paths.py | changed | yes | D1 to D3 |
| specs/register_check.py | changed | yes | D5 to D11, D13 |
| specs/register_adopt.py | changed | yes | D14 to D16 |
| specs/test_register_paths.py | changed | yes | D4 |
| specs/test_register_check.py | changed | yes | D12 |
| specs/test_register_adopt.py | changed | yes | D17 |
| specs/register/REG.md | changed | yes | D3, D11, D13, D16 |
| specs/REGISTER.md | changed | yes | no item of the three names it (A6) |
| specs/CODES.md | changed | yes | the specification; not code |
| specs/roadmap/codes.md | changed | yes | a rendering; not code |
| specs/change_audits/2027-01-02_1320_codes-block1.md | added | yes | a report |
| specs/test_reports/2027-01-02_1320_incremental.md | added | yes | a report |

Nothing deleted or renamed, no mode changed. No file outside `specs/` differs; TOOL.md, PIPE.md, JOINT.md, DSN.md,
HPC.md and ROOT.md do not differ.

## Hunks

Lines are the starts given by `git diff 392ecfb defbdb4d`.

| File | Lines old -> new | Class | Declared item, or the reason |
|---|---|---|---|
| register_paths.py | 10 -> 10 | DECLARED | D3 (docstring); D1 (`glob` out, `fnmatch` in) |
| register_paths.py | 23 -> 24 | DECLARED | D2 |
| register_paths.py | 41 -> 42 | DECLARED | D3 |
| register_paths.py | 80 -> 81 | DECLARED, and UNDECLARED in part | D1, D2; beyond them A1, A2, A5 |
| register_check.py | 32 -> 32 | NEUTRAL | docstring; argparse uses a text of its own |
| register_check.py | 46 -> 48 | DECLARED | D7 (`warnings`), D10 |
| register_check.py | 118 -> 124 | DECLARED, and UNDECLARED in part | D7, D8, D9; beyond them A4 |
| register_check.py | 257 -> 272 | NEUTRAL | docstring of `normalised` |
| register_check.py | 388 -> 406 | CONSEQUENCE | of D9: the reading now raises SyntaxError |
| register_check.py | 408 -> 426 | CONSEQUENCE, and UNDECLARED in part | of D9; `ValueError` no longer caught: A3 |
| register_check.py | 417 -> 435, 430 -> 449 | NEUTRAL; DECLARED | docstring; D11 |
| register_check.py | 460 -> 480 | DECLARED | D6 |
| register_check.py | 501 -> 530 | CONSEQUENCE | of D6: `files_of` is made earlier, from the same patterns |
| register_check.py | 530 -> 558 | CONSEQUENCE, and UNDECLARED in part | of D9; A3 |
| register_check.py | 555 -> 583 | CONSEQUENCE | of D9: "parsed" or "scanned" chosen by the error's cause; wording the same |
| register_check.py | 614 -> 642, 621 -> 655 | DECLARED | D5 |
| register_check.py | 631 -> 668 | CONSEQUENCE | of D9: a null byte is already a SyntaxError |
| register_adopt.py | 7 -> 7 | DECLARED | D16; the rest is docstring |
| register_adopt.py | 22 -> 24 | DECLARED | D15 |
| register_adopt.py | 123 -> 129 | DECLARED | D16; docstring of D14 |
| register_adopt.py | 140 -> 147 | DECLARED, and UNDECLARED in part | D14; A4 |
| register_adopt.py | 210 -> 217 | NEUTRAL | `dirname(_HERE)` is the expression it replaces |
| test_register_paths.py | 1, 20, 30, 89 | DECLARED | D3, D4 |
| test_register_check.py | 1, 12 | DECLARED | D12 |
| test_register_check.py | 163, 430 | DECLARED | D12: values of the old file, and the stated limit of a moved statement |
| test_register_check.py | 617 -> 626 | DECLARED | D5: one assertion removed, its contrary is in `test_revision_05` |
| test_register_check.py | 651 -> 659 | CONSEQUENCE | of D6: an empty file so that the pattern of XC matches one |
| test_register_check.py | 679 -> 688 | DECLARED | D12 |
| test_register_adopt.py | 1, 9, 29, 379, 395 | DECLARED | D16, D17; a third case (`test_production_mark`) is the first with the real fingerprint |
| register/REG.md | 11, 28, 38 | DECLARED | D3, D11, D13, D16; the old history rows are untouched |
| REGISTER.md | 33 | NEUTRAL | words outside `## Areas`; the check does not read them |
| REGISTER.md | 62 | UNDECLARED | a rule for people changes, no code reads it: A6 |
| roadmap/codes.md | 1, 76 | NEUTRAL | a rendering |
| CODES.md | all | not code | read as the declaration; its sections 2, 3, 4, 6 and 7 also change |

## Removed or replaced behaviour

| Old location | What it did | In the new code |
|---|---|---|
| register_paths.py 91-93 | `glob.glob(recursive=True)` from the escaped root | `files_of`, walk and `_matches` (D1) |
| register_paths.py 92 | `os.path.isfile`: left out dead links and special files | declared removed (D1) for dead links; for special files A5; in the generator A1 |
| register_paths.py 93 | `os.path.relpath`: gave every path in its plain form | LOST for a pattern with `.`, `..` or an empty component (A2) |
| register_check.py 125 | reads as `utf-8` | `_Source.__init__`, `utf-8-sig` (D8) |
| register_check.py 134 | keeps ValueError as it is | kept as SyntaxError with the same words (D9) |
| register_check.py 391 | keeps UnicodeDecodeError | raised as SyntaxError by `_Source`, kept (D9) |
| register_check.py 411, 533, 558, 634 | catch ValueError | done by `_Source` for the file's contents; LOST for a ValueError that does not come from the contents, at 411 and 533 (A3) |
| register_check.py 504 | `files_of` per area | lines 483-491, before the tables are read (D6) |
| register_check.py 561 | `isinstance(exc, UnicodeDecodeError)` | `exc.__cause__`, same words in the cases run |
| register_check.py 624 | "gives no reason" for a row `*` of a file that parses | replaced by the problem of point 10 (D5, "nothing else is reported about the file") |
| register_adopt.py 143 | reads as `utf-8` | `utf-8-sig` (D14) |
| test_register_paths.py 93-108 | `files_of` against an own walk without hidden folders | the written list, `glob.glob`, and revision 03's walk (D4) |
| test_register_check.py 620 | a row `*` of a file that parses gives no problem | declared removed (D5) |

## Path inventory

- `files_of`. Old: a pattern's literal components followed as paths, links included; `**` entered every folder
  without a dot, `__pycache__` and links included; folders dropped, dead links and special files dropped. New: the
  folders before the first wildcard are followed as before, a link among them included (same result, run); below
  them D1. Missing: the plain form of the path (A2), the test for a regular file (A1, A5). Added: none beyond D1.
- `_Source`. Old: read, split into lines, tokenize and parse once each, errors kept. New: the same, in the same
  order, with D7, D8 and D9. The kept value and the single reading per file are the same (the old
  `test_one_read` passes on the new code).
- `_Files`, `_print_codes`. Same paths; the class of the error shown differs (D9), and A3.
- `_problems`. Order of the old blocks unchanged; the problems of D6 come first, before those of the tables. In
  section 5 the branches were: not a scanned source file; no reason. Now: not a scanned source file; `*` of a
  file that parses; no reason. A code in force in such a file, and a wrong citation in it, are still reported.
- `check`, `main` (check), `read_register`, `_definitions`, `_heads`, `_mentions`, `_resolve`, `_text`: no
  executable line changed.
- `adopt_area`. Same order of files, units and suffixes; only the encoding differs, and the files it is handed
  (D1, A1). `main` (generator): only the default of `--root`, equal.
- Import of the two modules: `sys.path` gains the modules' own folder if it is not there (D10, D15).
- No random numbers and no file written by the check; the generator writes the same files.

## Identification codes

4,820 codes in force at both commits; 4,817 in both. None retired.

| Code | Old revision | New revision | Region changed | Named by the declaration |
|---|---|---|---|---|
| REG-PATHS | 01 | 02 | yes: `<module>`, `files_of`, new `_matches` | yes, D3 |
| REG-CHECK | 04 | 05 | yes: `<module>`, `_Source`, `_Files`, `_print_codes`, `_problems` | yes, D11, D13 |
| REG-ADOPT | 01 | 02 | yes: `<module>`, `adopt_area`, `main` | yes, D16 |
| REG-FINGERPRINT | 03 | 03 | the region's definition: `_Source` taken out, e700d7cb7b93201d to 990bcf99f9d00e12; the text of the eleven other symbols is the same | yes, D13 |
| REG-NAMING | 01 | 01 | no | -- |
| the 4,815 codes of the six other areas | 01 | 01 | no: rows and regions the same | -- |

The markers in the source of each commit are the five codes of its table. The history gains one row for each of
the three new revisions. Check of the codes, each commit on itself: 0 problems on Python 3.9, 3.10, 3.11, 3.12 and
3.13. (The old one also prints 11 lines of compiler warnings on 3.12 and 3.13; the new one none, D7.)

## Behavioural comparison

Scratch scripts in a temporary folder; `OLD` and `NEW` are the two checkouts; `PYTHONDONTWRITEBYTECODE=1`.

| Command, or what was run | Compared | Result |
|---|---|---|
| 1,500 random trees of two areas, tables made by the old code and then damaged (rows lost, doubled, unreadable, wrong revisions, wrong rows of section 5, no adoption line, missing tables, edits after registration, markers and citations, files that do not parse or are not UTF-8); Python 3.13 and 3.9 | `check`, `main` with `--print`, `--area XA`, `--area ZZ` (output and return value), `read_areas`, `files_of`, `read_register`, `adopt_area` with `table_text` | identical in all 1,500, order included; 20,035 problems of some 40 wordings |
| `register_adopt.py --all`, then `--area XA` on the tables that now exist, real fingerprint, 400 of those trees | the files written, return values, both streams | identical |
| this repository's sources, at both commits | the 415 files; the text of every registered kind of symbol and the units (16,944 and 16,949 entries); the six generated tables with one made-up fingerprint | identical (same SHA-256 of the two dumps, at each commit) |
| `python3 -W error specs/register_check.py` | problems | 84 old, 0 new (D7) |
| `python3 -I`, `python3 -m`, from another folder, both modules | start | old: ModuleNotFoundError with `-I` and `-m`; new: starts (D10, D15) |
| 30 small trees, one oddity each, Python 3.13 and 3.9 | as in the first row | D1, D5, D6, D8, D9 as declared; the rest are A1 to A5 |
| old `test_register_paths.py` on the new code, 3.13 and 3.11 | | 5 pass, 1 fail: `test_reference`, a hidden folder is now entered (D1) |
| old `test_register_adopt.py` on the new code, 3.13 and 3.11 | | 8 pass |
| old `test_register_check.py` on the new code, 3.13 and 3.11 | | 13 pass, 1 fail: `test_revision_04`, a row `*` of a file that parses (D5). With that line removed it next stops at a pattern without a file (D6); with the problems of point 11 set aside it passes |
| the new commit's own tests, 3.13 and 3.9 | | 7, 11 and 15 pass, 0 fail |

The comparison with revision 03 itself (U6) rests on the old test `test_old_check` and the new `test_old_walk`,
both of which pass on the new code, and on the identity of old and new above.

## Findings

| ID | Severity | Old location | New location | What differs | Evidence | Reproducer |
|---|---|---|---|---|---|---|
| A1 | MAJOR | register_paths.py 92 (`isfile`) | register_paths.py `files_of`; register_adopt.py 150 | The generator ends with FileNotFoundError and writes no table when an area's folder holds a link that leads nowhere. The old one left it out and wrote the table. Hidden names now count, so an editor's lock file (`.#a.py`) is enough. D1 declares such links for the check, which reports them; U8 says the generator's result does not change for any tree without a byte order mark. Loud, nothing overwritten; no such link in the repository | run with both commits: old writes `XA.md`, new a traceback | a tree with `src/a.py`, an index for `src/**/*.py`, `ln -s gone src/.#a.py`; `register_adopt.py --root TREE --all --date d --commit c --decision D --block B` |
| A2 | MINOR | register_paths.py 93 (`relpath`) | register_paths.py `files_of`, `_matches` | For a pattern with `.`, `..` or an empty component the list differs on an ordinary tree, against U2: `./src/**/*.py` gives `./src/a.py` (was `src/a.py`), `src//*.py` gives `src//a.py`, `src/*/../*.py` gives nothing. The check then reports rows and definitions it accepted. The reverse too: `src/**/b.py/**` now gives the file `src/b.py`. MINOR: no pattern of the index is written so, and the old generator refused the first two forms | run with both | `files_of(TREE, ("./src/**/*.py",))` |
| A3 | MINOR | register_check.py 411, 533 | register_check.py 429, 561 | A ValueError that does not come from a file's contents is no longer caught: a row whose cell "Where" holds a null byte in the file's name, or `name#k` with more than 4,300 digits, ended in one problem and now ends the check, and `--print`, with a traceback. Against U4; only a damaged table does it | run with both, 3.13 and 3.9 | a table row with the file `src/<NUL>.py` |
| A4 | MINOR | register_check.py 125; register_adopt.py 143 | register_check.py 134; register_adopt.py 150 | A file made only of the first one or two bytes of a byte order mark (EF, or EF BB) is not UTF-8 text and has no mark. It was reported, and listed whole by the generator; it is now read as empty, in silence (`utf-8-sig` gives no error there). Against point 14 and U4, U8 | run with both: one problem, then none | `printf '\xef' > src/b.py` |
| A5 | MINOR | register_paths.py 92 (`isfile`) | register_paths.py `files_of` | A special file (a named pipe) whose name matches a pattern is now a source file, and the check waits on it for ever; it was left out. "Every name that is not a folder counts as a file" says so, U2 says the list does not change for such a tree | old: 0 problems; new: stopped after 10 s | `mkfifo src/p.py` |
| A6 | NOTE | specs/REGISTER.md 65 | specs/REGISTER.md 79 | The rule for people on a new function now asks for a row `01` in section 2 and the code's own commit in "Since". None of the three items names it; section 3 of `CODES.md` and the changelog do (S3). No code reads it | read | -- |
| A7 | NOTE | -- | specs/register/REG.md, rows of REG-PATHS-02 | The commit is given in words ("the commit "block 0: amendment 3""), where every other row has a hash; it is 90835f93, whose file is the one at the head | `git log` | -- |

## Not compared, and why

- Systems other than Linux: `files_of` now distinguishes capitals on every system and `glob` did not; read only.
- Folders that cannot be read: not run (the audit ran as root).
- The decision log: not in the checkouts, so the decisions are known only as the specification quotes them.
- The tests with the real history of revision 03 were run as they stand; no new random comparison with revision 03.
- The sentences of `CODES.md` that report earlier runs (the implementers' counts) were not repeated one by one.

## Weaknesses of the declaration

- It is precise and has a "must not change" part in each of the three items, but the items do not refer to each
  other. Block 0 changes which files every area holds; Block 1 (U4) and Block 2 (U8) then promise the same problems
  and the same tables for trees they describe only by the byte order mark, the patterns and the rows `*`. For
  hidden files, `__pycache__` and links these promises do not hold (run: a hidden file adds a problem and rows, a
  file in `__pycache__` or a linked folder loses them). The audit took Block 0's item as covering these; only what
  it does not describe is a finding.
- U2 is limited to trees without hidden names, `__pycache__` and links, and says nothing of the form of a pattern
  or of special files (A2, A5).
- Point 10 says that nothing else is reported about the file; the entry's status says that a wrong citation and a
  code in force in it still are. The code does the latter.
- Point 14 names, for `--print`, only the change from UnicodeDecodeError; before Python 3.12 a null byte also
  changes from ValueError to SyntaxError there. It follows from "under every Python version".
- The changes of `specs/REGISTER.md` are in no change scope (A6).
