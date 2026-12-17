# HANDOFF 2026-12-16 -- SBI -> Google-credits thread: davinci timings and search traces for v8 (reply to the handoff of 2026-12-13)

| Date | Change |
|---|---|
| 2026-12-17 | v3. The runs are done and the final harvest is in (kit e5cf7d4, 0 reader errors): sec. 7, the measured results, added; the full table and the trace files are in `docs/project/gcredits_results/`. G5's environment corrected to `sbi_export` (D-298). LindDUPCoarse's records were deleted before any was kept: its rows are not recorded. One open point: the finalist's own score is far better than its five seed repeats (sec. 7). |
| 2026-12-16 | v2. The kit is built, gated and checked (final check by an independent Opus tester in two rounds, each PASS WITH ISSUES with no blocker or major finding, every finding settled), and pushed: `sci/gcredits` 60c6c0f. Sec. 5, the davinci run sheet, added. Changed on the way, by the orchestrator: G6's bank cost from every task's completion marker and G5's runs in `brian_env` (D-295); per-pass quantities over the passes made (D-296); the sigma repeats carry no `--device` (the search's runner has none). Sec. 1 (G3, G5, G6) and sec. 4 updated; sources renumbered to sec. 6. |
| 2026-12-16 | v1. Written by the SBI timings chat. The items the code and the earlier records answer (G4 in part, G8's formats, G9, G10, sigma_seed); where every other item comes from; the keep step for LindDUPCoarse's records before D-293's deletion; the kit being built (`sci/gcredits`, D-294). No davinci number of the new runs yet. |

Tags: `[CODE <branch> <commit>]` read in the code; `[DOC <file>]` a document on `main`; `[CLUSTER <date>]` a davinci output the user pasted; `[calc]` arithmetic run in this chat on the numbers it names; `[past chat]` a value transcribed in an earlier chat from a paste of the user's, not re-read on davinci here. Decisions: D-294 (this work), D-295 and D-296 (the orchestrator's changes to it), D-293 (LindDUPCoarse stopped, to be deleted), D-149 (the search ranks on the report split), D-088/D-089 (split 85/10/5 by donor; the members share one split), D-136 (ddof 1), in `docs/project/SBI_decisions_and_ideas_log.md`.

The request (the Google-credits thread's handoff of 2026-12-13, uploaded by the user, not in this repository) asks for G0-G10 in one table: quantity, value with unit, job id or file, code commit, date; "not measured" rather than an estimate.

## 1. Where each item stands

| # | Item | Answer | How |
|---|---|---|---|
| G0 | search traces, the rule, sigma_trial, sigma_seed | sigma_seed now (sec. 2); traces and the rule from the harvest; sigma_trial from five new runs | harvest (read-only) + runs `sigma_seed1..5` |
| G1 | the 5 best A1 configurations | from the A1 ledger (the search ended 2026-12-03, `SEARCH_COMPLETE.json`) | harvest -> `top5_A1.json` |
| G2 | one trial at N ~ 200,000, one A100, 12/24/48 cores | new runs `g2_c12`, `g2_c24`, `g2_c48`, plus `g2_c12_mem` (training set in memory) | runs |
| G3 | one ensemble member: passes before early stopping, wall time per pass | existing: the 10 A1 members (CPU, 48 cores, full bank) and LindDUPCoarse's 8 members (one A100, 8 cores, with GPU logs); new: `g3_c12` at N ~ 200,000. Passes run = epochs run x passes / epochs, and wall per pass divides by them (D-296) | harvest + run |
| G4 | memory | in part now (sec. 2); host memory at N ~ 200,000 streamed and in memory from the G2 runs | runs |
| G5 | re-detection per 180-s simulation, one core | existing: LindDUP's S2 (9 electrodes) and LindDUPCoarse's (1 electrode); new: `g5` at 1, 9, 16, 25, 64 electrodes, in `brian_env`, the environment the re-detections run in (D-295). **12 electrodes: not measurable** with today's virtual MEA, which builds square grids only (`[CODE ANN 01ca0cc] hpc/MEA Traces/mea_probe.py`); 9 and 16 bracket it | harvest + run |
| G6 | bank build: core-seconds per window, one bank check | LindDUP's and LindDUPCoarse's banks: each task's completion marker (`tasks/task_<iiii>.json`: finished - started, rows read and kept), the task log only for a task without one (D-295); per window read and per window kept; the verification job | harvest |
| G7 | posterior sampling and evaluation of a 10-member ensemble | LindDUP A1's recordings evaluation (2026-12-04: `REC SAMPLE OK ... 1159 s` on a 48-core job, 298 simulated draw rows and 1,620 real windows at n_post 1,000, M = 10 `[DOC HANDOFF_2026-12-04_linddup_A1_results_commentary.md]`); cput and peak memory from PBS's record while it is kept | harvest `--qstat` |
| G8 | real-arm extraction, core-hours and peak memory; formats | formats now (sec. 2); the 12-electrode multiwell case = LindDUPCoarse's extraction (8 wells, 600 s, 10 kHz, sparse peak trains); the high-density case = new run `g8_hd` (one DUP15HD well) | harvest + run |
| G9 | search code: extension; seed repeats | now (sec. 2) | code |
| G10 | report format | now (sec. 2) | code |

## 2. The rows answered now

| Item | Quantity | Value | Unit | Source | Commit | Date |
|---|---|---|---|---|---|---|
| G0 | sigma_seed, A1 ensemble: SD (ddof 1) over the 10 members of the report-split NLL, best-fit length (40 passes max, patience 10), split seed 1 | 0.0673 (members -6.264 to -6.055, mean -6.149) | nats per window | `runs/linddup/A1/linddup_best/BEST_FIT_COMPLETE.json` `[past chat: the LindDUP chat, 2026-12-04, from the user's paste of 09:07]`; SD `[calc]`; the harvest re-reads the member records | davinci's `sci/pipeline` checkout (not recorded here) | 2026-12-04 |
| G0 | sigma_trial | not measured: the search trains each configuration once, with seed 0 `[CODE sci/pipeline b4584cf npe_tune_joint.py propose]`; runs `sigma_seed1..5` measure it | nats per window | -- | -- | -- |
| G4 | largest batch on one A100 40 GB (costliest A1 configuration, NPE term) | 512 fits (27.1 GiB peak allocated, 28.7 reserved); 1,024 out of memory. A linear fit of the two peaks (0.0521 GiB per window + 0.40 GiB) puts the limit near 750 windows: extrapolated, not measured | windows | `[DOC HANDOFF_2026-11-27_SBI_GPU_check_results.md]` | `sci/device` 8607e5c | 2026-11-27 |
| G4 | training set held in memory or streamed | streamed: a rolling buffer of 4 shards (`loader.buffer_shards 4`) in every search and best fit; `--buffer-shards 0` holds the whole set | -- | `hpc/pipeline/projects/linddup/linddup.json`; `hpc/joint/stage3/run_joint_arms.py` | `sci/pipeline` b4584cf | -- |
| G4 | host memory of a streamed GPU run | 3.2-3.6 in the GPU probes (full bank, batch 256-512); it barely grows with N (only the per-row small arrays are held for every row) | GiB | `[DOC HANDOFF_2026-11-27_SBI_GPU_check_results.md]` (`maxrss_gb` there is ru_maxrss / 1024^2, i.e. GiB) | `sci/device` 8607e5c | 2026-11-27 |
| G4 | float32 windows (18,000 samples) held in memory | 13.41 at N = 200,000; 14.08 at 210,000; 20.12 at 300,000 (14.40, 15.12, 21.60 GB) | GiB | N x 18,000 x 4 bytes `[calc]`; the loading overhead is what `g2_c12_mem` measures | -- | 2026-12-16 |
| G8 | formats the extractor reads today | per-electrode spike trains in MATLAB `.mat` only: 3Brain's dense raster export (`ptrain_format raster`) or SpyCode-style sparse peak trains (`sparse_peaks`; Giulia's MCS recordings, LindDUPCoarse's 24-well plates). No reader for MCS HDF5, Axion `.raw`/`.spk` or 3Brain `.brw`: spike detection happens before the extractor. So the known-answer plates are read without new code only as such `.mat` files | -- | Sbi-extractor `extractor/channel_subset_extraction.py`, `EXTRACTOR_USAGE.md` sec. 15; `extractor/extraction_flags_linddupcoarse.sh` | Sbi-extractor `sci/coarse` 220d97f | -- |
| G9 | extend a finished search by more guided rounds | not through the pipeline: the stage is done while `SEARCH_COMPLETE.json` exists, and a restart whose rounds file records `ended_by` only rewrites it; raising `gp_rounds` changes neither. Yes through the tuner: `npe_tune_joint.py propose` refits the GP on every completed, untagged ledger record and writes the next round; `evaluate --pending-id` runs it; the pipeline's rounds file and best fit would not see those trials | -- | `hpc/pipeline/stages/search.py` (`start`, `_finish`), `hpc/pipeline/stages/__init__.py` (artefact of record), `hpc/joint/stage4/npe_tune_joint.py` (`cmd_propose`, `cmd_evaluate`) | `sci/pipeline` b4584cf | -- |
| G9 | retrain one configuration at trial length with new seeds on demand | yes: `npe_tune_joint.py evaluate --config-json <cfg> --seed k --split-seed 0 --tag <name>`. `--split-seed 0` is needed: the runner's split seed defaults to `--seed`, and the trials ran with seed 0 and no split seed, so `--seed k` alone redraws the donor split. A tagged record never enters the GP | -- | `npe_tune_joint.py` (`load_observations`, `build_argv`); `run_joint_arms.py` (`split_seed = args.seed if args.split_seed is None`) | `sci/pipeline` b4584cf | -- |
| G10 | per-window posterior medians with well and plate labels | yes for well and batch, in the unit box: `metrics/<ensemble>_<bank>.npz` holds per window and axis `mhat`, `sigma`, `q05`, `q50`, `q95`, with `well`, `batch`, `subregion`, `window_idx`, `cls`, `donor`, `rep_group`. No plate label (a plate exists only where a cohort's batch is one; the cohort map could carry it); no physical units per window (they are written per well, the first look's `posterior_wells.csv`) | -- | `hpc/pipeline/evaluation/ev_rec_metrics.py` (`window_summary`, `_bank_metrics`) | `sci/tool` 54a74ad | -- |

Corrections to the chat's first answer of 2026-12-16: it called LindDUPCoarse's recordings "MCS"; the log records them as 24-well plates with 12 electrodes per well at 10 kHz (D-267, the user's quote) and the extractor reads them as SpyCode-style sparse peak trains (`extraction_flags_linddupcoarse.sh`); the maker is not recorded anywhere read here.

## 3. Before LindDUPCoarse is deleted (D-293): keep its records

Three of the harvest's sources are in LindDUPCoarse's folders: the only whole GPU training with a GPU log (G3), the 12-electrode extraction (G8) and a second bank build and re-detection (G5, G6). D-293 deletes that line; nothing is deleted yet at this writing. Either the harvest reads them first, or the small text records are kept as tarballs (read-only on the data; writes two files in `~`):

```bash
cd /davinci-1/home/ldellamea && find pipeline/linddupcoarse runs/linddupcoarse banks/linddupcoarse_sim banks/linddupcoarse_real ANN/MEA_analysis/mea_out_linddupcoarse_lcdup15 LindDUP12Electrodes/extracted_linddupcoarse -maxdepth 4 -type f \( -name '*.json' -o -name '*.log' -o -name '*.csv' -o -name '*.argv' -o -name '*.sha256' \) -size -20M 2>/dev/null > ~/gcredits_keep_lc.txt; wc -l < ~/gcredits_keep_lc.txt; tar -czf ~/gcredits_keep_linddupcoarse.tgz -T ~/gcredits_keep_lc.txt && ls -la ~/gcredits_keep_linddupcoarse.tgz
```

The bank's task logs and the re-detection's plan live in the Sbi-extractor checkout; keep them too (a second tarball):

```bash
cd /davinci-1/home/ldellamea && find repos/Sbi-extractor/export_windows/linddupcoarse repos/Sbi-extractor/sim_reextract/linddupcoarse -maxdepth 3 -type f \( -name '*.json' -o -name '*.log' -o -name '*.tsv' -o -name '*.sha256' \) -size -20M 2>/dev/null > ~/gcredits_keep_lc2.txt; wc -l < ~/gcredits_keep_lc2.txt; tar -czf ~/gcredits_keep_linddupcoarse_2.tgz -T ~/gcredits_keep_lc2.txt && ls -la ~/gcredits_keep_linddupcoarse_2.tgz
```

Pass: each prints a count above zero, then its tarball. After the deletion the harvest reads them from `keep_root` once extracted (`gc_davinci.json`; paths relative to the home folder):

```bash
mkdir -p ~/gcredits/keep && tar -xzf ~/gcredits_keep_linddupcoarse.tgz -C ~/gcredits/keep && tar -xzf ~/gcredits_keep_linddupcoarse_2.tgz -C ~/gcredits/keep && ls ~/gcredits/keep
```

PBS's own records (`qstat -x -f`) do not depend on the folders; they last as long as davinci keeps finished jobs (a site setting, not read here).

## 4. The kit

- Branch `sci/gcredits` of SBI (60c6c0f, pushed), from `sci/coarse` e27548b (the runner with `--device`, block 39; D-292's fix). Contract: `specs/GCREDITS_TIMINGS.md` (v1.7: amendments 1-7). Code: `hpc/gcredits/` -- `harvest.py` (entry point), `gc_common.py`, `gc_davinci.json` (every path and setting), `traces.py` (H1), `records.py` (H2), `timed_run.py` (T), `make_runs.py`, `gc_measure.py`, `runs_summary.py`, `jobs/launch_runs.sh` (K), `jobs/cluster_checks.sh`.
- Checks: each block's smoke test, by its implementer and again here after the merge, on Python 3.13 (torch: the real runner on a toy bank) and 3.8 (the contract's floor): all pass. The final check by an independent Opus tester: round 1 (full mode, at df69813): PASS WITH ISSUES, no BLOCKER or MAJOR; 4 MINOR and 3 NOTE findings (the harvest's error path, the check script's bytecode, a config root with a trailing slash, a missing `epoch` field, multi-chunk `select`, a hand-written median) and 8 gaps in the contract, settled by amendment 6. Round 2 (incremental, at ceb6859): F1-F7 fixed, 1 MINOR and 2 NOTE left in the harvest's error path, settled by amendment 7; the tester's own tests then pass at 60c6c0f (84 pass, 1 skip: the real runner without torch, which passes where torch is). Reports: `specs/test_reports/gcredits/2026-12-16_1555_full.md` and `2026-12-16_1713_incremental.md`. The tester's spec tests are not in the kit yet.
- G0's conventions (D-294 (4)): l(tau) = the best epoch's selection-split NLL (`val_npe` in the runner record's `history`), with the report-split `L` (the search's own ranking) beside it; t counts every trial by round, failed ones included; the rule L*(t - 20) - L*(t) < sigma read at the ends of complete rounds from t = 70, with v8's checkpoint t = 100 and the first round end >= 100 where it holds.
- The sigma repeats run on the runner their ledger record names (`~/SBI`'s, the search's), with no `--device`: that runner (SBI `sci/pipeline` b4584cf) declares none and runs on the CPU only; the GPU runs use the kit's clone (`~/SBI_gcredits`). Step 4 of the run sheet prints the search checkout's HEAD and its moves since 2026-11-20, so that the repeats are known to run on the search's code.
- Not measurable here, as in v1: G5 at 12 electrodes (square grids only); readers for MCS HDF5 and Axion files (none exist).

## 5. Run sheet (davinci, login node)

Every command below is one line: paste it whole. Steps 2-6 run nothing on a compute node and change nothing outside `~/gcredits/` (and `~/SBI_gcredits/`, the kit's own clone). Before step 3, if LindDUPCoarse's folders may be deleted soon (D-293), run sec. 3's keep step first.

**1. The kit, once** (a clone of `sci/gcredits` beside `~/SBI`, through the same remote):

```bash
cd ~ && git clone --branch sci/gcredits --single-branch "$(git -C ~/SBI remote get-url origin)" SBI_gcredits && git -C ~/SBI_gcredits log -1 --format='%h %s'
```

Pass: it prints `60c6c0f` and the commit's subject. If `~/SBI_gcredits` already exists: `git -C ~/SBI_gcredits pull --ff-only && git -C ~/SBI_gcredits log -1 --format='%h %s'`, same pass line.

**2. The kit's checks** (line endings, ASCII, compile, the kit's own tests; a minute or two; fake PBS commands only, nothing submitted):

```bash
conda activate sbi_env && bash ~/SBI_gcredits/hpc/gcredits/jobs/cluster_checks.sh
```

Pass: the last line is `CLUSTER CHECKS OK`, after five test lines that each say `exit 0` (`test_gc_common.py: ... ALL GC_COMMON CHECKS PASSED`, then `test_smoke_make_runs.py`, `test_smoke_records.py`, `test_smoke_timed_run.py`, `test_smoke_traces.py`, each `-- <n> pass, 0 fail, 0 error, 0 todo, <m> skip`). Anything else: paste the whole output here, and stop.

**3. The first harvest, today or tomorrow** (read-only; `--qstat` asks PBS for the finished jobs it still keeps, among them the 2026-12-04 evaluation and the best fits' members, which PBS forgets after a time the site sets):

```bash
python3 ~/SBI_gcredits/hpc/gcredits/harvest.py --qstat --out ~/gcredits/harvest_2026-12-16
```

Pass: the last line is `HARVEST OK: <n> row(s), <m> not recorded; wrote /davinci-1/home/ldellamea/gcredits/harvest_2026-12-16` (`with <k> error(s)` before the semicolon means a reader failed; the reason is in that folder's `harvest.json`: go on, and send it with the rest). The folder holds `traces_A1.csv`, `traces_A2.csv`, `traces_A5.csv`, `top5_A1.json`, `harvest.json` and `REPLY_TABLE.md` (G0-G10 in order, then SIGMA rows, the seed repeats' status, and ERR rows, one per reader that failed).

**4. The cluster facts** (read-only: `pbsnodes`, `qmgr`, the sources, the checkouts):

```bash
bash ~/SBI_gcredits/hpc/gcredits/jobs/launch_runs.sh check
```

Pass: the last line is `CHECK OK`. Read two parts of its output before going on:
- under "GPU nodes", the `ncpus` of each node: if no GPU node has 48, `g2_c48` can never start; tell me.
- the section "sigma runs' source checkout": the five repeats run on the runner that ran the A1 search (`~/SBI`'s). If its "HEAD moves" list a move dated after 2026-12-03 03:55 (the search's end), or "changed" is not 0, paste that section here before step 7: the repeats would run on other code than the search's.

**5. The run folders** (writes `~/gcredits/subset_200000/`, links to the first shards of `banks/linddup_sim` until 200,000 windows, and `~/gcredits/runs/<name>/run.argv`, `run.json`; submits nothing):

```bash
bash ~/SBI_gcredits/hpc/gcredits/jobs/launch_runs.sh plan
```

Pass: `PLAN OK: 12 run(s)`.

**6. The dry run** (prints the twelve qsub lines; submits nothing):

```bash
DRYRUN=1 bash ~/SBI_gcredits/hpc/gcredits/jobs/launch_runs.sh submit
```

Pass: twelve `DRYRUN <name>: qsub ...` lines, then `DRYRUN: 12 run(s) printed, 0 refused; nothing submitted`. The backslashes before the commas of `-v MODE=argv\,ENV_NAME=...` are the shell's quoting of the printed line (`printf %q`), not part of what is submitted. What they should show: `g2_c12`, `g2_c24`, `g2_c48`, `g2_c12_mem` and `g3_c12` with `-q gpu` and `select=1:ncpus=<12, 24 or 48>:ngpus=1:mem=120gb`; `sigma_seed1` ... `sigma_seed5` with `-q intel` and `select=1:ncpus=48:mem=160gb`, `walltime=120:00:00`; `g5` and `g8_hd` with `-q cpu` and `select=1:ncpus=1`; `g5` with `ENV_NAME=brian_env`.

**7. Stage A: four runs that show quickly whether everything works**:

```bash
bash ~/SBI_gcredits/hpc/gcredits/jobs/launch_runs.sh submit g2_c12 g5 g8_hd sigma_seed1
```

Pass: four `SUBMITTED <name> <job id>` lines, then `SUBMIT: 4 run(s) submitted, 0 refused`. Ten minutes after `sigma_seed1` starts, `qstat -x <its job id>` still shows it `R` (a runner that refuses its arguments ends within seconds). Each run's log is written when it ends: its last line, `tail -n 1 ~/gcredits/runs/<name>/run.log`, must be `DEVICE_CHECK EXIT: 0`. `g2_c12` takes about 1-2 h and leaves `~/gcredits/runs/g2_c12/timing.json` `[estimate: v8's u at N = 200,000]`.

**8. Stage B, once `g2_c12`'s log ends with `DEVICE_CHECK EXIT: 0`**:

```bash
bash ~/SBI_gcredits/hpc/gcredits/jobs/launch_runs.sh submit g2_c24 g2_c48 g2_c12_mem g3_c12 sigma_seed2 sigma_seed3 sigma_seed4 sigma_seed5
```

Pass: eight `SUBMITTED` lines and `SUBMIT: 8 run(s) submitted, 0 refused`. A run is never submitted twice: a folder that already holds a log or a `run.jobid` is refused.

**9. The final harvest, when every run has ended** (the five repeats take about 4 h each on 48 cores once they start `[estimate: the A1 trials' recorded length]`; `g3_c12` up to about 6 h):

```bash
python3 ~/SBI_gcredits/hpc/gcredits/harvest.py --qstat --out ~/gcredits/harvest_final && tar -czf ~/gcredits_harvest.tgz -C ~/gcredits harvest_2026-12-16 harvest_final && ls -la ~/gcredits_harvest.tgz
```

Pass: `HARVEST OK: ...; wrote /davinci-1/home/ldellamea/gcredits/harvest_final`, then the tarball's listing. Upload `gcredits_harvest.tgz` to the SBI timings chat (a binary transfer, e.g. MobaXterm's file browser). From it the reply table is filled, every value traced to its file or job id, and the rule's t recomputed by hand on A1; the two harvests are combined where PBS forgot a job between them.

## 6. Sources

- Code: SBI `sci/gcredits` 60c6c0f (the kit, `specs/GCREDITS_TIMINGS.md`); SBI `sci/pipeline` b4584cf (`hpc/pipeline/stages/search.py`, `stages/__init__.py`, `stages/best_fit.py`, `hpc/joint/stage4/npe_tune_joint.py`, `hpc/joint/stage3/run_joint_arms.py`, `hpc/joint/stage2/joint_train.py`, `projects/linddup/linddup.json`); `sci/coarse` e27548b (`hpc/joint/stage3/jobs/device_check.pbs`, `stages/best_fit.py` block 77, `projects/linddupcoarse/linddupcoarse.json`); `sci/tool` 54a74ad (`hpc/pipeline/evaluation/ev_rec_metrics.py`, `ev_rec_sample.py`); Sbi-extractor `sci/coarse` 220d97f (`extractor/`, `sim_reextract/`, `export_windows/`); Astro-Neuron-Network 01ca0cc (`hpc/MEA Traces/mea_probe.py`, `process_campaign.py`, `submit_mea_array.sh`); Sbi-extractor 220d97f also `export_windows/bank_export.py`, `bank_gate.py`, `bank_task.py` (D-295).
- Documents on `main`: `HANDOFF_2026-11-27_SBI_GPU_check_results.md`, `HANDOFF_2026-11-17_linddup_lcdup15_three_arms.md` (v33), `HANDOFF_2026-12-04_linddup_A1_results_commentary.md`; the decision log (D-088, D-089, D-136, D-149, D-171, D-185, D-267, D-290, D-293, D-294, D-295, D-296).
- Past chat: the 10 members' `L` values, transcribed in the LindDUP chat of 2026-12-04 from the user's paste of `BEST_FIT_COMPLETE.json`.

## 7. Results (final harvest, 2026-12-17 14:23; `[CLUSTER]`, read from `harvest_final/harvest.json`)

Full table (361 rows; quantity, value, unit, job id or file, commit, date): `docs/project/gcredits_results/REPLY_TABLE.md`. Traces: `traces_A1.csv`, `traces_A2.csv`, `traces_A5.csv`; the five best A1 configurations: `top5_A1.json`, same folder. All 12 runs ended with exit 0; `g5`'s first attempt (job 2125798, `brian_env`) failed and was rerun (job 2125818, `sbi_export`). N = 204,620 windows (whole shards until >= 200,000); n_train 173,963, n_sel 20,569.

| Item | Quantity | Value | Job or file |
|---|---|---|---|
| G0 | sigma_trial, selection split (SD, ddof 1, 5 seed repeats of 8c07ad448fc3) | 0.0743 nats/window | jobs 2125800, 2125807-2125810 |
| G0 | sigma_trial, report split | 0.1099 nats/window | same |
| G0 | sigma_seed (10 A1 members, report split) | 0.0673 nats/window | `runs/linddup/A1/linddup_best` |
| G0 | A1: first round end t with L*(t-20) - L*(t) < sigma_trial (sel), either split's trace | t = 110 (not at t = 100: the drop there is 0.093 sel, 0.082 rep) | `traces_A1.csv`; recomputed by hand from the CSV |
| G0 | A2, A5 | no candidate: 60 trials each, stopped by hand | `traces_A2.csv`, `traces_A5.csv` |
| G0 | A1 trial wall time on 48 intel cores, full bank | median 3.11 h (2.20-26.69) | `state.json` |
| G1 | rank 1 by report-split score | 8c07ad448fc3, the search's finalist | `top5_A1.json` |
| G2 | one trial, 12 cores, streamed | 1.049 h; scoring 49.7 % of train_joint; GPU util mean 35 %; u_N 8.54e-7 GPU-h/window/pass | 2125797 |
| G2 | 24 cores, streamed | 0.971 h; scoring 48.7 %; util mean 40 %; u_N 7.91e-7 | 2125803 |
| G2 | 48 cores, streamed | 0.968 h; scoring 48.6 %; util mean 39 %; u_N 7.88e-7 | 2125804 |
| G2 | 12 cores, in memory | 0.419 h; scoring 9.6 %; util mean 89 %, median 98 %; u_N 3.41e-7 | 2125805 |
| G2, G4 | peak GPU memory (batch 512) | 27.2 GiB allocated; 28.7 reserved streamed, 38.2 reserved in memory | same |
| G4 | peak host memory | 4.2 GiB streamed; 31.5 GiB in memory | 2125797, 2125805 |
| G3 | new member (seed 1, 12 cores, one A100, streamed) | 31 of 40 passes before early stopping (best epoch 20); 224.9 s per pass; 1.94 h; GPU peak 3.0 GiB | 2125806 |
| G3 | existing member seed 1 (48 CPU cores, full bank) | 13.6 h; 1,225 s per pass | `state.json` |
| G5 | re-detection, one core, s per 180-s simulation at 1 / 9 / 16 / 25 / 64 electrodes | 3.3 / 11.2 / 17.2 / 25.0 / 54.8 (20 simulations each) | 2125818 |
| G5 | 12 electrodes | not measured (square grids only) | |
| G6 | bank build (LindDUP, 189 tasks) | 0.0163 s per window read; cores per task not recorded (PBS forgot job 2100116), so core-seconds not recorded | bank markers |
| G6 | one bank check | 32 s on 8 cores | `state.json` |
| G7 | sampling, 10 members, n_post 1000, 1,620 recorded windows | 1,159 s on a 48-core job | `evaluation_rec` |
| G8 | high-density recording (2,292 electrodes, 1,200 s), one core | 137.6 s wall, 131.8 core-s, 0.19 GiB | 2125799 |
| G8 | 10-min 12-electrode multiwell recording | not measured (LindDUPCoarse's records deleted before the harvest) | |

Not recorded, for good: LindDUPCoarse's GPU members, extraction, bank and re-detection (folders deleted, keep tarball empty); cput and peak memory of the existing A1 members and of the evaluation, and the bank array's cores (PBS no longer knows the early-December jobs).

**Open point `[own reasoning]`.** The finalist's own trial (seed 0) scored -4.984 on the selection split and -5.082 on the report split; its five repeats (seeds 1-5, same configuration, same split seed 0, the search's runner) average -4.650 and -4.669, with SD 0.074 and 0.110. Seed 0 is thus about 4.5 SD (sel) and 3.8 SD (rep) better than the repeats' mean. Two readings, not separated by these data: the search picked the luckiest of 250 noisy trials (selection bias), or the repeats differ from the original run in something besides the seed. A sixth run with seed 0 would separate them: reproducing -4.98 means selection; not reproducing it means a difference to find. Not run.

