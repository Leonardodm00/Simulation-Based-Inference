# Change audit report -- 2027-01-01
Base: 430159ca3bff175059b4c57d1bdc6b0f70d4c4be   Head: 437b44dad28a0dc74bf44e97b5c0a5db4733f338
Declared change: `specs/POSTTRAIN.md` at the head, sec. 6, the three paragraphs "Change scope of amendment 5 (D-365; old 430159c)" of Blocks 2, 4 and 5, with changelog rows v9 and v10 and the passages of the entries that cite D-365 or amendment 5

## Verdict

UNDECLARED DIFFERENCES

There is no BLOCKER and no MAJOR. In Blocks 2 and 4 every difference is declared: for every training that stays finite, trained parameters, returned dict and generator states are bit-identical, and the reference test at seed 0 differs only in the two printed numbers. All undeclared differences in code are in the register check (Block 5), in cases that do not occur in the repository now: a register row whose first cell starts with "File" is no longer reported as unreadable (A1); markers, and not only citations, are now matched across areas, which also removes one problem that revision 02 reported (A2); a scanned source file that does not parse is a new problem (A3). Two notes concern the order and number of problems in the list (A4, A5), one a line of the specification (A6).

## The declaration, as read

Changes:
- D1 (Block 2) A `draw_batch` result that is not a torch tensor raises ValueError naming `draw_batch` (before: AttributeError for a list or None).
- D2 (Block 2) A diverging training (non-finite embedding of a batch or of the selection rows in the joint stage, or non-finite batch loss) raises RuntimeError naming the epoch, with the best state loaded and the net in eval mode.
- D3 (Block 2) A non-finite embedding of the selection rows before training, joint stage: that RuntimeError, naming epoch 0 (before: ValueError from `log_q`).
- D4 (Block 2) The docstring of `fit`; smoke test oracles 9 and 10 (three checks).
- D5 (Block 4) The printed line of oracle 4 shows the null's median and the excess again.
- D6 (Block 5) `check` reports a definition in no region and not listed, and a wrong row of sec. 5.
- D7 (Block 5) `check` reports a marker of an area that is not scanned.
- D8 (Block 5) `check` reports a citation, in any scanned file, of any scanned area's code that is not in force. The definition (REG-CHECK-03) says more: "every scanned file is searched for the codes of every scanned area", markers included.
- D9 (Block 5) `read_register` reads sec. 5 and returns "unregistered"; `_occurrences` takes the areas and returns a third list; new helpers `_definitions`, `_is_test_file`.
- D10 (Block 5) `specs/REGISTER.md`: REG-CHECK-03; sec. 5; the regions of twelve PT codes and of REG-FINGERPRINT-02 extended; PT-TOY-FIT-01's fingerprint renewed. The smoke test extended.
- D11 (specification) v9 and v10: the table by bulk size in sec. 4, sec. 2's codes and the bound b, late declarations for amendment 4, as-built notes, statuses.

Must not change:
- U1 (Block 2) For finite trainings with valid hooks: trained parameters, returned dict, random numbers and their order, bit for bit.
- U2 (Block 2) `embed`, `log_q`, `draw`, `hpd`, the config checks; every existing refusal, its type, condition and wording, wrong tensors and arrays from a hook included.
- U3 (Block 4) Everything computed; every oracle's condition and measured value.
- U4 (Block 5) `normalised` and `fingerprint`; no source line of `toy.py` or `need.py`.
- U5 (Block 5) Every problem revision 02 reports, its condition and wording, and the order of those problems; the keys `read_register` returned; the command line.
- U6 (Block 5) The reproducing setting: the same list from both versions on a tree with everything covered, no stranger marker and no citation across areas.

Each paragraph has a "must not change" part. Blocks 2 and 5 also give a reproducing setting; Block 4 gives none and needs none.

## Files

| File | Status | Expected | Covered by |
|---|---|---|---|
| hpc/posttrain/toy_net.py | changed | yes | D1 to D4 |
| hpc/posttrain/tests/test_smoke_toy_net.py | changed | yes | D4 |
| hpc/posttrain/tests/test_reference_toy.py | changed | yes | D5 |
| specs/register_check.py | changed | yes | D6 to D9 |
| specs/test_register_check.py | changed | yes | D10 |
| specs/REGISTER.md | changed | yes | D10 |
| specs/POSTTRAIN.md | changed | yes | D11 |
| specs/test_reports/2027-01-01_1525_incremental.md | added | yes | v9 |
| specs/change_audits/2027-01-01_1525_posttrain-amendment4.md | added | yes | v9 |

Nothing outside the list; no rename, deletion or mode change. All nine files are pure ASCII with LF.

## Hunks

Line numbers are old -> new.

| File | Lines old -> new | Class | Item, or reason |
|---|---|---|---|
| toy_net.py | - -> 235-237 | DECLARED | D1; an object with a shape but no dtype (a memoryview) goes the same way |
| toy_net.py | 252 -> 255; 260 -> 263-268; 271-273 -> 279-281 | DECLARED | D4, docstring |
| toy_net.py | 301-302 -> 294-295 | CONSEQUENCE | D2: `snapshot` moved up, text unchanged, because the error path needs a state before the first loss |
| toy_net.py | 305, 307 -> 297, 328, 330 | CONSEQUENCE | D2, D3: `epoch`, `best_epoch` and the first snapshot are set before the first selection loss; nothing between the two places writes to the net |
| toy_net.py | - -> 299-304; 287 -> 307-313 | DECLARED | D2, D3; `embed` is now a wrapper of `net.embed` that tests its result |
| toy_net.py | 318 -> 337; - -> 338-339 | DECLARED | D2; the loss is read before the step instead of after it, the same value |
| test_smoke_toy_net.py | - -> 12-13, 492-588 | DECLARED | D4; no existing check edited |
| test_reference_toy.py | 143-146 -> 143-147 | DECLARED | D5; no other script was found to parse this line |
| register_check.py | 14, 177, 181-183, 264 -> 14, 17-19, 180, 184-186, 319-324 | DECLARED | docstrings of D6 to D9 |
| register_check.py | 185, 193 -> 188, 196 | DECLARED | D9 |
| register_check.py | 196 -> 199 | DECLARED in part | the header of sec. 5 needs "File"; that it applies to secs. 1, 2 and 4 too is UNDECLARED: A1 |
| register_check.py | - -> 201-207 | DECLARED | D9 |
| register_check.py | - -> 242-279 | DECLARED | D9 |
| register_check.py | 232-233, 236, 242-243, 248, 250 -> 282-288, 291, 297-298, 303, 305 | DECLARED | D7, D8, D9; for markers across areas see A2 |
| register_check.py | 266 -> 326 | DECLARED | D10, the marker |
| register_check.py | 308 -> 368; - -> 371-373 | CONSEQUENCE | D8: each file is scanned once, for all areas; effect with overlapping areas: A4 |
| register_check.py | 312 -> 375; - -> 380-382 | DECLARED | D7, D8 |
| register_check.py | - -> 378 | CONSEQUENCE | D6: a file that cannot be scanned is not reported again |
| register_check.py | - -> 423-474 | DECLARED | D6; the branch at 439-441 is UNDECLARED: A3 |
| test_register_check.py | 12-31 -> 13-35; 90-130 -> 94-142; - -> 159-164 | DECLARED | D10, text and helpers; `build` gives the same tree as before plus an empty sec. 5 |
| test_register_check.py | - -> 245-251 | DECLARED | D10 (oracle 4, `Class.NAME`) |
| test_register_check.py | 261-263 -> 289-292 | CONSEQUENCE | D6: a code retired while its function stays needs a row in sec. 5; declared under "Consequences" |
| test_register_check.py | - -> 285, 287, 293-307 | DECLARED | D10 (oracle 5) |
| test_register_check.py | 283 -> 327-328 | CONSEQUENCE | D9, the new key |
| test_register_check.py | 289-292 -> 334-337 | CONSEQUENCE | D6: a missing file or symbol gives two problems; declared under "Consequences" |
| test_register_check.py | - -> 360-421 | DECLARED | D10 (oracles 7 and 8) |
| REGISTER.md | 34-54 -> 35-58 | DECLARED | D10 |
| REGISTER.md | - -> 90, 104-117, 124-139 | DECLARED | D10 |
| REGISTER.md | 11 -> 11-12 | NEUTRAL | prose outside the tables `read_register` reads |
| POSTTRAIN.md | all | DECLARED | D11, text; one line is not named: A6 |
| the two reports | added | DECLARED | no executed content; their base and head hashes are those of amendment 4 |

## Removed or replaced behaviour

| Old location | What it did | In the new code |
|---|---|---|
| toy_net.py:287 | `embed` = `net.embed`, joint stage | inside the wrapper, toy_net.py:309-313 |
| toy_net.py:301-302 | `snapshot` | toy_net.py:294-295 |
| toy_net.py:305, 307 | start values, first snapshot | toy_net.py:297, 328, 330 |
| toy_net.py:318 | recorded the batch loss | toy_net.py:337 |
| `fit`, flow-only stage | went on after a NaN loss and returned with `train_last` NaN | declared replaced (D2) |
| `fit`, joint stage | ValueError from `log_q` on a non-finite embedding, net left as it was | declared replaced (D2, D3) |
| test_reference_toy.py:143-146 | printed oracle 4's line | all its values kept, two added (D5) |
| register_check.py:196 | reported a row of secs. 1, 2 or 4 starting with "File" as unreadable | LOST (A1) |
| register_check.py:242 | took the markers of the file's own area only | replaced (D7, D8); effect on markers: A2 |
| register_check.py:248 | took the citations of the file's own area only | declared replaced (D8) |
| register_check.py:308-312 | scanned a file once per area that holds it | once in all, for every area (A4) |
| test_register_check.py:261-263, 283, 289-292 | four expectations | restated, see Hunks |

## Path inventory

Every top-level unit and method of the eleven Python files under `hpc/posttrain/` and `specs/` was compared by syntax tree with docstrings removed. Changed: `_epoch_batches`, `fit`, `run_seed`, `read_register`, `_occurrences`, `check`, and in test_register_check.py `build`, `problems_of`, `test_invariants`, `test_edge_cases`, `test_contract`, `test_repository`. New: `_definitions`, `_is_test_file`, the new checks and their helpers. None gone. All other units are identical, among them all of `toy.py`, `need.py` and `_ptpath.py`, every method of `ToyNet`, both configs, `hpd`, `normalised`, `fingerprint`, `_find_symbol`, `main`, `AREAS` and `DIGITS`.

| Unit | Old paths | New paths | Missing | Added |
|---|---|---|---|---|
| `_epoch_batches` | permutation (one `randperm` per epoch); hook: shape and dtype, range | the same order, same messages | none | not a tensor or array, tested first |
| `fit`, checks | pairs, selection pairs, cfg, n_sel, weights | the same order | none | none |
| `fit`, set-up | params and embeddings, Adam, selection loss, snapshot, train mode | snapshot, params and embeddings, Adam, selection loss, train mode | none | error path to the best state |
| `fit`, batch | loss, zero_grad, backward, clip, step, record | loss, record, finite?, zero_grad, backward, clip, step | none | two divergence tests |
| `fit`, epoch end | mean, selection loss, best, patience | the same | none | test of the selection embeddings (joint) |
| `fit`, end | load best, eval, dict | the same | none | none |
| `run_seed` | data, fit, KL, nodes, five oracles | the same | none | two printed values |
| `read_register` | secs. 1, 2, 4 | the same, then sec. 5 | rows starting with "File" (A1) | "unregistered" |
| `_occurrences` | markers, citations of one area | of all scanned areas | none | strangers |
| `check` | unreadable rows, areas, regions, scan, marker counts, retired, two revisions, history | the same order | the "0 markers" problem when the marker is in another area's file (A2); a duplicate (A4) | strangers, cross-area, coverage, sec. 5, parse failure (A3) |

## Identification codes

`python3 specs/register_check.py`: 0 problems, exit 0, on both checkouts. 19 codes in each; none retired; each code in force has exactly one marker in the source. "Region text changed" compares the OLD symbol list on both trees.

| Code | Old revision | New revision | Region text changed | Symbols added to the region | Named by the declaration |
|---|---|---|---|---|---|
| REG-CHECK | 02 | 03 | yes | 2 new helpers and 8 existing names | yes (D10); the 8 names are not mentioned |
| PT-TOY-FIT | 01 | 01 | yes, code not raised | none | yes (D10), recorded in the register's sec. 3 |
| REG-FINGERPRINT | 02 | 02 | no | `DIGITS` | yes (D10) |
| PT-TOY-CFG, PT-TOY-PRIOR, PT-TOY-SIG, PT-TOY-POST, PT-TOY-ERR, PT-TOY-NETCFG, PT-TOY-ENC, PT-TOY-FLOW, PT-TOY-HPD, PT-NEED-CFG, PT-GAP, PT-NULL | 01 | 01 | no | 1 to 4 each | yes (D10), twelve codes |
| PT-TOY-SIM, PT-REGION | 01 | 01 | no | none | not concerned |
| PT-NEED, PT-VERDICT | 02 | 02 | no | none | not concerned |

For the thirteen extended regions, the fingerprint of the new symbol list is the same on the old and on the new tree and equals the register's, as its sec. 3 states. In the rows of sec. 1 that exist in both commits, only symbols and fingerprints changed.

## Behavioural comparison

Environment: Python 3.11.18, torch 2.10, NumPy 2.4.6, one thread. The two versions of Blocks 1 to 4 ran in separate processes. Scripts were kept in a temporary folder.

1. **Each version's own tests** (`python <test file>`): all exit 0. Old: 14 (toy), 14 (toy_net), 11 (need), 8 (register) pass; new: 14, 17, 11, 9. The measured values of every check common to both are identical.
2. **The old tests on the new code** (the head exported, the three edited test files replaced by the old ones):
   - toy_net: 14 of 14 pass, with identical values. Reference test, seed 0: 5 of 5, lines identical to the old version's.
   - register: 6 of 8 pass. `test_edge_cases` stops at the retired code whose function stays (declared consequence of D6), `test_contract` at the set of keys (D9).
3. **Block 2, old against new**, 147 recorded items compared by bytes, 125 identical:
   - 16 normal trainings (joint and flow-only; default config, weights, hook, batch = n, uneven batches, early stopping, lr up to 1): returned dict, every parameter, the state of both generators, the train/eval mode and the inputs all identical (U1).
   - `embed`, `log_q`, `draw`, `hpd` on two nets, and all refusals tried (arguments of `fit`, both configs, the public functions): identical in type and wording (U2).
   - Hook results that are tensors or arrays of wrong dtype, shape or range (11 kinds, and one that comes in a later epoch; both stages): identical.
   - The 22 that differ: 12 hook results that are neither (D1); 7 joint and 3 flow-only divergences (D2, D3). After a divergence the net is in eval mode and finite, unless it was given non-finite.
   - Unchanged as declared: a flow-only training whose selection loss is NaN in its last epoch returns normally; a non-finite stored embedding still gives ValueError.
4. **Reference test**, `test_reference_toy.py --seeds 0`, both versions: exit 0, 37 epochs, best 29, selection loss -4.183; oracles 1, 2, 3, 5 print identical lines; oracle 4 adds "null median 0.038, excess 0.003" and nothing else changes (U3).
5. **Register check, old against new:**
   - `normalised` and `fingerprint` on 711 definitions of both trees: no difference (U4).
   - `read_register` on both registers: the old keys identical.
   - Command line with no option, `--print`, `--root`, and a missing register: same form and exit codes.
   - 128 combinations of seven revision-02 faults: identical lists, order included (U5, U6). About 40 single cases: identical or the old list in its order with declared additions, except A1 to A4.
   - Changes made on a copy of the repository: a changed helper, a dropped marker, a wrong revision, a wrong history row and a comment give identical lists; a marker `PX-GAP-09` and a citation of REG-CHECK-01 in `need.py` are new problems (D7, D8).
   - The new check on the old tree: 34 definitions without a region (D6); the old check on the new tree: 0 problems.

## Findings

| ID | Severity | Old location | New location | What differs | Evidence | Reproducer |
|---|---|---|---|---|---|---|
| A1 | MINOR | register_check.py:196 | register_check.py:199 | A row of secs. 1, 2 or 4 whose first cell starts with "File" is skipped in silence. Revision 02 reported it ("a row cannot be read"). The skip is meant for the header of sec. 5 but holds in every section. Against U5. | comparison 5: old 1 problem, new 0 | add the row `\| File-X-01 \| a \| b \| c \| d \| e \| f \|` to sec. 1 of REGISTER.md, run both versions |
| A2 | MINOR | register_check.py:242 | register_check.py:297-298, 383-386 | Markers, too, are matched across areas. The change scope names citations only; the definition (REG-CHECK-03) covers both. Two effects: (a) a second marker in another area's file is now a problem; (b) a code whose region and only marker are in another area's file was "0 markers in the source" and is now accepted. (b) is a problem of revision 02 that is gone, against U5. | comparison 5: (a) old 0, new 1; (b) old 1, new 0 | (b): areas {"XA": ("src/area",), "XC": ("src/other",)}, register XA-H-01 on function `h` of src/other/h.py and mark it there |
| A3 | MINOR | - | register_check.py:439-441 | A scanned source file that can be split into tokens but does not parse is a new problem, "cannot be parsed". If a code is registered in it, the file is now reported twice. Neither the change scope nor (REG-CHECK-03) names it. | comparison 5: old 0, new 1 (no code); old 2, new 3 (two codes) | a file `b.py` with the line `x = = 1` in a scanned folder |
| A4 | NOTE | register_check.py:308-312 | register_check.py:371-373 | When two areas hold the same file, the problems come file by file, no longer area by area, and a file that cannot be scanned is reported once, not twice. The folders in `AREAS` do not overlap, so this arises only through the argument `areas`. Against U5 (order). | comparison 5 | areas {"XA": ("src/area",), "XC": ("src/area",)}, a marker XC-Z-01 in b.py and XA-Z-01 in mod.py |
| A5 | NOTE | - | register_check.py:387-393 | The declaration says the new problems come after those of revision 02, except a marker of an area that is not scanned. A wrong citation across areas is also reported where its file is scanned, before marker counts and histories. The old problems keep their order. | the citation precedes the history problem | a cross-area citation of an old revision together with a wrong history |
| A6 | NOTE | POSTTRAIN.md, Block 4, oracle 4 | POSTTRAIN.md:675-676, 685 | "observed 0.024 to 0.040" became four values "at seeds 0 to 3, this test after amendment 4", and the status now says seeds 0 to 3 after amendment 4 (before: seeds 0 and 1). The changelog says only "statuses". Text; the value at seed 0 was confirmed here. | diff; reference test | reading |

## Not compared, and why

- Python 3.9 and 3.13, SciPy 1.10, scikit-learn 1.3, older torch and zuko: not installed or not run. The statement in Block 5's status about Python 3.13 was not checked.
- The reference test at seeds 1 to 3: not run. At seed 1 the declaration claims unchanged values; nothing that is computed there changed in the syntax trees except `fit`, covered by comparison 3.
- The new table of sec. 4 and the numbers in the two added reports: text, not re-measured.
- D-365 itself is in the log on another branch; it was read as `specs/POSTTRAIN.md` states it.
- Bit identity was tested on CPU with one thread only.

## Weaknesses of the declaration

The declaration is specific and testable, so the audit rests on firm ground. Its weak points:
- Block 5 promises that every problem of revision 02 keeps its condition, while (REG-CHECK-03) has every file searched for every area's codes. For markers the two statements contradict each other (A2).
- The reproducing setting of Block 5 excludes citations across areas but not markers across areas, overlapping areas, or files that do not parse.
- Its statement about where new problems stand in the list is incomplete (A5).
- It counts thirteen extended regions and does not say that REG-CHECK-03's region also took in eight existing names.
- The definition of a hook result to refuse, "not a torch tensor", and the code's test, "has no shape or no dtype", differ. The result is ValueError either way, with the old wording for arrays, as "must not change" requires.

## Settlement by the project (added by the orchestrator, 2027-01-01, D-366)

Not part of the auditor's report. Each difference was reproduced on both checkouts before it was settled.

| ID | Outcome | What was done |
|---|---|---|
| A1 | Restored | Lost behaviour. Each section of the register skips its own header only; a row of sec. 1, 2 or 4 that begins with "File" is unreadable again. In the smoke test. |
| A2 | Restored | Lost behaviour. `_occurrences` and the loop over areas and files are revision 02's code again, as it was; markers are looked for in the files of the code's own area. What revision 03 adds (other scanned areas' codes as citations, markers of areas not scanned) runs after it, through a new helper. The case (b) gives "0 markers" again. In the smoke test. |
| A3 | Declared | A scanned source file that cannot be parsed is a problem of its own: its definitions cannot be listed. In (REG-CHECK-03), the change scope and the smoke test. |
| A4 | Restored | By the same restoration: with areas that hold the same files the problems come as under revision 02, in order and number. |
| A5 | Restored | By the same restoration: every new problem comes after those of revision 02; the change scope gives their order. |
| A6 | Declared | The changelog row v11 says that Block 4's oracle 4 and status give the bounds of seeds 0 to 3, from the run of seeds 2 and 3 made after amendment 4. |

The previous and the restored check give the same list of problems on 19 trees, the auditor's cases among them.
The weaknesses named are taken up: the change scope now names the eight existing names that REG-CHECK-03's
region took in, and Block 2's entry says how a hook result is tested.
