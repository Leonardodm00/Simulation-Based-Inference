# Change audit report -- 2026-12-28

Base: b4584cf02f5b2fb239306df52d47e4c0d46c6c53   Head: 68fdf463b46155da4311c06d177ef55776eb630c   (P: sci/pipeline)
Base: ebf3af60072074656eb8200c7b1c6ad0fcb5288b   Head: b541e4a60a031449ff59b63b8af8282627e07a2e   (T: sci/tool)
Base: 41e0d9c44d126f2bae99300cc9b2300164b64209   Head: 6c88f7e5cf90237c1a818dd1e13d2ce98b937133   (C: sci/coarse)

Declared change: `specs/SPEC.md` at the three new commits, Block 7, amendment (k)
(2026-12-28) with its "Change scope", and the note dated 2026-12-28 in the
`search.space_overrides` row of sec. 3.1. The amendment's text is the same, byte
for byte, on the three branches. Decision cited: D-331, in
docs/project/SBI_decisions_and_ideas_log.md (branch main).

In this report E is the embedding size, the anchor is
`search.shape_anchors.embedding_dim`, and P, T, C are the three branches.

## Verdict

ONLY THE DECLARED CHANGE

On the three branches every hunk is a declared item or a direct consequence of
one, and nothing the old code did is lost. In the search space only the default
range of E moved: 360 default spaces are otherwise equal, the spaces and the
costliest configurations of every committed project file are equal, and with the
declared switch (`space_overrides` {"embedding_size": [8, 16]}) the new code
writes the old code's proposals byte for byte, trial ids included. In the model
builder (T), 7,807 random states give the same values old and new, except where
the declaration says they differ. No finding is above NOTE. The seven notes are
effects or gaps the declaration does not spell out. Two of them may need a
decision: N1 (with the page's opening anchor and flow widths, no range of E it
allows raises the two changed advices any more) and N2 (no code writes the
[16, 128] that a new project file is declared to write).

## The declaration, as read

Listed from the declaration before any diff was opened. It is specific and has an
explicit "must not change" part, so the audit against it is a strong one; its gaps
are listed in the last section.

Changes:

- D1. The default of `JointSpaceSpec.embedding_size`, (8, 16) -> (8, 128), and
  what follows in a search whose configuration does not set the axis: (a) the
  space the optimiser proposes from, and the random draw; (b) the range
  `provenance_report` prints; (c) the ends `boundary_axes` compares with;
  (d) E = 128 in the budget gate's costliest configuration.
- D2. The axis's text in `RANGE_PROVENANCE` and one sentence of the module's
  docstring.
- D3. T, the model builder's frame: (a) its copy of the default; (b) its copy of
  the text; (c) the advice "Embedding above its anchor" is given when E's upper
  end is above the anchor AND (above the default's upper end OR the anchor is
  below 64); (d) the advice "Conditioners narrower than their input" is given
  when the hidden features start below d_theta + E's upper end AND (below the
  default's lower end OR E's upper end is above the default's).
- D4. The two sentences of `explain.json` that state the default (two copies on
  T and C; on T also the five built pages).
- D5. Tests: J43; `frame_check.js` (no advice at the defaults, each advice when
  its condition holds).
- D6. Two dated notes in `P1_ENCODER_AXES.md`.
- D7. `SPEC.md`: the amendment and the note in sec. 3.1.
- D8. "A new project file writes [16, 128]": a rule, with no code named.

Must not change:

- U1. Default range, prior, order and pins of every other axis, in every campaign
  and for every shape.
- U2. The shape rules (`hidden_features` follows max(p, anchor)).
- U3. Space, costliest configurations and identity of every committed project
  file.
- U4. The frame's presets.
- U5. Trial ids.
- U6. The runner and its `--embedding-size` default (10).
- U7. The DSN's own search, (8, 16).
- U8. Every other advice, refusal and text of the frame.
- U9. `space_overrides` {"embedding_size": [8, 16]} gives the old space exactly.
- U10. The older copy of the frame on C stays.
- U11. A ledger written under the old default still replays.

## Files

`git diff --stat -M` gives 4 files on P, 14 on T, 6 on C: exactly the expected
lists. No file is added, deleted or renamed, no mode changed, no CR and no new
non-ASCII byte. The branch checkouts were clean and at the stated commits.

| branch | file | status | expected | covered by |
|---|---|---|---|---|
| P, T, C | specs/SPEC.md | changed | yes | D7 |
| P, T, C | hpc/joint/stage4/joint_space.py | changed | yes | D1, D2 |
| P, T, C | hpc/joint/stage4/smoke_test_joint_space.py | changed | yes | D5 |
| P, T, C | hpc/joint/docs/P1_ENCODER_AXES.md | changed | yes | D6 |
| T | docs/tool/prototype/builder/space.js | changed | yes | D3a, D3b |
| T | docs/tool/prototype/builder/frame_space.js | changed | yes | D3c, D3d |
| T | docs/tool/prototype/builder/frame_check.js | changed | yes | D5 |
| T, C | docs/tool/prototype/frames/texts/explain.json | changed | yes | D4 |
| T, C | sbitool/web/shared/explain.json | changed | yes | D4 |
| T | sbitool/web/pages/{processing,dynamics,diagnostics,posteriors,embeddings}.dc.html | changed (5 files) | yes | D4 |

The added and removed lines of the three `hpc/` files are identical on P, T and
C. The merge on T changes nothing outside this list.

## Hunks

Line numbers are old -> new. "(after n)" is a pure insertion after old line n.

| branch | file | lines | class | declared item, or the reason |
|---|---|---|---|---|
| P, T, C | joint_space.py | 50 -> 50-52 | DECLARED | D2, the docstring sentence (also what `--help` prints) |
| P, T, C | joint_space.py | 127 -> 129-130 | DECLARED | D2, the axis's text |
| P, T, C | joint_space.py | 224 -> 227 | DECLARED | D1, the one executable change; its trailing comment is neutral |
| P, T | smoke_test_joint_space.py | (after 41) -> 42-43 | NEUTRAL | docstring line for J43 |
| P, T | smoke_test_joint_space.py | (after 1117) -> 1120-1165 | DECLARED | D5, J43 |
| P, T | smoke_test_joint_space.py | (after 1134) -> 1183 | CONSEQUENCE | of D5: J43 entered in the table of tests, 16 -> 17 tests |
| C | smoke_test_joint_space.py | (after 35) -> 36-37 | NEUTRAL | docstring line for J43 |
| C | smoke_test_joint_space.py | (after 668) -> 671-716 | DECLARED | D5, J43 (same text as on P) |
| C | smoke_test_joint_space.py | (after 678) -> 727 | CONSEQUENCE | of D5: J43 entered in the table of tests, 9 -> 10 tests |
| P, T, C | P1_ENCODER_AXES.md | (after 17) -> 18 | NEUTRAL | a document; the changelog row that goes with D6 |
| P, T, C | P1_ENCODER_AXES.md | 517 -> 518-520; 545 -> 548-549 | DECLARED | D6, the two dated notes |
| P | SPEC.md | 704 -> 704; (after 3321) -> 3322-3390 | DECLARED | D7 |
| T | SPEC.md | 1992 -> 1992; (after 4609) -> 4610-4678 | DECLARED | D7 |
| C | SPEC.md | 1991 -> 1991; (after 4607) -> 4608-4676 | DECLARED | D7; the row lacks the note of 2026-11-29 (D-216) that P and T have: so it did before |
| T | builder/space.js | 44 -> 44-45 | DECLARED | D3b; the text of `block_family` on the same old line is kept unchanged |
| T | builder/space.js | 104 -> 105 | DECLARED | D3a; the other ranges on the line are unchanged |
| T | builder/frame_space.js | 757-758 -> 757-761 | DECLARED | D3c, D3d; two comment lines are neutral |
| T | builder/frame_check.js | 277 -> 277-281 | DECLARED | D5; the old assertion on "Embedding above its anchor" (E up to 100, anchor 64) is replaced by its opposite and by the case anchor 32 |
| T, C | frames/texts/explain.json | 72 -> 72; 76 -> 76 | DECLARED | D4; see N5 on what "two sentences" covers |
| T, C | sbitool/web/shared/explain.json | 72 -> 72; 76 -> 76 | DECLARED | D4, the same bytes as the file above |
| T | pages/processing.dc.html 556, dynamics 560, diagnostics 563, posteriors 577, embeddings 553 | one line each | CONSEQUENCE | of D4: the inlined texts; only the same two entries differ (+27 characters each); `build_pages.py --check` says "as built" for old and new |

No hunk is UNDECLARED.

## Removed or replaced behaviour

| branch | old location | what it did | in the new code |
|---|---|---|---|
| P, T, C | joint_space.py:224 | default range of E, 8 to 16 | replaced at :227 by 8 to 128 (D1) |
| P, T, C | joint_space.py:127 | the axis's provenance text | replaced at :129-130 (D2) |
| T | builder/space.js:44 | provenance texts of `block_family` and `embedding_size` | still done at :44 (`block_family`, unchanged) and :45 (E, D3b) |
| T | builder/space.js:104 | default ranges, E 8 to 16 | replaced at :105, E only (D3a) |
| T | builder/frame_space.js:757 | "Conditioners narrower than their input" whenever hidden features start below d_theta + E's upper end | :760, the same row (same id, axis and numbers) under the added condition of D3d |
| T | builder/frame_space.js:758 | "Embedding above its anchor" whenever E's upper end is above the anchor | :761, the same row under the added condition of D3c |
| T | builder/frame_check.js:277 | asserted that E up to 100 with the anchor at 64 gives "Embedding above its anchor" | declared removed (D3c, D5): :277 asserts that no advice is given there, :278-281 test the advice and its fix with the anchor at 32 |
| T, C | explain.json:72, :76 (both copies) | the old default, in words | replaced (D4) |

Nothing is LOST.

## Path inventory

| branch | unit | old paths | new paths | missing / added |
|---|---|---|---|---|
| P, T, C | `default_joint_space`, `apply_overrides` | default; override [lo, hi]; [v, v] pins; recorded in `anchored_to` | the same | none |
| P, T, C | `space_dimensions` | E as Integer, uniform, position 4 of the order | the same, high end 128 by default | none |
| P, T | `override_problems` (not on C) | reads lower ends and levels only | the same; no problem on any default space, old or new | none |
| P, T, C | `canonicalise_config`, `config_from_point`, `point_from_config`, `config_key` | do not read E's range | the same results on 240 configurations | none |
| P, T, C | `boundary_axes` | reads both ends | on the default space E = 16 is no longer an end, 128 is, 8 still is (D1c) | none |
| P, T, C | tuner `propose` | random points in axis order, then the GP | the same; with one seed only E's values differ, so the random numbers are drawn in the same order | none |
| P, T, C | tuner `costliest` | E at the upper end | 16 -> 128 by default (D1d); unchanged with an override | none |
| P, T, C | trial id | hash of the configuration, split, contract, seeds | the same file; the same ids for the same configurations | none |
| T | `space.js` `defaults`, `PROV` | ranges and texts of 24 axes | the same but for E | none |
| T | `frame_space.js` `_advice` | nine advices, in one order | the same nine in the same order; seven rules untouched, two under an added condition | none missing; two conditions tightened (D3c, D3d) |
| T | the frame's other readers of E's default | the thin bar and its description, the mark "differs", the reset and its count, "Search this" switched on, the second fix of "Searched with no width", the advice "A range outside the code's own", the block that leaves out a range equal to the default | the same code; each now reads 8 to 128 | none (consequences of D3a) |
| T | `_presets` | three presets, E [16, 64] | the same state and the same block; the advices they show change, see N1 | none |
| T | `frame_check.js`, block V7.4 | nine advices made to happen | nine advices made to happen | see the hunk above |
| T | viewer/gen3.py (front page), inlines `space.js` | the row "Embedding size E" of the code's default ranges | the same row, 8 - 128 | none; reader not named in the declaration, N3 |
| T | sbitool/builder.py `space` | ranges, texts, digest of joint_space.py | the same keys, E's range and text, new digest | none; reader not named, N3 |

## Identification codes

The repository keeps no register: `specs/REGISTER.md` exists at none of the six
commits (P, T, C), so there are no codes to list and no check of codes to run.

## Behavioural comparison

Run on this machine with Python 3.11 of the given venv and node 22, on scratch
copies exported from the six commits, or read-only in the checkouts. The
comparison scripts were written for this audit and are not committed; each row
says what is needed to rebuild them.

| branch | command | compared | result |
|---|---|---|---|
| P (T has the same files) | script over `default_joint_space`, `space_dimensions`, `resolved_pins`, `override_problems`, `costliest_config`, `provenance_report`, old and new | 12 shapes x 5 values of n_train x 6 campaigns = 360 default spaces; 24 with overrides on other axes | equal in all but E (U1, U2) |
| P (T has the same files) | the same, with {"embedding_size": [8, 16]} | 360 spaces, old and new; and old default against new with the override | equal; the report's text of the axis and the record of the override are the only differences (U9) |
| P (T has the same files) | the same, on giulia, linddup, synth x 6 campaigns | 18 project spaces with their costliest configurations | equal but for the report's text of the axis (U3) |
| C | the three rows above on the C checkouts | 360 + 24 + 360, and 30 spaces of five project files (also linddupn, dup15div35_base) | the same results |
| P | `npe_tune_joint.py propose --n-points 12 --n-initial-points 50 --gp-seed 1`, S-A1, S-A2-only, S-A5 | the pending files | override [8, 16] and project override: byte-identical old and new; old default = new with [8, 16], byte-identical; default space: only E differs in each of the 36 trials |
| P | `npe_tune_joint.py costliest`, the same three campaigns | the files per batch size | default: E 16 -> 128 and nothing else; with either override: equal |
| P | a ledger of 14 scored trials written under the old default, then `propose` (GP round), `status`, `finalists` | output of old code, new code, new code with [8, 16] | the new code accepts the old ledger (U11); with [8, 16] or the project override all three outputs are identical to the old code's; under the new default `status` no longer names E = 16 as a boundary |
| P | `npe_tune_joint.py argv` on one configuration | the command line | identical (701 bytes) |
| P | old `smoke_test_joint_space.py` on the new code | all tests | 16 of 16 pass, every line as on the old code; the new file: 17 of 17; J43 on the old code fails, as it should |
| C | the same | all tests | 9 of 9 pass, every line as on the old code; the new file: 10 of 10; J43 on the old code fails |
| P | `smoke_test_joint_tune.py`, old and new | all tests | 8 pass, J36 fails on both (no conda here, known) |
| P | `test_smoke_block62.py`; `test_smoke_inputs_check.py test_search_space test_search_space_real`; `smoke_test_bench_provider.py`, old and new | results | equal: 7 of 8 (1 skip), 2 of 2, 19 of 19 |
| P | `inventory_joint_knobs.py --out-json`, old and new | 611 rows: command-line defaults, signatures, dataclass fields, constants, job variables | two values differ: `JointSpaceSpec.embedding_size` and `RANGE_PROVENANCE` |
| P, T, C | blob ids of run_joint_arms.py, npe_tune_joint.py, npe_tune_search.py, npe_tune_ledger.py, hpc/dsn/config.py, condition_space.py, hpc/pipeline/config.py and the project files | old against new | unchanged (U5, U6, U7): `--embedding-size` default 10, `embedding_size_range` (8, 16); C's docs/tool/prototype/builder/ is unchanged too (U10) |
| T | tours_src, gen_builder, space_check, frame_check, engine_check, space_frame_oracle, look_check, each version with P of its age | each version's own checks | old 4285, 423, 2691, 311, 20; new 4291, 423, 2691, 314, 20: all pass; the generated tours are identical |
| T | old `frame_check.js` on the new frame | 4288 checks | one fails: "the advice adv-e-anchor appears when its condition holds", the declared one |
| T | both built frames in node, the same explicit state in each, every value of `renderVals()` compared (functions left out) | 7,807 random states (three seeds): shapes, anchors, ranges, held values, campaigns, budgets, layers, explanations, drawn instances | 61,712 other problem and advice rows equal, but for the code's range where E's own rows quote it; the two advices follow the declared conditions in every state (predicted from the declaration's words); the rest differs only in E's own row, counts of rows and advices, the block when E equals a default, and the two texts of D4 (U8) |
| T | the opening state in four layers, the three presets, 568 explanations, 64 tour steps | old against new | the opening range of E, the largest model's counts (flow 7.50 M -> 8.19 M), the texts of E; presets: same state and block (U4) |
| T | new `space.js` with the old advice rules | the advices at the opening state | exactly the two named ones, as the declaration says; no third |
| T | `gen3.py`, `main_check.js` (front page), old and new; 384 states compared | every value | 868,418 of 868,418 checks pass on both; only E's range row and the two texts of D4 differ |
| T | `test_smoke_tool_builder.py`, all but t95e, old and new; `builder.space` on 6 shapes; 20 verdicts of `validate_search` | results | 9 of 9 on both; `space` differs in E's range, its text and the digest of joint_space.py; verdicts equal |
| T | `python sbitool/web/pages/src/build_pages.py --check`; `explain_check.js`; `test_smoke_tool_web.py test_t51a_files` | old and new | as built; 5540 of 5540; pass, on both |
| C | `explain_check.js`; `test_smoke_tool_web.py test_t51a_files` | old and new | 5540 of 5540 on both; t51a fails on both for `names.json`: not of this change |

## Findings

All seven are notes: effects of the declared change, or gaps in its description.
None is an undeclared difference in behaviour.

| ID | severity | branch | old location | new location | what differs | evidence | reproducer |
|---|---|---|---|---|---|---|---|
| N1 | NOTE | T | builder/frame_space.js:757-758 | builder/frame_space.js:757-761 | With the anchor at 64 or more and hidden features from 64 or more, no range of E the page allows raises the two changed advices any more. E's slider ends at 128, the new default's own upper end, so "above the default's upper end" cannot be reached by a control. At the opening shape the old page gave "Conditioners narrower than their input" once E's upper end reached 42 and "Embedding above its anchor" once it reached 65; the new page gives neither. The three project presets had two advices each and now have none. The conditions are declared; this effect is not stated. | space.js:14 ([2, 128, 1]); typing 500 gives 128. The page's unchanged author text (explain.json:81) still says to raise the anchor in this case, and frames/shared/CONTRACT.md:1115 asks for an advice on "a flow smaller than the embedding it conditions on", which the opening state now is (64 against up to 128). No test covers the unreachable half of either condition. | the old frame_check.js on the new frame: one failure, adv-e-anchor with E up to 100 |
| N2 | NOTE | T | - | sbitool/builder.py `write_pipeline`; frame_check.js:207 | "A new project file writes [16, 128]" is done by no code. A search left at the builder's opening state is written with no override, so its range is [8, 128] (before: [8, 16]). | run: `save_search` and `write_pipeline` with the opening block on giulia.json write `space_overrides` {} | frame_check.js:207 (V7.1) asserts that the opening block has no override |
| N3 | NOTE | T | viewer/gen3.py:1840, :2622; sbitool/builder.py:341 | the same lines | Two more readers of the default follow it and are not named: the front page inlines `space.js` (its row "Embedding size E" goes from 8 - 16 to 8 - 128) and the app's `builder.space` returns the new range and text. Both are right consequences. | 384 states of the front page; `space` on 6 shapes | git grep -n 'space.js' b541e4a -- docs/tool/prototype/viewer |
| N4 | NOTE | C | docs/tool/prototype/builder/ | unchanged | The older copy of the frame stays, as declared, but its own check now fails against P, it has a reader (the front page's generator, viewer/gen3.py:1874), and a frame generated there shows 8 - 16 beside the new text "8 to 128". At commit 6c88f7e; edits to these files that are not committed appeared in the checkout at 17:54, after this audit's runs, and are not covered. | `space_check.js`: 423 of 423 against old P, 417 of 423 against new P | in C's docs/tool/prototype/builder: python3 -I space_check.py <P checkout>; node space_check.js |
| N5 | NOTE | T, C | explain.json:76 | explain.json:76 | The "two sentences" of D4 are two entries. In the second, one more sentence is reworded: "an override may widen it" -> "an override replaces it". It does not state the default; it says what the amendment's Statement says, and no script reads it. | the entries compared sentence by sentence; 1565 texts, 2 differ | git diff 41e0d9c 6c88f7e -- docs/tool/prototype/frames/texts/explain.json |
| N6 | NOTE | P, T, C | - | npe_tune_joint.py `propose` | The declaration covers an old ledger under the new code. The other direction fails: a search started on the new default cannot be continued by a checkout that still has the old one. | old code on a ledger with E above 16: "ValueError: Not all points are within the bounds of the space." | propose 12 trials with the new code on the default space, score them, propose again with the old code |
| N7 | NOTE | P, T, C | hpc/joint/docs/P0_PARAMETERS_OVERVIEW.md:272, hpc/joint/docs/00_INDEX.md:613 and :849, hpc/joint/docs/tools/inventory.json:4582, hpc/joint/JOINT_DSN_NPE_PLAN_v0_6.md:67, hpc/pipeline/projects/giulia/giulia.json:98 (a note) | unchanged | These still give [8, 16] as the space's default. The documents' own checks for a moved default (`--check-index`, `--check-doc`) already failed on the old commit, at an earlier line, so they do not report this one. | both checks run on old and new: the same output, failing at the first line (row count) and at `depth_exponent` | grep -n -e "8, 16" -e "8[.][.]16" on the files named |

## Not compared, and why

- P, T, C: the cluster and conda (J36), a GPU, and training runs. The runner and
  everything it imports are the same files old and new, so a training run at a
  given E is not affected; the run at E = 128 belongs to the tester.
- P, T, C: the long pipeline suites (blocks 7, 7b, 7c, 8, the synthetic project)
  were not run, to keep the shared machine free. Read instead: every
  configuration in them that reaches the tuner sets E itself, to [8, 8] or
  [16, 64]. On C, test_smoke_wt_retrain.py:106 builds the default space and uses
  only its lower ends.
- P: the GP round was compared on two campaigns, with a made-up score.
- T: the frames were run in node, not looked at. The drawing engine took E = 8,
  16, 64, 100 and 128 without error.
- T: t95e of the app's builder test was not run (it trains two real bundles); it
  reads only the shape from `builder.space`, not the ranges.
- T: the frames published on the design canvas are not in the repository.
- C: at 17:54, after this audit's runs, edits that are not committed appeared in
  the checkout (docs/tool/prototype/builder/: space.js, frame_space.js,
  frame_check.js). They are not this audit's, not in commit 6c88f7e and not
  covered here. Their lines are those of T's change. They go against the declared
  "stays" (U10): if they are committed, the amendment's text has to change with
  them, and N4 no longer holds as written.

## Weaknesses of the declaration

- The change of the two advices (D3c, D3d) is declared in `SPEC.md` only. D-331,
  the user's decision, names `space.js` and the sentences of `explain.json`, not
  the advices.
- D8 states a rule for new project files and names no code; the code that writes
  such a file does otherwise (N2).
- D1 lists what follows "in a search whose configuration does not set the axis".
  The front page and `builder.space` on T are not searches and are not listed
  (N3).
- D3 gives the new conditions but not their effect on the presets, nor that one
  half of each condition cannot be reached on the page (N1).
- "The two sentences of `explain.json`" are two entries of two and three
  sentences (N5).
- For the older copy on C the declaration names the pipeline and the app as
  non-readers, not the front page's generator (N4).

## Second round

2026-12-28, 18:10. Only the commits made after the first round; the sections above
are as they were.

Base: 68fdf463b46155da4311c06d177ef55776eb630c   Head: 77f144cddfc841ced25bbf725f36b8c5dd01cce9   (P: sci/pipeline)
Base: b541e4a60a031449ff59b63b8af8282627e07a2e   Head: a7049389500fdae699762ee17e1bab7b9d8baa57   (T: sci/tool)
Base: 6c88f7e5cf90237c1a818dd1e13d2ce98b937133   Head: 9670a335b9d1599a22c2df7e2be822dd73e9e067   (C: sci/coarse)

Declaration: amendment (k) as rewritten at these commits, the same text on the
three branches. It no longer says that the older copy of the frame on C stays: the
frame changes on T and on C.

### Verdict of the second round

ONLY THE DECLARED CHANGE. The files are the expected ones. On P and T no executed
line changed, and what code reads from the changed documents is the same as before.
On C the three builder files carry T's edit of the first round, line for line, and
nothing else. The amendment is true of the code at the three commits, but for four
wordings (N8 to N11, all NOTE).

### What was compared

| branch | compared | result |
|---|---|---|
| P, T | the exported trees, file by file | they differ in SPEC.md, P0_PARAMETERS_OVERVIEW.md, JOINT_DSN_NPE_PLAN_v0_6.md and this report, nothing else |
| P, T, C | the code that reads these documents: specs/roadmap/roadmap.py (SPEC.md); p0_tables.py, check_notation.py, smoke_test_notation.py (P0) | roadmap.py finds the same blocks, modules, status words and links, and its `status` gives every stage the same state and reason on scratch clones; the three document checks print the same (43 of 43 pass; `--check-doc` fails as on the old commits) |
| C | added and removed lines of space.js, frame_space.js, frame_check.js | identical to T's (ebf3af6 to b541e4a) |
| C | the builder's checks, 41e0d9c with pipeline_base and 9670a33 with pipeline | 4285, 423, 2691, 311 and 4291, 423, 2691, 314: all pass; the tours are identical; the old frame_check.js on the new frame fails once, on the declared change (E up to 100, anchor 64) |
| C | 3,595 random states in both frames, every value of `renderVals()` | the two advices follow the declared conditions in every state; 27,944 other problem and advice rows equal, but for the code's range where E's own rows quote it |
| C | front page (viewer/gen3.py), 384 states, and its own check | 562,069 of 562,069 checks pass on both; only the row of E and its two texts differ |

What C's frame does differently from 41e0d9c: it opens with E from 8 to 128 (before
8 to 16), so the largest flow it shows has 8.19 M parameters (before 7.50 M); the
thin bar, the reset, the mark "differs" and the block it writes follow that default;
the two advices are given under the declared conditions only; the three presets keep
their state and block and lose the two advices each had; the explanation of E has the
two new texts (from the first round's commit). 64 tour steps, 568 explanations and
four layers were compared: nothing else changed.

### The amendment, statement by statement

| branch | statement | true? | evidence |
|---|---|---|---|
| P, T, C | Modules, and which branch has the frame, the texts and the pages | yes | the diffs of both rounds |
| P, T, C | Statement: default 8 to 128, uniform; before 8 to 16, the DSN's own range; an override replaces it | yes | the files are those run in the first round; run again on T and C |
| P, T, C | a project file written by hand writes [16, 128] | a rule, nothing to run | sec. 3.1 says it differently, N8 |
| T, C | the builder leaves out a range equal to the default; the opening state runs on [8, 128] | yes for the frame | N9 |
| P, T, C | Changes (1), (2) | yes | joint_space.py and the tuner unchanged since the first round |
| T, C | Changes (3): the copy and its text; the two conditions; both advices at the opening state without them | yes | the text is the string of `RANGE_PROVENANCE`; the states above and the first round's; new space.js with the old rules opens with exactly these two, on T and on C |
| T, C | the slider ends at 128; on the page only an anchor below 64 raises the first and only hidden features from below the default's lower end the second; the presets had two advices each, now none | yes | space.js:14; it follows from the conditions for E up to 128; presets run on both |
| T, C | Changes (4); (5) the front page's row | yes | gen3.py run on both branches |
| T | Changes (5) the app's `builder.space` | yes | first round; no such file on P and C, N10 |
| P, T, C | Must not change; the inert setting; the anchor 64 in the project files; no committed project on the default | yes | first round, unchanged files; for C's frame the rows above |
| P, T, C | an old ledger replays, the reverse does not hold | yes | run in the first round on P; the same tuner files on T and C |
| P, T, C | Test oracles | yes where the test exists | N10; the training run at E = 128 was not repeated |
| P, T, C | Audit: what settled N1 to N7 | yes but for one place | N11 |

### Findings of the second round

| ID | severity | branch | old location | new location | what differs | evidence | reproducer |
|---|---|---|---|---|---|---|---|
| N8 | NOTE | P, T, C | SPEC.md sec. 3.1, `search.space_overrides` | the same row, unchanged (P 704, T 1992, C 1991) | The row still says "a new project file writes [16, 128]". The amendment now says this of files written by hand only, and that the builder's opening state runs on [8, 128]. N2 is settled in the amendment, not in the row. | both texts at the new commits | grep -n "a new project file writes" specs/SPEC.md |
| N9 | NOTE | T, C | - | amendment (k), Statement | "The app's builder leaves out a range equal to the default" is true of the model builder's frame (frame_space.js:163 on T, :161 on C), not of the app's `sbitool/builder.py`, which writes the block as it is given. The app has no builder page yet. | run on T: a block with [8, 128] is written with [8, 128]; the frame's opening block has no override | `save_search`, then `write_pipeline`, with `space_overrides` {"embedding_size": [8, 128]} |
| N10 | NOTE | P, C | amendment (k), "On `sci/tool`: ..." | amendment (k), Changes (3), (5) and Test oracles | These parts no longer name the branch. `builder.space`, T95d and `build_pages.py --check` exist on T only; the frame and gen3.py on T and C only. The Modules part still names the branches. | the files are absent on the other branches | ls sbitool/builder.py sbitool/web/pages/src/build_pages.py on C |
| N11 | NOTE | P, T, C | - | amendment (k), Audit | "N7 by the notes in P0 and the plan", with the rows of 00_INDEX.md and inventory.json left, does not account for the sixth place N7 named: the note in giulia.json:98 still reads "[8, 16] -> [16, 64]". | the file is unchanged | grep -o "embedding_size \[8, 16\] -> \[16, 64\]" hpc/pipeline/projects/giulia/giulia.json |

Not compared in this round: the suites of `hpc/` (no code of `hpc/` changed), the
cluster, a GPU, and the frames by eye. D-331 in the decision log (main, d6decba) is
as it was in the first round: it names the frame's copy on T only, not the advices or
the frame on C, so these two rest on the amendment alone.
