# HANDOFF 2026-12-04 -- SBI to the Neuro-astro network: simulate the LindDUP parameter sets (control and DUP), and the ranges proposed for a new campaign

| Date | Change |
|---|---|
| 2026-12-04 | v1. Written by the SBI commentary chat at the user's request of 12:23 Europe/Rome (D-255): "two things that must go to the Neuro-astro network: (1) a brief handoff to simulate the data control and patho with as figures a comparison of the ifr and rasters (across electrodes for the real data and across the neurons and electrodes across the simulated data); (2) the ranges for a new campaign". Part 2 is a proposal: the user has not confirmed the ranges. |

Reader: the Neuro-astro network project (repository `Leonardodm00/Astro-Neuron-Network`, the campaign `lcdup15_rho1300_neur_n01` of `hpc/Phenomenological_finalv1/LindaColloDUP/`).

Tags: `[LOOK]` the first look's files, read in the SBI commentary chat (`ann_parameter_sets.csv`, `posterior_wells.csv`); `[REPORT]` the evaluation's `REC_REPORT.md`; `[SANDBOX]` computed in that chat on those files (scripts `ann_sets_check.py`, the range table `range_evidence_per_axis.csv`, both sent to the user); `[ANN 58be1e6 file]` read in the ANN repository at that commit; `[KB file]` SBI project knowledge; `[pick]` Claude's choice, the user's or the ANN project's to change; `[reasoning]` inference, not checked. Background: `docs/project/HANDOFF_2026-12-04_linddup_A1_results_commentary.md` (sec. 3, 4 (B), 10) in the SBI repository.

## 0. In five lines

- SBI's ensemble A1 (10 networks trained on campaign n01's simulations only) gave, for each of the 30 recorded wells (17 control, 13 DUP), two parameter vectors: **J** (the one vector that best explains all 54 windows of the well together) and **S** (the best vector for the well's single best window) `[LOOK; LOG D-252]`.
- **Part 1 asks**: run the simulator at these vectors and put the simulated activity next to the recordings (rasters and IFR). This is the direct test of whether the vectors reproduce the cultures.
- **Part 2 proposes** new ranges for three axes (Sigma, delta_gA, g_nmda), one conditional on the controls (tauA), the rest unchanged.
- The control wells are unreliable: the user reports them as bad wells (D-171), and SBI's gate rejects 80 % of their windows as unlike any simulation `[REPORT]`. Their vectors are marked `reliability = "unreliable: control wells bad (D-171)"` in the file.
- Only 6 of the 14 axes are read from a recording by the tool (Sigma, tauA, Omega_d, g_ampa, g_nmda, delta_gA; contraction 0.62-0.79 on held-out simulations); on U_max, U_0_ar, Omega_f_sr, Omega_f_ar and x0 a vector's value is close to a prior draw (contraction 0.04-0.08) `[REPORT]`.

## Part 1 -- Simulate the sets and compare with the recordings

### 1.1 Input

`/davinci-1/home/ldellamea/runs/linddup/first_look/ann/ann_parameter_sets.csv` (and `.json`, the same rows with units and `log_axes`) `[LOOK]`.

- 60 rows: 30 wells x kind (J, S). `set_id` is `w<well>_<kind>`. J = S in 4 wells (controls 4, 14, 15; DUP 17), so 56 distinct vectors `[SANDBOX]`.
- Per row: `well` (the real bank's well index), `condition` (`control`, `DUP`), `batch` (the bank's batch code), `reliability`, `source_subregion` and `source_window_idx` (the recorded window the vector was drawn for), then
  - `u_<name>`: the 14 axes in the unit box (0 = the campaign's lower bound, 1 = the upper, in the ANN coordinate);
  - 14 physical values with units in the name (`Sigma_mV`, ..., `conn_prob_1`);
  - `theta37_0..36`: the 37-D vector in the ANN coordinates (ln(v/u) on log axes, Sigma linear);
  - `params37_0..36`: the simulator's natural values. The 24 non-free columns were read from campaign n01's own `iter_*.json` and checked against its `manifest.json` `[LOG D-252]`.
- `conn_prob` is not a column of theta `[ANN 58be1e6 reply sec. 4.2]`: take it from `conn_prob_1` and build each topology with it (flat rule).
- The repository's registry is 38-D since 2026-11-04 (g_sic, inert in Neuronal mode) `[ANN 58be1e6 APPLY_LCDUP.txt]`; these vectors are 37-D as campaign n01's files are. Run them with campaign n01's code state and settings (MODE=Neuronal, the freeze, the box patch, the refractory clamp, I_inj 4.0 pA, 159 neurons, c_max 350 um, 180 s, dt 0.05 ms).

### 1.2 What to run

- All 56 distinct vectors (both conditions, J and S) `[pick]`. If cores are short: the 13 DUP wells' J first, then the DUP S, then the controls.
- Per vector: 3 topologies (drawn at the vector's `conn_prob`) x 2 run seeds = 6 runs of 180 s, so 336 runs `[pick]`. Reason: one vector does not fix the topology or the noise, and the comparison should show the spread of the simulator at fixed parameters next to the spread across a well's windows `[reasoning]`.
- Then the virtual MEA on every run: `hpc/MEA Traces/process_campaign.py` at the DUP15HD preset (`--n_side 3 --pitch 60 --edge 25 --fs 10110.09`), which writes `mea_iter_*.npz` (`det_ch`, `det_t`, `electrode_centers`) `[ANN 58be1e6 reply sec. 4.3]`.

### 1.3 The real side

- Raw recordings: `.../LindaColloDUP/recordings/DATA_C` and `DATA_P`, one `ptrain_<k>.mat` per electrode per well; the well map is `docs/project/linddup_recordings_map.csv` in the SBI repository (30 wells in the real data, column `in_real_data`).
- A recorded "window" of the SBI bank is one 180-s segment of one **subregion of 9 electrodes** (3 x 3); each well has 9 subregions x 6 windows = 54 windows `[SBI handoff sec. 3]`.
- **Open, O1**: the map from the bank's `well` index (0-34) and `batch` code (0-5) to the `well_id` of the recordings map, and from `source_subregion` to its 9 electrode indices, was not in the files read by the commentary chat. It is in the real bank's sidecar and the extractor's fragments (`extracted_v2/`, SBI `EXTRACTOR_USAGE.md`); the LindDUP pipeline chat can print it. Do not guess it from the order of the folders.

### 1.4 The figures

IFR, as the SBI bank computes it `[KB EXTRACTOR_USAGE.md; KB deck_pack/09_NOTATION_AND_GLOSSARY.md]`, for a set of n_e electrodes, bin index k, bin width 0.01 s, smoothing width 0.02 s:

- C[k] = the number of detected spikes of the n_e electrodes in bin k;
- R[k] = max(gaussian_filter1d(C, 2 bins)[k], 0) / n_e, a per-electrode mean, 18,000 samples per 180 s.

Use the same definition on both sides (n_e = 9: the recorded subregion; the 9 virtual electrodes). Confirm the two widths against the bank's sidecar before plotting `[the values are the cohort's of record; LindDUP's bank not opened here]`.

**Figure A, one per well and kind (J, S)**, time axis shared, 0-180 s, and a second copy zoomed on 20 s `[pick]`:

1. Recording: raster across the 9 electrodes of the vector's own window (`source_subregion`, `source_window_idx`).
2. Recording: its IFR.
3. Simulation: raster across the 159 neurons (`spk_N_t`, `spk_N_i`), one run.
4. Simulation: raster across the 9 virtual electrodes (`det_ch`, `det_t`), the same run.
5. Simulation: the IFR from the 9 virtual electrodes of that run, with the other 5 runs of the vector as thin lines.

Rows 2 and 5 on the same y scale (Hz per electrode).

**Figure B, one per condition** `[pick]`: for every well, the recorded IFR's mean rate and the distribution of the IFR over time (for instance its 5 %, 50 %, 95 % and maximum) over the well's 54 windows, next to the same four numbers over the 6 simulated runs of its J and of its S. It shows at a glance which wells the vectors reproduce.

**Optional, whole-well raster**: across all electrodes of the well for the same 180 s, to show how representative the 9-electrode subregion is.

### 1.5 What to send back to SBI

- The figures, and the `mea_iter_*.npz` of every run with its `set_id`, topology and seed: SBI passes them through its extractor and its gate, which says whether each simulated window resembles the recordings of its well in the networks' own embedding.
- Any vector that fails to run, runs silent or saturates (`mean_FR_Hz`, `frac_active`).

## Part 2 -- Ranges proposed for a new campaign (not confirmed by the user)

### 2.1 The evidence

For each well the first look pooled the posterior draws of its 54 windows (54,000 draws) and gave their 5 %, 50 % and 95 % points per axis `[LOOK posterior_wells.csv]`. "At the floor" / "at the ceiling" below means within 2 % of the range's width from the bound, in the ANN coordinate `[SANDBOX range_evidence_per_axis.csv]`. This pooled spread is a description of where the windows put their mass, not the posterior of the well's parameter (D-160).

| axis | range now | wells whose 5 % point is at the floor (control of 17, DUP of 13) | wells whose 95 % point is at the ceiling | J at the floor / ceiling (control, DUP) | median of the wells' medians (control, DUP) |
|---|---|---|---|---|---|
| Sigma | [3, 15] mV, lin | 17, 13 | 0, 0 | floor 7, 8 | 3.84, 4.18 mV |
| tauA | [10, 2000] ms | 14, 0 | 0, 0 | floor 4, 0 | 21.8, 92.8 ms |
| delta_gA | [0.005, 10] nS | 0, 0 | 6, 4 | ceiling 11, 6 | 0.48, 1.59 nS |
| g_nmda | [0.01, 10] nS | 0, 0 | 3, 3 | ceiling 4, 5 | 0.34, 0.69 nS |
| g_ampa | [0.01, 10] nS | 2, 0 | 0, 0 | floor 4, 1; ceiling 0, 3 | 0.054, 0.40 nS |
| gbarA | [0.01, 10] nS | 0, 0 | 5, 4 | ceiling 2, 1 | 1.43, 1.24 nS |
| Omega_d | [0.1, 4.5] 1/s | 0, 0 | 1, 3 | floor 2, 0; ceiling 1, 1 | 0.88, 1.43 1/s |
| U_0_sr | [0.1, 1] | 0, 2 | 0, 0 | floor 0, 1 | 0.24, 0.22 |
| conn_prob | [0.01, 0.4], lin | 0, 2 | 0, 0 | floor 1, 1; ceiling 1, 0 | 0.185, 0.199 |
| U_0_ar, U_max, Omega_f_sr, Omega_f_ar, x0 | as campaign n01 | 0, 0 | 0, 0 | at most 2 | near the middle of the range |

### 2.2 The proposal

| axis | now | proposed | basis | rating |
|---|---|---|---|---|
| Sigma | [3, 15] mV | **[1, 15] mV**, linear | every well's pooled draws reach the floor, and J sits on it in 15 of 30 wells | the floor must move: Likely. The value 1 mV: Guessing `[pick]` |
| delta_gA | [0.005, 10] nS | **[0.005, 30] nS**, log | J on the ceiling in 17 of 30 wells | the ceiling is pressed: Likely. 30 nS: Guessing `[pick]` |
| g_nmda | [0.01, 10] nS | **[0.01, 30] nS**, log, only if 30 nS is physically admissible; otherwise unchanged | J on the ceiling in 9 of 30 wells; the registry's own box is [0.01, 5] nS and n01 already widened it to 10 `[ANN 58be1e6 apply_box_patch.py]` | Guessing |
| tauA | [10, 2000] ms | **[3, 2000] ms**, log, only if the campaign is to cover the control wells; otherwise unchanged | 14 of 17 controls at the floor, no DUP well | conditional on the controls, which are unreliable (D-171) |
| the other ten | as campaign n01 | **unchanged** | no well presses a bound on an axis the tool reads; on the five axes it does not read there is no evidence either way | - |

Scales (log or linear) and the freeze of the other 24 columns: unchanged. The extensions are a factor 3 (half a decade) on the log axes `[pick]`: nothing in the data says how far beyond a bound the recordings want to go, because no simulation exists there.

### 2.3 What this proposal does not establish

1. A posterior pressed on a bound has two readings: the range is too narrow, or the simulator lacks something the recordings have and an extreme parameter value compensates for it `[reasoning; KB "Simulation Based Inference A Practical Guide", the section on misspecified priors, passage read through search]`. Part 1 tells them apart: if the J and S simulations reproduce the recordings, a modest extension is enough; if they do not, widening the box will not fix it.
2. The tool is blind in a strip of 0.67 % of the range at each bound (on held-out simulations it never covers a true value lying there) `[REPORT]`, so how much mass truly sits at a bound is poorly estimated.
3. Whether 1 mV of noise amplitude, 30 nS of delta_gA or 30 nS of g_nmda are physically admissible is the ANN project's call, not SBI's.
4. Recommended order `[pick]`: Part 1 first (336 runs), then the campaign.

### 2.4 Options not in the proposal (the user's to choose)

- **Freeze the five axes the tool does not read** (U_0_ar, U_max, Omega_f_sr, Omega_f_ar, x0) at their nominal values: 14 free axes become 9, and the same number of simulations covers the remaining box far more densely. Cost: if a different summary of the recordings could read them later, the campaign would not serve it.
- **Lower Sigma's ceiling** (to about 10 mV): 16 of 17 controls and 7 of 13 DUP wells have their 95 % point below 9 mV, but the other 6 DUP wells' 95 % point lies above 9 mV (up to 14.7 mV), so it is not proposed.
- **A DUP-only box**: since the controls are unreliable, centre the campaign on where the DUP wells sit (tauA about 60-110 ms for J). Not proposed: it would make the campaign useless for corrected control recordings.

## Sources

- SBI: `REC_REPORT.md` and `ann/ann_parameter_sets.csv`, `ann/posterior_wells.csv` of `/davinci-1/home/ldellamea/runs/linddup/{evaluation_rec,first_look}/`; the decision log on `main` (D-160, D-171, D-252, D-255); `docs/project/HANDOFF_2026-12-04_linddup_A1_results_commentary.md` v2.
- ANN 58be1e6: `docs/project/HANDOFF_2026-11-17_reply_to_SBI_LindDUP.md` sec. 4.1-4.3; `hpc/Phenomenological_finalv1/HPC_main_sweep.py` (the registry rows), `HPC_single_run.py` (header), `LindaColloDUP/APPLY_LCDUP.txt`, `LindaColloDUP/apply_box_patch.py`.
- Searches: PubMed, two queries on simulation-based inference under misspecification and on ensemble calibration, no result; bioRxiv not queried (its connector has no keyword search).
