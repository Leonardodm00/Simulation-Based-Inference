# POST_FIT_CHAIN -- the evaluation and the first look started after the best fit

| Date | Change |
|---|---|
| 2026-12-16 | v1 (D-293, D-297 `[orchestrator]`). Block PF1 `hpc/pipeline/tools/post_fit_chain.py`, its smoke test, and the project `linddupn`. Confirmed: inferred from the user's request ("this should go automatically"); the mechanics are the orchestrator's. |

## 1. Goal

The sequencer (`run_pipeline.sh`) ends at the best fit. The recorded evaluation and the
first look were started by hand, one after the other. This block starts them by
themselves, so that one launch leads from the simulations to the first look.

It also lets the two read the recordings from a bank that is not the project's own
`<banks_root>/<dataset>_real` -- for LindDUP, the window test's N bank (D-264's regions,
normalised), whose sidecar carries no parameter box and so pairs with any ensemble of
the same scale convention.

## 2. Contract

Inputs: the project configuration (`dataset`, `paths.{banks_root, runs_root, work_root,
sbi_dir}`, `searches[].name`, `envs.train`), the evaluation's and the first look's
configurations (`out_root` each), `--control-cls`, optionally `--real-bank <dir>`.

- **Waits for** every `<runs_root>/<search name>/<dataset>_best/BEST_FIT_COMPLETE.json`
  (or the files given by `--after`).
- **The view** (only with `--real-bank`): `<view-root>/configs/<project file>` = the
  project configuration with `paths.banks_root = <view-root>/banks`; there, the links
  `<dataset>_sim -> <banks_root>/<dataset>_sim` and `<dataset>_real -> --real-bank`.
  `<view-root>` defaults to `<runs_root>/post_fit_chain`. The project's own files and
  folders are not changed. The ensemble is read through `paths.runs_root`, unchanged.
- **Refused:** a `--real-bank` without `shard_*.npz`; a link of the view that exists and
  points elsewhere; banks whose first sidecars' `scale_convention` differ (checked when
  both exist; before the simulated bank exists, a note).
- **Order:** the evaluation's submitter (`evaluation/ev_rec_submit.py`, called directly:
  `submit_rec_eval.sh` exports `PIPELINE_SKIP_CONDA`, which the submitted jobs would
  inherit) only after the best fit; the first look's (`first_look/submit_look.py`) only
  after `<eval out_root>/REC_REPORT_COMPLETE.json`. An evaluation already complete is
  not launched again.
- **Ends:** `DONE` (exit 0); a launcher's non-zero exit, a job log under
  `<eval out_root>/jobs/logs` changed since the wait began and ending in a non-zero
  `EVAL JOB EXIT:`, or `--max-wait-h` exceeded (exit 5); the `STOP` file (exit 0).
- **`submit`** writes the view and submits one job (1 core, 4 gb, walltime
  `--max-wait-h`; each wait gives up 1 h before it, or at half of it when shorter) [corrected 2026-12-16: was `--max-wait-h` + 4 h, which davinci's queue refused at 244 h] through `evaluation/jobs/eval_run.pbs` in `envs.train`;
  `--dry-run` prints the line and writes nothing. The job's command starts with `python` (the interpreter of the activated `envs.train`), never the submitting shell's interpreter [corrected 2026-12-16, after the first plan on davinci printed the base environment's python]. State: `<view-root>/chain_state.json`.

## 3. Block PF1

- Module: `hpc/pipeline/tools/post_fit_chain.py`; no data set named in it.
- Test: `hpc/pipeline/tests/test_smoke_post_fit_chain.py` (5 checks: the plan and the
  view; the refusals; the order under a fake clock; failures, timeout and stop; the dry
  run and the job's argv).
- Status: implemented; smoke 5 of 5; no independent check yet.
- Not run here: qsub, the two submitters themselves, davinci's paths. In particular the
  pairing of the window test's N bank with an ensemble in the recorded evaluation has
  never run on davinci (D-262's retraining was deferred).

## 4. The project `linddupn` (configuration only)

`hpc/pipeline/projects/linddupn/`: the sequencer's project for D-293 -- LindDUP's cohort
and probe (9 electrodes), campaigns n01 and n02 pooled as the bank of 2026-12-12
(`bank.profile_extra`: normalised pooling, the union boxes, contract scope `active`, the
campaign as batch), A1's finalist given, 10 members on the GPU. The re-detection writes
to its own folder (`mea_out_linddupn_lcdup15`). The sequencer's own real bank
(`linddupn_real`, the cohort's nine original sub-regions) only completes its chain.
