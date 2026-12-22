# HANDOFF 2026-12-22 -- DUP15 DIV 35: the parameter sets to replay, and the figures asked of the Neuro-astro network

| Date | Change |
|---|---|
| 2026-12-22 | v3. The 292-row file exists on davinci `[CLUSTER, the user's paste of 14:33: `LOOK HIER OK: ... 292 replay set(s)`, 293 lines, 276 window and 16 well rows; hier.json read]`: 29 of the 292 sets lie outside n02's own range (all window sets; listed in `hier.json`, `ann_pooled.outside_reference_box`); no window flagged. Sec. 0's "not run yet" note is lifted. No simulation and no figure exists yet. |
| 2026-12-22 | v2. D-317 (the user, 14:16): the replays asked are every window with its own vector and with its well's, the figures at the full recording and 2 zooms, and this comes first. Sec. 0 added and binding; sec. 2, 4, 5 and Q1 are superseded where they differ (the 62-row file is replaced by a 292-row one once the hierarchy is run again on davinci, SBI `sci/coarse` 61f6fb0). |
| 2026-12-22 | v1. Written by the SBI commentary chat after the hierarchy ran on davinci (14:05). The sets exist; nothing has been replayed. Whether single windows are also replayed is open (sec. 6, Q1). |

Readers: the Neuro-astro network project (repository `Leonardodm00/Astro-Neuron-Network`), which runs the simulations and draws the comparison with the recordings. The method and the figures are those of `HANDOFF_2026-12-13_hierarchy_sets_and_replays.md` (sec. 1, 4, 5); this document says what differs for this data set.

Tags: `[CLUSTER]` the user's paste from davinci; `[FILE]` read from the files the user uploaded (`dup15div35_sets.tgz`); `[LOG D-n]` the decision log; `[pick]` a choice of this document.

## 0. What is asked now (D-317) -- read this first

The user, 2026-12-22 14:16: "take each window of real data and simulate with its parameters and the well's ones (both full recording and 2 zooms for each. Prioritize this".

- **The file:** `/davinci-1/home/ldellamea/runs/dup15div35/regions_p3/looks/N/hier/hier_parameter_sets.csv`, after the re-run of the hierarchy: 292 rows = 276 windows (`set_id` `window:row=<r>`, `level` window) then 16 wells (`well:well=<w>`). Columns as sec. 2; `n_seeds` 1. `[produced 2026-12-22 14:2x; 29 window sets carry `outside_reference_box` = U_0_sr]`
- **The simulations:** one per row, 180 s, 1 topology at the row's `conn_prob`, 1 run seed: 292. A well's run is shared by all the windows of that well.
- **Which well a window belongs to, and which recording it is:** `hier_windows.csv` (same folder): `row`, `well`, `subregion`, `window_idx`. The window's recording is the well's folder (sec. 1), the region's 9 electrodes (`regions_p3/patches.csv`), the 180 s segment number `window_idx` (`regions_p3/windows.csv` gives its start and end).
- **The figures, one per window (276):** three rasters on the same time axis and the same 9 (virtual) electrodes: the recorded window; the simulation with the window's own set; the simulation with its well's set. Each at the full 180 s and at 2 zooms, the same spans on the three. The spans are yours to choose `[pick: LindDUP's replay figures' spans if they were fixed; otherwise one of about 20 s and one of about 2 s around a burst of the recording]`. The cumulative IFR of the three on one axis is welcome on the same page (preprocessing as sec. 5).
- **Order if cores are short:** the 16 wells' runs first (every figure needs one), then the windows plate by plate.
- The regions' sets (sec. 2 and 6) are not asked now.

## 1. The data set `[LOG D-302, D-303, D-313]`

New recordings, DUP15 at DIV 35, all DUP, no control. Three plates, each a condition of its own; 16 wells with windows. Same device and format as LindDUP (one `ptrain_<k>.mat` per electrode, 12132108 samples at 10110.09 Hz). No retraining: the ensemble is linddupn's (10 members, campaigns n01 and n02 pooled).

| `well` in the files | Plate (class) | Recording folder under `/davinci-1/home/ldellamea/DUP15Div35/Dup15 Div35/` | Regions | Windows |
|---|---|---|---|---|
| 1 | 1481 (cls 0) | `Batch2/1481/ptrain_A3` | 1 | 6 |
| 2, 3, 4 | 1481 (cls 0) | `Batch2/1481/ptrain_B1`, `_B2`, `_B3` | 3 each | 18 each |
| 5 to 10 | 2013 (cls 1) | `Batch3/2013/ptrain_A1`, `_A2`, `_A3`, `_B1`, `_B2`, `_B3` | 3 each | 18 each |
| 11 to 16 | 2816 (cls 2) | `Batch3/2816/ptrain_A1`, `_A2`, `_A3`, `_B1`, `_B2`, `_B3` | 3 each | 18 each |

The well order is the extraction's (class, then folder name) `[expected from the lister's order; confirm against `regions_p3/patches.csv`, which names each well's folder]`. A region is 9 electrodes close to one another with similar rates (D-264); its electrodes are in `/davinci-1/home/ldellamea/runs/dup15div35/regions_p3/patches.csv`, its 6 windows of 180 s in `windows.csv` beside it. Each electrode's trace is divided by its own mean before the nine are pooled (D-262).

## 2. The files `[CLUSTER 14:05; FILE]`

Under `/davinci-1/home/ldellamea/runs/dup15div35/regions_p3/looks/N/hier/`:

- `hier_parameter_sets.csv`: 62 rows, one simulation each: 46 regions (`set_id` `region:well=<w>;subregion=<s>`) and 16 wells (`well:well=<w>`). Columns: the identifiers, `n_used`, `n_seeds` (1), `joint`, `joint_per_window`; `u_<axis>` (unit box); the 14 physical values with their units in the name; `theta37_0` to `theta37_37` and `params37_0` to `params37_37`; last, `outside_reference_box`.
- `hier_nodes.csv` (338 rows: 276 windows, 46 regions, 16 wells) and `hier_windows.csv` (276 rows), as in the handoff of 2026-12-13, sec. 3.
- `hier.json`: provenance; `ann_pooled` names the two campaigns.

The gate flagged none of the 276 windows, so every window is behind its region's and its well's vector.

## 3. What differs from LindDUP's sets: the layout and the box `[LOG D-316]`

- **38 columns, not 37.** The vectors are in campaign n02's layout (`campaign_lcdup15_rho1300_neur_n02`): n01's 37 parameters in the same order, then column 37 `g_sic`, a constant here (40.6 in n02's iteration files `[CLUSTER 13:19]`). The column names keep the prefix `theta37_` / `params37_` (38 of each).
- **The box is the wider range per axis over n01 and n02** (the user's rule). `theta37` is the simulator's coordinate (ln for the log parameters), `params37` the physical value; both are valid inputs whichever campaign's range the value falls in.
- **`outside_reference_box`**: the axes on which the set lies outside n02's own range. 4 sets carry `U_0_sr` (above n02's upper bound 0.7, inside n01's range up to 1): `region:well=5;subregion=0`, `region:well=7;subregion=0`, `region:well=8;subregion=1`, `region:well=8;subregion=2`. A replay tool that validates against n02's `param_bounds_theta` must accept them.
- The tool checked on davinci that n01 and n02 have the same free parameters, log status, units, fixed values and scale ratios over 24 iteration files each.

## 4. Asked: the replays

One simulation per row of `hier_parameter_sets.csv`: 1 topology at the row's `conn_prob`, 1 run seed, 180 s; the code state and settings of campaign n02; then the virtual MEA at the data set's preset (the 3 x 3 probe of the DUP15HD line, 9 electrodes). 62 simulations.

## 5. Asked: the figures

As sec. 5 of the handoff of 2026-12-13: per row, the recorded rasters of the node's windows, the simulated raster, and the cumulative IFR of the recorded windows (thin lines, mean thick) against the simulated run's. For a region the recorded windows are its 6; for a well, the window the vector was drawn for (`cand_row` in `hier_nodes.csv`) and up to 5 others spread over its regions; the well's figure also shows its regions' simulated runs. IFR and preprocessing as the bank's on both sides: bin 0.01 s, Gaussian width 0.02 s, 180 s, each electrode divided by its mean, then the mean over the nine.

## 6. Before trusting a well's set `[FILE: hier_nodes.csv; computed in the commentary chat]`

`loss_under_parent` [nats per window]: how much lower a region's windows score at its well's vector than at its own. Per well, the largest over its regions:

| Well | Plate | Largest loss of a region under the well's vector | `joint_per_window` of the well |
|---|---|---|---|
| 8 | 2013 | 10.58 | 9.57 |
| 9 | 2013 | 10.41 | 8.33 |
| 2 | 1481 | 5.55 | 12.92 |
| 16 | 2816 | 3.11 | 14.30 |
| 5 | 2013 | 3.09 | 10.61 |
| the other 11 | | below 2.8 | 14.98 to 17.75 |

Wells 8 and 9 (plate 2013) hold a region that one well-wide vector does not fit: read their well-level replays as compromises, and their regions' replays first. No threshold is set (D-278).

## 7. Open

- Q1 [answered 2026-12-22 14:16, D-317: yes, sec. 0] (the user's, asked 2026-12-22 14:13): whether each single window is also replayed with its own vector (276 more simulations), or the windows are compared with their region's run (sec. 5). The files hold a vector per window in `hier_nodes.csv` but no row for it in `hier_parameter_sets.csv`.
- Q2 (for the Neuro-astro network): did campaign n01's simulations run with `g_sic` at 40.6 (the value n02 records)? If not, a replay in n02's layout departs from n01's model on that parameter.
- Q3: the well order of sec. 1 against `patches.csv`.

## Sources

- SBI `sci/coarse` 273e6ea (the code), `specs/LINDDUP_FIRST_LOOK.md` v9; decisions D-266, D-278, D-302, D-303, D-313, D-316 in `docs/project/SBI_decisions_and_ideas_log.md`; `HANDOFF_2026-12-13_hierarchy_sets_and_replays.md`; `HANDOFF_2026-12-21_dup15div35_run_sheet.md`.
