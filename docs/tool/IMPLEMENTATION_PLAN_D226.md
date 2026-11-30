# Implementing everything agreed (D-226): plan and state

| Date | Change |
|---|---|
| 2026-11-30 | v1. Written at the start of the work, after wave G's first merges. Waves G, H, I (the package), P (the pipeline side), V (the viewer). |

Reader: a later session that picks the work up. The contract of every block is its entry in
`specs/SPEC.md` (section 5); this file only says in which order the blocks are built, what state each is
in, and what was settled on the way. Update the state table in the same turn as a merge.

## State of the blocks

Branch `sci/tool` unless said otherwise. "impl" = merged; "checked" = the independent check of its wave
passed.

| Wave | Block | What | Files | State | Commit |
|---|---|---|---|---|---|
| - | 63 | upper rate threshold in the extraction | schema, windows, card | impl (inline) | 1702cda |
| G | 57 | `python3 -m sbitool smoke` | smoke.py | impl | bbc2cff, merge de0abc4 |
| G | 58 | folders of recordings; saved results | recordings/listing.py, cache.py | impl | 1deb8ec, merge 9088582 |
| G | 59 | band-pass and reference before detection | recordings/si.py, schema.py | implementer running | - |
| G | 64 | burst statistic | bursts.py, session.py | implementer running (two issues settled, SPEC 2f5a43d) | - |
| H | 56 | local runner (qsub, qstat, qselect, qdel over local processes) | runner_local.py | implementer running | - |
| H | 60 | noise level and peak amplitude per electrode | si.py, interfaces.py, session.py | SPEC written; starts after 59 and 64 merge | - |
| H | 61 | W and smoothing checked against the bank | export.py, schema.py | SPEC written; starts after 59 merges | - |
| H | 65 | the bundle's preprocessing reaches the reader | windows.py, infer.py | SPEC written; starts after 59 merges | - |
| I | 55 | `python3 -m sbitool run` | run.py | SPEC written; starts after 56 merges | - |
| I | 66 | the session uses the store (block 58) | session.py | no SPEC entry yet | - |
| P | P1 | `mfr_max` on the real arm of the Sbi-extractor (cohort field, fragment, manifest; recorded on the sim arm) | Sbi-extractor repo; `hpc/dsn/cohort.py` on `sci/pipeline` | no SPEC entry yet | - |
| P | P2 | the banks' sidecars record `provenance.extraction` (smoothing width, rate thresholds, `rate_rule`) | Sbi-extractor `export_windows/bank_export.py`, `bank_real.py`; `hpc/joint/stage1/build_latent_bank.py` on `sci/pipeline` | no SPEC entry yet | - |
| V | 50-54 + new | the viewer application | server.py, web/, a workbench engine | outlines only (SPEC sec. 2.9 and "Blocks 50-54") | - |

## Procedure (the coding directives, in short)

SPEC entry with the full interface -> contract commit with stubs -> one worktree per block
(`git worktree add ../wt-<w>-<n> -b wip/tool-block-<n> <contract commit>`, never pushed) -> one Opus
implementer per block, launched together -> issues settled by the orchestrator, SPEC corrected first ->
gate (only its own files; the orchestrator re-reads the diff against the entry and runs the suite) ->
merge `--no-ff` -> an independent Opus check of the whole wave -> statuses, roadmap, decision log, change
report to the user. Heavy commands under `flock /tmp/heavy.lock` (2 cores, 7 GB).

## Settled on the way (each also in its SPEC entry; the science ones in the decision log)

| What | Settled as | Where |
|---|---|---|
| Upper rate threshold on simulated data | recorded, never applied (D-005 extended); applied on recordings only | D-227 |
| Block 64, the parameters' bounds | those of sec. 2.8 (a > 0, b >= a, g >= 0, D_min >= 0, m >= 2), not "all > 0" | SPEC block 64, 2f5a43d |
| Block 64 and block 49's T49b | `STAT_KEYS` keeps three keys, `BURST_STAT_KEYS` added; T49b compares block 49's three keys | SPEC block 64 |
| Block 58, a folder recording's name | its whole base name (what `recordings.read` names it), not its stem | SPEC block 58, 6210977 |
| Block 56, the hand-over to a runner | none needed in the sequencer: `hpc/pipeline/pbs.py` already takes its four commands from PATH or PIPELINE_QSUB etc.; the local runner is those four commands | SPEC block 56 |
| Block 55, the dry run | the entry point's own (plan and refusals, trains nothing); a reduced chain that trains is not invented | SPEC block 55 |
| Block 61, a bank written before the record | accepted; the manifest's `provenance.extraction_vs_bank` says what was not compared | SPEC block 61 |

## The viewer (wave V): what the outlines do not cover yet

Read 2026-11-30: `Session` (block 49) needs a bundle; the prototypes' Preprocessing workbench and Data
analysis layouts work on a recording without one (raw voltage, band-pass and reference tried live,
detection, statistics, ISI, box plots, maps across cultures). So the viewer needs, before its server:

1. a workbench engine (plain data in and out, no network, as block 49 is): a folder of recordings
   (block 58's listing), raw traces by span and electrode with block 59's steps, detection with block 60's
   noise and amplitudes, the statistics of blocks 49, 60 and 64, the ISI histogram, the whole-well curve
   and the box-plot summaries of D-224, every result through block 58's store;
2. the server (block 50) over both engines;
3. the front end (blocks 51 to 54), taking its drawing code from the prototypes' frames
   (`docs/tool/prototype/frames/`), which are checked against `shared/CONTRACT.md`.

Installed here (2026-11-30, `pip list`): Flask 3.1.3, Werkzeug 3.1.9, Starlette 1.7.0, uvicorn 0.54.0.
The framework is chosen at the wave's contract, with what it was compared with (SPEC sec. 2.9).

## Open with the user

- Keep or relax the draws bound of D-219 (overrides below 4 d_theta refused).
- "Burst detection" as a roadmap theory topic.
- The two prototypes share only planted spike trains, not one recording (the user: not important for the
  prototype, D-225).
