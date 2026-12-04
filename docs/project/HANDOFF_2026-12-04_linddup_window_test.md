# HANDOFF 2026-12-04 -- LindDUP window test: uniform 3x3 patches, per-electrode equalisation (D-257): the code, and the steps on davinci

| Date | Change |
|---|---|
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
# WT0. checkout; pass: `git status --short` printed nothing BEFORE the fetch, and the log line is 7a99dee (or later)
cd ~/SBI_look && git status --short | head -5 && git fetch origin sci/window_test && git checkout sci/window_test && git pull --ff-only && git log -1 --oneline

# WT1. bytes and syntax; pass: "OK: 5 files ASCII, LF" and "COMPILE OK"
cd ~/SBI_look && python3 -c "import glob; fs=glob.glob('hpc/pipeline/projects/linddup/window_test/*.py'); bad=[f for f in fs if any(b>127 for b in open(f,'rb').read()) or b'\r' in open(f,'rb').read()]; print('BAD', bad) if bad else print('OK: %d files ASCII, LF' % len(fs))" && python3 -m py_compile hpc/pipeline/projects/linddup/window_test/*.py && echo COMPILE OK

# WT2. inputs; pass: the first two paths printed, then shard files of the simulated bank; if A1_A1_sim.npz is missing, send the listing of its folder instead
ls /davinci-1/home/ldellamea/repos/Sbi-extractor/export_windows/cohort_map.py /davinci-1/home/ldellamea/runs/linddup/evaluation_rec/samples/A1_A1_sim.npz && ls /davinci-1/home/ldellamea/banks/linddup_sim | head -3

# WT3. the bank job, dry run (env sbi_export); pass: one "would be submitted" line naming -q intel, select=1:ncpus=48:mem=96gb, walltime=06:00:00, ENV_NAME=sbi_export, eval_run.pbs; a "command:" line with --ncpus 48 and --check-against; last line "WT BANK DRY RUN: 1 job would be submitted; nothing written"
cd ~/SBI_look && conda activate sbi_export && python3 hpc/pipeline/projects/linddup/window_test/wt_bank.py --wt-config hpc/pipeline/projects/linddup/window_test/wt_config.json --check-against /davinci-1/home/ldellamea/banks/linddup_real/shard_0000.npz --submit --dry-run

# WT4. submit; pass: "WT BANK SUBMIT OK: job <id>, log /davinci-1/home/ldellamea/runs/linddup/window_test/jobs/logs/wt_bank.log"
cd ~/SBI_look && conda activate sbi_export && python3 hpc/pipeline/projects/linddup/window_test/wt_bank.py --wt-config hpc/pipeline/projects/linddup/window_test/wt_config.json --check-against /davinci-1/home/ldellamea/banks/linddup_real/shard_0000.npz --submit

# WT5. when the job ends; pass: last line "WT BANK OK", and 5 folders each with shard_0000.npz and shard_0000.json
tail -4 /davinci-1/home/ldellamea/runs/linddup/window_test/jobs/logs/wt_bank.log; ls /davinci-1/home/ldellamea/runs/linddup/window_test/banks/*/linddup_real/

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
