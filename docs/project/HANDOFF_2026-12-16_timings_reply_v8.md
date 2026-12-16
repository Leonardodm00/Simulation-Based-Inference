# HANDOFF 2026-12-16 -- SBI -> Google-credits thread: davinci timings and search traces for v8 (reply to the handoff of 2026-12-13)

| Date | Change |
|---|---|
| 2026-12-16 | v1. Written by the SBI timings chat. The items the code and the earlier records answer (G4 in part, G8's formats, G9, G10, sigma_seed); where every other item comes from; the keep step for LindDUPCoarse's records before D-293's deletion; the kit being built (`sci/gcredits`, D-294). No davinci number of the new runs yet. |

Tags: `[CODE <branch> <commit>]` read in the code; `[DOC <file>]` a document on `main`; `[CLUSTER <date>]` a davinci output the user pasted; `[calc]` arithmetic run in this chat on the numbers it names; `[past chat]` a value transcribed in an earlier chat from a paste of the user's, not re-read on davinci here. Decisions: D-294 (this work), D-293 (LindDUPCoarse stopped, to be deleted), D-149 (the search ranks on the report split), D-088/D-089 (split 85/10/5 by donor; the members share one split), D-136 (ddof 1), in `docs/project/SBI_decisions_and_ideas_log.md`.

The request (the Google-credits thread's handoff of 2026-12-13, uploaded by the user, not in this repository) asks for G0-G10 in one table: quantity, value with unit, job id or file, code commit, date; "not measured" rather than an estimate.

## 1. Where each item stands

| # | Item | Answer | How |
|---|---|---|---|
| G0 | search traces, the rule, sigma_trial, sigma_seed | sigma_seed now (sec. 2); traces and the rule from the harvest; sigma_trial from five new runs | harvest (read-only) + runs `sigma_seed1..5` |
| G1 | the 5 best A1 configurations | from the A1 ledger (the search ended 2026-12-03, `SEARCH_COMPLETE.json`) | harvest -> `top5_A1.json` |
| G2 | one trial at N ~ 200,000, one A100, 12/24/48 cores | new runs `g2_c12`, `g2_c24`, `g2_c48`, plus `g2_c12_mem` (training set in memory) | runs |
| G3 | one ensemble member: passes before early stopping, wall time per pass | existing: the 10 A1 members (CPU, 48 cores, full bank) and LindDUPCoarse's 8 members (one A100, 8 cores, with GPU logs); new: `g3_c12` at N ~ 200,000 | harvest + run |
| G4 | memory | in part now (sec. 2); host memory at N ~ 200,000 streamed and in memory from the G2 runs | runs |
| G5 | re-detection per 180-s simulation, one core | existing: LindDUP's S2 (9 electrodes) and LindDUPCoarse's (1 electrode); new: `g5` at 1, 9, 16, 25, 64 electrodes. **12 electrodes: not measurable** with today's virtual MEA, which builds square grids only (`[CODE ANN 01ca0cc] hpc/MEA Traces/mea_probe.py`); 9 and 16 bracket it | harvest + run |
| G6 | bank build: core-seconds per window, one bank check | LindDUP's and LindDUPCoarse's bank task logs and verification jobs | harvest |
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

## 4. The kit (being built)

- Branch `sci/gcredits` of SBI, from `sci/coarse` e27548b (the runner with `--device`, block 39; D-292's fix). Contract: `specs/GCREDITS_TIMINGS.md` (75edbef). Code: `hpc/gcredits/` -- `harvest.py` (entry point), `gc_common.py`, `gc_davinci.json` (every path and setting), `traces.py` (H1), `records.py` (H2), `timed_run.py` (T), `make_runs.py`, `gc_measure.py`, `runs_summary.py`, `jobs/launch_runs.sh` (K).
- G0's conventions (D-294 (4)): l(tau) = the best epoch's selection-split NLL (`val_npe` in the runner record's `history`), with the report-split `L` (the search's own ranking) beside it; t counts every trial by round, failed ones included; the rule L*(t - 20) - L*(t) < sigma read at the ends of complete rounds from t = 70, with v8's checkpoint t = 100 and the first round end >= 100 where it holds.
- The run sheet (davinci commands with their pass lines) is added here once the kit has passed its independent check and is pushed.

## 5. Sources

- Code: SBI `sci/pipeline` b4584cf (`hpc/pipeline/stages/search.py`, `stages/__init__.py`, `stages/best_fit.py`, `hpc/joint/stage4/npe_tune_joint.py`, `hpc/joint/stage3/run_joint_arms.py`, `hpc/joint/stage2/joint_train.py`, `projects/linddup/linddup.json`); `sci/coarse` e27548b (`hpc/joint/stage3/jobs/device_check.pbs`, `stages/best_fit.py` block 77, `projects/linddupcoarse/linddupcoarse.json`); `sci/tool` 54a74ad (`hpc/pipeline/evaluation/ev_rec_metrics.py`, `ev_rec_sample.py`); Sbi-extractor `sci/coarse` 220d97f (`extractor/`, `sim_reextract/`, `export_windows/`); Astro-Neuron-Network 01ca0cc (`hpc/MEA Traces/mea_probe.py`, `process_campaign.py`).
- Documents on `main`: `HANDOFF_2026-11-27_SBI_GPU_check_results.md`, `HANDOFF_2026-11-17_linddup_lcdup15_three_arms.md` (v33), `HANDOFF_2026-12-04_linddup_A1_results_commentary.md`; the decision log (D-088, D-089, D-136, D-149, D-171, D-185, D-267, D-290, D-293, D-294).
- Past chat: the 10 members' `L` values, transcribed in the LindDUP chat of 2026-12-04 from the user's paste of `BEST_FIT_COMPLETE.json`.
