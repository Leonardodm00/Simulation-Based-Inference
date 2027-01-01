# Change audit report -- 2027-01-01
Base: 5da3bfbfc4ac4a590ef2b5b5cdd7a9fd989c5df2   Head: 430159ca3bff175059b4c57d1bdc6b0f70d4c4be
Declared change: `specs/POSTTRAIN.md` at the head, sec. 6, the five paragraphs "Change scope of amendment 4 (D-364; old 5da3bfb)" of Blocks 1 to 5, with changelog rows v7 and v8 and the passages of the entries that cite D-364

## Verdict

UNDECLARED DIFFERENCES

No BLOCKER and no MAJOR: nothing the old code did on a main path is lost, and every output compared for an input that both versions accept is bit-identical, apart from the declared bound and verdict. The undeclared differences are four MINOR ones and four NOTEs: `toy_net.py` refuses a few inputs beyond the declared lists (bools, 0-dimensional tensors); the register check accepts a `Class.NAME` symbol; the reference test no longer prints two numbers of the prior node; the wording of three existing refusals changed; and small test and spec points. None affects a result of the blocks or tests as they are used now.

## The declaration, as read

Changes:
- D1 (Block 1) `kl_and_entropy` raises ValueError for a negative weight.
- D2 (Block 1) Markers PT-TOY-CFG-01 and PT-TOY-PRIOR-01; docstrings.
- D3 (Block 1) Smoke test: two refusal cases added to oracle 10.
- D4 (Block 2) `ToyNet(cfg)` checks NetConfig's ranges and `fit` FitConfig's, as listed in "Parameters" (ints >= 1; finite and > 0; batch 1 to n); ValueError naming the field.
- D5 (Block 2) x, theta, z must be float32 tensors; n, n_draws ints >= 1; ValueError naming the argument.
- D6 (Block 2) Private helpers; `_edge_distances` takes the argument's name; marker PT-TOY-NETCFG-01; docstrings (`train_last` always a float, v8).
- D7 (Block 2) Smoke test: two checks added, the case epochs = 0 removed.
- D8 (Block 3) `node_need` returns "bound" = gap_region + sensitivity - gap_bulk, None below n_min.
- D9 (Block 3) `verdicts`: AS_BULK when bound <= delta, no longer excess + sensitivity <= delta.
- D10 (Block 3) Markers raised to PT-NEED-02 and PT-VERDICT-02; PT-NEED-CFG-01 added; docstrings; the comment of `delta`.
- D11 (Block 3) Smoke test: oracle 7 restated, oracle 11 added.
- D12 (Block 4) Oracle 4 tests "bound" against 0.05 and prints the sensitivity and the bulk's gap; docstring codes; comments of the bounds.
- D13 (Block 5) `normalised` prefixes the nesting depth and cuts docstrings exactly (REG-FINGERPRINT-02).
- D14 (Block 5) `_find_symbol` also finds module-level assigned names.
- D15 (Block 5) `check` reports a code whose area is not scanned (REG-CHECK-02).
- D16 (Block 5) `_comment_columns`, `_docstring_lines` replaced by `_scan_tokens`, `_docstring_cuts`; `_assigns` new.
- D17 (Block 5) REGISTER.md renewed: every fingerprint, four raised codes, four new codes, five rewrites. Smoke test extended.

Must not change:
- U1 Every output of `toy.py` for inputs still accepted; random numbers and their order; every other refusal.
- U2 For inputs still accepted: `embed`, `log_q`, `draw`, `fit`, `hpd` bit for bit; random numbers; the refusals that existed.
- U3 `region_rows`, `calibration_gap`, `null_test`, the config check; `node_need`'s other keys and random numbers; `verdicts`' q, WORSE, TOO_FEW without p, the refusal.
- U4 Reference test: everything computed, and oracles 1, 2, 3, 5, whose values at seeds 0 and 1 are identical.
- U5 `read_register`; every other problem, its condition and wording; the command line; the fingerprint's other rules.

Every paragraph has a "must not change" part and a reproducing setting.

## Files

| File | Status | Expected | Covered by |
|---|---|---|---|
| hpc/posttrain/toy.py | changed | yes | D1, D2 |
| hpc/posttrain/toy_net.py | changed | yes | D4 to D6 |
| hpc/posttrain/need.py | changed | yes | D8 to D10 |
| hpc/posttrain/tests/test_smoke_toy.py | changed | yes | D3 |
| hpc/posttrain/tests/test_smoke_toy_net.py | changed | yes | D7 |
| hpc/posttrain/tests/test_smoke_need.py | changed | yes | D11 |
| hpc/posttrain/tests/test_reference_toy.py | changed | yes | D12 |
| specs/register_check.py | changed | yes | D13 to D16 |
| specs/test_register_check.py | changed | yes | D17 |
| specs/REGISTER.md | changed | yes | D17 |
| specs/POSTTRAIN.md | changed | yes | the declaration itself |
| specs/test_reports/2027-01-01_1443_incremental.md | added | yes | changelog v7 |

Nothing outside the list; no rename, deletion or mode change; all files pure ASCII with LF.

## Hunks

Line numbers are old -> new.

| File | Lines old -> new | Class | Item, or reason |
|---|---|---|---|
| toy.py | 16 -> 16-17; 262-264 -> 265-268 | DECLARED | D2, docstrings |
| toy.py | - -> 39; - -> 229 | DECLARED | D2, markers |
| toy.py | - -> 279-280 | DECLARED | D1. It precedes the sum check, so a row that is both negative and off-sum gets the new message (still ValueError) |
| toy_net.py | 13 -> 13-14; 52, 65, 81, 96, 125, 215-222, 291-292 (docstrings); - -> 96 | DECLARED | D6, docstrings and marker |
| toy_net.py | - -> 21; - -> 34-70; 33 -> 72-73 | DECLARED | D4, D5, D6; the refusal of bools and 0-dimensional tensors inside it is UNDECLARED (A1) |
| toy_net.py | 47 -> 87; 102 -> 148; 109 -> 155 | DECLARED | D6, the name in the message |
| toy_net.py | 84-85 -> 130 | DECLARED | D4; pad's check moved to `_check_net_config`, same message |
| toy_net.py | - -> 197 | DECLARED | D5 |
| toy_net.py | 153-154 -> 201; 296-297 -> 347 | DECLARED | D5; changed wording of the old refusal: A4 |
| toy_net.py | 230-231 -> 281 | DECLARED | D4, same place in the order of checks; changed wording: A4 |
| need.py | 14, 47, 217-226, 253 (docstrings, comment); - -> 44; 240 -> 243; 276 -> 280 | DECLARED | D10 |
| need.py | 236 -> 238-239; - -> 247 | DECLARED | D8 |
| need.py | 283 -> 287 | DECLARED | D9 |
| test_smoke_toy.py | - -> 339-342 | DECLARED | D3; one of the two cases is an acceptance (A6) |
| test_smoke_toy_net.py | 12 -> 12-13; 337-339 -> -; - -> 420-489 | DECLARED | D7 |
| test_smoke_toy_net.py | - -> 113-122; 405-409 -> 413 | CONSEQUENCE | helper `refusal` shared with D7's checks; the 29 old cases are kept and still checked for ValueError |
| test_smoke_need.py | - -> 14, 48, 386-402; 104-112 (`overconfident` with b, `population_gap`) | DECLARED | D11 and its helpers |
| test_smoke_need.py | 126-127 -> 134 | UNDECLARED | A5: oracle 2 computed through the new helper |
| test_smoke_need.py | 216-231 -> 223-246 | DECLARED | D11 |
| test_smoke_need.py | 294 -> 309; 337, 340, 347 -> 352, 355, 362 | CONSEQUENCE | hand-made needs must carry "bound" (D9); the new key among keys and types (D8) |
| test_reference_toy.py | 13-14; 18-21 -> 18-22; 63 -> 64 | DECLARED | D12 |
| test_reference_toy.py | 127 -> 128 | DECLARED | D12 |
| test_reference_toy.py | 142-146 -> 143-146 | DECLARED in part | D12 for what is added; two printed values gone: A3 |
| register_check.py | 12-13, 95-106, 225-228 (docstrings); 130 -> 167; 228 -> 266 | DECLARED | D13 to D15 |
| register_check.py | - -> 52-57; 52-61 -> 60-73 | DECLARED | D14, D16; reach beyond module level: A2 |
| register_check.py | 65-83 -> 77-115 | DECLARED | D16 |
| register_check.py | 87-88 -> 119-120 | CONSEQUENCE | D14: an assignment node has no `decorator_list` |
| register_check.py | 113-123 -> 148-160 | DECLARED | D13 |
| register_check.py | - -> 274-279 | DECLARED | D15 |
| test_register_check.py | 24-25; 68-69 -> 68-85; 145 to 226 -> 161 to 266 | DECLARED | D17; the two expected texts follow D13 |
| REGISTER.md | 31-45 -> 34-54; - -> 78-85; 77 -> 94-98 | DECLARED | D17 |
| REGISTER.md | 12 -> 12-15 | NEUTRAL | prose on two functions not covered; outside the sections `read_register` reads; Block 5's entry refers to it |
| POSTTRAIN.md | all | DECLARED | text; stale citations: A7 |
| test report | added | DECLARED | no executed content |

## Removed or replaced behaviour

| Old location | What it did | In the new code |
|---|---|---|
| toy_net.py:84-85 | refused pad <= 0 or not finite | `_check_net_config` -> `_check_positive`; same message |
| toy_net.py:153-154, 296-297 | refused n < 1, n_draws < 1 | `_check_int`, toy_net.py:201, 347; wording changed (A4) |
| toy_net.py:230-231 | refused batch < 1 or > n | `_check_fit_config`, toy_net.py:281; wording changed (A4) |
| toy_net.py, `fit` with epochs or patience < 1 | returned the untrained net (`train_last` None) | declared removed (D4) |
| need.py:283 | AS_BULK when e + s <= delta | declared replaced (D9) |
| test_smoke_toy_net.py:337-339 | the epochs = 0 case | declared removed (D7) |
| test_smoke_need.py:223-224 | two hand-made needs without a bound | restated (D11) |
| test_reference_toy.py:127 | bound = excess + sensitivity | declared replaced (D12) |
| test_reference_toy.py:142-146 | printed the prior node's null median and excess | LOST from the output (A3); still computed in the need's dict |
| register_check.py:61-69 `_comment_columns` | column of each comment | `_scan_tokens`, first result |
| register_check.py:72-83 `_docstring_lines` | lines dropped whole | `_docstring_cuts` (D13, D16) |

## Path inventory

Every top-level unit and method of the ten Python files was compared by syntax tree with docstrings removed. The units not named here are identical, among them `region_rows`, `calibration_gap`, `_gap`, `null_test`, `_check_config`, every method of `Simulator`, `prior_draws`, `corner_draws`, `in_corner`, `embed`, `log_q`, `_sample`, `_epoch_batches`, `_check_weights`, `read_register`, `_occurrences`, `_source_files`, `main`, the reference test's `CFG` and `node_check`, and the defaults of all four config classes.

| Unit | Old paths | New paths | Missing | Added |
|---|---|---|---|---|
| `kl_and_entropy` | shape, finite, sum, result | the same | none | negative weight, before the sum |
| `_check_matrix`, `_check_pairs` | shape, finite, rows, box | the same order | none | float32 first; name in the message |
| `ToyNet.__init__` | pad check, encoder, flow | config check, encoder, flow | none | six sizes checked |
| `draw`, `hpd` | checks, fork_rng, seed, samples | the same | none | dtype, int |
| `fit` | pairs, batch, n_sel, weights, training | the same order; loop untouched | `train_last` None can no longer be returned | epochs, patience, lr, clip, types |
| `node_need` | config, sets, gaps; n < n_min returns; null; p, e, s | the same | none | "bound", on both paths |
| `verdicts` | config, refusal, q, four branches | the same, third branch on "bound" | excess and sensitivity no longer read | a need without "bound" raises KeyError (A8) |
| `_find_symbol` | functions, classes, Class.method | the same first | none | assigned names, at module level and inside a class (A2) |
| `_symbol_span` | decorators, end | the same | none | nodes without decorators |
| `normalised` | skip docstring lines, cut comment, collapse, join | cut comment, cut docstring, collapse, prefix, join | none | depth |
| `check` | unreadable rows, fingerprints, scans, markers, retired, history | the same order | none | unscanned area, after the unreadable rows |
| `run_seed` (reference) | data, fit, KL, two nodes, five checks | the same calls in the same order | two printed values (A3) | bulk's gap printed |

## Identification codes

`python3 specs/register_check.py`: 0 problems, exit 0, on both checkouts. Old 15 codes, new 19. No code disappeared and none is retired. In both trees each code in force has exactly one marker. "Region changed" compares the normalised text of the two trees with ONE algorithm; the old and the new algorithm agree on every row that both can compute.

| Code | Old revision | New revision | Region changed | Named by the declaration |
|---|---|---|---|---|
| PT-TOY-SIG, PT-TOY-SIM, PT-TOY-POST | 01 | 01 | no | fingerprint renewed (D17) |
| PT-REGION, PT-GAP, PT-NULL | 01 | 01 | no | fingerprint renewed (D17) |
| PT-TOY-ERR | 01 | 01 | yes | rewrite recorded (D1, D17) |
| PT-TOY-ENC, PT-TOY-FLOW, PT-TOY-FIT, PT-TOY-HPD | 01 | 01 | yes | rewrites recorded (D4, D5, D17) |
| PT-NEED, PT-VERDICT | 01 | 02 | yes | yes (D10) |
| REG-FINGERPRINT | 01 | 02 | yes; its symbol list follows the new helpers | yes (D13, D16) |
| REG-CHECK | 01 | 02 | yes | yes (D15) |
| PT-TOY-CFG, PT-TOY-PRIOR, PT-TOY-NETCFG, PT-NEED-CFG | - | 01 | no: the code they cover is the same in both trees | yes (D2, D6, D10) |

The five regions changed without a raised revision are exactly the "five rewrites recorded". `read_register` of either version reads either register identically.

## Behavioural comparison

Environment: Python 3.11.18, torch 2.10, one thread, OMP_NUM_THREADS=1, each version in its own process. Comparison scripts were kept in a temporary folder.

1. **Smoke tests, each version on its own code** (`python <test file>`): exit 0 for all eight runs. Old 14, 12, 10, 8 pass; new 14, 14, 11, 8 pass (toy, toy_net, need, register). The measured values printed by the checks common to both are identical for toy, toy_net and need, except oracle 7's added text.
2. **The old tests on the new code** (the head exported, the five old test files laid over it):
   - toy: 14 of 14 pass.
   - toy_net: 11 pass, 1 error, `test_contract`, at epochs = 0 (D4, D7).
   - need: 7 pass; oracles 7 and 9 stop with KeyError 'bound' on hand-made needs (D9); oracle 10 fails on the list of keys (D8).
   - register: 5 pass; `test_known_answer` and `test_reference` hold the old unindented texts (D13); `test_repository` finds the two -01 codes cited by the old reference test (D10).
   - reference test, seed 0: 5 of 5, its oracle lines identical to the old version's.
   Every failure is caused by a declared item.
3. **Direct comparison**, 440 recorded items, bytes compared: 398 identical.
   - toy: two configs; B, all draws, signals, likelihood, evidence on two grids, posterior draws, KL and entropy, the generator's final state, zero and minus-zero weights, 11 existing refusals. All identical.
   - toy_net: initial parameters, `embed`, `log_q`, `draw`, `hpd`; seven `fit` runs (both configs at their defaults; frozen encoder; weights; hook; batch = n with other sizes; NumPy integers and floats; early stop), each with the returned dict, every parameter and both generators' states. All identical.
   - need: 40 `region_rows` cases, 150 `node_need` cases without "bound", their nulls, p and the generator's state, 9 refusals. All identical. "bound" equals g_R + s - g_B exactly.
   - The 42 that differ: 2 negative-weight cases (D1), 5 existing refusals with other wording (A4; one is the declared name theta_sel), 35 inputs newly refused or refused with another exception (D4, D5, A1).
4. **Verdicts**, 450 over families of 1, 3 and 10 nodes: q and all numbers identical. Where the old and the new criterion agree, 267 of 267 verdicts are identical, as are the 114 without p. Where they disagree, 67 went from "as the bulk" to "too few to tell" and 2 stayed "worse than the bulk". This is D9 and nothing else.
5. **Register check, old against new**, on copies of both trees with each version's own fingerprints, 20 cases each (each failure, missing file, symbol and register, a syntax error, comment and docstring edits): the same problems with the same wording, fingerprints masked. Exceptions: a statement moved by indentation (D13), an unscanned area (D15), and, on the new tree, a `Class.NAME` symbol (A2).
6. **Reference test**, `test_reference_toy.py --seeds 0 1`, both versions: exit 0; epochs, selection losses and oracles 1, 2, 3 and 5 print identical lines. Oracle 4: the same rows, gap, sensitivity, p and verdict; its bound is 0.024 and 0.030 (old e + s: 0.023 and 0.026).

## Findings

| ID | Severity | Old location | New location | What differs | Evidence | Reproducer |
|---|---|---|---|---|---|---|
| A1 | MINOR | toy_net.py:84, 153, 230 | toy_net.py:36, 42 | Bools (an int in Python) and 0-dimensional tensors are refused. Old code accepted epochs, batch, bins, transforms, n, clip, pad = True, and lr, clip, pad given as `torch.tensor(...)`. Neither "No longer accepted" nor "Parameters" names them. | old: returns; new: ValueError | `FitConfig(lr=torch.tensor(1e-3))` in `fit`; `net.draw(z, True, 1)`; `ToyNet(NetConfig(pad=torch.tensor(.02)))` |
| A2 | MINOR | register_check.py:52-61 | register_check.py:61, 69 | `_find_symbol` also resolves an assigned name inside a class (`Class.NAME`). Declared: module-level assigned names only; the spec's definition of a symbol excludes it too. Such a register row was "its symbol ... is not in ..." and is now fingerprinted. | comparison 5 | in REGISTER.md write `ToyConfig.sigma` for `ToyConfig`, run each version's check |
| A3 | MINOR | tests/test_reference_toy.py:142-146 | tests/test_reference_toy.py:143-146 | Oracle 4's line no longer prints the prior node's null median and excess. The declaration names what is added, not what is dropped. | comparison 6 | `test_reference_toy.py --seeds 0` on both |
| A4 | MINOR | toy_net.py:154, 231, 297 | toy_net.py:37, 60, 201, 347 | The wording of existing refusals changed: "n must be >= 1" -> "n must be an int >= 1" (also n_draws), "batch must be in 1 .. n" -> "batch must be an int >= 1" or "in 1 to n". Same exception type and condition. "The refusals that existed" are declared unchanged; no script in the repository was found to parse these texts. | comparison 3 | `net.draw(z, 0, 1)`; `fit` with batch = 0 and batch > n |
| A5 | NOTE | tests/test_smoke_need.py:126-127 | tests/test_smoke_need.py:134 | Oracle 2's population value comes from the new helper, as the mean of abs(a^b - a), not of a - a^2.5. The value is the same; not declared (only oracles 7 and 11 are). | same printed value | reading |
| A6 | NOTE | - | tests/test_smoke_toy.py:340-342 | Of the "two refusal cases" declared, one is a refusal and one checks that a zero weight is accepted. | reading | reading |
| A7 | NOTE | POSTTRAIN.md sec. 2 and Block 5 | POSTTRAIN.md:56, 57, 695 | The raising of the codes is not carried through: sec. 2 still cites PT-NEED-01 and PT-VERDICT-01 (and has no row for b), Block 5's oracle 5 cites REG-CHECK-01. The check does not scan this file. | grep | `grep -n "VERDICT-01\|REG-CHECK-01\|PT-NEED-" specs/POSTTRAIN.md` |
| A8 | NOTE | need.py:283 | need.py:287 | A need made by the old version (no "bound") raises KeyError in `verdicts` when its q >= alpha. It follows from D9, but the declaration does not say that stored needs must be recomputed. No stored needs were found in the repository. | comparison 2 | `need.verdicts([{"p": .6, "excess": 0., "sensitivity": .01}], need.NeedConfig())` |

## Not compared, and why

- Python 3.9, SciPy 1.10, scikit-learn 1.3, older torch and zuko: not installed here. The register check was run on Python 3.11 only, so the statement that fingerprints do not depend on the Python version was not tested.
- The numbers written in `specs/POSTTRAIN.md` sec. 4 ("two rules") and the added test report: text, not re-measured.
- The decision log is on another branch; D-364 was read as `specs/POSTTRAIN.md` states it.
- The reference test at seeds 2 and 3: not run; the declaration claims identity at seeds 0 and 1 only.

## Weaknesses of the declaration

The declaration is specific and testable, so this audit rests on firm ground. Its weak points:
- Block 2's "No longer accepted" list is shorter than the ranges it refers to: non-integer epochs and patience (2.0, or infinity as "never stop early") were accepted before and are refused now. They were counted as declared through "Parameters" (int >= 1).
- It does not say whether "the refusals that existed" includes their wording (A4); for Block 5 it does.
- It does not name the edits that other oracles of the need test required (oracles 9 and 10), nor that oracle 4's printed line loses two values.
- It does not mention `_symbol_span`, which had to change with D14.

## Settlement by the project (added by the orchestrator, 2027-01-01, D-365)

Not part of the auditor's report. Each difference was reproduced on both checkouts before it was settled.

| ID | Outcome | What was done |
|---|---|---|
| A1 | Declared | Meant: the config fields, `n` and `n_draws` take Python ints and floats. Block 2, Parameters and the change scope of amendment 4 now say that a bool or a tensor is refused. |
| A2 | Declared | Meant: a symbol may be `Class.NAME`. In Block 5's definitions and change scope; tested (oracle 4). |
| A3 | Restored | Not meant: the printed line of oracle 4 shows the null's median and the excess again (amendment 5). |
| A4 | Declared | The wording of three refusals changed with the shared checks; type and condition did not. In Block 2's change scope of amendment 4. |
| A5 | Declared | Same value through a helper. In Block 3's change scope of amendment 4. |
| A6 | Declared | The change scope of Block 1 now says one refusal case and one acceptance case. |
| A7 | Corrected | `specs/POSTTRAIN.md` v9: sec. 2 and Block 5's oracle 5 name the revisions in force; sec. 2 has b. |
| A8 | Declared | `verdicts` takes the records `node_need` returns in this revision; a record without "bound" is not accepted. In Block 3's change scope of amendment 4. |

No behaviour was lost. Amendment 5 (the fixes above, and the second tester's findings) is audited on its own.
