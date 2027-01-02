# Change audit report -- 2027-01-02

Base: defbdb4d4710a75713638a9f97e309579673cffb   Head: 5c763eedefdd78ec3018d9468ef33d43c1271b48
Declared change: `specs/CODES.md` at the head, section 5, the three items "Change scope of amendment 7": Block 0
(with `read_source`, `files_of`, `base_of` of its Public API), Block 1 (with points 16 and 17 of (REG-CHECK-06)),
Block 2 (with (REG-ADOPT-03)). Decision D-379 (the decision log was not available to the audit).

## Verdict

UNDECLARED DIFFERENCES: no BLOCKER, one MAJOR, no MINOR, three NOTE. None shows on this repository: the seven areas
hold the same 415 files, the six generated tables are the same bytes, no code changed but the three named, and the
check gives 0 problems under both commits on Python 3.9 to 3.13. Apart from the MAJOR one, every difference found on
2,800 made-up trees and 30,000 patterns is one the declaration names. The MAJOR one: a source file that cannot be
examined (its folder can be listed but not searched, as after `chmod -R 644`) is no longer a file of its area. The
check is silent about it where it reported it, and the generator writes a table without it and returns 0 where it
stopped; the declaration says the list does not change on such a tree, and that a table is written "only from a tree
it can read whole".

## The declaration, as read

Changes, Block 0:
- D1: `read_source`, new (bytes, whole mark left out, UTF-8, line ends turned into `\n`; OSError, UnicodeDecodeError).
- D2: what counts as a file: a regular file, also through a link, or a link that leads nowhere; not a pipe, a socket
  or a device.
- D3: in a pattern, `.` and empty components left out; a pattern with `..` matches no file.
- D4: `**` as the last component stands for one or more names.
- D5: `base_of` leaves out `.` and empty components.
- D6: the docstring of `is_test_file`.
- D7: the marker becomes REG-PATHS-03.
- D8: the smoke test gains their cases.

Changes, Block 1:
- D9 (point 16): a source file is read with `read_source` only; a truncated byte order mark is not UTF-8 text.
- D10 (point 17): a ValueError while a row's file is opened or its symbols resolved is one problem.
- D11: the marker becomes REG-CHECK-06.
- D12: the smoke test gains their cases.

Changes, Block 2:
- D13: a source file is read with `read_source` only; the line of a bad byte counted from the file's first line.
- D14: a source file that cannot be read: `adopt_area` raises OSError; `main` writes nothing, names the file, returns 2.
- D15: the marker becomes REG-ADOPT-03.
- D16: the smoke test gains its cases.

Must not change:
- U1: `cells`, `read_areas`, `is_test_file`.
- U2: `base_of` for a pattern without a component `.` or empty.
- U3: the list of `files_of` for patterns without `.`, `..`, empty components or a last `**`, on a tree without a
  pipe, a socket or a device; so the files of the seven areas, the seven tables, the check's result here.
- U4: the text of `normalised` and every fingerprint.
- U5: the list of problems, order and wording, for every tree and register except in the cases of points 16 and 17.
- U6: `read_register`; the command line; the three ways of starting; the silenced warnings.
- U7: `part`, `module_parts`, `units_of_source`, `table_text`.
- U8: for a tree whose files can all be read and hold no truncated mark, `adopt_area` and the tables, byte for byte.
- U9: the refusals of `main` and their return value; the three ways of starting the generator.

## Files

| File | Change | Expected | Covered by |
|---|---|---|---|
| specs/register_paths.py | changed | yes | D1 to D7 |
| specs/test_register_paths.py | changed | yes | D8 |
| specs/register_check.py | changed | yes | D9 to D11 |
| specs/test_register_check.py | changed | yes | D12 |
| specs/register_adopt.py | changed | yes | D13 to D15 |
| specs/test_register_adopt.py | changed | yes | D16 |
| specs/register/REG.md | changed | yes | D7, D11, D15; one cell is F2 |
| specs/CODES.md | changed | yes | the specification |
| specs/roadmap/codes.md | changed | yes | rendering: commits, dates, report names |
| specs/test_reports/2027-01-02_1415_incremental.md | added | yes | a report |
| specs/change_audits/2027-01-02_1415_codes-amendments3-6.md | added | yes | a report |

Unchanged, as expected: specs/REGISTER.md, the tables TOOL, PIPE, JOINT, DSN, HPC, ROOT, and every file outside
specs/. No file deleted, renamed, or with another mode.

## Hunks

| File | Lines old -> new | Class | Declared item, or the reason |
|---|---|---|---|
| register_paths.py | 3-5 -> 3-6 | NEUTRAL | module docstring |
| register_paths.py | 13 -> 14 | DECLARED | D7 |
| register_paths.py | -- -> 18, 22 | CONSEQUENCE | imports `codecs` (D1) and `stat` (D2) |
| register_paths.py | 45 -> 48 | DECLARED | D7, the marker in `read_areas`; nothing else in it changed |
| register_paths.py | -- -> 87-108 | DECLARED | D1, `read_source` |
| register_paths.py | -- -> 110-112 | CONSEQUENCE | `_components`, the helper of D3 and D5 |
| register_paths.py | 88-90 -> 119-122 | NEUTRAL | docstring of `_matches` |
| register_paths.py | 95 -> 127-128 | DECLARED | D4 |
| register_paths.py | -- -> 132-138 | DECLARED in part | D2, `_is_file`; what it answers when `os.stat` fails on a name that is not a link is UNDECLARED (F1) |
| register_paths.py | 102-107 -> 143-152 | NEUTRAL | docstring of `files_of` |
| register_paths.py | -- -> 159-160 | DECLARED | D3, `..` |
| register_paths.py | 116 -> 163 | DECLARED | D3 |
| register_paths.py | 127 -> 174 | DECLARED in part | D2, the call of `_is_file`; F1 |
| register_paths.py | 133 -> 180 | DECLARED | D6 |
| register_paths.py | 139, 141 -> 186-189, 191 | DECLARED | D5 and its docstring |
| register_check.py | 127-128 -> 127-128 | NEUTRAL | docstring of `_Source` |
| register_check.py | 134-135 -> 134 | DECLARED | D9 |
| register_check.py | 429 -> 428 | CONSEQUENCE | D10 in `--print`: it reads the same rows before the check, and ended on the same error |
| register_check.py | 463 -> 462 | DECLARED | D11 |
| register_check.py | 561 -> 560-561 | DECLARED | D10, and a comment |
| register_adopt.py | 7, 32 -> 7-8, 33 | NEUTRAL | docstring; a comment on an import |
| register_adopt.py | 10, 136 -> 11, 138 | DECLARED | D15 |
| register_adopt.py | 132-134 -> 133-136 | NEUTRAL | docstring of `adopt_area` |
| register_adopt.py | 150-151 -> 152 | DECLARED | D13 |
| register_adopt.py | 215-216 -> 216-218 | NEUTRAL | docstring of `main`; not shown by `--help`, which gives the same bytes |
| register_adopt.py | 253 -> 255-258 | DECLARED | D14 |
| test_register_paths.py | 1, 8-9, 172-250 | DECLARED | D8; lines added only, no old test edited |
| test_register_check.py | 1, 16, 750-798 | DECLARED | D12; the same |
| test_register_adopt.py | 1, 14-15, 426-468 | DECLARED | D16; the same |
| register/REG.md, section 1 | 3 rows | DECLARED | D7, D11, D15 |
| register/REG.md, section 2 | 3 rows added | DECLARED | the same |
| register/REG.md, section 2 | the cell "Commit" of REG-PATHS-02 | UNDECLARED | F2 |

## Removed or replaced behaviour

| Old location | What it did | In the new code |
|---|---|---|
| register_paths.py 116 | the pattern split at `/`, all components kept | `_components`, line 163; `.`, `..` and empty: declared (D3) |
| register_paths.py 95 | a last `**` also matched no name | declared as removed (D4), line 127 |
| register_paths.py 127 | every name that is not a folder, if matched, was listed, whatever can be known about it | line 174, for regular files and links; pipes, sockets, devices: declared as removed (D2); a file that `os.stat` cannot examine: LOST (F1) |
| register_paths.py 141 | the base with `.` and empty components | declared as removed (D5) |
| register_check.py 134-135 | read with `utf-8-sig`, line ends translated | `read_source`; a truncated mark read as empty: declared as removed (D9) |
| register_check.py 429, 561 | the errors caught | the same ones and ValueError (D10) |
| register_adopt.py 150-151 | as register_check.py 134-135 | `read_source` (D13) |
| register_adopt.py 253 | an OSError ended `main` with a traceback | declared as replaced (D14) |

## Path inventory

- `files_of`. Old: per pattern, base, components below it, walk of the base's folder (`__pycache__`, `.git` and
  linked folders not entered; depth limited without `**`), each matched name listed; sorted, once each. New: the same
  steps in the same order. Added: a pattern with `..` skipped; `_is_file` after the match. Missing: F1.
- `_matches`: three paths (pattern used up; `**`; one name), all there; the `**` path starts at 1 when it is last.
- `base_of`: the loop is the same, over the filtered components.
- `_Source.__init__`: text, SyntaxError from UnicodeDecodeError with the cause kept (the check's choice between
  "parsed" and "scanned" reads `__cause__`), lines, cache: all there. OSError passes through as before.
- `_print_codes`, `_problems`: same paths, same order; one more error type in the clause that was there. The ValueError
  is not kept by `_Files`, so a file named by two rows is tried twice: no visible effect.
- `adopt_area`: files and bases, test files skipped, names refused, units, `*` rows, naming: all there, same order.
- `main` of the generator: every refusal before the building of the tables is unchanged and comes first; the new one
  stands in the loop that builds them, before the first is written.
- By `ast`: `cells`, `read_areas`, `read_register`, `normalised`, `fingerprint`, `part`, `module_parts`,
  `units_of_source`, `table_text` and every other function not listed above are identical (`is_test_file` but for its
  docstring, `check` identical but for the comment of its marker). None removed.

## Identification codes

The registers hold 4,820 codes at each commit (TOOL 609, PIPE 1,355, JOINT 920, DSN 1,206, HPC 626, ROOT 99, REG 5).

| Code | Old revision | New revision | Region changed | Named by the declaration |
|---|---|---|---|---|
| REG-PATHS | 02 | 03 | yes, and `read_source`, `_components`, `_is_file` added to it | yes |
| REG-CHECK | 05 | 06 | yes | yes |
| REG-ADOPT | 02 | 03 | yes | yes |
| REG-FINGERPRINT | 03 | 03 | no, same fingerprint and same row | -- |
| REG-NAMING | 01 | 01 | no, same fingerprint and same row | -- |
| the 4,815 others | 01 | 01 | no: tables and sources are the same bytes | -- |

None retired, none lost, no registered region changed with its code kept. The check gives 0 problems on each checkout
with its own code, on Python 3.9, 3.10, 3.11, 3.12 and 3.13; `--print` differs in the three lines above only.

## Behavioural comparison

All with PYTHONDONTWRITEBYTECODE=1, scripts in a temporary folder, both versions on the same tree at the same path.

1. This repository: for the seven areas, `read_areas`, `files_of` (415 files), `base_of`, and the tables built with one
   made-up callable: identical. `read_source` gives, for the 415 files, what `open(..., encoding="utf-8-sig")` gives.
2. 2,000 random trees (hidden names, `__pycache__`, `.git`, links to files and folders, dead and looping links, `\r\n`
   and `\r`, byte order marks, bytes that are not UTF-8, null bytes, syntax errors; damaged tables), 14 ordinary
   patterns, Python 3.13 and 3.9: `files_of`, `base_of`, `adopt_area`, `read_register`, `check`, `main` with `--print`
   and with `--area`, 212,072 calls of `normalised`, the tables written: no difference. The only ones are 1,297 runs of
   the generator's `main` that ended with an OSError and now return 2 with a message (D14).
3. 800 random trees with the patterns of D3 to D5 as well: differences in `files_of`, `base_of` and what follows from
   them, `normalised` none (83,685 calls).
4. 30,000 random patterns on 100 of those trees: the new `files_of` gives exactly what the old one gives for the pattern
   rewritten by D3 and D4, for all; 611 differ from the old list, none of them a pattern U3 protects.
5. Single cases, on 3.13 and 3.9: a truncated mark: one problem, and a row `*` (D9, D13); a pipe: not listed (the old
   one waited on it); a socket and a link to `/dev/null`: not listed (D2); a null byte in a row's file name and a number
   of 5,000 digits after `#`: one problem each (D10).
6. 400 files of up to about 1 MB with a bad byte at many places, 3.13 and 3.9: the same lines and the same messages.
7. As user 65534: a file without permission: listed by both, one problem by both, `main` returns 2 (D14). A folder that
   can be listed but not searched: F1.
8. The three ways of starting, `-W error`, `--help`: the same output.
9. The three test files of the old commit, unedited, against the new code: 33 passed, 3 skipped (they skip themselves),
   on 3.13 and 3.11. The new ones: 38 passed, 3 skipped, on 3.13.

## Findings

| ID | Severity | Old location | New location | What differs | Evidence | Reproducer |
|---|---|---|---|---|---|---|
| F1 | MAJOR | register_paths.py 127 | register_paths.py 132-138, 174 | A source file on which `os.stat` fails and that is not seen as a link is silently left out of its area. Old check: "src/sub/b.py: cannot be scanned (Permission denied)"; new check: nothing about it. Old generator: stopped with PermissionError, no table; new generator: writes the table without the file and returns 0, so the refusal of D14 never sees it. Against U3 and U5 (no pipe, socket or device in the tree) and against D14. Other failures of `os.stat` (a stale network file handle) take the same path by reading; only the permission case was run | run with both, as user 65534, Python 3.12 and 3.13; the new check then gives 0 problems on the table so written | as an ordinary user: `mkdir -p src/sub; echo 'y=1' > src/sub/b.py; chmod 744 src; chmod 644 src/sub`, pattern `src/**/*.py`, then the check, and the generator with no table |
| F2 | NOTE | register/REG.md, section 2, REG-PATHS-02 | the same row | The cell "Commit" now gives 90835f93, with a dated note, in place of words. No item of the three names it. The hash is right, and no code reads the cell | `git log -1 90835f93` | -- |
| F3 | NOTE | register_adopt.py 253 | register_adopt.py 255-258 | D14 is not wholly met: the message names the file only when the OSError does. When opening works and reading fails, it names the area alone ("[Errno 5] Input/output error"). The old traceback did not name the file either, so nothing is lost | run with both, 3.13 and 3.9 | `ln -s /proc/self/mem src/mem.py` |
| F4 | NOTE | register_adopt.py 150-155 | register_paths.py 99-102; REG.md, REG-ADOPT-03 | D13 declares a change in the line given for a file that is not UTF-8 text. No such change was found: the old code gave the same line. The source comment that `open` "decodes a large file piece by piece" was not borne out for `read()` of a whole file | comparison 6; a 240 KB file gives line 40001 under both | -- |

## Not compared, and why

- D-379 itself: the decision log is not in the checkouts.
- Network file systems, a file system that ignores case, and Windows: none here.
- Comparison 2 to 6 ran on 3.13 and 3.9 only, F1 on 3.12 and 3.13; 3.10, 3.11 and 3.12 ran the repository's check, and
  3.11 the old tests.
- The numbers the "Status" paragraphs of `CODES.md` give for the implementers' own comparisons were not repeated.

## Weaknesses of the declaration

- It is precise and has a "must not change" part for each block; the audit against it is strong.
- "What counts as a file" does not say what happens to a name whose kind cannot be found out; F1 lies there.
- U3 and U5 do not fit together: U5 exempts only points 16 and 17, yet the problems also change with D2 to D5. This was
  read as intended, since point 11 and Block 0 say so.
- Point 17 does not name `--print`, whose change was placed as its consequence.
- D13 announces a change that could not be observed (F4).
