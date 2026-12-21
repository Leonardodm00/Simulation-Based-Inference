# HANDOFF 2026-12-21 -- DUP15 DIV 35: the run sheet

| Date | Change |
|---|---|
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

# D0b. SBI; pass: 0646e1b (or later)
cd /davinci-1/home/ldellamea/SBI_coarse && git pull origin sci/coarse && git log --oneline -1

# D1. set the left-out well aside (a rename; nothing is deleted); pass: the listing shows excluded_ptrain_A1 and no ptrain_A1 folder
mv "/davinci-1/home/ldellamea/DUP15Div35/Dup15 Div35/Batch2/1481/ptrain_A1" "/davinci-1/home/ldellamea/DUP15Div35/Dup15 Div35/Batch2/1481/excluded_ptrain_A1" && ls "/davinci-1/home/ldellamea/DUP15Div35/Dup15 Div35/Batch2/1481"

# D2. the extraction's dry run; pass: "# wells        : 21   -> array 0-20" and "(DRYRUN -- nothing was submitted", no ABORT
cd /davinci-1/home/ldellamea/repos/Sbi-extractor/extractor && conda activate sbi_export && SBI_HPC_DIR=/davinci-1/home/ldellamea/SBI_coarse/hpc CONFIG=/davinci-1/home/ldellamea/SBI_coarse/hpc/dsn/hpc/Config/config_dup15div35_cohort.davinci.json COHORT_TAG=dup15div35 DRYRUN=1 bash launch_stage_d.sh /davinci-1/home/ldellamea/DUP15Div35/extracted_dup15div35 2>&1 | tail -n 20

# D3. submit; pass: a line "array : <id>" and no ABORT
cd /davinci-1/home/ldellamea/repos/Sbi-extractor/extractor && conda activate sbi_export && SBI_HPC_DIR=/davinci-1/home/ldellamea/SBI_coarse/hpc CONFIG=/davinci-1/home/ldellamea/SBI_coarse/hpc/dsn/hpc/Config/config_dup15div35_cohort.davinci.json COHORT_TAG=dup15div35 bash launch_stage_d.sh /davinci-1/home/ldellamea/DUP15Div35/extracted_dup15div35 2>&1 | tail -n 6

# D4. when both jobs have ended (21 short jobs, then one); pass: the log's last lines hold a PASS line, and the manifest and its .sha256 are listed
tail -n 6 /davinci-1/home/ldellamea/repos/Sbi-extractor/extractor/out/cohort_manifest_dup15div35.log; ls -l /davinci-1/home/ldellamea/DUP15Div35/extracted_dup15div35/cohort_manifest.json*
```

D5 onward (the bank, the evaluation, the first look's samples, the posterior checks): written here once the independent check has returned.

## 4. Not verified

- Whether the extraction (9 sub-regions of 9 electrodes) succeeds on the three partial wells; a well that fails makes the manifest's job refuse the cohort and names it.
- The evaluation and the first look's sampling on a bank of four classes.
- Everything on davinci.
