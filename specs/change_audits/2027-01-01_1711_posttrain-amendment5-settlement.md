# Change audit report -- 2027-01-01
Base: 437b44dad28a0dc74bf44e97b5c0a5db4733f338   Head: 563ac9afc1a75cfade2b74a457ee656886a5b2c6
Declared change: `specs/POSTTRAIN.md` at the head, sec. 6, Block 5, paragraph "Change scope of the settlement of amendment 5 (D-366; old 437b44d)", with changelog row v11 and the passages citing D-366 in the entries of Blocks 2, 3 and 5, in sec. 4 and in sec. 8

## Verdict

ONLY THE DECLARED CHANGE

Every hunk of executable code maps to a declared item, and nothing the old code did is lost without a declaration. `toy_net.py` and its two test files differ in one comment and three docstring lines only. In the register's check, `_occurrences` and the marker loop are revision 02's code (430159c) again, and on 3,000 random trees every problem of revision 02 comes first, in its order and number. Two statements of the declaration are wrong about their own change, and I ran cases that show it. "The reading of sec. 5" does change: a row there that begins with "Code" was skipped and is now unreadable (B1). The reproducing setting "a tree with one area" does not always give the same list, because its order can change (B2). Both follow from sentences in the "Changes" part, so they are reported as NOTE and not as undeclared. The other three findings are also notes: one unlisted consequence, one missing record in the register, one sentence of specification text that the declaration does not name.

## The declaration, as read

Changes:
- D1 `_occurrences` is revision 02's again: one area, markers and citations of that area.
- D2 The loop of `check` over areas and files is revision 02's again; it also keeps the files of each area and those that could not be scanned.
- D3 New helper `_foreign`: per file, codes of scanned areas the file is not scanned for (citations, also at the head of a comment), and comments that begin with a code of an area not scanned.
- D4 `check` reports both after the problems of revision 02 and before those of sec. 5 and of the coverage.
- D5 `read_register` skips the header "Code" in secs. 1, 2 and 4, and the header "File" in sec. 5 only.
- D6 Stated effects against 437b44d: another area's code at the head of a comment is a citation, not a marker (no "2 markers"; "0 markers" when marked only there); a row of secs. 1, 2 or 4 that begins with "File" is unreadable; the new problems come later in the list; with areas that hold the same files, problems come per area.
- D7 `specs/REGISTER.md`: the region of REG-CHECK-03 gains `_foreign`, fingerprint renewed; PT-TOY-FIT-02 in force with a history row; the sec. 3 row marked as corrected; the text on what is registered, and the limits.
- D8 PT-TOY-FIT-02 in one comment and three docstring lines of `toy_net.py`, `test_smoke_toy_net.py` and `test_reference_toy.py`.
- D9 The register's smoke test adapted and extended.
- D10 (v11 and the D-366 passages) Specification text: sec. 4's new table and its corrections; what "as the bulk" lets through (Block 3); revision 02 of the training loop (Block 2); the stated limits of the coverage and a file that cannot be parsed as a declared problem (Block 5); two questions in sec. 8. Two reports added.

Must not change:
- U1 `normalised`, `fingerprint`, `_find_symbol`, `_definitions`, `_is_test_file`.
- U2 The coverage rule, its problems and their wording; the wording of every problem.
- U3 The reading of sec. 5.
- U4 The command line.
- U5 Everything `toy_net.py` computes; every fingerprint of a PT code.
- U6 The rule of need and its defaults ("the rule unchanged", v11).
- U7 Reproducing setting: on a tree with one area, or whose files hold no code of an area they are not scanned for, and with no row that begins with "File", both versions return the same list.

## Files

| File | Status | Expected | Covered by |
|---|---|---|---|
| specs/register_check.py | changed | yes | D1 to D5 |
| specs/test_register_check.py | changed | yes | D9 |
| specs/REGISTER.md | changed | yes | D7 |
| hpc/posttrain/toy_net.py | changed | yes | D8 |
| hpc/posttrain/tests/test_smoke_toy_net.py | changed | yes | D8 |
| hpc/posttrain/tests/test_reference_toy.py | changed | yes | D8 |
| specs/POSTTRAIN.md | changed | yes | D10 |
| specs/test_reports/2027-01-01_1618_incremental.md | added | yes | D10 |
| specs/change_audits/2027-01-01_1618_posttrain-amendment5.md | added | yes | D10 |

No other file changed; no deletion, rename or change of mode.

## Hunks

| File | Lines old -> new | Class | Declared item, or the reason |
|---|---|---|---|
| register_check.py | 199 -> 199 | DECLARED | D5; its effect in sec. 5 contradicts U3 (B1) |
| register_check.py | 282-283 -> 282-301 | DECLARED | D1, D3: `_occurrences` restored, head and docstring of `_foreign` |
| register_check.py | 285-305 -> 303-326 | DECLARED | D3: the old `_occurrences` becomes `_foreign`, without markers |
| register_check.py | 323-324 -> 344-346 | NEUTRAL | docstring of `check`; removed before the fingerprint is taken, parsed by nothing |
| register_check.py | 368-375 -> 390-395 | DECLARED | D2 |
| register_check.py | 380-382 -> none | DECLARED | D4: the report of markers of areas not scanned moves to 448-451 |
| register_check.py | after 422 -> 440-460 | DECLARED | D4; rebuilding `scanned` is a CONSEQUENCE of D2, since the coverage rule reads it |
| test_register_check.py | after 304, 306-307 -> 305-321 | DECLARED | D9: one expectation reversed (D6), new cases |
| test_register_check.py | after 421 -> 436-437 | DECLARED | D9: a file that cannot be parsed |
| toy_net.py | 13 -> 13 | DECLARED | D8 (docstring) |
| toy_net.py | 283 -> 283 | DECLARED | D8 (the marker comment, read by the check) |
| test_smoke_toy_net.py | 249 -> 249 | DECLARED | D8 (docstring) |
| test_reference_toy.py | 20 -> 20 | DECLARED | D8 (docstring; the command line's description uses its first line only) |
| REGISTER.md | 11-12 -> 11-13 | DECLARED | D7, what is registered |
| REGISTER.md | 44 -> 45 | DECLARED | D7, PT-TOY-FIT-02; the words on divergence in its Statement and the commit in "Since" are a CONSEQUENCE of the new revision |
| REGISTER.md | 53 -> 54 | DECLARED | D7, REG-CHECK-03 |
| REGISTER.md | after 73 -> 75 | DECLARED | D7, history row |
| REGISTER.md | 117 -> 119 | DECLARED | D7, correction added; the old text is kept |
| REGISTER.md | 137-139 -> 139-152 | DECLARED | D7, limits; the two old limits are kept |
| POSTTRAIN.md | after 15; 173; 194 -> 16; 174-176; 197-227 | DECLARED | D10: v11 and sec. 4 |
| POSTTRAIN.md | 373, 386, 429, 431, 454, 458 -> 406, 419-421, 465, 467, 490, 494-495 | DECLARED | D10: PT-TOY-FIT-02 in Block 2 |
| POSTTRAIN.md | 408-409 -> 443-445 | UNDECLARED (text) | "as built, the test is that the result has no `shape` or no `dtype`, and an array keeps the refusal it had": neither cites D-366 nor is named by v11 (B5). The code is the same in both versions. The code name on the same lines is D10 |
| POSTTRAIN.md | 538-541 -> 575-583 | DECLARED | D10: Block 3, a statement about the rule |
| POSTTRAIN.md | 727-730; after 737 -> 769-775; 783-791 | DECLARED | D10: (REG-CHECK-03), limits |
| POSTTRAIN.md | 790-791; 797-799 -> 844-845; 851-886 | DECLARED | D10: the scope of amendment 5 corrected, and the declaration itself |
| POSTTRAIN.md | 815-816, 830 -> 902-905, 919 | CONSEQUENCE | the oracle list follows D9 |
| POSTTRAIN.md | 495, 835 -> 532, 924 | NEUTRAL | status lines |
| POSTTRAIN.md | after 887 -> 977-987 | DECLARED | D10: sec. 8, points 6 and 7 |

## Removed or replaced behaviour

| Old location | What it did | In the new code |
|---|---|---|
| register_check.py:199 | skipped a row that begins with "File" in every section read | declared as removed for secs. 1, 2, 4 (D5, D6); still done for sec. 5, line 199 |
| register_check.py:199 | skipped a row that begins with "Code" in sec. 5 | removed by D5, while U3 says the reading of sec. 5 stays (B1) |
| register_check.py:298 | took a code of any scanned area at the head of a comment as a marker | declared as removed (D6); own area: line 293; other areas: citation, lines 322-325 |
| register_check.py:298 | collected comments of areas not scanned | line 319 |
| register_check.py:303 | collected citations of every scanned area | own area: line 298; other areas: line 324 |
| register_check.py:371-373 | scanned each file once | per area (D2, D6): lines 391-395; once per file for the foreign codes: lines 443-446 |
| register_check.py:380-382 | reported markers of areas not scanned within the scan | lines 449-451, same wording, later in the list (D4) |
| test_register_check.py:305-307 | expected "2 markers" for a second marker in another area's file | declared as changed (D6, D9): now no problem |

LOST: none.

## Path inventory

Top-level units of `register_check.py` compared by syntax tree: `read_register`, `_occurrences` and `check` differ, `_foreign` is new, all others are identical. `_occurrences` is identical to that of 430159c, the revision 02 that the declaration refers to.

- `read_register`. Old paths: heading; row outside a section or a table; empty, separator or header row; sec. 5 row; sec. 1, 2, 4 row. New: the same, in the same order; only the header condition changes (D5, B1). Returned keys unchanged.
- `_occurrences`. Old: markers, citations and strangers of all areas. New: markers and citations of one area. Strangers and other areas' citations are in `_foreign`. Missing: none beyond D6.
- `_foreign`. Citations in file order, for areas in `areas` and not in `own`; strangers in token order. It excludes no marker position, as D3 says.
- `check`, in order: unreadable rows; areas not scanned; fingerprints, missing files and symbols (all unchanged); the scan per area (D2); marker counts and places; retired codes; double revisions; histories (unchanged); foreign codes (new place, D4); sec. 5 and the coverage (unchanged). `scanned` keeps the same files in the same order, files that cannot be scanned included. `unscannable` still keeps such files out of the coverage and now also out of the foreign scan; the old version skipped their strangers too.
- `main`: unchanged.
- `toy_net.fit` and everything else in the three files under `hpc/posttrain/`: syntax trees identical once docstrings are removed.

## Identification codes

20 codes in force in each version; `python3 specs/register_check.py` gives 0 problems and exit 0 on both checkouts (Python 3.13 and 3.11).

| Code | Old revision | New revision | Region changed | Named by the declaration |
|---|---|---|---|---|
| PT-TOY-FIT | 01 | 02 | no (67f2005be39c86b2 in both) | yes (D7, D8, U5) |
| REG-CHECK | 03 | 03 | yes (6013e097bcd8baa6 -> 09619e889cb6ee47; `_foreign` added) | yes (D7); no row in sec. 3 of the register (B4) |
| the 18 others | same | same | no (fingerprints equal, from `--print`) | not applicable |

No code disappeared or was retired. In the source PT-TOY-FIT-01 is no longer cited; it stays in the register's secs. 2 and 3 as history.

## Behavioural comparison

1. **Own tests.** `python3 specs/test_register_check.py`, each version, Python 3.13 and 3.11: 9 pass, 1 skip, exit 0. `test_smoke_toy_net.py`, each version: 17 pass, 1 skip, exit 0; every printed measurement identical, only run times differ.
2. **Old register test against the new check** (a scratch copy of the new tree): 8 pass, 1 fail, in `test_edge_cases`, at the "2 markers" expectation reversed by D6. With that one statement removed: 9 pass, 1 skip.
3. **New register test against the old check**: fails in `test_edge_cases`, as it should.
4. **3,000 random trees and registers** (four source files; codes of own, other and unscanned areas as markers and citations; retired codes, gaps in histories, wrong fingerprints, unreadable rows, files that do not parse; layouts with one area, two areas, two areas on the same folder, and one area inside the other). `check` of 430159c, 437b44d and the head, each in its own process:
   - After setting aside the unreadable rows of sec. 5, which are reported at the head of the list in all versions that read sec. 5, the list of 430159c is an exact prefix of the new list in 3,000 of 3,000.
   - One area (761 trees): apart from rows that begin with "File" or "Code" and from the place of the markers of areas not scanned, old and new lists are equal in 761 of 761. With none of these present, 19 of 19 are identical.
   - Among those 761 trees, 663 with a marker of an area not scanned (and no such row) differ from the old list in order only, 4 do not differ (B2).
   - Two areas: the problems that go are marker counts, marker places and "marked ... but not in force"; those that come are "0 markers", marker counts and places, and citations. All follow from D6. Areas with the same files: besides the rows of D5, the only problem that comes is a second "cannot be scanned" (D6, per area).
5. **Single cases** built with the test's `build` helper:

   | Case | Old | New | Covered |
   |---|---|---|---|
   | sec. 1 row that begins with "File" | none | a row cannot be read | D6 |
   | sec. 5 row that begins with "Code" | none | a row cannot be read | D5, against U3 (B1) |
   | second marker in another area's file | 2 markers | none | D6 |
   | only marker in another area's file | none | 0 markers | D6 |
   | last revision of a retired code at the head of a comment in another area's file | marked but not in force | none | D6 in general, not listed (B3) |
   | file that cannot be parsed | cannot be parsed | same | U2 |
   | file that cannot be scanned, two areas on one folder | one problem | two | D6 |
   | one area: marker of an area not scanned, and a wrong history | marker, history | history, marker | D4, against U7 (B2) |

6. **`need.py` and `toy.py`**: no difference between the commits (U6).

## Findings

| ID | Severity | Old location | New location | What differs | Evidence | Reproducer |
|---|---|---|---|---|---|---|
| B1 | NOTE | register_check.py:199 | register_check.py:199 | A row of sec. 5 whose first cell begins with "Code" was skipped and is now "a row cannot be read". D5 implies it, but "Must not change" lists the reading of sec. 5, and neither the list of effects nor the reproducing setting excepts it. The repository has no such row. | comparison 5: old 0 problems, new 1 | add the row `\| Code of mod.py \| f \| r \|` to sec. 5 of a register, run both versions |
| B2 | NOTE | register_check.py:380-382 | register_check.py:440-451 | The reproducing setting promises the same list on any tree with one area. With a marker of an area not scanned and another problem of revision 02, the order differs. The later place itself is declared (D4, D6); the contents are equal. | comparison 4: 663 trees; comparison 5 | area XA only; a comment `# XB-Q-01` in the file and a history without XA-G |
| B3 | NOTE | register_check.py:386-387 | register_check.py:322-325, 452-458 | In another area's file, a comment that begins with the last revision of a retired code was "marked ... but not in force" and now gives no problem, since a citation of that revision is allowed. It follows from D6, which names two other effects and not this one. Revision 02 did not report it either. | comparison 5: old 1, new 0 | retire XC-H-01; put `# XC-H-01` in a file of area XA |
| B4 | NOTE | REGISTER.md:53 | REGISTER.md:54 | REG-CHECK-03 keeps its revision while the problems it returns change against 437b44d. The register's sec. 3 says that a rewrite which keeps its code is recorded there, and holds no row for it. The declaration names the renewed fingerprint only. | fingerprints 6013e097bcd8baa6 and 09619e889cb6ee47; secs. 2 and 3 of the register | reading |
| B5 | NOTE | POSTTRAIN.md:408-409 | POSTTRAIN.md:443-445 | A clause was added to Block 2's contract on how a hook result is tested (no `shape` or no `dtype`). Neither the change scope nor v11 names it. It describes `toy_net.py:235`, the same in both versions; no behaviour changes. | diff; toy_net.py:235 | reading |

## Not compared, and why

- Python 3.9: not installed. Both versions ran on 3.13 (the register's check) and 3.11.
- `test_reference_toy.py` was not run: its syntax tree, and those of `toy_net.py`, `toy.py` and `need.py`, are equal in both versions apart from docstrings.
- The numbers in sec. 4's new table were not recomputed. The script they come from, `as_bulk_rate_check.py`, is not in the repository. I checked only that the maxima quoted in the text of sec. 4, Block 3 and sec. 8 agree with the table.
- The two added reports were checked for presence and for the entries the declaration refers to, not for the truth of their contents.

## Weaknesses of the declaration

- It is specific: it has a "Must not change" part and a reproducing setting, so this audit is a strong one for the code.
- Two of its guarantees are broader than the change it describes: "the reading of sec. 5" (B1) and "a tree with one area" (B2).
- Its list of effects reads as complete and is not (B1, B3).
- The paragraph covers the code, the register and the tests. The changes to sec. 4, Blocks 2 and 3 and sec. 8 are declared only by the changelog row and by the passages themselves, so for those the text that changed is also its own declaration (and B5 is in neither).

## Settlement by the project (added by the orchestrator, 2027-01-01)

Not part of the auditor's report. No code changes follow from it.

| ID | Outcome | What was done |
|---|---|---|
| B1 | Declared | The change scope now excepts it: a row of sec. 5 that begins with "Code" is unreadable, no longer skipped. |
| B2 | Declared | The reproducing setting now excludes a marker of an area that is not scanned, and says that with one the two lists hold the same problems in another order. |
| B3 | Declared | Added to the list of effects: the last revision of a retired code at the head of a comment in another area's file is a citation and gives no problem. |
| B4 | Recorded | `specs/REGISTER.md`, sec. 3: REG-CHECK-03 was built twice before the wave closed; the second build is in force; why the number was kept. |
| B5 | Declared | `specs/POSTTRAIN.md`, changelog row v12, names the clause v11 added to Block 2's outputs; it describes code that did not change. |
