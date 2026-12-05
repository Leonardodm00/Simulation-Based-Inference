# HANDOFF 2026-12-04 -- LindDUP window test: uniform 3x3 patches, per-electrode equalisation (D-257): the code, and the steps on davinci

| Date | Change |
|---|---|
| 2026-12-05 | v3.2. D-264 (amendment 6, SBI `sci/window_test` 5b70ee1): regions of 9 close (7x7 box), similarly active electrodes instead of 3x3 squares; the bank rebuilt into `.../window_test_v2` (v1's kept) by sec. 3b; sec. 5's retraining uses the v2 N bank (wt_config's out_root). |
| 2026-12-05 | v3.1. WT0-WT5 done `[CLUSTER 2026-12-05, the user's paste of 09:19]`: after WT2b, the bank job 2113164 ended "WT BANK OK", EVAL JOB EXIT 0; five banks (R, E, N, R_x0p5, R_x2), each `linddup_real/shard_0000.npz` and `.json`, 498 rows (the last variant's log line; at most 540 = 30 wells x 3 patches x 6 windows); `--check-against` A1's real bank passed. Next: sec. 5 from RN2. |
| 2026-12-05 | v3. The first davinci run (the user's paste of 09:05): WT0-WT4 passed, the bank job 2113161 read every well and then failed, `AttributeError: module 'bank_export' has no attribute 'extraction_provenance'` -- davinci's Sbi-extractor checkout is older than Block 12 (0b75089, 2026-12-01), which WT2 did not check; no bank written. Sec. 3: WT0's pass is SBI `df1145b` (amendment 5: wt_bank refuses a stale extractor at the dry run, naming what it lacks); new step WT2b moves the extractor checkout to `sci/pooling` (sec. 5's RN1a/RN1b) before WT3, with a check that nothing of davinci's checkout is left behind; then WT3-WT5 again. Sec. 5: RN0's pass df1145b; RN1a/RN1b done at WT2b [corrected 2026-12-05]. |
| 2026-12-04 | v2. D-262 (the user, 19:27-19:33): no quick test on A1; the network retrained on the normalised windows on the GPU. New sec. 5 (the retraining: code, checks, the davinci steps RN0-RN13). WT6-WT8 dropped [corrected 2026-12-04]; WT0-WT5 still run (they build the recordings' normalised bank). |
| 2026-12-04 | v1. Written by the commentary chat (orchestrator) when wave 1 closed: blocks W1-W4 merged on SBI `sci/window_test` 7a99dee (pushed); final check PASS after amendment 2. The davinci steps WT0-WT8 not run yet. |

Tags: `[SPEC]` `specs/LINDDUP_WINDOW_TEST.md` on `sci/window_test`; `[LOG D-nnn]` the decision log on `main`; `[SANDBOX]` run in the commentary chat's sandbox; `[pick]` the orchestrator's choice, approved with the plan (D-257 Status).

## 1. What it is

The test asks whether recorded windows built from 9 similarly active,
contiguous electrodes, with each electrode weighted equally, sit closer to the
simulations under the trained ensemble A1 (no retraining). It also asks
whether A1's embedding depends on a window's overall amplitude at all
`[LOG D-257]`.

Per well, three disjoint 3x3 patches are chosen: the most uniform in log
firing rate, with a median rate at least the well's median. Each patch gives
its 6 windows of 180 s, so a well has 18 windows (54 before) `[SPEC sec. 2.1]`.

Five banks are written:

| Variant | Content | Units |
|---|---|---|
| R | today's pooling, on the new patches | spikes per bin per electrode |
| E | each electrode rescaled to the window's mean electrode rate, then averaged; the window keeps its level | spikes per bin per electrode |
| N | E divided by that level: mean 1; for a later retraining only | dimensionless |
| R_x0p5, R_x2 | R scaled by 0.5 and by 2: the scale test | spikes per bin per electrode |

`[SPEC sec. 2.2]`

The first look (D-252) then runs unchanged on R, E, R_x0p5 and R_x2. The
comparison reports, for each variant and for the original bank:

- the gate per window, per well and per condition;
- the agreement of a well's windows on the six readable axes;
- for the two scaled variants, how far the embedding and the posterior move
  `[SPEC sec. 2.3]`.

## 2. The code (SBI `sci/window_test`, from `sci/linddup` 52ee89f)

| Block | File | Status |
|---|---|---|
| W1 patches | `hpc/pipeline/projects/linddup/window_test/wt_patches.py` | merged, smoke 6/1 skip |
| W2 windows | `.../window_test/wt_pool.py` | merged, smoke 6/1 skip |
| W3 banks and job | `.../window_test/wt_bank.py` | merged, smoke 7/1 skip |
| W4 comparison | `.../window_test/wt_compare.py` | merged, smoke 6/1 skip |
| helpers and config | `.../window_test/wt_common.py`, `wt_config.json`, `linddup_recordings_map.csv` (a copy of `docs/project/linddup_recordings_map.csv` at `main` 4ee484b) | orchestrator |

Checks:

- **First final check** (Sonnet, D-259) at 9f47f3e:
  `specs/test_reports/2026-12-04_1856_full.md`, PASS WITH ISSUES (F1-F3
  MINOR/NOTE). Its findings were settled by amendment 2 (D-261).
- **Re-check** at 109c0ca: `specs/test_reports/2026-12-04_1914_incremental.md`,
  PASS. 161 passed, 9 skipped, 0 failed. Its tests are on branches
  `tester/2026-12-04_1856` and `tester/2026-12-04_1914`.

Changes to the contract during the wave:

- **D-260, amendment 1:** W2's invariance oracle was corrected (x^N, not
  x^E, is invariant to doubling one electrode).
- **D-261, amendment 2:**
  - a zero-rate electrode is never valid;
  - W3 refuses on a W1/W2 ValueError;
  - W4 refuses a non-finite posterior median;
  - one first-look shard per variant, 208 cores, under the 250 cap.

Neither amendment changes the pooling.

Not run in the sandbox: the real recordings, qsub, the first look (no torch),
and the baseline acceptance.

## 3. On davinci

Run every step in `~/SBI_look`, one line at a time, and check each pass line
before the next step.

```bash
# WT0. checkout; pass: `git status --short` printed nothing BEFORE the fetch, and the log line is df1145b (or later) [corrected 2026-12-05: was 7a99dee; df1145b refuses a stale extractor at WT3]
cd ~/SBI_look && git status --short | head -5 && git fetch origin sci/window_test && git checkout sci/window_test && git pull --ff-only && git log -1 --oneline

# WT1. bytes and syntax; pass: "OK: 5 files ASCII, LF" and "COMPILE OK"
cd ~/SBI_look && python3 -c "import glob; fs=glob.glob('hpc/pipeline/projects/linddup/window_test/*.py'); bad=[f for f in fs if any(b>127 for b in open(f,'rb').read()) or b'\r' in open(f,'rb').read()]; print('BAD', bad) if bad else print('OK: %d files ASCII, LF' % len(fs))" && python3 -m py_compile hpc/pipeline/projects/linddup/window_test/*.py && echo COMPILE OK

# WT2. inputs; pass: the first two paths printed, then shard files of the simulated bank; if A1_A1_sim.npz is missing, send the listing of its folder instead
ls /davinci-1/home/ldellamea/repos/Sbi-extractor/export_windows/cohort_map.py /davinci-1/home/ldellamea/runs/linddup/evaluation_rec/samples/A1_A1_sim.npz && ls /davinci-1/home/ldellamea/banks/linddup_sim | head -3

# WT2b. [added 2026-12-05] the extractor at Block 12 or later: davinci's checkout lacked bank_export.extraction_provenance (job 2113161). Moves it to sci/pooling (Block 13; its default pooling leaves every bank byte-identical) only if it has no local edits and every commit of it is in sci/pooling.
#      pass: the branch and commit of now, then "SAFE", then "07e4dab" (or later). "NOT SAFE": nothing was changed -- stop and send the whole output
cd /davinci-1/home/ldellamea/repos/Sbi-extractor && { module load proxy 2>/dev/null || true; } && git branch --show-current && git log -1 --oneline && git status --short | head -5 && git fetch origin sci/pooling && if [ -z "$(git status --short --untracked-files=no)" ] && git merge-base --is-ancestor HEAD FETCH_HEAD; then echo SAFE && git checkout sci/pooling && git pull --ff-only origin sci/pooling && git log -1 --oneline; else echo "NOT SAFE: nothing changed"; fi

# WT3. the bank job, dry run (env sbi_export); a stale extractor is refused here: "REFUSED: the extractor checkout ... lacks ..." -- then WT2b did not take; pass: one "would be submitted" line naming -q intel, select=1:ncpus=48:mem=96gb, walltime=06:00:00, ENV_NAME=sbi_export, eval_run.pbs; a "command:" line with --ncpus 48 and --check-against; last line "WT BANK DRY RUN: 1 job would be submitted; nothing written"
cd ~/SBI_look && conda activate sbi_export && python3 hpc/pipeline/projects/linddup/window_test/wt_bank.py --wt-config hpc/pipeline/projects/linddup/window_test/wt_config.json --check-against /davinci-1/home/ldellamea/banks/linddup_real/shard_0000.npz --submit --dry-run

# WT4. submit; pass: "WT BANK SUBMIT OK: job <id>, log /davinci-1/home/ldellamea/runs/linddup/window_test/jobs/logs/wt_bank.log"
cd ~/SBI_look && conda activate sbi_export && python3 hpc/pipeline/projects/linddup/window_test/wt_bank.py --wt-config hpc/pipeline/projects/linddup/window_test/wt_config.json --check-against /davinci-1/home/ldellamea/banks/linddup_real/shard_0000.npz --submit

# WT5. when the job ends; pass: last line "WT BANK OK", and 5 folders each with shard_0000.npz and shard_0000.json
tail -4 /davinci-1/home/ldellamea/runs/linddup/window_test/jobs/logs/wt_bank.log; ls /davinci-1/home/ldellamea/runs/linddup/window_test/banks/*/linddup_real/

# [corrected 2026-12-04, D-262: WT6-WT8 are dropped -- no quick test on A1; go from WT5 to sec. 5]
# WT6. the first look on each variant, inspect (env sbi_env); pass, per variant: "LOOK INSPECT OK", cls 0 with 17 well(s) and at most 306 windows, cls 1 with 13 well(s) and at most 234, "shard 0: 30 well(s)"
cd ~/SBI_look && conda activate sbi_env && for v in R E R_x0p5 R_x2; do echo "== $v"; python3 hpc/pipeline/projects/linddup/first_look/submit_look.py --config /davinci-1/home/ldellamea/runs/linddup/window_test/configs/$v/linddup.json --eval-config hpc/pipeline/projects/linddup/linddup_rec_eval.json --look-config /davinci-1/home/ldellamea/runs/linddup/window_test/configs/$v/look_config.json --inspect | grep -E "real bank|cls|shard 0|INSPECT|REFUSE"; done

# WT7. dry run, then submit (4 x 48 + 4 x 4 = 208 cores); pass of the dry run: per variant "LOOK DRY RUN: 2 job(s) would be submitted"; pass of the submit: per variant "LOOK SUBMIT OK: 2 job(s) submitted"
cd ~/SBI_look && conda activate sbi_env && for v in R E R_x0p5 R_x2; do python3 hpc/pipeline/projects/linddup/first_look/submit_look.py --config /davinci-1/home/ldellamea/runs/linddup/window_test/configs/$v/linddup.json --eval-config hpc/pipeline/projects/linddup/linddup_rec_eval.json --look-config /davinci-1/home/ldellamea/runs/linddup/window_test/configs/$v/look_config.json --control-cls 0 --dry-run | grep -E "DRY RUN|REFUSE"; done
cd ~/SBI_look && conda activate sbi_env && for v in R E R_x0p5 R_x2; do python3 hpc/pipeline/projects/linddup/first_look/submit_look.py --config /davinci-1/home/ldellamea/runs/linddup/window_test/configs/$v/linddup.json --eval-config hpc/pipeline/projects/linddup/linddup_rec_eval.json --look-config /davinci-1/home/ldellamea/runs/linddup/window_test/configs/$v/look_config.json --control-cls 0 | grep -E "SUBMIT|REFUSE"; done

# WT8. after the four looks end: the comparison (env sbi_env), then pack; pass: "baseline flagged: 760 of 1620 windows (expected 760 of 1620)" and last line "WT COMPARE OK"
cd ~/SBI_look && conda activate sbi_env && python3 hpc/pipeline/projects/linddup/window_test/wt_compare.py --wt-config hpc/pipeline/projects/linddup/window_test/wt_config.json | tail -12 && cd /davinci-1/home/ldellamea/runs/linddup/window_test && tar -czf ~/linddup_window_test.tar.gz compare patches.csv windows.csv bank_report.json looks/*/figures looks/*/ann && ls -la ~/linddup_window_test.tar.gz
```

If WT8's baseline count is not 760, the gate is not wired as in the
evaluation: stop there and send the output. In that case nothing in
`compare/` is to be read.

## 4. What comes back and what is open

- Upload `linddup_window_test.tar.gz` to the commentary chat (or to any SBI
  chat, with this handoff).
- Whether to retrain on N (D-257 (3)) is decided on the comparison. The
  proposed rule `[pick, D-257 plan]` is: retrain if the scale test shows that
  A1 does depend on amplitude, and E does not bring the DUP windows closer to
  the simulated cloud. A retraining needs the simulated bank rebuilt with the
  same per-electrode pooling from the stored virtual-MEA detections. That
  rebuild is not written.
- Unrelated and still open: the campaign n02 (D-256) and the combined
  campaign (D-258) on the Neuro-astro side.

## 3b. The v2 bank (D-264, 2026-12-05)

```bash
# V0. checkout; pass: 5b70ee1 (or later)
cd ~/SBI_look && git status --short | head -5 && git pull --ff-only && git log -1 --oneline

# V1. dry run (env sbi_export); pass: last line "WT BANK DRY RUN: 1 job would be submitted; nothing written"
cd ~/SBI_look && conda activate sbi_export && python3 hpc/pipeline/projects/linddup/window_test/wt_bank.py --wt-config hpc/pipeline/projects/linddup/window_test/wt_config.json --check-against /davinci-1/home/ldellamea/banks/linddup_real/shard_0000.npz --submit --dry-run | tail -3

# V2. submit; pass: "WT BANK SUBMIT OK: job <id>, log /davinci-1/home/ldellamea/runs/linddup/window_test_v2/jobs/logs/wt_bank.log"
cd ~/SBI_look && conda activate sbi_export && python3 hpc/pipeline/projects/linddup/window_test/wt_bank.py --wt-config hpc/pipeline/projects/linddup/window_test/wt_config.json --check-against /davinci-1/home/ldellamea/banks/linddup_real/shard_0000.npz --submit

# V3. when it ends; pass: "WT BANK OK", then the counts (at most 540 rows; wells short of 18 listed)
tail -2 /davinci-1/home/ldellamea/runs/linddup/window_test_v2/jobs/logs/wt_bank.log; python3 -c "import json; r=json.load(open('/davinci-1/home/ldellamea/runs/linddup/window_test_v2/bank_report.json')); print('wells', r['n_wells'], 'rows', r['n_rows'], 'dropped', r['windows_dropped'], 'no patch', r['wells_without_patches']); print('per class', r['per_class']); [print(w['culture'], 'patches', w['n_patches'], 'rows', w['n_rows'], 'valid', w['n_valid'], 'eligible', w['n_eligible']) for w in r['per_well'] if w['n_patches'] < 3 or w['n_rows'] < 18]"
```

## 5. The retraining (D-262)

A1's network is trained again, with no new search, on windows pooled by
per-electrode normalisation on both sides:

- **Simulations:** a new simulated bank, `linddupN_sim`. It has the same
  plan and the same rows as A1's, with each run's 9 virtual electrodes
  normalised (Sbi-extractor Block 13, `pooling` "normalised").
- **Recordings:** the window test's N bank (WT3-WT5).
- **Training:** the same 10 member seeds, split and hyperparameters as A1,
  on davinci's A100s, one per member, through `device_check.pbs` MODE=argv.
  It picks the idle GPU, since davinci's PBS sets none.
- **After training:** the ensemble folder is laid out like the pipeline's,
  so the evaluation (D-251) and the first look (D-252) run on it through
  config copies, unchanged.

`[SPEC sec. 9]`

### Code and checks

| Repository, branch | What | Checks |
|---|---|---|
| Sbi-extractor `sci/pooling` 07e4dab (from `feat/real-arm-parity` 78ec33a) | Block 13: the `pooling` profile key; the default leaves every bank byte-identical | smoke 5/5 (agrees with SBI's pooling to 0); final check PASS WITH ISSUES (`specs/test_reports/2026-12-04_1944_incremental.md`), findings accepted |
| SBI `sci/window_test` 4593330 | W5 `wt_retrain.py` (`profile`, `submit`, `status`, `finish`); W3 amendment 3 (each bank variant's sidecar names its pooling); `sci/device` merged (the runner's `--device cuda`) | smoke 6/2 skip and 7/1 skip; final check PASS WITH ISSUES, settled by amendment 4 |

Not run in the sandbox: anything with torch (the runner, the GPU), qsub,
davinci's paths.

### On davinci

The GPU time is about 9 h per member `[estimate: 40 passes over about
399,000 rows at batch 256 at the GPU check's 0.34 s per step, plus the
per-epoch scoring]`. The walltime is 24 h, and a member resubmitted after a
kill resumes from its checkpoint.

The simulated bank's array runs on `intel`, 20 tasks at a time, about as
long as LindDUP's own bank did.

The evaluation takes 48 cores and the first look 5 x 48. Run them one after
the other: together they exceed the 250-core cap.

```bash
# RN0. the SBI checkout (as WT0); pass: df1145b (or later) [corrected 2026-12-05: was 4593330]
cd ~/SBI_look && git status --short | head -5 && git fetch origin sci/window_test && git checkout sci/window_test && git pull --ff-only && git log -1 --oneline

# [corrected 2026-12-05: RN1a and RN1b are done by sec. 3's WT2b; skip them if WT2b printed SAFE and 07e4dab]
# RN1a. where the extractor checkout is now; pass: "feat/real-arm-parity", 78ec33a and no status line; anything else: stop and send the output
cd /davinci-1/home/ldellamea/repos/Sbi-extractor && git branch --show-current && git log -1 --oneline && git status --short | head -5

# RN1b. the extractor with Block 13 (the pipeline's default unchanged); pass: 07e4dab (or later)
cd /davinci-1/home/ldellamea/repos/Sbi-extractor && git fetch origin sci/pooling && git checkout sci/pooling && git pull --ff-only && git log -1 --oneline

# WT0-WT5 of sec. 3 now (they build the recordings' banks, N among them), if not done yet.

# RN2. A1 trained the NPE term only (sec. 9's trainer remark); pass: every count on one line with the value 0.0
grep -h -A1 -- '--lambda-dsn' /davinci-1/home/ldellamea/runs/linddup/A1/linddup_best/jobs/member_seed*.argv | grep -v -- '^--' | sort | uniq -c

# RN3. the new bank's profile (env sbi_env); pass: its path, then "RETRAIN PROFILE OK"
cd ~/SBI_look && conda activate sbi_env && python3 hpc/pipeline/projects/linddup/window_test/wt_retrain.py --wt-config hpc/pipeline/projects/linddup/window_test/wt_config.json profile

# RN4. the plan (env sbi_export); pass: last line "BANK PLAN OK", with the same task and simulation counts as LindDUP's plan
cd /davinci-1/home/ldellamea/repos/Sbi-extractor/export_windows && conda activate sbi_export && PROFILE=/davinci-1/home/ldellamea/pipeline/linddup/bank_profile_linddupN.json SBI_HPC_DIR=/davinci-1/home/ldellamea/SBI/hpc bash launch_bank.sh plan

# RN5. the test task; pass: "TEST_INDEX=<i>", a job id; its log (path printed) ends "TASK <i> OK"
cd /davinci-1/home/ldellamea/repos/Sbi-extractor/export_windows && conda activate sbi_export && P=/davinci-1/home/ldellamea/pipeline/linddup/bank_profile_linddupN.json && T=$(python3 -c "import json; pr=json.load(open('$P')); pl=json.load(open(pr['plan_out'])); print(min(i for i,t in enumerate(pl['tasks']) if t['n_iters']>0))") && echo "TEST_INDEX=$T" && TEST_INDEX=$T PROFILE=$P QUEUE=intel SBI_HPC_DIR=/davinci-1/home/ldellamea/SBI/hpc bash launch_bank.sh test

# RN6. after the test task: the array and its gate; pass: the gate's log ends "wrote /davinci-1/home/ldellamea/banks/linddupN_sim/BANK_RECORD.json  sha256 <16 hex>"
cd /davinci-1/home/ldellamea/repos/Sbi-extractor/export_windows && conda activate sbi_export && P=/davinci-1/home/ldellamea/pipeline/linddup/bank_profile_linddupN.json && T=$(python3 -c "import json; pr=json.load(open('$P')); pl=json.load(open(pr['plan_out'])); print(min(i for i,t in enumerate(pl['tasks']) if t['n_iters']>0))") && WALLTIME=auto TEST_INDEX=$T PROFILE=$P QUEUE=intel CONCURRENCY=20 SBI_HPC_DIR=/davinci-1/home/ldellamea/SBI/hpc bash launch_bank.sh array
# Do NOT run `launch_bank.sh real` with this profile: the recordings' normalised bank is WT3's.

# RN7. the members, dry run (env sbi_env; after WT5 and RN6); pass: 10 "would be submitted" lines with -q gpu, ngpus=1, device_check.pbs, MODE=argv, ENV_NAME=sbi_gpu; last line "RETRAIN DRY RUN: 10 job(s) would be submitted"
cd ~/SBI_look && conda activate sbi_env && python3 hpc/pipeline/projects/linddup/window_test/wt_retrain.py --wt-config hpc/pipeline/projects/linddup/window_test/wt_config.json submit --dry-run

# RN8. submit; pass: "RETRAIN SUBMIT OK: 10 job(s)"
cd ~/SBI_look && conda activate sbi_env && python3 hpc/pipeline/projects/linddup/window_test/wt_retrain.py --wt-config hpc/pipeline/projects/linddup/window_test/wt_config.json submit

# RN9. any time; pass at the end: "RETRAIN STATUS: 10 of 10 member(s) with a record"; each member's log (jobs/member_seed<k>.0.log) has a "gpu choice" line and ends "DEVICE_CHECK EXIT: 0". A member killed by its walltime: "submit --seeds <k>" again (it resumes)
cd ~/SBI_look && conda activate sbi_env && python3 hpc/pipeline/projects/linddup/window_test/wt_retrain.py --wt-config hpc/pipeline/projects/linddup/window_test/wt_config.json status

# RN10. the ensemble and its folder; pass: "split: same as A1" and "RETRAIN FINISH OK: M=10 L_bar=<value>" (A1's: -7.156 nats/row)
cd ~/SBI_look && conda activate sbi_env && python3 hpc/pipeline/projects/linddup/window_test/wt_retrain.py --wt-config hpc/pipeline/projects/linddup/window_test/wt_config.json finish

# RN11. the evaluation (as D-251, from ~/SBI_tool): dry run, then the same line without --dry-run; pass: no REFUSE/ABORT, the jobs "would be submitted", then submitted
cd ~/SBI_tool && bash hpc/pipeline/evaluation/submit_rec_eval.sh --config /davinci-1/home/ldellamea/runs/linddupN/configs/linddup.json --eval-config /davinci-1/home/ldellamea/runs/linddupN/configs/linddup_rec_eval.json --dry-run 2>&1 | grep -E "REFUSE|ABORT|would be submitted|not complete|DRY RUN"

# RN12. after the evaluation ends: the first look (env sbi_env): dry run, then the same line without --dry-run; pass: "LOOK DRY RUN: 6 job(s) would be submitted", then "LOOK SUBMIT OK: 6 job(s) submitted"
cd ~/SBI_look && conda activate sbi_env && python3 hpc/pipeline/projects/linddup/first_look/submit_look.py --config /davinci-1/home/ldellamea/runs/linddupN/configs/linddup.json --eval-config /davinci-1/home/ldellamea/runs/linddupN/configs/linddup_rec_eval.json --look-config /davinci-1/home/ldellamea/runs/linddupN/configs/look_config.json --control-cls 0 --dry-run | grep -E "DRY RUN|REFUSE"

# RN13. pack (the large sample files left out); then upload linddupN_results.tar.gz
cd /davinci-1/home/ldellamea/runs/linddupN && tar -czf ~/linddupN_results.tar.gz --exclude='*_sim.npz' --exclude='*_real.npz' --exclude='look_sample_s*.npz' evaluation_rec first_look A1/linddup_best/BEST_FIT_COMPLETE.json A1/linddup_best/ensemble_nll.json && ls -la ~/linddupN_results.tar.gz
```

What the comparison reads, against A1:

- **Calibration:** coverage, SBC and TARP.
- **Accuracy:** NLL and contraction per axis.
- **The gate:** which windows of the recordings resemble the simulations.
- **The posteriors per well, and J and S.**

Expect lower contraction on the parameters that mainly set the firing
rate: the normalised windows no longer carry the rate `[reasoning]`.

