# Change audit report -- 2026-12-28

Base: d33b3f00ca8e47d09082206edbad1ff466972a73   Head: f08515a8ce692a8bee5f0e27a0b2e015b46cc4f2   (P: sci/pipeline)
Base: c370ed5cc5f4afb4059a36e6f78b9eee145f619e   Head: c2436c2c8473c4ef4335847a9db3f65449951b63   (T: sci/tool)
Base: 7c1b35edceb0614bb455f2edc80c7d5ac83f4a38   Head: 1d93ef4a9aec3a5a5e6ef5f0d2625605e6acb9ed   (C: sci/coarse)

Declared change: `specs/SPEC.md` at the three new commits, Block 7, amendment (l)
(2026-12-28) with its "Change scope", and the dated mark in amendment (k)'s "Must
not change". Both amendments are the same, byte for byte, on the three branches.
Decision cited: D-332, in docs/project/SBI_decisions_and_ideas_log.md (branch main,
2ea8560); it agrees with the amendment.

In this report E is the embedding size, the anchor is
`search.shape_anchors.embedding_dim`, "the Giulia file" is
hpc/pipeline/projects/giulia/giulia.json, and P, T, C are the three branches.

## Verdict

ONLY THE DECLARED CHANGE

On the three branches every changed line is a declared item or follows from one, and
nothing the old code did is lost. One configured value moved: the upper end of E's
search range in the Giulia file, from 64 to 128. Undoing the five declared edits of
that file gives the old file back byte for byte. With the old range given explicitly,
the new code writes the old code's files byte for byte, and the model builder's frame
gives the old values in every state compared, except two notes that no page shows. No
other project file, preset value or default moved. The restart behaves as the
amendment and the README say. No finding is above NOTE: six statements were left
behind or are not exact, and none changes what a run does. N1 is worth settling
before the next Giulia run: the file's own note on the budget gate still says that
the gate trains at embedding 64, and it will train at 128.

## The declaration, as read

Listed before any diff was opened. It is specific and has a "must not change" part.

Changes:

- D1. `search.space_overrides.embedding_size` of the Giulia file, [16, 64] ->
  [16, 128], and with it the search's space, the costliest configuration (E 128
  instead of 64), the identity's `space_overrides` and the file's digest.
- D2. The file's notes `_comment` and `_space_overrides`, one remark in
  `_shape_anchors`.
- D3. T, C: the range and the note of the frame's preset `giulia`; LindDUP's note
  states its own ranges.
- D4. T, C: the "typical" of `embedding_size` and of `shape_anchor_embedding_dim` in
  both copies of `explain.json`, the line of `SOURCES.md`; on T the five built pages.
- D5. The expected values of `test_smoke_block7.py` (c) and, on P and T,
  `test_smoke_block62.py` `test_downstream`.
- D6. A dated note in `hpc/pipeline/README.md`.
- D7. `SPEC.md`: the amendment, and the mark in amendment (k).

Must not change: U1 every other value of the Giulia file; U2 the files of LindDUP,
the synthetic project, linddupn and DUP15 DIV 35, byte for byte; U3 the presets
`linddup` and `synth`; U4 the code's defaults; U5 every module of `hpc/` that is not a
test.

Stated: S1 the next run needs `--retry sim_bank --retry search
--accept-config-change`; `--retry search` clears the old identity; with
`--accept-config-change` alone the search stage refuses.

## Files

5 files on P, 14 on T, 8 on C: exactly the expected lists. Nothing added, deleted or
renamed, no mode changed, no CR. The only new non-ASCII characters are dashes and
apostrophes in the frame's notes, as in the lines they replace. The changed lines of
every file that two branches share are the same on both. The six checkouts were clean
at the stated commits, before and after this audit (this report apart).

| branch | file | covered by |
|---|---|---|
| P, T, C | projects/giulia/giulia.json | D1, D2 |
| P, T, C | tests/test_smoke_block7.py; README.md; specs/SPEC.md | D5; D6; D7 |
| P, T | tests/test_smoke_block62.py (does not exist on C, as stated) | D5 |
| T, C | builder/frame_space.js | D3 |
| T, C | frames/texts/explain.json, frames/texts/SOURCES.md, sbitool/web/shared/explain.json | D4 |
| T | sbitool/web/pages/{processing,dynamics,diagnostics,posteriors,embeddings}.dc.html | D4 |

## Hunks

Line numbers are those of the new files.

| branch | file | lines | class | item, or the reason |
|---|---|---|---|---|
| P, T, C | giulia.json | 99 | DECLARED | D1, the only executable change |
| P, T, C | giulia.json | 2, 95, 98 | DECLARED | D2; `load_config` strips these keys |
| P, T, C | test_smoke_block7.py | 269 (a comment), 282 | DECLARED | D5 |
| P, T | test_smoke_block62.py | 307 | DECLARED | D5 |
| P, T | README.md | 651-658 | DECLARED | D6 |
| C | README.md | 685-692 | DECLARED | D6 |
| P | SPEC.md | 3378-3379; 3415-3456 | DECLARED | D7 |
| T | SPEC.md | 4666-4667; 4703-4744 | DECLARED | D7 |
| C | SPEC.md | 4664-4665; 4701-4742 | DECLARED | D7 |
| T, C | frame_space.js | 8, 19, 20 | DECLARED | D3, the preset `giulia` |
| T, C | frame_space.js | 23 | DECLARED | D3, LindDUP's note |
| T, C | explain.json, both copies | 72, 585 | DECLARED | D4; 2 of 1565 texts differ, the copies are equal |
| T, C | SOURCES.md | 17 | DECLARED | D4 |
| T | processing 556, dynamics 560, diagnostics 563, posteriors 577, embeddings 553 | one line each | DECLARED | D4, generated files: only the two inlined texts differ |

No hunk is UNDECLARED.

## Removed or replaced behaviour

| branch | old location | what it did | now |
|---|---|---|---|
| P, T, C | giulia.json:99 | E searched from 16 to 64 | declared as replaced, 16 to 128 (D1); an override [16, 64] still gives the old search |
| P, T, C | giulia.json:98 | gave the reasons for 16 and 64 | the reason for 16 is still there; the one for 128 is new (D2) |
| P, T, C | test_smoke_block7.py:282 | expected E 64 in the costliest configuration | expects 128, the other ten values as before (D5) |
| P, T | test_smoke_block62.py:307 | expected [16,64] on the command line | expects [16,128], still character by character (D5) |
| T, C | frame_space.js:18 | `giulia` shared one override object with the other two presets | has its own copy; the shared object is unchanged (D3) |
| T, C | frame_space.js:22 | LindDUP's note: "the same narrowed depth, embedding and pooling" | the ranges are spelled out (D3) |
| T, C | explain.json:72, :585 | named one range | name both (D4) |

Nothing is LOST.

## Path inventory

What reads the value, and what it did with it before and does now.

| branch | reader | before | now |
|---|---|---|---|
| P, T, C | `config.load_config` | accepted; digest 4217e718316534ab | accepted; digest 24c80f591134629c |
| P, T, C | `common.tuner_common_args`, on every tuner call | `"embedding_size":[16,64]` | `"embedding_size":[16,128]`, the rest of the argument the same |
| P, T, C | `default_joint_space`, `space_dimensions` | S-A1: 13 free axes, E integer, uniform, 16 to 64 | the same but E to 128, there and in the other five campaigns |
| P, T, C | tuner `costliest` | E 64 at batch 256, 512, 1024 | E 128, nothing else |
| P, T, C | tuner `propose` | sizes up to 64 | sizes up to 128; for one seed only E's values differ in round 0 |
| P, T, C | `boundary_axes` | a best trial at 64 is reported as at an end of the range | 64 is not reported, 128 is, 16 still is |
| P, T, C | `search.py` `_identity`, `start`, `poll`, dry run, `_rounds_file` | compare `space_overrides` | the same comparison; a search begun under [16, 64] is refused |
| P, T | `inputs_check.py`, row "search space S-A1" (C has no such row) | OK, 13 free axes | the same |
| T, C | frame, preset `giulia` | block, sliders, drawn examples, largest model 27,950,196 weights | the same with E to 128; largest model 28,466,356, the runner's own count |
| T, C | frame, `_advice` | no advice for any of the three presets | none: E's end is not above the code's 128 and the anchor is not below 64 |
| T, C | frame, `_spSugg` (fixes behind buttons) | "Project 1": 16 to 64 at the opening state | 16 to 128, and with the preset `giulia` one more, "anchor E = 128"; no control asks for either |
| T, C | frame, `_spStart` | shape, budget and searches from `giulia`, ranges from the code | the opening page is unchanged |
| T, C | viewer/gen3.py (front page) | three other keys of the Giulia file; explain.json | only the two texts of D4 differ |
| T | sbitool/builder.py | takes the file as a base | its unchanged tests pass |

## Identification codes

The repository keeps no register: `specs/REGISTER.md` exists at none of the six
commits, so there are no codes to check.

## Behavioural comparison

Python 3.11 of the given venv, node 22. Below, OV64 and OV128 are
`{"depth_exponent":[3,5],"embedding_size":[16,64],"head_pool_ops":[0,1]}` and the same
with 128. The comparison scripts were written for this audit and are not kept.

| branch | command | result, old against new |
|---|---|---|
| P, T, C | `load_config`, `config_identity`, `tuner_common_args` on every file under projects/ | Giulia: only the four things of D1 differ. Every other file: same blob, same data (U1, U2) |
| P, T, C | `default_joint_space`, `space_dimensions`, `resolved_pins`, `costliest_config`, `provenance_report`, six campaigns | the code's defaults at five shapes and the other projects' spaces are equal (U4); Giulia's differ in E alone; with [16, 64] put back everything is equal |
| P, T, C | `npe_tune_joint.py space / costliest / propose --n-points 12 / argv` with `--space-overrides OV64`, then OV128 | OV64: all 25 files identical, trial ids included; OV128: only E differs |
| P | `propose` again, a guided round on an invented ledger of 12 trials | OV64: identical files; OV128: proposes E 128 |
| P, T | old `test_smoke_block62.py` on the new code; then the new one | `test_downstream` fails, the other six pass; new: 7 pass, 1 skip. The files differ in the one expected string |
| P, T, C | old `test_smoke_block7.py test_known_answer` on the new code; then the new one | fails at (c) with E 128, all else as expected; new: passes |
| P | unedited tests on the new code: `test_smoke_identity.py test_contract test_known_answer`, `test_smoke_inputs_check.py`, `test_smoke_pipeline.py`, `test_smoke_report.py`, `test_smoke_perrow.py`, `test_smoke_block7.py test_reference test_invariants`, `test_smoke_synthetic.py test_t15_config test_t15_graph` | all pass (convergence checks skip) |
| C | `test_smoke_identity.py test_contract`, `test_smoke_block7.py test_reference` | pass |
| P, C | `pipeline.py run --dry-run` and `inputs_check.py` on every project file | same text; only the Giulia file's digest differs |
| T, C | tours_src, gen_builder, space_check (py, js), frame_check, space_frame_oracle, each version with the P of its age | all pass on all four builds: 4291, 423 and 314 checks; engine_check 2691 on the new builds |
| T, C | every value of the built frame, 80 states: three presets, modes, layers, explanations on and off, the opening state | `linddup` and `synth` equal but for LindDUP's note (U3); opening page equal; `giulia` differs only in E and what is counted from it; with [16, 64] put back only the two notes differ |
| T, C | 3,120 states reached by the same random clicks from each preset and from the opening state | `linddup`, `synth`, opening: equal; with [16, 64] put back `giulia` is equal too; no advice differs |
| T | `build_pages.py --check`; `test_smoke_tool_builder.py` t95a-d, f-h; `test_smoke_tool_web.py test_t51a_files` | five pages as built, old and new; all pass |
| T, C | `explain_check.js`; the front page built with gen3.py | 5540 of 5540, old and new; only the two texts differ |

The restart (S1), on P:

| branch | flags | dry run on the Giulia file, with a state written by hand as at the halt | real run on the test scheduler, reduced project |
|---|---|---|---|
| P | none | exit 2, REFUSE: the configuration changed | exit 2, the same |
| P | `--accept-config-change` | prints REFUSE: ... no longer matches this search's identity (exit 0) | exit 3, the search fails with that text, nothing submitted |
| P | `--retry sim_bank --accept-config-change` | the same REFUSE | exit 3, the same |
| P | `--retry sim_bank --retry search --accept-config-change` | no refusal; sim_bank would run, search waits for it | exit 0; new identity with the new range; the probes at its upper end are submitted |

The code says the same: `reset_stage` replaces the stage's record, identity included;
`--retry sim_bank` returns only finished later stages to pending, and the halted
search is "running", so it needs its own `--retry`. S1 holds.

## Findings

All are notes: statements that the change made out of date or that are not exact. None
is an undeclared difference in behaviour.

| ID | severity | branch | old location | new location | what differs | evidence | reproducer |
|---|---|---|---|---|---|---|---|
| N1 | NOTE | P, T, C | giulia.json:129, `_budget_gate` | the same line, unchanged | The note says the budget gate trains the costliest configuration with "embedding 64". It is 128 now. D2 lists the notes that state the range and misses this one. | tuner `costliest` on the file: E 128 at the three batch sizes | `grep -n "embedding 64, hidden 512" hpc/pipeline/projects/giulia/giulia.json`; `test_smoke_block7.py test_known_answer` asserts 128 |
| N2 | NOTE | P, T, C | SPEC.md, Block 7, Test oracles, "known answer": P 2457, T 3745, C 3743 | the same lines, unchanged | Still says that `costliest` on the Giulia space gives "embedding 64". Check (c), which it describes, now expects 128. Only amendment (k) got a dated mark. | both texts at the new commits | `grep -n "ResNet, embedding 64" specs/SPEC.md` |
| N3 | NOTE | P, T, C | giulia.json:98, `_space_overrides` | giulia.json:98, edited around it | "At the costliest configuration" pooling code 1 costs "+0.4 % parameters". That is the figure at E 64; at 128 it is +0.8 %. The time figure beside it (+0.6 %) was not measured again. | encoder weights, code 0 and 1: E 64, 20,067,120 and 20,151,600; E 128, 20,108,144 and 20,274,544 | `make_backbone(18000, E, None, 0, encoder=dict(depth_exponent=5, width_multiplier=3.0, block_family=0, head_fusion=1, dropout=0.0), head_pool_ops=0 or 1)`, count the weights |
| N4 | NOTE | P, T, C | SPEC.md, amendment (k), Audit: P 3410, T 4698, C 4696 | the same lines, unchanged | Says that the note in `giulia.json` "stays" and tells how the range came to be [16, 64]. This change rewrote that note. | both texts at the new commits | `grep -n "tells how her range came to be" specs/SPEC.md` |
| N5 | NOTE | P, T, C | - | README.md: P and T 651, C 685; SPEC.md (l), "Her next run needs" | Both give this change as the reason for `--accept-config-change`. The file's digest had already changed after the halt of 2026-11-02, with config v11 on 2026-11-17. What this change adds is the refusal without `--retry search`. The flags named are right. | the old file with the same hand-written state: refused without `--accept-config-change`, and not refused with it alone | `git log --format="%h %ad" --date=short -- hpc/pipeline/projects/giulia/giulia.json` (88c32e5) |
| N6 | NOTE | P, T, C | linddup.json:118 and synth.json:64, `_space_overrides` | the same lines, unchanged | The two notes call [16, 64] Giulia's range; it no longer is. U2 keeps both files byte for byte, so this can only be said elsewhere. | the notes and the Giulia file | `grep -n "embedding_size \[16, 64\]" hpc/pipeline/projects/*/*.json` |

## Not compared, and why

- P, T, C: davinci. The real state file of the halted search, PBS and conda cannot be
  reached from here. The restart was replayed with `run`, not with the chain of
  `submit`.
- P, T, C: a training on Giulia's bank at E 128. The bank is not here (deleted on
  davinci, D-117), and the trainer's code is the same file.
- P, T, C: the long pipeline suites, to leave the shared machine free.
  `test_smoke_block1b.py` was started on P and stopped after 200 s without a result.
- T: t95e, t95i and t95j of the app's builder test.
- T, C: the frames were run in node, not looked at. The other generated frames that
  inline `explain.json` are not in the repository and were not built.

## Weaknesses of the declaration

- D2's list of notes is not complete (N1), and it names no other statement of the old
  costliest configuration (N2, N3).
- U3 says that the preset `linddup` does not change; D3 changes its note. Read here as
  "nothing but the note".
- The mark in amendment (k), the tests and the README are named under "Modules" or in
  the request for this audit, not under "Changes".
- It states as facts that the old search's folder is deleted and that the state still
  holds its identity. The log's last word on the folder (D-117, Status) is "most likely
  gone", with the deletion's own log unread. If the folder were still there, a new
  search would be refused as well (`_rounds_file`: a search of another identity), so
  the two could not mix.
