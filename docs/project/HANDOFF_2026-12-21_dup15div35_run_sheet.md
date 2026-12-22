# HANDOFF 2026-12-21 -- DUP15 DIV 35: the run sheet

| Date | Change |
|---|---|
| 2026-12-22 | v1.11. D-317: the sets to replay are the 276 windows' own and the 16 wells' (SBI `sci/coarse` 61f6fb0: `replay_levels` ["window", "well"]). To do on davinci: H0 (pull), then H3 with `--force` (the terms exist), H4's pass `292 replay set(s)`. The handoff of the sets is `HANDOFF_2026-12-22_dup15div35_sets_and_replays.md` v2 (sec. 0). The posterior checks' conditional jobs are at 24 cores. |
| 2026-12-22 | v1.10. H0-H4 done (14:05): 62 replay sets (46 regions, 16 wells), 0 of 276 windows flagged by the gate, 4 sets outside n02's own range; the pooled checks passed on the real campaigns. The posterior checks' listing: `PC LIST OK: 338 label(s)`. Next: read the hierarchy's files and the evaluation; the handoff of the sets to the Neuro-astro network; the posterior checks' dry run. |
| 2026-12-22 | v1.9. D-316 built (SBI `sci/coarse` 9016749): the replay mapping takes pooled campaigns (`ann.pooled_roots`: the wider range per axis; reference n02, 38 columns), the hierarchy runs without a control class (`--no-control --hier`). Checked on davinci by the user at 13:19: n02 adds `g_sic` = 40.6; no fixed parameter differs. Sec. 3c: the hierarchy's steps (H1-H4). Independent check running; H3 (the submit) waits for it. |
| 2026-12-22 | v1.8. The boxes read on davinci `[CLUSTER, the user's paste of 13:17: first manifest of each campaign, and look_sample_s0.json]`: n01 has n_dims 37, n02 38 (index 37 added, a log parameter); the 13 free indices are the same. The posterior's box is the union. n02's box equals the union on every axis but U_0_sr (n02 ln range [-4.605, -0.357], n01 [-2.303, 0], union [-4.605, 0]); n01 is narrower on Sigma ([3, 15] against [1, 15]), tauA, Omega_d, g_nmda, delta_gA. Proposed to the user (not decided): n02 as the reference layout, physical values from the pooled box, sets above n02's U_0_sr bound kept and flagged. Asked: the 38th parameter and whether the fixed parameters agree between the campaigns. |
| 2026-12-22 | v1.7. 12:13: the first look's 4 sampling jobs ended (`LOOK SAMPLE OK`, exit 0; first davinci run of `--samples-only`); the evaluation ended about 13:08 (the user's word; its files not yet seen). 13:15 the user asks for the simulations matched to the recordings, as for LindDUP: read as the hierarchy's sets (one vector per region and per well, D-266) and their replays by the Neuro-astro network. Two gaps `[code read]`: `--hier` needs a control class; `look_vectors.ann_columns` refuses shards whose box differs from the campaign's `param_bounds_theta` (linddupn's box is the union of n01's and n02's: D-291 (1)'s replay mapping, never built). The two campaigns' manifests are asked of the user before a design. |
| 2026-12-22 | v1.6. The three-plate build done on davinci `[CLUSTER, the user's paste of 12:04]`: `WT BANK OK`, 16 wells, 276 windows (plate1481 4 wells / 60, plate2013 6 / 108, plate2816 6 / 108; 1481/A2 no region), equal to the first build's rows for these wells; the evaluation's dry run: 2 jobs. Next: D9 (submit), D10 (the first look's samples). |
| 2026-12-22 | v1.5. D-313: plate 2181 left out. Three classes (0 `plate1481`, 1 `plate2013`, 2 `plate2816`), 17 wells. Every path of sec. 3 and 3b changes: extraction root `.../DUP15Div35/extracted_dup15div35_p3`, bank `runs/dup15div35/regions_p3`, evaluation `runs/dup15div35/evaluation_rec_p3`; D2's pass is 17 wells (array 0-16); D7's ceiling 306 rows; D10 4 jobs. The first build's folders stay, unused. Sec. 1's table: read without the row of plate 2181. |
| 2026-12-22 | v1.4. Confirmed: wells A3 and B1 of plates 1481 and 2181 are the same files (`diff -rq`: 0 differ). A1 and A2 to be compared on their common files. The treatment of plate 2181 is open (the user's call). |
| 2026-12-22 | v1.3. D5-D7 done: `WT BANK OK`, 20 wells, 318 windows (1481/A2: no region). Open: 1481 and 2181 give identical counts for wells A3 and B1 -- the files are to be compared (`diff -rq`) before the results are read. Next: D8 (the evaluation's dry run). |
| 2026-12-22 | v1.2. D0-D4 done on davinci: 21 wells x 9 sub-regions = 189 units, manifest sha256 `adbe2f922a0f686d` (11:24); the partial wells extracted. Next: D5 (the bank's dry run). |
| 2026-12-21 | v1.1. The independent check returned (PASS WITH ISSUES, no BLOCKER; D-304): SBI `sci/coarse` is now f3a24e7 (D0b's pass). Steps D5-D10 written (sec. 3b). If D1's rename is skipped, D2 lists 22 wells and D5 refuses. |
| 2026-12-21 | v1. Written by the commentary chat (orchestrator). Steps D0-D4 (the extraction) use existing code and are ready; D5 onward waits for the independent check of SBI `sci/coarse` 0646e1b. Nothing run on davinci yet. |

Decisions: D-302 (a dataset of its own, linddupn's ensemble, no retraining, checks stop at wells), D-303 (a plate is a class; no second download; only `Batch2/1481/ptrain_A1` left out), D-304 (the chain). Tags: `[CLUSTER]` the user's paste; `[SANDBOX]` run in the chat's sandbox.

## 1. The data `[CLUSTER 2026-12-21]`

`/davinci-1/home/ldellamea/DUP15Div35/Dup15 Div35/<Batch>/<plate>/ptrain_<well>/ptrain_<k>.mat`, each `ptrain (12132108, 1) uint8` (LindDUP's format).

| Class | Plate | Batch | Wells (electrode files) |
|---|---|---|---|
| 0 `plate1481` | 1481 | Batch2 | A2 (1040, partial), A3 (2301), B1 (2301), B2 (2300), B3 (2296); A1 left out (101) |
| 1 `plate2181` | 2181 | Batch2 | A1 (1543, partial), A2 (2053, partial), A3 (2301), B1 (2301) |
| 2 `plate2013` | 2013 | Batch3 | A1 (2300), A2 (2294), A3 (2292), B1 (2291), B2 (2292), B3 (2289) |
| 3 `plate2816` | 2816 | Batch3 | A1 (2296), A2 (2299), A3 (2295), B1 (2298), B2 (2296), B3 (2292) |

21 wells. "Partial": files that failed at the OneDrive download (D-302); the regions of those wells are chosen among the electrodes present. Well indices in the bank follow this table's order (0 to 20) `[expected from the lister's order, SANDBOX]`.

## 2. Files

- SBI `sci/coarse`: `hpc/dsn/hpc/Config/config_dup15div35_cohort.davinci.json`; `hpc/pipeline/projects/dup15div35/` (`dup15div35_base.json`, `dup15div35_regions.json`, `dup15div35_recordings_map.csv`, `dup15div35_rec_eval.json`, `dup15div35_look.json`).
- Sbi-extractor `sci/coarse`: `extractor/extraction_flags_dup15div35.sh`.
- Outputs: `/davinci-1/home/ldellamea/DUP15Div35/extracted_dup15div35` (the extraction); `/davinci-1/home/ldellamea/runs/dup15div35/` (`regions/`, `evaluation_rec/`).

## 3. On davinci (login node, one line at a time)

```bash
# D0a. the extractor; pass: e7378de (or later)
cd /davinci-1/home/ldellamea/repos/Sbi-extractor && git pull origin sci/coarse && git log --oneline -1

# D0b. SBI; pass: the head named in the changelog (or later)
cd /davinci-1/home/ldellamea/SBI_coarse && git pull origin sci/coarse && git log --oneline -1

# D1. set the left-out well aside (a rename; nothing is deleted); pass: the listing shows excluded_ptrain_A1 and no ptrain_A1 folder
mv "/davinci-1/home/ldellamea/DUP15Div35/Dup15 Div35/Batch2/1481/ptrain_A1" "/davinci-1/home/ldellamea/DUP15Div35/Dup15 Div35/Batch2/1481/excluded_ptrain_A1" && ls "/davinci-1/home/ldellamea/DUP15Div35/Dup15 Div35/Batch2/1481"

# D2. the extraction's dry run; pass: "# wells        : 17   -> array 0-16" and "(DRYRUN -- nothing was submitted", no ABORT
cd /davinci-1/home/ldellamea/repos/Sbi-extractor/extractor && conda activate sbi_export && SBI_HPC_DIR=/davinci-1/home/ldellamea/SBI_coarse/hpc CONFIG=/davinci-1/home/ldellamea/SBI_coarse/hpc/dsn/hpc/Config/config_dup15div35_cohort.davinci.json COHORT_TAG=dup15div35 DRYRUN=1 bash launch_stage_d.sh /davinci-1/home/ldellamea/DUP15Div35/extracted_dup15div35_p3 2>&1 | tail -n 20

# D3. submit; pass: a line "array : <id>" and no ABORT
cd /davinci-1/home/ldellamea/repos/Sbi-extractor/extractor && conda activate sbi_export && SBI_HPC_DIR=/davinci-1/home/ldellamea/SBI_coarse/hpc CONFIG=/davinci-1/home/ldellamea/SBI_coarse/hpc/dsn/hpc/Config/config_dup15div35_cohort.davinci.json COHORT_TAG=dup15div35 bash launch_stage_d.sh /davinci-1/home/ldellamea/DUP15Div35/extracted_dup15div35_p3 2>&1 | tail -n 6

# D4. when both jobs have ended (21 short jobs, then one); pass: the log's last lines hold a PASS line, and the manifest and its .sha256 are listed
tail -n 6 /davinci-1/home/ldellamea/repos/Sbi-extractor/extractor/out/cohort_manifest_dup15div35.log; ls -l /davinci-1/home/ldellamea/DUP15Div35/extracted_dup15div35_p3/cohort_manifest.json*
```

## 3b. After D4 passed

```bash
# D5. the bank's dry run (env sbi_export); pass: last line "WT BANK DRY RUN: 1 job would be submitted; nothing written"
cd /davinci-1/home/ldellamea/SBI_coarse && conda activate sbi_export && python3 hpc/pipeline/projects/linddup/window_test/wt_bank.py --wt-config hpc/pipeline/projects/dup15div35/dup15div35_regions.json --submit --dry-run | tail -n 3

# D6. submit; pass: "WT BANK SUBMIT OK: job <id>, log /davinci-1/home/ldellamea/runs/dup15div35/regions_p3/jobs/logs/wt_bank.log"
cd /davinci-1/home/ldellamea/SBI_coarse && conda activate sbi_export && python3 hpc/pipeline/projects/linddup/window_test/wt_bank.py --wt-config hpc/pipeline/projects/dup15div35/dup15div35_regions.json --submit | tail -n 2

# D7. when it ends; pass: "WT BANK OK", then the counts (at most 306 rows = 17 wells x 3 regions x 6 windows; wells short of 3 regions or 18 rows listed)
tail -n 2 /davinci-1/home/ldellamea/runs/dup15div35/regions_p3/jobs/logs/wt_bank.log; python3 -c "import json; r=json.load(open('/davinci-1/home/ldellamea/runs/dup15div35/regions_p3/bank_report.json')); print('wells', r['n_wells'], 'rows', r['n_rows'], 'dropped', r['windows_dropped'], 'no region', r['wells_without_patches']); print('per class', r['per_class']); [print(w['well'], w['culture'], 'regions', w['n_patches'], 'rows', w['n_rows'], 'valid', w['n_valid'], 'eligible', w['n_eligible']) for w in r['per_well']]"

# D8. the evaluation's dry run (env sbi_env); pass: "REC EVAL DRY RUN: <n> job(s) would be submitted"
cd /davinci-1/home/ldellamea/SBI_coarse && conda activate sbi_env && python3 hpc/pipeline/evaluation/ev_rec_submit.py --config /davinci-1/home/ldellamea/runs/dup15div35/regions_p3/configs/N/linddupn.json --eval-config hpc/pipeline/projects/dup15div35/dup15div35_rec_eval.json --dry-run | tail -n 4

# D9. submit (the same line without --dry-run); pass: "REC EVAL SUBMIT OK"
cd /davinci-1/home/ldellamea/SBI_coarse && conda activate sbi_env && python3 hpc/pipeline/evaluation/ev_rec_submit.py --config /davinci-1/home/ldellamea/runs/dup15div35/regions_p3/configs/N/linddupn.json --eval-config hpc/pipeline/projects/dup15div35/dup15div35_rec_eval.json | tail -n 3

# D10. the first look's samples: inspect, then the dry run (env sbi_env); pass: "LOOK INSPECT OK" (3 classes, 16 wells), then "LOOK DRY RUN: 4 job(s) would be submitted"
cd /davinci-1/home/ldellamea/SBI_coarse && conda activate sbi_env && python3 hpc/pipeline/projects/linddup/first_look/submit_look.py --config /davinci-1/home/ldellamea/runs/dup15div35/regions_p3/configs/N/linddupn.json --eval-config hpc/pipeline/projects/dup15div35/dup15div35_rec_eval.json --look-config /davinci-1/home/ldellamea/runs/dup15div35/regions_p3/configs/N/look_config.json --inspect | tail -n 30
cd /davinci-1/home/ldellamea/SBI_coarse && conda activate sbi_env && python3 hpc/pipeline/projects/linddup/first_look/submit_look.py --config /davinci-1/home/ldellamea/runs/dup15div35/regions_p3/configs/N/linddupn.json --eval-config hpc/pipeline/projects/dup15div35/dup15div35_rec_eval.json --look-config /davinci-1/home/ldellamea/runs/dup15div35/regions_p3/configs/N/look_config.json --samples-only --dry-run | tail -n 3
```

D10's submit is the last line without `--dry-run`. The posterior checks' configuration is written after D7 (it names the wells that have rows).

## 3c. The parameter sets to replay (D-316), after the evaluation and the samples

The hierarchy is run with the repository's look file (the same `out_root` and `n_shards` as the samples; the pooled campaigns in `ann`), not with `configs/N/look_config.json`.

```bash
# H0. pull; pass: 9016749 (or later)
cd /davinci-1/home/ldellamea/SBI_coarse && git pull origin sci/coarse && git log --oneline -1

# H1. the groups (the top level: wells); pass: "LOOK HIER LIST OK: 16 group(s)"
cd /davinci-1/home/ldellamea/SBI_coarse && conda activate sbi_env && python3 hpc/pipeline/projects/linddup/first_look/look_hier_terms.py --config /davinci-1/home/ldellamea/runs/dup15div35/regions_p3/configs/N/linddupn.json --eval-config hpc/pipeline/projects/dup15div35/dup15div35_rec_eval.json --look-config hpc/pipeline/projects/dup15div35/dup15div35_look.json --list | tail -n 20

# H2. the dry run; pass: "levels region (46) -> well (16)", "no control class", "LOOK HIER DRY RUN: 17 job(s) would be submitted"
cd /davinci-1/home/ldellamea/SBI_coarse && conda activate sbi_env && python3 hpc/pipeline/projects/linddup/first_look/submit_look.py --config /davinci-1/home/ldellamea/runs/dup15div35/regions_p3/configs/N/linddupn.json --eval-config hpc/pipeline/projects/dup15div35/dup15div35_rec_eval.json --look-config hpc/pipeline/projects/dup15div35/dup15div35_look.json --no-control --hier --dry-run 2>&1 | grep -E "REFUSE|hierarchy:|would be sub|DRY RUN" | tail -n 6

# H3. submit (after the independent check): H2's line without --dry-run and without the grep; pass: "LOOK HIER SUBMIT OK: 17 job(s) submitted"

# H4. when the jobs have ended; pass: "LOOK HIER OK: ... replay set(s) ..." and the line "pooled box: reference ...n02, pooled with [...n01]"
tail -n 6 /davinci-1/home/ldellamea/runs/dup15div35/regions_p3/looks/N/jobs/logs/lk_hier.log
```

16 terms jobs of 8 cores and one finish job. The sets file is under `regions_p3/looks/N/` (the hierarchy's folder; H4's log names it).

## 4. Not verified

- Whether the extraction (9 sub-regions of 9 electrodes) succeeds on the three partial wells; a well that fails makes the manifest's job refuse the cohort and names it.
- The evaluation and the first look's sampling on a bank of four classes.
- Everything on davinci.
